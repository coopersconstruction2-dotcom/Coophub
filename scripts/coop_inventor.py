import http.server
import json
import socketserver
import sys
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path.home() / "coop"
OUT_DIR = BASE_DIR / "out"

DOMAINS = {
    "1": ("Universal Software & Polyglot Engine", "Standard Flat Fee", "Multi-tenant schema, 100+ language localization, payment/royalty hooks, and 10% platform royalty support."),
    "2": ("Rapid Game Development & Animation Suite", "Standard Flat Fee", "Core game loop, 2D/3D sprite & animation pipeline, storyboard frames, build script, and storefront listing."),
    "3": ("Smart Housing & Architecture Specs", "Standard Flat Fee", "Demolition notes, structural framing, electrical/IoT sensor map, municipal zoning/code checks, and material takeoff."),
    "4": ("Solar & Modular Refrigeration", "Standard Flat Fee", "Solar/power sizing, digital thermal control, insulation/gasket BOM, and precision cut-lists."),
    "5": ("Electric Bikes & Custom Furniture", "Standard Flat Fee", "Hybrid drive/battery/GPS telemetry specs, cut-lists, bill of materials, and structural build specs."),
    "6": ("Truth-First Feasibility & Policy Framework", "Standard Flat Fee", "Ground-truth feasibility audit, physics/code checks, zoning compliance, and contract templates."),
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def save_log(prefix: str, payload: dict) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    path = OUT_DIR / f"{prefix}_{stamp}.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def cmd_summary() -> None:
    print("=== PROJECT COOP — MASTER DOMAIN & COMMAND SUMMARY ===")
    for k, (name, pricing, desc) in DOMAINS.items():
        print(f"[{k}] {name} ({pricing}) -> {desc}")
    print("Settlement Rails Supported: Cash App, PayPal, eCheck (settled only upon verified receipt)")
    print("Commands: summary | brief <1-6> | truth <topic> | visual <topic> | quote <1-6> <client> | logs | pitch <investor> | commercial <brand> | endorse <brand> | serve [port]")


def cmd_brief(domain_id: str) -> None:
    d = DOMAINS.get(str(domain_id).strip())
    if not d:
        print("Invalid domain <1-6>. Use `coop_inventor.py summary` to view domains.")
        sys.exit(1)
    name, pricing, desc = d
    record = {
        "type": "domain_brief",
        "domain_id": str(domain_id).strip(),
        "domain_name": name,
        "pricing_model": pricing,
        "deliverables": desc,
        "settlement_rails": ["Cash App", "PayPal", "eCheck"],
        "created_at": now_iso(),
    }
    out = save_log("brief", record)
    print(json.dumps(record, indent=2))
    print("Saved brief log:", out)


def cmd_truth(topic: str) -> None:
    record = {
        "type": "truth_audit",
        "topic": topic.strip(),
        "checks": [
            "Ground-truth feasibility & real build/operating cost check",
            "Physics, safety, and code/zoning compliance checklist",
            "Verified-receipt accounting rule (no unverified payouts marked settled)",
        ],
        "created_at": now_iso(),
    }
    out = save_log("truth", record)
    print(json.dumps(record, indent=2))
    print("Saved truth audit log:", out)


def cmd_visual(topic: str) -> None:
    record = {
        "type": "visual_spec",
        "topic": topic.strip(),
        "deliverables": [
            "3D CAD / layout wireframe & view plan",
            "Animated video storyboard & scene cues",
            "Bill of materials (BOM) & cut-list specification",
        ],
        "created_at": now_iso(),
    }
    out = save_log("visual", record)
    print(json.dumps(record, indent=2))
    print("Saved visual spec log:", out)


def cmd_quote(domain_id: str, client_name: str) -> None:
    d = DOMAINS.get(str(domain_id).strip())
    if not d:
        print("Invalid domain <1-6>.")
        sys.exit(1)
    name, pricing, desc = d
    record = {
        "type": "flat_fee_quote",
        "client": client_name.strip() or "Client",
        "domain_id": str(domain_id).strip(),
        "domain_name": name,
        "pricing_model": pricing,
        "scope_summary": desc,
        "payment_rails": ["Cash App", "PayPal", "eCheck"],
        "settlement_status": "awaiting_verified_payment",
        "created_at": now_iso(),
    }
    out = save_log("quote", record)
    print(json.dumps(record, indent=2))
    print("Saved quote log:", out)


def cmd_pitch(investor: str) -> None:
    record = {
        "type": "investor_pitch",
        "investor": investor.strip() or "Partner / Investor",
        "model": "Standard flat-fee packages, 10% platform/game royalty structure, and verified settlement rails (Cash App, PayPal, eCheck).",
        "created_at": now_iso(),
    }
    out = save_log("pitch", record)
    print(json.dumps(record, indent=2))
    print("Saved pitch log:", out)


def cmd_commercial(brand: str) -> None:
    record = {
        "type": "commercial_spec",
        "brand": brand.strip() or "Brand Partner",
        "components": [
            "Commercial script & hook breakdown",
            "Storyboard frames & voiceover cue sheet",
            "Localization readiness & audio/video reel checklist",
        ],
        "created_at": now_iso(),
    }
    out = save_log("commercial", record)
    print(json.dumps(record, indent=2))
    print("Saved commercial log:", out)


def cmd_endorse(brand: str) -> None:
    record = {
        "type": "endorsement_brief",
        "brand": brand.strip() or "Brand Partner",
        "terms_framework": "Co-branded licensing & endorsement intake scope with Cash App, PayPal, or eCheck settlement rails.",
        "created_at": now_iso(),
    }
    out = save_log("endorse", record)
    print(json.dumps(record, indent=2))
    print("Saved endorsement log:", out)


def cmd_logs() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files = sorted(OUT_DIR.glob("*.json"))
    if not files:
        print("No JSON logs found in", OUT_DIR)
        return
    for f in files[-30:]:
        print(f"{f.name} ({f.stat().st_size} bytes)")


def cmd_serve(port: int = 8080) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    handler = lambda *args, **kwargs: http.server.SimpleHTTPRequestHandler(*args, directory=str(OUT_DIR), **kwargs)
    with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
        print("=== STARTING COOP WEB PORTAL SERVER ===")
        print(f" Local Web View: http://localhost:{port}/index.html")
        print(f" Serving files from: {OUT_DIR}")
        print(" Press Ctrl+C in Termux to stop the server.")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")


def main() -> None:
    args = sys.argv[1:]
    if not args or args[0] == "summary":
        cmd_summary()
        return
    cmd = args[0]
    if cmd == "brief" and len(args) >= 2:
        cmd_brief(args[1])
    elif cmd == "truth" and len(args) >= 2:
        cmd_truth(" ".join(args[1:]))
    elif cmd == "visual" and len(args) >= 2:
        cmd_visual(" ".join(args[1:]))
    elif cmd == "quote" and len(args) >= 2:
        client = args[2] if len(args) >= 3 else "Client"
        cmd_quote(args[1], client)
    elif cmd == "pitch" and len(args) >= 2:
        cmd_pitch(" ".join(args[1:]))
    elif cmd == "commercial" and len(args) >= 2:
        cmd_commercial(" ".join(args[1:]))
    elif cmd == "endorse" and len(args) >= 2:
        cmd_endorse(" ".join(args[1:]))
    elif cmd == "logs":
        cmd_logs()
    elif cmd == "serve":
        p = int(args[1]) if len(args) >= 2 else 8080
        cmd_serve(p)
    else:
        cmd_summary()


if __name__ == "__main__":
    main()
