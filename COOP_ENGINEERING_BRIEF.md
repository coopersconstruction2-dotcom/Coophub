# Coop Engineering & Architecture Brief

## Overview
Coop is a local-first Python and SQLite task automation and agent runtime built for Android and Termux environments, emphasizing deterministic execution, explicit boundaries, and auditability.

## Core Pipeline & Typed Contracts
1. **Verification Layer (`launch_verify.py`, `termux_controller.py`)**
   - Uses `AppSpec` and `LaunchResult` (`READY`, `INTERRUPTED`, `REJECTED`, `TIMEOUT`).
   - Enforces package allowlisting (`allowed_packages`), file-backed or callable marker inspection (`load_markers_from_file`), and pluggable launchers (`make_termux_launcher` or custom callables).
2. **Step & Routing Layer (`run_launch_step.py`, `coop_launch_hook.py`, `coop_dispatcher_bridge.py`)**
   - Maps `LaunchResult` into `DispatchDirective` and `DispatchOutcome` (`complete`, `retry` with backoff, `dead_letter`, `rejected`).
   - Appends structured JSONL audit records to `launch_events.jsonl`.
3. **Persistence, Task Running & Observability (`coop_ledger_db.py`, `coop_dispatcher_ledger.py`, `coop_task_runner.py`, `coop_health.py`, `coop_standards.py`, `coop_cli_status.py`)**
   - Persists idempotent task transitions and retry schedules in SQLite (`coop_state.db`) via `CoopLedgerDB`, `dispatch_and_persist`, and `process_queued_launch_task`.
   - Computes latency averages/maxima, retry/dead-letter/rejection counts, and recent failure details from `launch_events.jsonl`.
   - Provides `evaluate_workspace_readiness()` and `coop_cli_status.py` for repeatable health and readiness checks.

## High-Demand Engineering Pillars Instilled
- **Idempotency & Fault Tolerance:** Deterministic keys and atomic state transitions prevent duplicate work across retries or restarts.
- **Graceful Degradation:** Bounded retries with backoff on timeouts; immediate dead-letter routing on blocking states (`INTERRUPTED`) or exhausted retry budgets.
- **Security & Least Privilege:** Explicit allowlists and pluggable, testable OS seams without hardcoded secrets.
- **Observability & Readiness:** Structured JSONL event logs, latency metrics, CLI status checks, and workspace readiness validation.
