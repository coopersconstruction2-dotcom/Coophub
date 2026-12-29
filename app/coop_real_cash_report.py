import re
import sqlite3
from pathlib import Path


def has_real_ref(notes: str) -> bool:
    if not notes:
        return False
    matches = re.findall(r"ref=([^\s|]+)", notes)
    for ref in matches:
        cleaned = ref.strip()
        if cleaned and not cleaned.startswith("<") and not cleaned.startswith("YOUR_") and "ACTUAL_" not in cleaned:
            return True
    return False


def main() -> None:
    db_path = Path.home() / "coop" / "coop.sqlite3"
    if not db_path.exists():
        print(f"Database not found at {db_path}")
        return

    with sqlite3.connect(str(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, title, lane, payout_rail, target_amount, is_test, status, notes FROM daily_pay_queue ORDER BY id"
        ).fetchall()

    verified_total = 0.0
    unverified_cleared_total = 0.0
    queued_real_total = 0.0
    test_total = 0.0

    print(f"Loaded {len(rows)} queue rows from {db_path}\n")
    for r in rows:
        amt = float(r["target_amount"] or 0.0)
        notes = r["notes"] or ""
        real_ref = has_real_ref(notes)
        is_test = int(r["is_test"] or 0) == 1
        status = r["status"] or ""

        if is_test:
            test_total += amt
            bucket = "TEST_SEED"
        elif status == "cleared_verified" and real_ref:
            verified_total += amt
            bucket = "VERIFIED_REAL_CASH"
        elif status == "cleared_verified":
            unverified_cleared_total += amt
            bucket = "CLEARED_NO_REAL_REF"
        else:
            queued_real_total += amt
            bucket = "REAL_QUEUED"

        print(f"#{r['id']} | {bucket:19s} | ${amt:6.2f} | {r['payout_rail']:8s} | {r['title']}")

    print("\n--- Summary ---")
    print(f"Verified Real Cash (cleared + real ref): ${verified_total:.2f}")
    print(f"Cleared Missing Real Ref (needs audit):  ${unverified_cleared_total:.2f}")
    print(f"Real Queued / Pending Payment:         ${queued_total := queued_real_total:.2f}")
    print(f"Test / Seed Rows (is_test=1):          ${test_total:.2f}")


if __name__ == "__main__":
    main()
