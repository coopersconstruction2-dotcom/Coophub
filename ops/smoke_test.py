import pathlib
import sqlite3
import subprocess
import sys
import tempfile

ROOT = pathlib.Path.home() / "coop"
JOBS_DIR = ROOT / "jobs"


def run_check(name: str, cmd: list[str], cwd: pathlib.Path | None = None) -> bool:
    proc = subprocess.run(cmd, cwd=str(cwd or ROOT), capture_output=True, text=True)
    ok = proc.returncode == 0
    status = "PASS" if ok else "FAIL"
    print(f"[{status}] {name} (exit={proc.returncode})")
    if not ok:
        if proc.stdout.strip():
            print("  STDOUT:", proc.stdout.strip())
        if proc.stderr.strip():
            print("  STDERR:", proc.stderr.strip())
    return ok


def main() -> int:
    print("=== COOP SYSTEM SMOKE TEST ===")
    all_ok = True

    # 1. Byte-compile check across ~/coop
    all_ok &= run_check("Python compileall check", [sys.executable, "-m", "compileall", "-q", str(ROOT)])

    # 2. Isolated SQLite schema & guard check in temp dir
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_db = pathlib.Path(tmpdir) / "smoke_test.sqlite3"
        guard_file = JOBS_DIR / "real_only_guard.py"

        test_script = f"""
import sqlite3, sys
sys.path.insert(0, {str(JOBS_DIR)!r})
conn = sqlite3.connect({str(tmp_db)!r})
conn.execute("CREATE TABLE IF NOT EXISTS opportunities (id INTEGER PRIMARY KEY AUTOINCREMENT, platform TEXT, title TEXT, url TEXT, expected_payout REAL, actual_paid REAL, status TEXT, payout_method TEXT, notes TEXT)")
conn.execute("INSERT INTO opportunities (platform, title, url, expected_payout, actual_paid, status, payout_method, notes) VALUES ('TestPlatform', 'Verified Task', 'https://example.com/task', 50.0, 50.0, 'paid', 'PayPal', 'smoke test')")
conn.commit()
row = conn.execute("SELECT COUNT(*), SUM(actual_paid) FROM opportunities").fetchone()
assert row == (1, 50.0), f"Unexpected aggregate: {{row}}"
conn.close()
if {guard_file.exists()}:
    from real_only_guard import is_real_opportunity
    bad_ok, _ = is_real_opportunity("Fake Placeholder Test", "https://example.com/fake", 999999)
    assert not bad_ok, "Guard failed to reject obvious placeholder/fake item"
print("Isolated DB & guard checks succeeded")
"""
        all_ok &= run_check("Isolated SQLite & guard check", [sys.executable, "-c", test_script])

    print(f"\nOverall result: {'READY FOR REVIEW' if all_ok else 'NEEDS ATTENTION'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
