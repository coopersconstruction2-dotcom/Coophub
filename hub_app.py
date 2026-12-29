import os
import sqlite3
from datetime import datetime, timezone
from flask import Flask, jsonify, render_template_string, request

DB_PATH = os.environ.get("BOOKING_DB_PATH", "/data/data/com.termux/files/home/coop/bookings.sqlite3")
DEFAULT_PAYOUT_RAIL = os.environ.get("PAYOUT_RAIL", "bank_transfer")

HUB_LINKS = {
    "coop_app": os.environ.get("COOP_APP_URL", "https://coop-public-deploy.netlify.app"),
    "free_phone": os.environ.get("COOP_PHONE_URL", "/phone"),
    "movies": os.environ.get("COOP_MOVIES_URL", "/movies"),
    "casino_games": os.environ.get("COOP_GAMES_URL", "/casino"),
}

app = Flask(__name__)

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS slots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lane_name TEXT NOT NULL,
                region TEXT NOT NULL,
                start_label TEXT NOT NULL,
                deposit_cents INTEGER NOT NULL CHECK (deposit_cents > 0),
                total_cents INTEGER NOT NULL CHECK (total_cents >= deposit_cents),
                status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'held', 'booked'))
            );
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slot_id INTEGER NOT NULL REFERENCES slots(id),
                client_name TEXT NOT NULL,
                client_contact TEXT NOT NULL,
                payout_rail TEXT NOT NULL,
                amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
                status TEXT NOT NULL DEFAULT 'pending_payment'
                    CHECK (status IN ('pending_payment', 'paid_deposit', 'cancelled')),
                tx_ref TEXT,
                created_at TEXT NOT NULL,
                paid_at TEXT
            );
        """)
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS trg_require_tx_ref_on_paid
            BEFORE UPDATE OF status ON bookings
            FOR EACH ROW
            WHEN NEW.status = 'paid_deposit' AND (NEW.tx_ref IS NULL OR TRIM(NEW.tx_ref) = '')
            BEGIN
                SELECT RAISE(ABORT, 'tx_ref is required to mark booking as paid_deposit');
            END;
        """)
        if conn.execute("SELECT COUNT(*) AS cnt FROM slots;").fetchone()["cnt"] == 0:
            conn.executemany(
                "INSERT INTO slots (lane_name, region, start_label, deposit_cents, total_cents, status) VALUES (?, ?, ?, ?, ?, 'open');",
                [
                    ("Studio & Media Lane", "Global / Online", "Top of Next Hour", 5000, 15000),
                    ("Workspace & Ops Lane", "Central / Remote", "Next Available Hour", 4000, 12000),
                    ("Priority Sprint Lane", "Global / Remote", "Scheduled Block", 7500, 22500),
                ],
            )
        conn.commit()

@app.get("/health")
def health():
    return jsonify({"ok": True, "service": "coop-booking"})

@app.get("/slots")
def list_slots():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM slots ORDER BY id ASC;").fetchall()
        return jsonify([dict(r) for r in rows])

@app.post("/bookings")
def create_booking():
    data = request.get_json(force=True) or {}
    slot_id = data.get("slot_id")
    client_name = (data.get("client_name") or "").strip()
    client_contact = (data.get("client_contact") or "").strip()
    payout_rail = (data.get("payout_rail") or DEFAULT_PAYOUT_RAIL).strip().lower()
    if not slot_id or not client_name or not client_contact:
        return jsonify({"error": "slot_id, client_name, and client_contact are required"}), 400
    now = datetime.now(timezone.utc).isoformat()
    with get_conn() as conn:
        slot = conn.execute("SELECT * FROM slots WHERE id = ?;", (slot_id,)).fetchone()
        if not slot:
            return jsonify({"error": "slot not found"}), 404
        if slot["status"] != "open":
            return jsonify({"error": f"slot is currently {slot['status']}"}), 409
        cur = conn.execute(
            "INSERT INTO bookings (slot_id, client_name, client_contact, payout_rail, amount_cents, status, created_at) VALUES (?, ?, ?, ?, ?, 'pending_payment', ?);",
            (slot_id, client_name, client_contact, payout_rail, slot["deposit_cents"], now),
        )
        conn.execute("UPDATE slots SET status = 'held' WHERE id = ?;", (slot_id,))
        conn.commit()
        return jsonify(dict(conn.execute("SELECT * FROM bookings WHERE id = ?;", (cur.lastrowid,)).fetchone())), 201

