import app as lounge_app

@lounge_app.app.route("/subtitles/sample-en.vtt")
def _sample_vtt():
    vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:05.000\nCoop Watch Lounge captions active.\n\n00:00:05.500 --> 00:00:10.000\nLive room chat and watch lounge ready.\n"
    return vtt, 200, {"Content-Type": "text/vtt; charset=utf-8"}

@lounge_app.app.route("/chat")
def _chat_screen():
    html = """<!doctype html><html><head><meta charset=utf-8><meta name=viewport content=width=device-width,initial-scale=1><title>Coop Live Chat</title><style>body{font-family:system-ui;background:#0b1020;color:#fff;margin:0;padding:16px}select,input,button{padding:9px;border-radius:8px;border:1px solid #2b385c;background:#141d38;color:#fff}button{background:#2563eb;border:none;font-weight:600}#feed{background:#111930;border:1px solid #233052;border-radius:10px;padding:12px;height:52vh;overflow:auto;margin:12px 0}.msg{padding:8px 0;border-bottom:1px solid #1d2947}.meta{font-size:12px;color:#9fb0d9}</style></head><body><h2>Coop Live Chat Screen</h2><div><select id=room onchange=loadM()><option value=global-lounge>global-lounge</option><option value=CoopVideo-834973>CoopVideo-834973</option><option value=studio-sessions>studio-sessions</option></select> <input id=sender value="Steven Cooper" size=16> <a href=/ style=color:#93c5fd;margin-left:8px>Watch Lounge</a></div><div id=feed></div><form onsubmit=sendM(event) style=display:flex;gap:8px><input id=txt placeholder="Message the room..." style=flex:1 required><button type=submit>Send</button></form><script>const rEl=document.getElementById("room"),fEl=document.getElementById("feed");async function loadM(){const res=await fetch("/api/messages?room="+encodeURIComponent(rEl.value));const d=await res.json();const arr=Array.isArray(d)?d:(d.messages||[]);fEl.innerHTML=arr.map(m=>`<div class=msg><div class=meta>${m.sender||m.author||"Guest"} • ${m.room||m.room_key||rEl.value}</div><div>${m.body||m.message||""}</div></div>`).join("")||"<div class=meta>No messages yet.</div>";fEl.scrollTop=fEl.scrollHeight;}async function sendM(e){e.preventDefault();const tEl=document.getElementById("txt"),s=document.getElementById("sender").value.trim()||"Steven Cooper",b=tEl.value.trim();if(!b)return;await fetch("/api/messages",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({room:rEl.value,room_key:rEl.value,sender:s,author:s,body:b,message:b})});tEl.value="";loadM();}loadM();setInterval(loadM,3000);</script></body></html>"""
    return html, 200, {"Content-Type": "text/html; charset=utf-8"}

if __name__ == "__main__":
    lounge_app.init_db()
    lounge_app.app.run(host="127.0.0.1", port=8772)
