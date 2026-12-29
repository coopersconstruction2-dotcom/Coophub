import hashlib
import json
import sqlite3
import subprocess
import tarfile
import time
from pathlib import Path

COOP_DIR = Path.home() / "coop"
GLOBAL_DIR = Path.home() / "coop_global"
BACKUP_DIRS = [Path.home() / "backups", COOP_DIR / "backups", Path("/sdcard/Download")]
AUDIT_DB = COOP_DIR / "data" / "coop_governance.sqlite3"


def init_governance_db() -> None:
    AUDIT_DB.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(AUDIT_DB) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS governance_state (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at INTEGER NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS governance_audit (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor TEXT NOT NULL,
                action TEXT NOT NULL,
                detail TEXT NOT NULL,
                created_at INTEGER NOT NULL
            )
            """
        )
        now = int(time.time())
        conn.execute(
            """
            INSERT OR IGNORE INTO governance_state (key, value, updated_at)
            VALUES ('autonomous_dispatch', 'LOCKED', ?)
            """,
            (now,),
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO governance_state (key, value, updated_at)
            VALUES ('payout_mode', 'MANUAL_VERIFY_REQUIRED', ?)
            """,
            (now,),
        )


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def list_snapshots() -> list[dict]:
    found = {}
    for d in BACKUP_DIRS:
        if not d.exists():
            continue
        for p in sorted(d.glob("coop_bundle_*.tar.gz")):
            st = p.stat()
            key = f"{p.name}:{st.st_size}"
            if key not in found:
                found[key] = {
                    "name": p.name,
                    "path": str(p),
                    "size_bytes": st.st_size,
                    "mtime": int(st.st_mtime),
                }
    return list(found.values())


def verify_snapshot(name: str) -> dict:
    safe_name = Path(name).name
    for d in BACKUP_DIRS:
        candidate = d / safe_name
        if candidate.is_file():
            return {
                "name": safe_name,
                "path": str(candidate),
                "status": "OK",
                "sha256": sha256_file(candidate),
            }
    return {"name": safe_name, "status": "NOT_FOUND"}


def create_snapshot() -> dict:
    out_dir = Path.home() / "backups"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S", time.gmtime())
    archive_path = out_dir / f"coop_bundle_{stamp}.tar.gz"
    excludes = {".git", "__pycache__", "node_modules", "worker/node_modules"}
    with tarfile.open(archive_path, "w:gz") as tar:
        for item in sorted(COOP_DIR.iterdir()):
            if item.name in excludes or item.name.endswith(".tar.gz"):
                continue
            tar.add(item, arcname=f"coop/{item.name}")
    return {
        "name": archive_path.name,
        "path": str(archive_path),
        "size_bytes": archive_path.stat().st_size,
        "sha256": sha256_file(archive_path),
    }


def governance_status() -> dict:
    init_governance_db()
    docs = [
        GLOBAL_DIR / "documentation/DECISION_006_007_RECONCILIATION_PATCH.md",
        GLOBAL_DIR / "documentation/DECISION_006_CROSS_DOCUMENT_AUDIT_REPORT.md",
        GLOBAL_DIR / "audits/2026-12-21/DECISION_006_CROSS_DOCUMENT_AUDIT_REPORT.md",
    ]
    doc_status = [{"path": str(p), "exists": p.exists()} for p in docs]
    with sqlite3.connect(AUDIT_DB) as conn:
        state = dict(conn.execute("SELECT key, value FROM governance_state").fetchall())
        audit = [
            {"id": r[0], "actor": r[1], "action": r[2], "detail": r[3], "created_at": r[4]}
            for r in conn.execute(
                "SELECT id, actor, action, detail, created_at FROM governance_audit ORDER BY id DESC LIMIT 25"
            )
        ]
    ledger_check = subprocess.run(
        ["python3", str(COOP_DIR / "verify_ledger.py")],
        capture_output=True,
        text=True,
        timeout=15,
    )
    return {
        "state": state,
        "decision_docs": doc_status,
        "ledger_ok": ledger_check.returncode == 0,
        "ledger_output": (ledger_check.stdout or ledger_check.stderr).strip(),
        "audit": audit,
    }


def set_governance_flag(key: str, value: str, confirm_phrase: str, actor: str = "owner") -> dict:
    init_governance_db()
    if key == "autonomous_dispatch" and value == "UNLOCKED" and confirm_phrase != "CONFIRM_006_007_UNLOCK":
        return {"ok": False, "error": "Confirmation phrase required: CONFIRM_006_007_UNLOCK"}
    now = int(time.time())
    with sqlite3.connect(AUDIT_DB) as conn:
        conn.execute(
            """
            INSERT INTO governance_state (key, value, updated_at) VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
            """,
            (key, value, now),
        )
        conn.execute(
            "INSERT INTO governance_audit (actor, action, detail, created_at) VALUES (?, ?, ?, ?)",
            (actor, "SET_FLAG", json.dumps({"key": key, "value": value}), now),
        )
    return {"ok": True, "key": key, "value": value}
