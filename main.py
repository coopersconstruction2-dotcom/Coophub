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


def show_hub(player_id: str = "demo") -> None:
    casino_conn = init_db()
    arcade_conn = init_arcade_db()
    trivia_conn = init_trivia_db()
    puzzle_conn = init_puzzle_db()
    card_conn = init_card_dice_db()

    bonus = claim_daily_bonus(casino_conn, player_id)
    wheel = spin_social_wheel(casino_conn, player_id, wager=100)
    dice = roll_social_dice(casino_conn, player_id, wager=100)
    arcade = play_neon_burst(arcade_conn, player_id, skill_boost=2)
    trivia = play_trivia_round(trivia_conn, player_id)
    strategy = play_strategy_move(trivia_conn, player_id, move="flank")
    puzzle = play_logic_round(puzzle_conn, player_id)
    card_dice = play_card_dice_hand(card_conn, player_id)

    print("=== GAME ROOM HUB ===")
    print("1. Casino Social Games Room (Active):", {"bonus": bonus, "wheel": wheel, "dice": dice})
    print("2. Neon Arcade Room (Active):", arcade)
    print("3. Trivia & Strategy Room (Active):", {"trivia": trivia, "strategy": strategy})
    print("4. Puzzle & Logic Room (Active):", puzzle)
    print("5. Social Card & Dice Sim Room (Active):", card_dice)


if __name__ == "__main__":
    show_hub()
