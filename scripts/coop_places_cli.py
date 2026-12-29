import argparse
import math
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path("/data/data/com.termux/files/home/coop/coop.sqlite3")


def haversine_miles(lat1, lon1, lat2, lon2):
    if None in (lat1, lon1, lat2, lon2):
        return None
    r_miles = 3958.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r_miles * math.asin(math.sqrt(a)), 2)


def cmd_search(args, conn):
    sql = "SELECT * FROM places WHERE 1=1"
    params = []
    if args.category:
        sql += " AND category = ?"
        params.append(args.category)
    if args.free_couples:
        sql += " AND is_free_couples = 1"
    if args.city:
        sql += " AND LOWER(city) = LOWER(?)"
        params.append(args.city)
    if args.state:
        sql += " AND UPPER(state) = UPPER(?)"
        params.append(args.state)

    rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    results = []
    for row in rows:
        dist = haversine_miles(args.lat, args.lon, row.get("lat"), row.get("lon"))
        row["distance_miles"] = dist
        if args.radius_miles is not None and args.lat is not None and args.lon is not None:
            if dist is None or dist > args.radius_miles:
                continue
        results.append(row)

    results.sort(key=lambda x: (x["distance_miles"] if x["distance_miles"] is not None else 999999, x["id"]))
    for r in results:
        dist_str = f" | {r['distance_miles']} mi" if r["distance_miles"] is not None else ""
        free_str = " [FREE/COUPLES]" if r["is_free_couples"] else ""
        print(f"#{r['id']} {r['name']} ({r['category']}{free_str}) - {r['city']}, {r['state']}{dist_str}")


def cmd_apply(args, conn):
    now = datetime.now(timezone.utc).isoformat()
    cur = conn.execute(
        """
        INSERT INTO member_applications (applicant_name, city, state, preferred_rail, status, notes, created_at)
        VALUES (?, ?, ?, ?, 'pending', ?, ?)
        """,
        (args.name, args.city, args.state, args.rail, args.notes or "", now),
    )
    conn.commit()
    print(f"Submitted pending application #{cur.lastrowid} for {args.name} (rail={args.rail}).")


def cmd_approve(args, conn):
    conn.execute(
        "UPDATE member_applications SET status = 'approved' WHERE id = ?",
        (args.app_id,),
    )
    conn.commit()
    print(f"Approved application #{args.app_id}.")


def cmd_checkin(args, conn):
    now = datetime.now(timezone.utc).isoformat()
    place = conn.execute("SELECT id, name, lat, lon FROM places WHERE id = ?", (args.place_id,)).fetchone()
    if not place:
        print(f"Place #{args.place_id} not found.")
        return
    lat = args.lat if args.lat is not None else place["lat"]
    lon = args.lon if args.lon is not None else place["lon"]
    cur = conn.execute(
        """
        INSERT INTO place_checkins (place_id, member_name, lat, lon, photo_ref, caption, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (args.place_id, args.member, lat, lon, args.photo, args.caption or "", now),
    )
    conn.commit()
    print(f"Logged check-in #{cur.lastrowid} at '{place['name']}' by {args.member} (photo={args.photo}).")


def main():
    parser = argparse.ArgumentParser(description="Coop GPS places, applications & check-ins CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search")
    p_search.add_argument("--lat", type=float)
    p_search.add_argument("--lon", type=float)
    p_search.add_argument("--radius-miles", type=float)
    p_search.add_argument("--category")
    p_search.add_argument("--city")
    p_search.add_argument("--state")
    p_search.add_argument("--free-couples", action="store_true")

    p_apply = sub.add_parser("apply")
    p_apply.add_argument("--name", required=True)
    p_apply.add_argument("--city", default="")
    p_apply.add_argument("--state", default="")
    p_apply.add_argument("--rail", default="cash_app", choices=["cash_app", "paypal", "echeck"])
    p_apply.add_argument("--notes", default="")

    p_approve = sub.add_parser("approve")
    p_approve.add_argument("--app-id", type=int, required=True)

    p_checkin = sub.add_parser("checkin")
    p_checkin.add_argument("--place-id", type=int, required=True)
    p_checkin.add_argument("--member", required=True)
    p_checkin.add_argument("--photo", required=True)
    p_checkin.add_argument("--caption", default="")
    p_checkin.add_argument("--lat", type=float)
    p_checkin.add_argument("--lon", type=float)

    args = parser.parse_args()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        if args.cmd == "search":
            cmd_search(args, conn)
        elif args.cmd == "apply":
            cmd_apply(args, conn)
        elif args.cmd == "approve":
            cmd_approve(args, conn)
        elif args.cmd == "checkin":
            cmd_checkin(args, conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
