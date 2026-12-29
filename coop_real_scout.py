import json
import sqlite3
import urllib.request

DB_PATH = "/data/data/com.termux/files/home/coop/real_leads.db"
FEED_URL = "https://remoteok.com/api"

INCLUDE_ANY = ("python", "ai", "automation", "agent", "script", "bot", "scraping", "data")
EXCLUDE_ANY = (
    "director", "vp ", "head of", "mainframe", "ukraine",
    "principal", "staff ", "lead ", "sr.", "senior", "manager"
)

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id TEXT PRIMARY KEY,
            title TEXT,
            company TEXT,
            url TEXT,
            tags TEXT,
            status TEXT DEFAULT 'new'
        )
    """)
    conn.commit()
    return conn

def fetch_leads():
    req = urllib.request.Request(
        FEED_URL,
        headers={"User-Agent": "Mozilla/5.0 CoopScout/1.0"}
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return [row for row in data if isinstance(row, dict) and row.get("position")]

def run_scout():
    conn = init_db()
    rows = fetch_leads()
    matched = 0
    for row in rows:
        title = row.get("position", "")
        company = row.get("company", "")
        tags = ", ".join(row.get("tags", []))
        haystack = f"{title} {company} {tags}".lower()

        if any(bad in haystack for bad in EXCLUDE_ANY):
            continue
        if not any(k in haystack for k in INCLUDE_ANY):
            continue

        lead_id = str(row.get("id") or row.get("slug") or title)
        url = row.get("url") or f"https://remoteok.com/l/{row.get('slug', '')}"
        conn.execute(
            "INSERT OR REPLACE INTO leads (id, title, company, url, tags, status) VALUES (?, ?, ?, ?, ?, 'new')",
            (lead_id, title, company, url, tags)
        )
        matched += 1
        print(f"- [{lead_id}] {title} @ {company} -> {url}")

    conn.commit()
    print(f"Matches found: {matched}")
    conn.close()

if __name__ == "__main__":
    run_scout()
