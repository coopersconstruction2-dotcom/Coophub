#!/usr/bin/env python3
"""Safe local dispatcher for Coop's supported task handlers.

Runs the narrow [COOP:STATUS] handler first, then the existing queue processor
for explicitly supported local verification/diagnostic tasks. No arbitrary
shell commands, network activity, browser actions, messages, or payments.
"""
from __future__ import annotations
import re
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def run(argv: list[str]) -> int:
    try:
        result = subprocess.run(
            [sys.executable, *argv], cwd=ROOT, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=240,
        )
        if result.stdout:
            print(result.stdout[-12000:], end="" if result.stdout.endswith("\n") else "\n")
        return result.returncode
    except subprocess.TimeoutExpired:
        print(f"DISPATCH_STEP_TIMEOUT: {' '.join(argv)}", file=sys.stderr)
        return 124
    except Exception as exc:
        print(f"DISPATCH_STEP_ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

def run_repair_router() -> tuple[int, int | None]:
    """Run one repair-only routing pass and parse its explicit count marker."""
    import re
    argv = [sys.executable, str(ROOT / "coop_task_dispatcher.py"), "--repair-only", "--limit", "1", "--timeout", "150"]
    try:
        result = subprocess.run(
            argv, cwd=ROOT, text=True, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, timeout=240,
        )
        output = result.stdout or ""
        if output:
            print(output[-12000:], end="" if output.endswith("\n") else "\n")
        matches = re.findall(r"^COOP_REPAIR_ROUTING_COUNT=(\d+)\s*$", output, re.MULTILINE)
        count = int(matches[-1]) if matches else None
        return int(result.returncode), count
    except subprocess.TimeoutExpired:
        print("REPAIR_ROUTER_TIMEOUT", file=sys.stderr)
        return 124, None
    except Exception as exc:
        print(f"REPAIR_ROUTER_ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1, None

def run_repair_review() -> int:
    """Print a read-only inventory of repair tasks in every status."""
    argv = [sys.executable, str(ROOT / "coop_repair_routing.py")]
    try:
        result = subprocess.run(
            argv, cwd=ROOT, text=True, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, timeout=90, check=False,
        )
        output = result.stdout or ""
        if output:
            print("REPAIR_REVIEW_REPORT_BEGIN")
            print(output[-10000:], end="" if output.endswith("\n") else "\n")
            print("REPAIR_REVIEW_REPORT_END")
        if result.returncode != 0:
            print(f"REPAIR_REVIEW_EXIT={result.returncode}")
        return int(result.returncode)
    except subprocess.TimeoutExpired:
        print("REPAIR_REVIEW_TIMEOUT", file=sys.stderr)
        return 124
    except Exception as exc:
        print(f"REPAIR_REVIEW_ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

def run_repair_bridge() -> int:
    """Publish a read-only queue-bridge inventory before task routing."""
    try:
        from coop_repair_queue_bridge import dispatch_once
        result = dispatch_once(ROOT)
        print("REPAIR_QUEUE_BRIDGE_REPORT=" + str(result.get("report", "")))
        print("REPAIR_QUEUE_BRIDGE_STATUS=" + str(result.get("status", "bridge_unknown")))
        print("REPAIR_QUEUE_BRIDGE_COUNT=" + str(result.get("queued_repair_count", 0)))
        if result.get("execution_allowed") is not False or result.get("repairs_executed") != 0:
            print("REPAIR_QUEUE_BRIDGE_SAFETY_CONTRACT_FAILED", file=sys.stderr)
            return 2
        return 0
    except Exception as exc:
        print(f"REPAIR_QUEUE_BRIDGE_ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2

def once() -> int:
    # First publish the bridge's read-only view of queued repair requests.
    # This is inventory only; routing and owner-approved execution remain separate.
    bridge_code = run_repair_bridge()

    # Review every repair task, including blocked/attention states, without changing them.
    review_code = run_repair_review()
    # Stop before every downstream handler if either read-only safety gate fails.
    if bridge_code != 0 or review_code != 0:
        print("DISPATCH_HALTED: bridge or repair review failed; no downstream handlers launched.")
        return 2

    # The status worker claims only [COOP:STATUS] tasks and is safe to run first.
    status_code = run([str(ROOT / "coop_task_worker.py"), "once"])

    # Route one repair-intent task before the generic queue processor. If routing
    # fails or processes a repair task, defer generic processing for this tick so
    # it cannot steal a repair task or race the repair bridge.
    repair_code, repair_count = run_repair_router()

    # A failed status-worker pass must not allow the generic processor to take
    # over tasks or advance the queue during an incomplete status cycle.
    if status_code != 0:
        queue_code = 0
        print("GENERIC_QUEUE_DEFERRED: status worker failed; generic processing held for next cycle.")
    elif repair_code != 0 or repair_count is None:
        queue_code = 0
        print("GENERIC_QUEUE_DEFERRED: repair router did not confirm a clean empty result.")
    elif repair_count > 0:
        queue_code = 0
        print("GENERIC_QUEUE_DEFERRED: repair task routed first; remaining queue preserved for next cycle.")
    else:
        queue_code = run([str(ROOT / "coop_tasks.py"), "process"])

    # Never launch an approved repair after any earlier handler reports failure.
    # A successful status, router, and generic-queue pass is required first.
    if status_code != 0 or repair_code != 0 or queue_code != 0:
        approved_repair_code = 0
        print("APPROVED_REPAIR_QUEUE_DEFERRED: an earlier handler failed; approved repair was not launched.")
    else:
        approved_repair_code = run([str(ROOT / "coop_repair_queue.py"), "process-next"])

    if status_code != 0:
        print(f"STATUS_HANDLER_EXIT={status_code}")
    if repair_code != 0:
        print(f"REPAIR_ROUTER_EXIT={repair_code}")
    if queue_code != 0:
        print(f"QUEUE_HANDLER_EXIT={queue_code}")
    if approved_repair_code != 0:
        print(f"APPROVED_REPAIR_HANDLER_EXIT={approved_repair_code}")

    return 0 if all(code == 0 for code in (bridge_code, review_code, status_code, repair_code, queue_code, approved_repair_code)) else 2


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["once"])
    parser.parse_args()
    return once()

# COOP_REPAIR_DISPATCH_INTEGRATION_V2

if __name__ == "__main__":
    raise SystemExit(main())

# COOP_DISPATCHER_FIX_V1
