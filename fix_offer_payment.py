from pathlib import Path

p = Path.home() / "coop" / "outbox" / "offer-001_offer.txt"
if p.exists():
    raw = p.read_text(encoding="utf-8", errors="replace")
    head = raw.split("How to Pay:", 1)[0].rstrip()
    clean_pay = (
        "How to Pay:\n"
        "Direct Settlement (100% to Coop Owner — 0% middleman cut):\n"
        "  - Cash App: Disabled (no Cash App)\n"
        "  - PayPal: Disabled (no PayPal)\n"
        "  - eCheck: eCheck / bank transfer details sent upon invoice approval\n"
        "Amount Due: $50.00\n"
        "Reference / Invoice ID: OFFER-001\n"
        "Note: Please include 'OFFER-001' in the payment note.\n"
        "Settlement Rule: Only cleared, verified funds count as settled payouts.\n"
    )
    p.write_text(head + "\n\n" + clean_pay, encoding="utf-8")
    print("FIXED_OFFER_PAYMENT:", p)
