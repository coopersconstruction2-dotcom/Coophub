#!/usr/bin/env python3
"""Coop local starter: prospects, ranking, drafts, and outcome learning. No network actions."""
import argparse, csv, json, os, re, sqlite3, subprocess, sys, stat, base64
try:
    from cryptography.fernet import Fernet, InvalidToken
except ImportError:
    Fernet = None
    InvalidToken = Exception
from pathlib import Path
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parent
DB=Path(os.environ.get('COOP_WORKER_DATABASE', str(ROOT/'coop.sqlite3')))
KEY_FILE=Path(os.environ.get('COOP_WORKER_KEY_FILE', str(DB.parent/'private'/'worker.key')))
QUEUE=ROOT/'opportunity_queue.csv'
ENC_PREFIX='COOPENCv1:'

def _database_has_encrypted_payload():
    """Scan every table/column for Coop ciphertext; fail closed on DB errors."""
    if not DB.exists():
        return False
    try:
        uri = DB.resolve().as_uri() + '?mode=ro'
        with sqlite3.connect(uri, uri=True, timeout=2) as c:
            tables = [r[0] for r in c.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )]
            for table in tables:
                quoted_table = '"' + table.replace('"', '""') + '"'
                columns = [r[1] for r in c.execute(f'PRAGMA table_info({quoted_table})')]
                for column in columns:
                    quoted_column = '"' + column.replace('"', '""') + '"'
                    row = c.execute(
                        f'SELECT 1 FROM {quoted_table} WHERE CAST({quoted_column} AS TEXT) LIKE ? LIMIT 1',
                        (ENC_PREFIX + '%',),
                    ).fetchone()
                    if row:
                        return True
        return False
    except Exception as exc:
        raise RuntimeError(
            'Refusing to create a new encryption key because the existing Coop database '
            'could not be safely checked. Preserve the database and restore/verify the '
            'original key before continuing.'
        ) from exc


def cipher():
    if Fernet is None:
        raise RuntimeError('Encryption requires the cryptography package. Install it with: python -m pip install -r requirements.txt')
    KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not KEY_FILE.exists():
        if _database_has_encrypted_payload():
            raise RuntimeError(
                'The Coop encryption key is missing but the existing database contains encrypted data. '
                'A replacement key would make that data unreadable. Restore the original key; '
                'no new key was created.'
            )
        key=Fernet.generate_key()
        fd=os.open(str(KEY_FILE), os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600)
        with os.fdopen(fd,'wb') as f: f.write(key)
    if os.name != 'nt':
        try: os.chmod(KEY_FILE,0o600)
        except OSError: pass
    return Fernet(KEY_FILE.read_bytes().strip())
def encrypt(value):
    if value is None: return None
    value=str(value)
    if value.startswith(ENC_PREFIX): return value
    return ENC_PREFIX + cipher().encrypt(value.encode('utf-8')).decode('ascii')

def decrypt(value):
    if value is None: return None
    value=str(value)
    if not value.startswith(ENC_PREFIX): return value
    try: return cipher().decrypt(value[len(ENC_PREFIX):].encode('ascii')).decode('utf-8')
    except Exception as exc: raise RuntimeError('Encrypted data could not be opened. Check that the original private key file is present and unchanged.') from exc

def encrypt_existing_rows(c):
    # Encrypt legacy plaintext without losing original values; each field is idempotent.
    tables={
      'memory':['topic','content','source'],
      'drafts':['subject','body'],
      'outcomes':['evidence','lesson'],
      'notes':['note','source'],
    }
    for table,fields in tables.items():
        try: rows=c.execute(f"SELECT id,{','.join(fields)} FROM {table}").fetchall()
        except sqlite3.OperationalError: continue
        for row in rows:
            updates=[]; values=[]
            for field in fields:
                value=row[field]
                if value is not None and not str(value).startswith(ENC_PREFIX):
                    updates.append(f'{field}=?'); values.append(encrypt(value))
            if updates: c.execute(f"UPDATE {table} SET {','.join(updates)} WHERE id=?", (*values,row['id']))

class ClosingConnection(sqlite3.Connection):
    """SQLite context manager that also closes the handle on exit."""
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()

