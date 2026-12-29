import random
import sqlite3
from pathlib import Path

DB_PATH = Path("game_rooms.sqlite")

PATTERNS = [
    ([2, 4, 8, 16], 32, [24, 32, 64]),
    ([3, 6, 9, 12], 15, [14, 15, 18]),
    ([1, 4, 9, 16], 25, [20, 25, 36]),
]


def init_puzzle_db(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS puzzle_logic_stats (
            player_id TEXT PRIMARY KEY,
            puzzles_solved INTEGER NOT NULL DEFAULT 0,
            tokens_earned INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conn.commit()
    return conn


def play_logic_round(conn: sqlite3.Connection, player_id: str, guess: int | None = None) -> dict:
    conn.execute(
        "INSERT OR IGNORE INTO puzzle_logic_stats (player_id) VALUES (?)",
        (player_id,),
    )
    seq, answer, choices = random.choice(PATTERNS)
    chosen = guess if guess is not None else random.choice(choices)
    solved = chosen == answer
    reward = 160 if solved else 30

    row = conn.execute(
        "SELECT puzzles_solved, tokens_earned FROM puzzle_logic_stats WHERE player_id = ?",
        (player_id,),
    ).fetchone()
    solved_count, tokens_earned = row

    new_solved = solved_count + (1 if solved else 0)
    new_tokens = tokens_earned + reward

    conn.execute(
        """
        UPDATE puzzle_logic_stats
        SET puzzles_solved = ?, tokens_earned = ?
        WHERE player_id = ?
        """,
        (new_solved, new_tokens, player_id),
    )
    conn.commit()

    return {
        "room": "Puzzle & Logic Room",
        "sequence": seq,
        "choices": choices,
        "guess": chosen,
        "solved": solved,
        "reward_tokens": reward,
        "puzzles_solved": new_solved,
        "tokens_earned": new_tokens,
    }
