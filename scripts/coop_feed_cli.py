import argparse
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path("/data/data/com.termux/files/home/coop/coop.sqlite3")


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS vendor_plugins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hub_slug TEXT NOT NULL,
            business_name TEXT NOT NULL,
            promo_offer TEXT NOT NULL DEFAULT '',
            contact_info TEXT NOT NULL DEFAULT '',
            preferred_rail TEXT NOT NULL DEFAULT 'cash_app',
            status TEXT NOT NULL DEFAULT 'active',
            created_at TEXT NOT NULL
        )
        """
    )
    return conn


def cmd_post(args):
    now = datetime.now(timezone.utc).isoformat()
    conn = connect()
    cur = conn.execute(
        """
        INSERT INTO creator_posts (
            hub_slug, place_id, creator_name, media_type, media_ref,
            caption, is_live, verified_views, reward_status, vibe_mode, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, 0, 'tracking', ?, ?)
        """,
        (
            args.hub,
            args.place_id,
            args.creator,
            args.media_type,
            args.media_ref,
            args.caption,
            1 if args.live else 0,
            args.mode,
            now,
        ),
    )
    conn.commit()
    print(f"Created post #{cur.lastrowid} in hub={args.hub} mode={args.mode}")
    conn.close()


def cmd_vendor(args):
    now = datetime.now(timezone.utc).isoformat()
    conn = connect()
    cur = conn.execute(
        """
        INSERT INTO vendor_plugins (
            hub_slug, business_name, promo_offer, contact_info, preferred_rail, status, created_at
        )
        VALUES (?, ?, ?, ?, ?, 'active', ?)
        """,
        (args.hub, args.name, args.promo, args.contact, args.rail, now),
    )
    conn.commit()
    print(f"Registered vendor #{cur.lastrowid}: {args.name} ({args.hub}, rail={args.rail})")
    conn.close()


def cmd_comment(args):
    now = datetime.now(timezone.utc).isoformat()
    conn = connect()
    cur = conn.execute(
        "INSERT INTO post_comments (post_id, author_name, comment_text, created_at) VALUES (?, ?, ?, ?)",
        (args.post_id, args.author, args.text, now),
    )
    conn.commit()
    print(f"Added comment #{cur.lastrowid} on post #{args.post_id}")
    conn.close()


def cmd_views(args):
    conn = connect()
    row = conn.execute("SELECT verified_views, reward_status FROM creator_posts WHERE id = ?", (args.post_id,)).fetchone()
    if not row:
        print(f"Post #{args.post_id} not found")
        conn.close()
        return
    new_views = int(row["verified_views"]) + int(args.add)
    new_status = args.status if args.status else row["reward_status"]
    conn.execute(
        "UPDATE creator_posts SET verified_views = ?, reward_status = ? WHERE id = ?",
        (new_views, new_status, args.post_id),
    )
    conn.commit()
    print(f"Post #{args.post_id}: verified_views={new_views}, reward_status={new_status}")
    conn.close()


def cmd_list(args):
    conn = connect()
    posts = [dict(r) for r in conn.execute("SELECT id, hub_slug, creator_name, vibe_mode, is_live, verified_views, reward_status, caption FROM creator_posts ORDER BY id DESC").fetchall()]
    comments = [dict(r) for r in conn.execute("SELECT id, post_id, author_name, comment_text FROM post_comments ORDER BY id ASC").fetchall()]
    vendors = [dict(r) for r in conn.execute("SELECT id, hub_slug, business_name, promo_offer, preferred_rail, status FROM vendor_plugins ORDER BY id DESC").fetchall()]
    conn.close()
    for p in posts:
        p_c = [c for c in comments if c["post_id"] == p["id"]]
        print(f"[POST {p['id']}] ({p['hub_slug']} | {p['vibe_mode']} | live={p['is_live']} | views={p['verified_views']} | {p['reward_status']}) {p['creator_name']}: {p['caption']} ({len(p_c)} comments)")
    for v in vendors:
        print(f"[VENDOR {v['id']}] {v['business_name']} -> hub={v['hub_slug']} | rail={v['preferred_rail']} | promo={v['promo_offer']} ({v['status']})")


def main():
    parser = argparse.ArgumentParser(description="Coop Feed, Vendors, Comments & Verified Views CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_post = sub.add_parser("post")
    p_post.add_argument("--hub", default="taco-street-hub")
    p_post.add_argument("--place-id", type=int, default=None)
    p_post.add_argument("--creator", default="Steven Cooper")
    p_post.add_argument("--media-type", default="short_clip")
    p_post.add_argument("--media-ref", default="media/coop_drop.mp4")
    p_post.add_argument("--caption", required=True)
    p_post.add_argument("--mode", default="short_clip")
    p_post.add_argument("--live", action="store_true")
    p_post.set_defaults(func=cmd_post)

    p_ven = sub.add_parser("vendor")
    p_ven.add_argument("--hub", default="business-doors-hub")
    p_ven.add_argument("--name", required=True)
    p_ven.add_argument("--promo", default="Coop member door-opener special")
    p_ven.add_argument("--contact", default="direct")
    p_ven.add_argument("--rail", default="cash_app", choices=["cash_app", "paypal", "echeck"])
    p_ven.set_defaults(func=cmd_vendor)

    p_com = sub.add_parser("comment")
    p_com.add_argument("--post-id", type=int, required=True)
    p_com.add_argument("--author", default="Steven Cooper")
    p_com.add_argument("--text", required=True)
    p_com.set_defaults(func=cmd_comment)

    p_vw = sub.add_parser("views")
    p_vw.add_argument("--post-id", type=int, required=True)
    p_vw.add_argument("--add", type=int, default=0)
    p_vw.add_argument("--status", default=None)
    p_vw.set_defaults(func=cmd_views)

    p_ls = sub.add_parser("list")
    p_ls.set_defaults(func=cmd_list)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
