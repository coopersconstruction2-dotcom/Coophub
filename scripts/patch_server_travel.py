import json
from pathlib import Path

p = Path.home() / "coop/server.py"
txt = p.read_text(encoding="utf-8")

if "/api/travel" in txt:
    print("server.py already has /api/travel")
else:
    lines = txt.splitlines(keepends=True)
    new_lines = []
    inserted = False
    for line in lines:
        if not inserted and line.lstrip().startswith("super().do_GET()"):
            indent = line[: len(line) - len(line.lstrip())]
            block = (
                f'{indent}if self.path == "/api/travel":\n'
                f'{indent}    t_path = BASE_DIR / "out" / "coop_discount_stay_travel.json"\n'
                f'{indent}    if t_path.exists():\n'
                f'{indent}        body = t_path.read_text(encoding="utf-8").encode("utf-8")\n'
                f'{indent}    else:\n'
                f'{indent}        body = json.dumps({{"app_name": "Coop Discount Stay/Travel", "modes": []}}).encode("utf-8")\n'
                f'{indent}    self.send_response(200)\n'
                f'{indent}    self.send_header("Content-Type", "application/json; charset=utf-8")\n'
                f'{indent}    self.send_header("Content-Length", str(len(body)))\n'
                f'{indent}    self.end_headers()\n'
                f'{indent}    self.wfile.write(body)\n'
                f'{indent}    return\n'
            )
            new_lines.append(block)
            inserted = True
        new_lines.append(line)

    if inserted:
        p.write_text("".join(new_lines), encoding="utf-8")
        print("Added /api/travel endpoint to server.py")
    else:
        print("Still could not find super().do_GET() in server.py")
