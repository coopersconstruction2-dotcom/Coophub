"""Source-pinned transform for the existing coop_worker.py approval API."""
from __future__ import annotations
import hashlib
from pathlib import Path

EXPECTED_WORKER_SHA256 = "458fa8c1f9c918ab872a2df6621467ffc39b0d7884495d33b79fcf5eab9cc607"
OLD = '''def create_approval(a):
    with connect() as c:
        lead=c.execute('SELECT id FROM leads WHERE id=?',(a.lead_id,)).fetchone()
        if not lead: raise ValueError('lead id does not exist')
        payload={'destination':a.destination,'subject':a.subject,'body':a.body}
        raw=json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False)
        digest=hashlib.sha256(raw.encode()).hexdigest()
        cur=c.execute('INSERT INTO approvals(lead_id,action,destination,payload_json,payload_sha256,status,created_at) VALUES(?,?,?,?,?,?,?)',(a.lead_id,a.action,a.destination,raw,digest,'pending',now()))
        rid=cur.lastrowid
        c.execute('INSERT INTO events(lead_id,event,detail,created_at) VALUES(?,?,?,?)',(a.lead_id,'approval_requested',f'request_id={rid}; action={a.action}; sha256={digest}',now()))
    print(f'Approval request #{rid} created (PENDING; not sent).'); print(f'Payload SHA-256: {digest}'); print('Review exact destination, subject, and body before approving.')
'''
NEW = '''def create_approval_in_transaction(c, a):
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
'''

def transform(source: str) -> str:
    if source.count(OLD) != 1:
        raise ValueError("Expected exactly one byte-for-byte create_approval source anchor")
    return source.replace(OLD, NEW, 1)

def apply(path: Path) -> str:
    raw=path.read_bytes()
    actual=hashlib.sha256(raw).hexdigest()
    if actual != EXPECTED_WORKER_SHA256:
        raise ValueError(f"worker source hash mismatch: {actual}")
    updated=transform(raw.decode('utf-8'))
    compile(updated, str(path), 'exec')
    path.write_text(updated, encoding='utf-8')
    return hashlib.sha256(path.read_bytes()).hexdigest()
