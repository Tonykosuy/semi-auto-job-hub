/* ============================================================================
   SEMI-AUTO JOB HUB V3 — ANALYTICS & REPLIES DASHBOARD (PEARL-SLATE SAAS)
   5 High-Contrast Light Charts • 4-Bucket Reply Classifier • Multi-Account • CSV
   ============================================================================ */

let ANALYTICS_DATA = {
  ok: true,
  synced_at: "",
  sender_email: "tonyphucnguyen.work@gmail.com",
  synced_accounts: [],
  stats: {},
  replies: [],
  sent_items: [],
  categories_meta: {},
  jobs_summary: {},
  accounts: {}
};

let ACTIVE_BUCKET = "all";
let ACTIVE_ACCOUNT_FILTER = "all";
let SENT_PAGE = 1;
const SENT_PAGE_SIZE = 25;
const VI_TRANSLATION_CACHE = {};

function getApiBase() {
  if (window.location.origin && window.location.origin.startsWith("http")) {
    return window.location.origin;
  }
  return "http://127.0.0.1:8787";
}

function esc(str) {
  return String(str == null ? "" : str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function toastMsg(msg) {
  const el = document.getElementById("toast");
  if (!el) return;
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(window.__REP_TOAST__);
  window.__REP_TOAST__ = setTimeout(() => el.classList.remove("show"), 3200);
}

function getBucket(r) {
  const rt = r.reply_type || "auto_reply";
  if (["offer", "interview", "human_reply"].includes(rt)) return "human";
  if (rt === "rejected") return "rejected";
  if (rt === "bounced") return "bounced";
  return "auto_reply";
}

function getFilteredReplies() {
  const q = (document.getElementById("analytics-reply-search")?.value || "").trim().toLowerCase();
  return (ANALYTICS_DATA.replies || []).filter(r => {
    const b = getBucket(r);
    if (ACTIVE_BUCKET !== "all" && b !== ACTIVE_BUCKET) return false;
    if (ACTIVE_ACCOUNT_FILTER !== "all" && (r.account_email || "") !== ACTIVE_ACCOUNT_FILTER) return false;
    if (q) {
      const hay = `${r.company || ""} ${r.job_title || ""} ${r.from_name || ""} ${r.from_email || ""} ${r.failed_email || ""} ${r.subject || ""} ${r.snippet || ""} ${r.classification_reason || ""}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

function setAnalyticsReplyFilter(bucket) {
  ACTIVE_BUCKET = bucket || "all";
  document.querySelectorAll("#analytics-reply-pills .reply-pill").forEach(btn => {
    btn.classList.toggle("active", btn.dataset.rf === ACTIVE_BUCKET);
  });
  renderRepliesList();
}

async function loadAnalytics(interactive = false) {
  const btn = document.getElementById("btn-sync-gmail");
  try {
    const resp = await fetch(`${getApiBase()}/api/gmail-status`);
    const data = await resp.json();
    if (data && data.ok) {
      ANALYTICS_DATA = data;
      renderDashboard();
      if (interactive) toastMsg("Đã tải dữ liệu phản hồi mới nhất.");
    }
  } catch (err) {
    if (interactive) toastMsg("Không kết nối được server local.");
  } finally {
    if (btn) btn.disabled = false;
  }
}

async function syncAllGmailNow() {
  const btn = document.getElementById("btn-sync-gmail");
  if (btn) { btn.disabled = true; btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Đang đồng bộ...`; }
  try {
    const resp = await fetch(`${getApiBase()}/api/gmail-sync`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sync_all_accounts: true })
    });
    const data = await resp.json();
    if (data && data.ok) {
      ANALYTICS_DATA = data;
      renderDashboard();
      toastMsg(`Đồng bộ xong ${(data.synced_accounts || []).length} Gmail (${(data.replies || []).length} thư)!`);
    } else {
      toastMsg("Lỗi đồng bộ: " + (data.error || "Unknown"));
    }
  } catch (err) {
    toastMsg("Lỗi kết nối IMAP: " + err.message);
  } finally {
    if (btn) { btn.disabled = false; btn.innerHTML = `<i class="fa-solid fa-rotate"></i> Đồng bộ Tất cả Gmail`; }
  }
}

function renderDashboard() {
  const replies = ANALYTICS_DATA.replies || [];
  const stats = ANALYTICS_DATA.stats || {};
  const scReplies = ACTIVE_ACCOUNT_FILTER === "all"
    ? replies
    : replies.filter(r => (r.account_email || "") === ACTIVE_ACCOUNT_FILTER);

  const cntHuman = scReplies.filter(r => getBucket(r) === "human").length;
  const cntAuto = scReplies.filter(r => getBucket(r) === "auto_reply").length;
  const cntRej = scReplies.filter(r => getBucket(r) === "rejected").length;
  const cntBnc = scReplies.filter(r => getBucket(r) === "bounced").length;

  const setTxt = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = String(v); };
  setTxt("kpi-total-sent", stats.sent_gmail_total || stats.sent_history_count || (ANALYTICS_DATA.sent_items || []).length || 0);
  setTxt("kpi-human-reply", cntHuman);
  setTxt("kpi-auto-reply", cntAuto);
  setTxt("kpi-rejected", cntRej);
  setTxt("kpi-bounced", cntBnc);

  setTxt("ap-all", scReplies.length);
  setTxt("ap-human", cntHuman);
  setTxt("ap-auto", cntAuto);
  setTxt("ap-rejected", cntRej);
  setTxt("ap-bounced", cntBnc);

  const syncLine = document.getElementById("sync-meta-line");
  if (syncLine) {
    const accts = (ANALYTICS_DATA.synced_accounts || [ANALYTICS_DATA.sender_email]).filter(Boolean);
    syncLine.textContent = `Tài khoản: ${accts.join(", ")} • Đồng bộ lúc: ${ANALYTICS_DATA.synced_at || "Chưa đồng bộ gần đây"}`;
  }

  const accSel = document.getElementById("analytics-account-filter");
  if (accSel) {
    const cur = accSel.value || "all";
    const uniq = Array.from(new Set(replies.map(r => r.account_email).filter(Boolean)));
    accSel.innerHTML = `<option value="all">Tất cả Gmail (${replies.length})</option>` +
      uniq.map(em => `<option value="${esc(em)}" ${cur === em ? "selected" : ""}>${esc(em)}</option>`).join("");
  }

  renderChartDonutReplies(cntHuman, cntAuto, cntRej, cntBnc);
  renderChartFunnel(stats, cntHuman, cntAuto);
  renderChartChannels();
  renderChartTimeline(scReplies);
  renderChartCategories();
  renderRepliesList();
  renderSentTable();
}

