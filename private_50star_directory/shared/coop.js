
document.querySelectorAll("[data-theme-toggle]").forEach(button => {
  button.addEventListener("click", () => {
    document.body.classList.toggle("high-contrast");
  });
});

/* COOP ROTATION ENGINE
   Owner-controlled, consent-gated, safe standby.
   No promotional content is enabled by default.
*/
(() => {
  "use strict";

  const VERSION = "1.0.0";
  const MARKER = "COOP_ROTATION_ENGINE";
  if (window[MARKER]) return;

  const STORAGE = {
    consent: "coop_promo_consent",
    optedOut: "coop_promo_opt_out",
    lastShown: "coop_promo_last_shown",
    dismissed: "coop_promo_dismissed",
    lastId: "coop_promo_last_id"
  };

  const INTERVAL = 30 * 60 * 1000;

  // Intentionally empty until offers and destinations are verified.
  const promotions = [
  {
    id: "promo-001",
    title: "Verified Offer Title",
    message: "Clear offer details and terms.",
    verified: true,
  },
];

  const safeGet = key => {
    try { return localStorage.getItem(key); }
    catch (_) { return null; }
  };

  const safeSet = (key, value) => {
    try { localStorage.setItem(key, value); return true; }
    catch (_) { return false; }
  };

  const eligible = () => {
    return safeGet(STORAGE.consent) === "yes" &&
      safeGet(STORAGE.optedOut) !== "yes";
  };

  const nextPromotion = () => {
    const available = promotions.filter(p =>
      p && typeof p.id === "string" &&
      typeof p.title === "string" &&
      typeof p.message === "string" &&
      p.verified === true
    );

    if (!available.length) return null;

    const previous = safeGet(STORAGE.lastId);
    return available.find(p => p.id !== previous) || available[0];
  };

  const render = promotion => {
    if (!promotion || !eligible()) return;

    const existing = document.getElementById("coop-rotation-popup");
    if (existing) existing.remove();

    const panel = document.createElement("aside");
    panel.id = "coop-rotation-popup";
    panel.setAttribute("role", "dialog");
    panel.setAttribute("aria-label", "Coop promotion");
    panel.style.cssText =
      "position:fixed;z-index:2147483000;right:16px;bottom:16px;" +
      "max-width:360px;background:#172438;color:#fff;padding:20px;" +
      "border:1px solid #91caff;border-radius:14px;" +
      "box-shadow:0 8px 32px #0008;font:16px/1.5 sans-serif";

    const title = document.createElement("h2");
    title.textContent = promotion.title;

    const message = document.createElement("p");
    message.textContent = promotion.message;

    const close = document.createElement("button");
    close.type = "button";
    close.textContent = "Close";
    close.addEventListener("click", () => panel.remove());

    const optOut = document.createElement("button");
    optOut.type = "button";
    optOut.textContent = "Stop promotional popups";
    optOut.style.marginLeft = "8px";
    optOut.addEventListener("click", () => {
      safeSet(STORAGE.optedOut, "yes");
      panel.remove();
    });

    panel.append(title, message, close, optOut);
    document.body.appendChild(panel);

    safeSet(STORAGE.lastShown, String(Date.now()));
    safeSet(STORAGE.lastId, promotion.id);
  };

  const run = () => {
    if (!eligible()) return;

    const last = Number(safeGet(STORAGE.lastShown) || 0);
    if (Date.now() - last < INTERVAL) return;

    const promotion = nextPromotion();
    if (promotion) render(promotion);
  };

  window.addEventListener("storage", event => {
    if (event.key === STORAGE.optedOut &&
        event.newValue === "yes") {
      document.getElementById("coop-rotation-popup")?.remove();
    }
  });

  window[MARKER] = {
    version: VERSION,
    grantConsent() {
      safeSet(STORAGE.consent, "yes");
      run();
    },
    withdrawConsent() {
      safeSet(STORAGE.consent, "no");
      document.getElementById("coop-rotation-popup")?.remove();
    },
    optOut() {
      safeSet(STORAGE.optedOut, "yes");
      document.getElementById("coop-rotation-popup")?.remove();
    },
    status() {
      return {
        version: VERSION,
        consent: safeGet(STORAGE.consent),
        optedOut: safeGet(STORAGE.optedOut),
        activePromotions: promotions.length
      };
    }
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", run, {once:true});
  } else {
    run();
  }

  window.addEventListener("focus", run);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) run();
  });

  window.setInterval(run, INTERVAL);
})();