@app.post("/bookings/<int:booking_id>/confirm-payment")
def confirm_payment(booking_id: int):
    data = request.get_json(force=True) or {}
    tx_ref = (data.get("tx_ref") or "").strip()
    if not tx_ref:
        return jsonify({"error": "tx_ref is required"}), 400
    with get_conn() as conn:
        booking = conn.execute(
            "SELECT * FROM bookings WHERE id = ?;",
            (booking_id,),
        ).fetchone()
        if not booking:
            return jsonify({"error": "booking not found"}), 404
        if booking["status"] != "pending_payment":
            return jsonify({
                "error": "Booking is not awaiting payment",
                "status": booking["status"],
            }), 409
        conn.execute(
            "UPDATE bookings SET tx_ref = ? WHERE id = ?;",
            (tx_ref, booking_id),
        )
        conn.commit()
        updated = dict(conn.execute(
            "SELECT * FROM bookings WHERE id = ?;",
            (booking_id,),
        ).fetchone())
        return jsonify({
            "message": "Reference received. Actual payment verification is still required.",
            "payment_verified": False,
            "booking": updated,
        }), 202

@app.get("/revenue-summary")
def revenue_summary():
    with get_conn() as conn:
        paid = conn.execute(
            "SELECT payout_rail, COUNT(*) AS paid_count, COALESCE(SUM(amount_cents), 0) AS paid_cents FROM bookings WHERE status = 'paid_deposit' AND tx_ref IS NOT NULL AND TRIM(tx_ref) != '' GROUP BY payout_rail;"
        ).fetchall()
        pending = conn.execute(
            "SELECT COUNT(*) AS pending_count, COALESCE(SUM(amount_cents), 0) AS pending_cents FROM bookings WHERE status = 'pending_payment';"
        ).fetchone()
        return jsonify({"verified_paid_by_rail": [dict(r) for r in paid], "unpaid_pending": dict(pending)})

BASE_STYLE = """
<style>
  :root {
    --bg: #0c1017; --card: #151c28; --card-2: #1c2636;
    --accent: #22c55e; --accent-2: #38bdf8;
    --text: #f3f6fb; --muted: #9aa7bd; --border: #283548;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; font-family: system-ui, sans-serif;
    background: radial-gradient(circle at top, #162033, var(--bg) 60%);
    color: var(--text); min-height: 100vh; padding: 20px;
  }
  .wrap { max-width: 980px; margin: 0 auto; }
  .hero {
    background: linear-gradient(135deg, rgba(34,197,94,0.18), rgba(56,189,248,0.16));
    border: 1px solid var(--border); border-radius: 18px; padding: 22px; margin-bottom: 20px;
    animation: fadeSlide 0.45s ease-out;
  }
  @keyframes fadeSlide {
    from { opacity: 0; transform: translateY(10px); }
    to { opacity: 1; transform: translateY(0); }
  }
  @keyframes pulseGlow {
    0%, 100% { box-shadow: 0 0 0 0 rgba(34, 197, 94, 0.35); }
    50% { box-shadow: 0 0 18px 2px rgba(34, 197, 94, 0.25); }
  }
  .nav-bar { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 18px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 22px; }
  .mod-card {
    background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 16px;
    transition: transform 0.2s ease, border-color 0.2s ease;
  }
  .mod-card:hover { transform: translateY(-3px); border-color: var(--accent-2); }
  .mod-card h3 { margin: 0 0 6px; font-size: 1.05rem; }
  .mod-card p { margin: 0 0 12px; color: var(--muted); font-size: 0.9rem; }
  .btn {
    display: inline-block; background: var(--accent); color: #07130b; font-weight: 700;
    text-decoration: none; border: 0; border-radius: 10px; padding: 10px 14px; cursor: pointer;
  }
  .btn-alt { background: var(--card-2); color: var(--text); border: 1px solid var(--border); }
  .live-badge {
    display: inline-block; padding: 4px 10px; border-radius: 999px;
    background: rgba(34, 197, 94, 0.16); color: #86efac; font-size: 0.8rem; font-weight: 700;
    animation: pulseGlow 2.2s infinite;
  }
  .panel { background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 18px; margin-bottom: 18px; }
  .slots { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px; }
  .slot { background: var(--card-2); border: 1px solid var(--border); border-radius: 12px; padding: 14px; }
  .row { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 10px; }
  input, select {
    background: var(--bg); color: var(--text); border: 1px solid var(--border);
    border-radius: 10px; padding: 10px 12px; flex: 1 1 180px;
  }
  pre {
    background: var(--bg); border: 1px solid var(--border); border-radius: 12px;
    padding: 12px; overflow-x: auto; color: #bbf7d0; font-size: 0.85rem;
  }
</style>
"""

