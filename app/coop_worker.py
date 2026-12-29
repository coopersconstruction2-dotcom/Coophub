#!/usr/bin/env python3
"""Coop's local opportunity tracker and approval ledger. No network actions."""
import argparse, hashlib, json, os, re, sqlite3, sys
from datetime import date, datetime, timezone
from urllib.parse import urlparse

DB = os.environ.get(
    'COOP_WORKER_DB',
    os.path.join(os.path.dirname(os.path.abspath(__file__)), 'coop_worker.sqlite3')
)
STATUSES = {'researched','qualified','drafted','approved','sent_unconfirmed','replied','agreed','delivered','invoiced','paid_confirmed','rejected','closed'}
ACTIONS = {'send_email','submit_proposal','publish_content','issue_invoice','other_external_action'}

class ClosingConnection(sqlite3.Connection):
    """Preserve transaction context behavior and close handles on exit."""
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()

def connect():
    c=sqlite3.connect(DB, factory=ClosingConnection); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c

def init_db():
    with connect() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS leads(
          id INTEGER PRIMARY KEY, name TEXT NOT NULL, norm_name TEXT NOT NULL,
          domain TEXT NOT NULL DEFAULT '', source_url TEXT NOT NULL, checked_on TEXT NOT NULL,
          service TEXT NOT NULL DEFAULT '', price_cents INTEGER, status TEXT NOT NULL,
          contact TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
          created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
          UNIQUE(norm_name,domain));
        CREATE TABLE IF NOT EXISTS approvals(
          id INTEGER PRIMARY KEY, lead_id INTEGER NOT NULL REFERENCES leads(id),
          action TEXT NOT NULL, destination TEXT NOT NULL, payload_json TEXT NOT NULL,
          payload_sha256 TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
          created_at TEXT NOT NULL, approved_at TEXT, execution_status TEXT NOT NULL DEFAULT 'not_executed',
          execution_note TEXT NOT NULL DEFAULT '');
        CREATE TABLE IF NOT EXISTS events(
          id INTEGER PRIMARY KEY, lead_id INTEGER REFERENCES leads(id), event TEXT NOT NULL,
          detail TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL);
        ''')

def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def norm(s): return re.sub(r'[^a-z0-9]+',' ',s.lower()).strip()
def clean_domain(domain, url):
    d=(domain or '').strip().lower()
    if not d and url: d=urlparse(url).netloc.lower()
    return d.removeprefix('www.').split(':')[0]
def event(lead_id, name, detail=''):
    with connect() as c: c.execute('INSERT INTO events(lead_id,event,detail,created_at) VALUES(?,?,?,?)',(lead_id,name,detail,now()))

def add_lead(a):
    if not a.source_url.startswith(('https://','http://')): raise ValueError('source-url must be an http(s) URL')
    date.fromisoformat(a.checked)
    if a.status not in STATUSES: raise ValueError('invalid status')
    domain=clean_domain(a.domain,a.source_url); n=norm(a.name)
    if not n: raise ValueError('name is required')
    ts=now()
    try:
        with connect() as c:
            cur=c.execute('''INSERT INTO leads(name,norm_name,domain,source_url,checked_on,service,price_cents,status,contact,notes,created_at,updated_at)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',(a.name,n,domain,a.source_url,a.checked,a.service,a.price_cents,a.status,a.contact,a.notes,ts,ts))
            lid=cur.lastrowid
    except sqlite3.IntegrityError:
        print('DUPLICATE: same normalized business name and domain already exists; no second lead created.',file=sys.stderr); return 2
    event(lid,'lead_created',f'status={a.status}; source={a.source_url}; checked={a.checked}')
    print(f'Created lead #{lid}: {a.name} [{a.status}]'); return 0

def list_leads(_):
    with connect() as c: rows=c.execute('SELECT * FROM leads ORDER BY id').fetchall()
    if not rows: print('No leads yet. Use add-lead or seed-pilot.'); return
    for r in rows: print(f"#{r['id']} | {r['name']} | {r['status']} | ${((r['price_cents'] or 0)/100):.2f} | {r['source_url']} | checked {r['checked_on']}")

