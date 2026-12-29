from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import sqlite3
import uuid


@dataclass(frozen=True)
class QuoteBreakdown:
    list_price_cents: int
    member_price_cents: int
    coupon_discount_cents: int
    final_customer_pay_cents: int
    est_cashback_cents: int
    est_points_earned: int
    total_customer_savings_cents: int
    gross_commission_cents: int
    provider_payout_cents: int
    superbuddy71_share_cents: int
    coop_net_cents: int


def calculate_quote(
    list_price_cents: int,
    member_price_cents: int,
    coupon_discount_cents: int,
    commission_bps: int,
    cashback_bps: int,
    points_rate: float,
    superbuddy71_split: float = 0.50,
    allow_coupon_with_cashback: bool = True,
) -> QuoteBreakdown:
    member_savings = max(0, list_price_cents - member_price_cents)
    coupon_applied = max(0, min(coupon_discount_cents, member_price_cents))
    final_pay = max(0, member_price_cents - coupon_applied)

    est_cashback = (
        round(final_pay * cashback_bps / 10_000)
        if allow_coupon_with_cashback or coupon_applied == 0
        else 0
    )
    est_points = int(round((final_pay / 100.0) * points_rate))
    total_savings = member_savings + coupon_applied + est_cashback

    gross_commission = round(final_pay * commission_bps / 10_000)
    provider_payout = max(0, final_pay - gross_commission)

    net_margin_pool = max(0, gross_commission - est_cashback)
    sb71_share = round(net_margin_pool * superbuddy71_split)
    coop_net = max(0, net_margin_pool - sb71_share)

    return QuoteBreakdown(
        list_price_cents=list_price_cents,
        member_price_cents=member_price_cents,
        coupon_discount_cents=coupon_applied,
        final_customer_pay_cents=final_pay,
        est_cashback_cents=est_cashback,
        est_points_earned=est_points,
        total_customer_savings_cents=total_savings,
        gross_commission_cents=gross_commission,
        provider_payout_cents=provider_payout,
        superbuddy71_share_cents=sb71_share,
        coop_net_cents=coop_net,
    )


def upsert_offers(db_path: str, offers: list[dict], ttl_hours: int = 24) -> int:
    now_dt = datetime.now(timezone.utc)
    now_str = now_dt.isoformat()
    exp_str = (now_dt + timedelta(hours=ttl_hours)).isoformat()

    conn = sqlite3.connect(db_path)
    try:
        with conn:
            for o in offers:
                conn.execute(
                    """
                    INSERT INTO travel_offers (
                        offer_id, vertical, provider_name, provider_ref, market_code,
                        title, destination, list_price_cents, member_price_cents,
                        currency, commission_bps, cashback_bps, points_rate,
                        is_sponsored, availability_status, last_synced_at, expires_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(offer_id) DO UPDATE SET
                        vertical = excluded.vertical,
                        provider_name = excluded.provider_name,
                        provider_ref = excluded.provider_ref,
                        market_code = excluded.market_code,
                        title = excluded.title,
                        destination = excluded.destination,
                        list_price_cents = excluded.list_price_cents,
                        member_price_cents = excluded.member_price_cents,
                        currency = excluded.currency,
                        commission_bps = excluded.commission_bps,
                        cashback_bps = excluded.cashback_bps,
                        points_rate = excluded.points_rate,
                        is_sponsored = excluded.is_sponsored,
                        availability_status = excluded.availability_status,
                        last_synced_at = excluded.last_synced_at,
                        expires_at = excluded.expires_at,
                        updated_at = excluded.updated_at
                    """,
                    (
                        o["offer_id"],
                        o["vertical"],
                        o["provider_name"],
                        o["provider_ref"],
                        o.get("market_code", "US"),
                        o["title"],
                        o["destination"],
                        int(o["list_price_cents"]),
                        int(o["member_price_cents"]),
                        o.get("currency", "USD"),
                        int(o.get("commission_bps", 0)),
                        int(o.get("cashback_bps", 0)),
                        float(o.get("points_rate", 0.0)),
                        int(o.get("is_sponsored", 0)),
                        o.get("availability_status", "available"),
                        now_str,
                        exp_str,
                        now_str,
                    ),
                )
        return len(offers)
    finally:
        conn.close()


