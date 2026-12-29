#!/usr/bin/env python3
"""Coop's encrypted, persistent task assignment queue. Tasks are not executed externally."""
import argparse, sqlite3, sys, subprocess, json
from pathlib import Path
from datetime import datetime, timezone
import coop as core

DB = core.DB

def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def init_tasks():
    core.cipher(); core.init()
    with core.connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS assigned_tasks (
          id INTEGER PRIMARY KEY, title TEXT NOT NULL, details TEXT NOT NULL,
          priority TEXT NOT NULL DEFAULT 'normal', status TEXT NOT NULL DEFAULT 'queued',
          created_at TEXT NOT NULL, updated_at TEXT NOT NULL, completion_note TEXT NOT NULL DEFAULT ''
        )""")
    recover_stale_tasks()

def recover_stale_tasks(max_age_seconds=900):
    """Return abandoned running tasks to the queue after the timeout."""
    with core.connect() as c:
        cur = c.execute(
            """UPDATE assigned_tasks
               SET status='queued', updated_at=?
               WHERE status='running'
                 AND julianday(updated_at) IS NOT NULL
                 AND julianday(updated_at) < julianday('now', ?)""",
            (now(), f'-{int(max_age_seconds)} seconds')
        )
        return cur.rowcount

def claim_task(task_id):
    """Atomically claim a queued task; only one worker can win."""
    init_tasks()
    with core.connect() as c:
        cur = c.execute(
            """UPDATE assigned_tasks
               SET status='running', updated_at=?
               WHERE id=? AND status='queued'""",
            (now(), int(task_id))
        )
        return cur.rowcount == 1

def add(a):
    init_tasks(); ts=now()
    with core.connect() as c:
        cur=c.execute('INSERT INTO assigned_tasks(title,details,priority,status,created_at,updated_at,completion_note) VALUES(?,?,?,?,?,?,?)',
          (core.encrypt(a.title.strip()), core.encrypt(a.details.strip()), a.priority, 'queued', ts, ts, core.encrypt('')))
        ident=cur.lastrowid
    print(f'Task #{ident} assigned to Coop and saved encrypted locally. Status: queued. No external action was performed.')

def listing(_):
    init_tasks()
    with core.connect() as c: rows=c.execute('SELECT * FROM assigned_tasks ORDER BY CASE priority WHEN "urgent" THEN 0 WHEN "high" THEN 1 WHEN "normal" THEN 2 ELSE 3 END, id').fetchall()
    if not rows: print('No assigned tasks yet. Add one with: python coop_tasks.py add --title "..." --details "..."'); return
    for r in rows:
        print(f"#{r['id']} | {r['status'].upper()} | {r['priority'].upper()} | {core.decrypt(r['title'])}\n  Details: {core.decrypt(r['details'])}\n  Created: {r['created_at']}\n  Result: {core.decrypt(r['completion_note']) or '(not completed)'}\n---")

def complete(a):
    init_tasks()
    with core.connect() as c:
        row=c.execute('SELECT id FROM assigned_tasks WHERE id=?',(a.task_id,)).fetchone()
        if not row: print(f'Task #{a.task_id} not found.',file=sys.stderr); return 2
        c.execute('UPDATE assigned_tasks SET status=?,updated_at=?,completion_note=? WHERE id=?',('completed',now(),core.encrypt(a.note.strip()),a.task_id))
    print(f'Task #{a.task_id} marked completed. This records the supplied result; it does not independently prove the task was performed.')
    return 0


def process(a):
    """Run only an explicitly supported local verification task; never fake completion."""
    init_tasks()
    root = Path(__file__).resolve().parent
    with core.connect() as c:
        if a.task_id is None:
            rows = c.execute("SELECT * FROM assigned_tasks WHERE status='queued' ORDER BY CASE priority WHEN 'urgent' THEN 0 WHEN 'high' THEN 1 WHEN 'normal' THEN 2 ELSE 3 END,id").fetchall()
        else:
            rows = c.execute("SELECT * FROM assigned_tasks WHERE id=? AND status='queued'", (a.task_id,)).fetchall()
    if not rows:
        print('No queued task matches this request. Existing tasks were not changed.')
        return 0
    supported = ('verify', 'diagnostic', 'self-test', 'self test', 'test suite', 'local health check')
    overall = 0
    for row in rows:
        title = core.decrypt(row['title'])
        details = core.decrypt(row['details'])
        combined = (title + '\n' + details).casefold()
        # COOP_ACTION_TASK_V1 — real phone actions via ADB for tasks titled "action: ..."
        if title.casefold().startswith('action:'):
            if not claim_task(row['id']):
                continue
            try:
                import coop_actions
                log = coop_actions.run_steps(details, approve='[approved]' in title.casefold())
                status, note = 'completed', 'ACTION RAN ON DEVICE:\n' + '\n'.join(log)
            except Exception as exc:
                status, note, overall = 'action_failed', f'ACTION FAILED: {type(exc).__name__}: {exc}', 2
            with core.connect() as c:
                c.execute("UPDATE assigned_tasks SET status=?,updated_at=?,completion_note=? WHERE id=? AND status='running'", (status, now(), core.encrypt(note), row['id']))
            print(f"Task #{row['id']}: {status.upper()}\n{note}")
            continue
        # COOP_GIT_INTAKE_V1 — explicit, read-only repository intake.
        if title.casefold().startswith("[coop:git]"):
            if not claim_task(row['id']):
                continue
            try:
                import coop_git_worker
                note = coop_git_worker.prepare(int(row['id']), title, details)
                status = 'git_review_ready'
            except Exception as exc:
                status = 'git_review_attention'
                note = (
                    "GIT INTAKE DID NOT COMPLETE. No repository changes were made. "
                    f"{type(exc).__name__}: {exc}"
                )
                overall = 2

            with core.connect() as c:
                c.execute(
                    "UPDATE assigned_tasks SET status=?,updated_at=?,completion_note=? "
                    "WHERE id=? AND status='running'",
                    (status, now(), core.encrypt(note), row['id'])
                )
            print(f"Task #{row['id']}: {status.upper()}\\n{note}")
            continue

        if not any(term in combined for term in supported):
            note = (
                "NOT EXECUTED: no safe local capability is available for this task. "
                "Held for owner review; no external action was performed."
            )
            # COOP_BRAIN_TASK_REVIEW_V1 — review only; never changes task status.
            try:
                try:
                    from coop_brain_task_adapter import review_waiting_task
                except ImportError:
                    review_waiting_task = None
                base_note = (review_waiting_task or (lambda *args, **kwargs: None))(int(row['id']), title, details)
                note += "\n\n" + base_note

                # Optional Qwen second pass. Brain remains authoritative.
                import os
                if (os.environ.get("COOP_QWEN_ENABLED") == "1"
                        and os.environ.get("COOP_QWEN_ALLOW_LOCAL") == "1"):
                    try:
                        try:
                            from coop_qwen_brain_review_bridge import review_task_with_local_qwen
                        except ImportError:
                            review_task_with_local_qwen = None
                        qwen_result = (review_task_with_local_qwen or (lambda *args, **kwargs: None))(
                            int(row['id']), title, details,
                            brain_review_fn=lambda *_args: base_note,
                        )
                        note += (
                            "\n\nQWEN SECOND-PASS SUGGESTION — "
                            "UNVERIFIED; OWNER REVIEW REQUIRED\n"
                            + qwen_result["qwen_suggestion"]
                        )
                    except Exception as qwen_exc:
                        note += (
                            "\n\nCOOP QWEN SECOND-PASS NOT RUN: "
                            f"{type(qwen_exc).__name__}; original Brain review retained."
                        )
                else:
                    note += (
                        "\n\nCOOP QWEN SECOND-PASS DISABLED: "
                        "both explicit opt-in switches are required."
                    )

            except Exception as brain_exc:
                # Preserve the existing capability hold if Brain review is unavailable.
                note += ("\n\nCOOP BRAIN REVIEW NOT RUN: "
                         f"{type(brain_exc).__name__}; owner review remains required.")
            with core.connect() as c:
                c.execute(
                    "UPDATE assigned_tasks SET status=?, updated_at=?, completion_note=? WHERE id=? AND status='queued'",
                    ('waiting_capability', now(), core.encrypt(note), row['id'])
                )
            print(f"Task #{row['id']}: WAITING_CAPABILITY — not executed; owner review required.")
            overall = 2
            continue
        if not claim_task(row['id']):
            print(f"Task #{row['id']}: another worker already claimed it.")
            continue
        quick_verify_path = root / 'coop_quick_verify.py'
        if quick_verify_path.exists():
            command = [sys.executable, str(quick_verify_path)]
        else:
            command = [
                sys.executable,
                '-c',
                (
                    "import glob, sqlite3, subprocess, sys; "
                    "rc = subprocess.call([sys.executable, '-m', 'py_compile', *sorted(glob.glob('*.py'))]); "
                    "c = sqlite3.connect('coop.sqlite3'); "
                    "ok = c.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'; "
                    "c.close(); "
                    "print('RESULT: LIGHTWEIGHT_CHECKS_PASS' if (rc == 0 and ok) else 'FAIL: LIGHTWEIGHT_CHECKS_FAIL'); "
                    "sys.exit(0 if (rc == 0 and ok) else 1)"
                ),
            ]
        try:
            run = subprocess.run(command, cwd=root, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
            out = run.stdout[-9000:]
            try:
                payload = json.loads(out)
                if not isinstance(payload, dict):
                    raise ValueError("Expected JSON object")
                state = payload.get('overall', 'ATTENTION_REQUIRED')
                passed = state == 'PASS' and run.returncode == 0
            except Exception:
                lines = out.splitlines()
                passed = (
                    run.returncode == 0
                    and "RESULT: LIGHTWEIGHT_CHECKS_PASS" in lines
                    and not any(
                        line.startswith(("FAIL:", "ATTENTION:"))
                        for line in lines
                    )
                )
                state = "PASS" if passed else "ATTENTION_REQUIRED"
            status = 'diagnosed' if passed else 'diagnostic_attention'
            note = (f'LOCAL VERIFICATION ONLY. Result={state}; exit={run.returncode}. '
                    'This did not patch source code, perform external work, or prove background operation.\n' + out)
        except Exception as exc:
            status = 'diagnostic_attention'; passed = False
            note = f'LOCAL VERIFICATION COULD NOT FINISH: {type(exc).__name__}: {exc}. Task is not completed.'
        with core.connect() as c:
            c.execute("UPDATE assigned_tasks SET status=?,updated_at=?,completion_note=? WHERE id=? AND status='running'", (status, now(), core.encrypt(note), row['id']))
        print(f"Task #{row['id']}: {status.upper()} — local verification ran; this is not a repair or task completion.")
        if not passed: overall = 2
    return overall

def main():
    p=argparse.ArgumentParser(description='Assign and track Coop tasks with encrypted local persistence. No external actions.')
    s=p.add_subparsers(dest='cmd',required=True)
    x=s.add_parser('add',help='assign a task to Coop'); x.add_argument('--title',required=True); x.add_argument('--details',required=True); x.add_argument('--priority',choices=['low','normal','high','urgent'],default='normal'); x.set_defaults(fn=add)
    x=s.add_parser('list',help='list assigned tasks'); x.set_defaults(fn=listing)
    x=s.add_parser('process',help='run a supported local verification task; unsupported tasks are held safely'); x.add_argument('--task-id',type=int); x.set_defaults(fn=process)
    x=s.add_parser('complete',help='record a completion note'); x.add_argument('--task-id',type=int,required=True); x.add_argument('--note',required=True); x.set_defaults(fn=complete)
    a=p.parse_args(); result=a.fn(a); return result if isinstance(result,int) else 0
if __name__=='__main__': raise SystemExit(main())
