"""Additional isolated regressions for the existing V3.2 native handoff candidate.
Uses temporary SQLite databases and fake Coop APIs; never touches live Coop."""
import importlib.util
import json
import pathlib
import sqlite3
import sys
import tempfile
import unittest
import threading
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / 'src/coop_browser_handoff.py'
spec = importlib.util.spec_from_file_location('coop_browser_handoff_extra', SRC)
mod = importlib.util.module_from_spec(spec); sys.modules[spec.name] = mod; spec.loader.exec_module(mod)

class Core:
    def __init__(self, path): self.path = path
    def connect(self):
        c = sqlite3.connect(self.path); c.row_factory = sqlite3.Row; return c

class Worker:
    def __init__(self, path): self.path = path
    def connect(self):
        c = sqlite3.connect(self.path); c.row_factory = sqlite3.Row; return c
    def create_approval_in_transaction(self, c, a):
        payload = {'destination': a.destination, 'subject': a.subject, 'body': a.body}
        raw = json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
        import hashlib
        digest = hashlib.sha256(raw.encode()).hexdigest()
        if not c.execute('SELECT 1 FROM leads WHERE id=?', (a.lead_id,)).fetchone():
            raise ValueError('lead id does not exist')
        cur = c.execute("INSERT INTO approvals(lead_id,action,destination,payload_json,payload_sha256,status,created_at,execution_status) VALUES(?,?,?,?,?,'pending',CURRENT_TIMESTAMP,'not_executed')",
                        (a.lead_id, a.action, a.destination, raw, digest))
        rid = cur.lastrowid
        c.execute('INSERT INTO events(lead_id,event,detail,created_at) VALUES(?,?,?,CURRENT_TIMESTAMP)',
                  (a.lead_id, 'approval_requested', f'request_id={rid}; action={a.action}; sha256={digest}'))
        return rid
    def create_approval(self, a):
        # Legacy public API remains available and owns its own connection.
        with self.connect() as c:
            return self.create_approval_in_transaction(c, a)
    def approve(self, a):
        with self.connect() as c:
            r = c.execute('SELECT * FROM approvals WHERE id=?', (a.request_id,)).fetchone()
            if not r or r['status'] != 'pending' or r['payload_sha256'] != a.confirm_hash:
                raise ValueError('approval mismatch')
            c.execute("UPDATE approvals SET status='approved',approved_at=CURRENT_TIMESTAMP WHERE id=?", (a.request_id,))

class Driver:
    def validate_url(self, url):
        from urllib.parse import urlparse
        p = urlparse(url)
        if p.scheme != 'https' or p.hostname != 'surveys.allowed.test' or p.username or p.password:
            raise ValueError('URL not allowlisted')
        return url

class CrossBoundaryRegressionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cp = str(pathlib.Path(self.tmp.name) / 'coop.sqlite3')
        self.wp = str(pathlib.Path(self.tmp.name) / 'coop_worker.sqlite3')
        self.url = 'https://surveys.allowed.test/start?id=1'
        c = sqlite3.connect(self.cp)
        c.executescript('''CREATE TABLE prospects(id INTEGER PRIMARY KEY, source_url TEXT NOT NULL);
        CREATE TABLE assigned_tasks(id INTEGER PRIMARY KEY, status TEXT NOT NULL);
        CREATE TABLE coop_work_bindings(id INTEGER PRIMARY KEY, prospect_id INTEGER, task_id INTEGER,
        exact_url TEXT, tuple_sha256 TEXT, revoked INTEGER DEFAULT 0);''')
        c.execute('INSERT INTO prospects VALUES(7,?)', (self.url,))
        c.execute("INSERT INTO assigned_tasks VALUES(11,'queued')")
        c.execute('INSERT INTO coop_work_bindings VALUES(3,7,11,?,?,0)', (self.url, mod.tuple_digest(7,11,self.url)))
        c.commit(); c.close()
        w = sqlite3.connect(self.wp)
        w.executescript('''CREATE TABLE leads(id INTEGER PRIMARY KEY);
        CREATE TABLE approvals(id INTEGER PRIMARY KEY AUTOINCREMENT, lead_id INTEGER NOT NULL, action TEXT NOT NULL,
        destination TEXT NOT NULL, payload_json TEXT NOT NULL, payload_sha256 TEXT NOT NULL, status TEXT NOT NULL,
        created_at TEXT NOT NULL, approved_at TEXT, execution_status TEXT);
        CREATE TABLE events(id INTEGER PRIMARY KEY AUTOINCREMENT, lead_id INTEGER NOT NULL, event TEXT NOT NULL,
        detail TEXT NOT NULL, created_at TEXT NOT NULL);''')
        w.execute('INSERT INTO leads VALUES(91)'); w.commit(); w.close()
        self.core, self.worker, self.driver = Core(self.cp), Worker(self.wp), Driver()
    def tearDown(self): self.tmp.cleanup()
    def request(self, lead=91):
        return mod.request_for_binding(3, lead, core=self.core, worker=self.worker, driver=self.driver)
    def approve(self, r, digest=None):
        return mod.approve_native_request(r['request_id'], digest or r['payload_sha256'], core=self.core, worker=self.worker, driver=self.driver)
    def test_nonexistent_lead_cannot_create_native_request(self):
        with self.assertRaises(ValueError): self.request(lead=7)
        with self.worker.connect() as c: self.assertEqual(c.execute('SELECT count(*) FROM approvals').fetchone()[0], 0)
    def test_two_simultaneous_requests_create_one_pending_approval_and_event(self):
        barrier = threading.Barrier(2)
        results = []
        errors = []
        def run():
            try:
                barrier.wait(timeout=5)
                results.append(self.request())
            except Exception as exc:
                errors.append(exc)
        threads = [threading.Thread(target=run), threading.Thread(target=run)]
        for t in threads: t.start()
        for t in threads: t.join(timeout=15)
        self.assertTrue(all(not t.is_alive() for t in threads), 'concurrency test thread timed out')
        self.assertEqual(errors, [])
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]['request_id'], results[1]['request_id'])
        self.assertEqual(sorted([r['reused'] for r in results]), [False, True])
        with self.worker.connect() as c:
            self.assertEqual(c.execute("SELECT count(*) FROM approvals WHERE status='pending'").fetchone()[0], 1)
            self.assertEqual(c.execute("SELECT count(*) FROM events WHERE event='approval_requested'").fetchone()[0], 1)

    def test_duplicate_pending_approvals_are_fail_closed(self):
        r = self.request()
        with self.worker.connect() as c:
            row = c.execute('SELECT lead_id,action,destination,payload_json,payload_sha256,created_at,execution_status FROM approvals WHERE id=?', (r['request_id'],)).fetchone()
            c.execute("INSERT INTO approvals(lead_id,action,destination,payload_json,payload_sha256,status,created_at,execution_status) VALUES(?,?,?,?,?,'pending',?,?)", tuple(row))
        with self.assertRaises(mod.HandoffError): self.request()
    def test_changed_url_after_approval_blocks_before_handoff(self):
        r = self.request(); self.approve(r)
        with self.core.connect() as c: c.execute('UPDATE prospects SET source_url=? WHERE id=7', ('https://surveys.allowed.test/changed',))
        called = []
        with self.assertRaises(mod.HandoffError):
            mod.open_approved_request(r['request_id'], r['payload_sha256'], core=self.core, worker=self.worker, driver=self.driver, handoff=lambda u: called.append(u) or True)
        self.assertEqual(called, [])
    def test_failed_android_handoff_consumes_approval_and_blocks_retry(self):
        r = self.request(); self.approve(r)
        with self.assertRaises(mod.HandoffError):
            mod.open_approved_request(r['request_id'], r['payload_sha256'], core=self.core, worker=self.worker, driver=self.driver, handoff=lambda u: False)
        with self.worker.connect() as c:
            self.assertEqual(c.execute("SELECT count(*) FROM events WHERE event='browser_handoff_consumed'").fetchone()[0], 1)
        with self.assertRaises(mod.HandoffError):
            mod.open_approved_request(r['request_id'], r['payload_sha256'], core=self.core, worker=self.worker, driver=self.driver, handoff=lambda u: True)
    def test_blocked_task_state_prevents_request_creation(self):
        with self.core.connect() as c: c.execute("UPDATE assigned_tasks SET status='blocked' WHERE id=11")
        with self.assertRaises(mod.HandoffError): self.request()
        with self.worker.connect() as c: self.assertEqual(c.execute('SELECT count(*) FROM approvals').fetchone()[0], 0)
    def test_binding_digest_tampering_prevents_request(self):
        with self.core.connect() as c: c.execute("UPDATE coop_work_bindings SET tuple_sha256=? WHERE id=3", ('0'*64,))
        with self.assertRaises(mod.HandoffError): self.request()
    def test_wrong_confirmation_hash_leaves_request_pending(self):
        r = self.request()
        with self.assertRaises(mod.HandoffError): self.approve(r, digest='0'*64)
        with self.worker.connect() as c:
            self.assertEqual(c.execute('SELECT status FROM approvals WHERE id=?', (r['request_id'],)).fetchone()[0], 'pending')

if __name__ == '__main__': unittest.main(verbosity=2)
