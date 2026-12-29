import random
import sqlite3
from pathlib import Path

DB_PATH = Path("game_rooms.sqlite")

RANKS = [
    ("2", 2), ("3", 3), ("4", 4), ("5", 5), ("6", 6), ("7", 7),
    ("8", 8), ("9", 9), ("10", 10), ("J", 11), ("Q", 12), ("K", 13), ("A", 14),
]
SUITS = ["Spades", "Hearts", "Diamonds", "Clubs"]


def init_card_dice_db(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS card_dice_sim_stats (
            player_id TEXT PRIMARY KEY,
            hands_won INTEGER NOT NULL DEFAULT 0,
            tokens_earned INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conn.commit()
    return conn


def play_card_dice_hand(conn: sqlite3.Connection, player_id: str) -> dict:
    conn.execute(
        "INSERT OR IGNORE INTO card_dice_sim_stats (player_id) VALUES (?)",
        (player_id,),
    )
    rank_label, card_val = random.choice(RANKS)
    suit = random.choice(SUITS)
    house_val = random.randint(2, 14)
    die_bonus = random.randint(1, 6)

    player_total = card_val + (die_bonus // 2)
    won = player_total >= house_val
    reward = 135 + (die_bonus * 10) if won else 30

    row = conn.execute(
        "SELECT hands_won, tokens_earned FROM card_dice_sim_stats WHERE player_id = ?",
        (player_id,),
    ).fetchone()
    hands_won, tokens_earned = row

    new_wins = hands_won + (1 if won else 0)
    new_tokens = tokens_earned + reward

    conn.execute(
        """
        UPDATE card_dice_sim_stats
        SET hands_won = ?, tokens_earned = ?
        WHERE player_id = ?
        """,
        (new_wins, new_tokens, player_id),
    )
    conn.commit()

    return {
        "room": "Social Card & Dice Sim Room",
        "card": f"{rank_label} of {suit}",
        "die_bonus": die_bonus,
        "won": won,
        "reward_tokens": reward,
        "hands_won": new_wins,
        "tokens_earned": new_tokens,
    }