HTML_HOME = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Coop Booking</title>{BASE_STYLE}</head><body><div class="wrap">
  <section class="hero">
    <span class="live-badge">COOP BOOKING LIVE</span>
    <h1 style="margin:10px 0 6px;">Coop Booking</h1>
    <p style="margin:0;color:var(--muted);">Paid Slots & Deposits plus Coop Main App, Free Phone & HD Call, Movies & Media, and Casino & Game Rooms.</p>
  </section>
  <section class="grid">
    <div class="mod-card"><h3>Coop Main App</h3><p>Full app, tools, and studio showcase.</p>
      <a class="btn" href="{{{{ links.coop_app }}}}" target="_blank" rel="noopener">Open Coop App</a></div>
    <div class="mod-card"><h3>Free Phone & HD Call</h3><p>Voice dialer and HD video room.</p>
      <a class="btn" href="{{{{ links.free_phone }}}}">Open Free Phone</a></div>
    <div class="mod-card"><h3>Movies & Media</h3><p>Screening rooms, genres, and releases.</p>
      <a class="btn" href="{{{{ links.movies }}}}">Open Movies Hub</a></div>
    <div class="mod-card"><h3>Casino & Game Rooms</h3><p>Dice, cards, logic, and arcade rooms.</p>
      <a class="btn" href="{{{{ links.casino_games }}}}">Open Casino & Games</a></div>
  </section>
  <section class="panel">
    <h2 style="margin:0 0 12px;">Coop Booking — Paid Slots & Deposits (Fixed Rates)</h2>
    <div id="slots" class="slots">Loading slots...</div>
    <form id="bookForm" class="row" style="margin-top:16px;">
      <input id="slotId" type="number" min="1" placeholder="Slot ID (e.g. 1)" required/>
      <input id="clientName" type="text" placeholder="Your Name" required/>
      <input id="clientContact" type="text" placeholder="Phone or Email" required/>
      <select id="payoutRail">
        <option value="bank_transfer">Bank Transfer</option>
        <option value="echeck">eCheck</option>
      </select>
      <button class="btn" type="submit">Hold Slot & Request Deposit</button>
    </form>
    <h3 style="margin:18px 0 8px;">Confirm Deposit With Verified Transaction Ref</h3>
    <form id="confirmForm" class="row">
      <input id="bookingId" type="number" min="1" placeholder="Booking ID (e.g. 1)" required/>
      <input id="txRef" type="text" placeholder="Verified tx_ref (required)" required/>
      <button class="btn" type="submit">Mark Deposit Paid</button>
      <button class="btn btn-alt" type="button" onclick="loadRevenue()">Refresh Revenue</button>
    </form>
    <pre id="out">Ready.</pre>
  </section>
</div>
<script>
async function loadSlots() {{
  const res = await fetch("/slots");
  const data = await res.json();
  document.getElementById("slots").innerHTML = data.map(s => `
    <div class="slot">
      <strong>#${{s.id}} — ${{s.lane_name}}</strong>
      <div style="color:var(--muted);font-size:0.88rem;margin:4px 0;">${{s.region}} • ${{s.start_label}}</div>
      <div>Deposit: <strong>$${{(s.deposit_cents/100).toFixed(2)}}</strong> / Total: $${{(s.total_cents/100).toFixed(2)}}</div>
      <div style="margin-top:6px;">Status: <strong>${{s.status}}</strong></div>
    </div>`).join("");
}}
async function loadRevenue() {{
  const res = await fetch("/revenue-summary");
  document.getElementById("out").textContent = JSON.stringify(await res.json(), null, 2);
}}
document.getElementById("bookForm").addEventListener("submit", async (e) => {{
  e.preventDefault();
  const payload = {{
    slot_id: Number(document.getElementById("slotId").value),
    client_name: document.getElementById("clientName").value,
    client_contact: document.getElementById("clientContact").value,
    payout_rail: document.getElementById("payoutRail").value
  }};
  const res = await fetch("/bookings", {{
    method: "POST", headers: {{"Content-Type": "application/json"}}, body: JSON.stringify(payload)
  }});
  const json = await res.json();
  if (json.id) document.getElementById("bookingId").value = json.id;
  document.getElementById("out").textContent = JSON.stringify(json, null, 2);
  loadSlots();
}});
document.getElementById("confirmForm").addEventListener("submit", async (e) => {{
  e.preventDefault();
  const bId = Number(document.getElementById("bookingId").value);
  const payload = {{ tx_ref: document.getElementById("txRef").value }};
  const res = await fetch(`/bookings/${{bId}}/confirm-payment`, {{
    method: "POST", headers: {{"Content-Type": "application/json"}}, body: JSON.stringify(payload)
  }});
  document.getElementById("out").textContent = JSON.stringify(await res.json(), null, 2);
  loadSlots();
}});
loadSlots();
</script></body></html>"""

@app.get("/")
def home():
    return render_template_string(HTML_HOME, links=HUB_LINKS)

HTML_PHONE = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Coop Booking — Free Phone & HD Call</title>{BASE_STYLE}</head><body><div class="wrap">
  <div class="nav-bar"><a class="btn btn-alt" href="/">Coop Booking</a><a class="btn btn-alt" href="/movies">Movies</a><a class="btn btn-alt" href="/casino">Casino</a></div>
  <section class="panel">
    <span class="live-badge">HD READY</span>
    <h1 style="margin:10px 0 6px;">Coop Free Phone & HD Video Call</h1>
    <div class="row">
      <input id="targetId" type="text" placeholder="Room Code or Contact ID"/>
      <select id="callMode"><option value="HD Video Call">HD Video Call</option><option value="Voice Call">Voice Call</option></select>
      <button class="btn" type="button" onclick="startCall()">Start Call</button>
      <a class="btn btn-alt" href="{{{{ coop_app }}}}" target="_blank" rel="noopener">Main Coop App</a>
    </div>
    <pre id="callStatus">Standby.</pre>
  </section>
</div>
<script>
function startCall() {{
  const t = document.getElementById("targetId").value.trim() || "COOP-HD-01";
  const m = document.getElementById("callMode").value;
  document.getElementById("callStatus").textContent = `${{m}} started for ${{t}} at ${{new Date().toLocaleTimeString()}}.`;
}}
</script></body></html>"""

