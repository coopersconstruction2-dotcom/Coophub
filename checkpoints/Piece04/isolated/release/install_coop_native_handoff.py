#!/usr/bin/env python3
"""Source- and schema-gated Coop native handoff concurrency repair.

This installer changes ONLY coop_worker.py and coop_browser_handoff.py.
It never opens a browser or performs an external action.
"""
from __future__ import annotations
import argparse, hashlib, json, os, shutil, sqlite3, stat, sys, tempfile, zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from worker_source_patch import EXPECTED_WORKER_SHA256, transform

EXPECTED_CORE = "82c649130f413843309abdd827fbeb50b037d136e87e5bf4a8dd02d67532bc0a"
EXPECTED_DRIVER = "837b0c13aa1b20a04253939fa37cd37026256813d3aa6cc2d4819ec62c903c62"
EXPECTED_HANDOFF_CANDIDATE = "603f513293b0ab0507208b18bf50dcad5a6a13fa34e97ff85cef6e765d5df8a1"
EXPECTED_WORKER_PATCH = "7b7cfd60b0658414381972b82f0b49bba61c55c7643cc0b59749208e4ff59047"
ALLOWED_HANDOFF_BASELINES = {
    # Owner-reported current phone hash in the 2026-11-20 safety-repair checkpoint.
    "3e8feb36d943d9faf56fd999a60e0fe7eabf2b55c4b213256b4b4d266f399942",
    # Source-contract capture hash for the already-recovered native handoff baseline.
    "fa5fef1548eb3dac5446df02e84807da1ad2d484f780361336fceac4f354ca91",
}
CANDIDATE = Path(__file__).resolve().parent / "src" / "coop_browser_handoff.py"
WORKER_HELPER = "def create_approval_in_transaction(c, a):"

REQUIRED_CORE = {
    "prospects": {"id", "source_url"},
    "assigned_tasks": {"id", "status"},
    "coop_work_bindings": {"id", "prospect_id", "task_id", "exact_url", "tuple_sha256", "revoked"},
}
REQUIRED_WORKER = {
    "leads": {"id"},
    "approvals": {"id", "lead_id", "action", "destination", "payload_json", "payload_sha256", "status", "approved_at"},
    "events": {"lead_id", "event", "detail", "created_at"},
}

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def file_sha(path: Path) -> str:
    return sha(path.read_bytes())

def read_schema(db: Path, required: dict[str, set[str]]) -> None:
    if not db.is_file() or db.is_symlink():
        raise RuntimeError(f"Required existing database missing/unsafe: {db.name}")
    uri = "file:" + quote(str(db.resolve())) + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=5)
    try:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for table, columns in required.items():
            if table not in tables:
                raise RuntimeError(f"Schema gate: missing table {table} in {db.name}")
            actual = {r[1] for r in conn.execute(f'PRAGMA table_info("{table}")')}
            missing = columns - actual
            if missing:
                raise RuntimeError(f"Schema gate: {db.name}.{table} missing columns {sorted(missing)}")
    finally:
        conn.close()

def resolve_root(explicit: str | None) -> Path:
    if explicit:
        candidate = Path(explicit).expanduser()
    else:
        candidate = Path.home() / "coop" / "app"
        if not candidate.is_dir():
            alt = Path.home() / "COOP_BOT" / "active_project"
            if alt.is_dir(): candidate = alt
    if candidate.is_symlink():
        raise RuntimeError(f"Coop app root is a symlink: {candidate}")
    root = candidate.resolve()
    if not root.is_dir():
        raise RuntimeError(f"Coop app root missing/unsafe: {root}")
    return root

def pin_worker_hash(candidate_text: str, new_hash: str) -> str:
    old_pin = f'"coop_worker.py": "{EXPECTED_WORKER_SHA256}"'
    if candidate_text.count(old_pin) != 1:
        raise RuntimeError("Handoff candidate worker-source pin anchor mismatch")
    pinned_text = candidate_text.replace(old_pin, f'"coop_worker.py": "{new_hash}"', 1)
    compile(pinned_text, str(CANDIDATE), "exec")
    return pinned_text

