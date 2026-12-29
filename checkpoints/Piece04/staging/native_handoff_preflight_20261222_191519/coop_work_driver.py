#!/usr/bin/env python3
"""Coop work driver: payout-gated task queue and approved Android browser launch."""
from __future__ import annotations
import argparse, json, os, sqlite3, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ALLOWED = {'earnie.online','www.earnie.online','prolific.com','www.prolific.com','usertesting.com','www.usertesting.com','outlier.ai','www.outlier.ai','dataannotation.tech','www.dataannotation.tech','appen.com','www.appen.com','cloudresearch.com','www.cloudresearch.com','connect.cloudresearch.com','account.cloudresearch.com'}
PAYOUTS = {'paypal','cash_app','electronic_check'}
TIMINGS = {'per_task','daily','weekly','biweekly','monthly','unknown'}
APP = Path(os.environ.get('COOP_APP_ROOT', str(Path(__file__).resolve().parent)))
DB = Path(os.environ.get('COOP_WORK_DB', str(Path.home()/'.coop'/'work_driver.sqlite3')))
LOG = Path(os.environ.get('COOP_WORK_LOG', str(Path.home()/'.coop'/'work_driver.jsonl')))

def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def validate_url(url):
    p=urlparse(url)
    if p.scheme!='https' or not p.hostname: raise ValueError('Only HTTPS URLs are allowed.')
    if p.hostname.lower() not in ALLOWED: raise ValueError('Site is not on Coop approved gig-platform allowlist.')
    if p.username or p.password: raise ValueError('Credential-bearing URLs are forbidden.')
    return url