HTML_MOVIES = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Coop Booking — Movies & Media</title>{BASE_STYLE}</head><body><div class="wrap">
  <div class="nav-bar"><a class="btn btn-alt" href="/">Coop Booking</a><a class="btn btn-alt" href="/phone">Phone</a><a class="btn btn-alt" href="/casino">Casino</a></div>
  <section class="hero"><h1 style="margin:0 0 6px;">Coop Movies & Media Hub</h1><p style="margin:0;color:var(--muted);">Screening rooms and genre channels.</p></section>
  <section class="grid">
    <div class="mod-card"><h3>Screening Room</h3><p>Featured movies and live nights.</p><button class="btn" type="button" onclick="pickMedia(\x27Screening Room\x27)">Select</button></div>
    <div class="mod-card"><h3>Genre Studio</h3><p>R&B, Soul, Pop, and Country sets.</p><button class="btn" type="button" onclick="pickMedia(\x27Genre Studio\x27)">Select</button></div>
  </section>
  <pre id="mediaOut">Pick a room.</pre>
</div>
<script>
function pickMedia(n) {{ document.getElementById("mediaOut").textContent = `Queued: ${{n}}`; }}
</script></body></html>"""

HTML_CASINO = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Coop Booking — Casino & Game Rooms</title>{BASE_STYLE}</head><body><div class="wrap">
  <div class="nav-bar"><a class="btn btn-alt" href="/">Coop Booking</a><a class="btn btn-alt" href="/phone">Phone</a><a class="btn btn-alt" href="/movies">Movies</a></div>
  <section class="hero"><h1 style="margin:0 0 6px;">Coop Casino & Game Rooms</h1><p style="margin:0;color:var(--muted);">Dice, cards, logic, and arcade rooms.</p></section>
  <section class="grid">
    <div class="mod-card"><h3>Dice Table</h3><p>Roll twin dice.</p><button class="btn" type="button" onclick="rollDice()">Roll</button></div>
    <div class="mod-card"><h3>Card Table</h3><p>Draw a three-card hand.</p><button class="btn" type="button" onclick="drawHand()">Draw</button></div>
    <div class="mod-card"><h3>Arcade Room</h3><p>Launch interactive challenges.</p><button class="btn" type="button" onclick="enterArcade()">Enter</button></div>
  </section>
  <pre id="gameOut">Ready.</pre>
</div>
<script>
function rollDice() {{
  const a = Math.floor(Math.random()*6)+1, b = Math.floor(Math.random()*6)+1;
  document.getElementById("gameOut").textContent = `Dice: [${{a}}] + [${{b}}] = ${{a+b}}`;
}}
function drawHand() {{
  const s = ["♠","♥","♦","♣"], r = ["A","K","Q","J","10","9"];
  const c = () => `${{r[Math.floor(Math.random()*r.length)]}}${{s[Math.floor(Math.random()*s.length)]}}`;
  document.getElementById("gameOut").textContent = `Hand: ${{c()}} ${{c()}} ${{c()}}`;
}}
function enterArcade() {{ document.getElementById("gameOut").textContent = "Entered Arcade Room."; }}
</script></body></html>"""

@app.get("/phone")
def phone_view():
    return render_template_string(HTML_PHONE, coop_app=HUB_LINKS["coop_app"])

@app.get("/movies")
def movies_view():
    return render_template_string(HTML_MOVIES)

@app.get("/casino")
def casino_view():
    return render_template_string(HTML_CASINO)

if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("BOOKING_APP_PORT", "8790"))
    app.run(host="127.0.0.1", port=port)

