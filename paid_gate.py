BLOCKED_PREFIXES = ("LEAD-OPP-", "TEST-", "SYNTH-")
BLOCKED_STATUSES = {"unverified_cashed_out", "test_entry", "cancelled", "draft"}

def can_coop_work(task: dict) -> tuple[bool, str]:
    ref = (task.get("ref_code") or task.get("cashout_ref") or "").upper()
    status = (task.get("status") or "").lower()
    mode = (task.get("mode") or "").lower()
    billing_mode = (task.get("billing_mode") or "full_upfront").lower()

    if mode != "live" or status in BLOCKED_STATUSES:
        return False, "blocked:non_live_or_unverified_status"

    if any(ref.startswith(p) for p in BLOCKED_PREFIXES):
        return False, "blocked:speculative_or_test_ref"

    gross = float(task.get("gross_payout") or 0.0)
    verified_paid = float(task.get("verified_paid_amount") or 0.0)
    tx_ref = (task.get("payment_transaction_ref") or task.get("tx_ref") or "").strip()

    if gross <= 0 or not tx_ref:
        return False, "blocked:missing_verified_payment_proof"

    if billing_mode == "half_and_half":
        if verified_paid < (gross * 0.5):
            return False, "blocked:deposit_under_50_percent"
        return True, "allowed:half_and_half_deposit_verified"

    if verified_paid < gross:
        return False, "blocked:full_upfront_not_cleared"

    return True, "allowed:paid_in_full"
