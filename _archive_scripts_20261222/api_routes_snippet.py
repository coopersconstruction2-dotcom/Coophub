# Add this route branch inside your do_GET handler in ~/coop/server.py
# if self.path == "/api/status":
#     payload = handle_api_status()
#     body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
#     self.send_response(200)
#     self.send_header("Content-Type", "application/json; charset=utf-8")
#     self.send_header("Content-Length", str(len(body)))
#     self.end_headers()
#     self.wfile.write(body)

import json
import sqlite3
from pathlib import Path

def handle_api_status():
    coop_dir = Path.home() / "coop"
    db_path = coop_dir / "coop.sqlite3"
    manifest_path = coop_dir / "outbox" / "universal_launch_manifest.json"
    locale_count = 0
    if db_path.exists():
        conn = sqlite3.connect(db_path)
        locale_count = conn.execute("SELECT COUNT(*) FROM locale_rooms").fetchone()[0]
        conn.close()
    generated_at = None
    if manifest_path.exists():
        try:
            generated_at = json.loads(manifest_path.read_text(encoding="utf-8")).get("generated_at_utc")
        except Exception:
            generated_at = None
    return {
        "status": "ok",
        "app": "Coop",
        "locale_count": locale_count,
        "manifest_generated_at_utc": generated_at,
    }
