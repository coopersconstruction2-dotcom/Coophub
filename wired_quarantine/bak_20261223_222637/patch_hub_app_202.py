#!/usr/bin/env python3
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

hub_path = Path.home() / "coop" / "hub_app.py"
src = hub_path.read_text(encoding="utf-8")

old_block = """@app.post("/bookings/<int:booking_id>/confirm-payment")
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
        try:
            conn.execute(
                "UPDATE bookings SET status = 'paid_deposit', tx_ref = ?, paid_at = ? WHERE id = ?;",
                (tx_ref, now, booking_id),
            )
            conn.execute("UPDATE slots SET status = 'booked' WHERE id = ?;", (booking["slot_id"],))
            conn.commit()
        except sqlite3.IntegrityError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(dict(conn.execute("SELECT * FROM bookings WHERE id = ?;", (booking_id,)).fetchone()))"""

new_block = """@app.post("/bookings/<int:booking_id>/confirm-payment")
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
        }), 202"""

if old_block not in src:
    print("ERROR: Could not find expected confirm_payment block in hub_app.py", file=sys.stderr)
    sys.exit(1)

stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
backup_path = Path.home() / "coop" / "repair_backups" / f"hub_app.py.{stamp}.bak"
shutil.copy2(hub_path, backup_path)
hub_path.write_text(src.replace(old_block, new_block, 1), encoding="utf-8")
print(f"Backed up to {backup_path}")
print(f"Patched {hub_path} successfully.")
