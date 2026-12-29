#!/usr/bin/env python3
"""Evidence-linked learning journal for Coop. No autonomous external actions."""
import argparse, json, os, re, sqlite3
from datetime import datetime, timezone
DB = os.environ.get('COOP_WORKER_DB', 'coop_worker.sqlite3')
CATEGORIES = {'workflow','customer_feedback','sales_result','research_quality','mistake','policy','pricing','delivery','other'}

class ClosingConnection(sqlite3.Connection):
    """Preserve transaction semantics and close handles on context exit."""
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()

def connect():
    c=sqlite3.connect(DB, factory=ClosingConnection); c.row_factory=sqlite3.Row; return c

def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def init():
    with connect() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS observations(
          id INTEGER PRIMARY KEY, observed_at TEXT NOT NULL, category TEXT NOT NULL,
          project TEXT NOT NULL DEFAULT 'general', observation TEXT NOT NULL,
          source TEXT NOT NULL, source_url TEXT NOT NULL DEFAULT '',
          verified INTEGER NOT NULL DEFAULT 0, sensitivity TEXT NOT NULL DEFAULT 'ordinary',
          created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS lessons(
          id INTEGER PRIMARY KEY, observation_id INTEGER NOT NULL REFERENCES observations(id),
          lesson TEXT NOT NULL, confidence TEXT NOT NULL DEFAULT 'tentative',
          approved_for_reuse INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS feedback(
          id INTEGER PRIMARY KEY, target_type TEXT NOT NULL, target_id INTEGER NOT NULL,
          verdict TEXT NOT NULL, details TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS obs_project_category ON observations(project,category);
        CREATE INDEX IF NOT EXISTS lessons_reuse ON lessons(approved_for_reuse,confidence);
        ''')

def add_observation(a):
    if a.category not in CATEGORIES: raise ValueError('invalid category')
    if a.verified and not a.source.strip(): raise ValueError('verified observations require a source description')
    if a.sensitivity not in {'ordinary','private','sensitive'}: raise ValueError('invalid sensitivity')
    # Never save sensitive personal/customer information into reusable learning notes.
    if a.sensitivity == 'sensitive': raise ValueError('sensitive records are blocked from this learning journal; use a redacted summary')
    with connect() as c:
        cur=c.execute('INSERT INTO observations(observed_at,category,project,observation,source,source_url,verified,sensitivity,created_at) VALUES(?,?,?,?,?,?,?,?,?)',
          (a.observed_at or now(),a.category,a.project,a.observation,a.source,a.source_url,int(a.verified),'ordinary',now()))
        oid=cur.lastrowid
    print(f'Observation #{oid} saved. It is evidence, not automatically a rule.')

def add_lesson(a):
    if a.confidence not in {'tentative','supported','high'}: raise ValueError('confidence must be tentative, supported, or high')
    with connect() as c:
        if not c.execute('SELECT id FROM observations WHERE id=?',(a.observation_id,)).fetchone(): raise ValueError('observation id not found')
        cur=c.execute('INSERT INTO lessons(observation_id,lesson,confidence,approved_for_reuse,created_at) VALUES(?,?,?,?,?)',(a.observation_id,a.lesson,a.confidence,int(a.approve_reuse),now()))
        lid=cur.lastrowid
    print(f'Lesson #{lid} saved, linked to observation #{a.observation_id}; reusable={bool(a.approve_reuse)}.')

def search(a):
    term='%'+a.query.strip().lower()+'%'
    with connect() as c:
        rows=c.execute('''SELECT o.id AS oid,o.project,o.category,o.observation,o.source,o.source_url,o.verified,l.id AS lid,l.lesson,l.confidence,l.approved_for_reuse
          FROM observations o LEFT JOIN lessons l ON l.observation_id=o.id
          WHERE lower(o.project) LIKE ? OR lower(o.category) LIKE ? OR lower(o.observation) LIKE ? OR lower(coalesce(l.lesson,'')) LIKE ?
          ORDER BY o.id DESC LIMIT ?''',(term,term,term,term,a.limit)).fetchall()
    if not rows: print('No matching learning records.'); return
    for r in rows:
        print(f"OBS #{r['oid']} [{r['project']} / {r['category']}] verified={bool(r['verified'])} source={r['source']} {r['source_url']}\n  Observation: {r['observation']}")
        if r['lid']: print(f"  LESSON #{r['lid']} confidence={r['confidence']} reusable={bool(r['approved_for_reuse'])}: {r['lesson']}")

def add_feedback(a):
    if a.verdict not in {'worked','partly_worked','failed','unclear'}: raise ValueError('invalid verdict')
    if a.target_type not in {'observation','lesson','draft','lead','workflow'}: raise ValueError('invalid target type')
    with connect() as c:
        c.execute('INSERT INTO feedback(target_type,target_id,verdict,details,created_at) VALUES(?,?,?,?,?)',(a.target_type,a.target_id,a.verdict,a.details,now()))
    print('Feedback saved. It does not automatically change rules or authorize actions.')

def context(a):
    """Emit only approved, non-sensitive lessons for manual/model context."""
    with connect() as c:
        rows=c.execute('''SELECT o.project,o.category,o.observation,o.source,o.source_url,l.lesson,l.confidence
          FROM lessons l JOIN observations o ON o.id=l.observation_id
          WHERE l.approved_for_reuse=1 AND l.confidence IN ('supported','high') AND o.sensitivity='ordinary'
          AND (o.project=? OR o.project='general') ORDER BY l.id DESC LIMIT ?''',(a.project,a.limit)).fetchall()
    print(json.dumps([dict(r) for r in rows],ensure_ascii=False,indent=2))

def main():
    p=argparse.ArgumentParser(description='Coop evidence-linked learning journal (local; no external actions)'); s=p.add_subparsers(dest='cmd',required=True)
    s.add_parser('init').set_defaults(fn=lambda a:(init(),print(f'Learning tables ready in {DB}')))
    x=s.add_parser('observe'); x.add_argument('--category',required=True); x.add_argument('--project',default='general'); x.add_argument('--observation',required=True); x.add_argument('--source',required=True); x.add_argument('--source-url',default=''); x.add_argument('--observed-at',default=''); x.add_argument('--verified',action='store_true'); x.add_argument('--sensitivity',default='ordinary'); x.set_defaults(fn=add_observation)
    x=s.add_parser('lesson'); x.add_argument('--observation-id',type=int,required=True); x.add_argument('--lesson',required=True); x.add_argument('--confidence',default='tentative'); x.add_argument('--approve-reuse',action='store_true'); x.set_defaults(fn=add_lesson)
    x=s.add_parser('search'); x.add_argument('--query',required=True); x.add_argument('--limit',type=int,default=20); x.set_defaults(fn=search)
    x=s.add_parser('feedback'); x.add_argument('--target-type',required=True); x.add_argument('--target-id',type=int,required=True); x.add_argument('--verdict',required=True); x.add_argument('--details',default=''); x.set_defaults(fn=add_feedback)
    x=s.add_parser('context'); x.add_argument('--project',default='general'); x.add_argument('--limit',type=int,default=20); x.set_defaults(fn=context)
    a=p.parse_args()
    if a.cmd!='init' and not os.path.exists(DB): init()
    try: a.fn(a)
    except (ValueError,sqlite3.Error) as e: raise SystemExit(f'ERROR: {e}')
if __name__=='__main__': main()
