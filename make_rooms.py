from pathlib import Path

out_file = Path.home() / "coop" / "out" / "index.html"
html = out_file.read_text(encoding="utf-8", errors="replace")

for start_tag, end_tag in [
    ('<style id="coop-unified-theme">', "</script>"),
    ('<section id="coop-game-split"', "</script>"),
]:
    while start_tag in html and end_tag in html:
        s_idx = html.find(start_tag)
        e_idx = html.find(end_tag, s_idx)
        html = html[:s_idx] + html[e_idx + len(end_tag):]

css_path = Path.home() / "coop" / "arena_css.txt"
css = css_path.read_text(encoding="utf-8") if css_path.exists() else ""

q = chr(39)
h = chr(35)
qm = chr(63)

rooms_section = (
    '<section id="coop-game-split"><div class="coop-arena-header"><div>'
    '<h2 class="coop-arena-title">Coop Game Arenas: Direct Room Invites</h2>'
    '<p class="coop-arena-sub">Unified cards, smooth transitions, and direct room links.</p></div>'
    '<div class="coop-btn-group">'
    f'<button type="button" class="coop-btn" onclick="setArenaView({q}all{q})">Both Arenas</button>'
    f'<button type="button" class="coop-btn coop-btn-play" onclick="setArenaView({q}play{q})">Play Games</button>'
    f'<button type="button" class="coop-btn coop-btn-cash" onclick="setArenaView({q}cash{q})">Cash Game Arena</button>'
    '</div></div><div id="arena-grid"><div id="play-game-arena" class="coop-arena-panel">'
    '<span class="coop-badge">FREE PLAY</span><h3 style="margin:0">Play Games &amp; Word Stage</h3>'
    f'<div id="room-word-stage" class="coop-room-card" onclick="selectArenaRoom({q}Play Zone{q},{q}Word and Animation Stage{q},{q}Free-play word and voice stage.{q},{q}word-stage{q})">'
    f'<div class="coop-room-head"><strong>Word &amp; Animation Stage</strong><button type="button" class="coop-invite-chip" onclick="event.stopPropagation();copyRoomInvite({q}word-stage{q})">Copy Invite</button></div>'
    '<p class="coop-room-copy">Animate words and test prompts.</p></div>'
    f'<div id="room-domain-explorer" class="coop-room-card" onclick="selectArenaRoom({q}Play Zone{q},{q}Domain and Spec Explorer{q},{q}Browse domains and project cards.{q},{q}domain-explorer{q})">'
    f'<div class="coop-room-head"><strong>Domain &amp; Spec Explorer</strong><button type="button" class="coop-invite-chip" onclick="event.stopPropagation();copyRoomInvite({q}domain-explorer{q})">Copy Invite</button></div>'
    '<p class="coop-room-copy">Open briefs and specs with one tap.</p></div></div>'
    '<div id="cash-game-arena" class="coop-arena-panel">'
    '<span class="coop-badge">CASH GAME ARENA</span><h3 style="margin:0">Cash Game Rooms</h3>'
    f'<div id="room-cash-showdown" class="coop-room-card" onclick="selectArenaRoom({q}Cash Game Arena{q},{q}Featured Cash Room 1{q},{q}Clear rules and direct settlement via Cash App, PayPal, or eCheck.{q},{q}cash-showdown{q})">'
    f'<div class="coop-room-head"><strong>Featured Room 1: Cash Showdown</strong><button type="button" class="coop-invite-chip" onclick="event.stopPropagation();copyRoomInvite({q}cash-showdown{q})">Copy Invite</button></div>'
    '<p class="coop-room-copy">Structured rules and direct payout rails.</p></div>'
    f'<div id="room-quick-match" class="coop-room-card" onclick="selectArenaRoom({q}Cash Game Arena{q},{q}Featured Room 2{q},{q}Fast-paced room layout and direct settlement via Cash App, PayPal, or eCheck.{q},{q}quick-match{q})">'
    f'<div class="coop-room-head"><strong>Featured Room 2: Quick-Match Table</strong><button type="button" class="coop-invite-chip" onclick="event.stopPropagation();copyRoomInvite({q}quick-match{q})">Copy Invite</button></div>'
    '<p class="coop-room-copy">Transparent terms and direct rails.</p></div>'
    '<div id="arena-active-banner">Active Selection: <strong>Both Arenas</strong></div>'
    '<div class="coop-note-box">Follow local/state rules and platform terms; only verified cleared funds count as real payouts.</div>'
    "</div></div></section>"
)
controls_js = (
    '<script id="coop-arena-controls">'
    'const COOP_ROOMS={"word-stage":{zone:"Play Zone",room:"Word & Animation Stage",detail:"Free-play word and voice stage.",elId:"room-word-stage",arena:"play"},'
    '"domain-explorer":{zone:"Play Zone",room:"Domain & Spec Explorer",detail:"Browse domains and project cards.",elId:"room-domain-explorer",arena:"play"},'
    '"cash-showdown":{zone:"Cash Game Arena",room:"Featured Cash Room 1",detail:"Clear rules and direct settlement via Cash App, PayPal, or eCheck.",elId:"room-cash-showdown",arena:"cash"},'
    '"quick-match":{zone:"Cash Game Arena",room:"Featured Room 2",detail:"Fast-paced room layout and direct settlement via Cash App, PayPal, or eCheck.",elId:"room-quick-match",arena:"cash"}};'
    f"function getRoomInviteUrl(s){{const b=window.location.href.split({q}{h}{q})[0].split({q}{qm}{q})[0];return b+{q}{qm}room={q}+encodeURIComponent(s)+{q}{h}coop-game-split{q}}}"
    f"function copyRoomInvite(s){{const u=getRoomInviteUrl(s),m=COOP_ROOMS[s],b=document.getElementById({q}arena-active-banner{q});if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(u).catch(function(){{}});if(b)b.innerHTML={q}Invite Link (<strong>{q}+(m?m.room:s)+{q}</strong>): <code>{q}+u+{q}</code>{q}}}"
    f"function selectArenaRoom(z,r,d,s){{document.querySelectorAll({q}.coop-room-card{q}).forEach(function(c){{c.classList.remove({q}is-selected{q})}});if(s&&COOP_ROOMS[s]){{const e=document.getElementById(COOP_ROOMS[s].elId);if(e)e.classList.add({q}is-selected{q})}}const u=s?getRoomInviteUrl(s):{q}{q},b=document.getElementById({q}arena-active-banner{q});if(b)b.innerHTML={q}Active: <strong>{q}+z+{q} — {q}+r+{q}</strong>: {q}+d+(u?{q}<br><small>Invite: <code>{q}+u+{q}</code></small>{q}:{q}{q})}}"
    f"function setArenaView(m){{const p=document.getElementById({q}play-game-arena{q}),c=document.getElementById({q}cash-game-arena{q}),b=document.getElementById({q}arena-active-banner{q});if(!p||!c)return;p.style.display=(m==={q}cash{q})?{q}none{q}:{q}flex{q};c.style.display=(m==={q}play{q})?{q}none{q}:{q}flex{q};if(b)b.innerHTML={q}Active Arena: <strong>{q}+(m==={q}play{q}?{q}Play Games Zone{q}:m==={q}cash{q}?{q}Cash Game Arena{q}:{q}Both Arenas{q})+{q}</strong>{q}}}"
    f"(function(){{const qy=new URLSearchParams(window.location.search),a=(qy.get({q}arena{q})||{q}{q}).toLowerCase(),r=(qy.get({q}room{q})||{q}{q}).toLowerCase();if([{q}play{q},{q}cash{q},{q}all{q}].includes(a))setArenaView(a);if(r&&COOP_ROOMS[r]){{setArenaView(COOP_ROOMS[r].arena);selectArenaRoom(COOP_ROOMS[r].zone,COOP_ROOMS[r].room,COOP_ROOMS[r].detail,r)}}}})();</script>"
)

bundle = css + rooms_section + controls_js
updated = html.replace("</body>", bundle + "</body>", 1) if "</body>" in html else html + bundle
out_file.write_text(updated, encoding="utf-8")
print("READY_ROOMS:", out_file, "bytes =", len(updated))
