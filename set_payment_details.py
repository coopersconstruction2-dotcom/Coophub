from pathlib import Path

bank_rail = 'Bank / ACH only'
office_portal = 'Provided on approved invoice'
echeck = 'eCheck details sent upon invoice approval'

p = Path.home() / "coop" / "outbox" / "offer-001_offer.txt"
if p.exists():
    raw = p.read_text(encoding="utf-8", errors="replace")
    head_part = raw.split("How to Pay:", 1)[0]
    cleaned_lines = [
        line for line in head_part.splitlines()
        if not line.strip().startswith(("Direct Settlement ", "- Bank Transfer (ACH/Wire):", "- Office / Invoice Portal:", "- eCheck:", "Amount Due:", "Reference / Invoice ID:", "Note: Please include"))
    ]
    head = "\n".join(cleaned_lines).rstrip()
    clean_pay = (
        "How to Pay:\n"
        "Direct Settlement (100% to Coop Owner — 0% middleman cut):\n"
        f"  - Bank Transfer (ACH/Wire): {bank_rail}\n"
        f"  - Office / Invoice Portal: {office_portal}\n"
        f"  - eCheck: {echeck}\n"
        "Amount Due: $50.00\n"
        "Reference / Invoice ID: OFFER-001\n"
        "Note: Please include 'OFFER-001' in the payment note.\n"
        "Settlement Rule: Only cleared, verified funds count as settled payouts.\n"
    )
    p.write_text(head + "\n\n" + clean_pay, encoding="utf-8")
    print("UPDATED:", p)
