import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

HOME = Path.home()
OUT_JSON = HOME / "coop" / "out" / "paycenter_latest.json"

def ro_conn(rel: str):
    p = HOME / rel
    if not p.exists():
        return None
    c = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    return c

def main():
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "canonical_coop_sqlite3": {},
        "secondary_sources": {},
        "non_cash_catalogs": {},
        "warnings": [],
    }

    c = ro_conn("coop/coop.sqlite3")
    if c:
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "payment_requests" in tables:
            report["canonical_coop_sqlite3"]["payment_requests"] = [
                dict(r) for r in c.execute(
                    "SELECT status, COUNT(*) AS cnt, ROUND(COALESCE(SUM(gross_payout),0),2) AS gross_usd FROM payment_requests GROUP BY status"
                )
            ]
        if "payout_queue" in tables:
            report["canonical_coop_sqlite3"]["payout_queue"] = [
                dict(r) for r in c.execute(
                    "SELECT mode, status, COUNT(*) AS cnt, ROUND(COALESCE(SUM(gross_payout),0),2) AS gross_usd, ROUND(COALESCE(SUM(net_payout),0),2) AS net_usd FROM payout_queue GROUP BY mode, status"
                )
            ]
        if "payout_ledger" in tables:
            report["canonical_coop_sqlite3"]["payout_ledger"] = [
                dict(r) for r in c.execute(
                    "SELECT rail, status, COUNT(*) AS cnt, ROUND(COALESCE(SUM(amount_cents),0)/100.0,2) AS usd FROM payout_ledger GROUP BY rail, status"
                )
            ]
        c.close()

    t_path = HOME / "coop/out/travel_settlement_ledger.json"
    if t_path.exists():
        tdata = json.loads(t_path.read_text(encoding="utf-8"))
        report["secondary_sources"]["travel_settlement_ledger"] = tdata
        for e in tdata.get("entries", []):
            ref = str(e.get("transaction_ref", ""))
            if ref.upper().startswith(("TX123", "TEST", "SIM", "MOCK")):
                report["warnings"].append(f"Verify travel ledger ref '{ref}' against real Cash App/PayPal statement.")

    for label, rel, sql in [
        ("app_coop_queue", "coop/app/coop.sqlite3", "SELECT status, COUNT(*) cnt, ROUND(COALESCE(SUM(gross_payout),0),2) gross_usd FROM payout_queue GROUP BY status"),
        ("travel_bookings", "coop/app/coop_travel.sqlite3", "SELECT COUNT(*) cnt, ROUND(COALESCE(SUM(gross_amount_cents),0)/100.0,2) gross_usd FROM travel_bookings"),
        ("booking_deposits", "coop/bookings.sqlite3", "SELECT COUNT(*) cnt, ROUND(COALESCE(SUM(deposit_cents),0)/100.0,2) deposits_usd FROM slots"),
        ("live_qvc_orders", "coop/live_qvc.db", "SELECT COUNT(*) cnt, ROUND(COALESCE(SUM(sold_price),0),2) gross_usd FROM orders"),
        ("watch_lounge_ledger", "coop/watch_lounge/lounge.db", "SELECT COUNT(*) cnt, ROUND(COALESCE(SUM(gross_amount),0),2) gross_usd FROM ledger"),
    ]:
        sc = ro_conn(rel)
        if sc:
            report["secondary_sources"][label] = [dict(r) for r in sc.execute(sql)]
            sc.close()

    gc = ro_conn("coop/game_rooms.sqlite")
    if gc:
        report["non_cash_catalogs"]["game_rooms"] = {
            "games": gc.execute("SELECT COUNT(*) FROM games").fetchone()[0],
            "game_sessions": gc.execute("SELECT COUNT(*) FROM game_sessions").fetchone()[0],
        }
        gc.close()

    pq_awaiting = sum(r["net_usd"] for r in report["canonical_coop_sqlite3"].get("payout_queue", []) if r["status"] == "awaiting_payment")
    pr_awaiting = sum(r["gross_usd"] for r in report["canonical_coop_sqlite3"].get("payment_requests", []) if r["status"] == "awaiting_payment")
    ledger_pending = sum(r["usd"] for r in report["canonical_coop_sqlite3"].get("payout_ledger", []) if r["status"] == "pending_review")
    travel_claimed = float(report["secondary_sources"].get("travel_settlement_ledger", {}).get("total_settled_usd", 0.0))
    secondary_raw = 0.0
    for k, v in report["secondary_sources"].items():
        if k == "travel_settlement_ledger" or not isinstance(v, list):
            continue
        for row in v:
            for col in ("gross_usd", "deposits_usd"):
                if col in row:
                    secondary_raw += float(row[col] or 0.0)
    report["rollup_deduped"] = {
        "staged_ready_usd": round(ledger_pending, 2),
        "awaiting_pipeline_usd": round(pq_awaiting + pr_awaiting, 2),
        "claimed_settled_unverified_usd": round(travel_claimed, 2),
        "secondary_unreconciled_usd": round(secondary_raw, 2),
        "raw_ceiling_not_spendable_cash_usd": round(ledger_pending + pq_awaiting + pr_awaiting + travel_claimed + secondary_raw, 2),
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
