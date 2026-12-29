#!/usr/bin/env python3
from pathlib import Path
import argparse, shutil, sqlite3, subprocess, sys

DB_PATH = Path.home() / "coop/live_qvc.db"
MEDIA_ROOT = Path.home() / "coop/media"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}

def get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db(conn):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS sellers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            payout_method TEXT DEFAULT 'cashapp',
            payout_handle TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS shows (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            host_agent TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'scheduled',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seller_id INTEGER NOT NULL REFERENCES sellers(id),
            show_id INTEGER REFERENCES shows(id),
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            condition_notes TEXT DEFAULT '',
            asking_price REAL NOT NULL,
            min_price REAL,
            status TEXT NOT NULL DEFAULT 'staged',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS item_photos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
            file_path TEXT NOT NULL,
            sort_order INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS bids (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL REFERENCES items(id) ON DELETE CASCADE,
            bidder_name TEXT NOT NULL,
            amount REAL NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL REFERENCES items(id),
            buyer_name TEXT NOT NULL,
            sold_price REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'sold_pending_settlement',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()

def resolve_photo(photo_arg):
    p = Path(photo_arg).expanduser()
    if p.is_file():
        return p.resolve()
    q = photo_arg.strip().lower()
    for root in [MEDIA_ROOT, Path.home() / "storage"]:
        if root.exists():
            for c in root.rglob("*"):
                if c.is_file() and c.suffix.lower() in IMAGE_EXTS:
                    if c.name.lower() == q or c.stem.lower() == q or q in c.name.lower():
                        return c.resolve()
    raise FileNotFoundError(f"Could not find photo matching: {photo_arg}")

def preview_photo(path_str):
    p = Path(path_str)
    if not p.is_file():
        return
    if shutil.which("chafa"):
        subprocess.run(["chafa", "--size=48x18", str(p)], check=False)
    elif shutil.which("termux-open"):
        subprocess.run(["termux-open", str(p)], check=False)

def cmd_init(conn):
    init_db(conn)
    print(f"DB_READY: {DB_PATH}")
    return 0

def cmd_add_seller(conn, args):
    init_db(conn)
    cur = conn.execute("INSERT INTO sellers (name, payout_method, payout_handle) VALUES (?, ?, ?)", (args.name, args.method, args.handle))
    conn.commit()
    print(f"SELLER_ID: {cur.lastrowid} ({args.name})")
    return 0

def cmd_new_show(conn, args):
    init_db(conn)
    cur = conn.execute("INSERT INTO shows (title, host_agent, status) VALUES (?, ?, 'live')", (args.title, args.host))
    conn.commit()
    print(f"SHOW_ID: {cur.lastrowid} [{args.title}] Host: {args.host}")
    return 0

def cmd_upload(conn, args):
    init_db(conn)
    if not conn.execute("SELECT id FROM sellers WHERE id = ?", (args.seller_id,)).fetchone():
        print(f"Seller ID {args.seller_id} not found.", file=sys.stderr)
        return 1
    photos = [resolve_photo(raw) for raw in args.photos]
    cur = conn.execute(
        "INSERT INTO items (seller_id, show_id, title, description, condition_notes, asking_price, min_price, status) VALUES (?, ?, ?, ?, ?, ?, ?, 'queued')",
        (args.seller_id, args.show_id, args.title, args.desc, args.condition, args.price, args.min_price if args.min_price is not None else args.price),
    )
    item_id = cur.lastrowid
    for idx, photo in enumerate(photos, start=1):
        conn.execute("INSERT INTO item_photos (item_id, file_path, sort_order) VALUES (?, ?, ?)", (item_id, str(photo), idx))
    conn.commit()
    print(f"ITEM_QUEUED: #{item_id} '{args.title}' @ ${args.price:.2f} ({len(photos)} photo(s))")
    return 0

def cmd_rundown(conn, args):
    init_db(conn)
    sql = """
        SELECT i.id, i.title, i.asking_price, i.min_price, i.status, i.condition_notes, s.name AS seller_name,
               (SELECT COUNT(*) FROM item_photos p WHERE p.item_id = i.id) AS photo_count,
               (SELECT MAX(amount) FROM bids b WHERE b.item_id = i.id) AS top_bid
        FROM items i JOIN sellers s ON s.id = i.seller_id
    """
    params = []
    if args.show_id is not None:
        sql += " WHERE i.show_id = ?"
        params.append(args.show_id)
    sql += " ORDER BY CASE i.status WHEN 'on_air' THEN 0 WHEN 'queued' THEN 1 WHEN 'sold' THEN 2 ELSE 3 END, i.id ASC"
    rows = conn.execute(sql, params).fetchall()
    if not rows:
        print("No items in rundown.")
        return 0
    for r in rows:
        min_txt = f" (min ${r['min_price']:.2f})" if r["min_price"] is not None else ""
        bid_txt = f" | Top Bid: ${r['top_bid']:.2f}" if r["top_bid"] is not None else ""
        print(f"#{r['id']} [{r['status'].upper()}] {r['title']} - ${r['asking_price']:.2f}{min_txt}{bid_txt} | Seller: {r['seller_name']} | Photos: {r['photo_count']}")
    return 0

def cmd_go_live(conn, args):
    init_db(conn)
    item = conn.execute("SELECT i.*, s.name AS seller_name FROM items i JOIN sellers s ON s.id = i.seller_id WHERE i.id = ?", (args.item_id,)).fetchone()
    if not item:
        print(f"Item #{args.item_id} not found.", file=sys.stderr)
        return 1
    if item["status"] == "sold" and not getattr(args, "force", False):
        print(f"Item #{args.item_id} is already SOLD. Use --force to record another order.", file=sys.stderr)
        return 1
    conn.execute("UPDATE items SET status = 'queued' WHERE status = 'on_air'")
    conn.execute("UPDATE items SET status = 'on_air' WHERE id = ?", (args.item_id,))
    conn.commit()
    photos = conn.execute("SELECT file_path FROM item_photos WHERE item_id = ? ORDER BY sort_order ASC", (args.item_id,)).fetchall()
    top_bid = conn.execute("SELECT bidder_name, amount FROM bids WHERE item_id = ? ORDER BY amount DESC, id DESC LIMIT 1", (args.item_id,)).fetchone()
    print("=== LIVE AGENT / HOST CARD ===")
    print(f"ON AIR ITEM #{item['id']}: {item['title']}")
    print(f"ASK PRICE: ${item['asking_price']:.2f} | FLOOR/MIN: ${item['min_price']:.2f}")
    if top_bid:
        print(f"HIGH BID: ${top_bid['amount']:.2f} by {top_bid['bidder_name']}")
    print(f"SELLER: {item['seller_name']} | CONDITION: {item['condition_notes'] or 'N/A'}")
    print(f"PITCH NOTES: {item['description'] or 'Highlight condition, value, and instant claim.'}")
    for idx, p in enumerate(photos, start=1):
        print(f"  PHOTO {idx}: {p['file_path']}")
        if args.preview:
            preview_photo(p["file_path"])
    return 0

def cmd_bid(conn, args):
    init_db(conn)
    item = conn.execute("SELECT id, title FROM items WHERE id = ?", (args.item_id,)).fetchone()
    if not item:
        print(f"Item #{args.item_id} not found.", file=sys.stderr)
        return 1
    if item["status"] == "sold" and not getattr(args, "force", False):
        print(f"Item #{args.item_id} is already SOLD. Use --force to record another order.", file=sys.stderr)
        return 1
    cur = conn.execute("INSERT INTO bids (item_id, bidder_name, amount) VALUES (?, ?, ?)", (args.item_id, args.bidder, args.amount))
    conn.commit()
    print(f"BID_LOGGED: #{cur.lastrowid} on Item #{item['id']} ('{item['title']}') -> ${args.amount:.2f} by {args.bidder}")
    return 0

def cmd_sell(conn, args):
    init_db(conn)
    item = conn.execute("SELECT id, title, asking_price FROM items WHERE id = ?", (args.item_id,)).fetchone()
    if not item:
        print(f"Item #{args.item_id} not found.", file=sys.stderr)
        return 1
    if item["status"] == "sold" and not getattr(args, "force", False):
        print(f"Item #{args.item_id} is already SOLD. Use --force to record another order.", file=sys.stderr)
        return 1
    top_bid = conn.execute("SELECT amount FROM bids WHERE item_id = ? ORDER BY amount DESC, id DESC LIMIT 1", (args.item_id,)).fetchone()
    final_price = args.price if args.price is not None else (top_bid["amount"] if top_bid else item["asking_price"])
    conn.execute("UPDATE items SET status = 'sold' WHERE id = ?", (args.item_id,))
    cur = conn.execute("INSERT INTO orders (item_id, buyer_name, sold_price, status) VALUES (?, ?, ?, 'sold_pending_settlement')", (args.item_id, args.buyer, final_price))
    conn.commit()
    print(f"SOLD: Order #{cur.lastrowid} for Item #{item['id']} ('{item['title']}') to {args.buyer} @ ${final_price:.2f}")
    return 0

def cmd_settle(conn, args):
    init_db(conn)
    order = conn.execute("SELECT id, item_id, buyer_name, sold_price, status FROM orders WHERE id = ?", (args.order_id,)).fetchone()
    if not order:
        print(f"Order #{args.order_id} not found.", file=sys.stderr)
        return 1
    conn.execute("UPDATE orders SET status = ? WHERE id = ?", (args.status, args.order_id))
    conn.commit()
    print(f"ORDER_UPDATED: #{order['id']} -> status='{args.status}' (${order['sold_price']:.2f})")
    return 0


def cmd_close_out(conn, args):
    init_db(conn)
    item = conn.execute("SELECT id, title, asking_price, status FROM items WHERE id = ?", (args.item_id,)).fetchone()
    if not item:
        print(f"Item #{args.item_id} not found.", file=sys.stderr)
        return 1
    if item["status"] == "sold" and not getattr(args, "force", False):
        print(f"Item #{args.item_id} is already SOLD. Use --force to record another order.", file=sys.stderr)
        return 1
    top_bid = conn.execute("SELECT bidder_name, amount FROM bids WHERE item_id = ? ORDER BY amount DESC, id DESC LIMIT 1", (args.item_id,)).fetchone()
    buyer = args.buyer or (top_bid["bidder_name"] if top_bid else "Winning Bidder")
    final_price = args.price if args.price is not None else (top_bid["amount"] if top_bid else item["asking_price"])
    conn.execute("UPDATE items SET status = 'sold' WHERE id = ?", (args.item_id,))
    cur = conn.execute("INSERT INTO orders (item_id, buyer_name, sold_price, status) VALUES (?, ?, ?, 'sold_pending_settlement')", (args.item_id, buyer, final_price))
    conn.commit()
    print(f"CLOSED_SOLD: Order #{cur.lastrowid} for Item #{item['id']} ('{item['title']}') to {buyer} @ ${final_price:.2f}")
    return 0


def cmd_sellers(conn):
    init_db(conn)
    rows = conn.execute("SELECT id, name, payout_method, payout_handle, created_at FROM sellers ORDER BY id ASC").fetchall()
    if not rows:
        print("No sellers registered.")
        return 0
    for r in rows:
        handle = f" ({r['payout_handle']})" if r["payout_handle"] else ""
        print(f"Seller #{r['id']}: {r['name']} | Method: {r['payout_method']}{handle}")
    return 0

def cmd_orders(conn):
    init_db(conn)
    rows = conn.execute("""
        SELECT o.id, o.item_id, i.title, o.buyer_name, o.sold_price, o.status, o.created_at
        FROM orders o JOIN items i ON i.id = o.item_id
        ORDER BY o.id ASC
    """).fetchall()
    if not rows:
        print("No orders recorded.")
        return 0
    for r in rows:
        print(f"Order #{r['id']} | Item #{r['item_id']} ({r['title']}) | Buyer: {r['buyer_name']} | ${r['sold_price']:.2f} | Status: {r['status']}")
    return 0


def cmd_export(conn):
    init_db(conn)
    rows = conn.execute("""
        SELECT o.id, i.title, s.name as seller, o.buyer_name, o.sold_price, o.status, o.created_at
        FROM orders o 
        JOIN items i ON i.id = o.item_id
        JOIN sellers s ON s.id = i.seller_id
        ORDER BY o.id ASC
    """).fetchall()
    print("# COOP LIVE QVC - EXECUTIVE SALES & ROYALTY REPORT")
    print("| Order ID | Item Title | Seller | Buyer | Gross Sale | Owner Fee (10%) | Seller Net (90%) | Status |")
    print("|---|---|---|---|---|---|---|---|")
    total_gross = 0.0
    total_owner = 0.0
    for r in rows:
        gross = r['sold_price']
        owner_fee = gross * 0.10
        seller_net = gross * 0.90
        total_gross += gross
        total_owner += owner_fee
        print(f"| #{r['id']} | {r['title']} | {r['seller']} | {r['buyer_name']} | ${gross:.2f} | ${owner_fee:.2f} | ${seller_net:.2f} | {r['status']} |")
    print(f"\n**TOTAL GROSS SALES:** ${total_gross:.2f} | **TOTAL OWNER 10% ROYALTY:** ${total_owner:.2f}")
    return 0

def build_parser():
    p = argparse.ArgumentParser(description="Coop Live Photo-to-QVC Platform MVP")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    sub.add_parser("export")
    sub.add_parser("sellers")
    sub.add_parser("orders")
    ps = sub.add_parser("add-seller"); ps.add_argument("name"); ps.add_argument("--method", default="cashapp"); ps.add_argument("--handle", default="")
    psh = sub.add_parser("new-show"); psh.add_argument("title"); psh.add_argument("--host", default="Coop Live Agent")
    pu = sub.add_parser("upload"); pu.add_argument("seller_id", type=int); pu.add_argument("title"); pu.add_argument("price", type=float)
    pu.add_argument("--photos", nargs="+", required=True); pu.add_argument("--min-price", type=float, default=None)
    pu.add_argument("--desc", default=""); pu.add_argument("--condition", default=""); pu.add_argument("--show-id", type=int, default=None)
    pr = sub.add_parser("rundown"); pr.add_argument("--show-id", type=int, default=None)
    pl = sub.add_parser("go-live"); pl.add_argument("item_id", type=int); pl.add_argument("--preview", action="store_true")
    pb = sub.add_parser("bid"); pb.add_argument("item_id", type=int); pb.add_argument("bidder"); pb.add_argument("amount", type=float)
    psl = sub.add_parser("sell"); psl.add_argument("item_id", type=int); psl.add_argument("buyer"); psl.add_argument("--price", type=float, default=None); psl.add_argument("--force", action="store_true")
    pst = sub.add_parser("settle"); pst.add_argument("order_id", type=int); pst.add_argument("status")
    pco = sub.add_parser("close-out"); pco.add_argument("item_id", type=int); pco.add_argument("buyer", nargs="?", default=None); pco.add_argument("--price", type=float, default=None); pco.add_argument("--force", action="store_true")
    return p

def main():
    args = build_parser().parse_args()
    conn = get_conn()
    try:
        dispatch = {
            "init": lambda: cmd_init(conn),
            "export": lambda: cmd_export(conn),
            "sellers": lambda: cmd_sellers(conn),
            "orders": lambda: cmd_orders(conn),
            "add-seller": lambda: cmd_add_seller(conn, args),
            "new-show": lambda: cmd_new_show(conn, args),
            "upload": lambda: cmd_upload(conn, args),
            "rundown": lambda: cmd_rundown(conn, args),
            "go-live": lambda: cmd_go_live(conn, args),
            "bid": lambda: cmd_bid(conn, args),
            "sell": lambda: cmd_sell(conn, args),
            "settle": lambda: cmd_settle(conn, args),
            "close-out": lambda: cmd_close_out(conn, args),
        }
        return dispatch[args.command]()
    finally:
        conn.close()

if __name__ == "__main__":
    raise SystemExit(main())
