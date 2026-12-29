from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sqlite3
from urllib.parse import parse_qs, urlparse

from app.marketplace_engine import (
    get_ledger_summary,
    record_booking_and_ledger,
    record_verified_payout,
)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = os.environ.get("COOP_TRAVEL_DB", str(BASE_DIR / "coop_travel.sqlite3"))
HTML_PATH = BASE_DIR / "travel_mobile.html"


def list_offers(vertical: str | None = None) -> list[dict]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        if vertical and vertical != "all":
            rows = conn.execute(
                """
                SELECT * FROM travel_offers
                WHERE vertical = ?
                ORDER BY is_sponsored DESC, member_price_cents ASC
                """,
                (vertical,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM travel_offers
                ORDER BY is_sponsored DESC, vertical ASC, member_price_cents ASC
                """
            ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def settle_ledger_entry(ledger_id: str, verification_ref: str) -> dict:
    if not verification_ref or not verification_ref.strip():
        raise ValueError("verification_ref is required to settle a ledger entry")
    now = datetime.now(timezone.utc).isoformat()
    conn = sqlite3.connect(DB_PATH)
    try:
        with conn:
            cur = conn.execute(
                """
                UPDATE revenue_ledger
                SET verification_status = 'verified_settled',
                    verification_ref = ?,
                    notes = COALESCE(notes || ' | ', '') || 'settled_at=' || ?
                WHERE ledger_id = ?
                """,
                (verification_ref.strip(), now, ledger_id),
            )
            if cur.rowcount == 0:
                raise ValueError(f"Unknown ledger_id: {ledger_id}")
        return {
            "ledger_id": ledger_id,
            "verification_status": "verified_settled",
            "verification_ref": verification_ref.strip(),
        }
    finally:
        conn.close()


class TravelHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload: dict | list, status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/travel", "/travel_mobile.html"):
            if not HTML_PATH.exists():
                self._send_json({"error": "travel_mobile.html missing"}, status=404)
                return
            content = HTML_PATH.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return

        if parsed.path == "/api/offers":
            qs = parse_qs(parsed.query)
            vertical = qs.get("vertical", ["all"])[0]
            self._send_json({"offers": list_offers(vertical)})
            return

        if parsed.path == "/api/ledger":
            self._send_json(get_ledger_summary(DB_PATH))
            return

        self._send_json({"error": "Not found"}, status=404)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            data = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON"}, status=400)
            return

        try:
            if parsed.path == "/api/book":
                result = record_booking_and_ledger(
                    db_path=DB_PATH,
                    offer_id=data["offer_id"],
                    user_ref=data.get("user_ref", "guest_user"),
                    market_code=data.get("market_code", "US"),
                    payment_method=data.get("payment_method", "cashapp"),
                    coupon_discount_cents=int(data.get("coupon_discount_cents", 0)),
                    coupon_code=data.get("coupon_code"),
                    referral_code=data.get("referral_code"),
                    payment_ref=data.get("payment_ref"),
                    source_channel=data.get("source_channel", "superbuddy71"),
                    revenue_type=data.get("revenue_type", "commission"),
                )
                self._send_json(result, status=201)
                return

            if parsed.path == "/api/verify":
                result = settle_ledger_entry(
                    ledger_id=data["ledger_id"],
                    verification_ref=data["verification_ref"],
                )
                self._send_json(result, status=200)
                return

            if parsed.path == "/api/payout":
                result = record_verified_payout(
                    db_path=DB_PATH,
                    source_channel=data.get("source_channel", "direct_b2b"),
                    revenue_type=data.get("revenue_type", "referral_fee"),
                    amount_cents=int(data["amount_cents"]),
                    payment_method=data.get("payment_method", "cashapp"),
                    verification_ref=data["verification_ref"],
                    notes=data.get("notes"),
                )
                self._send_json(result, status=201)
                return

            self._send_json({"error": "Not found"}, status=404)
        except (KeyError, ValueError, sqlite3.IntegrityError) as exc:
            self._send_json({"error": str(exc)}, status=400)


def serve(host: str = "127.0.0.1", port: int = 8790) -> None:
    server = ThreadingHTTPServer((host, port), TravelHandler)
    print(f"Coop Travel API listening on http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    serve()
