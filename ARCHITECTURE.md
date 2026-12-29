# Coop — Product & Architecture Overview

## One-Line Pitch
Coop is a local-first Python 3 and SQLite task automation runtime built for autonomous opportunity discovery, qualification, persistent queueing, and resilient background execution on edge devices like Android/Termux.

## Core Capabilities
- **Discovery & Qualification:** Scans target workflows, scores/filters opportunities, and prepares structured tasks without redundant work.
- **Persistent State & Queuing:** Uses SQLite databases (`coop.sqlite3`, `coop_worker.sqlite3`, `coop_background.sqlite3`) with atomic claims, leases, and dead-letter tracking.
- **Resilient Execution & Guardrails:** Supports worker heartbeats, retries with backoff, rate/spend limits, and self-diagnostic repair routines.
- **Edge-First Portability:** Runs with standard CLI tools (Python, SQLite, shell scripts) without requiring heavy cloud infrastructure.

## Architecture & Modules
- `COOP_MASTER.py`: Top-level coordinator, lifecycle/health control, and runtime orchestration.
- `coop_scout.py`: Opportunity discovery, qualification, and idempotent task enqueueing.
- `coop_dispatcher.py`: Atomic lease claiming, worker execution, backoff/DLQ handling, and guardrails.
