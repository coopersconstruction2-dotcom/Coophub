import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

installer = load('piece04_installer_under_test', BASE / 'install_coop_native_handoff.py')
rollback_mod = load('piece04_rollback_under_test', BASE / 'rollback_coop_native_handoff.py')

class MissingHandoffRollbackTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / 'private').mkdir()
        self.worker_original = b'original worker bytes\n'
        self.worker_installed = b'patched worker bytes\n'
        self.handoff_installed = b'new handoff bytes\n'
        (self.root / 'coop_worker.py').write_bytes(self.worker_installed)

    def tearDown(self):
        self.tmp.cleanup()

    def make_backup(self):
        return installer.write_backup(
            self.root,
            {'coop_worker.py': self.worker_original},
            {'coop_worker.py': self.worker_installed,
             'coop_browser_handoff.py': self.handoff_installed})

    def test_missing_original_is_recorded_and_rollback_removes_only_new_handoff(self):
        backup = self.make_backup()
        (self.root / 'coop_browser_handoff.py').write_bytes(self.handoff_installed)
        restored = rollback_mod.rollback(self.root, backup)
        self.assertEqual((self.root / 'coop_worker.py').read_bytes(), self.worker_original)
        self.assertFalse((self.root / 'coop_browser_handoff.py').exists())
        self.assertEqual(restored['coop_browser_handoff.py'], 'ABSENT_AS_ORIGINAL')
        with zipfile.ZipFile(backup) as z:
            manifest = json.loads(z.read('ROLLBACK_MANIFEST.json'))
        self.assertEqual(manifest['original_missing'], ['coop_browser_handoff.py'])
        self.assertNotIn('coop_browser_handoff.py', z.namelist())

    def test_rollback_refuses_modified_new_handoff(self):
        backup = self.make_backup()
        (self.root / 'coop_browser_handoff.py').write_bytes(b'owner changed this')
        with self.assertRaisesRegex(RuntimeError, 'changed since install'):
            rollback_mod.rollback(self.root, backup)
        self.assertEqual((self.root / 'coop_worker.py').read_bytes(), self.worker_installed)

    def test_rollback_refuses_symlinked_new_handoff(self):
        backup = self.make_backup()
        target = self.root / 'elsewhere'
        target.write_text('do not touch')
        (self.root / 'coop_browser_handoff.py').symlink_to(target)
        with self.assertRaisesRegex(RuntimeError, 'unsafe'):
            rollback_mod.rollback(self.root, backup)
        self.assertEqual(target.read_text(), 'do not touch')

if __name__ == '__main__':
    unittest.main()
