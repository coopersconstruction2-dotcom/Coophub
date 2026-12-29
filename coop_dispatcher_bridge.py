from dataclasses import dataclass
import time
from typing import Any

from coop_launch_hook import DispatchDirective, build_dispatch_directive
from launch_verify import AppSpec
from run_launch_step import run_launch_step
import termux_controller as tc


@dataclass(frozen=True)
class DispatchOutcome:
    directive: DispatchDirective
    summary: dict[str, Any]
    attempt: int
    next_attempt: int | None
    requeue: bool
    dead_letter: bool
    completed: bool
    rejected: bool


def dispatch_launch_task(
    controller: tc.LiveTermuxController,
    spec: AppSpec,
    allowed_packages: set[str],
    attempt: int = 1,
    max_retries: int = 2,
    base_backoff_sec: float = 1.0,
    sleep_on_retry: bool = False,
    log_path: str = "launch_events.jsonl",
) -> DispatchOutcome:
    """Runs a launch step, computes the dispatch directive, and prepares queue action flags."""
    summary = run_launch_step(
        controller=controller,
        spec=spec,
        allowed_packages=allowed_packages,
        log_path=log_path,
    )
    directive = build_dispatch_directive(
        summary=summary,
        attempt=attempt,
        max_retries=max_retries,
        base_backoff_sec=base_backoff_sec,
    )

    if directive.outcome == "retry":
        if sleep_on_retry and directive.backoff_sec > 0:
            time.sleep(directive.backoff_sec)
        return DispatchOutcome(
            directive=directive,
            summary=summary,
            attempt=attempt,
            next_attempt=attempt + 1,
            requeue=True,
            dead_letter=False,
            completed=False,
            rejected=False,
        )

    if directive.outcome == "dead_letter":
        return DispatchOutcome(
            directive=directive,
            summary=summary,
            attempt=attempt,
            next_attempt=None,
            requeue=False,
            dead_letter=True,
            completed=False,
            rejected=False,
        )

    if directive.outcome == "rejected":
        return DispatchOutcome(
            directive=directive,
            summary=summary,
            attempt=attempt,
            next_attempt=None,
            requeue=False,
            dead_letter=False,
            completed=False,
            rejected=True,
        )

    return DispatchOutcome(
        directive=directive,
        summary=summary,
        attempt=attempt,
        next_attempt=None,
        requeue=False,
        dead_letter=False,
        completed=True,
        rejected=False,
    )
