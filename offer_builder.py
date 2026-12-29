from datetime import datetime, timezone
import json
from pathlib import Path
import sys

COOP_DIR = Path.home() / "coop"
if str(COOP_DIR) not in sys.path:
    sys.path.insert(0, str(COOP_DIR))

from payment_flow import create_payment_request

OUTBOX_DIR = COOP_DIR / "outbox"


def build_client_offer(
    ref_code: str,
    client_name: str,
    service_title: str,
    deliverables: list[str],
    price_dollars: str,
    rail: str = "paypal",
    cashtag: str = "",
    paypal_handle_or_email: str = "",
    echeck_note: str = "",
    cost_dollars: str = "0.00",
    share_rate: str = "0.00",
    db_path: Path | None = None,
) -> dict:
    OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
    req = create_payment_request(
        ref_code=ref_code,
        rail=rail,
        recipient_label=client_name,
        gross=price_dollars,
        cost=cost_dollars,
        share_rate=share_rate,
        cashtag=cashtag,
        paypal_handle_or_email=paypal_handle_or_email,
        echeck_note=echeck_note,
        **({"db_path": db_path} if db_path is not None else {}),
    )

    lines = [
        f"OFFER & PAYMENT BRIEF — {service_title}",
        f"Reference: {ref_code}",
        f"Prepared For: {client_name}",
        f"Generated (UTC): {datetime.now(timezone.utc).isoformat()}",
        "",
        "Deliverables Included:",
    ]
    for item in deliverables:
        lines.append(f"  - {item}")

    lines.extend([
        "",
        f"Total Price: ${req['split']['gross_payout']:.2f}",
        "Payment Terms: Due upon delivery/approval before final handoff.",
        "",
        "How to Pay:",
        req["instructions"],
    ])

    brief_text = "\n".join(lines)
    brief_path = OUTBOX_DIR / f"{ref_code.lower()}_offer.txt"
    brief_path.write_text(brief_text, encoding="utf-8")

    return {
        "brief_path": str(brief_path),
        "payment_request_status": req["status"],
        "gross_payout": req["split"]["gross_payout"],
        "net_payout": req["split"]["net_payout"],
        "brief_text": brief_text,
    }


if __name__ == "__main__":
    result = build_client_offer(
        ref_code="OFFER-001",
        client_name="Local Small Business Client",
        service_title="Python Data Cleanup & Automation Script",
        deliverables=[
            "Clean and normalize input data (CSV/JSON/text) into structured output",
            "Deliver working Python script + simple run instructions",
            "One round of adjustments based on sample output",
        ],
        price_dollars="50.00",
        rail="paypal",
        paypal_handle_or_email="YOUR_PAYPAL_OR_EMAIL",
        share_rate="0.00",
    )
    print("Saved brief to:", result["brief_path"])
    print("Status:", result["payment_request_status"], "| Net:", result["net_payout"])
    print("\n--- BRIEF PREVIEW ---\n")
    print(result["brief_text"])
