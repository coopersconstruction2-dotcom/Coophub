import json
import shutil
import sqlite3
from pathlib import Path

DB_PATH = Path("/data/data/com.termux/files/home/coop/coop.sqlite3")
BACKUP_PATH = Path("/data/data/com.termux/files/home/coop/coop.sqlite3.bak")

shutil.copy2(DB_PATH, BACKUP_PATH)
conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

for task_id in (2, 5):
    row = conn.execute("SELECT payload_json FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row and row["payload_json"]:
        data = json.loads(row["payload_json"])
        if isinstance(data.get("items"), list):
            data["items"] = list(dict.fromkeys(data["items"]))
            conn.execute(
                "UPDATE tasks SET payload_json = ? WHERE id = ?",
                (json.dumps(data), task_id),
            )

for sql in (
    "UPDATE payment_requests SET rail = 'cash_app' WHERE rail = 'paypal' AND verified_at IS NULL",
    "UPDATE payout_queue SET destination = 'cash_app' WHERE destination = 'paypal' AND verified_at IS NULL",
    "UPDATE real_leads SET rail = 'cash_app' WHERE rail = 'paypal' AND status = 'offer_sent'",
):
    conn.execute(sql)

conn.commit()
conn.close()
print(f"Backed up to {BACKUP_PATH} and applied cleanup.")
