import os
import sqlite3
from datetime import datetime, timezone
from flask import Flask, jsonify, request

DB_PATH = os.environ.get(
    "BOOKING_DB_PATH",
    "/data/data/com.termux/files/home/coop/bookings.sqlite3",
)
DEFAULT_PAYOUT_RAIL = os.environ.get("PAYOUT_RAIL", "cashapp")

app = Flask(__name__)


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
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
        cur = conn.execute("SELECT COUNT(*) AS cnt FROM slots;")
        if cur.fetchone()["cnt"] == 0:
            conn.executemany(
                """
                INSERT INTO slots (lane_name, region, start_label, deposit_cents, total_cents, status)
                VALUES (?, ?, ?, ?, ?, 'open');
                """,
                [
                    ("Studio Session Lane", "Global / Online", "Top of Next Hour", 5000, 15000),
                    ("Workspace & Ops Lane", "Central / Remote", "Next Available Hour", 4000, 12000),
                    ("Priority Sprint Lane", "Global / Remote", "Scheduled Block", 7500, 22500),
                ],
            )
        conn.commit()


@app.get("/health")
def health():
    return jsonify({"ok": True, "service": "coop-booking-pay-app"})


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
            """
            INSERT INTO bookings (slot_id, client_name, client_contact, payout_rail, amount_cents, status, created_at)
            VALUES (?, ?, ?, ?, ?, 'pending_payment', ?);
            """,
            (slot_id, client_name, client_contact, payout_rail, slot["deposit_cents"], now),
        )
        conn.execute("UPDATE slots SET status = 'held' WHERE id = ?;", (slot_id,))
        conn.commit()
        booking = conn.execute("SELECT * FROM bookings WHERE id = ?;", (cur.lastrowid,)).fetchone()
        return jsonify(dict(booking)), 201


@app.post("/bookings/<int:booking_id>/confirm-payment")
def confirm_payment(booking_id: int):
    data = request.get_json(force=True) or {}
    tx_ref = (data.get("tx_ref") or "").strip()
    if not tx_ref:
        return jsonify({"error": "tx_ref is required"}), 400

    now = datetime.now(timezone.utc).isoformat()
    with get_conn() as conn:
        booking = conn.execute("SELECT * FROM bookings WHERE id = ?;", (booking_id,)).fetchone()
        if not booking:
            return jsonify({"error": "booking not found"}), 404

        if booking["status"] == "paid_deposit":
            return jsonify({"error": "booking deposit is already paid", "tx_ref": booking["tx_ref"]}), 409
        if booking["status"] == "cancelled":
            return jsonify({"error": "booking is cancelled"}), 400
        try:
            conn.execute(
                """
                UPDATE bookings
                SET status = 'paid_deposit', tx_ref = ?, paid_at = ?
                WHERE id = ?;
                """,
                (tx_ref, now, booking_id),
            )
            conn.execute(
                "UPDATE slots SET status = 'booked' WHERE id = ?;",
                (booking["slot_id"],),
            )
            conn.commit()
        except sqlite3.IntegrityError as exc:
            conn.rollback()
            return jsonify({"error": str(exc)}), 400

        updated = conn.execute("SELECT * FROM bookings WHERE id = ?;", (booking_id,)).fetchone()
        return jsonify(dict(updated))


init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8085"))
    app.run(host="127.0.0.1", port=port)