def already_installed(root: Path):
    worker = root / "coop_worker.py"
    handoff = root / "coop_browser_handoff.py"
    core = root / "coop.py"
    driver = root / "coop_work_driver.py"
    if not all(p.is_file() and not p.is_symlink() for p in (worker, core, driver)):
        return None
    if handoff.is_symlink() or (handoff.exists() and not handoff.is_file()):
        return None
    if not handoff.exists():
        return None
    if file_sha(core) != EXPECTED_CORE or file_sha(driver) != EXPECTED_DRIVER:
        return None
    worker_text = worker.read_text(encoding="utf-8")
    actual_worker = file_sha(worker)
    if worker_text.count(WORKER_HELPER) != 1:
        return None
    patch_module = Path(__file__).resolve().parent / "worker_source_patch.py"
    if (not CANDIDATE.is_file() or CANDIDATE.is_symlink()
            or file_sha(CANDIDATE) != EXPECTED_HANDOFF_CANDIDATE
            or not patch_module.is_file() or patch_module.is_symlink()
            or file_sha(patch_module) != EXPECTED_WORKER_PATCH):
        return None
    candidate_text = CANDIDATE.read_text(encoding="utf-8")
    try:
        expected_handoff = pin_worker_hash(candidate_text, actual_worker).encode("utf-8")
    except Exception:
        return None
    if handoff.read_bytes() != expected_handoff:
        return None
    read_schema(root / "coop.sqlite3", REQUIRED_CORE)
    read_schema(root / "coop_worker.sqlite3", REQUIRED_WORKER)
    return {"status": "ALREADY_INSTALLED", "app_root": str(root),
            "worker_sha256": actual_worker, "handoff_sha256": file_sha(handoff),
            "database_schema_gate": "PASS_READ_ONLY", "live_changes": "NONE_THIS_RUN"}

def prepare(root: Path):
    required = {
        "coop.py": EXPECTED_CORE,
        "coop_worker.py": EXPECTED_WORKER_SHA256,
        "coop_work_driver.py": EXPECTED_DRIVER,
    }
    paths = {}
    for name, expected in required.items():
        path = root / name
        if not path.is_file() or path.is_symlink():
            raise RuntimeError(f"Required source missing/unsafe: {name}")
        actual = file_sha(path)
        if actual != expected:
            raise RuntimeError(f"Source pin mismatch for {name}: got {actual}; expected {expected}")
        paths[name] = path
    handoff = root / "coop_browser_handoff.py"
    if handoff.is_symlink() or (handoff.exists() and not handoff.is_file()):
        raise RuntimeError("Existing coop_browser_handoff.py is unsafe (symlink or non-regular file)")
    handoff_exists = handoff.is_file()
    if handoff_exists:
        handoff_hash = file_sha(handoff)
        if handoff_hash not in ALLOWED_HANDOFF_BASELINES:
            raise RuntimeError(f"Browser handoff baseline mismatch: {handoff_hash}")
    # A genuinely absent handoff is a supported baseline. It is recorded as
    # absent in the rollback manifest; no other source/schema pin is relaxed.
    paths["coop_browser_handoff.py"] = handoff

    # Targeted, read-only schema gate. No rows are selected or modified.
    read_schema(root / "coop.sqlite3", REQUIRED_CORE)
    read_schema(root / "coop_worker.sqlite3", REQUIRED_WORKER)

    if not CANDIDATE.is_file() or CANDIDATE.is_symlink() or file_sha(CANDIDATE) != EXPECTED_HANDOFF_CANDIDATE:
        raise RuntimeError("Packaged handoff candidate identity mismatch")
    patch_module = Path(__file__).resolve().parent / "worker_source_patch.py"
    if not patch_module.is_file() or patch_module.is_symlink() or file_sha(patch_module) != EXPECTED_WORKER_PATCH:
        raise RuntimeError("Packaged worker source-transform identity mismatch")
    worker_bytes = paths["coop_worker.py"].read_bytes()
    worker_text = worker_bytes.decode("utf-8")
    transformed = transform(worker_text)
    compile(transformed, str(paths["coop_worker.py"]), "exec")
    new_worker = transformed.encode("utf-8")
    new_worker_hash = sha(new_worker)

    candidate_text = CANDIDATE.read_text(encoding="utf-8")
    pinned_text = pin_worker_hash(candidate_text, new_worker_hash)
    new_handoff = pinned_text.encode("utf-8")
    return paths, worker_bytes, (handoff.read_bytes() if handoff_exists else None), new_worker, new_handoff

