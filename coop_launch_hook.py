from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class DispatchDirective:
    outcome: str  # "complete" | "retry" | "dead_letter" | "rejected"
    package_name: str
    spec_name: str
    backoff_sec: float = 0.0
    reason: str = ""


def build_dispatch_directive(
    summary: dict[str, Any],
    attempt: int = 1,
    max_retries: int = 2,
    base_backoff_sec: float = 1.0,
) -> DispatchDirective:
    """Converts a run_launch_step summary into an actionable loop directive."""
    package_name = str(summary.get("package_name", ""))
    spec_name = str(summary.get("spec_name", package_name))
    detail = str(summary.get("detail", ""))

    if summary.get("should_complete"):
        return DispatchDirective(
            outcome="complete",
            package_name=package_name,
            spec_name=spec_name,
            reason=detail or "Verified ready state",
        )

    if summary.get("should_retry"):
        if attempt <= max_retries:
            backoff = round(base_backoff_sec * (2 ** max(0, attempt - 1)), 2)
            return DispatchDirective(
                outcome="retry",
                package_name=package_name,
                spec_name=spec_name,
                backoff_sec=backoff,
                reason=detail or f"Timed out (attempt {attempt}/{max_retries})",
            )
        return DispatchDirective(
            outcome="dead_letter",
            package_name=package_name,
            spec_name=spec_name,
            reason=f"Retry limit ({max_retries}) exhausted: {detail}",
        )

    if summary.get("needs_dead_letter"):
        return DispatchDirective(
            outcome="dead_letter",
            package_name=package_name,
            spec_name=spec_name,
            reason=detail or "Interrupted by blocking UI or prompt",
        )

    return DispatchDirective(
        outcome="rejected",
        package_name=package_name,
        spec_name=spec_name,
        reason=detail or "Rejected by allowlist or launch policy",
    )