def connect():
    DB.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS work_orders(
      id INTEGER PRIMARY KEY, platform TEXT NOT NULL, title TEXT NOT NULL, url TEXT NOT NULL,
      details TEXT NOT NULL DEFAULT '', rate TEXT NOT NULL DEFAULT '', payout_method TEXT NOT NULL DEFAULT 'unknown',
      payout_timing TEXT NOT NULL DEFAULT 'unknown', fees TEXT NOT NULL DEFAULT 'unknown',
      eligibility TEXT NOT NULL DEFAULT 'unknown', terms_reviewed INTEGER NOT NULL DEFAULT 0,
      status TEXT NOT NULL DEFAULT 'candidate', evidence TEXT NOT NULL DEFAULT '',
      created_at TEXT NOT NULL, updated_at TEXT NOT NULL)""")
    c.commit(); return c

def log(event, row_id=None, note=''):
    LOG.parent.mkdir(parents=True,exist_ok=True)
    with LOG.open('a',encoding='utf-8') as f: f.write(json.dumps({'time_utc':now(),'event':event,'work_order_id':row_id,'note':note},ensure_ascii=False)+'\n')
    try: os.chmod(LOG,0o600)
    except OSError: pass

def add(a):
    validate_url(a.url)
    if not a.platform.strip() or not a.title.strip(): raise ValueError('Platform and title cannot be blank.')
    c=connect()
    try:
        with c:
            cur=c.execute('INSERT INTO work_orders(platform,title,url,details,rate,payout_method,payout_timing,fees,eligibility,terms_reviewed,status,evidence,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (a.platform.strip(),a.title.strip(),a.url,a.details or '',a.rate or '',a.payout_method,a.payout_timing,a.fees,a.eligibility,int(a.terms_reviewed),'candidate','',now(),now()))
        log('candidate_added',cur.lastrowid,'Candidate only; availability/payment not independently verified')
        print(f'Added candidate #{cur.lastrowid}. It is NOT approved or confirmed paid.')
        return 0
    finally: c.close()

def list_orders(a):
    c=connect()
    try:
        rows=c.execute('SELECT * FROM work_orders ORDER BY id DESC LIMIT ?', (a.limit,)).fetchall()
        if not rows: print('No work orders yet. Use `coop-work add` after checking a real task.'); return 0
        for r in rows:
            print(f"#{r['id']} | {r['status']} | {r['platform']} | {r['title']} | payout={r['payout_method']}/{r['payout_timing']} | rate={r['rate'] or 'unknown'}")
            print('  '+r['url'])
            if r['evidence']: print('  evidence:',r['evidence'])
        return 0
    finally: c.close()

def approve(a):
    c=connect()
    try:
        r=c.execute('SELECT * FROM work_orders WHERE id=?',(a.id,)).fetchone()
        if not r: print('ERROR: work order not found',file=sys.stderr); return 2
        if r['status'] not in ('candidate','needs_review'): print('ERROR: only a candidate can be approved',file=sys.stderr); return 2
        issues=[]
        if a.payout_method not in PAYOUTS: issues.append('payout method must be PayPal, Cash App, or electronic check')
        if a.payout_timing not in TIMINGS or a.payout_timing=='unknown': issues.append('payout timing must be confirmed')
        if not a.rate.strip(): issues.append('compensation/rate must be stated')
        if a.fees!='none': issues.append('fees must be explicitly confirmed as none')
        if a.eligibility!='confirmed': issues.append('eligibility must be confirmed')
        if not a.terms_reviewed: issues.append('platform/task terms must be reviewed')
        if issues:
            print('NOT APPROVED — resolve these gates:')
            for issue in issues: print('- '+issue)
            return 2
        with c:
            c.execute("UPDATE work_orders SET payout_method=?,payout_timing=?,rate=?,fees=?,eligibility=?,terms_reviewed=1,status='approved',updated_at=? WHERE id=?",(a.payout_method,a.payout_timing,a.rate,a.fees,a.eligibility,now(),a.id))
        log('owner_approved',a.id,'Owner confirmed payout, rate, no fees, eligibility, and terms')
        print(f'Work order #{a.id} approved for browser launch. This does not mean a platform has assigned a task.')
        return 0
    finally: c.close()

def launch(a):
    c=connect()
    try:
        r=c.execute('SELECT * FROM work_orders WHERE id=?',(a.id,)).fetchone()
        if not r: print('ERROR: work order not found',file=sys.stderr); return 2
        if r['status'] not in ('approved','opened'): print('BLOCKED: order must pass payout/eligibility approval before launch',file=sys.stderr); return 2
        validate_url(r['url'])
        helper=APP/'coop_browser_control.py'
        if helper.is_file(): cmd=[sys.executable,str(helper),'open',r['url']]
        else:
            import shutil as _sh
            termux=_sh.which('termux-open-url'); am=_sh.which('am')
            if termux: cmd=[termux,r['url']]
            elif am: cmd=[am,'start','-a','android.intent.action.VIEW','-d',r['url']]
            else: print('ERROR: no Android URL launcher found; run inside Termux on Android',file=sys.stderr); return 2
        p=subprocess.run(cmd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=25)
        if p.returncode: print(p.stdout[-1200:],file=sys.stderr); return 2
        with c: c.execute("UPDATE work_orders SET status='opened',updated_at=? WHERE id=?",(now(),a.id))
        log('approved_site_open_requested',a.id,'Android launcher accepted; page/task availability not verified')
        print(f"Coop opened the approved platform for work order #{a.id}.")
        print('This launch does not submit work or confirm earnings.')
        return 0
    finally: c.close()

def record(a, status):
    c=connect()
    try:
        r=c.execute('SELECT status FROM work_orders WHERE id=?',(a.id,)).fetchone()
        if not r: print('ERROR: work order not found',file=sys.stderr); return 2
        allowed={'started':{'opened','started'},'submitted':{'started','opened'},'completed':{'submitted','completed'}}
        if r['status'] not in allowed[status]: print(f"BLOCKED: cannot record {status} from current status {r['status']}",file=sys.stderr); return 2
        note=a.evidence.strip()
        if len(note)<8: print('ERROR: provide a meaningful evidence note (8+ characters)',file=sys.stderr); return 2
        with c: c.execute('UPDATE work_orders SET status=?,evidence=?,updated_at=? WHERE id=?',(status,note,now(),a.id))
        log('owner_recorded_'+status,a.id,note)
        print(f'Work order #{a.id} recorded as {status} based on your evidence note. Coop has not independently verified the external action or payment.')
        return 0
    finally: c.close()

def main():
    p=argparse.ArgumentParser(description=__doc__); s=p.add_subparsers(dest='cmd',required=True)
    x=s.add_parser('add'); x.add_argument('--platform',required=True); x.add_argument('--title',required=True); x.add_argument('--url',required=True); x.add_argument('--details',default=''); x.add_argument('--rate',default=''); x.add_argument('--payout-method',choices=sorted(PAYOUTS|{'unknown'}),default='unknown'); x.add_argument('--payout-timing',choices=sorted(TIMINGS),default='unknown'); x.add_argument('--fees',choices=['none','yes','unknown'],default='unknown'); x.add_argument('--eligibility',choices=['confirmed','unknown','not_eligible'],default='unknown'); x.add_argument('--terms-reviewed',action='store_true'); x.set_defaults(fn=add)
    x=s.add_parser('list'); x.add_argument('--limit',type=int,default=20); x.set_defaults(fn=list_orders)
    x=s.add_parser('approve'); x.add_argument('--id',type=int,required=True); x.add_argument('--payout-method',choices=sorted(PAYOUTS),required=True); x.add_argument('--payout-timing',choices=sorted(TIMINGS),required=True); x.add_argument('--rate',required=True); x.add_argument('--fees',choices=['none'],required=True); x.add_argument('--eligibility',choices=['confirmed'],required=True); x.add_argument('--terms-reviewed',action='store_true',required=True); x.set_defaults(fn=approve)
    x=s.add_parser('launch'); x.add_argument('--id',type=int,required=True); x.set_defaults(fn=launch)
    for cmd in ('started','submitted','completed'):
        x=s.add_parser(cmd); x.add_argument('--id',type=int,required=True); x.add_argument('--evidence',required=True); x.set_defaults(fn=lambda a, status=cmd:record(a,status))
    a=p.parse_args()
    if getattr(a,'limit',1)<1 or getattr(a,'limit',1)>100: p.error('--limit must be 1..100')
    try: return a.fn(a)
    except Exception as e: print('ERROR:',e,file=sys.stderr); return 2
if __name__=='__main__': raise SystemExit(main())
