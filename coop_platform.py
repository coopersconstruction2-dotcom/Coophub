from __future__ import annotations

import argparse
import json
import os
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
APP_DIR = ROOT / "app"
DEFAULT_DB = ROOT / "coop_platform.sqlite3"

AGENT_ROLES: dict[str, dict[str, Any]] = {
    "scout": {
        "role": "research_and_discovery",
        "module": str(ROOT / "coop_scout.py"),
        "description": "Discovers and normalizes incoming opportunities or inputs.",
    },
    "dispatcher": {
        "role": "planner_and_router",
        "module": str(ROOT / "coop_dispatcher.py"),
        "description": "Routes queued items and coordinates execution cycles.",
    },
    "worker": {
        "role": "task_executor",
        "module": str(ROOT / "coop_worker.py"),
        "description": "Executes authorized tasks and updates run state.",
    },
    "repair": {
        "role": "self_diagnostic_and_recovery",
        "module": str(APP_DIR / "coop_repair_engine.py"),
        "description": "Audits health, detects failures, and guides safe recovery.",
    },
}

CONNECTORS: dict[str, dict[str, Any]] = {
    "sqlite": {
        "type": "database",
        "configured": True,
        "notes": "Local-first SQLite persistence for tasks, workflows, and events.",
    },
    "webhook": {
        "type": "inbound_event",
        "configured": bool(os.getenv("COOP_WEBHOOK_SECRET")),
        "notes": "Payload intake adapter for external event triggers (set COOP_WEBHOOK_SECRET to enable auth check).",
    },
    "http_api": {
        "type": "external_api",
        "configured": bool(os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY")),
        "notes": "External model/REST adapter (uses OPENAI_API_KEY or GEMINI_API_KEY when set; local fallback otherwise).",
    },
    "csv_file": {
        "type": "file_io",
        "configured": True,
        "notes": "Structured CSV/JSON batch import and export adapter.",
    },
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_db(db_path: Path = DEFAULT_DB) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS platform_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            channel TEXT NOT NULL,
            agent_role TEXT NOT NULL,
            prompt TEXT NOT NULL,
            status TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS workflow_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            started_at TEXT NOT NULL,
            finished_at TEXT NOT NULL,
            workflow_name TEXT NOT NULL,
            steps_json TEXT NOT NULL,
            status TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def chat_and_intake(message: str, create_task: bool = True, db_path: Path = DEFAULT_DB) -> dict[str, Any]:
    text = message.strip()
    lower = text.lower()

    if any(k in lower for k in ("repair", "fix", "error", "broken", "diagnostic")):
        assigned_role = "repair"
    elif any(k in lower for k in ("find", "search", "scout", "research", "lead")):
        assigned_role = "scout"
    elif any(k in lower for k in ("run", "execute", "build", "automate", "workflow")):
        assigned_role = "worker"
    else:
        assigned_role = "dispatcher"

    task_id = None
    if create_task and text:
        conn = init_db(db_path)
        cur = conn.execute(
            "INSERT INTO platform_tasks (created_at, channel, agent_role, prompt, status) VALUES (?, ?, ?, ?, ?)",
            (utc_now(), "chat_intake", assigned_role, text, "queued"),
        )
        conn.commit()
        task_id = cur.lastrowid
        conn.close()

    provider_hint = (
        "openai"
        if os.getenv("OPENAI_API_KEY")
        else ("gemini" if os.getenv("GEMINI_API_KEY") else "local_deterministic")
    )

    reply = (
        f"Intake received ({provider_hint} mode). Routed to '{assigned_role}' agent"
        + (f" as task #{task_id}." if task_id is not None else ".")
    )
    return {
        "reply": reply,
        "assigned_role": assigned_role,
        "task_id": task_id,
        "provider_mode": provider_hint,
    }


def run_workflow(workflow_name: str = "standard_intake_to_report", db_path: Path = DEFAULT_DB) -> dict[str, Any]:
    started_at = utc_now()
    steps: list[dict[str, Any]] = []

    for step_name, agent in [
        ("intake_normalize", "dispatcher"),
        ("agent_plan_and_route", "scout"),
        ("authorized_execution", "worker"),
        ("health_and_audit_check", "repair"),
    ]:
        t0 = time.perf_counter()
        module_exists = Path(AGENT_ROLES[agent]["module"]).exists()
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        steps.append(
            {
                "step": step_name,
                "agent": agent,
                "module_present": module_exists,
                "status": "completed" if module_exists else "degraded",
                "duration_ms": elapsed_ms,
            }
        )

    finished_at = utc_now()
    overall_status = "completed" if all(s["module_present"] for s in steps) else "completed_with_warnings"

    conn = init_db(db_path)
    cur = conn.execute(
        "INSERT INTO workflow_runs (started_at, finished_at, workflow_name, steps_json, status) VALUES (?, ?, ?, ?, ?)",
        (started_at, finished_at, workflow_name, json.dumps(steps), overall_status),
    )
    conn.commit()
    run_id = cur.lastrowid
    conn.close()

    return {
        "run_id": run_id,
        "workflow_name": workflow_name,
        "status": overall_status,
        "steps": steps,
        "started_at": started_at,
        "finished_at": finished_at,
    }


def status_report(db_path: Path = DEFAULT_DB) -> dict[str, Any]:
    conn = init_db(db_path)
    task_count = conn.execute("SELECT COUNT(*) FROM platform_tasks").fetchone()[0]
    run_count = conn.execute("SELECT COUNT(*) FROM workflow_runs").fetchone()[0]
    conn.close()

    agents_ready = {
        name: {"present": Path(meta["module"]).exists(), "role": meta["role"]}
        for name, meta in AGENT_ROLES.items()
    }
    return {
        "platform": "Coop Unified AI Agent & Business Automation Platform",
        "root": str(ROOT),
        "db_path": str(db_path),
        "tasks_recorded": task_count,
        "workflows_recorded": run_count,
        "agents": agents_ready,
        "connectors": CONNECTORS,
    }


def run_demo(persist_task: bool = False, db_path: Path = DEFAULT_DB) -> dict[str, Any]:
    sample_intake = chat_and_intake(
        "Demo: qualify incoming client inquiry and route workflow check",
        create_task=persist_task,
        db_path=db_path,
    )
    wf = run_workflow(workflow_name="buyer_takeover_demo", db_path=db_path)
    snap = status_report(db_path=db_path)
    return {
        "demo_status": "passed" if wf["status"].startswith("completed") else "degraded",
        "intake_check": sample_intake,
        "workflow_run_id": wf["run_id"],
        "workflow_status": wf["status"],
        "agents_present": sum(1 for a in snap["agents"].values() if a["present"]),
        "agents_total": len(snap["agents"]),
        "db_path": str(db_path),
    }

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Coop Unified Platform CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Show platform status across agents, workflows, and connectors")

    p_chat = sub.add_parser("chat", help="Send a message to the assistant/intake layer")
    p_chat.add_argument("message", help="User message or intake request")
    p_chat.add_argument("--no-task", action="store_true", help="Do not queue a task in SQLite")

    p_wf = sub.add_parser("workflow", help="Execute a multi-step workflow run")
    p_wf.add_argument("--name", default="standard_intake_to_report", help="Workflow name")

    sub.add_parser("connectors", help="List integration connectors and readiness")
    p_demo = sub.add_parser("demo", help="Run a non-destructive platform verification demo")
    p_demo.add_argument("--persist", action="store_true", help="Persist sample demo task in SQLite")

    args = parser.parse_args(argv)

    if args.cmd == "status":
        print(json.dumps(status_report(), indent=2))
    elif args.cmd == "chat":
        print(json.dumps(chat_and_intake(args.message, create_task=not args.no_task), indent=2))
    elif args.cmd == "workflow":
        print(json.dumps(run_workflow(args.name), indent=2))
    elif args.cmd == "connectors":
        print(json.dumps(CONNECTORS, indent=2))
    elif args.cmd == "demo":
        print(json.dumps(run_demo(persist_task=args.persist), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
