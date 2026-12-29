#!/usr/bin/env python3
import argparse, sqlite3
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path.home() / "coop" / "game_rooms.sqlite"
ROOMS = ("arcade", "card_dice", "puzzle_logic", "trivia_strategy")

def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c

def ensure_player(c, pid):
    c.execute("INSERT OR IGNORE INTO players (player_id, tokens, streak_days, last_claim_date, casino_wins) VALUES (?, 0, 0, '', 0)", (pid,))
    c.execute("INSERT OR IGNORE INTO arcade_scores (player_id, high_score, runs_played, tokens_earned) VALUES (?, 0, 0, 0)", (pid,))
    c.execute("INSERT OR IGNORE INTO card_dice_sim_stats (player_id, hands_won, tokens_earned) VALUES (?, 0, 0)", (pid,))
    c.execute("INSERT OR IGNORE INTO puzzle_logic_stats (player_id, puzzles_solved, tokens_earned) VALUES (?, 0, 0)", (pid,))
    c.execute("INSERT OR IGNORE INTO trivia_strategy_stats (player_id, trivia_wins, strategy_wins, tokens_earned) VALUES (?, 0, 0, 0)", (pid,))

def cmd_session(a):
    if a.player_id == "demo":
        raise SystemExit("Blocked: demo is reserved.")
    with conn() as c:
        ensure_player(c, a.player_id)
        c.execute("INSERT INTO game_sessions (player_id, room_name, score_delta, tokens_delta, is_demo) VALUES (?, ?, ?, ?, 0)", (a.player_id, a.room, a.score, a.tokens))
        c.execute("UPDATE players SET tokens = tokens + ?, casino_wins = casino_wins + ? WHERE player_id = ?", (a.tokens, a.casino_wins, a.player_id))
        if a.room == "arcade":
            c.execute("UPDATE arcade_scores SET high_score = MAX(high_score, ?), runs_played = runs_played + 1, tokens_earned = tokens_earned + ? WHERE player_id = ?", (a.score, a.tokens, a.player_id))
        elif a.room == "card_dice":
            c.execute("UPDATE card_dice_sim_stats SET hands_won = hands_won + ?, tokens_earned = tokens_earned + ? WHERE player_id = ?", (a.wins, a.tokens, a.player_id))
        elif a.room == "puzzle_logic":
            c.execute("UPDATE puzzle_logic_stats SET puzzles_solved = puzzles_solved + ?, tokens_earned = tokens_earned + ? WHERE player_id = ?", (a.wins, a.tokens, a.player_id))
        elif a.room == "trivia_strategy":
            c.execute("UPDATE trivia_strategy_stats SET trivia_wins = trivia_wins + ?, strategy_wins = strategy_wins + ?, tokens_earned = tokens_earned + ? WHERE player_id = ?", (a.trivia_wins, a.strategy_wins, a.tokens, a.player_id))
    print(f"OK session: {a.player_id} | {a.room} | +{a.tokens} tokens")

def cmd_claim(a):
    if a.player_id == "demo":
        raise SystemExit("Blocked: demo is reserved.")
    today = datetime.now().strftime("%Y-%m-%d")
    yday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    with conn() as c:
        ensure_player(c, a.player_id)
        row = c.execute("SELECT streak_days, last_claim_date FROM players WHERE player_id = ?", (a.player_id,)).fetchone()
        if (row["last_claim_date"] or "") == today:
            print(f"Already claimed today ({today}) for {a.player_id}.")
            return
        streak = (row["streak_days"] + 1) if row["last_claim_date"] == yday else 1
        bonus = a.bonus + (streak * 10)
        c.execute("UPDATE players SET streak_days = ?, last_claim_date = ?, tokens = tokens + ? WHERE player_id = ?", (streak, today, bonus, a.player_id))
    print(f"OK claim: {a.player_id} | +{bonus} tokens | streak={streak}")

