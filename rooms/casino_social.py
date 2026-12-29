from datetime import date, timedelta
import random
import sqlite3
from pathlib import Path

DB_PATH = Path("game_rooms.sqlite")


def init_db(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS players (
            player_id TEXT PRIMARY KEY,
            tokens INTEGER NOT NULL DEFAULT 1000,
            streak_days INTEGER NOT NULL DEFAULT 0,
            last_claim_date TEXT,
            casino_wins INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conn.commit()
    return conn


def ensure_player(conn: sqlite3.Connection, player_id: str) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO players (player_id) VALUES (?)",
        (player_id,),
    )
    conn.commit()


def claim_daily_bonus(conn: sqlite3.Connection, player_id: str) -> dict:
    ensure_player(conn, player_id)
    today = date.today()
    today_str = today.isoformat()
    yesterday_str = (today - timedelta(days=1)).isoformat()

    row = conn.execute(
        "SELECT tokens, streak_days, last_claim_date FROM players WHERE player_id = ?",
        (player_id,),
    ).fetchone()
    tokens, streak, last_claim = row

    if last_claim == today_str:
        return {"claimed": False, "tokens": tokens, "streak_days": streak, "bonus": 0}

    new_streak = (streak + 1) if last_claim == yesterday_str else 1
    bonus = min(250 + (new_streak - 1) * 50, 750)
    new_tokens = tokens + bonus

    conn.execute(
        """
        UPDATE players
        SET tokens = ?, streak_days = ?, last_claim_date = ?
        WHERE player_id = ?
        """,
        (new_tokens, new_streak, today_str, player_id),
    )
    conn.commit()
    return {"claimed": True, "tokens": new_tokens, "streak_days": new_streak, "bonus": bonus}


def spin_social_wheel(conn: sqlite3.Connection, player_id: str, wager: int = 100) -> dict:
    ensure_player(conn, player_id)
    if wager <= 0:
        raise ValueError("Wager must be greater than zero.")

    row = conn.execute(
        "SELECT tokens, casino_wins FROM players WHERE player_id = ?",
        (player_id,),
    ).fetchone()
    tokens, wins = row

    if tokens < wager:
        return {"ok": False, "reason": "Not enough virtual tokens", "tokens": tokens}

    wheel_slices = [
        ("Bust / Try Again", 0.0),
        ("Push / Refund", 1.0),
        ("1.5x Social Boost", 1.5),
        ("2x Table Hit", 2.0),
        ("3x Hot Streak", 3.0),
        ("5x Jackpot Sim", 5.0),
    ]
    label, multiplier = random.choice(wheel_slices)
    payout = int(wager * multiplier)
    net_change = payout - wager
    new_tokens = tokens + net_change
    new_wins = wins + (1 if payout > wager else 0)

    conn.execute(
        """
        UPDATE players
        SET tokens = ?, casino_wins = ?
        WHERE player_id = ?
        """,
        (new_tokens, new_wins, player_id),
    )
    conn.commit()
    return {
        "ok": True,
        "slice": label,
        "wager": wager,
        "payout": payout,
        "net_change": net_change,
        "tokens": new_tokens,
        "casino_wins": new_wins,
    }


def roll_social_dice(conn: sqlite3.Connection, player_id: str, wager: int = 100) -> dict:
    ensure_player(conn, player_id)
    if wager <= 0:
        raise ValueError("Wager must be greater than zero.")

    row = conn.execute(
        "SELECT tokens, casino_wins FROM players WHERE player_id = ?",
        (player_id,),
    ).fetchone()
    tokens, wins = row

    if tokens < wager:
        return {"ok": False, "reason": "Not enough virtual tokens", "tokens": tokens}

    d1, d2 = random.randint(1, 6), random.randint(1, 6)
    total = d1 + d2

    if total in (7, 11):
        multiplier = 2.0
        outcome = "Lucky Roll (7/11)"
    elif d1 == d2:
        multiplier = 2.5
        outcome = "Doubles Bonus"
    elif total in (2, 3, 12):
        multiplier = 0.0
        outcome = "Craps / Cold Roll"
    else:
        multiplier = 1.0
        outcome = "Steady Roll"

    payout = int(wager * multiplier)
    new_tokens = tokens - wager + payout
    new_wins = wins + (1 if payout > wager else 0)

    conn.execute(
        """
        UPDATE players
        SET tokens = ?, casino_wins = ?
        WHERE player_id = ?
        """,
        (new_tokens, new_wins, player_id),
    )
    conn.commit()
    return {
        "ok": True,
        "dice": (d1, d2),
        "total": total,
        "outcome": outcome,
        "wager": wager,
        "payout": payout,
        "tokens": new_tokens,
        "casino_wins": new_wins,
    }
