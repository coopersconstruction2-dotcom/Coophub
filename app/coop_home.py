import html
import sqlite3
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

DB_PATH = Path("/data/data/com.termux/files/home/coop/output/real_earnings.sqlite3")
PULSE_SCRIPT = Path("/data/data/com.termux/files/home/coop/app/coop_pulse.py")


def init_chat_table():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS coop_chat_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    conn.close()


def get_pulse_text():
    if not PULSE_SCRIPT.exists():
        return "coop_pulse.py not found."
    res = subprocess.run(
        ["python3", str(PULSE_SCRIPT)],
        capture_output=True,
        text=True,
        timeout=10,
    )
    return (res.stdout or res.stderr or "").strip()


def get_messages(limit=25):
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT sender, message, created_at FROM coop_chat_log ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return list(reversed(rows))


def add_message(sender, message):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO coop_chat_log (sender, message) VALUES (?, ?)",
        (sender, message),
    )
    conn.commit()
    conn.close()



import json as _json
import sqlite3 as _sqlite3
from pathlib import Path as _Path

_COOP_DB = _Path.home() / "coop" / "coop.sqlite3"
_RAIL_CFG = _Path.home() / "coop" / "rail_choice.json"

def _coop_cols(conn, table):
    return {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}

def get_bank_summary():
    out = {"counts": {}, "missing_ref_unverified": 0, "error": None}
    if not _COOP_DB.exists():
        out["error"] = "coop.sqlite3 not found"
        return out
    conn = _sqlite3.connect(f"file:{_COOP_DB}?mode=ro", uri=True, timeout=5.0)
    conn.row_factory = _sqlite3.Row
    try:
        cols = _coop_cols(conn, "payout_queue")
        if "status" in cols:
            for r in conn.execute("SELECT COALESCE(status,'unknown') AS st, COUNT(*) AS c FROM payout_queue GROUP BY st"):
                out["counts"][r["st"]] = r["c"]
        if "status" in cols and "tx_ref" in cols:
            r = conn.execute("""
                SELECT COUNT(*) AS c FROM payout_queue
                WHERE status IN ('cashed_out','verified_settled','unverified_cashed_out')
                  AND (tx_ref IS NULL OR TRIM(tx_ref) = '')
            """).fetchone()
            out["missing_ref_unverified"] = r["c"] if r else 0
    except _sqlite3.Error as e:
        out["error"] = str(e)
    finally:
        conn.close()
    return out

def get_office_summary():
    out = {"slots_total": 0, "slots_booked": 0, "rail_choice": "unset", "error": None}
    if _RAIL_CFG.exists():
        try:
            d = _json.loads(_RAIL_CFG.read_text(encoding="utf-8"))
            out["rail_choice"] = d.get("rail") or d.get("default_rail") or "configured"
        except Exception:
            out["rail_choice"] = "unreadable"
    if not _COOP_DB.exists():
        return out
    conn = _sqlite3.connect(f"file:{_COOP_DB}?mode=ro", uri=True, timeout=5.0)
    conn.row_factory = _sqlite3.Row
    try:
        cols = _coop_cols(conn, "dallas_slots")
        if cols:
            out["slots_total"] = conn.execute("SELECT COUNT(*) AS c FROM dallas_slots").fetchone()["c"]
            if "status" in cols:
                out["slots_booked"] = conn.execute("SELECT COUNT(*) AS c FROM dallas_slots WHERE LOWER(status)='booked'").fetchone()["c"]
    except _sqlite3.Error as e:
        out["error"] = str(e)
    finally:
        conn.close()
    return out


import hmac as _hmac
import hashlib as _hashlib
import json as _auth_json
import time as _auth_time
from http import cookies as _http_cookies
from pathlib import Path as _AuthPath

_AUTH_FILE = _AuthPath.home() / ".coop_sec" / "home_auth.json"

