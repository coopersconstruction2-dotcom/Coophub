import random
import sqlite3
import subprocess

DB_PATH = "coop.sqlite3"

def init_game_tables():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS game_room_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_name TEXT NOT NULL,
            player_name TEXT NOT NULL,
            score INTEGER NOT NULL,
            lane TEXT DEFAULT 'games_all',
            deal_option TEXT DEFAULT 'straightforward_money',
            is_test INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def record_score(room_name, player_name, score, deal_option="straightforward_money", region_scope="global_dfw_origin", tz_code="CST"):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO game_room_scores (room_name, player_name, score, is_test, deal_option, region_scope, tz_code)
        VALUES (?, ?, ?, 0, ?, ?, ?)
    """, (room_name, player_name.strip() or "Guest", score, deal_option, region_scope, tz_code))
    conn.commit()
    conn.close()

def play_quick_trivia(player_name):
    questions = [
        ("Which database engine is built into Python's standard library?", "sqlite"),
        ("What command starts a Python 3 script from the terminal?", "python3"),
        ("Which city pair anchors DFW in North Texas?", "dallas fort worth"),
    ]
    score = 0
    for q, ans in questions:
        guess = input(f"{q} ").strip().lower()
        if ans in guess:
            score += 100
            print("Correct! +100")
        else:
            print(f"Answer: {ans}")
    record_score("Trivia & Strategy Room", player_name, score, "5_percent")
    print(f"Final Trivia Score for {player_name}: {score}")

def play_dice_sim(player_name):
    rolls = [random.randint(1, 6) + random.randint(1, 6) for _ in range(3)]
    total = sum(rolls)
    record_score("Social Card & Dice Sim Room", player_name, total, "straightforward_money")
    print(f"Rolls: {rolls} | Total Score: {total}")

def launch_installed_game(cmd_name, room_name, player_name):
    try:
        subprocess.run([cmd_name], check=False)
        record_score(room_name, player_name, 50, "straightforward_money")
    except FileNotFoundError:
        print(f"'{cmd_name}' is not installed yet. Install it with: pkg install {cmd_name}")

if __name__ == "__main__":
    init_game_tables()
    player = input("Player name: ").strip() or "Player1"
    print("1) Quick Trivia Room  2) Dice Sim Room  3) Launch myman  4) Launch vitetris  5) Launch snake")
    choice = input("Choose (1-5): ").strip()
    if choice == "1":
        play_quick_trivia(player)
    elif choice == "2":
        play_dice_sim(player)
    elif choice == "3":
        launch_installed_game("myman", "Neon Arcade Room", player)
    elif choice == "4":
        launch_installed_game("vitetris", "Neon Arcade Room", player)
    elif choice == "5":
        launch_installed_game("snake", "Neon Arcade Room", player)
    else:
        print("No room selected.")
