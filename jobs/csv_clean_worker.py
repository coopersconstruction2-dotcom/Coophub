import csv
import sqlite3
import sys
from pathlib import Path


def clean_csv_to_sqlite(csv_path: str, db_path: str, key_col: str) -> None:
    src = Path(csv_path)
    dst = Path(db_path)
    dst.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(dst)
    cur = conn.cursor()

    with src.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        raw_headers = reader.fieldnames or []
        headers = [h.strip() for h in raw_headers if h and h.strip()]
        if key_col not in headers:
            raise ValueError(f"key_col '{key_col}' not found in headers: {headers}")

        cols_sql = ", ".join(f'"{h}" TEXT' for h in headers)
        cur.execute(f"CREATE TABLE IF NOT EXISTS clean_records ({cols_sql})")
        cur.execute(
            f'CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_key ON clean_records ("{key_col}")'
        )

        seen = 0
        inserted = 0
        placeholders = ", ".join("?" for _ in headers)
        col_list = ", ".join(f'"{h}"' for h in headers)
        key_idx = headers.index(key_col)

        for row in reader:
            seen += 1
            vals = [(row.get(h) or "").strip() for h in headers]
            if not vals[key_idx]:
                continue
            cur.execute(
                f"INSERT OR IGNORE INTO clean_records ({col_list}) VALUES ({placeholders})",
                vals,
            )
            if cur.rowcount > 0:
                inserted += 1

    conn.commit()
    total = cur.execute("SELECT COUNT(*) FROM clean_records").fetchone()[0]
    conn.close()
    print(
        f"Processed={seen} | Inserted={inserted} | "
        f"DuplicatesSkipped={seen - inserted} | TotalInDB={total}"
    )


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python3 csv_clean_worker.py <input.csv> <output.sqlite3> <unique_column>")
        sys.exit(1)
    clean_csv_to_sqlite(sys.argv[1], sys.argv[2], sys.argv[3])
