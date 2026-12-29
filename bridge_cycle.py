"""Wireless-mode stub: bridge loop disabled."""


def main(*args, **kwargs):
    return {"mode": "wireless_only", "bridge_disabled": True}


if __name__ == "__main__":
    print(main())
