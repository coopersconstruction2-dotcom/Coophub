import sqlite3

DB_PATH = "coop.sqlite3"


def setup_spaces(db_path: str = DB_PATH) -> None:
  conn = sqlite3.connect(db_path)
  cur = conn.cursor()

  cur.execute("""
        CREATE TABLE IF NOT EXISTS dallas_spaces (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            space_key TEXT NOT NULL UNIQUE,
            space_name TEXT NOT NULL,
            city TEXT NOT NULL DEFAULT 'Dallas, TX',
            status TEXT NOT NULL DEFAULT 'open',
            terms_summary TEXT NOT NULL,
            is_test INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

  cur.execute("""
        CREATE TABLE IF NOT EXISTS dallas_slots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            space_key TEXT NOT NULL,
            creator_or_lead TEXT NOT NULL,
            lane TEXT NOT NULL,
            payment_option TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'held',
            is_test INTEGER NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

  spaces = [
      (
          "cook_kitchen",
          "Cook / Kitchen Space",
          "Dallas, TX",
          "open",
          "Independent second lane | 5% option or straightforward money option",
          0,
      ),
      (
          "studio",
          "Studio Space",
          "Dallas, TX",
          "open",
          "Independent second lane | 5% option or straightforward money option",
          0,
      ),
      (
          "offices",
          "Offices",
          "Dallas, TX",
          "open",
          "Independent second lane | 5% option or straightforward money option",
          0,
      ),
  ]

  cur.executemany(
      """
        INSERT OR IGNORE INTO dallas_spaces
        (space_key, space_name, city, status, terms_summary, is_test)
        VALUES (?, ?, ?, ?, ?, ?)
    """,
      spaces,
  )

  conn.commit()
  rows = cur.execute("""
        SELECT space_key, space_name, city, status, terms_summary
        FROM dallas_spaces
        WHERE is_test = 0
        ORDER BY id
    """).fetchall()
  conn.close()

  for r in rows:
    print(f"{r[0]} | {r[1]} ({r[2]}) -> {r[3]} | {r[4]}")


if __name__ == "__main__":
  setup_spaces()
