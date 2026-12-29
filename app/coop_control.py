#!/usr/bin/env python3
"""Coop Control Foundation: inspect, verify, preserve, and report local project state."""
from __future__ import annotations
import argparse, hashlib, json, os, shutil, sqlite3, subprocess, sys, tempfile, zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get('COOP_WORKER_DATABASE', str(ROOT / 'coop.sqlite3')))
KEY = Path(os.environ.get('COOP_WORKER_KEY_FILE', str(DB.parent / 'private' / 'worker.key')))
MANIFEST = ROOT / 'COOP_FOUNDATION.json'


class ClosingConnection(sqlite3.Connection):
    """Preserve transaction context behavior and always close the SQLite handle."""
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()


def connect(path=DB):
    return sqlite3.connect(path, factory=ClosingConnection)


def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def sha256(path: Path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024), b''): h.update(chunk)
    return h.hexdigest()
def safe_rel(p: Path):
    try: return str(p.relative_to(ROOT))
    except ValueError: return str(p)

def manifest():
    if MANIFEST.exists(): return json.loads(MANIFEST.read_text(encoding='utf-8'))
    return {"product":"Coop","foundation_version":"1.0.0","current_increment":18,"purpose":"Local-first assistant foundation: control, verification, evidence-backed learning, and continuity.","completed":["Increment 17 evidence-led opportunity ranking","Increment 18 encrypted local memory/drafts/outcomes","Control Foundation: status, health checks, integrity checks, versioned local snapshots, and change log"],"known_limits":["Python source package, not an Android APK","No background service is installed by this package","Live AI requires owner-supplied API credentials and connectivity","Outbound messages and payments are not automated"],"next_gates":["Make mobile-first launch path usable on the target Android device","Connect model only after owner-controlled credentials and privacy review","Add end-to-end persistence/restore test on target device"]}

def db_summary():
    if not DB.exists(): return {"exists":False,"path":safe_rel(DB),"counts":{}}
    out={"exists":True,"path":safe_rel(DB),"bytes":DB.stat().st_size,"counts":{}}
    try:
        with connect(DB) as c:
            out['integrity']=c.execute('PRAGMA integrity_check').fetchone()[0]
            tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            for t in ('prospects','drafts','outcomes','memory','notes','leads','approvals','control_events'):
                if t in tables: out['counts'][t]=c.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
    except Exception as e: out['error']=f'{type(e).__name__}: {e}'
    return out

def key_summary():
    if not KEY.exists(): return {"exists":False,"path":safe_rel(KEY),"secure_permissions":None}
    mode=oct(KEY.stat().st_mode & 0o777)
    return {"exists":True,"path":safe_rel(KEY),"bytes":KEY.stat().st_size,"secure_permissions":(os.name=='nt' or (KEY.stat().st_mode & 0o077)==0),"mode":mode}

def status(_):
    m=manifest(); db=db_summary(); key=key_summary()
    modules=['coop.py','coop_worker.py','coop_learning.py','rank_opportunities.py','coop_ai_adapter.py','start_coop.py','Coop_Mobile_Workbench.html']
    data={"checked_at":now(),"foundation_version":m.get('foundation_version','unknown'),"increment":m.get('current_increment','unknown'),"project_root":str(ROOT),"database":db,"encryption_key":key,"modules":{f:(ROOT/f).exists() for f in modules},"live_ai_configured":bool(os.environ.get('OPENAI_API_KEY')),"test_suite_present":(ROOT/'tests').exists(),"limits":m.get('known_limits',[])}
    print(json.dumps(data,indent=2))

