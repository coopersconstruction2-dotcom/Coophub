import sqlite3
import json
import html
import re
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "coop_direct_publish/database/coop_publishing.sqlite3"
OUT = ROOT / "star-coop/private_builds"

def safe_id(value):
    value = str(value).lower()
    if not re.fullmatch(r"[a-z0-9_-]+", value):
        raise ValueError(f"Unsafe Star ID: {value}")
    return value

if not DB.is_file():
    raise SystemExit("Existing Star registry not found. Nothing changed.")

# Read the existing registry without modifying it.
uri = DB.as_uri() + "?mode=ro"
with sqlite3.connect(uri, uri=True) as conn:
    rows = conn.execute("""
        SELECT star_id, display_name, identity_status
        FROM coop_stars
        ORDER BY star_id
    """).fetchall()

if not rows:
    raise SystemExit("No registered Stars found.")

OUT.mkdir(parents=True, exist_ok=True)
created = 0
skipped = 0
report = []

for star_id, display_name, identity_status in rows:
    sid = safe_id(star_id)
    name = html.escape(str(display_name))
    folder = OUT / sid
    star_dir = folder / "star"
    moon_dir = folder / "moon"
    star_dir.mkdir(parents=True, exist_ok=True)
    moon_dir.mkdir(parents=True, exist_ok=True)

    config = {
        "star_id": sid,
        "display_name": str(display_name),
        "identity_status": identity_status,
        "business_function": "PENDING_OWNER_APPROVED_ROSTER",
        "deployment": "PRIVATE_NOT_DEPLOYED",
        "wireless_first": True,
        "owner_approval_required": True
    }

    artifacts = {
        folder / "star.json": json.dumps(config, indent=2) + "\n",
        star_dir / "index.html": f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>{name} | Coop Star</title>
<style>
body{{font:16px system-ui;margin:0;background:#101827;color:#f4f7fb}}
main{{max-width:760px;margin:auto;padding:32px 20px}}
section{{background:#1c2940;padding:22px;border-radius:14px}}
a{{color:#91caff}}
</style></head><body><main>
<h1>{name}</h1><p>Coop Star application foundation</p>
<section><h2>Private build</h2>
<p>Star ID: {html.escape(sid)}</p>
<p>Business functions: awaiting approved assignment.</p>
<p>Deployment: private; not published.</p>
<p><a href="../moon/index.html">Open corresponding Moon website</a></p>
</section></main></body></html>
""",
        moon_dir / "index.html": f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>{name} | Coop Moon</title>
<style>
body{{font:16px system-ui;margin:0;background:#101827;color:#f4f7fb}}
main{{max-width:760px;margin:auto;padding:32px 20px}}
section{{background:#1c2940;padding:22px;border-radius:14px}}
a{{color:#91caff}}
</style></head><body><main>
<h1>{name} Moon</h1><p>Corresponding Coop Star website foundation</p>
<section><p>Private preview only. Public content awaits approval.</p>
<p>Business offering: awaiting approved assignment.</p>
<p><a href="../star/index.html">Open corresponding Star application</a></p>
</section></main></body></html>
"""
    }

    for path, content in artifacts.items():
        if path.exists():
            skipped += 1
            continue
        path.write_text(content, encoding="utf-8")
        created += 1

    report.append({
        "star_id": sid,
        "name": str(display_name),
        "identity_status": identity_status,
        "private_build_path": str(folder.relative_to(ROOT))
    })

report_path = OUT / "bulk_build_report.json"
if not report_path.exists():
    report_path.write_text(json.dumps({
        "built_at_utc": datetime.now(timezone.utc).isoformat(),
        "registry_database": str(DB.relative_to(ROOT)),
        "created_files": created,
        "skipped_existing_files": skipped,
        "public_deployment": False,
        "stars": report
    }, indent=2) + "\n", encoding="utf-8")
else:
    print("Existing build report preserved.")

print("COOP STAR BULK BUILD")
print("Registered Stars:", len(rows))
print("New files created:", created)
print("Existing files skipped:", skipped)
print("Private output:", OUT)
print("Public deployment: DISABLED")
