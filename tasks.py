import sqlite3
from pathlib import Path

DB_PATH = Path.home() / "coop_tasks.db"


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open'
        )
        """
    )
    conn.commit()


def add_task(conn: sqlite3.Connection, title: str) -> None:
    conn.execute("INSERT INTO tasks (title) VALUES (?)", (title.strip(),))
    conn.commit()
    print(f"Added: {title.strip()}")


def list_tasks(conn: sqlite3.Connection) -> None:
    rows = conn.execute("SELECT id, title, status FROM tasks ORDER BY id").fetchall()
    if not rows:
        print("No tasks yet.")
        return
    for task_id, title, status in rows:
        print(f"[{task_id}] ({status}) {title}")


def mark_done(conn: sqlite3.Connection, task_id: int) -> None:
    cur = conn.execute("UPDATE tasks SET status = 'done' WHERE id = ?", (task_id,))
    conn.commit()
    print("Updated." if cur.rowcount else "Task ID not found.")


if __name__ == "__main__":
    with sqlite3.connect(DB_PATH) as conn:
        init_db(conn)
        while True:
            cmd = input("\nCommand (add <text> | list | done <id> | quit): ").strip()
            if not cmd:
                continue
            if cmd == "quit":
                break
            if cmd == "list":
                list_tasks(conn)
            elif cmd.startswith("add "):
                add_task(conn, cmd[4:])
            elif cmd.startswith("done ") and cmd[5:].isdigit():
                mark_done(conn, int(cmd[5:]))
            else:
                print("Use: add <text>, list, done <id>, or quit")
