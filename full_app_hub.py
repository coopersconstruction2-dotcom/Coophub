import sqlite3
from pathlib import Path

from rooms.card_dice_sim import init_card_dice_db, play_card_dice_hand
from rooms.casino_social import (
    claim_daily_bonus,
    init_db,
    roll_social_dice,
    spin_social_wheel,
)
from rooms.neon_arcade import init_arcade_db, play_neon_burst
from rooms.puzzle_logic import init_puzzle_db, play_logic_round
from rooms.trivia_strategy import (
    init_trivia_db,
    play_strategy_move,
    play_trivia_round,
)


def _get_tables(db_path: Path) -> list[str]:
    if not db_path.exists():
        return []
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def show_app_overview() -> None:
    coop_db = Path("coop.sqlite3")
    rooms_db = Path("game_rooms.sqlite")
    print("\n--- COOP FULL APP & LOCAL SQLITE STATUS ---")
    print(f"coop.sqlite3 exists: {coop_db.exists()} | tables: {_get_tables(coop_db)}")
    print(f"game_rooms.sqlite exists: {rooms_db.exists()} | tables: {_get_tables(rooms_db)}")


def show_non_game_modules() -> None:
    print("\n--- COOP NON-GAME APP MODULES ---")
    print("A. Work & Project Lanes — Local task, project, and workflow tracking")
    print("B. Slots & Booking Lanes — Studio, kitchen, office, and service slot management")
    print("C. Pitch & Portfolio Hub — Business & commercial overview materials")
    print("D. Local-First Data Layer — Offline-capable SQLite storage")


def run_game_room(player_id: str = "demo") -> None:
    casino_conn = init_db()
    arcade_conn = init_arcade_db()
    trivia_conn = init_trivia_db()
    puzzle_conn = init_puzzle_db()
    card_conn = init_card_dice_db()

    print("\n--- 5-ROOM GAME ROOM ---")
    print("Bonus:", claim_daily_bonus(casino_conn, player_id))
    print("Wheel:", spin_social_wheel(casino_conn, player_id, wager=100))
    print("Dice:", roll_social_dice(casino_conn, player_id, wager=100))
    print("Arcade:", play_neon_burst(arcade_conn, player_id, skill_boost=2))
    print("Trivia:", play_trivia_round(trivia_conn, player_id))
    print("Strategy:", play_strategy_move(trivia_conn, player_id, move="flank"))
    print("Puzzle:", play_logic_round(puzzle_conn, player_id))
    print("Card & Dice Sim:", play_card_dice_hand(card_conn, player_id))


def run_full_hub() -> None:
    while True:
        print("\n=== COOP FULL APP HUB ===")
        print("1. Open 5-Room Game Room (Play All Rooms)")
        print("2. View Non-Game App Modules (Lanes, Slots, Pitch & Data)")
        print("3. View Full App & Local SQLite Status")
        print("4. View Google Play & Promotion Checklist")
        print("Q. Quit")

        choice = input("Select an option: ").strip().lower()
        if not choice:
            continue
        if choice == "1":
            run_game_room()
        elif choice == "2":
            show_non_game_modules()
        elif choice == "3":
            show_app_overview()
        elif choice == "4":
            print("\n1) Mobile UI + signed .aab build (entertainment-only tokens)")
            print("2) Google Play Console ($25 one-time fee) + Privacy Policy & Data Safety")
            print("3) Firebase Analytics + AdMob + Google Ads App Campaigns")
        elif choice == "q":
            print("Exiting Coop Full App Hub.")
            break
        else:
            print("Invalid choice. Pick 1, 2, 3, 4, or Q.")


if __name__ == "__main__":
    try:
        run_full_hub()
    except KeyboardInterrupt:
        print("\nExited hub.")