// CHART 1: Donut Replies Breakdown
function renderChartDonutReplies(human, autoRep, rej, bnc) {
  const el = document.getElementById("chart-donut-replies");
  if (!el) return;
  const slices = [
    { label: "HR Rep Thật / PV", val: human, color: "#059669" },
    { label: "Tự động trả lời", val: autoRep, color: "#d97706" },
    { label: "Từ chối", val: rej, color: "#64748b" },
    { label: "Lỗi địa chỉ (Bounce)", val: bnc, color: "#dc2626" }
  ];
  const total = slices.reduce((s, x) => s + x.val, 0) || 1;
  const r = 56;
  const c = 2 * Math.PI * r;
  let offset = 0;

  const circles = slices.map(s => {
    const seg = (s.val / total) * c;
    const html = `<circle cx="75" cy="75" r="${r}" fill="none" stroke="${s.color}" stroke-width="20" stroke-dasharray="${seg} ${c}" stroke-dashoffset="${-offset}" transform="rotate(-90 75 75)" />`;
    offset += seg;
    return html;
  }).join("");

  el.innerHTML = `
    <div style="display:flex; align-items:center; gap:16px; flex-wrap:wrap;">
      <svg width="150" height="150" viewBox="0 0 150 150">
        <circle cx="75" cy="75" r="${r}" fill="none" stroke="#e2e8f0" stroke-width="20" />
        ${circles}
        <text x="75" y="72" text-anchor="middle" font-size="20" font-weight="800" fill="#0f172a">${human + autoRep + rej + bnc}</text>
        <text x="75" y="89" text-anchor="middle" font-size="10" font-weight="600" fill="#64748b">PHẢN HỒI</text>
      </svg>
      <div style="display:flex; flex-direction:column; gap:6px; font-size:0.8rem;">
        ${slices.map(s => `
          <div style="display:flex; align-items:center; justify-content:space-between; gap:14px;">
            <span><span class="legend-dot" style="background:${s.color};"></span>${esc(s.label)}</span>
            <strong>${s.val}</strong>
          </div>
        `).join("")}
      </div>
    </div>
  `;
}

