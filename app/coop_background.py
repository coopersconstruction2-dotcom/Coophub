from __future__ import annotations

#!/usr/bin/env python3
"""Coop background scheduler with atomic SQLite leases and crash recovery."""
import argparse, json, os, sqlite3, subprocess, sys, time, uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DB=Path(os.environ.get("COOP_BACKGROUND_DB",str(ROOT/"coop_background.sqlite3")))
LOG=Path(os.environ.get("COOP_BACKGROUND_LOG",str(ROOT/"logs"/"background.jsonl")))
LEASE_SECONDS=660
JOB_DEFAULTS={"health_check":1,"project_audit":1,"self_repair_audit":1}

from pathlib import Path as _Path
import sys as _sys
COOP_ROOT = Path(__file__).resolve().parent.parent

ROOT = _Path(__file__).resolve().parent.parent
APP_DIR = ROOT / 'app'

JOBS = {
    "public_opportunity_research": {
        "enabled": False,
        "interval": 21600,
        "timeout": 270,
        "argv": [_sys.executable, str(APP_DIR / "coop_discovery_pipeline.py"), "--output-json", str(APP_DIR / "gig_discovery_results.json")],
    },
    "health_check": {
        "interval": 300,
        "timeout": 120,
        "argv": [_sys.executable, str(APP_DIR / "coop_control.py"), "status"],
    },
    "verify_tests": {
        "interval": 86400,
        "timeout": 180,
        "argv": [_sys.executable, str(APP_DIR / "coop_control.py"), "verify"],
    },
    "self_repair_audit": {
        "interval": 900,
        "timeout": 90,
        "argv": [_sys.executable, str(APP_DIR / "coop_repair_engine.py"), "audit"],
    },
    "repair_advisor": {
        "interval": 900,
        "timeout": 240,
        "argv": [_sys.executable, str(APP_DIR / "coop_repair_advisor.py")],
    },
    "dispatcher_once": {
        "interval": 60,
        "timeout": 1200,
        "argv": [_sys.executable, str((APP_DIR / "coop_dispatcher.py") if (APP_DIR / "coop_dispatcher.py").exists() else (APP_DIR / "coop_tasks.py")), "list"],
    },
    "project_audit": {
        "interval": 900,
        "timeout": 120,
        "argv": [_sys.executable, str(APP_DIR / "coop_self_diagnostic.py")],
    },
    "safe_discovery_sync": {
        "interval": 3600,
        "timeout": 180,
        "argv": [_sys.executable, str(APP_DIR / "coop_safe_discovery_sync.py"), "--apply"],
    },
}

JOBS = {
    k: v for k, v in JOBS.items()
    if len(v.get("argv", [])) < 2 or not str(v["argv"][1]).endswith(".py") or Path(v["argv"][1]).is_file()
}

def now(): return datetime.now(timezone.utc)
def stamp(dt=None): return (dt or now()).isoformat(timespec="seconds")
def connect():
    DB.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(DB,timeout=30,isolation_level=None)
    c.row_factory=sqlite3.Row
    c.execute("PRAGMA busy_timeout=30000")
    c.execute("""CREATE TABLE IF NOT EXISTS jobs(
      name TEXT PRIMARY KEY, interval_seconds INTEGER NOT NULL, enabled INTEGER NOT NULL DEFAULT 1,
      next_run TEXT NOT NULL, last_run TEXT, last_exit_code INTEGER, last_summary TEXT NOT NULL DEFAULT ''
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS run_events(
      id INTEGER PRIMARY KEY, job_name TEXT NOT NULL, started_at TEXT NOT NULL,
      finished_at TEXT NOT NULL, exit_code INTEGER NOT NULL, summary TEXT NOT NULL
    )""")
    cols={r[1] for r in c.execute("PRAGMA table_info(jobs)")}
    for name,decl in (("lease_owner","TEXT"),("lease_until","TEXT"),("attempts","INTEGER NOT NULL DEFAULT 0"),("last_started","TEXT"),("running_since","TEXT"),("running_token","TEXT")):
        if name not in cols: c.execute(f"ALTER TABLE jobs ADD COLUMN {name} {decl}")
    for name,cfg in JOBS.items():
        c.execute("INSERT OR IGNORE INTO jobs(name,interval_seconds,enabled,next_run) VALUES(?,?,?,?)",(name,int(cfg["interval"]),int(JOB_DEFAULTS.get(name,1)),stamp()))
    return c
def log(event):
    LOG.parent.mkdir(parents=True,exist_ok=True)
    with LOG.open("a",encoding="utf-8") as f: f.write(json.dumps(event,ensure_ascii=False)+"\n")
def claim(name,force=False):
    if name not in JOBS: raise ValueError("Job is not in the local allowlist.")
    lease_seconds = max(LEASE_SECONDS, int(JOBS[name].get('timeout', 120)) + 120)
    owner=uuid.uuid4().hex; current=stamp(); expiry=stamp(now()+timedelta(seconds=lease_seconds))
    c=connect()
    try:
        c.execute("BEGIN IMMEDIATE")
        row=c.execute("SELECT enabled,next_run,lease_until,running_since,running_token FROM jobs WHERE name=?",(name,)).fetchone()
        legacy_active = bool(row and row["running_token"] and (not row["running_since"] or row["running_since"] > stamp(now()-timedelta(seconds=lease_seconds))))
        if row is None or not row["enabled"] or (not force and row["next_run"]>current) or (row["lease_until"] and row["lease_until"]>current) or legacy_active:
            c.execute("ROLLBACK"); return None
        cur=c.execute("UPDATE jobs SET lease_owner=?,lease_until=?,running_since=?,running_token=?,attempts=attempts+1,last_started=? WHERE name=? AND (lease_until IS NULL OR lease_until<=?) AND (running_token IS NULL OR (running_since IS NOT NULL AND running_since<=?))",(owner,expiry,current,owner,current,name,current,stamp(now()-timedelta(seconds=lease_seconds))))
        if cur.rowcount!=1: c.execute("ROLLBACK"); return None
        c.execute("COMMIT"); return owner
    except Exception:
        try:c.execute("ROLLBACK")
        except sqlite3.Error:pass
        raise
    finally:c.close()
