"""Wireless-mode bridge helper: ADB / USB commands disabled."""


def read_queue(*args, **kwargs):
    return []


def clear_queue(*args, **kwargs):
    return 0


def action_to_adb_commands(item):
    return []
