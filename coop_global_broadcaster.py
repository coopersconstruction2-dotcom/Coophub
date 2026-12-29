#!/usr/bin/env python3
import json, shutil, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote_plus, urlencode

DEFAULT_PORT = 8788
PLATFORMS = {
    "x": {
        "name": "X (Twitter)",
        "share_url_tpl": "https://twitter.com/intent/tweet?text={text}",
        "copy": "Coop & Group Slots are open at standard rates (zero discounts):\n• Coop Local-First Workflow & Tracking Setup (Python & SQLite • Architectural background)\n• Group Studio, Podcast, Show & Content Slots\n• Group Kitchen, Prep, Food & Show Slots\n• First-Chance Trial Slots\nLock your window: {url}",
    },
    "youtube": {
        "name": "YouTube",
        "share_url_tpl": "https://www.youtube.com/upload",
        "copy": "COOP & GROUP SLOTS — STANDARD RATES • BUILT-IN STRUCTURE\nDeploy local-first Python & SQLite workflow tracking (architectural systems background) or book structured Group Studio, Podcast, Kitchen & Trial windows.\nVetting & Booking Intake: {url}",
    },
    "instagram": {
        "name": "Instagram",
        "share_url_tpl": "https://www.instagram.com/",
        "copy": "Standard rates only. Built-in structure & repeatable checklists.\n1. Coop Local-First Workflow & Tracking (Python & SQLite • Architectural background)\n2. Group Studio, Podcast, Show & Content Slots\n3. Group Kitchen, Prep, Food & Show Slots\n4. First-Chance Trial Slots ('Give Them a Shot')\nBook & vet via link: {url}",
    },
    "tiktok": {
        "name": "TikTok",
        "share_url_tpl": "https://www.tiktok.com/upload",
        "copy": "Stop paying for an empty clock with zero structure. Standard rates only:\n• Coop Local-First Workflow & Tracking (Python & SQLite • Architectural background)\n• Group Studio, Podcast, Kitchen & First-Chance Trial Slots\nLink: {url}",
    },
}

def open_in_termux(platform_key: str, public_url: str) -> None:
    if platform_key not in PLATFORMS:
        print(f"Choose from: {', '.join(PLATFORMS.keys())}")
        return
    info = PLATFORMS[platform_key]
    tracked = f"{public_url.rstrip('/')}?{urlencode({'utm_source': platform_key, 'utm_medium': 'social', 'utm_campaign': 'global_launch'})}"
    text = info["copy"].format(url=tracked)
    intent_url = info["share_url_tpl"].format(text=quote_plus(text))
    if shutil.which("termux-clipboard-set"):
        subprocess.run(["termux-clipboard-set"], input=text.encode("utf-8"), check=False)
        print("Copied caption to clipboard.")
    if shutil.which("termux-open-url"):
        subprocess.run(["termux-open-url", intent_url], check=False)
        print(f"Opened {info['name']}.")
    else:
        print(intent_url)

def start_cloudflare_tunnel(port: int = DEFAULT_PORT) -> None:
    if not shutil.which("cloudflared"):
        print("Run: pkg update && pkg install cloudflared -y")
        return
    subprocess.run(["cloudflared", "tunnel", "--url", f"http://127.0.0.1:{port}"], check=False)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "help"
    if cmd == "tunnel":
        start_cloudflare_tunnel(int(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_PORT)
    elif cmd == "post":
        open_in_termux(sys.argv[2], sys.argv[3])
    else:
        print("Usage: python3 coop_global_broadcaster.py [tunnel 8788 | post <x|youtube|instagram|tiktok> <REAL_URL>]")
