from pathlib import Path
import os

p = Path("webhook_reconciler.py")
src = p.read_text()

helper = (
    "def can_mark_bank_disbursed(cashout_ref: str):\n"
    '    if os.getenv("COOP_PAYOUT_RAIL_ENABLED", "0") != "1":\n'
    '        return False, "blocked:payout_rail_disabled"\n'
    '    ref = (cashout_ref or "").strip()\n'
    '    if not ref or ref.upper().startswith(("TEST-", "GUARD-", "LEAD-OPP-")):\n'
    '        return False, "blocked:unverified_cashout_ref"\n'
    '    return True, "verified"\n\n'
)

target = '@app.post("/webhooks/payout-rail")'
if "def can_mark_bank_disbursed(" not in src:
    if target not in src:
        raise SystemExit("Target route not found")
    p.write_text(src.replace(target, helper + target, 1))
    print("PATCHED_OK")
else:
    print("ALREADY_PATCHED")