// CHART 2: Conversion Funnel
function renderChartFunnel(stats, human, autoRep) {
  const el = document.getElementById("chart-funnel");
  if (!el) return;
  const hubJobs = (window.__JOB_HUB_DATA__ && window.__JOB_HUB_DATA__.jobs) || [];
  const totalJobs = hubJobs.length || (ANALYTICS_DATA.jobs_summary || {}).total_jobs || 0;
  const directContact = hubJobs.filter(j => j.hr_email || j.contact_phone).length || 500;
  const sentTotal = Number(stats.sent_gmail_total || stats.sent_history_count || 0);

  const steps = [
    { lbl: "Kho Job Đã Lọc", val: totalJobs, color: "#0f172a" },
    { lbl: "Có Email HR / Zalo Trực Tiếp", val: directContact, color: "#0284c7" },
    { lbl: "Đã Gửi CV / Cold Mail", val: sentTotal, color: "#7c3aed" },
    { lbl: "Phản hồi tự động (Auto/ATS)", val: autoRep, color: "#d97706" },
    { lbl: "HR Rep Thật / Mời PV", val: human, color: "#059669" }
  ];
  const maxVal = Math.max(1, ...steps.map(s => s.val));

  el.innerHTML = steps.map(s => {
    const w = Math.max(6, Math.round((Math.log10(s.val + 1) / Math.log10(maxVal + 1)) * 100));
    return `
      <div style="margin-bottom:8px;">
        <div style="display:flex; justify-content:space-between; font-size:0.76rem; font-weight:600; margin-bottom:3px;">
          <span>${esc(s.lbl)}</span>
          <span>${s.val.toLocaleString("en-US")}</span>
        </div>
        <div style="height:8px; background:#e2e8f0; border-radius:999px; overflow:hidden;">
          <div style="height:100%; width:${w}%; background:${s.color}; border-radius:999px;"></div>
        </div>
      </div>
    `;
  }).join("");
}

// CHART 3: Channels Breakdown
function renderChartChannels() {
  const el = document.getElementById("chart-channels");
  if (!el) return;
  const hubJobs = (window.__JOB_HUB_DATA__ && window.__JOB_HUB_DATA__.jobs) || [];
  const emailCnt = hubJobs.filter(j => j.hr_email).length;
  const zaloCnt = hubJobs.filter(j => j.contact_phone).length;
  const eventCnt = hubJobs.filter(j => j.category === "event_seasonal").length;
  const outCnt = hubJobs.filter(j => j.category === "freelance_gig").length;
  const huntCnt = hubJobs.filter(j => j.category === "hr_hunt").length;

  const rows = [
    { lbl: "Email HR Sạch (MX Verified)", val: emailCnt, color: "#059669" },
    { lbl: "Chỉ SĐT / Zalo TP.HCM", val: zaloCnt, color: "#0068ff" },
    { lbl: "Sự kiện / Thời vụ / PG·PB", val: eventCnt, color: "#e11d48" },
    { lbl: "Outsource & Freelance", val: outCnt, color: "#0284c7" },
    { lbl: "Săn HR Chủ Động (Cold Mail)", val: huntCnt, color: "#7c3aed" }
  ];
  const maxV = Math.max(1, ...rows.map(r => r.val));
  el.innerHTML = rows.map(r => `
    <div style="margin-bottom:8px;">
      <div style="display:flex; justify-content:space-between; font-size:0.76rem; font-weight:600; margin-bottom:3px;">
        <span>${esc(r.lbl)}</span><span>${r.val.toLocaleString("en-US")}</span>
      </div>
      <div style="height:8px; background:#e2e8f0; border-radius:999px; overflow:hidden;">
        <div style="height:100%; width:${Math.max(4, Math.round((r.val / maxV) * 100))}%; background:${r.color}; border-radius:999px;"></div>
      </div>
    </div>
  `).join("");
}

