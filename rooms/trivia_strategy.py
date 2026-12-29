import random
import sqlite3
from pathlib import Path

DB_PATH = Path("game_rooms.sqlite")

QUESTIONS = [
    ("Which planet is closest to the Sun?", "mercury", ["venus", "mercury", "mars"]),
    ("How many sides does a hexagon have?", "6", ["5", "6", "8"]),
    ("Which language uses significant indentation by default?", "python", ["c", "python", "sql"]),
]

TACTICAL_MOVES = {
    "flank": ("Flank Maneuver", 140),
    "fortify": ("Fortify Grid", 120),
    "blitz": ("Rapid Blitz", 180),
}


def init_trivia_db(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS trivia_strategy_stats (
            player_id TEXT PRIMARY KEY,
            trivia_wins INTEGER NOT NULL DEFAULT 0,
            strategy_wins INTEGER NOT NULL DEFAULT 0,
            tokens_earned INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conn.commit()
    return conn


def play_trivia_round(conn: sqlite3.Connection, player_id: str, answer: str | None = None) -> dict:
    conn.execute(
        "INSERT OR IGNORE INTO trivia_strategy_stats (player_id) VALUES (?)",
        (player_id,),
    )
    prompt, correct, choices = random.choice(QUESTIONS)
    chosen = (answer or random.choice(choices)).strip().lower()
    is_correct = chosen == correct.lower()
    reward = 150 if is_correct else 25

    row = conn.execute(
        "SELECT trivia_wins, strategy_wins, tokens_earned FROM trivia_strategy_stats WHERE player_id = ?",
        (player_id,),
    ).fetchone()
    trivia_wins, strategy_wins, tokens_earned = row

    new_trivia_wins = trivia_wins + (1 if is_correct else 0)
    new_tokens = tokens_earned + reward

    conn.execute(
        """
        UPDATE trivia_strategy_stats
        SET trivia_wins = ?, tokens_earned = ?
        WHERE player_id = ?
        """,
        (new_trivia_wins, new_tokens, player_id),
    )
    conn.commit()

    return {
        "room": "Trivia & Strategy Room",
        "mode": "trivia",
        "question": prompt,
        "choices": choices,
        "answer_given": chosen,
        "correct": is_correct,
        "reward_tokens": reward,
        "trivia_wins": new_trivia_wins,
        "tokens_earned": new_tokens,
    }


def play_strategy_move(conn: sqlite3.Connection, player_id: str, move: str = "flank") -> dict:
    conn.execute(
        "INSERT OR IGNORE INTO trivia_strategy_stats (player_id) VALUES (?)",
        (player_id,),
    )
    move_key = move.strip().lower()
    if move_key not in TACTICAL_MOVES:
        move_key = random.choice(list(TACTICAL_MOVES.keys()))

    move_name, base_reward = TACTICAL_MOVES[move_key]
    won = random.choice([True, True, False])
    reward = base_reward if won else 30

    row = conn.execute(
        "SELECT trivia_wins, strategy_wins, tokens_earned FROM trivia_strategy_stats WHERE player_id = ?",
        (player_id,),
    ).fetchone()
    trivia_wins, strategy_wins, tokens_earned = row

    new_strategy_wins = strategy_wins + (1 if won else 0)
    new_tokens = tokens_earned + reward

    conn.execute(
        """
        UPDATE trivia_strategy_stats
        SET strategy_wins = ?, tokens_earned = ?
        WHERE player_id = ?
        """,
        (new_strategy_wins, new_tokens, player_id),
    )
    conn.commit()

    return {
        "room": "Trivia & Strategy Room",
        "mode": "strategy",
        "move": move_name,
        "won": won,
        "reward_tokens": reward,
        "strategy_wins": new_strategy_wins,
        "tokens_earned": new_tokens,
    }
