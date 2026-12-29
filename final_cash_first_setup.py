from pathlib import Path

cashtag = "$YourActualCashtag"
paypal = "your-actual-paypal@example.com"
echeck = "eCheck details provided upon invoice approval"

base = Path.home() / "coop" / "outbox"
base.mkdir(parents=True, exist_ok=True)
offer_file = base / "offer-001_offer.txt"
spot_file = base / "cash_first_launch_commercial.txt"

if offer_file.exists():
    raw = offer_file.read_text(encoding="utf-8", errors="replace")
    head = raw.split("How to Pay:", 1)[0].rstrip()
    clean_pay = (
        "How to Pay:\n"
        "Direct Settlement (100% to Coop Owner — 0% middleman cut):\n"
        f"  - Cash App: {cashtag}\n"
        f"  - PayPal: {paypal}\n"
        f"  - eCheck: {echeck}\n"
        "Amount Due: $50.00\n"
        "Reference / Invoice ID: OFFER-001\n"
        "Note: Please include 'OFFER-001' in the payment note.\n"
        "Settlement Rule: Only cleared, verified funds count as settled payouts.\n"
    )
    offer_file.write_text(head + "\n\n" + clean_pay, encoding="utf-8")
    print("OFFER_UPDATED:", offer_file)

if spot_file.exists():
    print("\n=== RECORD THIS (20s) ===")
    print(spot_file.read_text(encoding="utf-8", errors="replace").strip())
