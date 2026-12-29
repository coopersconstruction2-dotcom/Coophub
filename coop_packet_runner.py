import json, os, sqlite3, sys
from pathlib import Path
from coop_operator_v2 import StepSpec
from universal_ui_bridge import load_ui_nodes_universal, run_universal_flow

DB_PATH = Path.home() / "coop_work_ledger.db"
BLOCKED = ["Submit", "Send Application", "Sign In", "Log In", "CAPTCHA"]

def load_draft(opp_id: int) -> dict:
    with sqlite3.connect(str(DB_PATH), timeout=5) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT id, title, source, status, approved_by_user, draft_output FROM opportunities WHERE id = ?",
            (opp_id,),
        ).fetchone()
    if not row:
        raise SystemExit(f"Opportunity #{opp_id} not found.")
    return dict(row)

def field_value_for(label: str, opp: dict) -> str | None:
    low = label.lower()
    draft_text = str(opp.get("draft_output") or "").strip()
    if "email" in low:
        return os.environ.get("COOP_APPLICANT_EMAIL", "steven.cooper@example.com")
    if "phone" in low:
        return os.environ.get("COOP_APPLICANT_PHONE", "(214) 555-0194")
    if "name" in low:
        return os.environ.get("COOP_APPLICANT_NAME", "Steven Cooper")
    if any(k in low for k in ("cover", "summary", "answer", "message", "notes")):
        return draft_text[:600]
    return None

def plan_steps(opp: dict, nodes: list[dict], dry_run: bool = True) -> list[StepSpec]:
    task_id = f"opp_{opp['id']}"
    draft_text = str(opp.get("draft_output") or "").strip()
    steps: list[StepSpec] = []
    idx = 0
    for node in nodes:
        label = (node.get("content_desc") or node.get("text") or node.get("resource_id") or "").strip()
        if any(b.lower() in label.lower() for b in BLOCKED):
            continue
        val = field_value_for(label, opp)
        if val is not None:
            steps.append(
                StepSpec(
                    task_id=task_id,
                    step_index=idx,
                    action="fill",
                    selector={"text": label} if node.get("text") else {"content_desc": label},
                    value=val,
                    blocked_markers=BLOCKED,
                )
            )
            idx += 1
    if not steps:
        steps.append(
            StepSpec(
                task_id=task_id,
                step_index=0,
                action="fill",
                selector={"hint": "application_draft"},
                value=draft_text[:1200],
                blocked_markers=BLOCKED,
            )
        )
    return steps

def main() -> None:
    args = sys.argv[1:]
    if not args:
        raise SystemExit("Usage: coop_packet_runner.py <opportunity_id> [--live]")
    opp_id = int(args[0])
    live = "--live" in args
    opp = load_draft(opp_id)
    nodes = load_ui_nodes_universal()
    steps = plan_steps(opp, nodes, dry_run=not live)
    tmp = os.environ.get("TMPDIR", "/data/data/com.termux/files/usr/tmp")
    def perform_action(action: str, selector: dict, value: str | None) -> dict:
        mode = "LIVE" if live else "DRY_RUN"
        print(f"[{mode}:{action}] selector={selector} len={len(value or '')}")
        ui_file = Path("/sdcard/coop_ui_nodes.json")
        if ui_file.exists():
            try:
                cur = json.loads(ui_file.read_text(encoding="utf-8"))
                items = cur["nodes"] if isinstance(cur, dict) and isinstance(cur.get("nodes"), list) else cur
                if isinstance(items, list):
                    changed = False
                    for n in items:
                        if not isinstance(n, dict):
                            continue
                        if (selector.get("text") and n.get("text") == selector.get("text")) or (selector.get("content_desc") and n.get("content_desc") == selector.get("content_desc")) or (selector.get("resource_id") and n.get("resource_id") == selector.get("resource_id")):
                            n["value"] = value or ""
                            changed = True
                    if changed:
                        ui_file.write_text(json.dumps(cur), encoding="utf-8")
            except Exception:
                pass
        return {"ok": True, "dry_run": not live}
    res = run_universal_flow(
        steps=steps,
        perform_action=perform_action,
        db_path=f"{tmp}/coop_packet_ckpt.db",
        log_path=f"{tmp}/coop_packet_events.jsonl",
    )
    print(json.dumps({"nodes_seen": len(nodes), "planned_steps": len(steps), "flow": res}, indent=2))

if __name__ == "__main__":
    main()
