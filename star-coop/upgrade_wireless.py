import json
import shutil
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path.cwd()
BASE = ROOT / "star-coop/private_builds_v2"
manifest = BASE / "build_manifest.json"

if not manifest.is_file():
    raise SystemExit("STOP: V2 manifest missing.")

data = json.loads(manifest.read_text())
if data.get("registered_stars") != 11 or data.get("public_deployment") is not False:
    raise SystemExit("STOP: Unexpected build manifest.")

pages = sorted(BASE.glob("*/star/index.html")) + sorted(BASE.glob("*/moon/index.html"))
if len(pages) != 22:
    raise SystemExit(f"STOP: Expected 22 pages; found {len(pages)}.")

for page in pages:
    folder = page.parent
    for name in ("sw.js", "manifest.webmanifest", "offline.html", "coop-icon.svg"):
        if (folder / name).exists():
            raise SystemExit(f"STOP: Existing {name} found at {folder}. No changes made.")
    source = page.read_text(encoding="utf-8")
    if source.count("</head>") != 1 or source.count("</body>") != 1:
        raise SystemExit(f"STOP: Unexpected HTML structure: {page}")
    if "serviceWorker" in source:
        raise SystemExit(f"STOP: Existing service worker registration in {page}")

stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
backup = ROOT / "star-coop/backups" / f"before_wireless_{stamp}"
backup.parent.mkdir(parents=True, exist_ok=True)
shutil.copytree(BASE, backup)

sw_template = r"""
const CACHE = "coop-wireless-__CACHE_ID__-v1";
const FILES = [
  "./index.html",
  "./offline.html",
  "./manifest.webmanifest",
  "./coop-icon.svg",
  "../../shared/coop.css",
  "../../shared/coop.js"
];

self.addEventListener("install", event => {
  event.waitUntil(
    caches.open(CACHE)
      .then(cache => cache.addAll(FILES))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(
        keys.filter(key => key.startsWith("coop-wireless-") && key !== CACHE)
          .map(key => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", event => {
  const request = event.request;
  if (request.method !== "GET" || new URL(request.url).origin !== self.location.origin) return;

  if (request.mode === "navigate") {
    event.respondWith(
      fetch(request).catch(async () =>
        (await caches.match("./offline.html")) ||
        (await caches.match("./index.html"))
      )
    );
    return;
  }

  event.respondWith(
    caches.match(request).then(cached => {
      if (cached) return cached;
      return fetch(request).then(response => {
        if (response.ok) {
          const copy = response.clone();
          caches.open(CACHE).then(cache => cache.put(request, copy));
        }
        return response;
      });
    })
  );
});
"""

offline_template = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>Coop — Offline</title>
<link rel="stylesheet" href="../../shared/coop.css">
</head>
<body>
<main>
<section>
<h1>You're offline</h1>
<p>This Coop page is available when your wireless connection returns.</p>
<p>Previously cached pages and shared assets may remain available.</p>
<a href="./index.html">Try this page again</a>
</section>
</main>
</body>
</html>
"""

icon = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 192 192">
<rect width="192" height="192" rx="42" fill="#142d48"/>
<circle cx="96" cy="96" r="57" fill="none" stroke="#63b3ed" stroke-width="14"/>
<path d="M119 65a40 40 0 1 0 0 62" fill="none" stroke="#ffffff" stroke-width="13" stroke-linecap="round"/>
</svg>
"""

updated = 0
for page in pages:
    folder = page.parent
    star_id = page.parents[1].name
    kind = page.parent.name
    cache_id = f"{star_id}-{kind}"

    pwa = {
        "id": "./",
        "name": f"Coop {star_id.title()} {kind.title()}",
        "short_name": f"{star_id.title()} {kind.title()}",
        "start_url": "./index.html",
        "scope": "./",
        "display": "standalone",
        "background_color": "#0b1220",
        "theme_color": "#142d48",
        "description": "Private Coop wireless-first website.",
        "icons": [{
            "src": "./coop-icon.svg",
            "sizes": "any",
            "type": "image/svg+xml",
            "purpose": "any"
        }]
    }

    source = page.read_text(encoding="utf-8")
    source = source.replace(
        "</head>",
        '<link rel="manifest" href="./manifest.webmanifest">\n'
        '<link rel="icon" href="./coop-icon.svg" type="image/svg+xml">\n'
        "</head>",
        1
    )
    source = source.replace(
        "</body>",
        '<script>\n'
        'if ("serviceWorker" in navigator && '
        '(location.protocol === "https:" || location.hostname === "localhost")) {\n'
        '  window.addEventListener("load", () => '
        'navigator.serviceWorker.register("./sw.js").catch(() => {}));\n'
        '}\n'
        '</script>\n</body>',
        1
    )

    (folder / "manifest.webmanifest").write_text(
        json.dumps(pwa, indent=2) + "\n", encoding="utf-8"
    )
    (folder / "sw.js").write_text(
        sw_template.replace("__CACHE_ID__", cache_id), encoding="utf-8"
    )
    (folder / "offline.html").write_text(offline_template, encoding="utf-8")
    (folder / "coop-icon.svg").write_text(icon, encoding="utf-8")
    page.write_text(source, encoding="utf-8")
    updated += 1

data["wireless_first"] = True
data["pwa_support"] = True
data["offline_fallback"] = True
data["service_worker_registration"] = "HTTPS_OR_LOCALHOST_REQUIRED"
data["public_deployment"] = False
data["wireless_upgrade_at_utc"] = datetime.now(timezone.utc).isoformat()
manifest.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

print("\nCOOP WIRELESS UPGRADE")
print("Pages upgraded:", updated)
print("Service workers:", updated)
print("Web manifests:", updated)
print("Offline pages:", updated)
print("Icons:", updated)
print("Backup:", backup.relative_to(ROOT))
print("Original builder modified: NO")
print("Security store/key modified: NO")
print("Registry modified: NO")
print("Public deployment: DISABLED")
