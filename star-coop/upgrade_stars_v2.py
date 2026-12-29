import sqlite3
import json
import html
import re
import shutil
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "star-coop"
DB = ROOT / "coop_direct_publish/database/coop_publishing.sqlite3"
OLD_BUILDER = PROJECT / "build_stars.py"
OLD_REPORT = PROJECT / "private_builds/bulk_build_report.json"
OUT = PROJECT / "private_builds_v2"

PALETTE = [
    ("#63b3ed", "#142d48"),
    ("#f59e8b", "#48231f"),
    ("#b9a0ff", "#30244d"),
    ("#65d6b0", "#153b35"),
    ("#f4c76b", "#493719"),
    ("#75a9ff", "#1c3155"),
    ("#ff91bd", "#49243a"),
    ("#a6d878", "#293e20"),
    ("#63d4e8", "#183b45"),
    ("#e7a4ff", "#42254d"),
    ("#ffad70", "#4a2b1c"),
]

def stop(message):
    raise SystemExit("STOP — " + message)

if not DB.is_file():
    stop("Existing Coop Star registry not found. Nothing changed.")

if not OLD_BUILDER.is_file():
    stop("Original Star builder not found. Nothing changed.")

if OUT.exists():
    stop("private_builds_v2 already exists. Nothing overwritten.")

uri = DB.as_uri() + "?mode=ro"
with sqlite3.connect(uri, uri=True) as conn:
    rows = conn.execute("""
        SELECT star_id, display_name, identity_status
        FROM coop_stars
        ORDER BY star_id
    """).fetchall()

if len(rows) != 11:
    stop(f"Expected 11 registered Stars; found {len(rows)}. Nothing changed.")

for sid, name, status in rows:
    if not re.fullmatch(r"[a-z0-9_-]+", str(sid).lower()):
        stop(f"Unsafe Star ID: {sid}")
    if not name:
        stop(f"Missing display name for {sid}")

# Preserve copies of the original builder and build report.
stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
backup = PROJECT / "backups" / f"before_stars_v2_{stamp}"
backup.mkdir(parents=True, exist_ok=False)
shutil.copy2(OLD_BUILDER, backup / "build_stars.py")
if OLD_REPORT.is_file():
    shutil.copy2(OLD_REPORT, backup / "bulk_build_report.json")

print("Backup created:", backup.relative_to(ROOT))

OUT.mkdir(parents=True, exist_ok=False)
shared = OUT / "shared"
shared.mkdir()

css = """
:root {
  color-scheme: dark;
  font-family: system-ui, sans-serif;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: #0b1220;
  color: #f4f7fb;
  line-height: 1.65;
}
header {
  border-bottom: 1px solid #34445d;
  padding: 18px 22px;
  background: #101c2e;
}
nav {
  max-width: 1000px;
  margin: auto;
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  align-items: center;
}
nav a, a { color: var(--accent, #91caff); }
.brand { font-weight: 800; color: white; }
main { max-width: 1000px; margin: auto; padding: 32px 22px 60px; }
.hero {
  padding: clamp(26px, 6vw, 64px);
  border: 1px solid var(--accent, #91caff);
  border-radius: 22px;
  background: linear-gradient(135deg, var(--panel, #1c2940), #101827);
}
.eyebrow { text-transform: uppercase; letter-spacing: .14em; font-size: .78rem; }
h1 { font-size: clamp(2.3rem, 7vw, 4.8rem); line-height: 1.05; margin: 12px 0; }
h2 { margin-top: 0; }
section, .tile {
  background: #172438;
  border: 1px solid #34445d;
  border-radius: 16px;
  padding: 22px;
  margin-top: 20px;
}
.grid { display: grid; grid-template-columns: repeat(auto-fit,minmax(220px,1fr)); gap: 14px; }
button {
  background: var(--accent, #91caff);
  color: #08111d;
  border: 0;
  border-radius: 10px;
  padding: 11px 16px;
  font: inherit;
  font-weight: 700;
  cursor: pointer;
}
footer { border-top: 1px solid #34445d; padding: 24px; color: #b9c5d5; }
:focus-visible { outline: 3px solid white; outline-offset: 3px; }
"""

js = """
document.querySelectorAll("[data-theme-toggle]").forEach(button => {
  button.addEventListener("click", () => {
    document.body.classList.toggle("high-contrast");
  });
});
"""

def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as f:
        f.write(content)

write(shared / "coop.css", css)
write(shared / "coop.js", js)

hub_links = []
manifest_stars = []

