"""Solo settlement guard: blocks cashed_out / verified_settled without a cleared tx_ref."""
BLOCKED_STATUSES = {"cashed_out", "verified_settled"}

def assert_settlement_allowed(target_status: str, tx_ref: str | None) -> None:
    status = (target_status or "").strip().lower()
    ref = (tx_ref or "").strip()
    if status in BLOCKED_STATUSES and not ref:
        raise ValueError(f"Blocked status '{target_status}': cleared tx_ref is required.")
