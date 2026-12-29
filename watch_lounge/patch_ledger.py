from pathlib import Path

p = Path("app.py")
src = p.read_text(encoding="utf-8")

if "CREATE TABLE IF NOT EXISTS ledger" not in src:
    src = src.replace(
        "CREATE TABLE IF NOT EXISTS messages (",
        "CREATE TABLE IF NOT EXISTS ledger (\n"
        "  id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
        "  label TEXT NOT NULL,\n"
        "  gross_amount REAL NOT NULL,\n"
        "  split_pct REAL NOT NULL DEFAULT 0.0,\n"
        "  settled INTEGER NOT NULL DEFAULT 0,\n"
        "  created_at TEXT DEFAULT CURRENT_TIMESTAMP\n"
        ");\n"
        "CREATE TABLE IF NOT EXISTS messages ("
    )

route_code = (
    '\n@app.route("/api/ledger", methods=["GET", "POST"])\n'
    'def api_ledger():\n'
    '    with db_conn() as db:\n'
    '        if request.method == "POST":\n'
    '            d = request.get_json(force=True)\n'
    '            label = (d.get("label") or "").strip()[:120]\n'
    '            gross = float(d.get("gross_amount") or 0)\n'
    '            split_pct = float(d.get("split_pct") or 0)\n'
    '            settled = 1 if d.get("settled") else 0\n'
    '            if not label or gross <= 0:\n'
    '                return jsonify({"ok": False}), 400\n'
    '            db.execute(\n'
    '                "INSERT INTO ledger (label, gross_amount, split_pct, settled) VALUES (?,?,?,?)",\n'
    '                (label, gross, split_pct, settled),\n'
    '            )\n'
    '            return jsonify({"ok": True})\n'
    '        rows = [dict(r) for r in db.execute("SELECT * FROM ledger ORDER BY id DESC LIMIT 50").fetchall()]\n'
    '        net = sum(r["gross_amount"] * (1.0 - r["split_pct"] / 100.0) for r in rows if r["settled"])\n'
    '        return jsonify({"entries": rows, "settled_net_total": round(net, 2)})\n'
)

if "/api/ledger" not in src:
    src = src.replace('if __name__=="__main__":', route_code + '\nif __name__=="__main__":')

p.write_text(src, encoding="utf-8")
print("PATCHED_LEDGER_OK")