for i, (sid, display_name, identity_status) in enumerate(rows):
    sid = str(sid).lower()
    name = str(display_name)
    safe_name = html.escape(name)
    accent, panel = PALETTE[i]

    for kind, companion, description in (
        ("star", "moon", "Primary Star website foundation"),
        ("moon", "star", "Companion Moon website foundation"),
    ):
        page_dir = OUT / sid / kind
        title = f"{name} Coop {'Star' if kind == 'star' else 'Moon'}"
        subtitle = description
        companion_label = "Moon" if companion == "moon" else "Star"

        page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<meta name="theme-color" content="{panel}">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="../../shared/coop.css">
<style>
:root {{ --accent: {accent}; --panel: {panel}; }}
</style>
</head>
<body>
<header>
<nav aria-label="Main navigation">
<span class="brand">COOP</span>
<a href="../../index.html">All Stars</a>
<a href="../star/index.html">Star</a>
<a href="../moon/index.html">Moon</a>
<button type="button" data-theme-toggle>Contrast</button>
</nav>
</header>
<main>
<div class="hero">
<p class="eyebrow">Coop private development • {kind.title()}</p>
<h1>{safe_name}</h1>
<p>{subtitle}</p>
<p><strong>Identity:</strong> {html.escape(str(identity_status))}</p>
</div>
<section>
<h2>Website foundation</h2>
<p>This is a private Coop website foundation. Its final business purpose and customer-facing features await the approved Star roster.</p>
<p>No public offering, payment collection, or external deployment is enabled.</p>
</section>
<div class="grid">
<section class="tile">
<h2>Shared Coop technology</h2>
<p>Common responsive layout, navigation, accessibility, and local assets.</p>
</section>
<section class="tile">
<h2>Paired experience</h2>
<p><a href="../{companion}/index.html">Open the corresponding Coop {companion_label}</a></p>
</section>
</div>
<section>
<h2>Approval and release</h2>
<p>Private preview only. Owner approval is required before public content, publishing, or external actions.</p>
<p>Wireless-first design. No wired dependency is introduced.</p>
</section>
</main>
<footer>Coop • Private preview • Not publicly deployed</footer>
<script src="../../shared/coop.js" defer></script>
</body>
</html>
"""
        write(page_dir / "index.html", page)

    site_record = {
        "star_id": sid,
        "display_name": name,
        "identity_status": identity_status,
        "business_function": "PENDING_OWNER_APPROVED_ROSTER",
        "star_path": f"{sid}/star/index.html",
        "moon_path": f"{sid}/moon/index.html",
        "wireless_first": True,
        "owner_approval_required": True,
        "deployment": "PRIVATE_NOT_DEPLOYED",
    }
    write(OUT / sid / "site.json",
          json.dumps(site_record, indent=2) + "\n")

    hub_links.append(
        f'<article class="tile"><h2>{safe_name}</h2>'
        f'<p><a href="{sid}/star/index.html">Open Star</a> · '
        f'<a href="{sid}/moon/index.html">Open Moon</a></p></article>'
    )
    manifest_stars.append(site_record)

hub = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>Coop Stars — Private Preview</title>
<link rel="stylesheet" href="shared/coop.css">
</head>
<body>
<header><nav><span class="brand">COOP</span><span>Private Star Directory</span></nav></header>
<main>
<div class="hero">
<p class="eyebrow">Coordinated private build</p>
<h1>Coop Stars</h1>
<p>Eleven registered Stars and their eleven companion Moons.</p>
<p>Private preview only. Public deployment is disabled.</p>
</div>
<div class="grid">
{''.join(hub_links)}
</div>
</main>
<footer>Coop • Private preview • Owner approval required</footer>
</body>
</html>
"""
write(OUT / "index.html", hub)

manifest = {
    "project": "Coop Stars",
    "version": 2,
    "built_at_utc": datetime.now(timezone.utc).isoformat(),
    "registry_database": str(DB.relative_to(ROOT)),
    "registry_access": "READ_ONLY",
    "registered_stars": len(rows),
    "star_websites": len(rows),
    "moon_websites": len(rows),
    "shared_assets": ["shared/coop.css", "shared/coop.js"],
    "wireless_first": True,
    "owner_approval_required": True,
    "public_deployment": False,
    "stars": manifest_stars,
}
write(OUT / "build_manifest.json", json.dumps(manifest, indent=2) + "\n")

print("\nCOOP STARS V2 — PRIVATE BATCH BUILD")
print("Registered Stars:", len(rows))
print("Star websites:", len(rows))
print("Moon websites:", len(rows))
print("Shared foundation: created")
print("Directory:", OUT)
print("Registry modified: NO")
print("Original builder overwritten: NO")
print("Existing private builds overwritten: NO")
print("Public deployment: DISABLED")
print("Owner approval required: YES")
