#!/usr/bin/env python3
"""Restore a verified native-handoff rollback ZIP, including an originally absent handoff."""
from __future__ import annotations
import argparse, hashlib, json, os, stat, tempfile, zipfile
from pathlib import Path

def sha(data): return hashlib.sha256(data).hexdigest()
def atomic_replace(path: Path, data: bytes, mode: int):
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.rollback-", dir=str(path.parent))
    try:
        with os.fdopen(fd,"wb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
        os.chmod(tmp, stat.S_IMODE(mode)); os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def rollback(root: Path, archive: Path):
    if root.is_symlink() or not root.is_dir(): raise RuntimeError("Unsafe app root")
    with zipfile.ZipFile(archive) as z:
        bad=z.testzip()
        if bad: raise RuntimeError(f"Rollback ZIP CRC failed: {bad}")
        manifest=json.loads(z.read("ROLLBACK_MANIFEST.json"))
        names=manifest["scope"]
        if set(names)!={"coop_worker.py","coop_browser_handoff.py"}:
            raise RuntimeError("Unexpected rollback scope")
        missing=set(manifest.get("original_missing", []))
        if not missing <= set(names): raise RuntimeError("Invalid original_missing manifest")
        originals={n:z.read(n) for n in names if n not in missing}
    # Validate every target before changing any file.
    for n in names:
        path=root/n
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise RuntimeError(f"Current file unsafe: {n}")
        if n in missing:
            if path.exists() and sha(path.read_bytes()) != manifest["post_install_sha256"][n]:
                raise RuntimeError(f"Refusing rollback: new {n} changed since install")
        else:
            if not path.is_file(): raise RuntimeError(f"Current file missing: {n}")
            if sha(path.read_bytes()) != manifest["post_install_sha256"][n]:
                raise RuntimeError(f"Refusing rollback: current {n} no longer matches installed hash")
            if sha(originals[n]) != manifest["original_sha256"][n]:
                raise RuntimeError(f"Backup original hash mismatch: {n}")
    restored={}
    for n in names:
        path=root/n
        if n in missing:
            if path.exists(): path.unlink()
            restored[n]="ABSENT_AS_ORIGINAL"
        else:
            atomic_replace(path, originals[n], path.stat().st_mode)
            if sha(path.read_bytes()) != manifest["original_sha256"][n]:
                raise RuntimeError(f"Rollback verification failed: {n}")
            restored[n]=manifest["original_sha256"][n]
    return restored

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",required=True); p.add_argument("--backup",required=True)
    a=p.parse_args(argv)
    try:
        restored=rollback(Path(a.root).expanduser(),Path(a.backup).expanduser())
        print(json.dumps({"ROLLBACK_OK":True,"restored":restored},indent=2,sort_keys=True)); return 0
    except Exception as e:
        print(f"ROLLBACK_BLOCKED: {type(e).__name__}: {e}"); return 2
if __name__=="__main__": raise SystemExit(main())
