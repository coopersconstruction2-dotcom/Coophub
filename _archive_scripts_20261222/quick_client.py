from pathlib import Path
import sys

COOP_DIR = Path.home() / "coop"
if str(COOP_DIR) not in sys.path:
    sys.path.insert(0, str(COOP_DIR))

from lead_to_offer import log_lead_and_offer
from payment_flow import mark_payment_verified


def new_real_offer(
    ref_code: str,
    source_channel: str,
    client_name: str,
    summary: str,
    deliverables: list[str],
    price_dollars: str,
    rail: str = "paypal",
    handle_or_note: str = "",
    share_rate: str = "0.00",
) -> dict:
    rail_norm = rail.strip().lower()
    cashtag = handle_or_note if rail_norm == "cash_app" else ""
    paypal = handle_or_note if rail_norm == "paypal" else ""
    echeck = handle_or_note if rail_norm == "echeck" else ""

    return log_lead_and_offer(
        ref_code=ref_code,
        source_channel=source_channel,
        client_name=client_name,
        summary=summary,
        deliverables=deliverables,
        price_dollars=price_dollars,
        rail=rail_norm,
        cashtag=cashtag,
        paypal_handle_or_email=paypal,
        echeck_note=echeck,
        share_rate=share_rate,
    )


def confirm_real_payment(ref_code: str, real_tx_ref: str) -> dict:
    if not real_tx_ref.strip() or "PLACEHOLDER" in real_tx_ref.upper():
        raise ValueError("Provide the real transaction ID/reference from your payment account.")
    return mark_payment_verified(ref_code, real_tx_ref.strip())


if __name__ == "__main__":
    print("quick_client.py ready: use new_real_offer(...) and confirm_real_payment(...)")
