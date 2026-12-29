import json
from pathlib import Path

VALID_PAYOUT_METHODS = {"bank", "echeck"}

def load_rails(path: str = "rail_choice.json") -> dict:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Missing {path}. Run save_all_rails.py or ask_rail.py first.")
    data = json.loads(p.read_text())
    rails = data.get("rails", {})
    if not isinstance(rails, dict):
        raise ValueError("Invalid rail_choice.json: 'rails' must be an object.")
    return rails

def active_rails(path: str = "rail_choice.json") -> list[tuple[str, dict]]:
    rails = load_rails(path)
    ready = []
    for name, cfg in rails.items():
        if not cfg.get("enabled"):
            continue
        method = (cfg.get("payout_method") or "").strip().lower()
        if method not in VALID_PAYOUT_METHODS:
            raise ValueError(f"Rail '{name}' has unsupported payout_method '{method}'.")
        ready.append((name, cfg))
    return ready

def can_mark_settled(cfg: dict) -> bool:
    tx_ref = (cfg.get("tx_ref") or "").strip()
    return bool(tx_ref)

def route_summary(path: str = "rail_choice.json") -> None:
    rails = active_rails(path)
    if not rails:
        print("No enabled rails.")
        return
    for name, cfg in rails:
        tx_ref = cfg.get("tx_ref")
        settled_ok = can_mark_settled(cfg)
        state = "verified_settled" if (cfg.get("status") == "verified_settled" and settled_ok) else "pending_verification"
        print(f"- {name}: method={cfg.get('payout_method')} tx_ref={tx_ref} state={state}")

if __name__ == "__main__":
    route_summary()