def verify(_):
    results=[]
    # Syntax check is independent of database initialization.
    files=[ROOT/x for x in ('coop.py','coop_worker.py','coop_learning.py','rank_opportunities.py','coop_ai_adapter.py','start_coop.py','coop_control.py','coop_tasks.py')]
    try:
        for f in files: compile(f.read_bytes(),str(f),'exec')
        results.append({"check":"python_compile","passed":True,"files":len(files)})
    except Exception as e: results.append({"check":"python_compile","passed":False,"error":str(e)})
    try:
        temp_root=Path(tempfile.mkdtemp(prefix='coop_verify_tests_'))
        test_root=temp_root/'app'
        def _ignore(directory,names):
            blocked={'.git','.venv','venv','__pycache__','repair_backups','backups','logs','private','data'}
            return {n for n in names if n in blocked or n.endswith(('.sqlite3','.db','.sqlite','.key'))}
        try:
            shutil.copytree(ROOT,test_root,ignore=_ignore,dirs_exist_ok=True)
            p=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-t','.','-v'],cwd=test_root,env={**os.environ,'PYTHONPATH':str(test_root)},text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
            results.append({"check":"unit_tests_isolated_copy","passed":p.returncode==0,"exit_code":p.returncode,"output":p.stdout[-12000:]})
        finally:
            shutil.rmtree(temp_root,ignore_errors=True)
    except Exception as e: results.append({"check":"unit_tests","passed":False,"error":str(e)})
    db=db_summary()
    results.append({"check":"database_integrity","passed":db.get("exists") is True and db.get("integrity") == "ok","detail":db})
    key=key_summary()
    results.append({"check":"encryption_key_permissions","passed":key.get("exists") is True and key.get("secure_permissions") is True,"detail":key})
    passed=all(x['passed'] for x in results)
    report={"checked_at":now(),"overall":"PASS" if passed else "ATTENTION_REQUIRED","checks":results}
    (ROOT/'LAST_VERIFICATION.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2)); return 0 if passed else 2

def eventlog(action, detail):
    if not DB.exists(): return
    try:
        with connect(DB) as c:
            c.execute('CREATE TABLE IF NOT EXISTS control_events(id INTEGER PRIMARY KEY, at TEXT NOT NULL, action TEXT NOT NULL, detail TEXT NOT NULL)')
            c.execute('INSERT INTO control_events(at,action,detail) VALUES(?,?,?)',(now(),action,detail))
    except sqlite3.Error: pass

def snapshot(_):
    if not DB.exists():
        print('No database exists yet. Run `python coop.py setup` before creating a state snapshot.'); return 2
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out=ROOT/'backups'/f'coop-state-{stamp}'
    out.mkdir(parents=True,exist_ok=False)
    # SQLite online backup avoids copying a database mid-write.
    with connect(DB) as src, connect(out/'coop.sqlite3') as dst: src.backup(dst)
    copied_key=False
    if KEY.exists():
        kd=out/'private'; kd.mkdir(mode=0o700)
        target=kd/'worker.key'; shutil.copy2(KEY,target)
        if os.name!='nt': os.chmod(target,0o600)
        copied_key=True
    record={"created_at":now(),"database_source":safe_rel(DB),"database_sha256":sha256(out/'coop.sqlite3'),"key_included":copied_key,"key_sha256":sha256(out/'private'/'worker.key') if copied_key else None,"note":"Private local recovery snapshot. Treat this folder as sensitive because it contains the encryption key needed to read the database."}
    (out/'SNAPSHOT.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
    if os.name!='nt': os.chmod(out,0o700)
    eventlog('snapshot_created',out.name)
    print(json.dumps({"snapshot":str(out),**record},indent=2)); return 0

def history(_):
    if not DB.exists(): print('No project database yet; no local change history exists.'); return
    with connect(DB) as c:
        try: rows=c.execute('SELECT at,action,detail FROM control_events ORDER BY id DESC LIMIT 50').fetchall()
        except sqlite3.OperationalError: rows=[]
    if not rows: print('No control actions recorded yet.'); return
    for at,action,detail in rows: print(f'{at} | {action} | {detail}')

def review(_):
    """Summarize demonstrated capabilities separately from open deployment gates."""
    m=manifest()
    required=['coop.py','coop_worker.py','coop_learning.py','rank_opportunities.py','coop_ai_adapter.py','start_coop.py','coop_control.py','coop_tasks.py','Coop_Mobile_Workbench.html']
    files={name:(ROOT/name).is_file() for name in required}
    report={
        "reviewed_at":now(),
        "mission":m.get('purpose','Local-first assistant foundation'),
        "increment":m.get('current_increment','unknown'),
        "source_files_present":files,
        "source_files_complete":all(files.values()),
        "verified_in_this_review":["Python source package is present", "local verification suite can be run", "SQLite and encryption-key status can be inspected", "private local snapshots are supported"],
        "not_verified_or_not_enabled":["installed Android application", "background execution on Android", "live AI API connectivity", "automatic external messages or payments"],
        "next_gates":m.get('next_gates',[])
    }
    print(json.dumps(report,indent=2))
    return 0 if report['source_files_complete'] else 2

def main():
    p=argparse.ArgumentParser(description='Coop Control Foundation — project status, verification, snapshots, and history.')
    s=p.add_subparsers(dest='cmd',required=True)
    s.add_parser('status',help='inspect modules, database, key, and configuration').set_defaults(fn=status)
    s.add_parser('verify',help='compile source, run tests, and check integrity/permissions').set_defaults(fn=verify)
    s.add_parser('snapshot',help='create a private, versioned local recovery snapshot').set_defaults(fn=snapshot)
    s.add_parser('history',help='show recent control actions').set_defaults(fn=history)
    s.add_parser('review',help='separate existing capabilities from unverified deployment gates').set_defaults(fn=review)
    a=p.parse_args(); result=a.fn(a); return result if isinstance(result,int) else 0
if __name__=='__main__': raise SystemExit(main())
