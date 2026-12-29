import shutil
import subprocess
import sys


def notify(title: str, content: str) -> None:
    if shutil.which("termux-notification"):
        subprocess.run(
            ["termux-notification", "-t", title[:80], "-c", content[:240]],
            check=False,
        )
    print(f"[NOTIFY] {title}: {content}")


if __name__ == "__main__":
    title = sys.argv[1] if len(sys.argv) > 1 else "Coop Update"
    content = sys.argv[2] if len(sys.argv) > 2 else "Task batch finished."
    notify(title, content)
