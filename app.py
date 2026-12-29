import os
import secrets
import sqlite3
from flask import Flask, g, jsonify, render_template_string, request

DB_PATH = os.environ.get(
    "BOOKING_DB_PATH",
    "/data/data/com.termux/files/home/coop/bookings.sqlite3",
)

HUB_LINKS = {
    "coop_app": "/",
    "chat": "/chat",
    "phone": "/phone",
    "movies": "/movies",
    "casino": "/casino",
}

app = Flask(__name__)
SESSIONS = {}

OFFICES = [
    {"id": 1, "name": "Main Hub Desk", "location": "Floor 1 - North"},
    {"id": 2, "name": "Creator Studio", "location": "Floor 2 - West"},
    {"id": 3, "name": "Lounge & Arcade", "location": "Floor 1 - East"},
]


def get_db():
    if "db" not in g:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        g.db = conn
    return g.db


@app.teardown_appcontext
def close_db(error):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS slots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            office_id INTEGER NOT NULL DEFAULT 1,
            label TEXT NOT NULL,
            price_cents INTEGER NOT NULL DEFAULT 2500,
            is_available INTEGER NOT NULL DEFAULT 1
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slot_id INTEGER NOT NULL,
            customer_name TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'reserved',
            amount_cents INTEGER NOT NULL DEFAULT 2500,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (slot_id) REFERENCES slots(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    cur.execute("SELECT COUNT(*) FROM slots")
    if cur.fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO slots (office_id, label, price_cents, is_available) VALUES (?, ?, ?, ?)",
            [
                (1, "09:00 - 11:00", 2500, 1),
                (1, "11:00 - 13:00", 2500, 1),
                (2, "14:00 - 16:00", 4000, 1),
            ],
        )

    conn.commit()
    conn.close()


def current_user():
    auth_header = request.headers.get("Authorization", "")
    token = auth_header.replace("Bearer ", "").strip() if auth_header.startswith("Bearer ") else ""
    if not token:
        token = request.headers.get("X-Auth-Token", "").strip()
    return SESSIONS.get(token)


@app.get("/api/me")
def api_me():
    user = current_user()
    if not user:
        return jsonify({"authenticated": False, "user": None}), 200
    return jsonify({"authenticated": True, "user": user}), 200


@app.post("/api/login")
def api_login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or data.get("user") or "member").strip()
    role = (data.get("role") or "member").strip()
    token = secrets.token_hex(16)
    user = {"username": username, "role": role}
    SESSIONS[token] = user
    return jsonify({"ok": True, "token": token, "user": user}), 200


@app.post("/api/logout")
def api_logout():
    auth_header = request.headers.get("Authorization", "")
    token = auth_header.replace("Bearer ", "").strip() if auth_header.startswith("Bearer ") else ""
    if not token:
        token = request.headers.get("X-Auth-Token", "").strip()
    SESSIONS.pop(token, None)
    return jsonify({"ok": True}), 200


@app.get("/offices")
def get_offices():
    return jsonify({"offices": OFFICES}), 200


@app.get("/slots")
def get_slots():
    db = get_db()
    office_id = request.args.get("office_id", type=int)
    if office_id is not None:
        rows = db.execute("SELECT * FROM slots WHERE office_id = ? ORDER BY id", (office_id,)).fetchall()
    else:
        rows = db.execute("SELECT * FROM slots ORDER BY id").fetchall()
    return jsonify({"slots": [dict(r) for r in rows]}), 200