// CHART 4: Timeline of Sent & Replies
function renderChartTimeline(replies) {
  const el = document.getElementById("chart-timeline");
  if (!el) return;
  const byDay = {};
  (ANALYTICS_DATA.sent_items || []).forEach(it => {
    const d = String(it.sent_at || it.date || "").slice(0, 10);
    if (d && /^\d{4}-\d{2}-\d{2}/.test(d)) {
      byDay[d] = byDay[d] || { sent: 0, reply: 0 };
      byDay[d].sent++;
    }
  });
  replies.forEach(r => {
    const d = String(r.date_iso || r.date || "").slice(0, 10);
    if (d && /^\d{4}-\d{2}-\d{2}/.test(d)) {
      byDay[d] = byDay[d] || { sent: 0, reply: 0 };
      byDay[d].reply++;
    }
  });

  const days = Object.keys(byDay).sort().slice(-14);
  if (days.length === 0) {
    el.innerHTML = `<div style="padding:26px; text-align:center; color:#64748b;">Chưa có dữ liệu mốc ngày.</div>`;
    return;
  }
  const maxBar = Math.max(1, ...days.map(d => byDay[d].sent + byDay[d].reply));
  const w = 520;
  const h = 160;
  const bw = Math.floor((w - 40) / days.length);

  const bars = days.map((d, i) => {
    const x = 22 + i * bw;
    const sH = Math.round((byDay[d].sent / maxBar) * 115);
    const rH = Math.round((byDay[d].reply / maxBar) * 115);
    return `
      <rect x="${x}" y="${130 - sH}" width="${Math.max(8, bw - 8)}" height="${sH}" rx="3" fill="#0284c7" opacity="0.88"><title>${d}: ${byDay[d].sent} gửi</title></rect>
      <rect x="${x + 2}" y="${130 - rH}" width="${Math.max(4, bw - 12)}" height="${rH}" rx="2" fill="#059669"><title>${d}: ${byDay[d].reply} rep</title></rect>
      <text x="${x + bw / 2 - 4}" y="148" text-anchor="middle" font-size="9" fill="#64748b">${d.slice(5)}</text>
    `;
  }).join("");

  el.innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" style="width:100%; height:165px;">
      <line x1="16" y1="130" x2="${w - 10}" y2="130" stroke="#cbd5e1" stroke-width="1" />
      ${bars}
    </svg>
    <div class="legend-row">
      <span><span class="legend-dot" style="background:#0284c7;"></span>Email gửi</span>
      <span><span class="legend-dot" style="background:#059669;"></span>Phản hồi về</span>
    </div>
  `;
}

// CHART 5: 15-Category Horizontal Distribution
function renderChartCategories() {
  const el = document.getElementById("chart-categories");
  if (!el) return;
  const byCat = ((window.__JOB_HUB_DATA__ && window.__JOB_HUB_DATA__.stats && window.__JOB_HUB_DATA__.stats.by_category)) || {};
  const meta = ANALYTICS_DATA.categories_meta || (window.__JOB_HUB_DATA__ && window.__JOB_HUB_DATA__.categories) || {};
  const rows = Object.entries(byCat).sort((a, b) => b[1] - a[1]).slice(0, 10);
  if (rows.length === 0) {
    el.innerHTML = `<div style="padding:26px; text-align:center; color:#64748b;">Chưa có dữ liệu ngành nghề.</div>`;
    return;
  }
  const maxC = Math.max(1, rows[0][1]);
  el.innerHTML = rows.map(([k, v]) => {
    const lbl = (meta[k] && meta[k].label) || k;
    return `
      <div style="margin-bottom:6px;">
        <div style="display:flex; justify-content:space-between; font-size:0.74rem; font-weight:600;">
          <span>${esc(lbl)}</span><span>${v.toLocaleString("en-US")}</span>
        </div>
        <div style="height:6px; background:#e2e8f0; border-radius:999px; overflow:hidden;">
          <div style="height:100%; width:${Math.max(4, Math.round((v / maxC) * 100))}%; background:#0f172a; border-radius:999px;"></div>
        </div>
      </div>
    `;
  }).join("");
}

// REPLIES INBOX LIST (4 BUCKETS)
function renderRepliesList() {
  const wrap = document.getElementById("analytics-replies-list");
  if (!wrap) return;
  const rows = getFilteredReplies();
  if (rows.length === 0) {
    wrap.innerHTML = `<div style="text-align:center; padding:26px; color:#64748b;">Không có email phản hồi nào khớp bộ lọc.</div>`;
    return;
  }

  const allReplies = ANALYTICS_DATA.replies || [];
  wrap.innerHTML = rows.map(r => {
    const idx = allReplies.indexOf(r);
    const bucket = getBucket(r);
    const badgeCls = bucket === "human"
      ? "st-offer"
      : (bucket === "auto_reply" ? "st-interview" : (bucket === "rejected" ? "st-new" : "st-rejected"));
    const bucketCls = bucket === "human" ? "bucket-human" : (bucket === "auto_reply" ? "bucket-auto" : (bucket === "rejected" ? "bucket-rejected" : "bucket-bounced"));

    return `
      <div class="reply-card ${bucketCls}">
        <div class="reply-card-head">
          <div style="min-width:0; flex:1;">
            <div style="display:flex; gap:6px; flex-wrap:wrap; align-items:center; margin-bottom:4px;">
              <span class="status-badge ${badgeCls}">${esc(r.status_label || bucket)}</span>
              ${r.is_human_verified ? `<span class="status-badge st-approved"><i class="fa-solid fa-user-check"></i> HR Thật</span>` : ""}
              ${r.account_email ? `<span class="chip-info">${esc(r.account_email)}</span>` : ""}
              ${r.company ? `<span class="chip-info">${esc(r.company)}</span>` : ""}
            </div>
            <div style="font-weight:700; font-size:0.93rem;">${esc(r.subject || "(Không tiêu đề)")}</div>
            <div style="font-size:0.78rem; color:#475569; margin-top:2px;">
              Từ: <strong>${esc(r.from_name || r.from_email)}</strong> &lt;<code>${esc(r.from_email || "")}</code>&gt;
              ${r.failed_email ? ` • Địa chỉ lỗi: <code style="color:#b91c1c;">${esc(r.failed_email)}</code>` : ""}
              ${r.date ? ` • ${esc(r.date)}` : ""}
            </div>
            ${r.classification_reason ? `
              <div class="reply-reason-chip"><i class="fa-solid fa-circle-info" style="color:#0284c7;"></i> Lý do: ${esc(r.classification_reason)}</div>
            ` : ""}
          </div>
          <div style="display:flex; gap:6px; flex-wrap:wrap;">
            <button id="ar-vi-btn-${idx}" type="button" class="btn btn-xs btn-success" onclick="translateAnalyticsReply(${idx})"><i class="fa-solid fa-language"></i> Dịch VI</button>
            ${r.job_id ? `<a href="index.html?job=${encodeURIComponent(r.job_id)}" class="btn btn-xs btn-primary">Mở Studio</a>` : ""}
          </div>
        </div>
        <div style="font-size:0.81rem; color:#334155; margin-top:6px;">${esc(r.snippet || "")}</div>
        <div id="ar-vi-box-${idx}" class="hidden" style="margin-top:8px; padding:10px 12px; border-radius:8px; background:#ecfdf5; border:1px solid #a7f3d0; font-size:0.81rem;"></div>
        ${r.body ? `
          <details style="margin-top:6px;">
            <summary style="cursor:pointer; font-size:0.76rem; font-weight:600; color:#0284c7;">Xem toàn bộ nội dung</summary>
            <pre style="white-space:pre-wrap; font-family:inherit; font-size:0.78rem; background:#f8fafc; padding:10px; border-radius:8px; border:1px solid #e2e8f0; margin-top:5px;">${esc(r.body)}</pre>
          </details>
        ` : ""}
      </div>
    `;
  }).join("");
}

async function translateAnalyticsReply(idx) {
  const r = (ANALYTICS_DATA.replies || [])[idx];
  if (!r) return;
  const box = document.getElementById(`ar-vi-box-${idx}`);
  const btn = document.getElementById(`ar-vi-btn-${idx}`);
  if (!box) return;
  if (VI_TRANSLATION_CACHE[idx]) {
    box.classList.toggle("hidden");
    return;
  }
  if (btn) { btn.disabled = true; btn.textContent = "Đang dịch..."; }
  try {
    const resp = await fetch(`${getApiBase()}/api/translate-vi`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ texts: [r.subject || "", r.body || r.snippet || ""] })
    });
    const data = await resp.json();
    if (data.ok && Array.isArray(data.translations)) {
      VI_TRANSLATION_CACHE[idx] = data.translations;
      box.innerHTML = `<strong>Tiêu đề (VI): ${esc(data.translations[0] || "")}</strong><div style="white-space:pre-wrap; margin-top:4px;">${esc(data.translations[1] || "")}</div>`;
      box.classList.remove("hidden");
    }
  } catch (err) {
    toastMsg("Không dịch được: " + err.message);
  } finally {
    if (btn) { btn.disabled = false; btn.innerHTML = `<i class="fa-solid fa-language"></i> Dịch VI`; }
  }
}

// SENT HISTORY PAGINATED TABLE + CSV
function renderSentTable() {
  const tbody = document.getElementById("sent-history-tbody");
  const pag = document.getElementById("sent-pagination");
  const totEl = document.getElementById("sent-table-total");
  if (!tbody) return;

  const q = (document.getElementById("sent-search-input")?.value || "").trim().toLowerCase();
  const rows = (ANALYTICS_DATA.sent_items || []).filter(it => {
    if (!q) return true;
    return `${it.company || ""} ${it.email || ""} ${it.subject || ""} ${it.status_label || ""}`.toLowerCase().includes(q);
  });

  if (totEl) totEl.textContent = String(rows.length);
  const totalPages = Math.max(1, Math.ceil(rows.length / SENT_PAGE_SIZE));
  if (SENT_PAGE > totalPages) SENT_PAGE = totalPages;
  const start = (SENT_PAGE - 1) * SENT_PAGE_SIZE;
  const slice = rows.slice(start, start + SENT_PAGE_SIZE);

  if (slice.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" style="text-align:center; padding:20px; color:#64748b;">Chưa có dữ liệu lịch sử gửi khớp tìm kiếm.</td></tr>`;
  } else {
    tbody.innerHTML = slice.map((it, i) => `
      <tr>
        <td>${start + i + 1}</td>
        <td><strong>${esc(it.company || "-")}</strong></td>
        <td><code>${esc(it.email || "-")}</code></td>
        <td style="font-size:0.79rem;">${esc(it.subject || "-")}</td>
        <td><span class="status-badge st-sent">${esc(it.status_label || "Đã gửi")}</span></td>
        <td style="font-size:0.76rem; color:#64748b;">${esc(it.sent_at || it.date || "-")}</td>
      </tr>
    `).join("");
  }

  if (pag) {
    pag.innerHTML = `
      <span style="font-size:0.79rem; color:#475569;">Trang ${SENT_PAGE} / ${totalPages}</span>
      <div class="pagination-btns">
        <button class="btn btn-xs" type="button" ${SENT_PAGE <= 1 ? "disabled" : ""} onclick="goSentPage(${SENT_PAGE - 1})">‹ Trước</button>
        <button class="btn btn-xs" type="button" ${SENT_PAGE >= totalPages ? "disabled" : ""} onclick="goSentPage(${SENT_PAGE + 1})">Sau ›</button>
      </div>
    `;
  }
}

