#!/usr/bin/env python3
import json
import os
import platform
import shutil
import socket
from datetime import datetime, timezone

def command_exists(name):
    return shutil.which(name) is not None

def get_interfaces():
    path = "/sys/class/net"
    try:
        return sorted(os.listdir(path))
    except (OSError, PermissionError):
        return ["UNAVAILABLE_TO_TERMUX"]

def check_dns():
    try:
        socket.getaddrinfo("example.com", 443)
        return "available"
    except OSError as error:
        return "unavailable: " + str(error)

def main():
    report = {
        "project": "Coop Connect",
        "station_design": "CCN-01",
        "status": "LOCAL_DIAGNOSTIC_ONLY",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "device": platform.node(),
        "operating_system": platform.platform(),
        "python": platform.python_version(),
        "network_interfaces": get_interfaces(),
        "internet_dns_test": check_dns(),
        "available_tools": {
            "ip": command_exists("ip"),
            "ping": command_exists("ping"),
            "curl": command_exists("curl"),
            "openssl": command_exists("openssl")
        },
        "deployment_status": "NOT_DEPLOYED"
    }

    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
