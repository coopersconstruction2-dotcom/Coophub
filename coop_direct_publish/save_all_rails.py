import json
from pathlib import Path

payout_method = input("Default payout destination [bank/echeck]: ").strip().lower() or "bank"
tx_ref = input("Transaction/settlement ref (blank if pending): ").strip()
status = "verified_settled" if tx_ref else "pending_verification"

rails = [
    "direct_merchant",
    "affiliate_network",
    "travel_partner",
]

out = {
    "rails": {
        rail: {
            "enabled": True,
            "payout_method": payout_method,
            "tx_ref": tx_ref or None,
            "status": status,
        }
        for rail in rails
    }
}

Path("rail_choice.json").write_text(json.dumps(out, indent=2) + "\n")
print("Saved rail_choice.json:")
print(json.dumps(out, indent=2))
