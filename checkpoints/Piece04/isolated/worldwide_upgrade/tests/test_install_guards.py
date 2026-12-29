import importlib.util, pathlib, sqlite3, sys, tempfile, unittest, zipfile, json, hashlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("installer",ROOT/"install_coop_native_handoff.py")
installer=importlib.util.module_from_spec(spec); spec.loader.exec_module(installer)
rspec=importlib.util.spec_from_file_location("rollback",ROOT/"rollback_coop_native_handoff.py")
rollback=importlib.util.module_from_spec(rspec); rspec.loader.exec_module(rollback)

class InstallGuardTests(unittest.TestCase):
    def test_worker_pin_rewrite_is_exactly_once(self):
        text='EXPECTED_SOURCE_HASHES = {"coop_worker.py": "'+installer.EXPECTED_WORKER_SHA256+'"}\n'
        out=installer.pin_worker_hash(text,"a"*64)
        self.assertIn('"coop_worker.py": "'+"a"*64+'"',out)
        with self.assertRaises(RuntimeError): installer.pin_worker_hash(text+text,"a"*64)

    def test_schema_gate_accepts_existing_required_tables(self):
        with tempfile.TemporaryDirectory() as td:
            db=pathlib.Path(td)/"coop.sqlite3"
            c=sqlite3.connect(db)
            c.executescript("""
            CREATE TABLE prospects(id INTEGER PRIMARY KEY,source_url TEXT);
            CREATE TABLE assigned_tasks(id INTEGER PRIMARY KEY,status TEXT);
            CREATE TABLE coop_work_bindings(id INTEGER PRIMARY KEY,prospect_id INTEGER,task_id INTEGER,exact_url TEXT,tuple_sha256 TEXT,revoked INTEGER);
            """); c.close()
            installer.read_schema(db,installer.REQUIRED_CORE)

    def test_schema_gate_rejects_missing_column(self):
        with tempfile.TemporaryDirectory() as td:
            db=pathlib.Path(td)/"coop.sqlite3"
            c=sqlite3.connect(db); c.execute("CREATE TABLE prospects(id INTEGER PRIMARY KEY)"); c.close()
            with self.assertRaises(RuntimeError): installer.read_schema(db,{"prospects":{"id","source_url"}})

    def test_backup_then_hash_gated_rollback_restores_both_files(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td); (root/"private/checkpoints").mkdir(parents=True)
            original={"coop_worker.py":b"worker-old","coop_browser_handoff.py":b"handoff-old"}
            patched={"coop_worker.py":b"worker-new","coop_browser_handoff.py":b"handoff-new"}
            archive=installer.write_backup(root,original,patched)
            for name,data in patched.items(): (root/name).write_bytes(data)
            restored=rollback.rollback(root,archive)
            self.assertEqual(restored,{k:hashlib.sha256(v).hexdigest() for k,v in original.items()})
            for name,data in original.items(): self.assertEqual((root/name).read_bytes(),data)

    def test_rollback_refuses_modified_live_file(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td); (root/"private/checkpoints").mkdir(parents=True)
            original={"coop_worker.py":b"worker-old","coop_browser_handoff.py":b"handoff-old"}
            patched={"coop_worker.py":b"worker-new","coop_browser_handoff.py":b"handoff-new"}
            archive=installer.write_backup(root,original,patched)
            (root/"coop_worker.py").write_bytes(b"unrelated-change")
            (root/"coop_browser_handoff.py").write_bytes(patched["coop_browser_handoff.py"])
            with self.assertRaises(RuntimeError): rollback.rollback(root,archive)

    def test_full_install_fixture_and_idempotent_detection(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            (root/"private").mkdir()
            core_bytes=b"core-fixture"; driver_bytes=b"driver-fixture"
            old_handoff=b"old-handoff-fixture"
            old_worker=("import hashlib, json\ndef now(): return 't'\n"+installer.transform.__globals__["OLD"])
            old_worker=old_worker.encode()
            files={"coop.py":core_bytes,"coop_work_driver.py":driver_bytes,
                   "coop_worker.py":old_worker,"coop_browser_handoff.py":old_handoff}
            for n,b in files.items(): (root/n).write_bytes(b)
            # Create only the required existing schema, without user data.
            c=sqlite3.connect(root/"coop.sqlite3")
            c.executescript("""
            CREATE TABLE prospects(id INTEGER PRIMARY KEY,source_url TEXT);
            CREATE TABLE assigned_tasks(id INTEGER PRIMARY KEY,status TEXT);
            CREATE TABLE coop_work_bindings(id INTEGER PRIMARY KEY,prospect_id INTEGER,task_id INTEGER,exact_url TEXT,tuple_sha256 TEXT,revoked INTEGER);
            """); c.close()
            c=sqlite3.connect(root/"coop_worker.sqlite3")
            c.executescript("""
            CREATE TABLE leads(id INTEGER PRIMARY KEY);
            CREATE TABLE approvals(id INTEGER PRIMARY KEY,lead_id INTEGER,action TEXT,destination TEXT,payload_json TEXT,payload_sha256 TEXT,status TEXT,approved_at TEXT);
            CREATE TABLE events(lead_id INTEGER,event TEXT,detail TEXT,created_at TEXT);
            """); c.close()

            patchmod=sys.modules["worker_source_patch"]
            saved={
                "EXPECTED_CORE":installer.EXPECTED_CORE,
                "EXPECTED_DRIVER":installer.EXPECTED_DRIVER,
                "EXPECTED_WORKER_SHA256":installer.EXPECTED_WORKER_SHA256,
                "EXPECTED_HANDOFF_CANDIDATE":installer.EXPECTED_HANDOFF_CANDIDATE,
                "EXPECTED_WORKER_PATCH":installer.EXPECTED_WORKER_PATCH,
                "ALLOWED_HANDOFF_BASELINES":installer.ALLOWED_HANDOFF_BASELINES,
                "CANDIDATE":installer.CANDIDATE,
                "patch_expected":patchmod.EXPECTED_WORKER_SHA256,
            }
            try:
                core_hash=hashlib.sha256(core_bytes).hexdigest()
                driver_hash=hashlib.sha256(driver_bytes).hexdigest()
                worker_hash=hashlib.sha256(old_worker).hexdigest()
                handoff_hash=hashlib.sha256(old_handoff).hexdigest()
                candidate=root/"candidate.py"
                candidate.write_text('EXPECTED_SOURCE_HASHES = {"coop_worker.py": "'+worker_hash+'"}\n')
                patchfile=ROOT/"worker_source_patch.py"
                installer.EXPECTED_CORE=core_hash
                installer.EXPECTED_DRIVER=driver_hash
                installer.EXPECTED_WORKER_SHA256=worker_hash
                installer.EXPECTED_HANDOFF_CANDIDATE=hashlib.sha256(candidate.read_bytes()).hexdigest()
                installer.EXPECTED_WORKER_PATCH=hashlib.sha256(patchfile.read_bytes()).hexdigest()
                installer.ALLOWED_HANDOFF_BASELINES={handoff_hash}
                installer.CANDIDATE=candidate
                patchmod.EXPECTED_WORKER_SHA256=worker_hash
                result=installer.install(root)
                self.assertEqual(set(result["changed_files_only"]),{"coop_worker.py","coop_browser_handoff.py"})
                self.assertEqual(installer.already_installed(root)["status"],"ALREADY_INSTALLED")
                rollback.rollback(root,pathlib.Path(result["backup_zip"]))
                self.assertEqual((root/"coop_worker.py").read_bytes(),old_worker)
                self.assertEqual((root/"coop_browser_handoff.py").read_bytes(),old_handoff)
            finally:
                installer.EXPECTED_CORE=saved["EXPECTED_CORE"]
                installer.EXPECTED_DRIVER=saved["EXPECTED_DRIVER"]
                installer.EXPECTED_WORKER_SHA256=saved["EXPECTED_WORKER_SHA256"]
                installer.EXPECTED_HANDOFF_CANDIDATE=saved["EXPECTED_HANDOFF_CANDIDATE"]
                installer.EXPECTED_WORKER_PATCH=saved["EXPECTED_WORKER_PATCH"]
                installer.ALLOWED_HANDOFF_BASELINES=saved["ALLOWED_HANDOFF_BASELINES"]
                installer.CANDIDATE=saved["CANDIDATE"]
                patchmod.EXPECTED_WORKER_SHA256=saved["patch_expected"]

if __name__=="__main__": unittest.main(verbosity=2)