/* COOP VISITOR CONSENT AND PREFERENCES v1 */
(function () {
  "use strict";

  const CONSENT_KEY = "coop_promo_consent";
  const OPT_OUT_KEY = "coop_promo_opt_out";
  const PANEL_ID = "coop-promo-preferences-panel";
  const OPEN_ID = "coop-promo-preferences-open";

  function storageGet(key) {
    try { return localStorage.getItem(key); }
    catch (_) { return null; }
  }

  function storageSet(key, value) {
    try {
      localStorage.setItem(key, value);
      return true;
    } catch (_) {
      return false;
    }
  }

  function initialize() {
    if (!document.body) return;
    if (document.getElementById(PANEL_ID)) return;

    const style = document.createElement("style");
    style.textContent = `
      #${PANEL_ID} {
        position: fixed; z-index: 2147483000;
        left: 16px; right: 16px; bottom: 16px;
        max-width: 520px; margin: auto;
        padding: 18px; border: 1px solid #777;
        border-radius: 12px; background: #fff;
        color: #171717; box-shadow: 0 4px 24px #0004;
        font: 16px/1.45 system-ui, sans-serif;
      }
      #${PANEL_ID} button, #${OPEN_ID} {
        padding: 10px 14px; margin: 6px 6px 0 0;
        border: 1px solid #555; border-radius: 8px;
        background: #f4f4f4; color: #171717;
        font: inherit; cursor: pointer;
      }
      #${OPEN_ID} {
        position: fixed; z-index: 2147482999;
        right: 12px; bottom: 12px;
        background: #fff; box-shadow: 0 2px 10px #0003;
      }
      #${PANEL_ID}[hidden] { display: none; }
    `;
    document.head.appendChild(style);

    const launcher = document.createElement("button");
    launcher.id = OPEN_ID;
    launcher.type = "button";
    launcher.textContent = "Promotion preferences";
    launcher.setAttribute("aria-controls", PANEL_ID);
    launcher.setAttribute("aria-expanded", "false");

    const panel = document.createElement("section");
    panel.id = PANEL_ID;
    panel.hidden = true;
    panel.setAttribute("role", "dialog");
    panel.setAttribute("aria-label", "Promotional preferences");
    panel.innerHTML = `
      <strong>Promotional preferences</strong>
      <p>
        Choose whether Coop may show you promotional messages
        on this website. Your choice can be changed later
        using Promotion preferences.
      </p>
      <button type="button" data-coop-choice="yes">Allow promotions</button>
      <button type="button" data-coop-choice="no">No thanks</button>
      <button type="button" data-coop-choice="close">Close</button>
      <p id="coop-promo-preference-status" aria-live="polite"></p>
    `;

    function showPanel() {
      panel.hidden = false;
      launcher.setAttribute("aria-expanded", "true");
    }

    function hidePanel() {
      panel.hidden = true;
      launcher.setAttribute("aria-expanded", "false");
    }

    launcher.addEventListener("click", showPanel);

    panel.addEventListener("click", function (event) {
      const choice = event.target &&
        event.target.getAttribute("data-coop-choice");
      if (!choice) return;

      const status = panel.querySelector(
        "#coop-promo-preference-status"
      );

      if (choice === "close") {
        hidePanel();
        return;
      }

      if (choice === "yes") {
        if (!storageSet(CONSENT_KEY, "yes")) {
          status.textContent =
            "Your choice could not be saved by this browser.";
          return;
        }
        try { localStorage.removeItem(OPT_OUT_KEY); } catch (_) {}
        status.textContent = "Promotions allowed on this website.";
        hidePanel();
        return;
      }

      if (choice === "no") {
        if (!storageSet(CONSENT_KEY, "no")) {
          status.textContent =
            "Your choice could not be saved by this browser.";
          return;
        }
        status.textContent = "Promotions declined.";
        hidePanel();
      }
    });

    document.body.appendChild(launcher);
    document.body.appendChild(panel);

    if (storageGet(CONSENT_KEY) === null) {
      showPanel();
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initialize, {
      once: true
    });
  } else {
    initialize();
  }
})();
