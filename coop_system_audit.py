import importlib.util
import os
import shutil
import sqlite3
from pathlib import Path


def check_cmd(name: str) -> str | None:
    return shutil.which(name)


def check_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def main() -> None:
    coop_dir = Path.home() / "coop"
    print("=== 1. TERMUX & ANDROID SHELL ENVIRONMENT ===")
    print("PREFIX:", os.environ.get("PREFIX"))
    print("PWD:", os.getcwd())
    print("termux-wake-lock binary:", check_cmd("termux-wake-lock"))
    print("termux-open / am / cmd / uiautomator / adb:", {
        c: check_cmd(c)
        for c in ("termux-open", "am", "cmd", "uiautomator", "adb", "shizuku", "tesseract")
    })

    print("\n=== 2. KEY PYTHON MODULES IN ~/coop ===")
    for mod in (
        "coop_main_loop_adapter",
        "coop_ledger_db",
        "coop_cli_status",
        "live_target_config",
    ):
        print(f"  {mod}: {check_module(mod)}")

    print("\n=== 3. WORKSPACE ARTIFACTS & SQLITE STATE ===")
    for fname in ("screen_markers.json", "launch_events.jsonl", "coop_state.db"):
        p = coop_dir / fname
        print(f"  {fname}: exists={p.exists()}, size={p.stat().st_size if p.exists() else 0}")

    db_path = coop_dir / "coop_state.db"
    if db_path.exists():
        conn = sqlite3.connect(db_path)
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        print("  SQLite tables:", tables)
        for t in tables:
            cnt = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            print(f"    {t}: {cnt} rows")
        conn.close()

    print("\n=== 4. WHAT COOP NEEDS TO OPEN APPS, FILL FORMS & DO WORK ===")
    needs = [
        ("Live UI Tree / Screen Reader", "Reads real text, resource-id, content-desc, and bounds instead of mock screen_markers.json"),
        ("Real Launch & Input Executor", "Launches target app, verifies foreground package, focuses/fills fields, clicks controls, and confirms state change"),
        ("Step-Level Form Checkpoints", "Saves each completed field/step in SQLite so retries resume at the exact unfinished step"),
        ("Hard Stop on Blocks/Auth", "Stops immediately on login walls, 2FA, CAPTCHAs, or unexpected dialogs instead of looping"),
        ("Keepalive & Battery Hygiene", "Active termux-wake-lock + disabled Android battery optimization for Termux and UI bridge"),
    ]
    for title, detail in needs:
        print(f"  - {title}: {detail}")


if __name__ == "__main__":
    main()
