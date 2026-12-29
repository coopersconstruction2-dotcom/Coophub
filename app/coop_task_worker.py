#!/usr/bin/env python3
"""Safe local task dispatcher. Executes only explicitly allowlisted local status checks.

Supported task title: [COOP:STATUS] ...
All other queued tasks remain queued; no arbitrary shell or external actions run.
"""
from __future__ import annotations
import argparse, json, subprocess, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
import coop
import coop_tasks

ROOT = Path(__file__).resolve().parent
PREFIX = "[COOP:STATUS]"
STALE_RUNNING_SECONDS = 600

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def recover_stale_running_tasks(at=None):
    """Requeue only stale tasks owned by this [COOP:STATUS] worker.

    Other running tasks belong to their respective workers and must never be
    reclaimed by this status worker. Unreadable titles fail closed and remain
    untouched for owner/key review.
    """
    coop_tasks.init_tasks()
    now_dt = at or datetime.now(timezone.utc)
    cutoff = now_dt - timedelta(seconds=STALE_RUNNING_SECONDS)
    recovered = 0
    with coop.connect() as c:
        rows = c.execute(
            "SELECT id,title,updated_at FROM assigned_tasks WHERE status='running'"
        ).fetchall()
        for row in rows:
            try:
                title = coop.decrypt(row['title'])
            except Exception:
                print(
                    f"SKIP_UNREADABLE_RUNNING_TASK_TITLE: task #{row['id']} remains running; verify the original key and database.",
                    file=sys.stderr,
                )
                continue
            if not isinstance(title, str) or not title.startswith(PREFIX):
                continue
            try:
                updated = datetime.fromisoformat(row['updated_at'].replace('Z', '+00:00'))
                if updated.tzinfo is None:
                    updated = updated.replace(tzinfo=timezone.utc)
            except (TypeError, ValueError):
                continue
            if updated <= cutoff:
                cur = c.execute(
                    "UPDATE assigned_tasks SET status='queued',updated_at=? WHERE id=? AND status='running'",
                    (now_dt.isoformat(timespec='seconds'), row['id']),
                )
                recovered += cur.rowcount
    return recovered

def claim_supported_task():
    coop_tasks.init_tasks()
    with coop.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        rows = c.execute("SELECT id,title FROM assigned_tasks WHERE status='queued' ORDER BY CASE priority WHEN 'urgent' THEN 0 WHEN 'high' THEN 1 WHEN 'normal' THEN 2 ELSE 3 END,id").fetchall()
        chosen = None
        for row in rows:
            try:
                title = coop.decrypt(row['title'])
            except RuntimeError:
                # Corrupt ciphertext or a missing/wrong key must not block every
                # later supported task. Leave this record untouched and report
                # only its ID; never print its encrypted or decrypted contents.
                print(f"SKIP_UNREADABLE_TASK_TITLE: task #{row['id']} remains queued; verify the original key and database.", file=sys.stderr)
                continue
            if title.startswith(PREFIX):
                chosen = row['id']
                break
        if chosen is None:
            c.commit()
            return None
        cur = c.execute("UPDATE assigned_tasks SET status='running',updated_at=? WHERE id=? AND status='queued'", (now(), chosen))
        if cur.rowcount != 1:
            c.rollback()
            return None
        c.commit()
        return chosen

def run_once():
    recover_stale_running_tasks()
    task_id = claim_supported_task()
    if task_id is None:
        print("NO_SUPPORTED_TASK: no queued [COOP:STATUS] task; other tasks left unchanged.")
        return 0
    try:
        proc = subprocess.run([sys.executable, str(ROOT / 'coop_control.py'), 'status'], cwd=ROOT,
                              text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
        output = proc.stdout[-6000:].strip()
        status = 'diagnosed' if proc.returncode == 0 else 'failed'
        note = json.dumps({"kind":"local_status_check","exit_code":proc.returncode,"output":output}, ensure_ascii=False)
    except Exception as exc:
        status = 'failed'
        note = json.dumps({"kind":"local_status_check","error":f"{type(exc).__name__}: {exc}"})
    with coop.connect() as c:
        c.execute("UPDATE assigned_tasks SET status=?,updated_at=?,completion_note=? WHERE id=? AND status='running'",
                  (status, now(), coop.encrypt(note), task_id))
    print(f"TASK #{task_id}: {status}; local status check only; no external actions.")
    return 0 if status == 'diagnosed' else 2

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['once'])
    a=p.parse_args()
    return run_once()

if __name__ == '__main__':
    raise SystemExit(main())
