import sys
from urllib.parse import urlparse

BAD_SUBSTRINGS = (
    "placeholder",
    "example.com",
    "real-listing-url",
    "real-link-here",
    "actual study or gig title",
    "real study or gig title",
    "test_",
    "dummy",
    "noop",
)


def is_real_opportunity(title: str, url: str, payout: float) -> tuple[bool, str]:
    t = (title or "").strip()
    u = (url or "").strip()
    low_t = t.lower()
    low_u = u.lower()

    if not t or len(t) < 4:
        return False, "missing or too-short title"
    if any(b in low_t or b in low_u for b in BAD_SUBSTRINGS):
        return False, "placeholder or test string detected"
    parsed = urlparse(u)
    if parsed.scheme not in ("https", "http") or "." not in parsed.netloc:
        return False, "invalid URL"
    if payout is None or float(payout) < 0:
        return False, "payout cannot be negative"
    return True, "ok"


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: real_only_guard.py <title> <url> <expected_payout>")
        sys.exit(2)
    ok, reason = is_real_opportunity(sys.argv[1], sys.argv[2], float(sys.argv[3]))
    print(f"{'ALLOW' if ok else 'BLOCK'}: {reason}")
    sys.exit(0 if ok else 1)