def connect():
    c=sqlite3.connect(DB, factory=ClosingConnection); c.row_factory=sqlite3.Row; return c

def init():
    with connect() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS prospects(id INTEGER PRIMARY KEY, name TEXT UNIQUE, website TEXT, source_url TEXT, contact_route TEXT, fit_evidence TEXT, unknowns TEXT, status TEXT, already_contacted INTEGER DEFAULT 0, paid_buyer_confirmed INTEGER DEFAULT 0, score INTEGER DEFAULT 0, tier TEXT DEFAULT '', last_updated TEXT);
        CREATE TABLE IF NOT EXISTS notes(id INTEGER PRIMARY KEY, prospect_id INTEGER, kind TEXT, note TEXT, source TEXT, verified INTEGER DEFAULT 0, created_at TEXT);
        CREATE TABLE IF NOT EXISTS drafts(id INTEGER PRIMARY KEY, prospect_id INTEGER, channel TEXT, recipient TEXT, subject TEXT, body TEXT, status TEXT DEFAULT 'draft_only', created_at TEXT);
        CREATE TABLE IF NOT EXISTS outcomes(id INTEGER PRIMARY KEY, prospect_id INTEGER, outcome TEXT, evidence TEXT, lesson TEXT, verified INTEGER DEFAULT 0, created_at TEXT);
        CREATE TABLE IF NOT EXISTS memory(id INTEGER PRIMARY KEY, topic TEXT NOT NULL, content TEXT NOT NULL, source TEXT NOT NULL DEFAULT '', verified INTEGER DEFAULT 0, active INTEGER DEFAULT 1, created_at TEXT, updated_at TEXT);
        ''')
        encrypt_existing_rows(c)

def seed():
    # Create the owner-only encryption key on first setup, not only after the first secret is saved.
    cipher()
    init(); added=0; updated=0
    with open(QUEUE,newline='',encoding='utf-8') as f: rows=list(csv.DictReader(f))
    with connect() as c:
        for r in rows:
            contacted=int(r['already_contacted'].strip().lower()=='true')
            paid=int(r['paid_buyer_confirmed'].strip().lower()=='true')
            old=c.execute('SELECT id FROM prospects WHERE lower(name)=lower(?)',(r['name'],)).fetchone()
            vals=(r['name'],r['website'],r['source_url'],r['contact_route'],r['fit_evidence'],r['unknowns'],r['status'],contacted,paid,datetime.now(timezone.utc).isoformat())
            if old:
                c.execute('UPDATE prospects SET website=?,source_url=?,contact_route=?,fit_evidence=?,unknowns=?,status=?,already_contacted=max(already_contacted,?),paid_buyer_confirmed=max(paid_buyer_confirmed,?),last_updated=? WHERE id=?', (r['website'],r['source_url'],r['contact_route'],r['fit_evidence'],r['unknowns'],r['status'],contacted,paid,vals[-1],old['id']))
                updated+=1
            else:
                c.execute('INSERT INTO prospects(name,website,source_url,contact_route,fit_evidence,unknowns,status,already_contacted,paid_buyer_confirmed,last_updated) VALUES(?,?,?,?,?,?,?,?,?,?)',vals); added+=1
    print(f'Coop ready. Added {added} records; refreshed {updated}. Local database: {DB.name}')

def rank_one(r):
    ev=(r['fit_evidence'] or '').lower(); score=0; reasons=[]
    if r['status']=='research_source': return 0,'NOT_A_PROSPECT','Directory/source only'
    if r['already_contacted']: return 0,'HOLD_NO_RESEND','Already contacted; no automatic resend'
    if any(k in ev for k in ('content creation','content partnerships','creator partnerships','creator collaborations')): score+=5; reasons.append('public page mentions content/creator collaboration')
    elif 'social links' in ev or 'promotional copy' in ev: score+=2; reasons.append('possible marketing fit only')
    if 'dallas' in ev: score+=2; reasons.append('Dallas-area fit')
    if r['contact_route']: score+=2; reasons.append('public contact route listed')
    tier='A_RESEARCH_FIRST' if score>=8 else 'B_RESEARCH' if score>=4 else 'C_LOW_EVIDENCE'
    if not r['paid_buyer_confirmed']: reasons.append('paid buyer status unconfirmed')
    return score,tier,'; '.join(reasons)

def opportunities(_):
    with connect() as c: rows=c.execute('SELECT * FROM prospects').fetchall()
    if not rows: print('No prospect records. Run: python coop.py setup'); return
    ranked=[]
    for r in rows:
        score,tier,why=rank_one(r); ranked.append((score,tier,r,why))
    ranked.sort(key=lambda x:(x[0],x[2]['name'].lower()),reverse=True)
    for score,tier,r,why in ranked:
        print(f"{tier} | {score:02} | {r['name']}\n  Source: {r['source_url']}\n  Contact: {r['contact_route'] or 'not verified'}\n  Reason: {why}\n  Unknown: {r['unknowns']}")

def draft(a):
    with connect() as c:
        r=c.execute('SELECT * FROM prospects WHERE lower(name)=lower(?)',(a.name,)).fetchone()
        if not r: raise SystemExit(f"Prospect '{a.name}' not found. Run: python coop.py opportunities")
        if r['already_contacted']:
            raise SystemExit('HOLD: this prospect is already marked contacted. Do not create a repeat pitch automatically; verify reply/status first.')
        subject=f"Small social-caption package for {r['name']}"
        body=(f"Hello {r['name']} team,\n\n"
              f"I offer a small, straightforward social-media writing package: three custom captions for $30, including one revision. I can tailor them to your brand and the information you approve, and agree on the exact scope and delivery date before beginning.\n\n"
              f"Would this be useful to your team, and do you currently consider paid freelance caption-writing help?\n\n"
              f"Thank you")
        cur=c.execute('INSERT INTO drafts(prospect_id,channel,recipient,subject,body,created_at) VALUES(?,?,?,?,?,?)',(r['id'],a.channel,r['contact_route'],encrypt(subject),encrypt(body),datetime.now(timezone.utc).isoformat()))
        did=cur.lastrowid
    print(f'Draft #{did} saved in the encrypted local database. NOT SENT. Review recipient, offer, and wording before any use.')

def list_drafts(_):
    with connect() as c: rows=c.execute('SELECT d.*,p.name FROM drafts d LEFT JOIN prospects p ON p.id=d.prospect_id ORDER BY d.id DESC').fetchall()
    if not rows: print('No drafts yet.'); return
    for r in rows:
        name=r['name'] or ('Local AI task' if r['channel']=='local' else 'Unlinked draft')
        print(f"#{r['id']} | {name} | {r['status']} | {r['recipient']} | {decrypt(r['subject'])}\n{decrypt(r['body'])}\n---")

def outcome(a):
    with connect() as c:
        p=c.execute('SELECT id FROM prospects WHERE lower(name)=lower(?)',(a.name,)).fetchone()
        if not p: raise SystemExit('Prospect not found; add it through the queue first.')
        c.execute('INSERT INTO outcomes(prospect_id,outcome,evidence,lesson,verified,created_at) VALUES(?,?,?,?,?,?)',(p['id'],a.outcome,encrypt(a.evidence),encrypt(a.lesson),int(a.verified),datetime.now(timezone.utc).isoformat()))
        c.execute('INSERT INTO notes(prospect_id,kind,note,source,verified,created_at) VALUES(?,?,?,?,?,?)',(p['id'],'outcome',encrypt(f"Outcome: {a.outcome}. Lesson: {a.lesson}"),encrypt(a.evidence),int(a.verified),datetime.now(timezone.utc).isoformat()))
        if a.outcome in {'replied','agreed','delivered','paid_confirmed','rejected'}:
            c.execute('UPDATE prospects SET status=?, already_contacted=1,last_updated=? WHERE id=?',(a.outcome,datetime.now(timezone.utc).isoformat(),p['id']))
    print('Outcome and lesson saved locally. Verified=' + str(a.verified) + '. Lessons are not treated as proven unless evidence supports them.')

def lessons(_):
    with connect() as c:
        rows=c.execute('SELECT p.name,o.outcome,o.evidence,o.lesson,o.verified,o.created_at FROM outcomes o JOIN prospects p ON p.id=o.prospect_id ORDER BY o.id DESC').fetchall()
    if not rows: print('No outcomes recorded yet. Coop learns as real outcomes are entered.'); return
    for r in rows: print(f"{r['name']} | {r['outcome']} | verified={bool(r['verified'])}\n Evidence: {decrypt(r['evidence'])}\n Lesson: {decrypt(r['lesson'])}\n")

def memory_add(a):
    init(); ts=datetime.now(timezone.utc).isoformat()
    with connect() as c:
        c.execute('INSERT INTO memory(topic,content,source,verified,active,created_at,updated_at) VALUES(?,?,?,?,?,?,?)',
                  (encrypt(a.topic),encrypt(a.content),encrypt(a.source),int(a.verified),1,ts,ts))
    print('Memory saved locally with encryption at rest.')

def memory_search(a):
    init()
    with connect() as c: rows=c.execute('SELECT * FROM memory WHERE active=1 ORDER BY id DESC').fetchall()
    query=a.query.casefold(); matches=[]
    for r in rows:
        topic,content,source=(decrypt(r['topic']),decrypt(r['content']),decrypt(r['source']))
        if query in topic.casefold() or query in content.casefold() or query in source.casefold():
            matches.append((r,topic,content,source))
    for r,topic,content,source in matches:
        print(f"#{r['id']} | {topic} | source={source} | verified={bool(r['verified'])}\n{content}\n---")
    if not matches: print('No matching memory found.')

def memory_export(a):
    init()
    with connect() as c: rows=c.execute('SELECT * FROM memory ORDER BY id').fetchall()
    payload=[]
    for r in rows:
        payload.append({k:(decrypt(r[k]) if k in {'topic','content','source'} else r[k]) for k in r.keys()})
    target=Path(a.file); target.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(str(target),os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
    with os.fdopen(fd,'w',encoding='utf-8') as f: json.dump(payload,f,ensure_ascii=False,indent=2)
    if os.name!='nt': os.chmod(target,0o600)
    print(f'Private plaintext backup exported to {target}. Keep it secure.')

def main():
    p=argparse.ArgumentParser(description='Coop local worker MVP; never sends messages or makes payments.')
    s=p.add_subparsers(dest='cmd',required=True)
    s.add_parser('setup',help='create local database and import starter prospect queue').set_defaults(fn=lambda a: seed())
    s.add_parser('opportunities',help='rank and show current prospects').set_defaults(fn=opportunities)
    x=s.add_parser('draft',help='create a local message draft only'); x.add_argument('--name',required=True); x.add_argument('--channel',default='email'); x.set_defaults(fn=draft)
    s.add_parser('drafts',help='show saved drafts').set_defaults(fn=list_drafts)
    x=s.add_parser('memory-add',help='save encrypted local memory'); x.add_argument('--topic',required=True); x.add_argument('--content',required=True); x.add_argument('--source',default='owner'); x.add_argument('--verified',action='store_true'); x.set_defaults(fn=memory_add)
    x=s.add_parser('memory-search',help='search decrypted local memory'); x.add_argument('--query',required=True); x.set_defaults(fn=memory_search)
    x=s.add_parser('memory-export',help='export a private plaintext backup'); x.add_argument('--file',required=True); x.set_defaults(fn=memory_export)
    x=s.add_parser('log-outcome',help='record actual reply/result for learning'); x.add_argument('--name',required=True); x.add_argument('--outcome',choices=['researched','contacted_unconfirmed','replied','agreed','delivered','invoiced','paid_confirmed','rejected','no_response','unknown'],required=True); x.add_argument('--evidence',required=True); x.add_argument('--lesson',required=True); x.add_argument('--verified',action='store_true'); x.set_defaults(fn=outcome)
    s.add_parser('lessons',help='show recorded outcomes and lessons').set_defaults(fn=lessons)
    a=p.parse_args();
    if a.cmd!='setup':
        if not DB.exists(): seed()
        else: init()
    a.fn(a)
if __name__=='__main__': main()
