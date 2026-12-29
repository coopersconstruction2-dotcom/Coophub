import os
import socket
import time
from datetime import datetime

PORTS = [8772, 8090, 8765]
extra_ports = os.environ.get("WATCH_LOUNGE_PORTS", "")
if extra_ports.strip():
    for item in extra_ports.split(","):
        item = item.strip()
        if item.isdigit():
            p = int(item)
            if p not in PORTS:
                PORTS.append(p)

def check_tcp(host: str, port: int, timeout: float = 1.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False

def run_check_cycle() -> None:
    ts = datetime.now().isoformat(timespec="seconds")
    statuses = []
    for port in PORTS:
        up = check_tcp("127.0.0.1", port)
        statuses.append(f"127.0.0.1:{port}={'UP' if up else 'DOWN'}")
    print(f"[{ts}] Watch Lounge check -> " + ", ".join(statuses), flush=True)

if __name__ == "__main__":
    while True:
        run_check_cycle()
        time.sleep(3600)