def finish(name,owner,code,summary,started):
    finished=now(); c=connect()
    try:
        c.execute("BEGIN IMMEDIATE")
        cur=c.execute("UPDATE jobs SET last_run=?,last_exit_code=?,last_summary=?,next_run=?,lease_owner=NULL,lease_until=NULL,running_since=NULL,running_token=NULL WHERE name=? AND lease_owner=? AND running_token=?",(stamp(finished),code,summary[-3000:],stamp(finished+timedelta(seconds=int(JOBS[name]["interval"]))),name,owner,owner))
        if cur.rowcount!=1: raise RuntimeError("Lease ownership was lost; refusing to overwrite another runner's state.")
        c.execute("INSERT INTO run_events(job_name,started_at,finished_at,exit_code,summary) VALUES(?,?,?,?,?)",(name,stamp(started),stamp(finished),code,summary[-3000:]))
        c.execute("COMMIT")
    except Exception:
        try:c.execute("ROLLBACK")
        except sqlite3.Error:pass
        raise
    finally:c.close()
    log({"job":name,"started_at":stamp(started),"finished_at":stamp(finished),"exit_code":code,"summary":summary[-3000:]})
def run_job(name,force=True):
    owner=claim(name,force=force)
    if owner is None:
        print(f"{name}: skipped (not due, disabled, or already leased)"); return 0
    started=now()
    try:
        cfg=JOBS[name]; argv=cfg.get("argv")
        if not isinstance(argv,list) or not argv or not all(isinstance(x,str) for x in argv): raise ValueError("Invalid allowlisted argv configuration.")
        retryable = name in {"health_check", "verify_tests", "self_repair_audit", "repair_advisor"}
        max_attempts = 2 if retryable else 1
        attempt_outputs = []
        for attempt in range(1, max_attempts + 1):
            try:
                p=subprocess.run(argv,cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=int(cfg.get("timeout",120)),shell=False)
                code=p.returncode
                attempt_output=p.stdout or ""
            except subprocess.TimeoutExpired:
                code=124
                attempt_output="Timed out."
            except Exception as e:
                code=1
                attempt_output=f"{type(e).__name__}: {e}"
            attempt_outputs.append(f"Attempt {attempt}/{max_attempts}: exit={code}\n{attempt_output}")
            if code == 0 or attempt == max_attempts:
                break
            time.sleep(5)
        output="\n\n".join(attempt_outputs)
    except Exception as e:
        code=1
        output=f"{type(e).__name__}: {e}"
    finish(name,owner,code,output.strip(),started)
    print(f"{name}: exit={code}; finished={stamp()}")
    return code
def status(_):
    c=connect()
    try: rows=c.execute("SELECT * FROM jobs ORDER BY name").fetchall()
    finally:c.close()
    print(json.dumps([dict(r) for r in rows],indent=2))
def once(a):
    names=[a.job] if a.job else list(JOBS)
    return max((run_job(n,force=True) for n in names),default=0)
def daemon(a):
    print(f"Coop lease scheduler started. DB={DB}; poll={a.poll_seconds}s. Ctrl-C to stop.")
    log({"event":"scheduler_started","at":stamp(),"poll_seconds":a.poll_seconds})
    try:
        while True:
            c=connect()
            try: due=[r[0] for r in c.execute("SELECT name FROM jobs WHERE enabled=1 AND next_run<=? AND (lease_until IS NULL OR lease_until<=?) ORDER BY next_run",(stamp(),stamp())).fetchall()]
            finally:c.close()
            failures = []
            for name in due:
                try:
                    code = run_job(name, force=False)
                    if code not in (None, 0):
                        failures.append({"job": name, "exit_code": code})
                except Exception as exc:
                    failure = {"job": name,
                               "error": f"{type(exc).__name__}: {exc}"}
                    failures.append(failure)
                    try:
                        log({"event": "scheduler_job_exception",
                             "at": stamp(), **failure})
                    except Exception as log_exc:
                        print(f"Scheduler error logging failed: {log_exc}",
                              file=sys.stderr)
            if failures:
                try:
                    log({"event": "scheduler_cycle_failed",
                         "at": stamp(), "failures": failures})
                except Exception as log_exc:
                    print(f"Scheduler cycle log failed: {log_exc}",
                          file=sys.stderr)
                print(f"Scheduler cycle failures: {failures}",
                      file=sys.stderr)
            time.sleep(max(5,a.poll_seconds))
    except KeyboardInterrupt:
        log({"event":"scheduler_stopped","at":stamp()}); print("Coop background scheduler stopped.")
def main():
    p=argparse.ArgumentParser(description=__doc__); s=p.add_subparsers(dest="cmd",required=True)
    s.add_parser("status").set_defaults(fn=status)
    x=s.add_parser("once"); x.add_argument("--job",choices=sorted(JOBS)); x.set_defaults(fn=once)
    x=s.add_parser("run"); x.add_argument("--poll-seconds",type=int,default=30); x.set_defaults(fn=daemon)
    a=p.parse_args()
    if a.cmd=="run" and a.poll_seconds<5:p.error("--poll-seconds must be at least 5")
    result=a.fn(a); raise SystemExit(result if isinstance(result,int) else 0)
if __name__=="__main__":main()
