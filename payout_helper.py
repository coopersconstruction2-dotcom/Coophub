from decimal import Decimal, ROUND_HALF_UP
import json


def money(val) -> Decimal:
    return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def compute_split(gross, cost=0, share_rate="0.15"):
    g = money(gross)
    c = money(cost)
    rate = Decimal(str(share_rate))
    share = (g * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    net = (g - c - share).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {
        "gross_payout": float(g),
        "actual_cost": float(c),
        "coop_share_15": float(share),
        "net_payout": float(net),
    }


def build_payment_instructions(
    rail: str,
    amount,
    recipient_label: str,
    reference: str,
    cashtag: str = "",
    paypal_handle_or_email: str = "",
    echeck_note: str = "",
) -> str:
    amt = money(amount)
    rail_norm = rail.strip().lower()
    if rail_norm == "cash_app":
        target = cashtag or recipient_label
        return (
            f"Payment via Cash App to {target}\n"
            f"Amount Due: ${amt:.2f}\n"
            f"Reference / Memo: {reference}\n"
            f"Note: Please include '{reference}' in the Cash App note."
        )
    if rail_norm == "paypal":
        target = paypal_handle_or_email or recipient_label
        return (
            f"Payment via PayPal to {target}\n"
            f"Amount Due: ${amt:.2f}\n"
            f"Reference / Invoice ID: {reference}\n"
            f"Note: Please include '{reference}' in the payment note."
        )
    if rail_norm == "echeck":
        return (
            f"Electronic Check / ACH Payment Request for {recipient_label}\n"
            f"Amount Due: ${amt:.2f}\n"
            f"Reference / Check-Invoice ID: {reference}\n"
            f"Status: Awaiting authorization & bank clearing\n"
            f"Details: {echeck_note or 'Send eCheck / ACH authorization with reference ID above.'}"
        )
    raise ValueError(f"Unsupported payment rail: {rail}")


if __name__ == "__main__":
    print(json.dumps(compute_split("75.00", "0.00", "0.15"), indent=2))