def record_booking_and_ledger(
    db_path: str,
    offer_id: str,
    user_ref: str,
    market_code: str,
    payment_method: str,
    coupon_discount_cents: int = 0,
    coupon_code: str | None = None,
    referral_code: str | None = None,
    payment_ref: str | None = None,
    source_channel: str = "superbuddy71",
    revenue_type: str = "commission",
) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    booking_id = f"bkg_{uuid.uuid4().hex[:12]}"
    reward_id = f"rwd_{uuid.uuid4().hex[:12]}"
    ledger_id = f"ldg_{uuid.uuid4().hex[:12]}"

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        offer = conn.execute(
            "SELECT * FROM travel_offers WHERE offer_id = ?", (offer_id,)
        ).fetchone()
        if not offer:
            raise ValueError(f"Unknown offer_id: {offer_id}")

        quote = calculate_quote(
            list_price_cents=offer["list_price_cents"],
            member_price_cents=offer["member_price_cents"],
            coupon_discount_cents=coupon_discount_cents,
            commission_bps=offer["commission_bps"],
            cashback_bps=offer["cashback_bps"],
            points_rate=offer["points_rate"],
        )

        status = "confirmed" if payment_ref else "pending"
        verification_status = "pending_settlement" if payment_ref else "unverified"

        with conn:
            conn.execute(
                """
                INSERT INTO travel_bookings (
                    booking_id, offer_id, user_ref, market_code, payment_method,
                    payment_ref, gross_amount_cents, discount_cents, coupon_code,
                    referral_code, booking_status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    booking_id,
                    offer_id,
                    user_ref,
                    market_code,
                    payment_method,
                    payment_ref,
                    quote.final_customer_pay_cents,
                    quote.coupon_discount_cents,
                    coupon_code,
                    referral_code,
                    status,
                    now,
                    now,
                ),
            )

            conn.execute(
                """
                INSERT INTO customer_rewards (
                    reward_id, booking_id, user_ref, reward_type,
                    amount_cents, points_delta, status, verification_ref, created_at
                ) VALUES (?, ?, ?, 'cashback', ?, ?, 'pending', ?, ?)
                """,
                (
                    reward_id,
                    booking_id,
                    user_ref,
                    quote.est_cashback_cents,
                    quote.est_points_earned,
                    payment_ref,
                    now,
                ),
            )

            conn.execute(
                """
                INSERT INTO revenue_ledger (
                    ledger_id, booking_id, source_channel, revenue_type,
                    customer_savings_cents, coop_earnings_cents, superbuddy71_share_cents,
                    provider_payout_cents, verification_status, verification_ref, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ledger_id,
                    booking_id,
                    source_channel,
                    revenue_type,
                    quote.total_customer_savings_cents,
                    quote.coop_net_cents,
                    quote.superbuddy71_share_cents,
                    quote.provider_payout_cents,
                    verification_status,
                    payment_ref,
                    now,
                ),
            )

        return {
            "booking_id": booking_id,
            "ledger_id": ledger_id,
            "status": status,
            "quote": quote.__dict__,
        }
    finally:
        conn.close()


def get_ledger_summary(db_path: str) -> dict:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS entries_count,
                COALESCE(SUM(customer_savings_cents), 0) AS total_customer_savings_cents,
                COALESCE(SUM(superbuddy71_share_cents), 0) AS total_superbuddy71_cents,
                COALESCE(SUM(coop_earnings_cents), 0) AS total_coop_cents,
                COALESCE(SUM(provider_payout_cents), 0) AS total_provider_payout_cents,
                COALESCE(SUM(CASE WHEN verification_status = 'verified_settled'
                    THEN (superbuddy71_share_cents + coop_earnings_cents) ELSE 0 END), 0) AS verified_earnings_cents,
                COALESCE(SUM(CASE WHEN verification_status IN ('unverified', 'pending_settlement')
                    THEN (superbuddy71_share_cents + coop_earnings_cents) ELSE 0 END), 0) AS pending_or_unverified_earnings_cents
            FROM revenue_ledger
            """
        ).fetchone()
        return dict(row)
    finally:
        conn.close()


def record_verified_payout(
    db_path: str,
    source_channel: str,
    revenue_type: str,
    amount_cents: int,
    payment_method: str,
    verification_ref: str,
    superbuddy71_split: float = 0.50,
    notes: str | None = None,
) -> dict:
    if not verification_ref or not verification_ref.strip():
        raise ValueError("verification_ref is required for verified_settled entries")
    if amount_cents <= 0:
        raise ValueError("amount_cents must be positive")

    now = datetime.now(timezone.utc).isoformat()
    ledger_id = f"ldg_{uuid.uuid4().hex[:12]}"
    sb71_share = round(amount_cents * superbuddy71_split)
    coop_net = max(0, amount_cents - sb71_share)
    full_notes = f"method={payment_method}; date={now}" + (f"; {notes}" if notes else "")

    conn = sqlite3.connect(db_path)
    try:
        with conn:
            conn.execute(
                """
                INSERT INTO revenue_ledger (
                    ledger_id, booking_id, source_channel, revenue_type,
                    customer_savings_cents, coop_earnings_cents, superbuddy71_share_cents,
                    provider_payout_cents, verification_status, verification_ref, notes, created_at
                ) VALUES (?, NULL, ?, ?, 0, ?, ?, 0, 'verified_settled', ?, ?, ?)
                """,
                (
                    ledger_id,
                    source_channel,
                    revenue_type,
                    coop_net,
                    sb71_share,
                    verification_ref.strip(),
                    full_notes,
                    now,
                ),
            )
        return {
            "ledger_id": ledger_id,
            "verification_status": "verified_settled",
            "verification_ref": verification_ref.strip(),
            "coop_earnings_cents": coop_net,
            "superbuddy71_share_cents": sb71_share,
        }
    finally:
        conn.close()
