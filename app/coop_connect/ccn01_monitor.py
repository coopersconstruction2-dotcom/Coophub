#!/usr/bin/env python3
import json
import shutil
import socket
import subprocess
from datetime import datetime, timezone

def run(command):
    if not shutil.which(command[0]):
        return "COMMAND_UNAVAILABLE"
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=8
        )
        return (result.stdout or result.stderr).strip() or "NO_OUTPUT"
    except Exception as error:
        return "UNAVAILABLE: " + str(error)

def dns_check():
    try:
        socket.getaddrinfo("example.com", 443)
        return "AVAILABLE"
    except OSError:
        return "UNAVAILABLE"

report = {
    "project": "Coop Connect",
    "station_id": "COOP-777891CA9225",
    "check_time": datetime.now(timezone.utc).isoformat(),
    "network_interfaces": run(["ip", "-brief", "link"]),
    "ip_addresses": run(["ip", "-brief", "addr"]),
    "routing_table": run(["ip", "route"]),
    "dns_connectivity": dns_check(),
    "radio_station_hardware": "NOT_VERIFIED",
    "deployment_status": "NOT_DEPLOYED",
    "check_type": "READ_ONLY"
}

print(json.dumps(report, indent=2))
