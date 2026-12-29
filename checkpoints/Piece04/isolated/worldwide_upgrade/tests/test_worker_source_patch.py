import pathlib, sys, unittest, sqlite3, hashlib, json
from types import SimpleNamespace
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import worker_source_patch as patch

class WorkerPatchTests(unittest.TestCase):
    def test_exact_source_anchor_transforms_once_and_compiles(self):
        out=patch.transform('import hashlib, json\ndef now(): return "t"\ndef connect(): pass\n'+patch.OLD+'def list_approvals(_): pass\n')
        compile(out,'coop_worker_fixture.py','exec')
        self.assertIn('def create_approval_in_transaction(c, a):',out)
        self.assertIn('def create_approval(a):',out)
        self.assertEqual(out.count("'approval_requested'"),1)
    def test_anchor_mismatch_fails_closed(self):
        with self.assertRaises(ValueError): patch.transform('def create_approval(a): pass\n')
    def test_transaction_seam_preserves_payload_hash_and_event(self):
        source='import hashlib, json\ndef now(): return "fixed-time"\n'+patch.NEW
        ns={}
        exec(compile(source,'worker_fixture.py','exec'),ns)
        c=sqlite3.connect(':memory:')
        c.executescript("CREATE TABLE leads(id INTEGER PRIMARY KEY); INSERT INTO leads VALUES(91); CREATE TABLE approvals(id INTEGER PRIMARY KEY AUTOINCREMENT,lead_id INTEGER,action TEXT,destination TEXT,payload_json TEXT,payload_sha256 TEXT,status TEXT,created_at TEXT); CREATE TABLE events(id INTEGER PRIMARY KEY AUTOINCREMENT,lead_id INTEGER,event TEXT,detail TEXT,created_at TEXT);")
        a=SimpleNamespace(lead_id=91,action='other_external_action',destination='https://surveys.allowed.test/start',subject='Review survey',body='exact payload')
        rid=ns['create_approval_in_transaction'](c,a)
        row=c.execute('SELECT * FROM approvals WHERE id=?',(rid,)).fetchone()
        payload={'destination':a.destination,'subject':a.subject,'body':a.body}
        raw=json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False)
        self.assertEqual(row[4],raw)
        self.assertEqual(row[5],hashlib.sha256(raw.encode()).hexdigest())
        event=c.execute('SELECT event,detail FROM events WHERE lead_id=91').fetchone()
        self.assertEqual(event[0],'approval_requested')
        self.assertIn(f'request_id={rid}',event[1])
        self.assertEqual(c.in_transaction,True,'transaction-aware helper must not commit caller transaction')
        c.rollback()

if __name__=='__main__': unittest.main(verbosity=2)
