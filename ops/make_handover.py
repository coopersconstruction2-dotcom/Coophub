import pathlib
import shutil
import sys

ROOT = pathlib.Path.home() / "coop"
DEST = pathlib.Path.home() / "coop_clean_handover"

SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", "private"}
SKIP_SUFFIXES = {".db", ".sqlite", ".sqlite3", ".tar", ".gz", ".tgz", ".zip", ".pyc", ".pyo"}


def main() -> int:
    if not ROOT.exists():
        print(f"Missing {ROOT}")
        return 1

    if DEST.exists():
        shutil.rmtree(DEST)
    DEST.mkdir(parents=True)

    copied = 0
    skipped = 0

    for src in sorted(ROOT.rglob("*")):
        rel = src.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            skipped += 1
            continue
        if src.is_dir():
            continue
        if src.suffix.lower() in SKIP_SUFFIXES:
            skipped += 1
            continue

        out_file = DEST / rel
        out_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, out_file)
        copied += 1

    print(f"Clean handover built at: {DEST}")
    print(f"Copied files: {copied} | Excluded files/private/DBs: {skipped}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
