/* Passive DOM observer for Vieclamtot: syncs unmasked phone AFTER user clicks "Hiện số". */
(() => {
  if (window.__JH_VLT_PHONE_SYNC_INIT__) return;
  window.__JH_VLT_PHONE_SYNC_INIT__ = true;

  const LIST_ID_MATCH = window.location.pathname.match(/\/(\d{6,})\.htm/i);
  const LIST_ID = LIST_ID_MATCH ? LIST_ID_MATCH[1] : "";
  const CANONICAL_URL = window.location.href.split("#")[0].split("?")[0];
  const SENT_KEYS = new Set();
  let debounceTimer = null;
  let pillHidden = false;

  function normalizeVnMobile(raw) {
    const s = String(raw || "").trim();
    if (!s || s.includes("*")) return "";
    const digits = s.replace(/\D/g, "");
    const normalized = digits.startsWith("84") && digits.length === 11
      ? "0" + digits.slice(2)
      : digits;
    if (!/^0(?:3[2-9]|5[25689]|7[06-9]|8[1-9]|9[0-9])\d{7}$/.test(normalized)) {
      return "";
    }
    if (normalized === "19003003") return "";
    return normalized;
  }

  function extractFromText(txt) {
    if (!txt) return "";
    const matches = String(txt).match(/(?:\+?84|0)[0-9\s.\-_]{8,14}/g) || [];
    for (const m of matches) {
      if (m.includes("*")) continue;
      const clean = normalizeVnMobile(m);
      if (clean) return clean;
    }
    return "";
  }

  function findRevealedPhoneInDom() {
    // 1. Direct tel: links created after revealing phone
    const telLinks = document.querySelectorAll('a[href^="tel:"]');
    for (const a of telLinks) {
      const p = normalizeVnMobile((a.getAttribute("href") || "").replace(/^tel:/i, ""));
      if (p) return p;
      const p2 = extractFromText(a.textContent || "");
      if (p2) return p2;
    }

    // 2. Vieclamtot phone-reveal containers & action buttons
    const selectors = [
      '[class*="InlineShowPhoneButton"]',
      '[class*="ShowPhone"]',
      'button[class*="biyh"]',
      'button[data-clad="Button"]'
    ];
    for (const sel of selectors) {
      const nodes = document.querySelectorAll(sel);
      for (const el of nodes) {
        const text = (el.innerText || el.textContent || "").trim();
        if (!text || text.includes("*")) continue;
        // Guard against unrelated generic buttons
        const cls = String(el.className || "");
        const looksLikePhoneContainer =
          /ShowPhone|InlineShowPhone|biyh|lzjjr6k/i.test(cls) ||
          /SĐT|Liên hệ|Hiện số|Gọi|0\d{2}/i.test(text);
        if (!looksLikePhoneContainer) continue;
        const p = extractFromText(text);
        if (p) return p;
      }
    }
    return "";
  }

  function ensurePill() {
    if (pillHidden) return null;
    let pill = document.getElementById("jh-vlt-sync-pill");
    if (pill) return pill;
    pill = document.createElement("div");
    pill.id = "jh-vlt-sync-pill";
    Object.assign(pill.style, {
      position: "fixed",
      right: "16px",
      bottom: "16px",
      zIndex: "2147483000",
      background: "#0f172a",
      color: "#f8fafc",
      padding: "10px 14px",
      borderRadius: "12px",
      boxShadow: "0 10px 28px rgba(15, 23, 42, 0.28)",
      fontFamily: "system-ui, -apple-system, Segoe UI, sans-serif",
      fontSize: "12.5px",
      display: "flex",
      alignItems: "center",
      gap: "10px",
      maxWidth: "420px",
      border: "1px solid rgba(148, 163, 184, 0.35)"
    });
    pill.innerHTML = `
      <span id="jh-vlt-sync-msg" style="line-height:1.35;">Job Hub Sync: Bấm <b>Hiện số</b> trên trang → tự lưu về Tab Zalo/SĐT</span>
      <button id="jh-vlt-sync-now" type="button" style="background:#0068ff;color:#fff;border:none;border-radius:7px;padding:5px 9px;font-weight:700;cursor:pointer;white-space:nowrap;">Quét &amp; Lưu SĐT</button>
      <button id="jh-vlt-sync-close" type="button" aria-label="Đóng" style="background:transparent;color:#cbd5e1;border:none;font-size:16px;line-height:1;cursor:pointer;padding:2px 4px;">×</button>
    `;
    document.body.appendChild(pill);

    pill.querySelector("#jh-vlt-sync-now")?.addEventListener("click", () => checkAndSync(true));
    pill.querySelector("#jh-vlt-sync-close")?.addEventListener("click", () => {
      pillHidden = true;
      pill.remove();
    });
    return pill;
  }

  function updatePill(text, tone = "info") {
    const pill = ensurePill();
    if (!pill) return;
    const msgEl = pill.querySelector("#jh-vlt-sync-msg");
    if (msgEl) msgEl.textContent = text;
    if (tone === "ok") {
      pill.style.background = "#065f46";
      pill.style.borderColor = "#34d399";
    } else if (tone === "warn") {
      pill.style.background = "#991b1b";
      pill.style.borderColor = "#fca5a5";
    } else {
      pill.style.background = "#0f172a";
      pill.style.borderColor = "rgba(148, 163, 184, 0.35)";
    }
  }

  function checkAndSync(manual = false) {
    const phone = findRevealedPhoneInDom();
    if (!phone) {
      if (manual) {
        updatePill("Chưa thấy SĐT hiện đầy đủ. Bạn hãy bấm nút 'Nhấn để hiện số' trước nhé!", "warn");
      }
      return;
    }
    const dedupeKey = `${LIST_ID || CANONICAL_URL}:${phone}`;
    if (!manual && SENT_KEYS.has(dedupeKey)) return;

    const titleEl = document.querySelector("h1");
    const jobTitle = (titleEl ? titleEl.textContent : document.title || "").trim().slice(0, 120);
    const payload = {
      phone,
      job_id: LIST_ID ? `vlt_${LIST_ID}` : "",
      list_id: LIST_ID,
      apply_url: CANONICAL_URL,
      source: "chrome_ext",
      title: jobTitle
    };

    chrome.runtime.sendMessage({ type: "SAVE_VLT_PHONE", payload }, (res) => {
      if (chrome.runtime.lastError) {
        updatePill("Lỗi extension: " + chrome.runtime.lastError.message, "warn");
        return;
      }
      if (res && res.ok) {
        SENT_KEYS.add(dedupeKey);
        const zCnt = res.data?.counts?.zalo_phone ?? "";
        updatePill(`✓ Đã lưu ${phone} vào Job Hub (Tab Có Zalo/SĐT: ${zCnt})`, "ok");
      } else {
        updatePill("Chưa lưu được: " + ((res && res.error) || "Hãy mở server Job Hub 8787"), "warn");
      }
    });
  }

  function scheduleCheck() {
    if (debounceTimer) clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => checkAndSync(false), 350);
  }

  ensurePill();
  scheduleCheck();

  const observer = new MutationObserver(() => scheduleCheck());
  observer.observe(document.body, {
    childList: true,
    subtree: true,
    characterData: true
  });

  document.addEventListener("click", (e) => {
    const t = e.target;
    if (!t || !t.closest) return;
    if (t.closest('#jh-vlt-sync-pill')) return;
    const btn = t.closest('button, a, [role="button"]');
    if (btn && /Hiện số|SĐT|InlineShowPhone|biyh/i.test((btn.textContent || "") + " " + (btn.className || ""))) {
      setTimeout(() => checkAndSync(false), 600);
      setTimeout(() => checkAndSync(false), 1500);
    }
  }, true);
})();