def _load_auth():
    if not _AUTH_FILE.exists():
        return None
    try:
        return _auth_json.loads(_AUTH_FILE.read_text(encoding="utf-8"))
    except Exception:
        return None

def _verify_password(password: str, cfg: dict) -> bool:
    if not cfg or not password:
        return False
    dk = _hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        cfg["salt"].encode("utf-8"),
        int(cfg.get("iter", 390_000)),
    ).hex()
    return _hmac.compare_digest(dk, cfg["hash"])

def _sign_token(cfg: dict, expires_ts: int) -> str:
    msg = f"coop_owner:{expires_ts}".encode("utf-8")
    sig = _hmac.new(cfg["cookie_secret"].encode("utf-8"), msg, _hashlib.sha256).hexdigest()
    return f"{expires_ts}.{sig}"

def _is_authenticated(handler, cfg: dict) -> bool:
    raw_cookie = handler.headers.get("Cookie", "")
    if not raw_cookie or not cfg:
        return False
    jar = _http_cookies.SimpleCookie()
    try:
        jar.load(raw_cookie)
    except Exception:
        return False
    morsel = jar.get("coop_session")
    if not morsel or "." not in morsel.value:
        return False
    exp_s, sig = morsel.value.split(".", 1)
    try:
        exp = int(exp_s)
    except ValueError:
        return False
    if _auth_time.time() > exp:
        return False
    expected = _sign_token(cfg, exp).split(".", 1)[1]
    return _hmac.compare_digest(sig, expected)


def _login_page(error_msg: str = "") -> bytes:
    err = f'<p style="color:#f85149;margin:0 0 12px 0;">{error_msg}</p>' if error_msg else ""
    html = f"""<!doctype html>
<html>
<head><meta charset="utf-8"><title>Coop Lock</title></head>
<body style="background:#0d1117;color:#e6edf3;font-family:sans-serif;max-width:420px;margin:64px auto;padding:0 16px;">
  <div style="background:#161b22;padding:20px;border-radius:8px;border:1px solid #30363d;">
    <h1 style="margin:0 0 12px 0;font-size:20px;">Coop Owner Lock</h1><form method="POST" action="/logout" style="display:inline;margin-left:8px;"><button type="submit">Lock Coop</button></form>
    <p style="color:#8b949e;margin:0 0 14px 0;font-size:14px;">Office, Bank, Pulse, and Chat require your password.</p>
    {err}
    <form method="POST" action="/login">
      <input type="password" name="password" placeholder="Enter password" required autofocus
             style="width:100%;box-sizing:border-box;padding:10px;border-radius:6px;border:1px solid #30363d;background:#0d1117;color:#e6edf3;margin-bottom:12px;">
      <button type="submit" style="width:100%;padding:10px;border-radius:6px;border:0;background:#238636;color:#fff;font-weight:600;">Unlock</button>
    </form>
  </div>
</body>
</html>"""
    return html.encode("utf-8")

def _session_cookie_header(cfg: dict, max_age: int = 43200) -> str:
    exp = int(_auth_time.time()) + max_age
    token = _sign_token(cfg, exp)
    return f"coop_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={max_age}"

