from urllib.parse import urlparse, parse_qs
from urllib.parse import urlparse
import json
import sqlite3
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path.home() / "coop"
DB_PATH = BASE_DIR / "coop.sqlite3"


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


class CoopHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if self.path == "/api/health":
            body = b'{"status":"ok"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD": self.wfile.write(body)
            return
        if self.path == "/api/status":
            payload = handle_api_status()
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/api/rooms":
            rooms_data = ["word-stage", "domain-explorer", "cash-showdown", "quick-match"]
            m_path = BASE_DIR / "outbox" / "universal_launch_manifest.json"
            if m_path.exists():
                try:
                    m_json = json.loads(m_path.read_text(encoding="utf-8"))
                    if isinstance(m_json.get("rooms"), list):
                        rooms_data = m_json["rooms"]
                except Exception:
                    pass
            body = json.dumps({"rooms": rooms_data}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/api/locales":
            conn = sqlite3.connect(DB_PATH)
            rows = conn.execute(
                "SELECT locale, market_label, headline, default_room FROM locale_rooms ORDER BY locale"
            ).fetchall()
            conn.close()
            payload = [
                {"locale": r[0], "market": r[1], "headline": r[2], "default_room": r[3]}
                for r in rows
            ]
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == "/api/travel":
            t_path = BASE_DIR / "out" / "coop_discount_stay_travel.json"
            if t_path.exists():
                body = t_path.read_text(encoding="utf-8").encode("utf-8")
            else:
                body = json.dumps({"app_name": "Coop Discount Stay/Travel", "modes": []}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        parsed = urlparse(self.path)

        if parsed.path == "/api/offers":
            try:
                db_path = BASE_DIR / "app" / "coop_travel.sqlite3"
                conn = sqlite3.connect(db_path)
                conn.row_factory = sqlite3.Row

                rows = conn.execute("""
                    SELECT
                        offer_id, vertical, provider_name,
                        title, destination, market_code,
                        list_price_cents, member_price_cents,
                        currency, commission_bps, cashback_bps,
                        points_rate, is_sponsored,
                        availability_status, updated_at,
                        last_synced_at, expires_at
                    FROM travel_offers
                    WHERE lower(availability_status) = 'available'
                      AND (
                          expires_at IS NULL
                          OR datetime(expires_at) > datetime('now')
                      )
                    ORDER BY updated_at DESC
                """).fetchall()
                qs = parse_qs(urlparse(self.path).query)
                v = (qs.get("vertical") or [""])[0].strip().lower()
                if v and v != "all":
                    rows = [r for r in rows if (r["vertical"] or "").lower() == v]

                conn.close()

                payload = json.dumps({
                    "count": len(rows),
                    "offers": [dict(r) for r in rows]
                }, ensure_ascii=False).encode("utf-8")

                self.send_response(200)
                self.send_header(
                    "Content-Type", "application/json; charset=utf-8"
                )
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            except Exception as exc:
                err = json.dumps({
                    "error": str(exc)
                }).encode("utf-8")
                self.send_response(500)
                self.send_header(
                    "Content-Type", "application/json; charset=utf-8"
                )
                self.send_header("Content-Length", str(len(err)))
                self.end_headers()
                self.wfile.write(err)
            return

        if parsed.path == "/api/ledger":
            try:
                db_path = BASE_DIR / "app" / "coop_travel.sqlite3"
                conn = sqlite3.connect(db_path)

                row = conn.execute("""
                    SELECT
                        COUNT(*) AS verified_entries,
                        COALESCE(SUM(customer_savings_cents), 0),
                        COALESCE(SUM(superbuddy71_share_cents), 0)
                    FROM revenue_ledger
                    WHERE lower(verification_status) = 'verified'
                """).fetchone()

                conn.close()

                payload = json.dumps({
                    "verified_entries": row[0],
                    "total_customer_savings_cents": row[1],
                    "total_superbuddy71_cents": row[2]
                }).encode("utf-8")

                self.send_response(200)
                self.send_header(
                    "Content-Type", "application/json; charset=utf-8"
                )
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            except Exception as exc:
                err = json.dumps({
                    "error": str(exc)
                }).encode("utf-8")
                self.send_response(500)
                self.send_header(
                    "Content-Type", "application/json; charset=utf-8"
                )
                self.send_header("Content-Length", str(len(err)))
                self.end_headers()
                self.wfile.write(err)
            return

        super().do_GET()


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8085), CoopHandler).serve_forever()
