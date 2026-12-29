import json
import sys
from datetime import datetime, timezone
from pathlib import Path

out_dir = Path.home() / "coop/out"
out_dir.mkdir(parents=True, exist_ok=True)
log_path = out_dir / "travel_settlement_ledger.json"

if len(sys.argv) < 5:
    print("Usage: python3 scripts/log_travel_payout.py <amount_usd> <rail:Cash App|PayPal|eCheck> <mode_or_offer> <tx_ref> [note]")
    sys.exit(1)

amount = float(sys.argv[1])
rail = sys.argv[2]
offer = sys.argv[3]
tx_ref = sys.argv[4]
note = sys.argv[5] if len(sys.argv) > 5 else ""

ledger = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else {"entries": []}
entry = {
    "settled_at_utc": datetime.now(timezone.utc).isoformat(),
    "amount_usd": round(amount, 2),
    "payout_rail": rail,
    "mode_or_offer": offer,
    "transaction_ref": tx_ref,
    "status": "verified_settled",
    "note": note,
}
ledger["entries"].append(entry)
ledger["total_settled_usd"] = round(sum(float(e.get("amount_usd", 0)) for e in ledger["entries"]), 2)
log_path.write_text(json.dumps(ledger, indent=2), encoding="utf-8")
print("Logged settlement:", entry, "| Total:", ledger["total_settled_usd"])
