#!/usr/bin/env python3
"""Coop five-campaign coordinator. Safe dry-run only."""

import os
from datetime import datetime, timezone

CAMPAIGNS = [
    {
        "id": "free_movies",
        "name": "Free Movies",
        "url_key": "COOP_MOVIES_URL",
        "message": "Explore the Coop free movie experience. Visit: "
    },
    {
        "id": "discount_travel",
        "name": "Discount Hotels + Transportation",
        "url_key": "COOP_TRAVEL_URL",
        "message": "Explore Coop discount hotel stays and transportation options. Visit: "
    },
    {
        "id": "game_room",
        "name": "Game Room",
        "url_key": "COOP_GAMES_URL",
        "message": "Explore the Coop game room and its available games. Visit: "
    },
    {
        "id": "free_phone",
        "name": "Free Phone",
        "url_key": "COOP_PHONE_URL",
        "message": "Explore Coop phone and video calling. Check service availability and terms. Visit: "
    },
    {
        "id": "coop_app",
        "name": "Coop App",
        "url_key": "COOP_APP_URL",
        "message": "Discover the Coop app and explore its available features. Visit: "
    },
]

PLATFORMS = [
    ("Adobe Express Scheduler", "https://new.express.adobe.com/tools/content-scheduler"),
    ("Buffer", "https://publish.buffer.com/"),
    ("Facebook + Instagram", "https://business.facebook.com/latest/composer"),
    ("X", "https://twitter.com/intent/tweet"),
    ("Threads", "https://www.threads.net/"),
    ("Bluesky", "https://bsky.app/"),
    ("WhatsApp", "https://api.whatsapp.com/"),
]

def main():
    now = datetime.now(timezone.utc).isoformat()
    print("=" * 68)
    print("COOP — FIVE-CAMPAIGN HOURLY COORDINATOR")
    print("MODE: DRY RUN — NO POSTS, NO BROWSER OPENING, NO SCHEDULING")
    print("UTC check:", now)
    print("=" * 68)

    ready = 0
    waiting = 0

    for campaign in CAMPAIGNS:
        url = os.environ.get(campaign["url_key"], "").strip()
        valid = url.startswith("https://") or url.startswith("http://")

        print("\nCAMPAIGN:", campaign["name"])
        print("ID:", campaign["id"])

        if valid:
            ready += 1
            print("DESTINATION: CONFIGURED")
            print("PREVIEW:", campaign["message"] + url)
        else:
            waiting += 1
            print("DESTINATION: NEEDS VERIFIED PUBLIC URL")
            print("MISSING ENVIRONMENT VARIABLE:", campaign["url_key"])
            print("PREVIEW:", campaign["message"] + "[PUBLIC LINK REQUIRED]")

        print("PLATFORM DESTINATIONS:")
        for name, link in PLATFORMS:
            print("  -", name, ":", link)

        print("PUBLISH STATUS: NOT PUBLISHED")
        print("OWNER APPROVAL: REQUIRED")

    print("\n" + "=" * 68)
    print("CAMPAIGNS READY FOR LINK REVIEW:", ready)
    print("CAMPAIGNS WAITING FOR LINKS:", waiting)
    print("CAMPAIGNS TOTAL:", len(CAMPAIGNS))
    print("PLATFORMS LISTED:", len(PLATFORMS))
    print("ACTUAL POSTS SENT: 0")
    print("EXISTING CRON: UNCHANGED")
    print("=" * 68)

if __name__ == "__main__":
    main()
