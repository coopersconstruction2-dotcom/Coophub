from dataclasses import dataclass


@dataclass(frozen=True)
class PolicyContext:
    worker_role: str
    allowed_scopes: set[str]
    max_payout_cents: int
    require_human_approval_above_cents: int = 0


def authorize(
    ctx: PolicyContext,
    scope: str,
    amount_cents: int = 0,
    approved_by_owner: bool = False,
):
    if scope not in ctx.allowed_scopes:
        raise PermissionError(f"Scope '{scope}' denied for role '{ctx.worker_role}'")
    if scope.startswith("payout") and amount_cents > ctx.max_payout_cents:
        raise ValueError(f"Payout {amount_cents} exceeds cap {ctx.max_payout_cents}")
    if (
        scope == "payout_settle"
        and amount_cents > ctx.require_human_approval_above_cents
        and not approved_by_owner
    ):
        raise PermissionError("Explicit owner approval required for settlement")
