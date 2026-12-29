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


def get_tokens(casino_conn, player_id: str) -> int:
    row = casino_conn.execute(
        "SELECT tokens FROM players WHERE player_id = ?",
        (player_id,),
    ).fetchone()
    return row[0] if row else 1000


def run_menu(player_id: str = "demo") -> None:
    casino_conn = init_db()
    arcade_conn = init_arcade_db()
    trivia_conn = init_trivia_db()
    puzzle_conn = init_puzzle_db()
    card_conn = init_card_dice_db()

    while True:
        tokens = get_tokens(casino_conn, player_id)
        print("\n=== COOP GAME ROOM HUB ===")
        print(f"Player: {player_id} | Virtual Tokens: {tokens}")
        print("1. Casino Social Games Room (Wheel & Dice)")
        print("2. Neon Arcade Room")
        print("3. Trivia & Strategy Room")
        print("4. Puzzle & Logic Room")
        print("5. Social Card & Dice Sim Room")
        print("D. Claim Daily Bonus")
        print("Q. Quit")

        choice = input("Select an option: ").strip().lower()

        if choice == "1":
            print("Wheel:", spin_social_wheel(casino_conn, player_id, wager=100))
            print("Dice:", roll_social_dice(casino_conn, player_id, wager=100))
        elif choice == "2":
            print("Arcade:", play_neon_burst(arcade_conn, player_id, skill_boost=2))
        elif choice == "3":
            print("Trivia:", play_trivia_round(trivia_conn, player_id))
            print("Strategy:", play_strategy_move(trivia_conn, player_id, move="flank"))
        elif choice == "4":
            print("Puzzle:", play_logic_round(puzzle_conn, player_id))
        elif choice == "5":
            print("Card & Dice Sim:", play_card_dice_hand(card_conn, player_id))
        elif choice == "d":
            print("Daily Bonus:", claim_daily_bonus(casino_conn, player_id))
        elif choice == "q":
            print("See you in the game room.")
            break
        else:
            print("Invalid choice. Pick 1-5, D, or Q.")


if __name__ == "__main__":
    run_menu()