BASE_STYLE = """
<style>
  :root {
    --bg: #0c1017; --card: #151c28; --card-2: #1c2636;
    --accent: #22c55e; --accent-2: #38bdf8;
    --text: #f3f6fb; --muted: #9aa7bd; --border: #283548;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; font-family: system-ui, sans-serif;
    background: radial-gradient(circle at top, #162033, var(--bg) 60%);
    color: var(--text); min-height: 100vh; padding: 18px;
  }
  .wrap { max-width: 1040px; margin: 0 auto; }
  .hero {
    background: linear-gradient(135deg, rgba(34,197,94,0.18), rgba(56,189,248,0.16));
    border: 1px solid var(--border); border-radius: 18px; padding: 20px; margin-bottom: 18px;
    animation: fadeSlide 0.4s ease-out;
  }
  @keyframes fadeSlide {
    from { opacity: 0; transform: translateY(8px); }
    to { opacity: 1; transform: translateY(0); }
  }
  @keyframes pulseGlow {
    0%, 100% { box-shadow: 0 0 0 0 rgba(34, 197, 94, 0.35); }
    50% { box-shadow: 0 0 18px 2px rgba(34, 197, 94, 0.25); }
  }
  .nav-bar { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 16px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; margin-bottom: 18px; }
  .mod-card, .slot, .office-card {
    background: var(--card-2); border: 1px solid var(--border); border-radius: 12px; padding: 14px;
  }
  .mod-card { background: var(--card); transition: transform 0.2s ease, border-color 0.2s ease; }
  .mod-card:hover { transform: translateY(-2px); border-color: var(--accent-2); }
  .mod-card h3, .slot h4, .office-card h4 { margin: 0 0 6px; }
  .mod-card p { margin: 0 0 10px; color: var(--muted); font-size: 0.9rem; }
  .btn {
    display: inline-block; background: var(--accent); color: #07130b; font-weight: 700;
    text-decoration: none; border: 0; border-radius: 10px; padding: 10px 14px; cursor: pointer;
  }
  .btn-alt { background: var(--card-2); color: var(--text); border: 1px solid var(--border); }
  .live-badge {
    display: inline-block; padding: 4px 10px; border-radius: 999px;
    background: rgba(34, 197, 94, 0.16); color: #86efac; font-size: 0.8rem; font-weight: 700;
    animation: pulseGlow 2.2s infinite;
  }
  .panel { background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 18px; margin-bottom: 18px; }
  .row { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 10px; }
  input, select {
    background: var(--bg); color: var(--text); border: 1px solid var(--border);
    border-radius: 10px; padding: 10px 12px; flex: 1 1 170px;
  }
  .chat-box {
    background: var(--bg); border: 1px solid var(--border); border-radius: 12px;
    padding: 12px; max-height: 280px; overflow-y: auto; margin-top: 10px;
  }
  .msg { padding: 8px 10px; border-radius: 10px; margin-bottom: 8px; background: var(--card-2); }
  .msg.assistant { border-left: 3px solid var(--accent); }
  pre {
    background: var(--bg); border: 1px solid var(--border); border-radius: 12px;
    padding: 12px; overflow-x: auto; color: #bbf7d0; font-size: 0.85rem;
  }
</style>
"""

HTML_HOME = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Coop Booking</title>{BASE_STYLE}</head><body><div class="wrap">
  <section class="hero">
    <span class="live-badge">COOP BOOKING ALL-IN-ONE</span>
    <h1 style="margin:10px 0 6px;">Coop Booking</h1>
    <p style="margin:0;color:var(--muted);">Sign In, Offices, Any-Service Bookings & Deposits, AI Chat, Coop App, Free Phone & HD Call, Movies & Casino.</p>
  </section>

  <section class="grid">
    <div class="mod-card"><h3>Coop Main App</h3><p>Full app, tools, and studio hub.</p>
      <a class="btn" href="{{{{ links.coop_app }}}}" target="_blank" rel="noopener">Open Coop App</a></div>
    <div class="mod-card"><h3>AI Chat Assistant</h3><p>Live booking & service chat.</p>
      <a class="btn" href="{{{{ links.ai_chat }}}}">Open Full AI Chat</a></div>
    <div class="mod-card"><h3>Free Phone & HD Call</h3><p>Voice dialer and HD video room.</p>
      <a class="btn" href="{{{{ links.free_phone }}}}">Open Free Phone</a></div>
    <div class="mod-card"><h3>Movies & Media</h3><p>Screening rooms and genres.</p>
      <a class="btn" href="{{{{ links.movies }}}}">Open Movies Hub</a></div>
    <div class="mod-card"><h3>Casino & Game Rooms</h3><p>Dice, cards, and arcade rooms.</p>
      <a class="btn" href="{{{{ links.casino_games }}}}">Open Casino & Games</a></div>
  </section>

  <section class="panel">
    <h2 style="margin:0 0 8px;">Sign In</h2>
    <div id="authStatus" style="color:var(--muted);font-size:0.9rem;">Checking session...</div>
    <form id="loginForm" class="row">
      <input id="loginUser" type="text" placeholder="Username (e.g. admin)" required/>
      <input id="loginName" type="text" placeholder="Display Name (optional)"/>
      <input id="loginPin" type="password" placeholder="PIN (default coop2026)"/>
      <button class="btn" type="submit">Sign In</button>
      <button class="btn btn-alt" type="button" onclick="logoutUser()">Sign Out</button>
    </form>
  </section>

  <section class="panel">
    <h2 style="margin:0 0 8px;">Offices</h2>
    <div id="officesList" class="grid">Loading offices...</div>
    <form id="officeForm" class="row">
      <input id="officeName" type="text" placeholder="New Office Name" required/>
      <input id="officeLoc" type="text" placeholder="Location / Region" required/>
      <input id="officeHours" type="text" placeholder="Hours (e.g. Flexible CST/CDT)"/>
      <input id="officeServices" type="text" placeholder="Services (e.g. All Services, Studio)"/>
      <button class="btn" type="submit">Add Office</button>
    </form>
  </section>

  <section class="panel">
    <h2 style="margin:0 0 8px;">Any-Service Slots & Paid Deposits (Fixed Rates)</h2>
    <div id="slotsList" class="grid">Loading slots...</div>
    <form id="bookForm" class="row">
      <input id="slotId" type="number" min="1" placeholder="Slot ID" required/>
      <input id="serviceType" type="text" placeholder="Service Type (any service)"/>
      <input id="clientName" type="text" placeholder="Client Name" required/>
      <input id="clientContact" type="text" placeholder="Phone or Email" required/>
      <select id="payoutRail">
        <option value="bank_transfer">Bank Transfer</option>
        <option value="echeck">eCheck</option>
      </select>
      <button class="btn" type="submit">Hold Slot</button>
    </form>

    <h3 style="margin:16px 0 6px;">Confirm Deposit (Verified tx_ref) or Release Unpaid Hold</h3>
    <form id="confirmForm" class="row">
      <input id="bookingId" type="number" min="1" placeholder="Booking ID" required/>
      <input id="txRef" type="text" placeholder="Verified tx_ref (required for paid)"/>
      <button class="btn" type="submit">Mark Deposit Paid</button>
      <button class="btn btn-alt" type="button" onclick="releaseHold()">Release Unpaid Hold</button>
      <button class="btn btn-alt" type="button" onclick="loadRevenue()">Revenue Summary</button>
    </form>
    <pre id="out">Ready.</pre>
  </section>

  <section class="panel">
    <h2 style="margin:0 0 6px;">AI Chat</h2>
    <div id="homeChatLog" class="chat-box">Loading chat...</div>
    <form id="homeChatForm" class="row">
      <input id="homeChatInput" type="text" placeholder="Ask about slots, offices, services, revenue, or draft a booking..." required/>
      <button class="btn" type="submit">Send to AI</button>
    </form>
  </section>