def create_approval_in_transaction(c, a):
    """Insert approval + request event using caller's existing transaction.

    Caller owns BEGIN/COMMIT/ROLLBACK. This function never opens a connection
    and never commits, preserving atomicity with the caller's lookup.
    """
    lead=c.execute('SELECT id FROM leads WHERE id=?',(a.lead_id,)).fetchone()
    if not lead: raise ValueError('lead id does not exist')
    payload={'destination':a.destination,'subject':a.subject,'body':a.body}
    raw=json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False)
    digest=hashlib.sha256(raw.encode()).hexdigest()
    cur=c.execute('INSERT INTO approvals(lead_id,action,destination,payload_json,payload_sha256,status,created_at) VALUES(?,?,?,?,?,?,?)',(a.lead_id,a.action,a.destination,raw,digest,'pending',now()))
    rid=cur.lastrowid
    c.execute('INSERT INTO events(lead_id,event,detail,created_at) VALUES(?,?,?,?)',(a.lead_id,'approval_requested',f'request_id={rid}; action={a.action}; sha256={digest}',now()))
    return rid


def create_approval(a):
    """Backward-compatible public API; retains its own connection behavior."""
    with connect() as c:
        rid=create_approval_in_transaction(c,a)
        payload={'destination':a.destination,'subject':a.subject,'body':a.body}
        raw=json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False)
        digest=hashlib.sha256(raw.encode()).hexdigest()
    print(f'Approval request #{rid} created (PENDING; not sent).'); print(f'Payload SHA-256: {digest}'); print('Review exact destination, subject, and body before approving.')

def list_approvals(_):
    with connect() as c: rows=c.execute('SELECT * FROM approvals ORDER BY id').fetchall()
    if not rows: print('No approval requests.'); return
    for r in rows:
        print(f"#{r['id']} lead=#{r['lead_id']} action={r['action']} status={r['status']} execution={r['execution_status']}\n  destination={r['destination']}\n  sha256={r['payload_sha256']}\n  payload={r['payload_json']}")

def approve(a):
    with connect() as c:
        r=c.execute('SELECT * FROM approvals WHERE id=?',(a.request_id,)).fetchone()
        if not r: raise ValueError('request id not found')
        if r['status']!='pending': raise ValueError('request is not pending; approval is one-time')
        if r['payload_sha256'] != a.confirm_hash: raise ValueError('HASH MISMATCH: payload was not approved; request unchanged')
        c.execute("UPDATE approvals SET status='approved',approved_at=? WHERE id=?",(now(),a.request_id))
        c.execute('INSERT INTO events(lead_id,event,detail,created_at) VALUES(?,?,?,?)',(r['lead_id'],'owner_approved',f"request_id={a.request_id}; sha256={a.confirm_hash}",now()))
    print(f'Approval recorded for request #{a.request_id}. No message was sent; no external action was executed.')

def seed_pilot(_):
    class A: pass
    a=A(); a.name='Commissary Dallas'; a.domain='commissarydallas.com'; a.source_url='https://commissarydallas.com'; a.checked='2026-10-21'; a.service='3 custom social captions; one revision'; a.price_cents=3000; a.status='sent_unconfirmed'; a.contact='info@commissarydallas.com'; a.notes='One outreach attempt submitted via Outlook; no delivery receipt observed. Do not resend automatically.'
    try: return add_lead(a)
    except ValueError as e: print(str(e),file=sys.stderr); return 1

def main():
    p=argparse.ArgumentParser(description='Coop local opportunity tracker (offline; no external actions)'); sub=p.add_subparsers(dest='cmd',required=True)
    sub.add_parser('init').set_defaults(fn=lambda a:(init_db(),print(f'Database ready: {DB}')))
    x=sub.add_parser('add-lead'); x.add_argument('--name',required=True); x.add_argument('--domain',default=''); x.add_argument('--source-url',required=True); x.add_argument('--checked',required=True); x.add_argument('--service',default=''); x.add_argument('--price-cents',type=int); x.add_argument('--status',default='researched'); x.add_argument('--contact',default=''); x.add_argument('--notes',default=''); x.set_defaults(fn=add_lead)
    sub.add_parser('list').set_defaults(fn=list_leads)
    x=sub.add_parser('approval-create'); x.add_argument('--lead-id',type=int,required=True); x.add_argument('--action',choices=sorted(ACTIONS),required=True); x.add_argument('--destination',required=True); x.add_argument('--subject',default=''); x.add_argument('--body',required=True); x.set_defaults(fn=create_approval)
    sub.add_parser('approval-list').set_defaults(fn=list_approvals)
    x=sub.add_parser('approval-approve'); x.add_argument('--request-id',type=int,required=True); x.add_argument('--confirm-hash',required=True); x.set_defaults(fn=approve)
    sub.add_parser('seed-pilot').set_defaults(fn=seed_pilot)
    a=p.parse_args();
    if a.cmd!='init' and not os.path.exists(DB): init_db()
    try: result=a.fn(a); sys.exit(result if isinstance(result,int) else 0)
    except (ValueError,sqlite3.Error) as e: print(f'ERROR: {e}',file=sys.stderr); sys.exit(1)
if __name__=='__main__': main()
