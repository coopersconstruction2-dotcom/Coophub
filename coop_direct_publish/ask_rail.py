import json
from pathlib import Path

RAILS = {
    "1": "direct_merchant",
    "2": "affiliate_network",
    "3": "travel_partner",
}

def main():
    try:
        print("Select monetization rail:")
        print("  1) Direct merchant (QR / promo / flat or rev-share)")
        print("  2) Affiliate network (CJ / Impact / Rakuten / Awin)")
        print("  3) Travel / hotel partner (deep links / API / TAAP)")
        choice = input("Choice [1/2/3]: ").strip()
        rail = RAILS.get(choice)
        if not rail:
            print("Invalid choice. Aborted.")
            return

        payout_method = input("Payout destination [bank/echeck]: ").strip().lower() or "bank"
        tx_ref = input("Transaction/settlement ref (blank if pending): ").strip()
        status = "verified_settled" if tx_ref else "pending_verification"

        out = {
            "rail": rail,
            "payout_method": payout_method,
            "tx_ref": tx_ref or None,
            "status": status,
        }
        Path("rail_choice.json").write_text(json.dumps(out, indent=2) + "\n")
        print("Saved rail_choice.json:")
        print(json.dumps(out, indent=2))
    except (KeyboardInterrupt, EOFError):
        print("\nCanceled.")

if __name__ == "__main__":
    main()
