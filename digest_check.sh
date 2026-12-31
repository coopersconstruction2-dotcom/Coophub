#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

python3 - <<'PY'
import hashlib, json, os, sqlite3, time

HOME_DIR = os.path.expanduser("~")
COOP_DIR = os.path.join(HOME_DIR, "coop")
DB_PATH = os.path.join(COOP_DIR, "coop.sqlite3")
SNAP_PATH = os.path.join(COOP_DIR, ".last_digest.json")
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".cache", ".npm", ".local", "tmp"}

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]

saves = {}
base_depth = HOME_DIR.rstrip(os.sep).count(os.sep)
for root, dirs, files in os.walk(HOME_DIR):
    depth = root.rstrip(os.sep).count(os.sep) - base_depth
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS and depth < 4]
    for fn in sorted(files):
        if "save" in fn.lower() or fn.endswith(".sav"):
            p = os.path.join(root, fn)
            try:
                if os.path.isfile(p) and os.path.getsize(p) < 50_000_000:
                    saves[p] = sha_file(p)
            except OSError:
                pass

db_digest = sha_file(DB_PATH) if os.path.exists(DB_PATH) else "MISSING"

payout_summary = {"status": "no_db"}
if os.path.exists(DB_PATH):
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        tables = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "payout_queue" in tables:
            rows = cur.execute("SELECT status, COUNT(*) FROM payout_queue GROUP BY status").fetchall()
            payout_summary = {k: v for k, v in rows}
        conn.close()
    except Exception as e:
        payout_summary = {"error": str(e)}

current = {
    "ts": int(time.time()),
    "db": db_digest,
    "payout_queue": payout_summary,
    "saves_count": len(saves),
    "saves": saves,
}

prev = {}
if os.path.exists(SNAP_PATH):
    with open(SNAP_PATH, "r", encoding="utf-8") as f:
        prev = json.load(f)

drift = []
if prev:
    if prev.get("db") != current["db"]:
        drift.append("DB_CHANGED")
    if prev.get("payout_queue") != current["payout_queue"]:
        drift.append("PAYOUT_QUEUE_CHANGED")
    if prev.get("saves") != current["saves"]:
        drift.append("SAVE_ONLY_DRIFT" if not drift else "SAVES_AND_LEDGER_CHANGED")

with open(SNAP_PATH, "w", encoding="utf-8") as f:
    json.dump(current, f, indent=2)

print(json.dumps({
    "db": db_digest,
    "saves_count": len(saves),
    "drift": drift or ["NO_CHANGE"],
    "payout_queue": payout_summary,
}, indent=2))
PY
