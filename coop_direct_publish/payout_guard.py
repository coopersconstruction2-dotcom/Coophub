from rail_router import active_rails, can_mark_settled


class UnverifiedPayoutError(ValueError):
    """Raised when attempting to mark a payout settled without a transaction reference."""


def get_executable_rails(path: str = "rail_choice.json") -> list[tuple[str, dict]]:
    return active_rails(path)


def assert_can_settle(rail_name: str, cfg: dict) -> str:
    tx_ref = (cfg.get("tx_ref") or "").strip()
    if not can_mark_settled(cfg):
        raise UnverifiedPayoutError(
            f"Cannot mark rail '{rail_name}' as settled without a tx_ref."
        )
    return tx_ref


if __name__ == "__main__":
    rails = get_executable_rails()
    print(f"Loaded {len(rails)} active bank/echeck rail(s):")
    for name, cfg in rails:
        try:
            ref = assert_can_settle(name, cfg)
            print(f"  [OK] {name}: tx_ref={ref}")
        except UnverifiedPayoutError as exc:
            print(f"  [BLOCKED] {exc}")
