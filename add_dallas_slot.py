import sqlite3

DB_PATH = "coop.sqlite3"


def add_slot(
    space_key: str,
    creator_or_lead: str,
    lane: str,
    payment_option: str,
    status: str = "held",
    db_path: str = DB_PATH,
) -> None:
  conn = sqlite3.connect(db_path)
  cur = conn.cursor()

  cur.execute(
      """
        INSERT INTO dallas_slots
        (space_key, creator_or_lead, lane, payment_option, status, is_test)
        VALUES (?, ?, ?, ?, ?, 0)
    """,
      (space_key, creator_or_lead, lane, payment_option, status),
  )

  conn.commit()
  rows = cur.execute("""
        SELECT id, space_key, creator_or_lead, lane, payment_option, status, created_at
        FROM dallas_slots
        WHERE is_test = 0
        ORDER BY id DESC
        LIMIT 5
    """).fetchall()
  conn.close()

  for r in rows:
    print(r)


if __name__ == "__main__":
  add_slot(
      space_key="studio",  # 'cook_kitchen', 'studio', or 'offices'
      creator_or_lead="First Dallas Slot",
      lane="music_studio",  # cook_kitchen, music_studio, podcast, or office
      payment_option="straightforward_money",  # '5_percent' or 'straightforward_money'
      status="held",
  )
