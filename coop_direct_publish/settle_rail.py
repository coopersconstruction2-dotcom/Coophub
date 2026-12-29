import json
import sys
from pathlib import Path
from payout_guard import assert_can_settle, UnverifiedPayoutError

def main() -> None:
    if len(sys.argv) < 3:
        print("Usage: python3 settle_rail.py <rail_name> <tx_ref>")
        sys.exit(1)

    rail_name, tx_ref = sys.argv[1], sys.argv[2].strip()
    path = Path("rail_choice.json")
    data = json.loads(path.read_text())
    rails = data.get("rails", {})
    if rail_name not in rails:
        raise KeyError(f"Unknown rail '{rail_name}'. Available: {', '.join(rails)}")

    candidate = dict(rails[rail_name])
    candidate["tx_ref"] = tx_ref or None
    verified_ref = assert_can_settle(rail_name, candidate)

    rails[rail_name]["tx_ref"] = verified_ref
    rails[rail_name]["status"] = "verified_settled"
    path.write_text(json.dumps(data, indent=2) + "\n")
    print(f"Settled {rail_name} with tx_ref={verified_ref}")

if __name__ == "__main__":
    try:
        main()
    except UnverifiedPayoutError as exc:
        print(f"BLOCKED: {exc}")
        sys.exit(2)