def cmd_pass(a):
    if a.player_id == "demo":
        raise SystemExit("Blocked: demo is reserved.")
    if a.status == "paid" and not a.ref.strip():
        raise SystemExit("Paid pass requires --ref.")
    with conn() as c:
        ensure_player(c, a.player_id)
        c.execute("INSERT INTO room_passes (pass_id, player_id, room_name, tier, amount_cents, payment_method, payment_ref, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (a.pass_id, a.player_id, a.room, a.tier, int(round(a.amount * 100)), a.method, a.ref, a.status))
    print(f"OK pass: {a.pass_id} | {a.player_id} | ${a.amount:.2f} [{a.status}]")

def cmd_flagship(_):
    with conn() as c:
        top = c.execute("SELECT player_id, tokens, streak_days, trivia_wins, strategy_wins FROM real_player_overview ORDER BY (trivia_wins + strategy_wins) DESC, tokens DESC LIMIT 5").fetchall()
        tiers = c.execute("SELECT tier, status, COUNT(*) AS cnt, COALESCE(SUM(amount_cents), 0) AS cents FROM room_passes GROUP BY tier, status ORDER BY tier, status").fetchall()
    print("=== FLAGSHIP ROOM: trivia_strategy ===")
    for r in top:
        print(f"{r['player_id']} | trivia={r['trivia_wins']} | strat={r['strategy_wins']} | tokens={r['tokens']} | streak={r['streak_days']}d")
    if not top:
        print("No real players in trivia_strategy yet.")
    print("=== PASS TIERS ===")
    for t in tiers:
        print(f"{t['tier']} [{t['status']}]: {t['cnt']} (${t['cents']/100:.2f})")
    if not tiers:
        print("No passes logged yet.")

def cmd_leaderboard(_):
    with conn() as c:
        rows = c.execute("SELECT player_id, tokens, streak_days, arcade_high_score, card_dice_wins, puzzles_solved, trivia_wins, strategy_wins, casino_wins FROM real_player_overview ORDER BY tokens DESC, streak_days DESC").fetchall()
    if not rows:
        print("No real players on the leaderboard yet.")
        return
    print("=== REAL PLAYER LEADERBOARD ===")
    for i, r in enumerate(rows, 1):
        print(f"#{i} {r['player_id']} | tokens={r['tokens']} | streak={r['streak_days']}d | arcade={r['arcade_high_score']} | card_dice={r['card_dice_wins']} | puzzle={r['puzzles_solved']} | trivia={r['trivia_wins']} | strat={r['strategy_wins']} | casino={r['casino_wins']}")

def cmd_passes(_):
    with conn() as c:
        rows = c.execute("SELECT pass_id, player_id, room_name, tier, amount_cents, payment_method, payment_ref, status, created_at FROM room_passes ORDER BY created_at DESC").fetchall()
    if not rows:
        print("No room passes recorded yet.")
        return
    for r in rows:
        print(f"{r['pass_id']} | player={r['player_id']} | room={r['room_name']} | tier={r['tier']} | ${r['amount_cents']/100:.2f} | {r['payment_method']} | ref={r['payment_ref']} | [{r['status']}]")

def cmd_passes(_):
    with conn() as c:
        rows = c.execute("SELECT pass_id, player_id, room_name, tier, amount_cents, payment_method, payment_ref, status, created_at FROM room_passes ORDER BY created_at DESC").fetchall()
    if not rows:
        print("No room passes recorded yet.")
        return
    for r in rows:
        print(r["pass_id"], r["player_id"], r["room_name"], r["tier"], f"${r["amount_cents"]/100:.2f}", r["payment_method"], r["payment_ref"], r["status"])

def cmd_overview(_):
    with conn() as c:
        players = c.execute("SELECT * FROM real_player_overview ORDER BY tokens DESC").fetchall()
        passes = c.execute("SELECT status, COUNT(*) AS cnt, COALESCE(SUM(amount_cents), 0) AS cents FROM room_passes GROUP BY status").fetchall()
    print("=== REAL PLAYERS ===")
    for p in players:
        print(dict(p))
    if not players:
        print("None yet.")
    print("=== ROOM PASSES ===")
    for r in passes:
        print(f"{r['status']}: {r['cnt']} (${r['cents']/100:.2f})")
    if not passes:
        print("None yet.")

def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("session"); s.add_argument("--player", dest="player_id", required=True); s.add_argument("--room", required=True, choices=ROOMS); s.add_argument("--score", type=int, default=0); s.add_argument("--tokens", type=int, default=0); s.add_argument("--wins", type=int, default=0); s.add_argument("--trivia-wins", type=int, default=0); s.add_argument("--strategy-wins", type=int, default=0); s.add_argument("--casino-wins", type=int, default=0); s.set_defaults(func=cmd_session)
    cl = sub.add_parser("claim"); cl.add_argument("--player", dest="player_id", required=True); cl.add_argument("--bonus", type=int, default=100); cl.set_defaults(func=cmd_claim)
    ps = sub.add_parser("pass"); ps.add_argument("--pass-id", required=True); ps.add_argument("--player", dest="player_id", required=True); ps.add_argument("--room", required=True); ps.add_argument("--tier", default="vip_room"); ps.add_argument("--amount", type=float, required=True); ps.add_argument("--method", required=True, choices=["cash_app", "paypal", "echeck"]); ps.add_argument("--ref", default=""); ps.add_argument("--status", default="pending", choices=["pending", "paid"]); ps.set_defaults(func=cmd_pass)
    ps_list = sub.add_parser("passes"); ps_list.set_defaults(func=cmd_passes)
    fl = sub.add_parser("flagship"); fl.set_defaults(func=cmd_flagship)
    lb = sub.add_parser("leaderboard"); lb.set_defaults(func=cmd_leaderboard)
    ov = sub.add_parser("overview"); ov.set_defaults(func=cmd_overview)
    args = p.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
