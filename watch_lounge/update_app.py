from pathlib import Path

p = Path("app.py")
text = p.read_text(encoding="utf-8")

marker = '@app.route("/subtitles/sample-en.vtt")'
if marker in text:
    text = text.split(marker, 1)[0].rstrip()

addition = '''

@app.route("/subtitles/sample-en.vtt")
def sample_vtt():
    vtt = "WEBVTT\\n\\n00:00:01.000 --> 00:00:05.000\\nCoop Watch Lounge captions active.\\n\\n00:00:05.500 --> 00:00:10.000\\nSwitch rooms or titles anytime in the Live Chat screen.\\n"
    return vtt, 200, {"Content-Type": "text/vtt; charset=utf-8"}

@app.route("/chat")
def live_chat_screen():
    html_page = """<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Coop Live Chat Screen</title>
  <style>
    body{font-family:system-ui,sans-serif;background:#0b1020;color:#f3f6ff;margin:0;padding:16px}
    .bar{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}
    select,input,button{padding:10px;border-radius:8px;border:1px solid #2b385c;background:#141d38;color:#fff}
    button{background:#2563eb;border:none;font-weight:600;cursor:pointer}
    #feed{background:#111930;border:1px solid #233052;border-radius:10px;padding:12px;height:55vh;overflow:auto;margin-bottom:12px}
    .msg{padding:8px 0;border-bottom:1px solid #1d2947}
    .meta{font-size:12px;color:#9fb0d9}
    .row{display:flex;gap:8px}
    #msgInput{flex:1}
  </style>
</head>
<body>
  <h2>Live Chat Screen</h2>
  <div class="bar">
    <select id="roomSelect" onchange="loadMsgs()">
      <option value="global-lounge">global-lounge</option>
      <option value="CoopVideo-834973">CoopVideo-834973</option>
      <option value="studio-sessions">studio-sessions</option>
      <option value="title-1">title-1</option>
    </select>
    <input id="senderInput" value="Steven Cooper" size="16">
    <a href="/" style="color:#93c5fd;align-self:center;margin-left:auto">Back to Lounge</a>
  </div>
  <div id="feed"></div>
  <form class="row" onsubmit="sendMsg(event)">
    <input id="msgInput" placeholder="Type a live room message..." required>
    <button type="submit">Send</button>
  </form>
  <script>
    const roomEl = document.getElementById("roomSelect");
    const feedEl = document.getElementById("feed");
    async function loadMsgs(){
      const r = encodeURIComponent(roomEl.value);
      const res = await fetch("/api/messages?room=" + r);
      const data = await res.json();
      const list = Array.isArray(data) ? data : (data.messages || []);
      feedEl.innerHTML = list.map(m =>
        `<div class="msg"><div class="meta">${m.sender || m.author || "Guest"} • ${m.room || m.room_key || roomEl.value}</div><div>${m.body || m.message || ""}</div></div>`
      ).join("") || "<div class='meta'>No messages in this room yet.</div>";
      feedEl.scrollTop = feedEl.scrollHeight;
    }
    async function sendMsg(e){
      e.preventDefault();
      const inp = document.getElementById("msgInput");
      const sender = document.getElementById("senderInput").value.trim() || "Steven Cooper";
      const body = inp.value.trim();
      if(!body) return;
      await fetch("/api/messages", {
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({room: roomEl.value, room_key: roomEl.value, sender, author: sender, body, message: body})
      });
      inp.value = "";
      loadMsgs();
    }
    loadMsgs();
    setInterval(loadMsgs, 3000);
  </script>
</body>
</html>"""
    return html_page, 200, {"Content-Type": "text/html; charset=utf-8"}

if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=8770)
'''

p.write_text(text + addition, encoding="utf-8")
print("UPDATED_APP_PY_OK")
