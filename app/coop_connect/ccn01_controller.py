#!/usr/bin/env python3

import json
import os
import platform
import shutil
import socket
import uuid

from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = ROOT / "state"
IDENTITY_FILE = STATE_DIR / "ccn01_identity.json"

def now():
    return datetime.now(timezone.utc).isoformat()

def load_identity():
    STATE_DIR.mkdir(parents=True, exist_ok=True)

    if IDENTITY_FILE.exists():
        return json.loads(IDENTITY_FILE.read_text())

    identity = {
        "station_id": "COOP-" + uuid.uuid4().hex[:12].upper(),
        "station_model": "CCN-01",
        "software_version": "0.1.0",
        "created_at": now(),
        "deployment_status": "DESIGN_ONLY"
    }

    IDENTITY_FILE.write_text(
        json.dumps(identity, indent=2)
    )

    return identity

def dns_check():
    try:
        socket.getaddrinfo("example.com", 443)
        return "AVAILABLE"
    except OSError:
        return "UNAVAILABLE"

def command_checks():
    names = ["ip", "ping", "curl", "openssl"]
    return {
        name: shutil.which(name) is not None
        for name in names
    }

def build_report():
    identity = load_identity()

    return {
        "project": "Coop Connect",
        "station": identity,
        "diagnostic": {
            "timestamp": now(),
            "device": platform.node(),
            "system": platform.platform(),
            "python": platform.python_version(),
            "dns": dns_check(),
            "commands": command_checks()
        },
        "deployment": "NOT_DEPLOYED"
    }

def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Coop Connect CCN-01 Controller"
    )
    parser.add_argument(
        "action",
        choices=["init", "status"],
        help="Controller operation"
    )
    args = parser.parse_args()

    report = build_report()

    if args.action == "init":
        print("CCN-01 station identity initialized.")

    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