def _clear_cookie_header() -> str:
    return "coop_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0"

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        cfg = _load_auth()
        if cfg is None:
            self.send_response(503)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"Locked: ~/.coop_sec/home_auth.json is missing or unreadable.\n")
            return
        if self.path == "/login":
            body = _login_page()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if not _is_authenticated(self, cfg):
            self.send_response(303)
            self.send_header("Location", "/login")
            self.end_headers()
            return
        pulse = html.escape(get_pulse_text())
        msgs = get_messages()
        msg_html = "".join(
            f"<div style='margin:6px 0;padding:8px;background:#1e242b;border-radius:6px;'>"
            f"<strong>{html.escape(s)}</strong> <small style='color:#9aa5b1;'>({html.escape(t)})</small><br>"
            f"{html.escape(m)}</div>"
            for s, m, t in msgs
        ) or "<p style='color:#9aa5b1;'>No messages logged yet.</p>"

        bank = get_bank_summary()
        office = get_office_summary()
        bank_badges = " ".join(
            f"<span style='display:inline-block;margin:2px 4px 2px 0;padding:3px 8px;border-radius:999px;background:#26303d;font-size:12px;'>"
            f"{html.escape(str(k))}: <strong>{int(v)}</strong></span>"
            for k, v in bank["counts"].items()
        ) or "<span style='color:#9aa5b1;'>No queue rows</span>"
        bank_alert = (
            f"<div style='margin-top:8px;padding:8px;border-radius:6px;background:#4a2511;color:#ffd8b8;'>"
            f"Guardrail alert: {bank['missing_ref_unverified']} row(s) lack a <code>tx_ref</code>. "
            f"Reconcile via <code>python3 settle_rail.py &lt;rail_name&gt; &lt;ACTUAL_REF&gt;</code>.</div>"
            if bank["missing_ref_unverified"] else ""
        )
        bank_html = (
            "<section style='padding:12px;background:#161b22;border-radius:8px;margin-bottom:12px;'>"
            "<h2 style='margin:0 0 8px 0;font-size:16px;'>Bank / Ledger (Read-Only)</h2>"
            f"<div>{bank_badges}</div>{bank_alert}"
            "<p style='margin:8px 0 0 0;font-size:12px;color:#9aa5b1;'>"
            "Weekly closeout: run <code>settle_rail.py</code> after matching bank statement IDs.</p></section>"
        )
        office_html = (
            "<section style='padding:12px;background:#161b22;border-radius:8px;margin-bottom:12px;'>"
            "<h2 style='margin:0 0 8px 0;font-size:16px;'>Office / Ops</h2>"
            f"<p style='margin:4px 0;'>Slots booked: <strong>{office['slots_booked']}</strong> / {office['slots_total']}</p>"
            f"<p style='margin:4px 0;'>Active rail config: <code>{html.escape(str(office['rail_choice']))}</code></p>"
            "<p style='margin:4px 0;font-size:12px;color:#9aa5b1;'>"
            "Terms: 100% solo / direct, Net 15 settlement guard, <code>rail_choice.json</code> gitignored.</p></section>"
        )
        page = f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>Coop Home</title>
</head>
<body style="background:#0d1117;color:#e6edf3;font-family:sans-serif;max-width:900px;margin:24px auto;padding:0 16px;">
  <h1>Coop Home</h1>
  {office_html}
  {bank_html}
  <section style="padding:12px;background:#161b22;border-radius:8px;margin-bottom:12px;">
    <h2 style="margin:0 0 8px 0;font-size:16px;">Pulse</h2>
    <pre style="white-space:pre-wrap;margin:0;">{pulse}</pre>
  </section>
  <section style="padding:12px;background:#161b22;border-radius:8px;margin-bottom:12px;">
    <h2 style="margin:0 0 8px 0;font-size:16px;">Chat</h2>
    {msg_html}
    <form method="POST" action="/send" style="margin-top:12px;">
      <input type="text" name="message" placeholder="Write a check-in or note for Coop..." required>
      <button type="submit">Send</button>
    </form>
  </section>
</body>
</html>"""
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page.encode("utf-8"))

    def do_POST(self):
        if self.path == "/send":
            length = int(self.headers.get("Content-Length", "0"))
            raw = getattr(self, "_post_body", None); body = (raw if raw is not None else self.rfile.read(length)).decode("utf-8", errors="replace")
            fields = parse_qs(body)
            msg = (fields.get("message", [""])[0]).strip()
            if msg:
                add_message("You", msg)
                add_message("Coop", f"Logged check-in. Latest status:\n{get_pulse_text()}")
        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    init_chat_table()
    server = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    print("Serving Coop Home at http://127.0.0.1:8765 (Ctrl+C to stop)")
    server.serve_forever()