def write_backup(root: Path, originals: dict[str, bytes], patched: dict[str, bytes]) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    private = root / "private"
    if private.exists() and private.is_symlink():
        raise RuntimeError("Refusing symlinked private directory")
    folder = private / "checkpoints"
    if folder.exists() and folder.is_symlink():
        raise RuntimeError("Refusing symlinked checkpoint directory")
    folder.mkdir(parents=True, exist_ok=True)
    backup = folder / f"native_handoff_concurrency_{stamp}.zip"
    scope = sorted(patched)
    original_missing = sorted(set(scope) - set(originals))
    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "scope": scope,
        "original_missing": original_missing,
        "original_sha256": {k: sha(v) for k, v in originals.items()},
        "post_install_sha256": {k: sha(v) for k, v in patched.items()},
        "rollback_policy": "Restore existing originals or remove newly-created files only when current hashes exactly match the recorded installed hashes.",
        "live_databases_or_keys_included": False,
    }
    with zipfile.ZipFile(backup, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("ROLLBACK_MANIFEST.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
        for name, data in originals.items():
            z.writestr(name, data)
    with zipfile.ZipFile(backup) as z:
        bad = z.testzip()
        if bad: raise RuntimeError(f"Rollback ZIP integrity failure: {bad}")
        if json.loads(z.read("ROLLBACK_MANIFEST.json")) != manifest:
            raise RuntimeError("Rollback manifest verification failed")
    return backup

def atomic_replace(path: Path, data: bytes, mode: int) -> None:
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.coop-stage-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.chmod(temp_name, stat.S_IMODE(mode))
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name): os.unlink(temp_name)

def install(root: Path) -> dict:
    existing = already_installed(root)
    if existing:
        return existing
    paths, old_worker, old_handoff, new_worker, new_handoff = prepare(root)
    originals = {"coop_worker.py": old_worker}
    if old_handoff is not None:
        originals["coop_browser_handoff.py"] = old_handoff
    patched = {"coop_worker.py": new_worker, "coop_browser_handoff.py": new_handoff}
    backup = write_backup(root, originals, patched)
    modes = {"coop_worker.py": paths["coop_worker.py"].stat().st_mode}
    if old_handoff is not None:
        modes["coop_browser_handoff.py"] = paths["coop_browser_handoff.py"].stat().st_mode
    else:
        modes["coop_browser_handoff.py"] = stat.S_IFREG | 0o600
    try:
        atomic_replace(paths["coop_worker.py"], new_worker, modes["coop_worker.py"])
        atomic_replace(paths["coop_browser_handoff.py"], new_handoff, modes["coop_browser_handoff.py"])
        for name, expected in ((k, sha(v)) for k, v in patched.items()):
            if file_sha(paths[name]) != expected:
                raise RuntimeError(f"Post-install hash verification failed: {name}")
            compile(paths[name].read_text(encoding="utf-8"), str(paths[name]), "exec")
    except Exception:
        # Best-effort immediate rollback; verified backup remains for recovery.
        for name, data in originals.items():
            try: atomic_replace(paths[name], data, modes[name])
            except Exception: pass
        if old_handoff is None:
            try:
                current = paths["coop_browser_handoff.py"]
                if current.is_file() and not current.is_symlink() and file_sha(current) == sha(new_handoff):
                    current.unlink()
            except Exception:
                pass
        raise
    result = {
        "installed_utc": datetime.now(timezone.utc).isoformat(),
        "app_root": str(root),
        "backup_zip": str(backup),
        "backup_zip_sha256": file_sha(backup),
        "installed_sha256": {k: sha(v) for k, v in patched.items()},
        "changed_files_only": sorted(patched),
        "database_schema_gate": "PASS_READ_ONLY",
        "browser_opened": False,
        "external_actions": False,
    }
    result_path = backup.with_suffix(".INSTALL_RESULT.json")
    result_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", help="Existing Coop app root; defaults to ~/coop/app")
    ap.add_argument("--preflight", action="store_true", help="Read-only source and schema check (default)")
    ap.add_argument("--install", action="store_true", help="Apply after all source/schema gates pass")
    args = ap.parse_args(argv)
    try:
        root = resolve_root(args.root)
        existing = already_installed(root)
        if existing:
            print(json.dumps(existing, indent=2, sort_keys=True))
            return 0
        if args.install:
            result = install(root)
            print("INSTALL_OK — source and schema gates passed.")
            print(json.dumps(result, indent=2, sort_keys=True))
        else:
            prepare(root)
            print("PREFLIGHT_OK — exact source pins and read-only database schema gates passed.")
            print("No files changed. Re-run with --install only when owner authorizes installation.")
        return 0
    except Exception as exc:
        print(f"BLOCKED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