@app.post("/bookings")
def create_booking():
    data = request.get_json(silent=True) or {}
    slot_id = data.get("slot_id")
    user = current_user()
    customer_name = (
        data.get("customer_name")
        or (user["username"] if user else None)
        or "Guest"
    ).strip()

    if not slot_id:
        return jsonify({"error": "slot_id is required"}), 400

    db = get_db()
    slot = db.execute("SELECT * FROM slots WHERE id = ?", (slot_id,)).fetchone()
    if not slot:
        return jsonify({"error": "Slot not found"}), 404
    if not slot["is_available"]:
        return jsonify({"error": "Slot is already booked"}), 409

    amount_cents = int(data.get("amount_cents") or slot["price_cents"])
    status = (data.get("status") or "reserved").strip()

    cur = db.execute(
        """
        INSERT INTO bookings (slot_id, customer_name, status, amount_cents)
        VALUES (?, ?, ?, ?)
        """,
        (slot_id, customer_name, status, amount_cents),
    )
    db.execute("UPDATE slots SET is_available = 0 WHERE id = ?", (slot_id,))
    db.commit()

    booking = db.execute("SELECT * FROM bookings WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify({"ok": True, "booking": dict(booking)}), 201


@app.post("/bookings/<int:booking_id>/confirm-payment")
def confirm_payment(booking_id):
    db = get_db()
    booking = db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    if not booking:
        return jsonify({"error": "Booking not found"}), 404

    db.execute(
        "UPDATE bookings SET status = 'paid_deposit' WHERE id = ?",
        (booking_id,),
    )
    db.commit()
    updated = db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    return jsonify({"ok": True, "booking": dict(updated)}), 200


@app.post("/bookings/<int:booking_id>/release")
def release_booking(booking_id):
    db = get_db()
    booking = db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    if not booking:
        return jsonify({"error": "Booking not found"}), 404

    db.execute(
        "UPDATE bookings SET status = 'released' WHERE id = ?",
        (booking_id,),
    )
    db.execute(
        "UPDATE slots SET is_available = 1 WHERE id = ?",
        (booking["slot_id"],),
    )
    db.commit()
    updated = db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    return jsonify({"ok": True, "booking": dict(updated)}), 200


@app.get("/revenue-summary")
def revenue_summary():
    db = get_db()
    total_row = db.execute(
        "SELECT COALESCE(SUM(amount_cents), 0) AS total_cents, COUNT(*) AS total_bookings FROM bookings"
    ).fetchone()
    paid_row = db.execute(
        """
        SELECT COALESCE(SUM(amount_cents), 0) AS paid_cents, COUNT(*) AS paid_bookings
        FROM bookings
        WHERE status IN ('paid_deposit', 'paid', 'confirmed')
        """
    ).fetchone()

    return jsonify(
        {
            "total_bookings": total_row["total_bookings"],
            "total_cents": total_row["total_cents"],
            "paid_bookings": paid_row["paid_bookings"],
            "paid_cents": paid_row["paid_cents"],
        }
    ), 200


@app.get("/api/chat")
def get_chat():
    db = get_db()
    rows = db.execute(
        "SELECT id, sender, message, created_at FROM chat_messages ORDER BY id ASC LIMIT 100"
    ).fetchall()
    return jsonify({"messages": [dict(r) for r in rows]}), 200


@app.post("/api/chat")
def post_chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"error": "message is required"}), 400

    user = current_user()
    sender = (data.get("sender") or (user["username"] if user else "Guest")).strip()

    db = get_db()
    cur = db.execute(
        "INSERT INTO chat_messages (sender, message) VALUES (?, ?)",
        (sender, message),
    )
    db.commit()
    row = db.execute(
        "SELECT id, sender, message, created_at FROM chat_messages WHERE id = ?",
        (cur.lastrowid,),
    ).fetchone()
    return jsonify({"ok": True, "message": dict(row)}), 201


HTML_HOME = """<!doctype html><html><body><h1>Co-op Hub</h1><p>Port ready.</p></body></html>"""
HTML_CHAT = """<!doctype html><html><body><h1>Chat</h1><div id="chatLog"></div></body></html>"""
HTML_PHONE = """<!doctype html><html><body><h1>Phone</h1><a href="{{ coop_app }}">Back</a></body></html>"""
HTML_MOVIES = """<!doctype html><html><body><h1>Movies</h1></body></html>"""
HTML_CASINO = """<!doctype html><html><body><h1>Casino</h1><div id="gameOut"></div><script>
function drawHand() {
  const s = ["♠","♥","♦","♣"], r = ["A","K","Q","J","10","9"];
  const c = () => `${r[Math.floor(Math.random()*r.length)]}${s[Math.floor(Math.random()*s.length)]}`;
  document.getElementById("gameOut").textContent = `Hand: ${c()} ${c()} ${c()}`;
}
function enterArcade() {
  document.getElementById("gameOut").textContent = "Entered Arcade Room.";
}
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
