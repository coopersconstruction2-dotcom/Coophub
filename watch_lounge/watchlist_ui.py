from pathlib import Path
import py_compile

UI_BLOCK = """
<div id="myListCard" class="card">
  <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
    <b>My List (Saved for Next Time)</b>
    <span id="myListCount" class="muted">0 saved</span>
  </div>
  <input id="viewerProfile" placeholder="Your name or profile (saved for next time)" style="margin-top:8px">
  <button type="button" onclick="saveViewerProfile()">Remember My Profile</button>
  <button type="button" onclick="toggleMyList()">Save / Remove Current Movie in My List</button>
  <div id="myListShelf" class="shelf"></div>
</div>
"""

JS_BLOCK = """
const VIEWER_STORAGE_KEY = "coop_viewer_key";
const LANG_STORAGE_KEY = "coop_preferred_lang";
let myListIds = new Set();

function getViewerKey() {
  const saved = localStorage.getItem(VIEWER_STORAGE_KEY);
  const el = document.getElementById("viewerProfile");
  const whoEl = document.getElementById("who");
  const val = (el && el.value.trim()) || saved || (whoEl && whoEl.value.trim()) || "Steven Cooper";
  localStorage.setItem(VIEWER_STORAGE_KEY, val);
  if (el && el.value !== val) el.value = val;
  if (whoEl && !whoEl.value.trim()) whoEl.value = val;
  return val;
}

function saveViewerProfile() {
  const v = getViewerKey();
  localStorage.setItem(VIEWER_STORAGE_KEY, v);
  const whoEl = document.getElementById("who");
  if (whoEl) whoEl.value = v;
  loadMyList();
}

async function loadMyList() {
  const viewer = encodeURIComponent(getViewerKey());
  const r = await fetch("/api/watchlist?viewer=" + viewer);
  const d = await r.json();
  const items = d.items || [];
  myListIds = new Set(items.map(x => Number(x.title_id)));
  const cnt = document.getElementById("myListCount");
  if (cnt) cnt.textContent = items.length + " saved";
  const boxEl = document.getElementById("myListShelf");
  if (!boxEl) return;
  if (!items.length) {
    boxEl.innerHTML = "<div class='muted'>No saved movies yet. Pick any movie and save it for next time.</div>";
    return;
  }
  boxEl.innerHTML = items.map(it => {
    const idx = T.findIndex(m => Number(m.id) === Number(it.title_id));
    const clickAttr = idx >= 0 ? `onclick="pick(T[${idx}])"` : "";
    return `<div class="tile" ${clickAttr}><b>${esc(it.title)}</b><div class="muted">${esc(it.category || "Movie")} • ${esc(it.duration_label || "")}</div></div>`;
  }).join("");
}

async function toggleMyList() {
  if (!cur || cur.id === undefined) return;
  const viewer = getViewerKey();
  const idNum = Number(cur.id);
  const action = myListIds.has(idNum) ? "remove" : "save";
  await fetch("/api/watchlist", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      viewer_key: viewer,
      title_id: idNum,
      action: action,
      list_status: "saved",
      preferred_lang: lang
    })
  });
  await loadMyList();
}

window.addEventListener("DOMContentLoaded", () => {
  const savedLang = localStorage.getItem(LANG_STORAGE_KEY);
  if (savedLang && typeof setLang === "function") {
    setLang(savedLang);
  }
  const origSetLang = window.setLang;
  if (typeof origSetLang === "function") {
    window.setLang = function(c) {
      localStorage.setItem(LANG_STORAGE_KEY, c);
      return origSetLang(c);
    };
  }
  getViewerKey();
  loadMyList();
});
"""

def apply_ui():
    p = Path("app.py")
    src = p.read_text(encoding="utf-8")
    if "myListCard" not in src and '<div id="shelf" class="shelf"></div></div>' in src:
        src = src.replace('<div id="shelf" class="shelf"></div></div>', '<div id="shelf" class="shelf"></div></div>\n' + UI_BLOCK, 1)
    if "loadMyList()" not in src and "const esc=" in src:
        src = src.replace("const esc=", JS_BLOCK + "\nconst esc=", 1)
    p.write_text(src, encoding="utf-8")
    py_compile.compile("app.py", doraise=True)
    print("Patched and syntax-checked app.py successfully.")

if __name__ == "__main__":
    apply_ui()
