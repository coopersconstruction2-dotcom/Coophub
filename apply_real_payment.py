from pathlib import Path

BANK_RAIL = "Bank / ACH only"
OFFICE_PORTAL = "Provided on approved invoice"
ECHECK = "eCheck details sent upon invoice approval"

set_pay = Path.home() / "coop" / "set_payment_details.py"
set_pay.write_text(
    "from pathlib import Path\n\n"
    f"bank_rail = {BANK_RAIL!r}\n"
    f"office_portal = {OFFICE_PORTAL!r}\n"
    f"echeck = {ECHECK!r}\n\n"
    'p = Path.home() / "coop" / "outbox" / "offer-001_offer.txt"\n'
    "if p.exists():\n"
    '    raw = p.read_text(encoding="utf-8", errors="replace")\n'
    '    head = raw.split("How to Pay:", 1)[0].rstrip()\n'
    "    clean_pay = (\n"
    '        "How to Pay:\\n"\n'
    '        "Direct Settlement (100% to Coop Owner — 0% middleman cut):\\n"\n'
    '        f"  - Bank Transfer (ACH/Wire): {bank_rail}\\n"\n'
    '        f"  - Office / Invoice Portal: {office_portal}\\n"\n'
    '        f"  - eCheck: {echeck}\\n"\n'
    '        "Amount Due: $50.00\\n"\n'
    '        "Reference / Invoice ID: OFFER-001\\n"\n'
    '        "Note: Please include \'OFFER-001\' in the payment note.\\n"\n'
    '        "Settlement Rule: Only cleared, verified funds count as settled payouts.\\n"\n'
    "    )\n"
    '    p.write_text(head + "\\n\\n" + clean_pay, encoding="utf-8")\n'
    '    print("UPDATED:", p)\n',
    encoding="utf-8",
)
print("WROTE:", set_pay)
