"""Wireless-mode queue consumer: ADB / USB bridge disabled."""


def read_queue(*args, **kwargs):
    return []


def action_to_adb_commands(item):
    return []


def consume_once(*args, **kwargs):
    return {"mode": "wireless_only", "adb_disabled": True, "processed": 0}