</div>
<script>
let sessionToken = localStorage.getItem("coop_session_token") || "";
function authHeaders() {{
  const h = {{"Content-Type": "application/json"}};
  if (sessionToken) h["X-Session-Token"] = sessionToken;
  return h;
}}
async function refreshMe() {{
  const res = await fetch("/api/me", {{ headers: authHeaders() }});
  const data = await res.json();
  document.getElementById("authStatus").textContent = data.user
    ? `Signed in as ${{data.user.display_name}} (@${{data.user.username}} •${{data.user.role}})`
    : "Not signed in (Guest mode — sign in above to set your active user).";
}}
async function loadOffices() {{
  const res = await fetch("/offices");
  const rows = await res.json();
  document.getElementById("officesList").innerHTML = rows.map(o => `
    <div class="office-card">
      <h4>#${{o.id}} —${{o.office_name}}</h4>
      <div style="color:var(--muted);font-size:0.86rem;">${{o.location}} •${{o.hours_label}}</div>
      <div style="margin-top:6px;font-size:0.88rem;">${{o.services_summary}}</div>
    </div>`).join("");
}}
async function loadSlots() {{
  const res = await fetch("/slots");
  const rows = await res.json();
  document.getElementById("slotsList").innerHTML = rows.map(s => `
    <div class="slot">
      <h4>#${{s.id}} —${{s.lane_name}}</h4>
      <div style="color:var(--muted);font-size:0.85rem;">${{s.service_type}} • ${{s.region}} •${{s.start_label}}</div>
      <div style="margin-top:6px;">Deposit: <strong>$${{(s.deposit_cents/100).toFixed(2)}}</strong> / Total:$${{(s.total_cents/100).toFixed(2)}}</div>
      <div style="margin-top:4px;">Status: <strong>${{s.status}}</strong></div>
    </div>`).join("");
}}
async function loadRevenue() {{
  const res = await fetch("/revenue-summary");
  document.getElementById("out").textContent = JSON.stringify(await res.json(), null, 2);
}}
async function releaseHold() {{
  const bId = Number(document.getElementById("bookingId").value);
  const res = await fetch(`/bookings/${{bId}}/release`, {{ method: "POST" }});
  document.getElementById("out").textContent = JSON.stringify(await res.json(), null, 2);
  loadSlots();
}}
async function loadHomeChat() {{
  const res = await fetch("/api/chat");
  const msgs = await res.json();
  const box = document.getElementById("homeChatLog");
  box.innerHTML = msgs.length
    ? msgs.map(m => `<div class="msg ${{m
cat <<'PY' >> ~/coop/hub_app.py
document.getElementById("loginForm").addEventListener("submit", async (e) => {{
  e.preventDefault();
  const res = await fetch("/api/login", {{
    method: "POST", headers: {{"Content-Type": "application/json"}},
    body: JSON.stringify({{
      username: document.getElementById("loginUser").value,
      display_name: document.getElementById("loginName").value,
      pin: document.getElementById("loginPin").value
    }})
  }});
  const data = await res.json();
  if (data.token) {{ sessionToken = data.token; localStorage.setItem("coop_session_token", sessionToken); }}
  document.getElementById("out").textContent = JSON.stringify(data, null, 2);
  refreshMe();
}});
async function logoutUser() {{
  await fetch("/api/logout", {{ method: "POST", headers: authHeaders() }});
  sessionToken = "";
  localStorage.removeItem("coop_session_token");
  refreshMe();
}}
document.getElementById("officeForm").addEventListener("submit", async (e) => {{
  e.preventDefault();
  const res = await fetch("/offices", {{
    method: "POST", headers: {{"Content-Type": "application/json"}},
    body: JSON.stringify({{
      office_name: document.getElementById("officeName").value,
      location: document.getElementById("officeLoc").value,
      hours_label: document.getElementById("officeHours").value,
      services_summary: document.getElementById("officeServices").value
    }})
  }});
  document.getElementById("out").textContent = JSON.stringify(await res.json(), null, 2);
  loadOffices();
}});
document.getElementById("bookForm").addEventListener("submit", async (e) => {{
  e.preventDefault();
  const res = await fetch("/bookings", {{
    method: "POST", headers: {{"Content-Type": "application/json"}},
    body: JSON.stringify({{
      slot_id: Number(document.getElementById("slotId").value),
      service_type: document.getElementById("serviceType").value,
      client_name: document.getElementById("clientName").value,
      client_contact: document.getElementById("clientContact").value,
      payout_rail: document.getElementById("payoutRail").value
    }})
  }});
  const json = await res.json();
  if (json.id) document.getElementById("bookingId").value = json.id;
  document.getElementById("out").textContent = JSON.stringify(json, null, 2);
  loadSlots();
}});
document.getElementById("confirmForm").addEventListener("submit", async (e) => {{
  e.preventDefault();
  const bId = Number(document.getElementById("bookingId").value);
  const res = await fetch(`/bookings/${{bId}}/confirm-payment`, {{
    method: "POST", headers: {{"Content-Type": "application/json"}},
    body: JSON.stringify({{ tx_ref: document.getElementById("txRef").value }})
  }});
  document.getElementById("out").textContent = JSON.stringify(await res.json(), null, 2);
  loadSlots();
}});
document.getElementById("homeChatForm").addEventListener("submit", async (e) => {{
  e.preventDefault();
  const inp = document.getElementById("homeChatInput");
  const msg = inp.value.trim();
  if (!msg) return;
  inp.value = "";
  await fetch("/api/chat", {{
    method: "POST", headers: authHeaders(),
    body: JSON.stringify({{ message: msg }})
  }});
  loadHomeChat();
}});
refreshMe(); loadOffices(); loadSlots(); loadHomeChat();
</script></body></html>"""

HTML_CHAT = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Coop Booking — AI Chat</title>{BASE_STYLE}</head><body><div class="wrap">
  <div class="nav-bar"><a class="btn btn-alt" href="/">Coop Booking</a><a class="btn btn-alt" href="/phone">Phone</a><a class="btn btn-alt" href="/movies">Movies</a><a class="btn btn-alt" href="/casino">Casino</a></div>
  <section class="panel">
    <span class="live-badge">AI CHAT</span>
    <h1 style="margin:10px 0 6px;">Coop Booking AI Chat</h1>
    <div id="chatLog" class="chat-box" style="max-height:420px;">Loading...</div>
    <form id="chatForm" class="row">
      <input id="chatMsg" type="text" placeholder="Type your message..." required/>
      <button class="btn" type="submit">Send</button>
    </form>
  </section>
</div>
<script>
async function loadChat() {{
  const res = await fetch("/api/chat");
  const msgs = await res.json();
  const box = document.getElementById("chatLog");
  box.innerHTML = msgs.map(m => `<div class="msg ${{m.role}}"><strong>${{m.user_name}}:</strong> ${{m.content}}</div>`).join("");
  box.scrollTop = box.scrollHeight;
}}
document.getElementById("chatForm").addEventListener("submit", async (e) => {{
  e.preventDefault();
  const inp = document.getElementById("chatMsg");
  const message = inp.value.trim();
  if (!message) return;
  inp.value = "";
  await fetch("/api/chat", {{ method: "POST", headers: {{"Content-Type": "application/json"}}, body: JSON.stringify({{ message }}) }});
  loadChat();
}});
loadChat();
</script></body></html>"""

HTML_PHONE = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Coop Booking — Free Phone & HD Call</title>{BASE_STYLE}</head><body><div class="wrap">
  <div class="nav-bar"><a class="btn btn-alt" href="/">Coop Booking</a><a class="btn btn-alt" href="/chat">AI Chat</a><a class="btn btn-alt" href="/movies">Movies</a><a class="btn btn-alt" href="/casino">Casino</a></div>
  <section class="panel">
    <span class="live-badge">HD READY</span>
    <h1 style="margin:10px 0 6px;">Coop Free Phone & HD Video Call</h1>
    <div class="row">
      <input id="targetId" type="text" placeholder="Room Code or Contact ID"/>
      <select id="callMode"><option value="HD Video Call">HD Video Call</option><option value="Voice Call">Voice Call</option></select>
      <button class="btn" type="button" onclick="startCall()">Start Call</button>
      <a class="btn btn-alt" href="{{{{ coop_app }}}}" target="_blank" rel="noopener">Main Coop App</a>
    </div>
    <pre id="callStatus">Standby.</pre>
  </section>
</div>
<script>
function startCall() {{
  const t = document.getElementById("targetId").value.trim() || "COOP-HD-01";
  const m = document.getElementById("callMode").value;
  document.getElementById("callStatus").textContent = `${{m}} started for ${{t}} at ${{new Date().toLocaleTimeString()}}.`;
}}
</script></body></html>"""

HTML_MOVIES = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Coop Booking — Movies & Media</title>{BASE_STYLE}</head><body><div class="wrap">
  <div class="nav-bar"><a class="btn btn-alt" href="/">Coop Booking</a><a class="btn btn-alt" href="/chat">AI Chat</a><a class="btn btn-alt" href="/phone">Phone</a><a class="btn btn-alt" href="/casino">Casino</a></div>
  <section class="hero"><h1 style="margin:0 0 6px;">Coop Movies & Media Hub</h1><p style="margin:0;color:var(--muted);">Screening rooms and genre channels.</p></section>
  <section class="grid">
    <div class="mod-card"><h3>Screening Room</h3><p>Featured movies and live nights.</p><button class="btn" type="button" onclick="pickMedia(\x27Screening Room\x27)">Select</button></div>
    <div class="mod-card"><h3>Genre Studio</h3><p>R&B, Soul, Pop, and Country sets.</p><button class="btn" type="button" onclick="pickMedia(\x27Genre Studio\x27)">Select</button></div>
  </section>
  <pre id="mediaOut">Pick a room.</pre>
</div>
<script>
function pickMedia(n) {{ document.getElementById("mediaOut").textContent = `Queued: ${{n}}`; }}
</script></body></html>"""

HTML_CASINO = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Coop Booking — Casino & Game Rooms</title>{BASE_STYLE}</head><body><div class="wrap">
  <div class="nav-bar"><a class="btn btn-alt" href="/">Coop Booking</a><a class="btn btn-alt" href="/chat">AI Chat</a><a class="btn btn-alt" href="/phone">Phone</a><a class="btn btn-alt" href="/movies">Movies</a></div>
  <section class="hero"><h1 style="margin:0 0 6px;">Coop Casino & Game Rooms</h1><p style="margin:0;color:var(--muted);">Dice, cards, logic, and arcade rooms.</p></section>
  <section class="grid">
    <div class="mod-card"><h3>Dice Table</h3><p>Roll twin dice.</p><button class="btn" type="button" onclick="rollDice()">Roll</button></div>
    <div class="mod-card"><h3>Card Table</h3><p>Draw a three-card hand.</p><button class="btn" type="button" onclick="drawHand()">Draw</button></div>
    <div class="mod-card"><h3>Arcade Room</h3><p>Launch interactive challenges.</p><button class="btn" type="button" onclick="enterArcade()">Enter</button></div>
  </section>
  <pre id="gameOut">Ready.</pre>
</div>
<script>
function rollDice() {{
  const a = Math.floor(Math.random()*6)+1, b = Math.floor(Math.random()*6)+1;
  document.getElementById("gameOut").textContent = `Dice: [${{a}}] + [${{b}}] = ${{a+b}}`;
}}
function drawHand() {{
  const s = ["♠","♥","♦","♣"], r = ["A","K","Q","J","10","9"];
  const c = () => `${{r[Math.floor(Math.random()*r.length)]}}${{s[Math.floor(Math.random()*s.length)]}}`;
  document.getElementById("gameOut").textContent = `Hand: ${{c()}} ${{c()}} ${{c()}}`;
}}
function enterArcade() {{ document.getElementById("gameOut").textContent = "Entered Arcade Room."; }}
</script></body></html>"""

@app.get("/")
def home():
    return render_template_string(HTML_HOME, links=HUB_LINKS)

@app.get("/chat")
def chat_view():
    return render_template_string(HTML_CHAT)

@app.get("/phone")
def phone_view():
    return render_template_string(HTML_PHONE, coop_app=HUB_LINKS["coop_app"])

@app.get("/movies")
def movies_view():
    return render_template_string(HTML_MOVIES)

@app.get("/casino")
def casino_view():
    return render_template_string(HTML_CASINO)

if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("BOOKING_APP_PORT", "8790"))
    app.run(host="127.0.0.1", port=port)
