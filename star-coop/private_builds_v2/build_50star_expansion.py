import json, re, shutil, tempfile
from pathlib import Path
from datetime import datetime, timezone
from html import escape

ROOT = Path(__file__).resolve().parent
NAMES = [
    "Achernar", "Adhara", "Alcyone", "Aldebaran", "Algol",
    "Alhena", "Alioth", "Alkaid", "Almach", "Alnair",
    "Alnilam", "Alnitak", "Alphard", "Alphecca", "Alpheratz",
    "Ankaa", "Arneb", "Atlas", "Bellatrix", "Betelgeuse",
    "Caph", "Castor", "Cursa", "Diphda", "Dubhe",
    "Electra", "Elnath", "Enif", "Fomalhaut", "Gacrux",
    "Gienah", "Hadar", "Hamal", "Izar", "Kochab",
    "Markab", "Menkalinan", "Mintaka", "Mira"
]
EXPECTED = {
    "altair", "antares", "arcturus", "canopus", "capella",
    "deneb", "polaris", "rigel", "sirius", "spica", "vega"
}
MANIFEST = ROOT / "build_manifest.json"
CONFIG = ROOT / "sirius" / "site.json"
STAR_TEMPLATE = ROOT / "sirius" / "star"
MOON_TEMPLATE = ROOT / "sirius" / "moon"
DIRECTORY = ROOT / "coop_50star_directory.html"

def stop(message):
    raise SystemExit("STOP: " + message)

if not MANIFEST.is_file() or not CONFIG.is_file():
    stop("Required manifest or Sirius configuration is missing.")
if not (STAR_TEMPLATE / "index.html").is_file():
    stop("Sirius Star template is missing.")
if not (MOON_TEMPLATE / "index.html").is_file():
    stop("Sirius Moon template is missing.")
if DIRECTORY.exists():
    stop("coop_50star_directory.html already exists; preserving it.")

m = json.loads(MANIFEST.read_text())
cfg = json.loads(CONFIG.read_text())

if len(m.get("stars", [])) != 11:
    stop("Expected exactly 11 existing manifest entries.")
if {x.get("star_id") for x in m["stars"]} != EXPECTED:
    stop("Existing Star roster differs from the verified original 11.")
for key in ("registered_stars", "star_websites", "moon_websites"):
    if m.get(key) != 11:
        stop(f"Unexpected {key} value: {m.get(key)!r}")
if m.get("public_deployment") is not False:
    stop("Public deployment is not explicitly disabled.")
if cfg.get("star_id") != "sirius":
    stop("Sirius configuration does not match the expected template.")

new_entries = []
for name in NAMES:
    sid = name.lower()
    if (ROOT / sid).exists():
        stop(f"Destination already exists: {sid}")
    new_entries.append({
        "star_id": sid,
        "display_name": name,
        "identity_status": "REGISTERED_PRIVATE",
        "business_function": "PENDING_OWNER_APPROVED_ROSTER",
        "star_path": f"{sid}/star/index.html",
        "moon_path": f"{sid}/moon/index.html",
        "wireless_first": True,
        "owner_approval_required": True,
        "deployment": "PRIVATE_NOT_DEPLOYED"
    })

if len(new_entries) != 39 or len({x["star_id"] for x in new_entries}) != 39:
    stop("New Star roster validation failed.")

tmp = Path(tempfile.mkdtemp(prefix=".coop50_stage_", dir=ROOT))
try:
    for i, entry in enumerate(new_entries):
        sid, name = entry["star_id"], entry["display_name"]
        hue = round((i * 137.508) % 360)

        for source, folder in ((STAR_TEMPLATE, "star"), (MOON_TEMPLATE, "moon")):
            dest = tmp / sid / folder
            shutil.copytree(source, dest)
            page = dest / "index.html"
            html = page.read_text()

            html = html.replace("Sirius", name).replace("sirius", sid)

            theme = (
                f"\n<style>:root {{"
                f"--accent: hsl({hue} 82% 72%);"
                f"--panel: hsl({hue} 34% 19%);"
                f"}}</style>\n"
            )
            if not re.search(r"</head\s*>", html, re.I):
                stop(f"Could not safely add theme to {sid}/{folder}/index.html")
            html = re.sub(r"</head\s*>", theme + "</head>", html,
                          count=1, flags=re.I)
            page.write_text(html)

        (tmp / sid / "site.json").write_text(
            json.dumps(entry, indent=2) + "\n"
        )

    # Build a separate directory without modifying the existing home page.
    links = []
    for entry in m["stars"] + new_entries:
        sid = entry["star_id"]
        name = escape(entry["display_name"])
        links.append(
            f'<article><h2>{name}</h2>'
            f'<a href="{sid}/star/index.html">Open Star</a> · '
            f'<a href="{sid}/moon/index.html">Open Moon</a>'
            f'<p>Private preview · Business function awaiting approval</p>'
            f'</article>'
        )

    directory_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Coop — 50 Star Directory</title>
<link rel="stylesheet" href="shared/coop.css">
<style>
.directory{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:16px}
.directory article{padding:18px;border:1px solid #34445d;border-radius:16px;background:#172438}
</style></head><body><main>
<header><p class="eyebrow">Coop private development</p>
<h1>Coop Star Directory</h1>
<p>50 registered Star identities and 50 paired Moon websites.</p></header>
<div class="directory">""" + "\n".join(links) + """
</div><section><h2>Release controls</h2>
<p>Private preview only. Owner approval is required before public publishing,
external actions, or customer-facing business offerings.</p></section>
<footer>Coop • Private preview • Not publicly deployed</footer>
</main></body></html>"""
    (tmp / "coop_50star_directory.html").write_text(directory_html)

    # Prepare the manifest update without touching the original until staged files exist.
    updated = dict(m)
    updated["stars"] = m["stars"] + new_entries
    updated["registered_stars"] = 50
    updated["star_websites"] = 50
    updated["moon_websites"] = 50
    updated["built_at_utc"] = datetime.now(timezone.utc).isoformat()
    manifest_stage = tmp / "build_manifest.json"
    manifest_stage.write_text(json.dumps(updated, indent=2) + "\n")

    # Move only new directories and the new directory page into place.
    for entry in new_entries:
        shutil.move(str(tmp / entry["star_id"]), str(ROOT / entry["star_id"]))
    shutil.move(str(tmp / "coop_50star_directory.html"), str(DIRECTORY))
    shutil.move(str(manifest_stage), str(MANIFEST))

finally:
    shutil.rmtree(tmp, ignore_errors=True)

# Verify the resulting registry and private deployment settings.
check = json.loads(MANIFEST.read_text())
assert len(check["stars"]) == 50
assert check["registered_stars"] == 50
assert check["star_websites"] == 50
assert check["moon_websites"] == 50
assert check["public_deployment"] is False

for entry in new_entries:
    sid = entry["star_id"]
    assert (ROOT / entry["star_path"]).is_file()
    assert (ROOT / entry["moon_path"]).is_file()
    assert (ROOT / sid / "site.json").is_file()

print("BUILD VERIFIED")
print("Original Stars preserved: 11")
print("New Stars created: 39")
print("Star websites:", check["star_websites"])
print("Moon websites:", check["moon_websites"])
print("Total paired websites: 100")
print("Directory:", DIRECTORY.name)
print("Business functions: pending owner-approved assignments")
print("Public deployment:", check["public_deployment"])
print("Deployment status: PRIVATE_NOT_DEPLOYED")
