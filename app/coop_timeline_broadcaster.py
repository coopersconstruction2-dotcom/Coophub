#!/usr/bin/env python3
import sqlite3
import webbrowser
import urllib.parse
import subprocess
import sys

DB_PATH = "coop_timeline_broadcaster.sqlite3"
APP_URL = "https://6b20f8076c7338b3a8c0f6b8--stalwart-narwhal-ed5417.netlify.app/"

SHORT_POST = (
    "Coop's Free Phone & HD Video Call ($0.00/mo core line + HD video rooms) "
    "& the Coop App are live—sign in, let's be friends, and invite your family: "
    f"{APP_URL} #FreePhone #AppLaunch #Dallas #DFWDeals"
)

LONG_POST = (
    "Coop's Free Phone & HD Video Call ($0.00/mo core talk, text & data line + "
    "720p/1080p HD video call rooms, optional add-ons via Cash App, PayPal, or eCheck) "
    "is right inside the Coop App—music all stay, free movies, extra phone numbers, "
    "1M+ games, family & resource areas, cooking show slots, and studio slots. "
    f"Sign in, let's be friends, and invite your family: {APP_URL} "
    "#FreePhone #NewApp #Dallas #DFWDeals #WirelessDeals"
)

PLATFORMS = [
    ("Adobe Express Scheduler (Multi-Platform)", "https://new.express.adobe.com/tools/content-scheduler", LONG_POST),
    ("Buffer (Multi-Platform)", "https://publish.buffer.com/", SHORT_POST),
    ("Meta Business Suite (Facebook & Instagram)", "https://business.facebook.com/latest/composer", LONG_POST),
    ("X (Twitter) Direct Post", f"https://twitter.com/intent/tweet?text={urllib.parse.quote(SHORT_POST)}", SHORT_POST),
    ("Threads Direct Post", f"https://www.threads.net/intent/post?text={urllib.parse.quote(SHORT_POST)}", SHORT_POST),
    ("Bluesky Direct Post", f"https://bsky.app/intent/compose?text={urllib.parse.quote(SHORT_POST)}", SHORT_POST),
    ("WhatsApp Share", f"https://api.whatsapp.com/send?text={urllib.parse.quote(LONG_POST)}", LONG_POST),
]

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS timeline_queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT UNIQUE,
            launch_url TEXT,
            post_text TEXT,
            status TEXT DEFAULT 'ready'
        )
    ''')
    for name, url, text in PLATFORMS:
        cur.execute('''
            INSERT OR IGNORE INTO timeline_queue (platform, launch_url, post_text, status)
            VALUES (?, ?, ?, 'ready')
        ''', (name, url, text))
    conn.commit()
    return conn

def copy_to_clipboard(text):
    try:
        subprocess.run(["termux-clipboard-set"], input=text.encode("utf-8"), check=True)
        return True
    except Exception:
        return False

def open_url(url):
    try:
        subprocess.run(["termux-open-url", url], check=True)
    except Exception:
        webbrowser.open(url)

def main():
    conn = init_db()
    cur = conn.cursor()
    while True:
        rows = cur.execute("SELECT id, platform, launch_url, post_text, status FROM timeline_queue ORDER BY id").fetchall()
        print("\n=== COOP TIMELINE BROADCASTER (APP + FREE PHONE) ===")
        for r in rows:
            print(f"[{r[0]}] {r[1]}  -->  [{r[4].upper()}]")
        print("[A] Launch ALL Ready Platforms in Browser")
        print("[Q] Quit")
        choice = input("\nSelect number to copy text & open platform (or A / Q): ").strip().upper()
        if choice == "Q":
            break
        elif choice == "A":
            copied = copy_to_clipboard(LONG_POST)
            print("Copied full Coop App + Free Phone post to clipboard." if copied else "Clipboard ready.")
            for r in rows:
                if r[4] == "ready":
                    open_url(r[2])
                    cur.execute("UPDATE timeline_queue SET status = 'opened' WHERE id = ?", (r[0],))
            conn.commit()
        elif choice.isdigit():
            row = cur.execute("SELECT id, platform, launch_url, post_text FROM timeline_queue WHERE id = ?", (int(choice),)).fetchone()
            if row:
                copied = copy_to_clipboard(row[3])
                print(f"Copied post for {row[1]}!" if copied else f"Post text:\n{row[3]}")
                open_url(row[2])
                cur.execute("UPDATE timeline_queue SET status = 'opened' WHERE id = ?", (row[0],))
                conn.commit()
            else:
                print("Invalid selection.")
    conn.close()

if __name__ == "__main__":
    main()
