import sqlite3

DB_PATH = "coop.sqlite3"


def add_dallas_slot(
    cur, space_key, creator_or_lead, lane, payment_option, status="held"
):
  cur.execute(
      """
        INSERT INTO dallas_slots
        (space_key, creator_or_lead, lane, payment_option, status, is_test)
        VALUES (?, ?, ?, ?, ?, 0)
    """,
      (space_key, creator_or_lead, lane, payment_option, status),
  )


def main():
  conn = sqlite3.connect(DB_PATH)
  cur = conn.cursor()

  # Add Cook / Kitchen slot (5% option) and Office slot (straightforward money option)
  add_dallas_slot(
      cur,
      "cook_kitchen",
      "Dallas Cook Show / Food Slot",
      "cook_kitchen",
      "5_percent",
      "held",
  )
  add_dallas_slot(
      cur,
      "offices",
      "Dallas Independent Office Slot",
      "office",
      "straightforward_money",
      "held",
  )

  conn.commit()
  rows = cur.execute("""
        SELECT id, space_key, creator_or_lead, lane, payment_option, status, created_at
        FROM dallas_slots
        WHERE is_test = 0
        ORDER BY id DESC
    """).fetchall()
  conn.close()

  for r in rows:
    print(r)


if __name__ == "__main__":
  main()
