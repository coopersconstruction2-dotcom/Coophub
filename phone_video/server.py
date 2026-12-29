import json
import os
import sqlite3
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from pathlib import Path

HOST = "127.0.0.1"
PORT = int(os.environ.get("COOP_CALL_PORT", "8790"))
DB_PATH = os.path.join(os.path.dirname(__file__), "calls.db")
MAX_CALL_SECONDS = int(os.environ.get("COOP_MAX_CALL_SECONDS", "3600"))


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS call_rooms (
                room_id TEXT PRIMARY KEY,
                mode TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                ended_at INTEGER
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS call_signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_id TEXT NOT NULL,
                sender TEXT NOT NULL,
                kind TEXT NOT NULL,
                payload TEXT NOT NULL,
                created_at INTEGER NOT NULL
            )
            """
        )


HTML_UI = """<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Coop Free Phone & Video Calls</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 20px; background: #111; color: #f5f5f5; }
    .row { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }
    input, select, button { padding: 8px 12px; border-radius: 6px; border: 1px solid #444; background: #222; color: #fff; }
    button { cursor: pointer; background: #1f6feb; border-color: #1f6feb; }
    button.danger { background: #da3633; border-color: #da3633; }
    video { width: 46%; max-width: 360px; background: #000; border-radius: 8px; border: 1px solid #333; }
    #status { margin: 10px 0; color: #7ee787; }
  </style>
</head>
<body>
  <h2>Coop Free Phone &amp; Video Calls</h2>
  <div class="row">
    <input id="roomInput" placeholder="Room ID (auto if blank)" />
    <select id="modeSelect">
      <option value="voice">Free Phone (Voice)</option>
      <option value="video">Video Call (Voice + Video)</option>
    </select>
    <button id="createBtn">Create Room</button>
    <button id="joinBtn">Join Room</button>
    <button id="hangupBtn" class="danger">End Call</button>
  </div>
  <div id="status">Idle — ready to start a standalone call room.</div>
  <div class="row">
    <video id="localVideo" autoplay muted playsinline></video>
    <video id="remoteVideo" autoplay playsinline></video>
  </div>
  <script>
    const rtcConfig = { iceServers: [{ urls: "stun:stun.l.google.com:19302" }] };
    let pc = null;
    let localStream = null;
    let currentRoom = null;
    let pollTimer = null;
    let lastSignalId = 0;
    const peerId = crypto.randomUUID ? crypto.randomUUID() : String(Math.random());

    const setStatus = (msg) => { document.getElementById("status").textContent = msg; };

    async function ensureMedia(mode) {
      if (localStream) return localStream;
      localStream = await navigator.mediaDevices.getUserMedia({
        audio: true,
        video: mode === "video"
      });
      document.getElementById("localVideo").srcObject = localStream;
      return localStream;
    }

    async function setupPeer(mode, isCaller) {
      pc = new RTCPeerConnection(rtcConfig);
      const stream = await ensureMedia(mode);
      stream.getTracks().forEach(track => pc.addTrack(track, stream));

      pc.ontrack = (event) => {
        document.getElementById("remoteVideo").srcObject = event.streams[0];
      };

      pc.onicecandidate = async (event) => {
        if (event.candidate && currentRoom) {
          await sendSignal(currentRoom, "ice", event.candidate);
        }
      };

      if (isCaller) {
        const offer = await pc.createOffer();
        await pc.setLocalDescription(offer);
        await sendSignal(currentRoom, "offer", offer);
      }
    }

    async function sendSignal(roomId, kind, payload) {
      await fetch("/api/signal", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ room_id: roomId, sender: peerId, kind, payload })
      });
    }

    async function pollSignals() {
      if (!currentRoom) return;
      const res = await fetch(`/api/signals?room_id=${encodeURIComponent(currentRoom)}&after=${lastSignalId}`);
      const data = await res.json();
      const mode = document.getElementById("modeSelect").value;

      for (const sig of data.signals || []) {
        lastSignalId = Math.max(lastSignalId, sig.id);
        if (sig.sender === peerId) continue;

        if (sig.kind === "offer") {
          if (!pc) await setupPeer(mode, false);
          await pc.setRemoteDescription(new RTCSessionDescription(sig.payload));
          const answer = await pc.createAnswer();
          await pc.setLocalDescription(answer);
          await sendSignal(currentRoom, "answer", answer);
          setStatus(`Connected in room ${currentRoom} (${mode})`);
        } else if (sig.kind === "answer" && pc) {
          await pc.setRemoteDescription(new RTCSessionDescription(sig.payload));
          setStatus(`Connected in room ${currentRoom} (${mode})`);
        } else if (sig.kind === "ice" && pc && sig.payload) {
          await pc.addIceCandidate(new RTCIceCandidate(sig.payload));
        } else if (sig.kind === "hangup") {
          hangup(false);
        }
      }
    }

    async function startRoom(isCaller) {
      const mode = document.getElementById("modeSelect").value;
      let roomId = document.getElementById("roomInput").value.trim();

      if (isCaller) {
        const res = await fetch("/api/rooms", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ room_id: roomId || null, mode })
        });
        const info = await res.json();
        roomId = info.room_id;
        document.getElementById("roomInput").value = roomId;
      } else if (!roomId) {
        setStatus("Enter a Room ID to join.");
        return;
      }

      currentRoom = roomId;
      lastSignalId = 0;
      setStatus(`Room ${currentRoom} (${mode}) — waiting/connecting...`);
      await setupPeer(mode, isCaller);
      clearInterval(pollTimer);
      pollTimer = setInterval(pollSignals, 1000);
    }

    function hangup(notify = true) {
      clearInterval(pollTimer);
      if (notify && currentRoom) {
        sendSignal(currentRoom, "hangup", {});
      }
      if (pc) {
        pc.close();
        pc = null;
      }
      if (localStream) {
        localStream.getTracks().forEach(t => t.stop());
        localStream = null;
      }
      document.getElementById("remoteVideo").srcObject = null;
      setStatus(`Call ended${currentRoom ? " (" + currentRoom + ")" : ""}.`);
      currentRoom = null;
    }

    document.getElementById("createBtn").onclick = () => startRoom(true);
    document.getElementById("joinBtn").onclick = () => startRoom(false);
    document.getElementById("hangupBtn").onclick = () => hangup(true);
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, code, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _coop_handle_feedback(self, method: str) -> bool:
        path = self.path.split("?", 1)[0]
        if path != "/api/feedback":
            return False

        import json, os, sqlite3, urllib.request
        from datetime import datetime, timezone
        from urllib.parse import parse_qs, urlparse

        db_path = Path.home() / "coop/state/feedback.db"
        db_path.parent.mkdir(parents=True, exist_ok=True)

        def _send_json(code: int, payload: dict):
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                kind TEXT NOT NULL,
                contact TEXT,
                room_or_service TEXT,
                competitor_ref TEXT,
                message TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'new'
            )
        """)

        if method == "POST":
            length = int(self.headers.get("Content-Length", "0") or "0")
            body = self.rfile.read(length) if length > 0 else b"{}"
            try:
                data = json.loads(body.decode("utf-8") or "{}")
            except Exception:
                conn.close()
                _send_json(400, {"ok": False, "error": "invalid_json"})
                return True

            kind = (data.get("kind") or "idea").strip().lower()
            if kind not in {"complaint", "idea", "outage"}:
                kind = "idea"
            message = (data.get("message") or "").strip()
            if not message:
                conn.close()
                _send_json(400, {"ok": False, "error": "message is required"})
                return True

            record = {
                "created_at": datetime.now(timezone.utc).isoformat(),
                "kind": kind,
                "contact": (data.get("contact") or "").strip()[:160],
                "room_or_service": (data.get("room_or_service") or "").strip()[:120],
                "competitor_ref": (data.get("competitor_ref") or "").strip()[:120],
                "message": message[:4000],
            }
            cur = conn.execute(
                """
                INSERT INTO feedback (created_at, kind, contact, room_or_service, competitor_ref, message)
                VALUES (:created_at, :kind, :contact, :room_or_service, :competitor_ref, :message)
                """,
                record,
            )
            row_id = cur.lastrowid
            conn.commit()
            conn.close()

            webhook = os.environ.get("COOP_ALERT_WEBHOOK", "").strip()
            if webhook:
                try:
                    req = urllib.request.Request(
                        webhook,
                        data=json.dumps({
                            "text": f"[COOP {kind.upper()}] #{row_id} ({record['room_or_service'] or 'general'}): {record['message']}"
                        }).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    urllib.request.urlopen(req, timeout=5).read()
                except Exception:
                    pass

            _send_json(201, {"ok": True, "id": row_id, "status": "new"})
            return True

        if method == "GET":
            token = os.environ.get("COOP_FEEDBACK_TOKEN", "").strip()
            if token and (self.headers.get("X-Coop-Token") or "").strip() != token:
                conn.close()
                _send_json(401, {"ok": False, "error": "unauthorized"})
                return True

            qs = parse_qs(urlparse(self.path).query)
            status = (qs.get("status") or [""])[0].strip()
            if status:
                rows = conn.execute(
                    "SELECT * FROM feedback WHERE status = ? ORDER BY id DESC LIMIT 100",
                    (status,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM feedback ORDER BY id DESC LIMIT 100"
                ).fetchall()
            conn.close()
            _send_json(200, {"ok": True, "items": [dict(r) for r in rows]})
            return True

        conn.close()
        return False

    def do_GET(self):
        if self._coop_handle_feedback("GET"):
            return
        parsed = urlparse(self.path)
        if parsed.path == "/":
            body = HTML_UI.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/health":
            self._send_json(200, {"ok": True, "service": "coop_free_phone_video", "max_call_seconds": MAX_CALL_SECONDS})
            return

        if parsed.path == "/api/signals":
            qs = dict(part.split("=", 1) for part in parsed.query.split("&") if "=" in part)
            room_id = qs.get("room_id", "")
            after = int(qs.get("after", "0") or "0")
            with get_db() as conn:
                rows = conn.execute(
                    "SELECT id, room_id, sender, kind, payload, created_at FROM call_signals WHERE room_id = ? AND id > ? ORDER BY id ASC",
                    (room_id, after),
                ).fetchall()
            signals = [
                {
                    "id": r["id"],
                    "room_id": r["room_id"],
                    "sender": r["sender"],
                    "kind": r["kind"],
                    "payload": json.loads(r["payload"]),
                    "created_at": r["created_at"],
                }
                for r in rows
            ]
            self._send_json(200, {"signals": signals})
            return

        self._send_json(404, {"error": "not_found"})


    def _send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Coop-Token")

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    def do_POST(self):
        if self._coop_handle_feedback("POST"):
            return
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length) if length > 0 else b"{}"
        data = json.loads(raw.decode("utf-8") or "{}")

        if self.path == "/api/rooms":
            room_id = (data.get("room_id") or "").strip() or uuid.uuid4().hex[:8]
            mode = "video" if data.get("mode") == "video" else "voice"
            now = int(time.time())
            with get_db() as conn:
                conn.execute(
                    "INSERT OR REPLACE INTO call_rooms (room_id, mode, status, created_at, ended_at) VALUES (?, ?, 'active', ?, NULL)",
                    (room_id, mode, now),
                )
            self._send_json(200, {"room_id": room_id, "mode": mode, "status": "active"})
            return

        if self.path == "/api/signal":
            room_id = (data.get("room_id") or "").strip()
            sender = (data.get("sender") or "").strip()
            kind = (data.get("kind") or "").strip()
            payload = data.get("payload")
            if not room_id or not sender or kind not in {"offer", "answer", "ice", "hangup"}:
                self._send_json(400, {"error": "invalid_signal"})
                return
            now = int(time.time())
            with get_db() as conn:
                conn.execute(
                    "INSERT INTO call_signals (room_id, sender, kind, payload, created_at) VALUES (?, ?, ?, ?, ?)",
                    (room_id, sender, kind, json.dumps(payload), now),
                )
            self._send_json(200, {"ok": True})
            return

        self._send_json(404, {"error": "not_found"})

    def log_message(self, fmt, *args):
        return

def main():
    host = os.environ.get("COOP_CALL_HOST", "127.0.0.1")
    port = int(os.environ.get("COOP_CALL_PORT", str(PORT)))
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Serving phone_video on http://{host}:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