function goSentPage(p) {
  SENT_PAGE = Math.max(1, Number(p) || 1);
  renderSentTable();
}

function exportSentCsv() {
  const rows = [["Company", "Email", "Subject", "Status", "SentAt"]];
  (ANALYTICS_DATA.sent_items || []).forEach(it => {
    rows.push([it.company || "", it.email || "", it.subject || "", it.status_label || "sent", it.sent_at || ""]);
  });
  const csv = rows.map(r => r.map(v => `"${String(v || "").replace(/"/g, '""')}"`).join(",")).join("\n");
  const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8;" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `job_hub_analytics_sent_${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("btn-sync-gmail")?.addEventListener("click", syncAllGmailNow);
  document.getElementById("btn-export-sent-csv")?.addEventListener("click", exportSentCsv);
  document.getElementById("analytics-account-filter")?.addEventListener("change", e => {
    ACTIVE_ACCOUNT_FILTER = e.target.value || "all";
    renderDashboard();
  });
  document.getElementById("analytics-reply-search")?.addEventListener("input", renderRepliesList);
  document.getElementById("sent-search-input")?.addEventListener("input", () => { SENT_PAGE = 1; renderSentTable(); });
  document.querySelectorAll("#analytics-reply-pills .reply-pill").forEach(btn => {
    btn.addEventListener("click", () => setAnalyticsReplyFilter(btn.dataset.rf));
  });
  document.getElementById("btn-translate-all")?.addEventListener("click", async () => {
    const vis = getFilteredReplies().slice(0, 12);
    const all = ANALYTICS_DATA.replies || [];
    for (const r of vis) {
      const idx = all.indexOf(r);
      if (idx >= 0 && !VI_TRANSLATION_CACHE[idx]) await translateAnalyticsReply(idx);
    }
    toastMsg("Đã dịch các thư phản hồi hiển thị sang Tiếng Việt.");
  });
  loadAnalytics(false);
});
