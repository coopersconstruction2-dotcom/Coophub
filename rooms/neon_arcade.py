import random
import sqlite3
from pathlib import Path

DB_PATH = Path("game_rooms.sqlite")


def init_arcade_db(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS arcade_scores (
            player_id TEXT PRIMARY KEY,
            high_score INTEGER NOT NULL DEFAULT 0,
            runs_played INTEGER NOT NULL DEFAULT 0,
            tokens_earned INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conn.commit()
    return conn


def play_neon_burst(conn: sqlite3.Connection, player_id: str, skill_boost: int = 0) -> dict:
    conn.execute(
        "INSERT OR IGNORE INTO arcade_scores (player_id) VALUES (?)",
        (player_id,),
    )
    base_score = random.randint(150, 950) + max(0, skill_boost) * 25
    combo_mult = random.choice([1, 1, 2, 2, 3])
    run_score = base_score * combo_mult
    reward_tokens = max(25, run_score // 10)

    row = conn.execute(
        "SELECT high_score, runs_played, tokens_earned FROM arcade_scores WHERE player_id = ?",
        (player_id,),
    ).fetchone()
    high_score, runs_played, tokens_earned = row

    new_high = max(high_score, run_score)
    new_runs = runs_played + 1
    new_tokens = tokens_earned + reward_tokens

    conn.execute(
        """
        UPDATE arcade_scores
        SET high_score = ?, runs_played = ?, tokens_earned = ?
        WHERE player_id = ?
        """,
        (new_high, new_runs, new_tokens, player_id),
    )
    conn.commit()

    return {
        "room": "Neon Arcade Room",
        "run_score": run_score,
        "combo_multiplier": combo_mult,
        "high_score": new_high,
        "runs_played": new_runs,
        "tokens_earned": new_tokens,
        "reward_tokens": reward_tokens,
    }
