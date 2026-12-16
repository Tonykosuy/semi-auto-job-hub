/* ============================================================================
   SEMI-AUTO JOB HUB V3 — CLIENT ENGINE
   6,000+ Jobs • Lazy Studio • Zero-Bounce Shield • Multi-Account Gmail • 2,183 Radar
   ============================================================================ */

const WORK_EMAIL_DEFAULT = "tonyphucnguyen.work@gmail.com";
const CANDIDATE_NAME = "Nguyen Tran Tien Phuc";
const CANDIDATE_PHONE = "0342381843";
const CANDIDATE_WA = "+84342381843";
const PORTFOLIO_URL = "https://tonykosuy.github.io/portfolio/";

const HUB_DATA = window.__JOB_HUB_DATA__ || {
  candidate: {},
  categories: {},
  source_radar: [],
  banned_ai_patterns: [],
  stats: {},
  jobs: []
};

let SOURCES_CATALOG = window.__SOURCES_CATALOG__ || {
  total: 0,
  channels: {},
  by_channel: {},
  by_region: {},
  external_repos: {},
  sources: []
};

let VLT_DATA = window.__VIECLAMTOT_DATA__ || {
  generated_at: "",
  scope: "hcmc_and_remote",
  stats: {},
  jobs: []
};

let YOUTH_DATA = window.__YOUTH_OPPS_DATA__ || {
  generated_at: "",
  stats: {},
  opportunities: []
};

const STORAGE_KEY_STATES = "tk_job_hub_v3_states";
const STORAGE_KEY_CUSTOM = "tk_job_hub_v3_custom";
const STORAGE_KEY_UI = "tk_job_hub_v3_ui";
const STORAGE_KEY_YOUTH_TRACKER = "tk_job_hub_v3_youth_tracker";

const CATEGORY_META_DEFAULTS = {
  zalo_phone: { label: "Chỉ SĐT / Zalo (Liên hệ nhanh)", desc: "Tin đăng chỉ để SĐT/Zalo tại TP.HCM" },
  event_seasonal: { label: "Sự kiện / Thời vụ / PG·PB", desc: "Lương ngày, roadshow, hội chợ, check-in" },
  hr_hunt: { label: "Săn HR Chủ Động (Cold Mail)", desc: "Gửi thẳng HR xin Thực tập / Part-time" },
  freelance_gig: { label: "Outsource, Freelance & Dự án Ngắn hạn", desc: "Dự án remote, task trả theo giờ/sản phẩm" },
  hr_talent: { label: "HR, Tuyển dụng & Cộng đồng", desc: "Talent Acquisition, C&B, HR Admin" },
  business_sales: { label: "Kinh doanh, Sales & Partnerships", desc: "BD, Account, B2B Sales, Partnerships" },
  assistant_ops: { label: "Trợ lý, Vận hành & Dự án", desc: "Admin, Operations, Project Coordinator" },
  marketing_content: { label: "Marketing, Content & Social", desc: "Social, Content, Media, Growth" },
  ecom_cs: { label: "E-Commerce & Chăm sóc KH", desc: "Sàn TMĐT, Customer Success, Support" },
  ai_vibe: { label: "AI Automation & Vibe Coding", desc: "No-code, n8n, AI Workflow, Prompt" },
  tutor_ta: { label: "Gia sư, Trợ giảng & EdTech", desc: "IELTS TA, Tutor, Giảng dạy" },
  admissions_sale: { label: "Tuyển sinh & Tư vấn Giáo dục", desc: "Tư vấn khóa học, Admissions" },
  stock: { label: "Chứng khoán, Dữ liệu & Đầu tư", desc: "Equity Research, Brokerage, Data" },
  finance: { label: "Tài chính, Kế toán & Kinh doanh QT", desc: "Finance, Accounting, Export/Logistics" },
  sales_esg: { label: "Bền vững, ESG & NGO", desc: "ESG, Sustainability, Social Impact" }
};

let JOB_STATES = {};
let CUSTOM_JOBS = [];
let SENT_HISTORY = { sent_ids: {}, sent_emails: {}, sent_urls: {} };
let BLOCKLIST_SET = new Set();
let ACCOUNTS_STATE = { active_account_id: "", total: 0, available_count: 0, accounts: [] };
let GMAIL_SYNC_DATA = {
  ok: true,
  synced_at: "",
  sender_email: WORK_EMAIL_DEFAULT,
  synced_accounts: [],
  stats: {},
  replies: []
};

let SELECTED_IDS = new Set();
let BULK_QUEUE_IDS = [];
let REMAINING_BULK_IDS = [];
let WORKMODE_PICKED = false;
let GLOBAL_WORK_MODE = "all"; // "part_time" | "full_time" | "all"
let BULK_WORK_MODE_FILTER = "all"; // "part_time" | "full_time" | "all"
let BULK_ALL_SYSTEM = false; // true when launched via "Gửi Toàn Bộ Hệ Thống" (no 150 cap)
let RESUME_AFTER_ACCOUNT_ADD = false;

const ZALO_DEFAULT_TPL =
  "Chào anh/chị {company}, em là Nguyễn Trần Tiến Phúc (SV năm 2 song ngành Chứng khoán & KDQT tại UEH TP.HCM, IELTS 6.0, MOS Expert). Em thấy tin bên mình đang tuyển vị trí {title} ({location}) nên nhắn Zalo xin ứng tuyển ạ. Em có thể nhận lịch linh hoạt và đi làm ngay. CV của em: {cv_link} • Portfolio: {portfolio_link}. Mong anh/chị xem qua, em cảm ơn ạ!";

let ZALO_SENT_PHONES = new Set();
let ZALO_SENT_IDS = new Set();
let ZALO_ENV = {};
let ZALO_TODAY_COUNT = 0;
let ZALO_SENT_TOTAL = 0;
let ZALO_BULK_QUEUE_IDS = [];
let ZALO_BULK_PARTTIME_ONLY = false;
let ZALO_STEP_INDEX = 0;
let ZALO_POLL_TIMER = null;
let VLT_REVEAL_STEP_IDX = 0;

let ACTIVE_VIEW = "cards";
let ACTIVE_CATEGORY = "all";
let CURRENT_PAGE = 1;
let PAGE_SIZE = 24;

let VLT_ACTIVE_BUCKET = "email";
let VLT_ACTIVE_SOURCE = "all";
let VLT_CURRENT_PAGE = 1;
let VLT_PAGE_SIZE = 24;
let VLT_SELECTED_IDS = new Set();
let VLT_CRAWL_POLL_TIMER = null;
let __CACHED_SENT_INDEX = null;

let YOUTH_TRACKER = {};
let YOUTH_ACTIVE_TYPE = "all";
let YOUTH_ACTIVE_SOURCE = "all";
let YOUTH_CURRENT_PAGE = 1;
const YOUTH_PAGE_SIZE = 24;
let YOUTH_CRAWL_POLL_TIMER = null;
const YOUTH_VI_CACHE = {};

let RADAR_CHANNEL = "all";
let RADAR_PAGE = 1;
const RADAR_PAGE_SIZE = 24;

let ACTIVE_REPLY_FILTER = "all";
let CURRENT_JOB_ID = null;
let CURRENT_CV_LANG = "en";
let CURRENT_CV_TEMPLATE = "visual";
let CURRENT_CL_LANG = "en";
let CURRENT_EMAIL_CV_LANG = "en";

const BULK_SEND_STATE = {
  running: false,
  paused: false,
  stopped: false,
  mode: "dry_run",
  total: 0,
  done: 0,
  sent: 0,
  failed: 0,
  abortCtrl: null
};

const INLINE_VI_CACHE = {};

// ============================================================================
// UTILITY & SANITIZATION HELPERS
// ============================================================================

function getBulkMailerBaseUrl() {
  if (window.location.origin && window.location.origin.startsWith("http")) {
    return window.location.origin;
  }
  return "http://127.0.0.1:8787";
}

function getActiveAccount() {
  const list = ACCOUNTS_STATE.accounts || [];
  return list.find(a => a.is_active) || list.find(a => a.id === ACCOUNTS_STATE.active_account_id) || list[0] || null;
}

function getActiveSenderEmail() {
  const acc = getActiveAccount();
  return (acc && acc.email) ? acc.email : WORK_EMAIL_DEFAULT;
}

function escapeHtml(str) {
  return String(str == null ? "" : str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function escapeAttr(str) {
  return escapeHtml(str);
}

function showToast(msg, durationMs = 3400) {
  const el = document.getElementById("toast");
  if (!el) return;
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(window.__TOAST_TIMER__);
  window.__TOAST_TIMER__ = setTimeout(() => el.classList.remove("show"), durationMs);
}

function normalizeJobUrl(rawUrl) {
  const s = String(rawUrl || "").trim();
  if (!s) return "";
  if (s.startsWith("//")) return "https:" + s;
  try {
    const u = new URL(s.startsWith("http") ? s : `https://${s}`);
    const h = u.hostname.toLowerCase();
    if (h === "www.linkedin.com" || h === "linkedin.com" || h === "m.linkedin.com") {
      u.hostname = "vn.linkedin.com";
    }
    if (u.hostname.includes("linkedin.com") && u.pathname.includes("/jobs/view/")) {
      u.search = "";
    }
    return u.toString();
  } catch (e) {
    return s;
  }
}

function formatShortUrl(url) {
  try {
    const u = new URL(url);
    return u.hostname.replace(/^www\./, "") + (u.pathname.length > 26 ? u.pathname.slice(0, 26) + "..." : u.pathname);
  } catch (e) {
    return String(url || "").slice(0, 40);
  }
}

function getCategoryLabel(catKey) {
  const fromData = (HUB_DATA.categories || {})[catKey];
  if (fromData && fromData.label) return fromData.label;
  if (CATEGORY_META_DEFAULTS[catKey]) return CATEGORY_META_DEFAULTS[catKey].label;
  return catKey || "Khác";
}

function getAllCategoriesList() {
  const merged = {};
  Object.entries(CATEGORY_META_DEFAULTS).forEach(([k, v]) => {
    merged[k] = { id: k, label: v.label, desc: v.desc };
  });
  Object.entries(HUB_DATA.categories || {}).forEach(([k, v]) => {
    merged[k] = {
      id: k,
      label: (v && v.label) || CATEGORY_META_DEFAULTS[k]?.label || k,
      desc: (v && v.description) || CATEGORY_META_DEFAULTS[k]?.desc || ""
    };
  });
  return Object.values(merged);
}

function normalizePhoneDigits(raw) {
  let s = String(raw || "").replace(/[^0-9]/g, "");
  if (s.startsWith("84") && s.length >= 11) s = "0" + s.slice(2);
  return s;
}

function getZaloLinkForJob(job) {
  if (job.zalo_url && job.zalo_url.startsWith("http")) return job.zalo_url;
  const digits = normalizePhoneDigits(job.contact_phone);
  return digits ? `https://zalo.me/${digits}` : "";
}

function getEffectiveHrEmail(job, st) {
  if (st && typeof st.customEmail === "string" && st.customEmail.trim()) {
    return st.customEmail.trim();
  }
  const em = String(job?.hr_email || "").trim();
  if (!em || BLOCKLIST_SET.has(em.toLowerCase())) return "";
  return em;
}

function getMatchedCvLang(job, st) {
  if (st && (st.customCvLang === "vi" || st.customCvLang === "en")) return st.customCvLang;
  if (job && (job.attached_cv_lang === "vi" || job.attached_cv_lang === "en")) return job.attached_cv_lang;
  const isVi = (job?.market === "Vietnam") && ((job?.lang || "VI/EN") !== "EN");
  return isVi ? "vi" : "en";
}

function getCvMetaByLang(lang) {
  const isVi = lang === "vi";
  return {
    lang: isVi ? "vi" : "en",
    file: isVi ? "CV_Phuc_Nguyen_VI.pdf" : "CV_Phuc_Nguyen_EN.pdf",
    pdfPath: isVi ? "assets/CV_Phuc_Nguyen_VI.pdf" : "assets/CV_Phuc_Nguyen_EN.pdf",
    pngPath: isVi ? "assets/CV_VIE.png" : "assets/CV_ENG.png",
    label: isVi ? "CV Tiếng Việt (VI)" : "CV Tiếng Anh (EN)"
  };
}

function invalidateSentIndex() {
  __CACHED_SENT_INDEX = null;
}

function getVltJobs() {
  return Array.isArray(VLT_DATA && VLT_DATA.jobs) ? VLT_DATA.jobs : [];
}

function findJobById(jobId) {
  if (!jobId) return null;
  const fromAll = getAllJobs().find(j => j.id === jobId);
  if (fromAll) return fromAll;
  return getVltJobs().find(j => j.id === jobId) || null;
}

function syncSentHistoryFromPayload(data) {
  if (!data || typeof data !== "object") return;
  (data.sent_ids || []).forEach(id => {
    if (id && !SENT_HISTORY.sent_ids[id]) SENT_HISTORY.sent_ids[id] = { email: "" };
  });
  (data.sent_emails || []).forEach(em => {
    const low = String(em || "").trim().toLowerCase();
    if (low && !SENT_HISTORY.sent_emails[low]) SENT_HISTORY.sent_emails[low] = { id: "" };
  });
  (data.sent_urls || []).forEach(u => {
    const nu = normalizeJobUrl(u);
    if (nu && !SENT_HISTORY.sent_urls[nu]) SENT_HISTORY.sent_urls[nu] = { id: "" };
  });
  if (Array.isArray(data.zalo_sent_phones)) {
    data.zalo_sent_phones.forEach(p => {
      const cp = normalizeVnPhoneJs(p);
      if (cp) ZALO_SENT_PHONES.add(cp);
    });
  }
  if (Array.isArray(data.zalo_sent_ids)) {
    data.zalo_sent_ids.forEach(id => { if (id) ZALO_SENT_IDS.add(String(id)); });
  }
  if (data.zalo_env && typeof data.zalo_env === "object") {
    ZALO_ENV = data.zalo_env;
  }
  if (typeof data.zalo_sent_count === "number") {
    ZALO_SENT_TOTAL = data.zalo_sent_count;
  }
  invalidateSentIndex();
}

function normalizeVnPhoneJs(raw) {
  const s = String(raw || "").trim();
  if (!s || s.includes("*")) return "";
  const sNorm = s.replace(/^[oO](?=[35789])/, "0");
  let digits = sNorm.replace(/\D/g, "");
  if (digits.startsWith("84") && digits.length === 11) {
    digits = "0" + digits.slice(2);
  }
  if (!/^0(?:3[2-9]|5[25689]|7[06-9]|8[1-9]|9[0-9])\d{7}$/.test(digits)) {
    return "";
  }
  return digits;
}

function isZaloPhoneAlreadySent(job) {
  if (!job) return false;
  const ph = normalizeVnPhoneJs(job.contact_phone);
  if (ph && ZALO_SENT_PHONES.has(ph)) return true;
  if (job.id && ZALO_SENT_IDS.has(String(job.id))) return true;
  return false;
}

function dedupeUnsentZaloJobs(rawJobs, { partTimeOnly = false } = {}) {
  const stats = {
    rawCount: rawJobs.length,
    nonPartTimeSkipped: 0,
    alreadySentSkipped: 0,
    dupPhoneSkipped: 0,
    invalidPhoneSkipped: 0
  };
  const candidates = [];
  for (const j of rawJobs) {
    if (!j) continue;
    const ph = normalizeVnPhoneJs(j.contact_phone);
    if (!ph) {
      stats.invalidPhoneSkipped++;
      continue;
    }
    if (partTimeOnly && !isPartTimeJob(j)) {
      stats.nonPartTimeSkipped++;
      continue;
    }
    if (isZaloPhoneAlreadySent(j)) {
      stats.alreadySentSkipped++;
      continue;
    }
    candidates.push(j);
  }
  candidates.sort((a, b) => {
    const ptDiff = (isPartTimeJob(b) ? 1 : 0) - (isPartTimeJob(a) ? 1 : 0);
    if (!partTimeOnly && ptDiff !== 0) return ptDiff;
    return Number(b.fit_score || 0) - Number(a.fit_score || 0);
  });
  const seenPhones = new Set();
  const uniqueJobs = [];
  for (const j of candidates) {
    const ph = normalizeVnPhoneJs(j.contact_phone);
    if (!ph || seenPhones.has(ph)) {
      stats.dupPhoneSkipped++;
      continue;
    }
    seenPhones.add(ph);
    uniqueJobs.push(j);
  }
  return { jobs: uniqueJobs, stats };
}

function getGlobalUnsentPartTimeZaloJobs() {
  return dedupeUnsentZaloJobs(getCombinedSystemJobsPool(), { partTimeOnly: true }).jobs;
}

const PART_TIME_RE = /(?:part[\s\-_]*time|parttime|bán\s*thời\s*gian|làm\s*thêm|bán\s*tg|thời\s*vụ|ca\s*gãy|ca\s*linh\s*hoạt|linh\s*hoạt\s*ca|ca\s*sáng|ca\s*chiều|ca\s*tối|cuối\s*tuần|theo\s*giờ|\d{2,3}\s*k\s*\/\s*(?:h|giờ)|[3-6]\s*(?:h|giờ|tiếng)\s*\/\s*ngày|xoay\s*ca|sinh\s*viên\s*làm|ctv\b|cộng\s*tác\s*viên)/i;

function isPartTimeJob(job) {
  if (!job) return false;
  if (job.is_part_time === true) return true;
  const ct = String(job.contract_type_id || "");
  if (ct === "2" || ct === "3") return true;
  const hay = `${job.work_mode || ""} ${job.contract_type_name || ""} ${job.title || ""} ${(job.tags || []).join(" ")}`;
  return PART_TIME_RE.test(hay);
}

function isFullTimeJob(job) {
  return Boolean(job) && !isPartTimeJob(job);
}

function matchesGlobalWorkMode(job, mode = GLOBAL_WORK_MODE) {
  if (!job) return false;
  if (mode === "part_time") return isPartTimeJob(job);
  if (mode === "full_time") return isFullTimeJob(job);
  return true;
}

function getWorkModeLabel(mode = GLOBAL_WORK_MODE) {
  if (mode === "part_time") return "Part-Time / Làm thêm";
  if (mode === "full_time") return "Full-Time / Toàn thời gian";
  return "Tất cả (Part-Time + Full-Time)";
}

function getModeFilteredHubJobs(mode = GLOBAL_WORK_MODE) {
  const all = getAllJobs();
  if (mode === "all") return all;
  return all.filter(j => matchesGlobalWorkMode(j, mode));
}

function getModeFilteredVltJobs(mode = GLOBAL_WORK_MODE) {
  const all = getVltJobs();
  if (mode === "all") return all;
  return all.filter(j => matchesGlobalWorkMode(j, mode));
}

function updateWorkModeGateCounts() {
  const combined = getCombinedSystemJobsPool();
  const ptCount = combined.filter(isPartTimeJob).length;
  const ftCount = combined.length - ptCount;

  const ptEmails = getGlobalUnsentEmailJobsByMode("part_time").jobs.length;
  const ftEmails = getGlobalUnsentEmailJobsByMode("full_time").jobs.length;
  const allEmails = getGlobalUnsentEmailJobsByMode("all").jobs.length;

  const ptZalo = dedupeUnsentZaloJobs(combined.filter(isPartTimeJob), { partTimeOnly: true }).jobs.length;
  const ftZalo = dedupeUnsentZaloJobs(combined.filter(isFullTimeJob), { partTimeOnly: false }).jobs.length;
  const sentLocked = buildSystemSentIndex().emails.size;

  const setTxt = (id, v) => {
    const el = document.getElementById(id);
    if (el) el.textContent = Number(v || 0).toLocaleString("en-US");
  };
  setTxt("wm-gate-pt-jobs", ptCount);
  setTxt("wm-gate-pt-emails", ptEmails);
  setTxt("wm-gate-pt-zalo", ptZalo);
  setTxt("wm-gate-ft-jobs", ftCount);
  setTxt("wm-gate-ft-emails", ftEmails);
  setTxt("wm-gate-ft-zalo", ftZalo);
  setTxt("wm-gate-all-jobs", combined.length);
  setTxt("wm-gate-all-emails", allEmails);
  setTxt("wm-gate-sent-cnt", sentLocked);
  setTxt("wm-gate-youth-cnt", getYouthOpportunities().length);
  setTxt("tab-count-youth", getYouthOpportunities().length);

  setTxt("wm-pill-pt-cnt", ptCount);
  setTxt("wm-pill-ft-cnt", ftCount);
  setTxt("wm-pill-all-cnt", combined.length);
}

function renderSystemHeroBar() {
  document.querySelectorAll(".wm-pill[data-wm]").forEach(btn => {
    btn.classList.toggle("active", btn.dataset.wm === GLOBAL_WORK_MODE);
  });

  const combined = getCombinedSystemJobsPool();
  const modeJobsCnt = GLOBAL_WORK_MODE === "all"
    ? combined.length
    : combined.filter(j => matchesGlobalWorkMode(j, GLOBAL_WORK_MODE)).length;
  const modeDedup = getGlobalUnsentEmailJobsByMode(GLOBAL_WORK_MODE);
  const allDedup = getGlobalUnsentEmailJobsByMode("all");
  const lockedCnt = buildSystemSentIndex().emails.size;

  const titleEl = document.getElementById("hero-sendall-title");
  const subEl = document.getElementById("hero-sendall-sub");
  const cntEl = document.getElementById("hero-sendall-count");
  const sendBtn = document.getElementById("btn-send-all-system-mail");
  const bothBtn = document.getElementById("btn-send-all-system-both");
  const bothCntEl = document.getElementById("hero-sendall-both-cnt");
  const statsLine = document.getElementById("system-hero-stats-line");

  if (titleEl) {
    titleEl.textContent = GLOBAL_WORK_MODE === "part_time"
      ? "GỬI MAIL TOÀN BỘ HỆ THỐNG (PART-TIME)"
      : (GLOBAL_WORK_MODE === "full_time"
        ? "GỬI MAIL TOÀN BỘ HỆ THỐNG (FULL-TIME)"
        : "GỬI MAIL TOÀN BỘ HỆ THỐNG");
  }
  if (subEl) {
    subEl.textContent = `Tổng hợp toàn bộ nguồn VN & Quốc tế • Khóa ${lockedCnt.toLocaleString("en-US")} mail đã gửi`;
  }
  if (cntEl) cntEl.textContent = modeDedup.jobs.length.toLocaleString("en-US");
  if (sendBtn) sendBtn.disabled = false;

  if (bothBtn && bothCntEl) {
    bothBtn.classList.toggle("hidden", GLOBAL_WORK_MODE === "all");
    bothCntEl.textContent = allDedup.jobs.length.toLocaleString("en-US");
  }
  if (statsLine) {
    const platCount = Object.keys((VLT_DATA.stats && VLT_DATA.stats.by_source) || {}).length || 13;
    statsLine.innerHTML =
      `Đang hiển thị <strong>${modeJobsCnt.toLocaleString("en-US")}</strong> việc làm (<strong>${escapeHtml(getWorkModeLabel(GLOBAL_WORK_MODE))}</strong>) ` +
      `từ <strong>Việc Làm Tốt + ${platCount} web VN + ATS Quốc tế</strong> • ` +
      `Sẵn sàng gửi mới <strong>${modeDedup.jobs.length.toLocaleString("en-US")}</strong> email duy nhất ` +
      `(đã khóa cứng <strong>${lockedCnt.toLocaleString("en-US")}</strong> email đã gửi).`;
  }
}

function openWorkModeGateModal() {
  updateWorkModeGateCounts();
  document.getElementById("close-workmode-gate-btn")?.classList.toggle("hidden", !WORKMODE_PICKED);
  document.getElementById("workmode-gate-backdrop")?.classList.add("open");
}

function closeWorkModeGateModal(force = false) {
  if (!force && !WORKMODE_PICKED) return;
  document.getElementById("workmode-gate-backdrop")?.classList.remove("open");
}

function setGlobalWorkMode(mode, { closeGate = true, silent = false } = {}) {
  const next = ["part_time", "full_time", "all"].includes(mode) ? mode : "all";
  WORKMODE_PICKED = true;
  document.body.classList.remove("gate-locked");
  document.getElementById("close-workmode-gate-btn")?.classList.remove("hidden");
  GLOBAL_WORK_MODE = next;
  CURRENT_PAGE = 1;
  VLT_CURRENT_PAGE = 1;

  for (const id of Array.from(SELECTED_IDS)) {
    const j = findJobById(id);
    if (j && !matchesGlobalWorkMode(j, next)) SELECTED_IDS.delete(id);
  }
  for (const id of Array.from(VLT_SELECTED_IDS)) {
    const j = findJobById(id);
    if (j && !matchesGlobalWorkMode(j, next)) VLT_SELECTED_IDS.delete(id);
  }

  if (closeGate) closeWorkModeGateModal(true);
  renderAll();
  if (!silent) {
    showToast(`Đã áp dụng chế độ lọc toàn hệ thống: ${getWorkModeLabel(next)}!`, 3500);
  }
}

function formatApplicationSubject(job) {
  const rawTitle = typeof job === "string" ? job : (job?.title || job?.company || "");
  let cleanRole = String(rawTitle || "").replace(/^\s*(?:\[[^\]]+\]\s*)+/g, "").trim();
  cleanRole = cleanRole.replace(/\s+/g, " ").replace(/^[\s\-–—:|]+|[\s\-–—:|]+$/g, "");
  if (cleanRole.length > 90) {
    cleanRole = cleanRole.slice(0, 87).replace(/\s+\S*$/, "").trim();
  }
  if (!cleanRole) cleanRole = "ỨNG TUYỂN";
  return `MAIL ỨNG TUYỂN VỊ TRÍ ${cleanRole.toUpperCase()} - NGUYỄN TRẦN TIẾN PHÚC`;
}

function getEffectiveEmailSubject(job, st) {
  if (st && st.userEditedSubject && st.customSubject && st.customSubject.trim()) {
    return st.customSubject.trim();
  }
  return formatApplicationSubject(job);
}

function buildSystemSentIndex() {
  if (__CACHED_SENT_INDEX) return __CACHED_SENT_INDEX;
  const ids = new Set(Object.keys(SENT_HISTORY.sent_ids || {}));
  const emails = new Set(Object.keys(SENT_HISTORY.sent_emails || {}).map(e => String(e).trim().toLowerCase()).filter(Boolean));
  const urls = new Set(Object.keys(SENT_HISTORY.sent_urls || {}).map(u => normalizeJobUrl(u)).filter(Boolean));

  const byId = new Map();
  getAllJobs().forEach(j => { if (j && j.id) byId.set(j.id, j); });
  getVltJobs().forEach(j => { if (j && j.id && !byId.has(j.id)) byId.set(j.id, j); });

  Object.keys(SENT_HISTORY.sent_ids || {}).forEach(jid => {
    const j = byId.get(jid);
    if (!j) return;
    const em = getEffectiveHrEmail(j, JOB_STATES[jid]).toLowerCase();
    if (em) emails.add(em);
    const u = normalizeJobUrl(j.apply_url);
    if (u) urls.add(u);
  });

  Object.entries(JOB_STATES || {}).forEach(([jid, st]) => {
    if (!st || !["sent", "replied", "interview", "offer", "rejected"].includes(st.status)) return;
    ids.add(jid);
    if (st.customEmail) emails.add(String(st.customEmail).trim().toLowerCase());
    const j = byId.get(jid);
    if (j) {
      const em = getEffectiveHrEmail(j, st).toLowerCase();
      if (em) emails.add(em);
      const u = normalizeJobUrl(j.apply_url);
      if (u) urls.add(u);
    }
  });

  __CACHED_SENT_INDEX = { ids, emails, urls };
  return __CACHED_SENT_INDEX;
}

function isEmailAlreadySent(emailAddr) {
  const low = String(emailAddr || "").trim().toLowerCase();
  if (!low) return false;
  return buildSystemSentIndex().emails.has(low);
}

function isJobAlreadySent(job) {
  if (!job) return false;
  const idx = buildSystemSentIndex();
  if (idx.ids.has(job.id)) return true;
  const u = normalizeJobUrl(job.apply_url);
  if (u && idx.urls.has(u)) return true;
  const st = JOB_STATES[job.id];
  const em = getEffectiveHrEmail(job, st).toLowerCase();
  if (em && idx.emails.has(em)) return true;
  return false;
}

function markJobSentAcrossSystem(job, toEmail, subject = "", body = "") {
  if (!job) return;
  const emLow = String(toEmail || "").trim().toLowerCase();
  const normUrl = normalizeJobUrl(job.apply_url);
  const nowIso = new Date().toISOString();

  if (job.id) SENT_HISTORY.sent_ids[job.id] = { email: emLow, url: normUrl };
  if (emLow) SENT_HISTORY.sent_emails[emLow] = { id: job.id, url: normUrl };
  if (normUrl) SENT_HISTORY.sent_urls[normUrl] = { id: job.id, email: emLow };

  JOB_STATES[job.id] = {
    ...(JOB_STATES[job.id] || {}),
    status: "sent",
    customEmail: toEmail || JOB_STATES[job.id]?.customEmail || "",
    customSubject: subject || JOB_STATES[job.id]?.customSubject || "",
    customBody: body || JOB_STATES[job.id]?.customBody || "",
    updatedAt: nowIso
  };

  const syncMatch = other => {
    if (!other || other.id === job.id) return;
    const oEm = getEffectiveHrEmail(other, JOB_STATES[other.id]).toLowerCase();
    const oUrl = normalizeJobUrl(other.apply_url);
    const matches = (emLow && oEm === emLow) || (normUrl && oUrl === normUrl);
    if (matches) {
      const curSt = JOB_STATES[other.id]?.status;
      if (!["sent", "replied", "interview", "offer", "rejected"].includes(curSt)) {
        JOB_STATES[other.id] = { ...(JOB_STATES[other.id] || {}), status: "sent", updatedAt: nowIso };
      }
    }
  };
  getAllJobs().forEach(syncMatch);
  getVltJobs().forEach(syncMatch);
  saveState();
  invalidateSentIndex();
}

// Strict exclusion filter: excludes heavy core engineering, senior leadership, medical, legal ONLY
const EXCLUDE_TITLE_RE = /\b(senior|sr\.?|staff|principal|director|vp|vice president|chief|head of|cto|cfo|coo|software engineer|backend engineer|frontend engineer|fullstack engineer|full-stack|devops|sre|embedded|firmware|kernel|blockchain|solidity|c\+\+|rust|golang|ios engineer|android engineer|medical doctor|surgeon|nurse|pharmacist|attorney|lawyer|paralegal)\b/i;

function isExcludedEngineerOrSenior(job) {
  const cat = job.category || "";
  if (["zalo_phone", "event_seasonal", "hr_hunt"].includes(cat)) return false;
  const title = String(job.title || "");
  if (/\b(intern|thực tập|trainee|part-time|part time|assistant|trợ lý|trợ giảng|cộng tác viên|ctv)\b/i.test(title)) {
    return false;
  }
  return EXCLUDE_TITLE_RE.test(title);
}

// ============================================================================
// ANTI-AI WRITING GUARD
// ============================================================================

const DEFAULT_AI_PHRASES = [
  "i am writing to express my keen interest",
  "i am thrilled to apply",
  "passion for excellence",
  "dynamic fast-paced environment",
  "fast-paced environment",
  "hit the ground running",
  "synergies",
  "leverage my unique skillset",
  "proven track record",
  "testament to my ability",
  "in conclusion,",
  "furthermore,",
  "moreover,",
  "delve into",
  "kính gửi quý công ty tôi rất vinh dự",
  "tôi vô cùng hào hứng"
];

function getBannedPhrases() {
  return (HUB_DATA.banned_ai_patterns && HUB_DATA.banned_ai_patterns.length)
    ? HUB_DATA.banned_ai_patterns
    : DEFAULT_AI_PHRASES;
}

function detectAiSigns(text) {
  const low = String(text || "").toLowerCase();
  const hits = [];
  for (const p of getBannedPhrases()) {
    if (low.includes(String(p).toLowerCase())) hits.push(p);
  }
  if ((text || "").includes("—")) hits.push("em-dash (—)");
  return hits;
}

function cleanAiSignsText(text) {
  let out = String(text || "").replace(/\s*—\s*/g, " - ");
  for (const p of getBannedPhrases()) {
    const escaped = String(p).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    out = out.replace(new RegExp(escaped, "gi"), "");
  }
  return out.replace(/ {2,}/g, " ").trim();
}

function updateAiBanner(elId, text) {
  const el = document.getElementById(elId);
  if (!el) return;
  const hits = detectAiSigns(text);
  if (hits.length === 0) {
    el.className = "ai-guard-banner ai-guard-pass";
    el.innerHTML = `<span><i class="fa-solid fa-shield-check"></i> Anti-AI Writing Guard: ĐẠT (Văn phong tự nhiên, 0 cụm từ AI máy móc)</span>`;
  } else {
    el.className = "ai-guard-banner ai-guard-warn";
    el.innerHTML = `<span><i class="fa-solid fa-triangle-exclamation"></i> Phát hiện dấu hiệu AI: ${escapeHtml(hits.join(", "))}</span>`;
  }
}

// ============================================================================
// PERSISTENCE & DATA MERGE
// ============================================================================

function loadPersistence() {
  try {
    JOB_STATES = JSON.parse(localStorage.getItem(STORAGE_KEY_STATES) || "{}") || {};
  } catch (e) { JOB_STATES = {}; }
  try {
    const rawC = JSON.parse(localStorage.getItem(STORAGE_KEY_CUSTOM) || "[]");
    CUSTOM_JOBS = Array.isArray(rawC) ? rawC : [];
  } catch (e) { CUSTOM_JOBS = []; }
  try {
    const ui = JSON.parse(localStorage.getItem(STORAGE_KEY_UI) || "{}");
    if (ui.pageSize) PAGE_SIZE = Number(ui.pageSize) || 24;
    if (ui.vltPageSize) VLT_PAGE_SIZE = Number(ui.vltPageSize) || 24;
  } catch (e) {}
  try {
    YOUTH_TRACKER = JSON.parse(localStorage.getItem(STORAGE_KEY_YOUTH_TRACKER) || "{}") || {};
  } catch (e) { YOUTH_TRACKER = {}; }
}

function saveState() {
  try { localStorage.setItem(STORAGE_KEY_STATES, JSON.stringify(JOB_STATES)); } catch (e) {}
}

function saveCustomJobs() {
  try { localStorage.setItem(STORAGE_KEY_CUSTOM, JSON.stringify(CUSTOM_JOBS)); } catch (e) {}
}

function getJobState(id) {
  return JOB_STATES[id] || { status: "new" };
}

function setJobState(id, patch) {
  const cur = getJobState(id);
  JOB_STATES[id] = { ...cur, ...patch, updatedAt: new Date().toISOString() };
  saveState();
  invalidateSentIndex();
  renderAll();
}

let __CACHED_ALL_JOBS = null;

function getAllJobs(forceRebuild = false) {
  if (__CACHED_ALL_JOBS && !forceRebuild) return __CACHED_ALL_JOBS;
  const base = Array.isArray(HUB_DATA.jobs) ? HUB_DATA.jobs : [];
  const combined = [...CUSTOM_JOBS, ...base].filter(j => !isExcludedEngineerOrSenior(j));
  // Normalize all URLs at read time so zero broken www.linkedin.com links remain
  for (let i = 0; i < combined.length; i++) {
    if (combined[i].apply_url && combined[i].apply_url.includes("www.linkedin.com")) {
      combined[i].apply_url = normalizeJobUrl(combined[i].apply_url);
    }
  }
  __CACHED_ALL_JOBS = combined;
  return combined;
}

// ============================================================================
// LAZY ENRICHMENT FOR STUDIO / BULK / ZALO / HR-HUNT (KEEPS 6,000+ JOBS FAST)
// ============================================================================

function ensureJobEnriched(job) {
  if (!job) return job;
  const cat = job.category || "assistant_ops";
  const isVi = (job.market === "Vietnam") && ((job.lang || "VI/EN") !== "EN");
  const role = job.title || "Intern / Part-time";
  const company = job.company || "Hiring Team";

  if (!job.ats_profile) {
    const hay = `${job.title || ""} ${job.summary || ""} ${(job.tags || []).join(" ")}`.toLowerCase();
    const coreSkills = [
      ["Google Data Analytics", /\b(data|analytics|excel|sql|tableau|dashboard|report)\b/],
      ["MOS Expert (Excel / Word / PPT)", /\b(excel|word|office|report|báo cáo|hành chính|admin)\b/],
      ["IELTS 6.0 / EN-VI Communication", /\b(english|ielts|bilingual|international|remote|global|tiếng anh)\b/],
      ["AI Automation & Prompting", /\b(ai|automation|n8n|make|workflow|chatgpt|claude|content)\b/],
      ["UEH Finance & Stock Market", /\b(finance|stock|investment|accounting|tài chính|chứng khoán|kế toán)\b/],
      ["Event / HR / Operations", /\b(hr|recruit|event|sự kiện|nhân sự|tuyển dụng|vận hành|sales)\b/]
    ];
    const exactHits = [];
    const supportedHits = [];
    coreSkills.forEach(([lbl, rx]) => {
      if (rx.test(hay)) exactHits.push(lbl);
      else supportedHits.push(lbl);
    });
    if (exactHits.length < 2) {
      exactHits.push("UEH Dual Major (Stock & IB)", "MOS Expert & Google Data Analytics");
    }
    job.ats_profile = {
      vendor: job.ats_vendor || job.source || "Direct Channel",
      tier: job.ats_tier || (job.is_enterprise_ats ? "Tier 1 Enterprise ATS" : "Direct HR / Community"),
      exact_hits: exactHits.slice(0, 4),
      supported_hits: supportedHits.slice(0, 4),
      gap_keywords: [isVi ? "Kinh nghiệm full-time 1+ năm (bù bằng dự án UEH & CLB)" : "Full-time multi-year tenure (offset by real analytics & AI automation builds)"]
    };
  }

  const projectOrder =
    cat === "stock" || cat === "finance"
      ? ["stock_bot", "ai_automation", "hurea_hub", "vndeer"]
      : (cat === "hr_talent" || cat === "hr_hunt" || cat === "event_seasonal"
        ? ["hurea_hub", "ai_automation", "vndeer", "stock_bot"]
        : ["ai_automation", "hurea_hub", "stock_bot", "vndeer"]);

  const isHunt = cat === "hr_hunt" || job.is_hr_hunt;
  const standardSubj = formatApplicationSubject(job);

  const clEn = isHunt
    ? `Dear Hiring & Talent Team at ${company},\n\nI am writing to proactively introduce myself for any upcoming Internship or Part-time opportunities in HR, Operations, Business Analysis, or Marketing Support at ${company}.\n\nI am currently pursuing a dual major in Stock Market and International Business at the University of Economics Ho Chi Minh City (UEH), alongside an exchange semester in Sustainable Business & ESG Law at Universitas Airlangga. Beyond coursework, I lead bonding initiatives at the UEH Human Resources Apprentices Club, hold IELTS 6.0, MOS Expert, and Google Data Analytics certificates, and built an AI workflow that reduces screening time for hiring teams.\n\nI am immediately available for part-time shifts or a structured internship in Ho Chi Minh City or remotely, and would greatly appreciate the chance to support your team. Thank you for considering my attached CV.\n\nWarm regards,\n${CANDIDATE_NAME}\nPhone / WhatsApp: ${CANDIDATE_WA}\nPortfolio: ${PORTFOLIO_URL}`
    : `Dear ${company} Hiring Team,\n\nPlease accept my application for the ${role} opening. As a dual-major undergraduate in Stock Market and International Business at UEH (Ho Chi Minh City) with IELTS 6.0, MOS Expert, and Google Data Analytics credentials, I can contribute structured spreadsheet reporting, bilingual coordination, and practical AI workflow automation from week one.\n\nAt the UEH Human Resources Apprentices Club, I coordinate member bonding and event logistics, while independently building automation and market monitoring tools documented in my portfolio (${PORTFOLIO_URL}).\n\nI have attached my CV for your review and would welcome a brief conversation regarding how I can support ${company}.\n\nSincerely,\n${CANDIDATE_NAME}\nPhone / WhatsApp: ${CANDIDATE_WA}`;

  const clVi = isHunt
    ? `Kính gửi Anh/Chị Phòng Nhân sự & Tuyển dụng ${company},\n\nEm là Nguyễn Trần Tiến Phúc, sinh viên song ngành Thị trường Chứng khoán và Kinh doanh Quốc tế tại Đại học Kinh tế TP.HCM (UEH). Qua tìm hiểu môi trường làm việc tại ${company}, em chủ động gửi thư ngỏ và CV để xin cơ hội Thực tập hoặc Part-time (Nhân sự, Vận hành, Trợ lý hoặc Phân tích Dữ liệu) dù hiện tại quý công ty chưa đăng tin cụ thể.\n\nThế mạnh của em gồm chứng chỉ IELTS 6.0, MOS Expert, Google Data Analytics, cùng kinh nghiệm thực tế khi tham gia điều phối team Bond & Benefit tại CLB Chuyên viên Nhân sự Tập sự UEH và tự xây dựng hệ thống tự động hóa hỗ trợ xử lý dữ liệu tuyển dụng.\n\nEm có thể sắp xếp lịch làm việc linh hoạt tại TP.HCM hoặc Online từ hôm nay. Rất mong có cơ hội được Anh/Chị xem xét hồ sơ đính kèm và trao đổi thêm.\n\nTrân trọng,\nNguyễn Trần Tiến Phúc\nSĐT / Zalo: ${CANDIDATE_PHONE}\nPortfolio: ${PORTFOLIO_URL}`
    : `Kính gửi Anh/Chị Bộ phận Tuyển dụng ${company},\n\nEm gửi hồ sơ ứng tuyển vị trí ${role} tại ${company}.\n\nHiện em đang học song ngành Thị trường Chứng khoán và Kinh doanh Quốc tế tại Đại học Kinh tế TP.HCM (UEH), có chứng chỉ IELTS 6.0, MOS Expert và Google Data Analytics. Bên cạnh kiến thức phân tích và xử lý số liệu, em có kinh nghiệm tổ chức sự kiện và điều phối thành viên tại CLB Chuyên viên Nhân sự Tập sự UEH cũng như tự triển khai công cụ AI tự động hóa phục vụ công việc văn phòng.\n\nEm sẵn sàng nhận việc nhanh tại TP.HCM hoặc Online và rất mong được Anh/Chị dành thời gian xem CV đính kèm.\n\nTrân trọng,\nNguyễn Trần Tiến Phúc\nSĐT / Zalo: ${CANDIDATE_PHONE}\nPortfolio: ${PORTFOLIO_URL}`;

  const zaloMsg = `Dạ em chào Anh/Chị ạ! Em là Tiến Phúc (sinh viên ĐH Kinh tế TP.HCM - IELTS 6.0, MOS Expert). Em đọc được tin tuyển "${role}" bên ${company}. Em có thể đi làm linh hoạt tại TP.HCM và sẵn sàng gửi CV ngay nếu Anh/Chị tiện xem qua Zalo ạ!`;

  if (!job.tailored) {
    job.tailored = {
      project_order: projectOrder,
      cv_summary_en: "UEH Dual Major undergraduate (Stock Market & International Business) with IELTS 6.0, MOS Expert, Google Data Analytics, and hands-on HR club & AI automation project delivery.",
      cv_summary_vi: "Sinh viên song ngành Chứng khoán & Kinh doanh Quốc tế UEH (IELTS 6.0, MOS Expert, Google Data Analytics), có kinh nghiệm CLB Nhân sự UEH & dự án tự động hóa AI.",
      cl_en: clEn,
      cl_vi: clVi,
      email_subject_en: standardSubj,
      email_subject_vi: standardSubj,
      email_subject: standardSubj,
      email_subject_variants: {
        ats: standardSubj,
        value: standardSubj,
        short: standardSubj
      },
      email_body_en: clEn,
      email_body_vi: clVi,
      email_body: isVi ? clVi : clEn,
      zalo_message: zaloMsg
    };
  } else {
    const t = job.tailored;
    t.project_order = t.project_order || projectOrder;
    t.cv_summary_en = t.cv_summary_en || "UEH Dual Major undergraduate (Stock Market & International Business) with IELTS 6.0, MOS Expert & Google Data Analytics.";
    t.cv_summary_vi = t.cv_summary_vi || "Sinh viên song ngành Chứng khoán & Kinh doanh Quốc tế UEH (IELTS 6.0, MOS Expert, Google Data Analytics).";
    t.cl_en = t.cl_en || clEn;
    t.cl_vi = t.cl_vi || clVi;
    t.email_subject_en = standardSubj;
    t.email_subject_vi = standardSubj;
    t.email_subject = standardSubj;
    t.email_subject_variants = {
      ats: standardSubj,
      value: standardSubj,
      short: standardSubj
    };
    t.email_body_en = t.email_body_en || t.email_body || clEn;
    t.email_body_vi = t.email_body_vi || t.email_body || clVi;
    t.email_body = t.email_body || (isVi ? t.email_body_vi : t.email_body_en);
    t.zalo_message = t.zalo_message || zaloMsg;
  }
  return job;
}

// ============================================================================
// MULTI-ACCOUNT GMAIL POOL UI & LIVE QUOTA SWITCHER
// ============================================================================

async function loadAccountsState(silent = true) {
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/accounts`);
    const data = await resp.json();
    if (data && data.ok) {
      ACCOUNTS_STATE = data;
      renderHeaderAccountPill();
      renderBulkAccountBar();
      if (document.getElementById("accounts-modal-backdrop")?.classList.contains("open")) {
        renderAccountsModal();
      }
    }
  } catch (e) {
    if (!silent) showToast("Chưa kết nối được API tài khoản trên server local.");
  }
}

function renderHeaderAccountPill() {
  const emailEl = document.getElementById("hdr-account-email");
  const quotaEl = document.getElementById("hdr-account-quota");
  const dotEl = document.getElementById("hdr-account-dot");
  if (!emailEl || !quotaEl || !dotEl) return;

  const acc = getActiveAccount();
  if (!acc) {
    emailEl.textContent = "Thêm Gmail gửi";
    quotaEl.textContent = "0 acc";
    dotEl.className = "acct-pill-dot unconfigured";
    return;
  }

  emailEl.textContent = acc.email;
  quotaEl.textContent = acc.quota_exhausted
    ? "Hết quota!"
    : `${acc.sent_today || 0}/${acc.daily_limit || 450}`;
  dotEl.className = `acct-pill-dot ${acc.quota_exhausted ? "exhausted" : ""}`;
}

function renderBulkAccountBar() {
  const sel = document.getElementById("bulk-account-select");
  const pill = document.getElementById("bulk-quota-pill");
  const smtpEmailEl = document.getElementById("smtp-email");
  const smtpNameEl = document.getElementById("smtp-name");
  const smtpPassEl = document.getElementById("smtp-pass");
  if (!sel) return;

  const list = ACCOUNTS_STATE.accounts || [];
  if (list.length === 0) {
    sel.innerHTML = `<option value="">Chưa lưu Gmail nào (bấm + Đổi / Thêm Gmail Mới)</option>`;
    if (pill) pill.textContent = "Chưa cấu hình";
    return;
  }

  sel.innerHTML = list.map(a => {
    const tag = a.quota_exhausted ? " [HẾT QUOTA]" : ` (${a.sent_today || 0}/${a.daily_limit || 450})`;
    return `<option value="${escapeAttr(a.id)}" ${a.is_active ? "selected" : ""}>${escapeHtml(a.email + tag)}</option>`;
  }).join("");

  const active = getActiveAccount();
  if (active) {
    if (pill) {
      pill.textContent = active.quota_exhausted
        ? `HẾT HẠN MỨC (${active.sent_today || 0}/${active.daily_limit || 450})`
        : `${active.sent_today || 0}/${active.daily_limit || 450} hôm nay • Tổng ${list.length} Gmail`;
      pill.style.background = active.quota_exhausted ? "#fee2e2" : "#ecfdf5";
      pill.style.color = active.quota_exhausted ? "#b91c1c" : "#065f46";
    }
    if (smtpEmailEl && !smtpEmailEl.dataset.userEdited) smtpEmailEl.value = active.email;
    if (smtpNameEl && active.display_name) smtpNameEl.value = active.display_name;
    if (smtpPassEl && active.has_password) {
      smtpPassEl.placeholder = `Đã lưu an toàn (${active.masked_password})`;
    }
  }
}

function openAccountsModal(resumeFlag = false) {
  RESUME_AFTER_ACCOUNT_ADD = Boolean(resumeFlag);
  loadAccountsState(true);
  renderAccountsModal();
  document.getElementById("accounts-modal-backdrop")?.classList.add("open");
}

function closeAccountsModal() {
  document.getElementById("accounts-modal-backdrop")?.classList.remove("open");
}

function renderAccountsModal() {
  const wrap = document.getElementById("accounts-list");
  if (!wrap) return;
  const list = ACCOUNTS_STATE.accounts || [];
  if (list.length === 0) {
    wrap.innerHTML = `<div class="panel-card" style="text-align:center;color:#64748b;">Chưa có tài khoản Gmail nào. Hãy điền Gmail và App Password bên dưới để kích hoạt gửi hàng loạt &amp; xoay vòng khi hết quota.</div>`;
    return;
  }

  wrap.innerHTML = list.map(a => {
    const limit = Number(a.daily_limit || 450);
    const sent = Number(a.sent_today || 0);
    const pct = Math.min(100, Math.round((sent / Math.max(1, limit)) * 100));
    const fillCls = a.quota_exhausted || pct >= 95 ? "full" : (pct >= 75 ? "warn" : "");
    return `
      <div class="account-row-card ${a.is_active ? "is-active" : ""} ${a.quota_exhausted ? "is-exhausted" : ""}">
        <div style="min-width:220px; flex:1;">
          <div style="display:flex; align-items:center; gap:7px; flex-wrap:wrap;">
            <strong style="font-size:0.9rem;">${escapeHtml(a.email)}</strong>
            ${a.is_active ? `<span class="status-badge st-approved">Đang chọn</span>` : ""}
            ${a.quota_exhausted ? `<span class="status-badge st-rejected">Đã hết hạn mức hôm nay</span>` : `<span class="status-badge st-queued">Sẵn sàng</span>`}
          </div>
          <div style="font-size:0.76rem; color:#64748b; margin-top:2px;">
            Tên: ${escapeHtml(a.display_name || CANDIDATE_NAME)} • App Password: <code>${escapeHtml(a.masked_password || "Chưa có")}</code> • Ngày: ${escapeHtml(a.quota_date || "-")}
          </div>
          ${a.last_error ? `<div style="font-size:0.73rem; color:#b91c1c; margin-top:2px;">${escapeHtml(a.last_error)}</div>` : ""}
          <div style="display:flex; align-items:center; gap:8px; margin-top:4px;">
            <div class="quota-track"><div class="quota-fill ${fillCls}" style="width:${pct}%"></div></div>
            <span style="font-size:0.74rem; font-weight:700;">${sent}/${limit}</span>
          </div>
        </div>
        <div style="display:flex; gap:6px; flex-wrap:wrap;">
          ${!a.is_active ? `<button class="btn btn-xs btn-primary" type="button" onclick="handleSwitchAccount('${escapeAttr(a.id)}')">Dùng Mail Này</button>` : ""}
          <button class="btn btn-xs" type="button" onclick="handleTestAccount('${escapeAttr(a.id)}')">Test SMTP</button>
          ${a.quota_exhausted ? `<button class="btn btn-xs btn-warning" type="button" onclick="handleResetAccountQuota('${escapeAttr(a.id)}')">Reset Quota</button>` : ""}
          ${list.length > 1 ? `<button class="btn btn-xs btn-danger" type="button" onclick="handleDeleteAccount('${escapeAttr(a.id)}')">Xóa</button>` : ""}
        </div>
      </div>
    `;
  }).join("");
}

async function handleAddAccount(e) {
  e.preventDefault();
  const btn = document.getElementById("btn-add-account-submit");
  const email = (document.getElementById("acc-email")?.value || "").trim();
  const app_password = (document.getElementById("acc-password")?.value || "").trim();
  const display_name = (document.getElementById("acc-name")?.value || CANDIDATE_NAME).trim();
  const daily_limit = Number(document.getElementById("acc-limit")?.value || 450);
  const set_active = Boolean(document.getElementById("acc-set-active")?.checked);

  if (!email || !app_password) {
    showToast("Vui lòng nhập đầy đủ Gmail và Google App Password 16 ký tự.");
    return;
  }

  if (btn) { btn.disabled = true; btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Đang kiểm tra SMTP...`; }
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/accounts/add`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, app_password, display_name, daily_limit, set_active, test_connection: true })
    });
    const data = await resp.json();
    if (!data.ok) {
      showToast("Lỗi lưu Gmail: " + (data.error || "Không xác thực được SMTP"), 5000);
      return;
    }
    ACCOUNTS_STATE = data.state || ACCOUNTS_STATE;
    document.getElementById("acc-email").value = "";
    document.getElementById("acc-password").value = "";
    renderHeaderAccountPill();
    renderBulkAccountBar();
    renderAccountsModal();
    showToast(`Đã lưu & xác thực Gmail ${email} thành công!`);

    if (RESUME_AFTER_ACCOUNT_ADD && REMAINING_BULK_IDS.length > 0) {
      RESUME_AFTER_ACCOUNT_ADD = false;
      closeAccountsModal();
      document.getElementById("bulk-quota-alert")?.classList.add("hidden");
      document.getElementById("btn-bulk-resume-remaining")?.classList.remove("hidden");
      appendBulkLog(`[ACCOUNT] Đã chuyển sang Gmail mới ${email}. Bấm "Gửi Tiếp Phần Còn Lại" (${REMAINING_BULK_IDS.length} job)!`);
    }
  } catch (err) {
    showToast("Lỗi kết nối API: " + err.message);
  } finally {
    if (btn) { btn.disabled = false; btn.innerHTML = `<i class="fa-solid fa-plug-circle-check"></i> Lưu &amp; Kiểm Tra Kết Nối SMTP`; }
  }
}

async function handleSwitchAccount(accountId) {
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/accounts/switch`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ account_id: accountId })
    });
    const data = await resp.json();
    if (!data.ok) { showToast(data.error || "Không thể chuyển Gmail"); return; }
    ACCOUNTS_STATE = data.state || ACCOUNTS_STATE;
    renderHeaderAccountPill();
    renderBulkAccountBar();
    renderAccountsModal();
    showToast(`Đã chuyển Gmail gửi mặc định sang: ${data.active_email}`);
  } catch (err) {
    showToast("Lỗi chuyển Gmail: " + err.message);
  }
}

async function handleTestAccount(accountId) {
  showToast("Đang kiểm tra kết nối Gmail SMTP...");
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/accounts/test`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ account_id: accountId })
    });
    const data = await resp.json();
    showToast(data.ok ? `SMTP OK: ${data.email} (${data.message})` : `SMTP lỗi: ${data.error || data.message}`, 4500);
  } catch (err) {
    showToast("Lỗi test SMTP: " + err.message);
  }
}

async function handleResetAccountQuota(accountId) {
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/accounts/reset-quota`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ account_id: accountId })
    });
    const data = await resp.json();
    if (data.ok) {
      ACCOUNTS_STATE = data.state;
      renderHeaderAccountPill();
      renderBulkAccountBar();
      renderAccountsModal();
      showToast("Đã reset trạng thái quota hôm nay!");
    }
  } catch (err) {}
}

async function handleDeleteAccount(accountId) {
  if (!confirm("Xóa tài khoản Gmail này khỏi danh sách gửi?")) return;
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/accounts/delete`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ account_id: accountId })
    });
    const data = await resp.json();
    if (data.ok) {
      ACCOUNTS_STATE = data.state;
      renderHeaderAccountPill();
      renderBulkAccountBar();
      renderAccountsModal();
      showToast("Đã xóa Gmail khỏi cấu hình.");
    } else {
      showToast(data.error || "Không xóa được.");
    }
  } catch (err) {}
}

// ============================================================================
// CATEGORY PICKER MODAL (BOX -> MODAL WITH ALL 15 CATEGORIES)
// ============================================================================

function computeCategoryCounts(jobs) {
  const counts = { all: jobs.length };
  for (const j of jobs) {
    const c = j.category || "assistant_ops";
    counts[c] = (counts[c] || 0) + 1;
  }
  return counts;
}

function updateCategoryTriggerBox(counts) {
  const wrap = document.getElementById("cat-picker-wrap");
  const lbl = document.getElementById("cat-picker-btn-label");
  const cnt = document.getElementById("cat-picker-btn-count");
  const clr = document.getElementById("btn-cat-clear");
  if (!lbl || !cnt) return;

  if (ACTIVE_CATEGORY === "all") {
    lbl.textContent = "Danh mục: Tất cả";
    cnt.textContent = String((counts.all || 0).toLocaleString("en-US"));
    wrap?.classList.remove("active");
    clr?.classList.add("hidden");
  } else {
    lbl.textContent = `Danh mục: ${getCategoryLabel(ACTIVE_CATEGORY)}`;
    cnt.textContent = String((counts[ACTIVE_CATEGORY] || 0).toLocaleString("en-US"));
    wrap?.classList.add("active");
    clr?.classList.remove("hidden");
  }
}

function openCategoryPicker() {
  const modal = document.getElementById("category-picker-backdrop");
  if (!modal) return;
  const search = document.getElementById("cat-picker-search");
  if (search) search.value = "";
  renderCategoryPicker("");
  modal.classList.add("open");
  setTimeout(() => search?.focus(), 60);
}

function closeCategoryPicker() {
  document.getElementById("category-picker-backdrop")?.classList.remove("open");
}

function renderCategoryPicker(queryText = "") {
  const grid = document.getElementById("cat-picker-grid");
  if (!grid) return;
  const jobs = getModeFilteredHubJobs();
  const counts = computeCategoryCounts(jobs);
  const q = String(queryText || "").trim().toLowerCase();

  const items = [
    { id: "all", label: "Tất cả danh mục & Ngành nghề", desc: "Toàn bộ job phù hợp đã lọc trùng" },
    ...getAllCategoriesList()
  ].filter(it => {
    if (!q) return true;
    return `${it.id} ${it.label} ${it.desc}`.toLowerCase().includes(q);
  });

  grid.innerHTML = items.map(it => {
    const cnt = counts[it.id] || 0;
    const activeCls = ACTIVE_CATEGORY === it.id ? "active" : "";
    return `
      <button type="button" class="cat-item-card ${activeCls}" onclick="selectCategory('${escapeAttr(it.id)}')">
        <div style="min-width:0;">
          <div class="cat-item-title">${escapeHtml(it.label)}</div>
          <div class="cat-item-sub">${escapeHtml(it.desc)}</div>
        </div>
        <span class="cat-item-count">${cnt.toLocaleString("en-US")}</span>
      </button>
    `;
  }).join("");
}

function selectCategory(catId) {
  ACTIVE_CATEGORY = catId || "all";
  CURRENT_PAGE = 1;
  closeCategoryPicker();
  if (ACTIVE_VIEW !== "cards") switchMainView("cards");
  renderAll();
}

// ============================================================================
// FILTERING, KPIs, CARDS, QUEUE, TRACKER, RADAR
// ============================================================================

function getFilteredJobs(allJobs) {
  const q = (document.getElementById("search-input")?.value || "").trim().toLowerCase();
  const mkt = document.getElementById("filter-market")?.value || "all";
  const stFilter = document.getElementById("filter-status")?.value || "all";
  const sortKey = document.getElementById("sort-by")?.value || "smart";

  const out = allJobs.filter(j => {
    if (ACTIVE_CATEGORY !== "all" && (j.category || "") !== ACTIVE_CATEGORY) return false;
    const st = getJobState(j.id);
    const em = getEffectiveHrEmail(j, st);
    const status = st.status || (isJobAlreadySent(j) ? "sent" : "new");

    if (mkt === "part_time" && !isPartTimeJob(j)) return false;
    else if (mkt === "full_time" && !isFullTimeJob(j)) return false;
    else if (mkt === "has_email" && !em) return false;
    else if (mkt === "zalo_phone" && !j.contact_phone && j.category !== "zalo_phone") return false;
    else if (mkt === "hr_hunt" && j.category !== "hr_hunt" && !j.is_hr_hunt) return false;
    else if (mkt === "event_seasonal" && j.category !== "event_seasonal") return false;
    else if (mkt === "outsource" && j.category !== "freelance_gig" && !String(j.work_mode || "").toLowerCase().includes("freelance")) return false;
    else if (mkt === "vn_hcm" && j.market !== "Vietnam") return false;
    else if (mkt === "global_remote" && j.market !== "Global Remote") return false;
    else if (mkt === "social_linkedin" && !j.is_fb_linkedin && !/linkedin|facebook|threads|reddit|voz|ybox|mastodon|lemmy|github|dev\.to/i.test(`${j.source || ""} ${j.apply_url || ""}`)) return false;

    if (stFilter !== "all") {
      if (stFilter === "interview") {
        if (!["interview", "offer", "replied"].includes(status)) return false;
      } else if (status !== stFilter) return false;
    }

    if (q) {
      const hay = `${j.title || ""} ${j.company || ""} ${j.location || ""} ${em} ${j.contact_phone || ""} ${j.source || ""} ${j.summary || ""}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  out.sort((a, b) => {
    if (sortKey === "fit_desc") return (b.fit_score || 0) - (a.fit_score || 0);
    if (sortKey === "company") return String(a.company || "").localeCompare(String(b.company || ""));
    if (sortKey === "recent") return String(b.published_at || "").localeCompare(String(a.published_at || ""));
    // smart: direct verified email > zalo phone > curated/VN > fit_score
    const aEm = getEffectiveHrEmail(a, JOB_STATES[a.id]) ? 3 : (a.contact_phone ? 2 : 0);
    const bEm = getEffectiveHrEmail(b, JOB_STATES[b.id]) ? 3 : (b.contact_phone ? 2 : 0);
    if (aEm !== bEm) return bEm - aEm;
    return (b.fit_score || 0) - (a.fit_score || 0);
  });
  return out;
}

function renderKpis(allJobs) {
  let withEmail = 0;
  let withZalo = 0;
  let sentCount = 0;
  let interviewCount = 0;

  for (const j of allJobs) {
    const st = JOB_STATES[j.id];
    if (getEffectiveHrEmail(j, st)) withEmail++;
    if (j.contact_phone || j.category === "zalo_phone") withZalo++;
    const status = (st && st.status) || "";
    if (isJobAlreadySent(j)) sentCount++;
    if (["interview", "offer", "replied"].includes(status)) interviewCount++;
  }

  const gStats = GMAIL_SYNC_DATA.stats || {};
  const gSentTotal = Math.max(sentCount, Number(gStats.sent_history_count || 0), Number(gStats.sent_gmail_total || 0));
  const humanReplies = Number(gStats.interview || 0) + Number(gStats.offer || 0) + Number(gStats.human_reply || 0);
  const finalInterview = Math.max(interviewCount, humanReplies);

  const setTxt = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
  setTxt("kpi-total", allJobs.length.toLocaleString("en-US"));
  setTxt("kpi-email", withEmail.toLocaleString("en-US"));
  setTxt("kpi-zalo", withZalo.toLocaleString("en-US"));
  setTxt("kpi-sent", gSentTotal.toLocaleString("en-US"));
  setTxt("kpi-interview", finalInterview.toLocaleString("en-US"));

  setTxt("tab-count-all", allJobs.length.toLocaleString("en-US"));
  setTxt("tab-count-vlt", getModeFilteredVltJobs().length.toLocaleString("en-US"));
  setTxt("tab-count-sent", gSentTotal.toLocaleString("en-US"));
  setTxt("hdr-reply-count", humanReplies > 0 ? String(humanReplies) : String((GMAIL_SYNC_DATA.replies || []).length));
  setTxt("tab-count-radar", (SOURCES_CATALOG.total || 2183).toLocaleString("en-US"));
}

function renderStatusBadge(status) {
  const map = {
    new: ["st-new", "Mới"],
    queued: ["st-queued", "Hàng chờ"],
    approved: ["st-approved", "Đã duyệt"],
    sent: ["st-sent", "Đã gửi CV"],
    replied: ["st-interview", "HR Đã Rep"],
    interview: ["st-interview", "Mời PV"],
    offer: ["st-offer", "Offer"],
    rejected: ["st-rejected", "Từ chối"]
  };
  const [cls, lbl] = map[status] || map.new;
  return `<span class="status-badge ${cls}">${lbl}</span>`;
}

function renderCards(filtered) {
  const grid = document.getElementById("jobs-grid");
  const pagBar = document.getElementById("cards-pagination-bar");
  const countTxt = document.getElementById("results-count-text");
  if (!grid) return;

  const total = filtered.length;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  if (CURRENT_PAGE > totalPages) CURRENT_PAGE = totalPages;
  if (CURRENT_PAGE < 1) CURRENT_PAGE = 1;

  const startIdx = (CURRENT_PAGE - 1) * PAGE_SIZE;
  const slice = filtered.slice(startIdx, startIdx + PAGE_SIZE);

  if (countTxt) {
    countTxt.innerHTML = `Tìm thấy <strong>${total.toLocaleString("en-US")}</strong> cơ hội • Đang xem trang <strong>${CURRENT_PAGE}/${totalPages}</strong>`;
  }
  const activeChip = document.getElementById("active-filter-chip");
  if (activeChip) {
    if (GLOBAL_WORK_MODE !== "all") {
      activeChip.style.display = "inline-flex";
      activeChip.textContent = `Đang lọc: ${getWorkModeLabel(GLOBAL_WORK_MODE)}`;
    } else {
      activeChip.style.display = "none";
      activeChip.textContent = "";
    }
  }

  if (slice.length === 0) {
    grid.innerHTML = `
      <div class="panel-section-card" style="grid-column:1/-1; text-align:center; padding:36px 20px;">
        <h3 style="margin:0 0 6px;">Không tìm thấy job nào khớp bộ lọc</h3>
        <p style="margin:0 0 12px; color:#64748b;">Hãy xóa bớt từ khóa tìm kiếm hoặc chọn lại "Tất cả danh mục".</p>
        <button class="btn btn-primary btn-sm" type="button" onclick="resetAllFilters()">Đặt lại bộ lọc</button>
      </div>
    `;
    if (pagBar) pagBar.innerHTML = "";
    return;
  }

  grid.innerHTML = slice.map(j => {
    const st = getJobState(j.id);
    const em = getEffectiveHrEmail(j, st);
    const alreadySent = isJobAlreadySent(j) || isEmailAlreadySent(em);
    const status = alreadySent ? (st.status && st.status !== "new" ? st.status : "sent") : (st.status || "new");
    const zaloUrl = getZaloLinkForJob(j);
    const fit = Number(j.fit_score || 75);
    const fitCls = fit >= 82 ? "fit-high" : (fit >= 68 ? "fit-mid" : "fit-low");
    const isSel = SELECTED_IDS.has(j.id);
    const applyUrl = normalizeJobUrl(j.apply_url);

    let modeCls = "";
    if (j.category === "event_seasonal") modeCls = "event";
    else if (j.category === "hr_hunt" || j.is_hr_hunt) modeCls = "hunt";
    else if (j.category === "zalo_phone" || (!em && j.contact_phone)) modeCls = "zalo";
    else if (j.category === "freelance_gig") modeCls = "outsource";

    let contactStrip = "";
    if (em) {
      contactStrip = `
        <div class="contact-strip email-ok">
          <div class="contact-strip-main">
            <i class="fa-solid fa-envelope-circle-check"></i>
            <span class="contact-val" title="${escapeAttr(em)}">${escapeHtml(em)}</span>
          </div>
          <span style="font-size:0.69rem; font-weight:700; white-space:nowrap;">${j.hr_email_verified === false ? "Email" : "MX OK"}</span>
        </div>
      `;
    } else if (j.contact_phone) {
      contactStrip = `
        <div class="contact-strip zalo-ok">
          <div class="contact-strip-main">
            <i class="fa-solid fa-phone-volume"></i>
            <span class="contact-val">SĐT / Zalo: ${escapeHtml(j.contact_phone)}</span>
          </div>
          <a href="${escapeAttr(zaloUrl)}" target="_blank" rel="noopener noreferrer" style="font-size:0.72rem; font-weight:700; color:#0068ff;">Chat Zalo ↗</a>
        </div>
      `;
    } else {
      contactStrip = `
        <div class="contact-strip portal-only">
          <div class="contact-strip-main">
            <i class="fa-solid fa-arrow-up-right-from-square"></i>
            <span class="contact-val">${escapeHtml(formatShortUrl(applyUrl) || j.source || "Cổng tuyển dụng")}</span>
          </div>
          <span style="font-size:0.69rem; font-weight:700;">Portal / Form</span>
        </div>
      `;
    }

    const actionSecondary = em
      ? (alreadySent
        ? `<button class="btn btn-xs" type="button" disabled title="Đã gửi (đồng bộ toàn hệ thống)"><i class="fa-solid fa-check-double"></i> Đã gửi ✓</button>`
        : `<button class="btn btn-xs btn-success" type="button" onclick="quickQueueAndOpenBulk('${escapeAttr(j.id)}')" title="Mở Bulk Sender gửi ngay"><i class="fa-solid fa-paper-plane"></i> Gửi</button>`)
      : (j.contact_phone
        ? `<button class="btn btn-xs btn-zalo" type="button" onclick="copyZaloTemplate('${escapeAttr(j.id)}')"><i class="fa-regular fa-copy"></i> Mẫu Zalo</button>`
        : "");

    return `
      <article class="job-card ${isSel ? "is-selected" : ""} ${alreadySent ? "is-already-sent" : ""}">
        <div class="job-card-top">
          <label class="card-select-check ${isSel ? "checked" : ""}">
            <input type="checkbox" ${isSel ? "checked" : ""} onchange="toggleSelectJob('${escapeAttr(j.id)}')" />
            <span>Chọn</span>
          </label>
          <div class="card-top-badges">
            <span class="mode-pill ${modeCls}">${escapeHtml(j.work_mode || getCategoryLabel(j.category))}</span>
            <span class="fit-pill ${fitCls}">${fit}% Fit</span>
          </div>
        </div>

        <div class="job-card-body">
          <h3 class="job-title">
            <a href="#" onclick="event.preventDefault(); openStudio('${escapeAttr(j.id)}', 'overview')">${escapeHtml(j.title)}</a>
          </h3>
          <div class="job-company-row">
            <span><i class="fa-regular fa-building"></i> ${escapeHtml(j.company)}</span>
            ${renderStatusBadge(status)}
          </div>
          <div class="job-meta-row">
            <span><i class="fa-solid fa-location-dot"></i> ${escapeHtml(j.location || "Remote")}</span>
            <span><i class="fa-solid fa-sack-dollar"></i> ${escapeHtml(j.salary || "Thỏa thuận")}</span>
            <span><i class="fa-solid fa-tag"></i> ${escapeHtml(j.source || "")}</span>
          </div>
          <p class="job-summary-snippet">${escapeHtml(j.summary || "")}</p>
        </div>

        ${contactStrip}

        <div class="job-card-footer">
          <button class="btn btn-xs btn-primary btn-main-studio" type="button" onclick="openStudio('${escapeAttr(j.id)}', '${em || j.contact_phone ? "email" : "cv"}')">
            <i class="fa-solid fa-wand-magic-sparkles"></i> ${j.category === "hr_hunt" ? "Soạn Săn HR & CV" : "Studio & CV"}
          </button>
          ${actionSecondary}
          <a class="btn btn-xs" href="${escapeAttr(applyUrl || "#")}" target="_blank" rel="noopener noreferrer" title="Mở liên kết gốc: ${escapeAttr(applyUrl)}">
            <i class="fa-solid fa-arrow-up-right-from-square"></i>
          </a>
        </div>
      </article>
    `;
  }).join("");

  if (pagBar) {
    pagBar.innerHTML = `
      <span style="font-size:0.8rem; color:#475569;">Hiển thị ${startIdx + 1}–${Math.min(startIdx + slice.length, total)} trên <strong>${total.toLocaleString("en-US")}</strong> cơ hội</span>
      <div class="pagination-btns">
        <button class="btn btn-xs" type="button" ${CURRENT_PAGE <= 1 ? "disabled" : ""} onclick="goCardsPage(1)">« Đầu</button>
        <button class="btn btn-xs" type="button" ${CURRENT_PAGE <= 1 ? "disabled" : ""} onclick="goCardsPage(${CURRENT_PAGE - 1})">‹ Trước</button>
        <span style="font-size:0.8rem; font-weight:700; padding:0 8px;">Trang ${CURRENT_PAGE} / ${totalPages}</span>
        <button class="btn btn-xs" type="button" ${CURRENT_PAGE >= totalPages ? "disabled" : ""} onclick="goCardsPage(${CURRENT_PAGE + 1})">Sau ›</button>
        <button class="btn btn-xs" type="button" ${CURRENT_PAGE >= totalPages ? "disabled" : ""} onclick="goCardsPage(${totalPages})">Cuối »</button>
      </div>
    `;
  }
}

function goCardsPage(p) {
  CURRENT_PAGE = Math.max(1, Number(p) || 1);
  renderCards(getFilteredJobs(getModeFilteredHubJobs()));
  window.scrollTo({ top: 140, behavior: "smooth" });
}

function renderQueue(allJobs) {
  const tbody = document.getElementById("queue-tbody");
  const qCntEl = document.getElementById("tab-count-queue");
  const seenIds = new Set();
  const qJobs = [];
  [...allJobs, ...getModeFilteredVltJobs()].forEach(j => {
    if (!j || !j.id || seenIds.has(j.id)) return;
    if (!matchesGlobalWorkMode(j)) return;
    seenIds.add(j.id);
    const st = getJobState(j.id);
    if (SELECTED_IDS.has(j.id) || VLT_SELECTED_IDS.has(j.id) || ["queued", "approved"].includes(st.status || "")) {
      qJobs.push(j);
    }
  });
  if (qCntEl) qCntEl.textContent = String(qJobs.length);
  if (!tbody) return;

  if (qJobs.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" style="text-align:center; padding:26px; color:#64748b;">Chưa có job nào trong Hàng chờ. Hãy tick "Chọn" trên thẻ việc làm hoặc bấm "Duyệt sẵn sàng gửi" trong Studio.</td></tr>`;
    return;
  }

  tbody.innerHTML = qJobs.slice(0, 200).map(j => {
    const st = getJobState(j.id);
    const em = getEffectiveHrEmail(j, st);
    return `
      <tr>
        <td><strong>${escapeHtml(j.title)}</strong><div style="font-size:0.76rem;color:#64748b;">${escapeHtml(j.company)} • ${escapeHtml(j.source || "")}</div></td>
        <td>${em ? `<code>${escapeHtml(em)}</code>` : (j.contact_phone ? `<span style="color:#0068ff;font-weight:700;">Zalo: ${escapeHtml(j.contact_phone)}</span>` : "Portal")}</td>
        <td>${escapeHtml(j.work_mode || "")}</td>
        <td><strong>${j.fit_score || 75}%</strong></td>
        <td>${renderStatusBadge(st.status || "queued")}</td>
        <td>
          <div style="display:flex; gap:5px;">
            <button class="btn btn-xs btn-primary" type="button" onclick="openStudio('${escapeAttr(j.id)}', 'email')">Studio</button>
            <button class="btn btn-xs" type="button" onclick="removeJobFromQueue('${escapeAttr(j.id)}')">Bỏ</button>
          </div>
        </td>
      </tr>
    `;
  }).join("");
}

function removeJobFromQueue(jobId) {
  SELECTED_IDS.delete(jobId);
  VLT_SELECTED_IDS.delete(jobId);
  if (JOB_STATES[jobId]) {
    JOB_STATES[jobId].status = "new";
    saveState();
    invalidateSentIndex();
  }
  updateSelectionUI();
  renderAll();
}

function renderTracker(allJobs) {
  const tbody = document.getElementById("tracker-tbody");
  if (!tbody) return;
  const rows = [];
  const seenIds = new Set();
  for (const j of [...allJobs, ...getVltJobs()]) {
    if (!j || !j.id || seenIds.has(j.id)) continue;
    seenIds.add(j.id);
    const st = getJobState(j.id);
    if (isJobAlreadySent(j) || (st.status && st.status !== "new")) {
      rows.push({ job: j, st, status: st.status && st.status !== "new" ? st.status : "sent" });
    }
  }

  if (rows.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" style="text-align:center; padding:26px; color:#64748b;">Chưa có lịch sử gửi mới trong phiên trình duyệt này. Mở tab Phản hồi HR hoặc <a href="replies.html">Analytics Dashboard</a> để xem toàn bộ ${Object.keys(SENT_HISTORY.sent_emails || {}).length} email đã gửi từ máy chủ.</td></tr>`;
    return;
  }

  tbody.innerHTML = rows.slice(0, 250).map(({ job, st, status }) => {
    const em = getEffectiveHrEmail(job, st);
    return `
      <tr>
        <td><strong>${escapeHtml(job.title)}</strong><div style="font-size:0.76rem;color:#64748b;">${escapeHtml(job.company)}</div></td>
        <td><code>${escapeHtml(em || job.contact_phone || "-")}</code></td>
        <td>${escapeHtml(getCategoryLabel(job.category))}</td>
        <td>${renderStatusBadge(status)}</td>
        <td style="font-size:0.76rem;">${escapeHtml((st.updatedAt || "").slice(0, 16).replace("T", " "))}</td>
        <td>
          <div style="display:flex; gap:6px; align-items:center;">
            <span style="font-size:0.76rem;color:#475569;">${escapeHtml(st.notes || "")}</span>
            <button class="btn btn-xs" type="button" onclick="openStudio('${escapeAttr(job.id)}', 'overview')">Mở</button>
          </div>
        </td>
      </tr>
    `;
  }).join("");
}

function updateSelectionUI() {
  const cnt = SELECTED_IDS.size;
  const bar = document.getElementById("bulk-floating-bar");
  const txt = document.getElementById("bulk-floating-count");
  const hdrCnt = document.getElementById("hdr-bulk-count");
  if (bar) bar.classList.toggle("visible", cnt > 0);
  if (txt) txt.textContent = `Đã chọn ${cnt} job`;

  if (hdrCnt) {
    const readyCount = cnt > 0
      ? cnt
      : getGlobalUnsentEmailJobsByMode(GLOBAL_WORK_MODE).jobs.length;
    hdrCnt.textContent = String(readyCount.toLocaleString("en-US"));
  }
}

function toggleSelectJob(id) {
  if (SELECTED_IDS.has(id)) SELECTED_IDS.delete(id);
  else SELECTED_IDS.add(id);
  updateSelectionUI();
  const modeJobs = getModeFilteredHubJobs();
  renderCards(getFilteredJobs(modeJobs));
  renderQueue(modeJobs);
}

function toggleSelectCurrentPage() {
  const modeJobs = getModeFilteredHubJobs();
  const filtered = getFilteredJobs(modeJobs);
  const startIdx = (CURRENT_PAGE - 1) * PAGE_SIZE;
  const slice = filtered.slice(startIdx, startIdx + PAGE_SIZE);
  const allSelected = slice.length > 0 && slice.every(j => SELECTED_IDS.has(j.id));
  slice.forEach(j => {
    if (allSelected) SELECTED_IDS.delete(j.id);
    else SELECTED_IDS.add(j.id);
  });
  updateSelectionUI();
  renderCards(filtered);
  renderQueue(modeJobs);
}

function clearSelection() {
  SELECTED_IDS.clear();
  updateSelectionUI();
  renderAll();
}

function renderAll() {
  invalidateSentIndex();
  const allJobs = getAllJobs();
  const modeHubJobs = getModeFilteredHubJobs();
  const counts = computeCategoryCounts(modeHubJobs);
  updateCategoryTriggerBox(counts);
  renderKpis(modeHubJobs);
  updateSelectionUI();
  renderSystemHeroBar();
  updateWorkModeGateCounts();

  if (ACTIVE_VIEW === "cards") renderCards(getFilteredJobs(modeHubJobs));
  else if (ACTIVE_VIEW === "vieclamtot") renderVieclamtotView();
  else if (ACTIVE_VIEW === "youth") renderYouthView();
  else if (ACTIVE_VIEW === "queue") renderQueue(modeHubJobs);
  else if (ACTIVE_VIEW === "radar") renderSourceRadar();
  else if (ACTIVE_VIEW === "tracker") renderTracker(allJobs);
  else if (ACTIVE_VIEW === "replies") renderGmailRepliesView();
}

function switchMainView(viewName) {
  ACTIVE_VIEW = viewName;
  document.querySelectorAll(".nav-tab").forEach(btn => {
    btn.classList.toggle("active", btn.dataset.view === viewName);
  });
  ["cards", "vieclamtot", "youth", "queue", "replies", "radar", "tracker"].forEach(v => {
    const el = document.getElementById(`view-${v}`);
    if (el) el.classList.toggle("hidden", v !== viewName);
  });
  const isYouth = viewName === "youth";
  document.getElementById("system-hero-bar")?.classList.toggle("hidden", isYouth);
  document.querySelector(".kpi-strip")?.classList.toggle("hidden", isYouth);
  const toolbar = document.getElementById("main-toolbar");
  if (toolbar) toolbar.classList.toggle("hidden", viewName !== "cards");
  renderAll();
}

function resetAllFilters() {
  const s = document.getElementById("search-input");
  const m = document.getElementById("filter-market");
  const st = document.getElementById("filter-status");
  const sb = document.getElementById("sort-by");
  if (s) s.value = "";
  if (m) m.value = "all";
  if (st) st.value = "all";
  if (sb) sb.value = "smart";
  ACTIVE_CATEGORY = "all";
  CURRENT_PAGE = 1;
  renderAll();
}

// ============================================================================
// 2,183-SOURCE DISCOVERY RADAR (PAGINATED & CHANNEL FILTERED)
// ============================================================================

function renderExternalReposBar() {
  const chipsWrap = document.getElementById("radar-ext-chips");
  if (!chipsWrap) return;
  const ext = SOURCES_CATALOG.external_repos || {};
  const arj = ext.awesome_remote_job || {};
  const co = ext.career_ops || {};

  const arjChip = `
    <span class="ext-repo-chip" title="Repo: lukasz-madon/awesome-remote-job (${escapeAttr(arj.commit || "")})">
      <span class="ext-repo-dot ${arj.installed ? "" : "off"}"></span>
      <i class="fa-brands fa-github"></i>
      <strong>awesome-remote-job</strong>
      <span>${arj.installed ? `${Number(arj.links_count || 0).toLocaleString("en-US")} nguồn remote (${escapeHtml(arj.commit || "local")})` : "Chưa cài"}</span>
    </span>
  `;
  const coChip = `
    <span class="ext-repo-chip" title="Repo: career-ops-hq/career-ops (${escapeAttr(co.commit || "")})">
      <span class="ext-repo-dot ${co.installed ? "" : "off"}"></span>
      <i class="fa-solid fa-rocket" style="color:#6366f1;"></i>
      <strong>career-ops</strong>
      <span>${co.installed ? `${Number(co.total_boards || 0).toLocaleString("en-US")} ATS boards • ${co.vendors_count || 26} hệ thống (${escapeHtml(co.commit || "local")})` : "Chưa cài"}</span>
    </span>
  `;
  chipsWrap.innerHTML = arjChip + coChip;
}

async function syncExternalReposNow() {
  const btn = document.getElementById("btn-sync-external-repos");
  if (btn) { btn.disabled = true; btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Đang Git Pull...`; }
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/external-repos/sync`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({})
    });
    const data = await resp.json();
    if (!data || !data.ok) {
      showToast("Không đồng bộ được 2 repo: " + (data?.error || "Unknown"));
      return;
    }
    try {
      const catResp = await fetch(`${getBulkMailerBaseUrl()}/data/sources_catalog.json?t=${Date.now()}`);
      const freshCat = await catResp.json();
      if (freshCat && freshCat.sources) {
        SOURCES_CATALOG = freshCat;
      }
    } catch (e) {}
    const pillsWrap = document.getElementById("radar-channel-pills");
    if (pillsWrap) pillsWrap.dataset.built = "";
    renderKpis(getModeFilteredHubJobs());
    renderSourceRadar();
    showToast(`Đã cập nhật ${Number(data.catalog_total || SOURCES_CATALOG.total || 0).toLocaleString("en-US")} nguồn từ Radar + awesome-remote-job + career-ops!`, 4500);
  } catch (err) {
    showToast("Lỗi kết nối server sync repo: " + err.message);
  } finally {
    if (btn) { btn.disabled = false; btn.innerHTML = `<i class="fa-brands fa-github"></i> Sync &amp; Git Pull 2 Repo`; }
  }
}

function renderSourceRadar() {
  const pillsWrap = document.getElementById("radar-channel-pills");
  const grid = document.getElementById("source-radar-grid");
  const pag = document.getElementById("radar-pagination");
  const statsLine = document.getElementById("radar-stats-line");
  const headingEl = document.getElementById("radar-heading-title");
  const regSel = document.getElementById("radar-region-select");
  if (!grid) return;

  renderExternalReposBar();

  const allSources = (SOURCES_CATALOG.sources && SOURCES_CATALOG.sources.length)
    ? SOURCES_CATALOG.sources
    : (HUB_DATA.source_radar || []).map((s, idx) => ({
        id: `rad_${idx}`,
        name: s.name,
        channel: "ats_boards",
        channel_label: s.type || "Portal",
        region: "Global",
        url: normalizeJobUrl(s.url),
        note: s.note || "",
        tags: s.tags || []
      }));

  if (headingEl) {
    headingEl.textContent = `Kho ${allSources.length.toLocaleString("en-US")} Nguồn Tìm Việc, Awesome Remote Job & Career-Ops ATS`;
  }
  if (regSel) {
    const curReg = regSel.value || "ALL";
    const byReg = SOURCES_CATALOG.by_region || {};
    const vnCnt = Number(byReg.VN || 0).toLocaleString("en-US");
    const glCnt = Number(byReg.Global || 0).toLocaleString("en-US");
    regSel.innerHTML = `
      <option value="ALL">Khu vực: Tất cả (${allSources.length.toLocaleString("en-US")})</option>
      <option value="VN">Việt Nam (${vnCnt} nguồn)</option>
      <option value="Global">Quốc tế (${glCnt} nguồn)</option>
    `;
    regSel.value = ["ALL", "VN", "Global"].includes(curReg) ? curReg : "ALL";
  }

  if (pillsWrap && !pillsWrap.dataset.built) {
    const channels = SOURCES_CATALOG.channels || {};
    const byCh = SOURCES_CATALOG.by_channel || {};
    const btns = [
      { k: "all", lbl: "Tất cả", cnt: allSources.length },
      ...Object.entries(channels).map(([k, meta]) => ({
        k,
        lbl: meta.label || k,
        cnt: byCh[k] || 0
      }))
    ];
    pillsWrap.innerHTML = btns.map(b => `
      <button type="button" class="radar-pill ${RADAR_CHANNEL === b.k ? "active" : ""}" onclick="setRadarChannel('${escapeAttr(b.k)}')">
        ${escapeHtml(b.lbl)} <span>(${b.cnt.toLocaleString("en-US")})</span>
      </button>
    `).join("");
    pillsWrap.dataset.built = "1";
  } else if (pillsWrap) {
    pillsWrap.querySelectorAll(".radar-pill").forEach(btn => {
      const oc = btn.getAttribute("onclick") || "";
      btn.classList.toggle("active", oc.includes(`'${RADAR_CHANNEL}'`));
    });
  }

  const q = (document.getElementById("radar-search")?.value || "").trim().toLowerCase();
  const reg = document.getElementById("radar-region-select")?.value || "ALL";

  const filtered = allSources.filter(s => {
    if (RADAR_CHANNEL !== "all" && s.channel !== RADAR_CHANNEL) return false;
    if (reg !== "ALL" && s.region !== reg) return false;
    if (q) {
      const hay = `${s.name} ${s.note} ${s.channel_label} ${(s.tags || []).join(" ")} ${s.url}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  if (statsLine) {
    statsLine.textContent = `Kho ${allSources.length.toLocaleString("en-US")} nguồn quét thực tế (bao gồm awesome-remote-job, career-ops ATS Registry, vn.linkedin.com, FB Groups, X, Threads, Forums, Săn HR). Khớp bộ lọc: ${filtered.length.toLocaleString("en-US")} nguồn.`;
  }

  const totalPages = Math.max(1, Math.ceil(filtered.length / RADAR_PAGE_SIZE));
  if (RADAR_PAGE > totalPages) RADAR_PAGE = totalPages;
  if (RADAR_PAGE < 1) RADAR_PAGE = 1;
  const start = (RADAR_PAGE - 1) * RADAR_PAGE_SIZE;
  const slice = filtered.slice(start, start + RADAR_PAGE_SIZE);

  grid.innerHTML = slice.map(s => {
    const cleanUrl = normalizeJobUrl(s.url);
    return `
      <div class="radar-card">
        <div style="display:flex; justify-content:space-between; align-items:center; gap:6px;">
          <span class="chip-info">${escapeHtml(s.channel_label || s.channel)}</span>
          <span class="chip-info">${escapeHtml(s.region || "Global")}</span>
        </div>
        <strong style="font-size:0.88rem; color:#0f172a;">${escapeHtml(s.name)}</strong>
        <div style="font-size:0.76rem; color:#64748b; flex:1;">${escapeHtml(s.note || "")}</div>
        <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-top:4px;">
          <span style="font-size:0.71rem; color:#64748b; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${escapeHtml(formatShortUrl(cleanUrl))}</span>
          <a href="${escapeAttr(cleanUrl)}" target="_blank" rel="noopener noreferrer" class="btn btn-xs btn-primary">Mở nguồn ↗</a>
        </div>
      </div>
    `;
  }).join("");

  if (pag) {
    pag.innerHTML = `
      <span style="font-size:0.8rem; color:#475569;">Nguồn ${start + 1}–${Math.min(start + slice.length, filtered.length)} / ${filtered.length.toLocaleString("en-US")}</span>
      <div class="pagination-btns">
        <button class="btn btn-xs" type="button" ${RADAR_PAGE <= 1 ? "disabled" : ""} onclick="goRadarPage(1)">« Đầu</button>
        <button class="btn btn-xs" type="button" ${RADAR_PAGE <= 1 ? "disabled" : ""} onclick="goRadarPage(${RADAR_PAGE - 1})">‹ Trước</button>
        <span style="font-size:0.8rem; font-weight:700; padding:0 8px;">Trang ${RADAR_PAGE}/${totalPages}</span>
        <button class="btn btn-xs" type="button" ${RADAR_PAGE >= totalPages ? "disabled" : ""} onclick="goRadarPage(${RADAR_PAGE + 1})">Sau ›</button>
        <button class="btn btn-xs" type="button" ${RADAR_PAGE >= totalPages ? "disabled" : ""} onclick="goRadarPage(${totalPages})">Cuối »</button>
      </div>
    `;
  }
}

function setRadarChannel(ch) {
  RADAR_CHANNEL = ch || "all";
  RADAR_PAGE = 1;
  renderSourceRadar();
}

function goRadarPage(p) {
  RADAR_PAGE = Math.max(1, Number(p) || 1);
  renderSourceRadar();
}

// ============================================================================
// STUDIO MODAL: MATCH ANALYSIS, A4 CV BUILDER, COVER LETTER, EMAIL / ZALO / .EML
// ============================================================================

function openStudio(jobId, initialTab = "overview") {
  const job = ensureJobEnriched(findJobById(jobId));
  if (!job) return;
  CURRENT_JOB_ID = jobId;
  const st = getJobState(jobId);

  const isVi = (job.market === "Vietnam") && ((job.lang || "VI/EN") !== "EN");
  CURRENT_CV_LANG = st.customCvLang || (isVi ? "vi" : "en");
  CURRENT_CL_LANG = isVi ? "vi" : "en";
  CURRENT_EMAIL_CV_LANG = getMatchedCvLang(job, st);

  const applyUrl = normalizeJobUrl(job.apply_url);
  document.getElementById("st-title").textContent = job.title || "Studio Ứng Tuyển";
  document.getElementById("st-subtitle").textContent = `${job.company} • ${job.location} • ${job.work_mode} • Fit ${job.fit_score || 75}%`;
  const hdrLink = document.getElementById("st-header-job-link");
  if (hdrLink) hdrLink.href = applyUrl || "#";
  const origLink = document.getElementById("st-orig-link");
  if (origLink) origLink.href = applyUrl || "#";

  const atsBox = document.getElementById("st-ats-reverse-wrap");
  if (atsBox && job.ats_profile) {
    const p = job.ats_profile;
    atsBox.innerHTML = `
      <div class="ats-coverage-box">
        <div class="ats-coverage-head">
          <span class="ats-vendor-pill"><i class="fa-solid fa-microchip"></i> ${escapeHtml(p.vendor)}</span>
          <span class="ats-tier-badge">${escapeHtml(p.tier)}</span>
        </div>
        <div class="ats-buckets-grid">
          <div class="ats-bucket exact">
            <div class="ats-bucket-title">Khớp trực tiếp (${(p.exact_hits || []).length})</div>
            <div>${(p.exact_hits || []).map(k => `<span class="ats-kw-pill">${escapeHtml(k)}</span>`).join("")}</div>
          </div>
          <div class="ats-bucket supported">
            <div class="ats-bucket-title">Bổ trợ hồ sơ (${(p.supported_hits || []).length})</div>
            <div>${(p.supported_hits || []).map(k => `<span class="ats-kw-pill">${escapeHtml(k)}</span>`).join("")}</div>
          </div>
          <div class="ats-bucket gap">
            <div class="ats-bucket-title">Điểm lưu ý trung thực</div>
            <div>${(p.gap_keywords || []).map(k => `<span class="ats-kw-pill">${escapeHtml(k)}</span>`).join("")}</div>
          </div>
        </div>
      </div>
    `;
  }

  const dimsWrap = document.getElementById("st-dimensions");
  if (dimsWrap) {
    const dims = job.dimensions || { "UEH & Kiến thức ngành": 82, "Ngoại ngữ IELTS 6.0": 85, "Tin học & Data (MOS/SQL)": 84, "Kinh nghiệm CLB & Sự kiện": 80, "Tự động hóa AI": 88 };
    dimsWrap.innerHTML = Object.entries(dims).map(([k, v]) => `
      <div class="dim-row">
        <div class="dim-label"><span>${escapeHtml(k)}</span><span>${v}%</span></div>
        <div class="dim-bar-bg"><div class="dim-bar-fill" style="width:${Math.min(100, Number(v) || 75)}%"></div></div>
      </div>
    `).join("");
  }

  const evWrap = document.getElementById("st-evidence");
  if (evWrap) {
    const ev = job.matched_evidence || ["Sinh viên song ngành UEH • IELTS 6.0 • MOS Expert • Google Data Analytics"];
    evWrap.innerHTML = ev.map(x => `<li style="margin-bottom:4px;">${escapeHtml(x)}</li>`).join("");
  }
  const atsSum = document.getElementById("st-ats-summary");
  if (atsSum) {
    atsSum.style.whiteSpace = "pre-wrap";
    atsSum.textContent = job.full_desc || job.summary || "";
  }
  const gapEl = document.getElementById("st-gap");
  if (gapEl) gapEl.textContent = job.honest_gap || "Kiểm tra ca làm việc / múi giờ trước khi gửi.";
  const critWrap = document.getElementById("st-critique");
  if (critWrap) {
    critWrap.innerHTML = (job.recruiter_critique || ["Tin thật đã kiểm duyệt kênh liên hệ."]).map(x => `<li>${escapeHtml(x)}</li>`).join("");
  }

  const stSel = document.getElementById("st-status-select");
  if (stSel) stSel.value = st.status || (isJobAlreadySent(job) ? "sent" : "new");
  const notesEl = document.getElementById("st-notes");
  if (notesEl) notesEl.value = st.notes || "";

  // CV tab + CL tab + Email/Zalo tab
  renderTailoredCV();
  renderCoverLetterPane();
  populateEmailTab(job, st);

  switchStudioTabByName(initialTab === "fit" ? "overview" : initialTab);
  document.getElementById("studio-backdrop")?.classList.add("open");
}

function closeStudio() {
  document.getElementById("studio-backdrop")?.classList.remove("open");
}

function switchStudioTabByName(tabName) {
  document.querySelectorAll(".studio-tab").forEach(b => b.classList.toggle("active", b.dataset.tab === tabName));
  document.querySelectorAll(".tab-pane").forEach(p => p.classList.toggle("active", p.id === `pane-${tabName}`));
}

function renderTailoredCV() {
  const job = ensureJobEnriched(findJobById(CURRENT_JOB_ID));
  const box = document.getElementById("cv-a4-container");
  if (!job || !box) return;
  const cand = HUB_DATA.candidate || {};
  const t = job.tailored;
  const isEn = CURRENT_CV_LANG === "en";

  document.getElementById("cv-lang-en")?.classList.toggle("btn-primary", isEn);
  document.getElementById("cv-lang-vi")?.classList.toggle("btn-primary", !isEn);
  document.getElementById("cv-tpl-visual-btn")?.classList.toggle("btn-primary", CURRENT_CV_TEMPLATE === "visual");
  document.getElementById("cv-tpl-ats-btn")?.classList.toggle("btn-primary", CURRENT_CV_TEMPLATE === "ats");

  const orderedProjects = (t.project_order || ["ai_automation", "stock_bot", "hurea_hub", "vndeer"])
    .map(pid => (cand.projects || {})[pid])
    .filter(Boolean);

  const summaryTxt = cleanAiSignsText(isEn ? t.cv_summary_en : t.cv_summary_vi);
  const expBullets = isEn
    ? [
        "Bond & Benefit Team Leader at UEH Human Resources Apprentices Club (2025-2026): organized member bonding & internal events for 60+ members.",
        "Member of Green Youth Lab, YAI (UNICEF) & Airlangga Exchange: completed Sustainable Business & ESG Law coursework.",
        "Built Google Sheets + n8n/Python workflow reducing manual screening and data lookup for student projects."
      ]
    : [
        "Leader team Bond & Benefit tại CLB Chuyên viên Nhân sự Tập sự UEH (2025-2026): điều phối teambuilding & sự kiện nội bộ 60+ thành viên.",
        "Thành viên Green Youth Lab, YAI (UNICEF) & trao đổi Universitas Airlangga: Kinh doanh bền vững & Luật môi trường.",
        "Tự xây dựng công cụ Excel / Python & n8n giúp tự động hóa tổng hợp số liệu chứng khoán và quản lý công việc."
      ];

  const showWa = (job.market || "") !== "Vietnam" || isEn;
  const phoneHtml = showWa
    ? `<span><i class="fa-brands fa-whatsapp"></i> WhatsApp: ${CANDIDATE_WA}</span>`
    : `<span><i class="fa-solid fa-phone"></i> ${CANDIDATE_PHONE}</span>`;

  const projectsHtml = orderedProjects.slice(0, 2).map(p => `
    <div style="margin-bottom:7px;">
      <strong style="color:#0f172a;">${escapeHtml(cleanAiSignsText(isEn ? p.title_en : p.title_vi))}</strong><br>
      <span style="color:#334155;font-size:12px;">${escapeHtml(cleanAiSignsText(isEn ? p.proof_en : p.proof_vi))}</span>
    </div>
  `).join("") || (isEn
    ? "<div><strong>AI & Automation Portfolio</strong><br><span style='font-size:12px;'>Automated workflow tools & equity screener published on portfolio.</span></div>"
    : "<div><strong>Dự án AI Automation & Dữ liệu UEH</strong><br><span style='font-size:12px;'>Công cụ tự động hóa lọc tin và phân tích bảng biểu.</span></div>");

  box.className = CURRENT_CV_TEMPLATE === "ats" ? "a4-sheet cv-tpl-ats" : "a4-sheet cv-tpl-visual";
  box.innerHTML = `
    <div class="cv-top-banner">
      <img src="assets/avatar.jpg" alt="Phuc Nguyen" class="cv-photo">
      <div style="flex:1;">
        <h1 class="cv-name" contenteditable="true">${isEn ? "PHUC NGUYEN" : "PHÚC NGUYỄN"}</h1>
        <div class="cv-contact-bar" contenteditable="true">
          ${phoneHtml}
          <span><i class="fa-solid fa-envelope"></i> ${escapeHtml(getActiveSenderEmail())}</span>
          <span><i class="fa-solid fa-globe"></i> <a href="${PORTFOLIO_URL}" target="_blank" style="color:inherit;text-decoration:underline;">Portfolio</a></span>
        </div>
      </div>
    </div>
    <div class="cv-inner">
      <div class="cv-quote" contenteditable="true">“${escapeHtml(summaryTxt)}”</div>
      <div class="cv-section-h">EDUCATION</div>
      <div contenteditable="true">
        <div class="cv-row-2col"><div><strong>${isEn ? "University of Economics HCMC" : "Đại học Kinh Tế TP.HCM (UEH)"}</strong></div><div>${isEn ? "Dual Major: Stock Market & International Business" : "Song ngành Thị trường Chứng khoán & Kinh doanh Quốc tế"}</div></div>
        <div class="cv-row-2col"><div><strong>Universitas Airlangga</strong></div><div>${isEn ? "Exchange Program: Sustainable Business & Environmental Law" : "Trao đổi: Kinh doanh bền vững & Luật môi trường"}</div></div>
      </div>
      <div class="cv-section-h">EXPERIENCE</div>
      <ul class="cv-bullets" contenteditable="true">${expBullets.map(b => `<li>${escapeHtml(b)}</li>`).join("")}</ul>
      <div class="cv-section-h">AWARDS</div>
      <div contenteditable="true">
        <div class="cv-row-2col"><div><strong>5/2025</strong></div><div>${isEn ? "Second Prize - Provincial Youth Innovation Contest" : "Giải nhì Sáng tạo Thanh thiếu niên cấp Tỉnh"}</div></div>
        <div class="cv-row-2col"><div><strong>12/2024</strong></div><div>${isEn ? "Second Prize - Central Vietnam Green Innovation Contest" : "Giải nhì Sáng tạo Xanh toàn miền Trung"}</div></div>
        <div class="cv-row-2col"><div><strong>8/2025</strong></div><div>${isEn ? "Top 25 High School Track - Samsung Solve For Tomorrow" : "Top 25 bảng THPT - Samsung Solve For Tomorrow"}</div></div>
      </div>
      <div class="cv-bottom-3col">
        <div>
          <div class="cv-section-h" style="margin-top:4px;">PROJECTS</div>
          <div contenteditable="true">${projectsHtml}</div>
        </div>
        <div>
          <div class="cv-section-h" style="margin-top:4px;">CERTIFICATE</div>
          <ul class="cv-bullets" style="margin-left:16px;" contenteditable="true">
            <li>IELTS 6.0</li>
            <li>MOS Expert</li>
            <li>Google Data Analytics</li>
            <li>ESG in Business &amp; Law</li>
            <li>Foundations of Project Management</li>
          </ul>
        </div>
        <div style="text-align:center;">
          <div class="cv-section-h" style="margin-top:4px;min-width:110px;">PORTFOLIO</div>
          <a href="${PORTFOLIO_URL}" target="_blank" style="display:inline-block;margin-top:4px;">
            <img src="assets/portfolio_qr.png" alt="Portfolio QR" style="width:88px;height:88px;object-fit:contain;display:block;margin:0 auto;">
          </a>
        </div>
      </div>
    </div>
  `;
  updateAiBanner("cv-ai-status", box.innerText || "");
}

function renderCoverLetterPane() {
  const job = ensureJobEnriched(findJobById(CURRENT_JOB_ID));
  const ta = document.getElementById("cl-textarea");
  if (!job || !ta) return;
  const st = getJobState(job.id);
  const isEn = CURRENT_CL_LANG === "en";
  document.getElementById("cl-lang-en")?.classList.toggle("btn-primary", isEn);
  document.getElementById("cl-lang-vi")?.classList.toggle("btn-primary", !isEn);
  const raw = st.customCl || (isEn ? job.tailored.cl_en : job.tailored.cl_vi);
  ta.value = cleanAiSignsText(raw);
  const printSheet = document.getElementById("print-cl-sheet");
  if (printSheet) printSheet.textContent = ta.value;
  updateAiBanner("cl-ai-banner", ta.value);
}

function populateEmailTab(job, st) {
  const applyUrl = normalizeJobUrl(job.apply_url);
  const urlEl = document.getElementById("em-top-job-url");
  const topLink = document.getElementById("em-top-job-link");
  const portalLink = document.getElementById("em-portal-link");
  if (urlEl) urlEl.textContent = applyUrl || job.source || "-";
  if (topLink) topLink.href = applyUrl || "#";
  if (portalLink) {
    portalLink.href = applyUrl || "#";
    portalLink.classList.toggle("hidden", !applyUrl);
  }

  // Zalo Box
  const zaloBox = document.getElementById("em-zalo-box");
  if (zaloBox) {
    if (job.contact_phone) {
      zaloBox.classList.remove("hidden");
      document.getElementById("em-zalo-phone-text").textContent = job.contact_phone;
      document.getElementById("em-zalo-chat-link").href = getZaloLinkForJob(job) || "#";
      document.getElementById("em-zalo-preview").value = (job.tailored && job.tailored.zalo_message) || "";
    } else {
      zaloBox.classList.add("hidden");
    }
  }

  const em = getEffectiveHrEmail(job, st);
  const toEl = document.getElementById("em-to");
  const hintEl = document.getElementById("em-source-hint");
  if (toEl) toEl.value = em;
  if (hintEl) {
    if (em && job.hr_email_verified !== false) {
      hintEl.textContent = `Đã xác thực DNS MX (${job.hr_email_mx || "Clean MX"}) • Đã lọc anti-bounce.`;
      hintEl.style.color = "#059669";
    } else if (em) {
      hintEl.textContent = "Server sẽ kiểm tra MX & Blocklist trước khi gửi.";
      hintEl.style.color = "#0284c7";
    } else if (job.contact_phone) {
      hintEl.textContent = "Tin này dùng SĐT / Zalo (ở trên) và không công khai email.";
      hintEl.style.color = "#0068ff";
    } else {
      hintEl.textContent = "Job nộp qua Portal / Link gốc (nhập email HR thủ công nếu bạn tìm được thêm).";
      hintEl.style.color = "#64748b";
    }
  }

  const isVi = getMatchedCvLang(job, st) === "vi";
  const t = job.tailored || {};
  const subjEl = document.getElementById("em-subject");
  const styleEl = document.getElementById("em-subject-style");
  const bodyEl = document.getElementById("em-body");
  if (subjEl) subjEl.value = getEffectiveEmailSubject(job, st);
  if (styleEl) styleEl.textContent = (st && st.userEditedSubject) ? "Đã chỉnh thủ công" : "Chuẩn Bắt Buộc";
  if (bodyEl) bodyEl.value = cleanAiSignsText(st.customBody || (isVi ? (t.email_body_vi || t.email_body || t.email_body_en) : (t.email_body_en || t.email_body || t.email_body_vi)) || "");
  updateAiBanner("em-ai-banner", (subjEl?.value || "") + "\n" + (bodyEl?.value || ""));
  renderEmailCvAttachmentCard();
}

function renderEmailCvAttachmentCard() {
  const meta = getCvMetaByLang(CURRENT_EMAIL_CV_LANG);
  document.getElementById("em-cv-lang-en")?.classList.toggle("btn-primary", CURRENT_EMAIL_CV_LANG === "en");
  document.getElementById("em-cv-lang-vi")?.classList.toggle("btn-primary", CURRENT_EMAIL_CV_LANG === "vi");
  const badge = document.getElementById("em-cv-match-badge");
  const fname = document.getElementById("em-cv-file-name");
  const fsub = document.getElementById("em-cv-file-sub");
  const dl = document.getElementById("em-cv-download-link");
  const img = document.getElementById("em-cv-inline-img");
  if (badge) badge.textContent = meta.label;
  if (fname) fname.textContent = meta.file;
  if (fsub) fsub.textContent = `Đường dẫn: ${meta.pdfPath}`;
  if (dl) dl.href = meta.pdfPath;
  if (img) img.src = meta.pngPath;
}

function copyZaloTemplate(jobId) {
  const job = ensureJobEnriched(findJobById(jobId));
  if (!job) return;
  const txt = (job.tailored && job.tailored.zalo_message) || "";
  navigator.clipboard?.writeText(txt).then(() => {
    showToast(`Đã copy mẫu tin nhắn Zalo cho ${job.company} (${job.contact_phone || ""})!`);
  }).catch(() => showToast("Hãy mở Studio để copy mẫu Zalo."));
}

async function downloadCurrentJobEml() {
  if (!CURRENT_JOB_ID) return;
  const job = ensureJobEnriched(findJobById(CURRENT_JOB_ID));
  const st = getJobState(CURRENT_JOB_ID);
  const to = (document.getElementById("em-to")?.value || "").trim() || getEffectiveHrEmail(job, st);
  const subj = document.getElementById("em-subject")?.value || "";
  const body = document.getElementById("em-body")?.value || "";
  const meta = getCvMetaByLang(CURRENT_EMAIL_CV_LANG);

  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/download-eml`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        sender_email: getActiveSenderEmail(),
        sender_name: CANDIDATE_NAME,
        to,
        subject: subj,
        body,
        attach_cv: meta.lang,
        lang: meta.lang
      })
    });
    if (resp.ok) {
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${(job?.company || "application").replace(/[^a-zA-Z0-9_-]/g, "_").slice(0, 30)}_${meta.lang.toUpperCase()}.eml`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      showToast(`Đã tải file nháp .EML kèm sẵn ${meta.file}!`);
      return;
    }
  } catch (e) {}

  try {
    const pdfResp = await fetch(meta.pdfPath);
    const buf = await pdfResp.arrayBuffer();
    const bytes = new Uint8Array(buf);
    let bin = "";
    for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    const b64 = btoa(bin).replace(/(.{76})/g, "$1\r\n");
    const boundary = "----=_TKJobHubBoundary_" + Date.now();
    const eml = [
      `From: ${CANDIDATE_NAME} <${getActiveSenderEmail()}>`,
      `To: ${to}`,
      `Subject: =?UTF-8?B?${btoa(unescape(encodeURIComponent(subj)))}?=`,
      `X-Unsent: 1`,
      `MIME-Version: 1.0`,
      `Content-Type: multipart/mixed; boundary="${boundary}"`,
      ``,
      `--${boundary}`,
      `Content-Type: text/plain; charset="utf-8"`,
      `Content-Transfer-Encoding: 8bit`,
      ``,
      body,
      ``,
      `--${boundary}`,
      `Content-Type: application/pdf; name="${meta.file}"`,
      `Content-Disposition: attachment; filename="${meta.file}"`,
      `Content-Transfer-Encoding: base64`,
      ``,
      b64,
      `--${boundary}--`,
      ``
    ].join("\r\n");
    const blob = new Blob([eml], { type: "message/rfc822" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${(job?.company || "application").replace(/[^a-zA-Z0-9_-]/g, "_").slice(0, 30)}_${meta.lang.toUpperCase()}.eml`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    showToast(`Đã tải file nháp .EML kèm ${meta.file}!`);
  } catch (err) {
    showToast("Không tạo được file .EML offline; hãy dùng nút Tải PDF CV.");
  }
}

async function sendSingleJobDirectly() {
  if (!CURRENT_JOB_ID) return;
  const job = ensureJobEnriched(findJobById(CURRENT_JOB_ID));
  const to = (document.getElementById("em-to")?.value || "").trim();
  const subject = (document.getElementById("em-subject")?.value || "").trim() || formatApplicationSubject(job);
  const body = (document.getElementById("em-body")?.value || "").trim();
  if (!to || !to.includes("@")) {
    showToast("Chưa có địa chỉ Email HR người nhận hợp lệ.");
    return;
  }
  if (isJobAlreadySent(job) || isEmailAlreadySent(to)) {
    showToast("Email / Tin này đã được gửi trước đó (đồng bộ toàn hệ thống) — nguyên tắc KHÔNG gửi trùng!", 4500);
    return;
  }
  const activeAcc = getActiveAccount();
  if (!activeAcc || !activeAcc.has_password) {
    showToast("Vui lòng thêm Gmail & App Password trong Quản lý Tài khoản trước khi gửi!");
    openAccountsModal(false);
    return;
  }
  if (!confirm(`Gửi trực tiếp CV từ Gmail ${activeAcc.email} tới ${to}?`)) return;

  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/bulk-send`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        mode: "live",
        account_id: activeAcc.id,
        auto_rotate_on_quota: true,
        attach_cv: CURRENT_EMAIL_CV_LANG,
        delay_sec: 0,
        reuse_session: true,
        close_after: true,
        verify_before_send: true,
        fast_send: false,
        reset_control: true,
        items: [{
          id: job.id,
          title: job.title,
          company: job.company,
          to,
          subject,
          body,
          lang: CURRENT_EMAIL_CV_LANG,
          is_part_time: isPartTimeJob(job),
          apply_url: normalizeJobUrl(job.apply_url)
        }]
      })
    });
    const data = await resp.json();
    const r = (data.results || [])[0] || {};
    if (data.quota_exceeded || r.quota_exceeded) {
      showToast(`Gmail ${activeAcc.email} đã hết hạn mức! Vui lòng chuyển Gmail khác.`, 5000);
      openAccountsModal(false);
      return;
    }
    if (r.status === "sent") {
      markJobSentAcrossSystem(job, to, subject, body);
      loadAccountsState(true);
      renderAll();
      showToast(`Đã gửi thành công tới ${to} & đồng bộ toàn hệ thống!`);
    } else if (r.status === "skipped_already_sent" || r.status === "skipped_duplicate_email") {
      markJobSentAcrossSystem(job, to, subject, body);
      renderAll();
      showToast("Email / Job này đã được gửi trước đó (đồng bộ toàn hệ thống)!");
    } else {
      showToast(`Không gửi được: ${r.detail || r.status}`, 5000);
    }
  } catch (err) {
    showToast("Lỗi kết nối server Gmail: " + err.message);
  }
}

// ============================================================================
// BULK EMAIL SENDER WITH MULTI-ACCOUNT QUOTA RECOVERY
// ============================================================================

function getCombinedSystemJobsPool() {
  const seen = new Set();
  const out = [];
  getAllJobs().forEach(j => {
    if (j && j.id && !seen.has(j.id)) { seen.add(j.id); out.push(j); }
  });
  getVltJobs().forEach(j => {
    if (j && j.id && !seen.has(j.id)) { seen.add(j.id); out.push(j); }
  });
  return out;
}

function dedupeUnsentEmailJobs(rawJobs, { partTimeOnly = false, workMode = null } = {}) {
  const activeMode = ["part_time", "full_time", "all"].includes(workMode)
    ? workMode
    : (partTimeOnly ? "part_time" : "all");
  const stats = {
    rawCount: rawJobs.length,
    nonPartTimeSkipped: 0,
    workModeSkipped: 0,
    alreadySentSkipped: 0,
    dupEmailSkipped: 0,
    missingEmailSkipped: 0
  };
  const candidates = [];
  for (const j of rawJobs) {
    if (!j) continue;
    const em = getEffectiveHrEmail(j, JOB_STATES[j.id]);
    if (!em || !em.includes("@")) {
      stats.missingEmailSkipped++;
      continue;
    }
    if (activeMode === "part_time" && !isPartTimeJob(j)) {
      stats.nonPartTimeSkipped++;
      stats.workModeSkipped++;
      continue;
    }
    if (activeMode === "full_time" && isPartTimeJob(j)) {
      stats.workModeSkipped++;
      continue;
    }
    if (isJobAlreadySent(j) || isEmailAlreadySent(em)) {
      stats.alreadySentSkipped++;
      continue;
    }
    candidates.push(j);
  }

  // Prefer higher fit_score (and Part-time first when mixed) so best record wins per email
  candidates.sort((a, b) => {
    const ptDiff = (isPartTimeJob(b) ? 1 : 0) - (isPartTimeJob(a) ? 1 : 0);
    if (activeMode === "all" && ptDiff !== 0) return ptDiff;
    return Number(b.fit_score || 0) - Number(a.fit_score || 0);
  });

  const seenEmails = new Set();
  const uniqueJobs = [];
  for (const j of candidates) {
    const emLow = getEffectiveHrEmail(j, JOB_STATES[j.id]).toLowerCase();
    if (seenEmails.has(emLow)) {
      stats.dupEmailSkipped++;
      continue;
    }
    seenEmails.add(emLow);
    uniqueJobs.push(j);
  }
  return { jobs: uniqueJobs, stats };
}

function getGlobalUnsentEmailJobsByMode(mode = "all") {
  return dedupeUnsentEmailJobs(getCombinedSystemJobsPool(), { workMode: mode });
}

function getGlobalUnsentPartTimeEmailJobs() {
  return getGlobalUnsentEmailJobsByMode("part_time").jobs;
}

function getGlobalUnsentFullTimeEmailJobs() {
  return getGlobalUnsentEmailJobsByMode("full_time").jobs;
}

function getGlobalUnsentAllSystemEmailJobs() {
  return getGlobalUnsentEmailJobsByMode("all").jobs;
}

function getBulkJobsListWithStats() {
  const combined = getCombinedSystemJobsPool();
  const byId = new Map(combined.map(j => [j.id, j]));
  let pool;
  if (REMAINING_BULK_IDS.length > 0) {
    pool = REMAINING_BULK_IDS.map(id => byId.get(id)).filter(Boolean);
  } else if (BULK_ALL_SYSTEM || BULK_WORK_MODE_FILTER !== "all") {
    // System-wide or work-mode send ALWAYS scans every aggregated VN + Global source without any slice cap
    pool = combined;
  } else if (BULK_QUEUE_IDS.length > 0) {
    pool = BULK_QUEUE_IDS.map(id => byId.get(id)).filter(Boolean);
  } else if (SELECTED_IDS.size > 0) {
    pool = Array.from(SELECTED_IDS).map(id => byId.get(id)).filter(Boolean);
  } else {
    pool = combined;
  }

  const deduped = dedupeUnsentEmailJobs(pool, { workMode: BULK_WORK_MODE_FILTER });
  return {
    jobs: deduped.jobs.map(ensureJobEnriched),
    stats: deduped.stats
  };
}

function getBulkJobsList() {
  return getBulkJobsListWithStats().jobs;
}

function quickQueueAndOpenBulk(jobId) {
  const job = findJobById(jobId);
  if (job) {
    const em = getEffectiveHrEmail(job, getJobState(jobId));
    if (isJobAlreadySent(job) || isEmailAlreadySent(em)) {
      showToast("Email / Tin này đã được gửi trước đó (đồng bộ toàn hệ thống)!");
      return;
    }
  }
  if (String(jobId || "").startsWith("vlt_")) {
    VLT_SELECTED_IDS.add(jobId);
    updateVltSelectionUI();
    openBulkModal([jobId]);
    return;
  }
  SELECTED_IDS.add(jobId);
  updateSelectionUI();
  openBulkModal([jobId]);
}

function openBulkModal(presetIds = null, options = {}) {
  const opts = (options && typeof options === "object" && !options.target) ? options : {};
  const explicitIds = Array.isArray(presetIds) ? presetIds : null;
  BULK_ALL_SYSTEM = Boolean(opts.allSystem);

  if (opts.workMode && ["part_time", "full_time", "all"].includes(opts.workMode)) {
    BULK_WORK_MODE_FILTER = opts.workMode;
  } else if (opts.partTimeOnly) {
    BULK_WORK_MODE_FILTER = "part_time";
  } else if (explicitIds) {
    BULK_WORK_MODE_FILTER = "all";
  } else {
    BULK_WORK_MODE_FILTER = GLOBAL_WORK_MODE;
  }

  if (explicitIds) {
    BULK_QUEUE_IDS = [...explicitIds];
  } else if (!BULK_ALL_SYSTEM && BULK_WORK_MODE_FILTER === "all" && SELECTED_IDS.size > 0) {
    BULK_QUEUE_IDS = Array.from(SELECTED_IDS);
  } else {
    BULK_QUEUE_IDS = [];
  }
  REMAINING_BULK_IDS = [];
  document.getElementById("bulk-quota-alert")?.classList.add("hidden");
  document.getElementById("btn-bulk-resume-remaining")?.classList.add("hidden");
  loadAccountsState(true);
  checkLocalMailerHealth(true);
  renderBulkTable();
  document.getElementById("bulk-backdrop")?.classList.add("open");
}

async function openSendAllSystemMail(forceMode = null) {
  showToast("Đang tổng hợp toàn bộ nguồn & đồng bộ lịch sử đã gửi...", 2500);
  await Promise.all([checkLocalMailerHealth(true), loadVieclamtotData(true)]);
  const mode = (typeof forceMode === "string" && ["all", "part_time", "full_time"].includes(forceMode))
    ? forceMode
    : GLOBAL_WORK_MODE;
  openBulkModal(null, { allSystem: true, workMode: mode });
  const { jobs, stats } = getBulkJobsListWithStats();
  appendBulkLog(
    `[GỬI TOÀN BỘ HỆ THỐNG • ${getWorkModeLabel(mode).toUpperCase()}] Quét ${stats.rawCount.toLocaleString("en-US")} job từ toàn bộ nguồn tổng hợp • ` +
    `Khóa cứng ${stats.alreadySentSkipped} mail đã gửi + gộp ${stats.dupEmailSkipped} mail trùng → ` +
    `Sẵn sàng gửi mới ${jobs.length.toLocaleString("en-US")} email duy nhất!`
  );
  if (jobs.length === 0) {
    showToast(`Không còn email mới chưa gửi trong chế độ ${getWorkModeLabel(mode)} (mọi mail đã gửi trước đó đều đã được khóa)!`, 4500);
  }
}

function setBulkWorkModeFilter(mode) {
  if (BULK_SEND_STATE.running) {
    showToast("Đang chạy gửi hàng loạt. Vui lòng tạm dừng hoặc dừng trước khi đổi bộ lọc!");
    return;
  }
  const next = ["part_time", "full_time", "all"].includes(mode) ? mode : "all";
  BULK_WORK_MODE_FILTER = next;
  BULK_ALL_SYSTEM = true;
  BULK_QUEUE_IDS = [];
  REMAINING_BULK_IDS = [];
  renderBulkTable();
  const cnt = getBulkJobsList().length;
  appendBulkLog(`[PHẠM VI HỆ THỐNG] Chuyển sang: ${getWorkModeLabel(next)} (${cnt.toLocaleString("en-US")} email duy nhất chưa gửi).`);
}

function closeBulkModal() {
  document.getElementById("bulk-backdrop")?.classList.remove("open");
}

function renderBulkTable(statusMap = {}) {
  const tbody = document.getElementById("bulk-table-tbody");
  if (!tbody) return;
  const { jobs, stats } = getBulkJobsListWithStats();

  const allAvail = getGlobalUnsentEmailJobsByMode("all").jobs.length;
  const ptAvail = getGlobalUnsentEmailJobsByMode("part_time").jobs.length;
  const ftAvail = getGlobalUnsentEmailJobsByMode("full_time").jobs.length;

  const ptBar = document.getElementById("bulk-parttime-bar");
  const allBtn = document.getElementById("btn-bulk-wm-all");
  const ptBtn = document.getElementById("btn-bulk-wm-pt");
  const ftBtn = document.getElementById("btn-bulk-wm-ft");
  const liveBtn = document.getElementById("btn-bulk-live");
  const dedupeSummary = document.getElementById("bulk-dedupe-summary");

  if (ptBar) ptBar.classList.toggle("is-active", BULK_WORK_MODE_FILTER !== "all" || BULK_ALL_SYSTEM);
  if (allBtn) {
    allBtn.className = BULK_WORK_MODE_FILTER === "all" ? "btn btn-success btn-sm" : "btn btn-sm";
    allBtn.innerHTML = `<i class="fa-solid fa-globe"></i> Toàn Bộ Hệ Thống (<span id="bulk-wm-all-count">${allAvail.toLocaleString("en-US")}</span> mail)`;
  }
  if (ptBtn) {
    ptBtn.className = BULK_WORK_MODE_FILTER === "part_time" ? "btn btn-success btn-sm" : "btn btn-warning btn-sm";
    ptBtn.innerHTML = `<i class="fa-solid fa-clock"></i> Chỉ Part-Time (<span id="bulk-parttime-avail-count">${ptAvail.toLocaleString("en-US")}</span> mail)`;
  }
  if (ftBtn) {
    ftBtn.className = BULK_WORK_MODE_FILTER === "full_time" ? "btn btn-success btn-sm" : "btn btn-primary btn-sm";
    ftBtn.innerHTML = `<i class="fa-solid fa-briefcase"></i> Chỉ Full-Time (<span id="bulk-fulltime-avail-count">${ftAvail.toLocaleString("en-US")}</span> mail)`;
  }
  if (liveBtn) {
    const lbl = BULK_WORK_MODE_FILTER === "part_time"
      ? `Gửi Thật Chỉ Job Part-Time (${jobs.length} mail)`
      : (BULK_WORK_MODE_FILTER === "full_time"
        ? `Gửi Thật Chỉ Job Full-Time (${jobs.length} mail)`
        : `Bắt Đầu Gửi Thật Toàn Hệ Thống (${jobs.length} mail)`);
    liveBtn.innerHTML = `<i class="fa-solid fa-paper-plane"></i> ${lbl}`;
  }
  if (dedupeSummary) {
    const wmPart = BULK_WORK_MODE_FILTER !== "all" ? ` + ${stats.workModeSkipped} job khác chế độ (${getWorkModeLabel(BULK_WORK_MODE_FILTER)})` : "";
    dedupeSummary.textContent = `Đã khóa ${stats.alreadySentSkipped} mail đã gửi trước đó + ${stats.dupEmailSkipped} mail trùng${wmPart} → Sẵn sàng gửi ${jobs.length} email duy nhất!`;
  }

  if (jobs.length === 0) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align:center;padding:22px;color:#64748b;">Không còn job nào trong chế độ "${escapeHtml(getWorkModeLabel(BULK_WORK_MODE_FILTER))}" có email mới chưa gửi (toàn bộ email trùng &amp; đã gửi trước đó đều đã được khóa cứng tự động).</td></tr>`;
    return;
  }

  const previewLimit = 300;
  const rowsHtml = jobs.slice(0, previewLimit).map((j, idx) => {
    const st = getJobState(j.id);
    const em = getEffectiveHrEmail(j, st);
    const cvLang = getMatchedCvLang(j, st);
    const subj = getEffectiveEmailSubject(j, st);
    const alreadySent = isJobAlreadySent(j) || isEmailAlreadySent(em);
    const isPt = isPartTimeJob(j);
    const resTag = statusMap[j.id] || (alreadySent
      ? `<span class="status-badge st-sent">Đã gửi trước đó</span>`
      : (em ? `<span class="status-badge st-queued">Sẵn sàng</span>` : `<span class="status-badge st-rejected">Thiếu Email</span>`));
    return `
      <tr id="bulk-row-${escapeAttr(j.id)}">
        <td>${idx + 1}</td>
        <td>
          <strong>${escapeHtml(j.company)}</strong>
          ${isPt ? `<span class="parttime-pill" style="margin-left:4px;">Part-Time</span>` : ""}
          <span class="source-pill" style="margin-left:4px;">${escapeHtml(j.source || "")}</span>
          <div style="font-size:0.74rem;color:#64748b;">${escapeHtml(j.title)}</div>
        </td>
        <td><code>${escapeHtml(em || "Chưa có Email")}</code></td>
        <td style="font-size:0.78rem;">${escapeHtml(subj)} <span class="chip-info">${cvLang.toUpperCase()}</span></td>
        <td id="bulk-res-${escapeAttr(j.id)}">${resTag}</td>
      </tr>
    `;
  }).join("");

  const extraRow = jobs.length > previewLimit
    ? `<tr><td colspan="5" style="text-align:center;padding:10px;font-size:0.77rem;color:#475569;background:#f8fafc;">Đang hiển thị ${previewLimit} dòng xem trước. Khi bấm gửi, hệ thống vẫn xử lý đầy đủ toàn bộ ${jobs.length} email duy nhất.</td></tr>`
    : "";
  tbody.innerHTML = rowsHtml + extraRow;
}

function appendBulkLog(msg) {
  const box = document.getElementById("bulk-log-box");
  if (!box) return;
  const ts = new Date().toTimeString().slice(0, 8);
  box.textContent += `\n[${ts}] ${msg}`;
  box.scrollTop = box.scrollHeight;
}

async function verifyBulkEmailsAction() {
  const jobs = getBulkJobsList();
  const emails = jobs.map(j => getEffectiveHrEmail(j, getJobState(j.id))).filter(Boolean);
  if (emails.length === 0) { showToast("Không có email nào để kiểm tra."); return; }
  appendBulkLog(`[MX+Blocklist] Đang kiểm tra ${emails.length} địa chỉ email...`);
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/verify-emails`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ emails, force: false })
    });
    const data = await resp.json();
    if (data.ok) {
      let okCnt = 0;
      const byEm = {};
      (data.results || []).forEach(r => { byEm[String(r.email || "").toLowerCase()] = r; if (r.ok) okCnt++; });
      jobs.forEach(j => {
        const em = getEffectiveHrEmail(j, getJobState(j.id)).toLowerCase();
        const r = byEm[em];
        const cell = document.getElementById(`bulk-res-${j.id}`);
        if (cell && r) {
          cell.innerHTML = r.ok
            ? `<span class="status-badge st-approved">${escapeHtml(r.status)}</span>`
            : `<span class="status-badge st-rejected" title="${escapeAttr(r.detail)}">${escapeHtml(r.status)}</span>`;
        }
      });
      appendBulkLog(`[MX+Blocklist] Hoàn tất: ${okCnt}/${emails.length} địa chỉ an toàn sạch bounce.`);
      showToast(`MX + Blocklist: ${okCnt}/${emails.length} email hợp lệ!`);
    }
  } catch (err) {
    appendBulkLog(`[ERROR] ${err.message}`);
  }
}

async function waitWhilePaused() {
  while (BULK_SEND_STATE.paused && !BULK_SEND_STATE.stopped) {
    await new Promise(r => setTimeout(r, 250));
  }
  return !BULK_SEND_STATE.stopped;
}

async function runBulkSend(mode) {
  if (BULK_SEND_STATE.running) {
    showToast("Đang chạy tiến trình gửi. Hãy Tạm dừng hoặc Dừng trước!");
    return;
  }

  const jobs = getBulkJobsListWithStats().jobs;
  if (jobs.length === 0) {
    showToast(`Không còn job nào trong chế độ "${getWorkModeLabel(BULK_WORK_MODE_FILTER)}" có email chưa gửi!`);
    return;
  }

  const accountId = document.getElementById("bulk-account-select")?.value || "";
  const autoRotate = Boolean(document.getElementById("smtp-auto-rotate")?.checked);
  const attachCv = document.getElementById("smtp-attach-cv")?.checked ? "auto" : "none";
  const verifyMx = Boolean(document.getElementById("smtp-verify-mx")?.checked);
  const reuseSession = Boolean(document.getElementById("smtp-reuse-conn")?.checked);
  const fastSend = Boolean(document.getElementById("smtp-fast-send")?.checked);
  const delaySec = Math.max(0, Number(document.getElementById("smtp-delay")?.value || 2));
  const manualEmail = (document.getElementById("smtp-email")?.value || "").trim();
  const manualPass = (document.getElementById("smtp-pass")?.value || "").trim();
  const senderName = (document.getElementById("smtp-name")?.value || CANDIDATE_NAME).trim();

  if (mode === "live") {
    const activeAcc = getActiveAccount();
    if ((!activeAcc || !activeAcc.has_password) && !manualPass) {
      showToast("Chưa có Gmail App Password! Vui lòng thêm Gmail mới.");
      openAccountsModal(false);
      return;
    }
    const modeNote = BULK_WORK_MODE_FILTER !== "all" ? ` (${getWorkModeLabel(BULK_WORK_MODE_FILTER)})` : "";
    if (!confirm(`Xác nhận gửi THẬT ${jobs.length} email${modeNote} kèm CV PDF?\nHệ thống khóa tuyệt đối mọi email trùng / đã gửi trước đó và tự chặn bounce/No-MX.`)) return;
  }

  document.getElementById("bulk-quota-alert")?.classList.add("hidden");
  document.getElementById("btn-bulk-resume-remaining")?.classList.add("hidden");
  document.getElementById("bulk-progress-panel")?.classList.remove("hidden");

  Object.assign(BULK_SEND_STATE, {
    running: true, paused: false, stopped: false, mode,
    total: jobs.length, done: 0, sent: 0, failed: 0, abortCtrl: new AbortController()
  });

  try {
    await fetch(`${getBulkMailerBaseUrl()}/api/bulk-control`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "reset" })
    });
  } catch (e) {}

  appendBulkLog(`[${mode.toUpperCase()}] Khởi chạy ${jobs.length} email duy nhất [${getWorkModeLabel(BULK_WORK_MODE_FILTER)}]...`);
  const sentEmailsThisRun = new Set();

  for (let i = 0; i < jobs.length; i++) {
    if (!(await waitWhilePaused())) {
      REMAINING_BULK_IDS = jobs.slice(i).map(x => x.id);
      appendBulkLog(`[STOP] Đã dừng tại ${i}/${jobs.length}. Còn ${REMAINING_BULK_IDS.length} job.`);
      break;
    }

    const j = jobs[i];
    const st = getJobState(j.id);
    const cvLang = getMatchedCvLang(j, st);
    const to = getEffectiveHrEmail(j, st);
    const toLow = to.toLowerCase();
    const t = j.tailored || {};
    const subject = getEffectiveEmailSubject(j, st);
    const body = cleanAiSignsText(st.customBody || (cvLang === "vi" ? (t.email_body_vi || t.email_body || t.email_body_en) : (t.email_body_en || t.email_body || t.email_body_vi)) || "");

    const pct = Math.round(((i + 1) / jobs.length) * 100);
    document.getElementById("bulk-progress-label").textContent = `Đang xử lý ${i + 1}/${jobs.length}: ${j.company}`;
    document.getElementById("bulk-progress-pct").textContent = `${pct}%`;
    document.getElementById("bulk-progress-fill").style.width = `${pct}%`;

    const cell = document.getElementById(`bulk-res-${j.id}`);
    if (!matchesGlobalWorkMode(j, BULK_WORK_MODE_FILTER)) {
      if (cell) cell.innerHTML = `<span class="status-badge st-new">Bỏ qua (Khác chế độ)</span>`;
      appendBulkLog(`[SKIP-MODE] ${j.company} (${to}) — Không thuộc ${getWorkModeLabel(BULK_WORK_MODE_FILTER)}`);
      BULK_SEND_STATE.done++;
      continue;
    }
    if (isEmailAlreadySent(toLow) || sentEmailsThisRun.has(toLow)) {
      if (cell) cell.innerHTML = `<span class="status-badge st-sent">Đã gửi / Trùng</span>`;
      appendBulkLog(`[NO-RESEND] ${j.company} (${to}) — Khóa gửi trùng email!`);
      BULK_SEND_STATE.done++;
      continue;
    }

    try {
      const resp = await fetch(`${getBulkMailerBaseUrl()}/api/bulk-send`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        signal: BULK_SEND_STATE.abortCtrl.signal,
        body: JSON.stringify({
          mode,
          part_time_only: BULK_WORK_MODE_FILTER === "part_time",
          work_mode_filter: BULK_WORK_MODE_FILTER,
          account_id: accountId,
          auto_rotate_on_quota: autoRotate,
          sender_email: manualEmail || undefined,
          sender_name: senderName,
          app_password: manualPass || undefined,
          attach_cv: attachCv,
          delay_sec: 0,
          reuse_session: reuseSession,
          close_after: i === jobs.length - 1,
          verify_before_send: verifyMx,
          fast_send: fastSend,
          reset_control: i === 0,
          items: [{
            id: j.id,
            title: j.title,
            company: j.company,
            to,
            subject,
            body,
            lang: cvLang,
            is_part_time: isPartTimeJob(j),
            apply_url: normalizeJobUrl(j.apply_url)
          }]
        })
      });
      const res = await resp.json();
      if (res.accounts) {
        ACCOUNTS_STATE = res.accounts;
        renderHeaderAccountPill();
        renderBulkAccountBar();
      }
      const r = (res.results || [])[0] || {};

      if (res.quota_exceeded || r.quota_exceeded) {
        REMAINING_BULK_IDS = jobs.slice(i).map(x => x.id);
        if (cell) cell.innerHTML = `<span class="status-badge st-rejected">Hết quota</span>`;
        appendBulkLog(`[QUOTA] ${res.exhausted_email || "Gmail"} hết hạn mức tại ${i + 1}/${jobs.length}. Còn ${REMAINING_BULK_IDS.length} job.`);

        const alertEl = document.getElementById("bulk-quota-alert");
        const alertMsg = document.getElementById("bulk-quota-alert-msg");
        if (alertEl) alertEl.classList.remove("hidden");
        if (alertMsg) {
          alertMsg.textContent = `${res.exhausted_email || "Gmail hiện tại"} đã chạm hạn mức hôm nay sau ${BULK_SEND_STATE.sent} thư. Còn ${REMAINING_BULK_IDS.length} job chưa gửi — hãy bấm chuyển hoặc thêm Gmail mới để gửi tiếp!`;
        }
        document.getElementById("btn-bulk-resume-remaining")?.classList.remove("hidden");
        break;
      }

      if (r.switched_account) {
        appendBulkLog(`[AUTO-SWITCH] Tự động xoay sang Gmail dự phòng: ${r.switched_account}`);
        loadAccountsState(true);
      }

      if (r.status === "sent" || r.status === "dry_run_ok" || r.status === "validated_dry_run") {
        BULK_SEND_STATE.sent++;
        sentEmailsThisRun.add(toLow);
        if (cell) cell.innerHTML = `<span class="status-badge st-approved">${r.status === "sent" ? "Đã gửi" : "Dry OK"}</span>`;
        if (mode === "live" && r.status === "sent") {
          markJobSentAcrossSystem(j, to, subject, body);
        }
        appendBulkLog(`[OK] ${j.company} (${to}) — ${r.detail || r.status}`);
      } else if (r.status === "skipped_already_sent" || r.status === "skipped_duplicate_email" || r.status === "skipped_not_part_time" || r.status === "skipped_not_full_time") {
        sentEmailsThisRun.add(toLow);
        const skipLbl = r.status === "skipped_not_part_time"
          ? "Không Part-time"
          : (r.status === "skipped_not_full_time" ? "Không Full-time" : "Đã gửi trước đó");
        if (cell) cell.innerHTML = `<span class="status-badge st-sent">${skipLbl}</span>`;
        if (mode === "live" && r.status === "skipped_already_sent") {
          markJobSentAcrossSystem(j, to, subject, body);
        }
        appendBulkLog(`[SKIP-SYNC] ${j.company} (${to}) — ${r.detail || r.status}`);
      } else {
        BULK_SEND_STATE.failed++;
        if (cell) cell.innerHTML = `<span class="status-badge st-rejected" title="${escapeAttr(r.detail || r.status)}">${escapeHtml(r.status || "Lỗi")}</span>`;
        appendBulkLog(`[SKIP/BLOCK] ${j.company} (${to}) — ${r.detail || r.status}`);
      }
      BULK_SEND_STATE.done++;
    } catch (err) {
      if (err.name === "AbortError") break;
      BULK_SEND_STATE.failed++;
      appendBulkLog(`[ERR] ${j.company}: ${err.message}`);
    }

    if (mode === "live" && i < jobs.length - 1 && delaySec > 0) {
      await new Promise(r => setTimeout(r, delaySec * 1000));
    }
  }

  BULK_SEND_STATE.running = false;
  if (BULK_SEND_STATE.done >= jobs.length && REMAINING_BULK_IDS.length === 0) {
    document.getElementById("btn-bulk-resume-remaining")?.classList.add("hidden");
  }
  loadAccountsState(true);
  renderAll();
}

async function switchToNextAccountAndResume() {
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/accounts/switch`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ next_available: true })
    });
    const data = await resp.json();
    if (!data.ok) {
      showToast("Chưa có Gmail dự phòng nào khả dụng. Hãy thêm Gmail & Mật khẩu mới!", 4500);
      openAccountsModal(true);
      return;
    }
    ACCOUNTS_STATE = data.state || ACCOUNTS_STATE;
    renderHeaderAccountPill();
    renderBulkAccountBar();
    document.getElementById("bulk-quota-alert")?.classList.add("hidden");
    showToast(`Đã chuyển sang ${data.active_email}. Tiếp tục gửi ${REMAINING_BULK_IDS.length} job còn lại!`);
    runBulkSend("live");
  } catch (err) {
    showToast("Lỗi chuyển Gmail: " + err.message);
  }
}

// ============================================================================
// UPGRADED INLINE REPLIES INBOX (4-WAY CLASSIFICATION + REASON)
// ============================================================================

async function loadCachedGmailStatus() {
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/gmail-status`);
    const data = await resp.json();
    if (data && data.ok) {
      GMAIL_SYNC_DATA = data;
      syncSentHistoryFromPayload(data);
      renderAll();
    }
  } catch (e) {}
}

async function syncGmailReplies(interactive = true) {
  const btn = document.getElementById("btn-sync-gmail-inline");
  if (btn) { btn.disabled = true; btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Đang đồng bộ IMAP...`; }
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/gmail-sync`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sync_all_accounts: true })
    });
    const data = await resp.json();
    if (!data.ok) {
      if (interactive) showToast("Sync Gmail lỗi: " + (data.error || "Kiểm tra App Password"), 5000);
      return;
    }
    GMAIL_SYNC_DATA = data;
    syncSentHistoryFromPayload(data);
    renderAll();
    if (interactive) showToast(`Đã đồng bộ ${(data.synced_accounts || []).length} Gmail: ${(data.replies || []).length} thư phản hồi!`);
  } catch (err) {
    if (interactive) showToast("Không kết nối được server IMAP: " + err.message);
  } finally {
    if (btn) { btn.disabled = false; btn.innerHTML = `<i class="fa-solid fa-rotate"></i> Đồng bộ Tất cả Gmail`; }
  }
}

function getReplyBucket(r) {
  const rt = r.reply_type || "auto_reply";
  if (["offer", "interview", "human_reply"].includes(rt)) return "human";
  if (rt === "rejected") return "rejected";
  if (rt === "bounced") return "bounced";
  return "auto_reply";
}

function renderGmailRepliesView() {
  const kpisWrap = document.getElementById("gmail-sync-kpis");
  const listWrap = document.getElementById("gmail-replies-list");
  const subEl = document.getElementById("gmail-sync-subtitle");
  const accFilterSel = document.getElementById("reply-account-filter");
  if (!listWrap) return;

  const replies = GMAIL_SYNC_DATA.replies || [];
  const stats = GMAIL_SYNC_DATA.stats || {};
  const cntHuman = replies.filter(r => getReplyBucket(r) === "human").length;
  const cntAuto = replies.filter(r => getReplyBucket(r) === "auto_reply").length;
  const cntRej = replies.filter(r => getReplyBucket(r) === "rejected").length;
  const cntBnc = replies.filter(r => getReplyBucket(r) === "bounced").length;

  const setTxt = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = String(v); };
  setTxt("rf-cnt-all", replies.length);
  setTxt("rf-cnt-human", cntHuman);
  setTxt("rf-cnt-auto", cntAuto);
  setTxt("rf-cnt-rejected", cntRej);
  setTxt("rf-cnt-bounced", cntBnc);

  if (subEl) {
    const syncAccts = (GMAIL_SYNC_DATA.synced_accounts || [GMAIL_SYNC_DATA.sender_email || WORK_EMAIL_DEFAULT]).filter(Boolean);
    subEl.textContent = `Tài khoản: ${syncAccts.join(", ")} • Cập nhật: ${GMAIL_SYNC_DATA.synced_at || "Từ cache offline"} • Hiển thị rõ lý do phân loại từng thư.`;
  }

  if (kpisWrap) {
    kpisWrap.innerHTML = `
      <div class="reply-kpi-tile"><div class="reply-kpi-num">${stats.sent_gmail_total || stats.sent_history_count || 0}</div><div class="reply-kpi-lbl">Tổng Đã Gửi Gmail</div></div>
      <div class="reply-kpi-tile good"><div class="reply-kpi-num">${cntHuman}</div><div class="reply-kpi-lbl">HR Rep Thật / Mời PV</div></div>
      <div class="reply-kpi-tile auto"><div class="reply-kpi-num">${cntAuto}</div><div class="reply-kpi-lbl">Tự Động Trả Lời (Auto/ATS)</div></div>
      <div class="reply-kpi-tile rej"><div class="reply-kpi-num">${cntRej}</div><div class="reply-kpi-lbl">Từ Chối (Rejected)</div></div>
      <div class="reply-kpi-tile bad"><div class="reply-kpi-num">${cntBnc}</div><div class="reply-kpi-lbl">Lỗi Địa Chỉ (Bounce)</div></div>
    `;
  }

  if (accFilterSel) {
    const curVal = accFilterSel.value || "all";
    const uniqAccts = Array.from(new Set(replies.map(r => r.account_email).filter(Boolean)));
    accFilterSel.innerHTML = `<option value="all">Tất cả Gmail nhận (${replies.length})</option>` +
      uniqAccts.map(em => `<option value="${escapeAttr(em)}" ${curVal === em ? "selected" : ""}>${escapeHtml(em)}</option>`).join("");
  }

  const q = (document.getElementById("reply-search-input")?.value || "").trim().toLowerCase();
  const accVal = accFilterSel?.value || "all";

  const filtered = replies.filter(r => {
    const bucket = getReplyBucket(r);
    if (ACTIVE_REPLY_FILTER !== "all" && bucket !== ACTIVE_REPLY_FILTER) return false;
    if (accVal !== "all" && (r.account_email || "") !== accVal) return false;
    if (q) {
      const hay = `${r.company || ""} ${r.job_title || ""} ${r.from_name || ""} ${r.from_email || ""} ${r.failed_email || ""} ${r.subject || ""} ${r.snippet || ""} ${r.classification_reason || ""}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  if (filtered.length === 0) {
    listWrap.innerHTML = `<div style="text-align:center;padding:28px;color:#64748b;">Không có thư phản hồi nào khớp bộ lọc hiện tại.</div>`;
    return;
  }

  listWrap.innerHTML = filtered.map(r => {
    const origIdx = replies.indexOf(r);
    const bucket = getReplyBucket(r);
    const badgeCls = bucket === "human"
      ? "st-offer"
      : (bucket === "auto_reply" ? "st-interview" : (bucket === "rejected" ? "st-new" : "st-rejected"));
    const bucketCls = bucket === "human" ? "bucket-human" : (bucket === "auto_reply" ? "bucket-auto" : (bucket === "rejected" ? "bucket-rejected" : "bucket-bounced"));

    return `
      <div class="reply-card ${bucketCls}">
        <div class="reply-card-head">
          <div style="min-width:0; flex:1;">
            <div style="display:flex; gap:6px; flex-wrap:wrap; align-items:center; margin-bottom:5px;">
              <span class="status-badge ${badgeCls}">${escapeHtml(r.status_label || bucket)}</span>
              ${r.is_human_verified ? `<span class="status-badge st-approved"><i class="fa-solid fa-user-check"></i> Người thật phản hồi</span>` : ""}
              ${r.account_email ? `<span class="chip-info">Nhận tại: ${escapeHtml(r.account_email)}</span>` : ""}
              ${r.company ? `<span class="chip-info">${escapeHtml(r.company)}</span>` : ""}
            </div>
            <div style="font-weight:700; font-size:0.93rem; color:#0f172a;">${escapeHtml(r.subject || "(Không tiêu đề)")}</div>
            <div style="font-size:0.78rem; color:#475569; margin-top:2px;">
              Từ: <strong>${escapeHtml(r.from_name || r.from_email)}</strong> &lt;<code>${escapeHtml(r.from_email || "")}</code>&gt;
              ${r.failed_email ? ` • Địa chỉ lỗi: <code style="color:#b91c1c;">${escapeHtml(r.failed_email)}</code>` : ""}
              ${r.date ? ` • ${escapeHtml(r.date)}` : ""}
            </div>
            ${r.classification_reason ? `
              <div class="reply-reason-chip">
                <i class="fa-solid fa-circle-info" style="color:#0284c7;"></i>
                <span>Phân loại: ${escapeHtml(r.classification_reason)}</span>
              </div>
            ` : ""}
          </div>
          <div style="display:flex; gap:6px; flex-wrap:wrap;">
            <button type="button" id="inline-vi-btn-${origIdx}" class="btn btn-xs btn-success" onclick="translateInlineReply(${origIdx})">
              <i class="fa-solid fa-language"></i> Dịch VI
            </button>
            ${r.job_id ? `<button type="button" class="btn btn-xs btn-primary" onclick="openStudio('${escapeAttr(r.job_id)}', 'email')">Mở Studio</button>` : ""}
          </div>
        </div>
        <div style="font-size:0.81rem; color:#334155; margin-top:6px;">${escapeHtml(r.snippet || "")}</div>
        <div id="inline-vi-box-${origIdx}" class="hidden" style="margin-top:8px; padding:10px 12px; border-radius:9px; background:#ecfdf5; border:1px solid #a7f3d0; font-size:0.81rem;"></div>
        ${r.body ? `
          <details style="margin-top:7px;">
            <summary style="cursor:pointer; font-size:0.77rem; font-weight:600; color:#0284c7;">Xem toàn bộ nội dung thư</summary>
            <pre style="white-space:pre-wrap; font-family:inherit; font-size:0.79rem; background:#f8fafc; padding:10px; border-radius:8px; border:1px solid #e2e8f0; margin-top:6px;">${escapeHtml(r.body)}</pre>
          </details>
        ` : ""}
      </div>
    `;
  }).join("");
}

async function translateInlineReply(idx) {
  const r = (GMAIL_SYNC_DATA.replies || [])[idx];
  if (!r) return;
  const box = document.getElementById(`inline-vi-box-${idx}`);
  const btn = document.getElementById(`inline-vi-btn-${idx}`);
  if (!box) return;
  if (INLINE_VI_CACHE[idx]) {
    box.classList.toggle("hidden");
    return;
  }
  if (btn) { btn.disabled = true; btn.textContent = "Đang dịch..."; }
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/translate-vi`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ texts: [r.subject || "", r.body || r.snippet || ""] })
    });
    const data = await resp.json();
    if (data.ok && Array.isArray(data.translations)) {
      INLINE_VI_CACHE[idx] = data.translations;
      box.innerHTML = `<strong>Tiêu đề (VI): ${escapeHtml(data.translations[0] || "")}</strong><div style="white-space:pre-wrap; margin-top:4px;">${escapeHtml(data.translations[1] || "")}</div>`;
      box.classList.remove("hidden");
    }
  } catch (err) {
    showToast("Lỗi dịch Tiếng Việt: " + err.message);
  } finally {
    if (btn) { btn.disabled = false; btn.innerHTML = `<i class="fa-solid fa-language"></i> Dịch VI`; }
  }
}

// ============================================================================
// CUSTOM JOB & SMART RAW POST PARSER (FB / THREADS / FORUM / ZALO)
// ============================================================================

function openCustomJobModal() {
  const catSel = document.getElementById("cj-category");
  if (catSel && catSel.options.length === 0) {
    catSel.innerHTML = getAllCategoriesList().map(c => `<option value="${escapeAttr(c.id)}">${escapeHtml(c.label)}</option>`).join("");
  }
  document.getElementById("custom-modal-backdrop")?.classList.add("open");
}

function closeCustomJobModal() {
  document.getElementById("custom-modal-backdrop")?.classList.remove("open");
}

function parseRawPostIntoForm() {
  const raw = (document.getElementById("raw-post-paste")?.value || "").trim();
  if (!raw) {
    showToast("Hãy dán nội dung bài đăng Facebook / Threads / Forum / Zalo vào ô trên trước.");
    return;
  }

  const emailM = raw.match(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/);
  const phoneM = raw.match(/(?:\+?84|0)[35789][\s.\-]?\d{3,4}[\s.\-]?\d{3,5}/);
  const zaloM = raw.match(/https?:\/\/zalo\.me\/[^\s<>"']+/i);
  const urlM = raw.match(/https?:\/\/[^\s<>"']+/i);
  const lines = raw.split(/\r?\n/).map(s => s.trim()).filter(Boolean);

  if (emailM && !BLOCKLIST_SET.has(emailM[0].toLowerCase())) {
    document.getElementById("cj-email").value = emailM[0];
  }
  if (phoneM) {
    document.getElementById("cj-phone").value = normalizePhoneDigits(phoneM[0]);
  }
  if (zaloM || urlM) {
    document.getElementById("cj-url").value = normalizeJobUrl((zaloM && zaloM[0]) || (urlM && urlM[0]) || "");
  }
  if (lines[0]) {
    document.getElementById("cj-title").value = lines[0].slice(0, 88);
  }
  document.getElementById("cj-jd").value = raw;

  const low = raw.toLowerCase();
  if (/sự kiện|thời vụ|pg|pb|roadshow|activation|hội chợ/.test(low)) {
    document.getElementById("cj-category").value = "event_seasonal";
    document.getElementById("cj-work-mode").value = "Sự kiện / Thời vụ TP.HCM";
  } else if (!emailM && phoneM) {
    document.getElementById("cj-category").value = "zalo_phone";
    document.getElementById("cj-work-mode").value = "Liên hệ SĐT / Zalo";
  } else if (/freelance|outsource|ctv/.test(low)) {
    document.getElementById("cj-category").value = "freelance_gig";
    document.getElementById("cj-work-mode").value = "Freelance / Outsource";
  }
  showToast("Đã tách tự động Email, SĐT/Zalo và nội dung vào form!");
}

function submitCustomJob(e) {
  e.preventDefault();
  const title = document.getElementById("cj-title")?.value.trim();
  const company = document.getElementById("cj-company")?.value.trim();
  const category = document.getElementById("cj-category")?.value || "assistant_ops";
  const workMode = document.getElementById("cj-work-mode")?.value.trim() || "Part-time TP.HCM";
  const hrEmail = document.getElementById("cj-email")?.value.trim() || "";
  const phone = normalizePhoneDigits(document.getElementById("cj-phone")?.value || "");
  const applyUrl = normalizeJobUrl(document.getElementById("cj-url")?.value.trim() || "");
  const location = document.getElementById("cj-location")?.value.trim() || "TP.HCM";
  const jd = document.getElementById("cj-jd")?.value.trim() || title;

  if (!title || !company) {
    showToast("Vui lòng nhập Tên vị trí và Công ty.");
    return;
  }

  const newJob = {
    id: `custom_${Date.now()}`,
    title,
    company,
    category: (!hrEmail && phone) ? "zalo_phone" : category,
    market: location.toLowerCase().includes("remote") && !location.toLowerCase().includes("hcm") ? "Global Remote" : "Vietnam",
    location,
    work_mode: workMode,
    salary: "Theo thỏa thuận",
    source: "Thêm thủ công / Social Paste",
    apply_url: applyUrl || (phone ? `https://zalo.me/${phone}` : "https://vn.linkedin.com/jobs/"),
    hr_email: hrEmail,
    hr_email_verified: Boolean(hrEmail),
    contact_phone: phone,
    zalo_url: phone ? `https://zalo.me/${phone}` : "",
    fit_score: 86,
    lang: "VI/EN",
    published_at: new Date().toISOString().slice(0, 10),
    summary: jd.slice(0, 280),
    matched_evidence: ["UEH Dual Major • IELTS 6.0 • MOS Expert • Google Data Analytics"]
  };

  CUSTOM_JOBS.unshift(newJob);
  saveCustomJobs();
  __CACHED_ALL_JOBS = null;
  closeCustomJobModal();
  document.getElementById("custom-job-form")?.reset();
  renderAll();
  openStudio(newJob.id, hrEmail || phone ? "email" : "cv");
  showToast("Đã thêm job mới và mở Studio!");
}

// ============================================================================
// DEDICATED VIỆC LÀM TỐT TAB (3 MUTUALLY EXCLUSIVE CONTACT TABS & SYNCED BULK)
// ============================================================================

function getVltContactBucket(job) {
  const st = getJobState(job.id);
  const em = getEffectiveHrEmail(job, st);
  if (em) return "email";
  if (job.contact_phone || job.zalo_url) return "zalo_phone";
  return "no_contact";
}

function partitionVltJobs(vltJobs) {
  const buckets = { email: [], zalo_phone: [], no_contact: [] };
  for (const j of vltJobs) {
    buckets[getVltContactBucket(j)].push(j);
  }
  return buckets;
}

function setVltSource(srcName) {
  VLT_ACTIVE_SOURCE = srcName || "all";
  const sel = document.getElementById("vlt-filter-source");
  if (sel && sel.value !== VLT_ACTIVE_SOURCE) sel.value = VLT_ACTIVE_SOURCE;
  VLT_CURRENT_PAGE = 1;
  renderVieclamtotView();
}

function renderVltPlatformControls(vltJobs) {
  const pillsWrap = document.getElementById("vlt-platform-pills");
  const sel = document.getElementById("vlt-filter-source");
  const counts = {};
  for (const j of vltJobs) {
    const src = String(j.source || "Việc Làm Tốt").trim();
    counts[src] = (counts[src] || 0) + 1;
  }
  const sorted = Object.entries(counts).sort((a, b) => b[1] - a[1]);
  if (VLT_ACTIVE_SOURCE !== "all" && !counts[VLT_ACTIVE_SOURCE]) {
    VLT_ACTIVE_SOURCE = "all";
  }

  if (pillsWrap) {
    const pills = [
      { key: "all", label: "Tất cả nền tảng", cnt: vltJobs.length },
      ...sorted.map(([src, cnt]) => ({ key: src, label: src, cnt }))
    ];
    pillsWrap.innerHTML = pills.map(p => `
      <button type="button" class="vlt-platform-pill ${VLT_ACTIVE_SOURCE === p.key ? "active" : ""}" onclick="setVltSource('${escapeAttr(p.key)}')">
        <span>${escapeHtml(p.label)}</span>
        <span>(${p.cnt.toLocaleString("en-US")})</span>
      </button>
    `).join("");
  }

  if (sel) {
    sel.innerHTML = `<option value="all">Nguồn: Tất cả nền tảng (${vltJobs.length})</option>` +
      sorted.map(([src, cnt]) => `<option value="${escapeAttr(src)}" ${VLT_ACTIVE_SOURCE === src ? "selected" : ""}>${escapeHtml(src)} (${cnt})</option>`).join("");
  }
}

function getFilteredVltBucketJobs(bucketJobs) {
  const q = (document.getElementById("vlt-search-input")?.value || "").trim().toLowerCase();
  const srcFilter = document.getElementById("vlt-filter-source")?.value || VLT_ACTIVE_SOURCE || "all";
  const catFilter = document.getElementById("vlt-filter-category")?.value || "all";
  const ctFilter = document.getElementById("vlt-filter-contract")?.value || "all";
  const sentFilter = document.getElementById("vlt-filter-sent")?.value || "all";
  const hideSent = VLT_ACTIVE_BUCKET === "email" && Boolean(document.getElementById("vlt-hide-sent-toggle")?.checked);
  const hideZaloSent = VLT_ACTIVE_BUCKET === "zalo_phone" && Boolean(document.getElementById("vlt-hide-zalo-sent-toggle")?.checked);
  const sortKey = document.getElementById("vlt-sort-by")?.value || "fit_desc";

  const out = bucketJobs.filter(j => {
    if (srcFilter !== "all" && String(j.source || "Việc Làm Tốt") !== srcFilter) return false;
    if (catFilter !== "all" && (j.category || "") !== catFilter) return false;
    if (ctFilter === "part_time_all") {
      if (!isPartTimeJob(j)) return false;
    } else if (ctFilter !== "all" && String(j.contract_type_id || "") !== ctFilter) {
      return false;
    }

    const sent = isJobAlreadySent(j);
    if (hideSent && sent) return false;
    if (hideZaloSent && isZaloPhoneAlreadySent(j)) return false;
    if (sentFilter === "unsent" && sent) return false;
    if (sentFilter === "sent" && !sent) return false;

    if (q) {
      const st = getJobState(j.id);
      const em = getEffectiveHrEmail(j, st);
      const hay = `${j.title || ""} ${j.company || ""} ${j.source || ""} ${j.location || ""} ${j.job_type_name || ""} ${em} ${j.contact_phone || ""} ${j.summary || ""}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  out.sort((a, b) => {
    if (sortKey === "company") return String(a.company || "").localeCompare(String(b.company || ""));
    if (sortKey === "recent") return Number(b.list_time || 0) - Number(a.list_time || 0);
    const fitDiff = Number(b.fit_score || 0) - Number(a.fit_score || 0);
    if (fitDiff !== 0) return fitDiff;
    return Number(b.list_time || 0) - Number(a.list_time || 0);
  });
  return out;
}

function dedupeVltEmailJobs(emailJobs) {
  const sorted = [...emailJobs].sort((a, b) => Number(b.fit_score || 0) - Number(a.fit_score || 0));
  const seenEmails = new Set();
  const unique = [];
  for (const j of sorted) {
    const em = getEffectiveHrEmail(j, getJobState(j.id)).toLowerCase();
    if (!em || seenEmails.has(em)) continue;
    seenEmails.add(em);
    unique.push(j);
  }
  return unique;
}

function updateVltSelectionUI() {
  const chip = document.getElementById("vlt-selected-chip");
  if (!chip) return;
  if (VLT_SELECTED_IDS.size > 0) {
    chip.textContent = `Đã tick ${VLT_SELECTED_IDS.size} tin Việc Làm Tốt`;
    chip.classList.remove("hidden");
  } else {
    chip.classList.add("hidden");
  }
}

function populateVltCategorySelect(bucketJobs) {
  const sel = document.getElementById("vlt-filter-category");
  if (!sel) return;
  const curVal = sel.value || "all";
  const counts = {};
  for (const j of bucketJobs) {
    const c = j.category || "assistant_ops";
    counts[c] = (counts[c] || 0) + 1;
  }
  const sortedCats = Object.entries(counts).sort((a, b) => b[1] - a[1]);
  sel.innerHTML = `<option value="all">Ngành nghề: Tất cả (${bucketJobs.length})</option>` +
    sortedCats.map(([c, cnt]) => `<option value="${escapeAttr(c)}">${escapeHtml(getCategoryLabel(c))} (${cnt})</option>`).join("");
  if (curVal !== "all" && counts[curVal]) {
    sel.value = curVal;
  } else {
    sel.value = "all";
  }
}

function renderVieclamtotView() {
  const allVltJobs = getVltJobs();
  const vltJobs = getModeFilteredVltJobs();
  const buckets = partitionVltJobs(vltJobs);
  const sentIdx = buildSystemSentIndex();

  const setTxt = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = String(val); };
  setTxt("tab-count-vlt", vltJobs.length.toLocaleString("en-US"));
  setTxt("vlt-cnt-email", buckets.email.length.toLocaleString("en-US"));
  setTxt("vlt-cnt-zalo", buckets.zalo_phone.length.toLocaleString("en-US"));
  setTxt("vlt-cnt-none", buckets.no_contact.length.toLocaleString("en-US"));

  const emailSentAll = buckets.email.filter(j => isJobAlreadySent(j)).length;
  const emailUnsentAll = buckets.email.length - emailSentAll;
  setTxt("vlt-cnt-email-unsent", emailUnsentAll.toLocaleString("en-US"));
  setTxt("vlt-cnt-email-sent", emailSentAll.toLocaleString("en-US"));

  document.querySelectorAll(".vlt-subtab-card").forEach(btn => {
    btn.classList.toggle("active", btn.dataset.vltBucket === VLT_ACTIVE_BUCKET);
  });

  renderVltPlatformControls(vltJobs);

  const metaEl = document.getElementById("vlt-meta-line");
  if (metaEl) {
    const scopeLbl = VLT_DATA.scope === "all_vn" ? "Toàn bộ Việt Nam" : "TP.HCM + Remote / Online toàn quốc";
    const gen = VLT_DATA.generated_at || "Chưa quét";
    const rawScanned = Number((VLT_DATA.stats && VLT_DATA.stats.raw_scanned) || 0).toLocaleString("en-US");
    const platTotal = Number((VLT_DATA.stats && VLT_DATA.stats.platforms_total) || Object.keys((VLT_DATA.stats && VLT_DATA.stats.by_source) || {}).length || 1);
    const dupRemoved = Number((VLT_DATA.stats && VLT_DATA.stats.duplicates_removed) || 0).toLocaleString("en-US");
    const modeNote = GLOBAL_WORK_MODE !== "all" ? ` • Đang lọc: ${getWorkModeLabel(GLOBAL_WORK_MODE)} (${vltJobs.length.toLocaleString("en-US")}/${allVltJobs.length.toLocaleString("en-US")})` : "";
    metaEl.textContent = `Cập nhật: ${gen} • ${platTotal} nền tảng VN (${scopeLbl})${modeNote} • ${vltJobs.length.toLocaleString("en-US")} tin sạch (từ ${rawScanned} tin, đã lọc ${dupRemoved} trùng) • Chặn trùng ${sentIdx.emails.size} email đã gửi.`;
  }

  const activeBucketJobs = buckets[VLT_ACTIVE_BUCKET] || [];
  populateVltCategorySelect(activeBucketJobs);
  const filtered = getFilteredVltBucketJobs(activeBucketJobs);

  // Sub-tab action banners (mutually exclusive per active bucket)
  const bulkBar = document.getElementById("vlt-email-bulk-bar");
  if (bulkBar) bulkBar.classList.toggle("hidden", VLT_ACTIVE_BUCKET !== "email");
  const zaloBar = document.getElementById("vlt-zalo-bulk-bar");
  if (zaloBar) zaloBar.classList.toggle("hidden", VLT_ACTIVE_BUCKET !== "zalo_phone");
  const ncBar = document.getElementById("vlt-nocontact-sync-bar");
  if (ncBar) ncBar.classList.toggle("hidden", VLT_ACTIVE_BUCKET !== "no_contact");

  if (VLT_ACTIVE_BUCKET === "email") {
    const selectedEmailJobs = VLT_SELECTED_IDS.size > 0
      ? buckets.email.filter(j => VLT_SELECTED_IDS.has(j.id))
      : filtered;
    const sentInTarget = selectedEmailJobs.filter(j => isJobAlreadySent(j)).length;
    const unsentRaw = selectedEmailJobs.filter(j => !isJobAlreadySent(j));
    const uniqueUnsent = dedupeVltEmailJobs(unsentRaw);
    const dupCollapsed = unsentRaw.length - uniqueUnsent.length;
    const globalPtUnsent = getGlobalUnsentPartTimeEmailJobs().length;

    setTxt("vlt-bulk-unsent-count", uniqueUnsent.length.toLocaleString("en-US"));
    setTxt("vlt-bulk-parttime-count", globalPtUnsent.toLocaleString("en-US"));
    const sumEl = document.getElementById("vlt-bulk-summary-text");
    if (sumEl) {
      const prefix = VLT_SELECTED_IDS.size > 0 ? `Đang chọn ${selectedEmailJobs.length} tin có mail` : `Danh sách hiện tại: ${selectedEmailJobs.length} tin có mail`;
      sumEl.textContent = `${prefix} • Khóa ${sentInTarget} tin đã gửi toàn hệ thống • Gộp ${dupCollapsed} tin trùng email NTD → Sẵn sàng gửi ${uniqueUnsent.length} email duy nhất (${globalPtUnsent} Part-Time toàn hệ thống).`;
    }
    const sendAllBtn = document.getElementById("btn-vlt-bulk-send-all");
    if (sendAllBtn) sendAllBtn.disabled = uniqueUnsent.length === 0;
    const ptSendBtn = document.getElementById("btn-vlt-bulk-parttime");
    if (ptSendBtn) ptSendBtn.disabled = globalPtUnsent === 0;
  } else if (VLT_ACTIVE_BUCKET === "zalo_phone") {
    const selectedZaloJobs = VLT_SELECTED_IDS.size > 0
      ? buckets.zalo_phone.filter(j => VLT_SELECTED_IDS.has(j.id))
      : filtered;
    const zaloDedupe = dedupeUnsentZaloJobs(selectedZaloJobs, { partTimeOnly: false });
    const ptZaloCnt = getGlobalUnsentPartTimeZaloJobs().length;
    setTxt("vlt-zalo-unsent-count", zaloDedupe.jobs.length.toLocaleString("en-US"));
    setTxt("vlt-zalo-parttime-count", ptZaloCnt.toLocaleString("en-US"));
    const zSumEl = document.getElementById("vlt-zalo-summary-text");
    if (zSumEl) {
      const prefix = VLT_SELECTED_IDS.size > 0 ? `Đang chọn ${selectedZaloJobs.length} tin Zalo` : `Danh sách hiện tại: ${selectedZaloJobs.length} tin Zalo`;
      zSumEl.textContent = `${prefix} • Chặn ${zaloDedupe.stats.alreadySentSkipped} SĐT đã nhắn trước đó + gộp ${zaloDedupe.stats.dupPhoneSkipped} tin trùng SĐT → Còn ${zaloDedupe.jobs.length} SĐT duy nhất (${ptZaloCnt} Part-Time toàn hệ thống).`;
    }
    const zOpenBtn = document.getElementById("btn-vlt-zalo-open-studio");
    if (zOpenBtn) zOpenBtn.disabled = zaloDedupe.jobs.length === 0;
    const zPtBtn = document.getElementById("btn-vlt-zalo-parttime");
    if (zPtBtn) zPtBtn.disabled = ptZaloCnt === 0;
  } else if (VLT_ACTIVE_BUCKET === "no_contact") {
    const ncVlt = buckets.no_contact.filter(j => j.source_platform === "vieclamtot");
    const ncVltPt = ncVlt.filter(isPartTimeJob);
    const revCnt = Number(VLT_DATA.revealed_phones_count || 0);
    const ncSum = document.getElementById("vlt-nocontact-summary-text");
    if (ncSum) {
      ncSum.textContent = `Hiện có ${ncVlt.length.toLocaleString("en-US")} tin Việc Làm Tốt chưa lộ SĐT (gồm ${ncVltPt.length.toLocaleString("en-US")} tin Part-Time). Đã đồng bộ lưu riêng: ${revCnt} SĐT. Mở tin trên Chrome + bấm "Hiện số" để Extension tự đẩy về Tab Zalo/SĐT!`;
    }
  }

  updateVltSelectionUI();

  const grid = document.getElementById("vlt-jobs-grid");
  const pagBar = document.getElementById("vlt-pagination-bar");
  const countEl = document.getElementById("vlt-results-count");
  if (!grid) return;

  const total = filtered.length;
  const totalPages = Math.max(1, Math.ceil(total / VLT_PAGE_SIZE));
  if (VLT_CURRENT_PAGE > totalPages) VLT_CURRENT_PAGE = totalPages;
  if (VLT_CURRENT_PAGE < 1) VLT_CURRENT_PAGE = 1;
  const startIdx = (VLT_CURRENT_PAGE - 1) * VLT_PAGE_SIZE;
  const slice = filtered.slice(startIdx, startIdx + VLT_PAGE_SIZE);

  if (countEl) {
    countEl.innerHTML = `Tìm thấy <strong>${total.toLocaleString("en-US")}</strong> tin Việc Làm Tốt • Đang xem trang <strong>${VLT_CURRENT_PAGE}/${totalPages}</strong>`;
  }

  if (vltJobs.length === 0) {
    grid.innerHTML = `
      <div class="panel-section-card" style="grid-column:1/-1; text-align:center; padding:36px 20px;">
        <h3 style="margin:0 0 6px;">Chưa có dữ liệu Việc Làm Tốt</h3>
        <p style="margin:0 0 14px; color:#64748b;">Bấm "Quét Toàn Bộ Việc Làm Tốt" ở trên để thu thập toàn bộ tin phù hợp năng lực &amp; tự động chia 3 mục liên hệ.</p>
        <button class="btn btn-accent btn-sm" type="button" onclick="startVltCrawl()"><i class="fa-solid fa-arrows-rotate"></i> Quét Toàn Bộ Ngay</button>
      </div>
    `;
    if (pagBar) pagBar.innerHTML = "";
    return;
  }

  if (slice.length === 0) {
    grid.innerHTML = `
      <div class="panel-section-card" style="grid-column:1/-1; text-align:center; padding:32px 20px;">
        <h3 style="margin:0 0 6px;">Không có tin nào khớp bộ lọc trong mục này</h3>
        <p style="margin:0 0 12px; color:#64748b;">Thử xóa từ khóa hoặc chuyển sang mục liên hệ khác.</p>
        <button class="btn btn-primary btn-sm" type="button" onclick="resetVltFilters()">Đặt lại bộ lọc</button>
      </div>
    `;
    if (pagBar) pagBar.innerHTML = "";
    return;
  }

  grid.innerHTML = slice.map(j => {
    const st = getJobState(j.id);
    const alreadySent = isJobAlreadySent(j);
    const status = alreadySent ? (st.status && st.status !== "new" ? st.status : "sent") : (st.status || "new");
    const em = getEffectiveHrEmail(j, st);
    const zaloUrl = getZaloLinkForJob(j);
    const fit = Number(j.fit_score || 78);
    const fitCls = fit >= 82 ? "fit-high" : (fit >= 68 ? "fit-mid" : "fit-low");
    const isSel = VLT_SELECTED_IDS.has(j.id);
    const applyUrl = normalizeJobUrl(j.apply_url);

    let contactStrip = "";
    if (VLT_ACTIVE_BUCKET === "email" && em) {
      contactStrip = `
        <div class="contact-strip email-ok">
          <div class="contact-strip-main">
            <i class="fa-solid fa-envelope-circle-check"></i>
            <span class="contact-val" title="${escapeAttr(em)}">${escapeHtml(em)}</span>
          </div>
          <span style="font-size:0.69rem; font-weight:700; white-space:nowrap;">${j.contact_phone ? `MX OK • ${escapeHtml(j.contact_phone)}` : "MX OK"}</span>
        </div>
      `;
    } else if (VLT_ACTIVE_BUCKET === "zalo_phone" && (j.contact_phone || zaloUrl)) {
      contactStrip = `
        <div class="contact-strip zalo-ok">
          <div class="contact-strip-main">
            <i class="fa-solid fa-phone-volume"></i>
            <span class="contact-val">SĐT / Zalo: ${escapeHtml(j.contact_phone || zaloUrl)}</span>
          </div>
          ${zaloUrl ? `<a href="${escapeAttr(zaloUrl)}" target="_blank" rel="noopener noreferrer" style="font-size:0.72rem; font-weight:700; color:#0068ff;">Chat Zalo ↗</a>` : ""}
        </div>
      `;
    } else {
      contactStrip = `
        <div class="contact-strip portal-only">
          <div class="contact-strip-main">
            <i class="fa-solid fa-circle-info"></i>
            <span class="contact-val">Không có mail / SĐT công khai</span>
          </div>
          <span style="font-size:0.69rem; font-weight:700;">Nộp trên web</span>
        </div>
      `;
    }

    const skillsHtml = (j.matched_skills || []).length
      ? `<div class="vlt-skill-row">${j.matched_skills.slice(0, 3).map(s => `<span class="vlt-skill-chip">${escapeHtml(s)}</span>`).join("")}</div>`
      : "";

    let actionSecondary = "";
    const zaloAlready = isZaloPhoneAlreadySent(j);
    if (VLT_ACTIVE_BUCKET === "email" && em) {
      actionSecondary = alreadySent
        ? `<button class="btn btn-xs" type="button" disabled title="Đã gửi (đồng bộ toàn hệ thống)"><i class="fa-solid fa-check-double"></i> Đã gửi ✓</button>`
        : `<button class="btn btn-xs btn-success" type="button" onclick="quickQueueAndOpenBulk('${escapeAttr(j.id)}')"><i class="fa-solid fa-paper-plane"></i> Gửi</button>`;
    } else if (VLT_ACTIVE_BUCKET === "zalo_phone") {
      actionSecondary = zaloAlready
        ? `<button class="btn btn-xs" type="button" disabled title="Đã nhắn Zalo số này"><i class="fa-solid fa-check-double"></i> Đã nhắn Zalo ✓</button>`
        : `<button class="btn btn-xs btn-zalo-solid" type="button" onclick="quickSendOneZalo('${escapeAttr(j.id)}')" title="Chép mẫu + mở Zalo PC + dán sẵn"><i class="fa-solid fa-comments"></i> Mở &amp; Dán Zalo</button>
           <button class="btn btn-xs btn-zalo" type="button" onclick="copyZaloTemplate('${escapeAttr(j.id)}')"><i class="fa-regular fa-copy"></i></button>`;
    } else {
      actionSecondary = `<button class="btn btn-xs btn-primary" type="button" onclick="promptSaveVltPhone('${escapeAttr(j.id)}')" title="Nhập SĐT bạn vừa bấm Hiện số trên Việc Làm Tốt để chuyển vào Tab Zalo"><i class="fa-solid fa-phone-plus"></i> + Lưu SĐT</button>`;
    }

    return `
      <article class="job-card ${isSel ? "is-selected" : ""} ${(alreadySent || zaloAlready) ? "is-already-sent" : ""}">
        <div class="job-card-top">
          <label class="card-select-check ${isSel ? "checked" : ""}">
            <input type="checkbox" ${isSel ? "checked" : ""} onchange="toggleVltSelectJob('${escapeAttr(j.id)}')" />
            <span>Chọn</span>
          </label>
          <div class="card-top-badges">
            <span class="source-pill">${escapeHtml(j.source || "Việc Làm Tốt")}</span>
            ${isPartTimeJob(j) ? `<span class="parttime-pill">Part-Time</span>` : ""}
            ${zaloAlready ? `<span class="zalo-sent-badge">Đã nhắn Zalo ✓</span>` : ""}
            <span class="mode-pill ${VLT_ACTIVE_BUCKET === "zalo_phone" ? "zalo" : ""}">${escapeHtml(j.work_mode || j.contract_type_name || "Việc Làm Tốt")}</span>
            <span class="fit-pill ${fitCls}">${fit}% Fit</span>
          </div>
        </div>

        <div class="job-card-body">
          <h3 class="job-title">
            <a href="#" onclick="event.preventDefault(); openStudio('${escapeAttr(j.id)}', 'overview')">${escapeHtml(j.title)}</a>
          </h3>
          <div class="job-company-row">
            <span><i class="fa-regular fa-building"></i> ${escapeHtml(j.company)}</span>
            ${alreadySent ? `<span class="status-badge st-sent"><i class="fa-solid fa-check-double"></i> Đã gửi (Đồng bộ)</span>` : renderStatusBadge(status)}
          </div>
          <div class="job-meta-row">
            <span><i class="fa-solid fa-location-dot"></i> ${escapeHtml(j.location || "TP.HCM")}</span>
            <span><i class="fa-solid fa-sack-dollar"></i> ${escapeHtml(j.salary || "Thỏa thuận")}</span>
            <span><i class="fa-solid fa-briefcase"></i> ${escapeHtml(j.job_type_name || getCategoryLabel(j.category))}</span>
          </div>
          <p class="job-summary-snippet">${escapeHtml(j.summary || "")}</p>
          ${skillsHtml}
        </div>

        ${contactStrip}

        <div class="job-card-footer">
          <button class="btn btn-xs btn-primary btn-main-studio" type="button" onclick="openStudio('${escapeAttr(j.id)}', '${em || j.contact_phone ? "email" : "cv"}')">
            <i class="fa-solid fa-wand-magic-sparkles"></i> Studio &amp; CV
          </button>
          ${actionSecondary}
          <a class="btn btn-xs" href="${escapeAttr(applyUrl || "#")}" target="_blank" rel="noopener noreferrer" title="Mở tin gốc trên Việc Làm Tốt">
            <i class="fa-solid fa-arrow-up-right-from-square"></i>${VLT_ACTIVE_BUCKET === "no_contact" ? " Mở web" : ""}
          </a>
        </div>
      </article>
    `;
  }).join("");

  if (pagBar) {
    pagBar.innerHTML = `
      <span style="font-size:0.8rem; color:#475569;">Hiển thị ${startIdx + 1}–${Math.min(startIdx + slice.length, total)} trên <strong>${total.toLocaleString("en-US")}</strong> tin</span>
      <div class="pagination-btns">
        <button class="btn btn-xs" type="button" ${VLT_CURRENT_PAGE <= 1 ? "disabled" : ""} onclick="goVltPage(1)">« Đầu</button>
        <button class="btn btn-xs" type="button" ${VLT_CURRENT_PAGE <= 1 ? "disabled" : ""} onclick="goVltPage(${VLT_CURRENT_PAGE - 1})">‹ Trước</button>
        <span style="font-size:0.8rem; font-weight:700; padding:0 8px;">Trang ${VLT_CURRENT_PAGE} / ${totalPages}</span>
        <button class="btn btn-xs" type="button" ${VLT_CURRENT_PAGE >= totalPages ? "disabled" : ""} onclick="goVltPage(${VLT_CURRENT_PAGE + 1})">Sau ›</button>
        <button class="btn btn-xs" type="button" ${VLT_CURRENT_PAGE >= totalPages ? "disabled" : ""} onclick="goVltPage(${totalPages})">Cuối »</button>
      </div>
    `;
  }
}

function goVltPage(p) {
  VLT_CURRENT_PAGE = Math.max(1, Number(p) || 1);
  renderVieclamtotView();
  window.scrollTo({ top: 140, behavior: "smooth" });
}

function setVltBucket(bucket) {
  VLT_ACTIVE_BUCKET = ["email", "zalo_phone", "no_contact"].includes(bucket) ? bucket : "email";
  VLT_CURRENT_PAGE = 1;
  renderVieclamtotView();
}

function toggleVltSelectJob(jobId) {
  if (VLT_SELECTED_IDS.has(jobId)) VLT_SELECTED_IDS.delete(jobId);
  else VLT_SELECTED_IDS.add(jobId);
  renderVieclamtotView();
}

function toggleVltSelectPage() {
  const buckets = partitionVltJobs(getModeFilteredVltJobs());
  const filtered = getFilteredVltBucketJobs(buckets[VLT_ACTIVE_BUCKET] || []);
  const startIdx = (VLT_CURRENT_PAGE - 1) * VLT_PAGE_SIZE;
  const slice = filtered.slice(startIdx, startIdx + VLT_PAGE_SIZE);
  const allSelected = slice.length > 0 && slice.every(j => VLT_SELECTED_IDS.has(j.id));
  slice.forEach(j => {
    if (allSelected) VLT_SELECTED_IDS.delete(j.id);
    else VLT_SELECTED_IDS.add(j.id);
  });
  renderVieclamtotView();
}

function resetVltFilters() {
  const s = document.getElementById("vlt-search-input");
  const src = document.getElementById("vlt-filter-source");
  const c = document.getElementById("vlt-filter-category");
  const ct = document.getElementById("vlt-filter-contract");
  const sf = document.getElementById("vlt-filter-sent");
  const sb = document.getElementById("vlt-sort-by");
  const hs = document.getElementById("vlt-hide-sent-toggle");
  if (s) s.value = "";
  if (src) src.value = "all";
  if (c) c.value = "all";
  if (ct) ct.value = "all";
  if (sf) sf.value = "all";
  if (sb) sb.value = "fit_desc";
  if (hs) hs.checked = false;
  VLT_ACTIVE_SOURCE = "all";
  VLT_SELECTED_IDS.clear();
  VLT_CURRENT_PAGE = 1;
  renderVieclamtotView();
}

async function openVltBulkSend(options = {}) {
  const partTimeOnly = Boolean(options && typeof options === "object" && !options.target && options.partTimeOnly);
  // Always sync latest sent_history & blocklist across entire system before queueing
  await checkLocalMailerHealth(true);

  if (partTimeOnly) {
    const ptJobs = getGlobalUnsentPartTimeEmailJobs();
    if (ptJobs.length === 0) {
      showToast("Không còn job Part-Time có email chưa gửi trên toàn hệ thống!", 4500);
      renderVieclamtotView();
      return;
    }
    openBulkModal(null, { allSystem: true, workMode: "part_time" });
    appendBulkLog(`[PART-TIME TOÀN HỆ THỐNG] Đã lọc ${ptJobs.length} email Part-Time duy nhất chưa từng gửi!`);
    return;
  }

  const buckets = partitionVltJobs(getModeFilteredVltJobs());
  const emailJobs = buckets.email || [];
  let candidates = VLT_SELECTED_IDS.size > 0
    ? emailJobs.filter(j => VLT_SELECTED_IDS.has(j.id))
    : getFilteredVltBucketJobs(emailJobs);

  if (candidates.length === 0) {
    showToast("Không có tin có mail nào trong danh sách hiện tại.");
    return;
  }

  const deduped = dedupeUnsentEmailJobs(candidates, { workMode: GLOBAL_WORK_MODE });
  if (deduped.jobs.length === 0) {
    showToast(`Tất cả ${deduped.stats.alreadySentSkipped} tin có mail này đã được gửi trước đó (đồng bộ toàn hệ thống)!`, 4500);
    renderVieclamtotView();
    return;
  }

  const ids = deduped.jobs.map(j => j.id);
  openBulkModal(ids, { workMode: GLOBAL_WORK_MODE });
  appendBulkLog(
    `[ĐA NỀN TẢNG VN] Đã lọc bỏ ${deduped.stats.alreadySentSkipped} tin đã gửi (đồng bộ toàn hệ thống) & ${deduped.stats.dupEmailSkipped} tin trùng email NTD → Sẵn sàng gửi ${deduped.jobs.length} email duy nhất!`
  );
}

async function loadVieclamtotData(silent = true) {
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/vieclamtot/data`);
    const data = await resp.json();
    if (data && data.ok) {
      VLT_DATA = data;
      syncSentHistoryFromPayload(data);
      renderAll();
      if (!silent) showToast(`Đã tải ${(data.jobs || []).length.toLocaleString("en-US")} tin Việc Làm Tốt & đồng bộ lịch sử gửi!`);
    }
  } catch (e) {
    if (!silent) showToast("Chưa tải được dữ liệu Việc Làm Tốt từ server local.");
  }
}

function updateVltCrawlProgressUI(st) {
  const box = document.getElementById("vlt-crawl-progress");
  const phaseEl = document.getElementById("vlt-crawl-phase");
  const pctEl = document.getElementById("vlt-crawl-pct");
  const fillEl = document.getElementById("vlt-crawl-bar-fill");
  const statsEl = document.getElementById("vlt-crawl-live-stats");
  const startBtn = document.getElementById("btn-vlt-crawl");
  const stopBtn = document.getElementById("btn-vlt-crawl-stop");

  const running = Boolean(st && st.running);
  if (startBtn) startBtn.disabled = running;
  if (stopBtn) stopBtn.classList.toggle("hidden", !running);
  if (box) box.classList.toggle("hidden", !running && !st?.error);

  if (phaseEl) phaseEl.textContent = st?.phase || "Đang quét...";
  const tTotal = Number(st?.tasks_total || st?.pages_total || 0);
  const tDone = Number(st?.tasks_done || 0);
  const pct = tTotal > 0 ? Math.min(99, Math.round((tDone / tTotal) * 100)) : (running ? 5 : 100);
  if (pctEl) pctEl.textContent = `${running ? pct : 100}%`;
  if (fillEl) fillEl.style.width = `${running ? pct : 100}%`;
  if (statsEl) {
    statsEl.textContent = `Nhóm: ${tDone}/${tTotal} • Trang đã quét: ${st?.pages_done || 0} • Tin thô: ${(st?.raw_scanned || 0).toLocaleString("en-US")} • Phù hợp năng lực: ${(st?.matched || 0).toLocaleString("en-US")} • Thời gian: ${st?.elapsed_sec || 0}s`;
  }
  const platLiveEl = document.getElementById("vlt-crawl-platforms-live");
  if (platLiveEl && st?.platforms_status) {
    platLiveEl.innerHTML = Object.values(st.platforms_status).map(ps => {
      const done = ps.status === "done";
      return `<span class="vlt-platform-live-badge ${done ? "done" : ""}">${escapeHtml(ps.label)}: ${ps.count || 0}${done ? " ✓" : "..."}</span>`;
    }).join("");
  }
}

function pollVltCrawlStatus() {
  if (VLT_CRAWL_POLL_TIMER) clearInterval(VLT_CRAWL_POLL_TIMER);
  VLT_CRAWL_POLL_TIMER = setInterval(async () => {
    try {
      const resp = await fetch(`${getBulkMailerBaseUrl()}/api/vieclamtot/crawl-status`);
      const st = await resp.json();
      updateVltCrawlProgressUI(st);
      if (!st.running) {
        clearInterval(VLT_CRAWL_POLL_TIMER);
        VLT_CRAWL_POLL_TIMER = null;
        await loadVieclamtotData(true);
        if (st.error) {
          showToast("Quét Việc Làm Tốt lỗi: " + st.error, 5000);
        } else {
          const c = st.counts || {};
          showToast(
            `Quét xong Việc Làm Tốt: ${st.matched || 0} tin (Mail: ${c.email || 0} • Zalo/SĐT: ${c.zalo_phone || 0} • Khác: ${c.no_contact || 0})`,
            5500
          );
        }
      }
    } catch (e) {}
  }, 1500);
}

async function startVltCrawl() {
  const scope = document.getElementById("vlt-crawl-scope")?.value || "hcmc_and_remote";
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/vieclamtot/crawl`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scope })
    });
    const data = await resp.json();
    if (!data.ok) {
      showToast("Không thể khởi chạy quét Việc Làm Tốt: " + (data.error || "Unknown"));
      return;
    }
    updateVltCrawlProgressUI(data.state || { running: true, phase: "Đang quét Việc Làm Tốt..." });
    pollVltCrawlStatus();
    showToast("Đã bắt đầu quét toàn bộ Việc Làm Tốt theo năng lực!", 4000);
  } catch (err) {
    showToast("Lỗi kết nối server local (/api/vieclamtot/crawl): " + err.message);
  }
}

async function stopVltCrawl() {
  try {
    await fetch(`${getBulkMailerBaseUrl()}/api/vieclamtot/crawl`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "stop" })
    });
    showToast("Đang dừng quét & lưu các tin đã thu thập...");
  } catch (e) {}
}

async function syncVltSentSystemNow() {
  await checkLocalMailerHealth(false);
  await loadCachedGmailStatus();
  renderAll();
  const idx = buildSystemSentIndex();
  showToast(`Đã đồng bộ toàn hệ thống: ${idx.emails.size} email & ${idx.ids.size} job ID đã gửi sẽ không bị gửi trùng!`, 4200);
}

// ============================================================================
// SERVER CRAWL TRIGGER & HEALTH / BLOCKLIST / CSV EXPORT
// ============================================================================

async function triggerWorldwideCrawl() {
  const btn = document.getElementById("btn-crawl-worldwide");
  const rBtn = document.getElementById("btn-radar-crawl-now");
  if (btn) { btn.disabled = true; btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Đang quét Job...`; }
  if (rBtn) { rBtn.disabled = true; rBtn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Đang quét ATS &amp; Nguồn...`; }
  showToast("Đang quét lại Greenhouse, Ashby, Lever, Workable (Career-Ops), Việc Làm Tốt, LinkedIn VN, YBox, Remote APIs...", 6500);
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/crawl-worldwide`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target_total: 7500 })
    });
    const data = await resp.json();
    if (data.ok) {
      showToast(`Đã cập nhật ${data.total} job & ${data.sources_count} nguồn! Đang tải lại trang...`, 3500);
      setTimeout(() => window.location.reload(), 1200);
    } else {
      showToast("Lỗi crawl: " + (data.error || "Unknown"));
    }
  } catch (err) {
    showToast("Không gọi được /api/crawl-worldwide: " + err.message);
  } finally {
    if (btn) { btn.disabled = false; btn.innerHTML = `<i class="fa-solid fa-arrows-rotate"></i> Quét 5.000+ Job`; }
    if (rBtn) { rBtn.disabled = false; rBtn.innerHTML = `<i class="fa-solid fa-arrows-rotate"></i> Quét Job Mới Ngay`; }
  }
}

async function checkLocalMailerHealth(silent = true) {
  const statusEl = document.getElementById("bulk-health-status");
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/health`);
    const data = await resp.json();
    if (data && data.ok) {
      if (data.accounts) {
        ACCOUNTS_STATE = data.accounts;
        renderHeaderAccountPill();
        renderBulkAccountBar();
      }
      if (data.external_repos) {
        SOURCES_CATALOG.external_repos = data.external_repos;
        renderExternalReposBar();
      }
      if (data.sources_count) {
        SOURCES_CATALOG.total = Math.max(Number(SOURCES_CATALOG.total || 0), Number(data.sources_count));
      }
      syncSentHistoryFromPayload(data);
      if (statusEl) {
        statusEl.textContent = `Server OK • ${data.sources_count || 4000} nguồn • Chặn ${data.blocklist_count || 0} bounce`;
      }
    }
    const blResp = await fetch(`${getBulkMailerBaseUrl()}/api/blocklist`);
    const blData = await blResp.json();
    if (blData && blData.ok && blData.emails) {
      BLOCKLIST_SET = new Set(Object.keys(blData.emails).map(x => x.toLowerCase()));
      invalidateSentIndex();
    }
    renderKpis(getModeFilteredHubJobs());
    renderSystemHeroBar();
    updateWorkModeGateCounts();
    updateSelectionUI();
  } catch (e) {
    if (statusEl) statusEl.textContent = "Offline mode (chạy run_job_hub.bat để gửi Gmail)";
    if (!silent) showToast("Server Gmail local chưa chạy.");
  }
}

// ============================================================================
// ASSISTED PHONE SYNC & ZALO PC BULK STUDIO
// ============================================================================

async function promptSaveVltPhone(jobId) {
  const job = findJobById(jobId);
  if (!job) return;
  const raw = window.prompt(
    `Nhập SĐT bạn vừa bấm "Hiện số" cho:\n${job.title}\n(${job.company || "Nhà tuyển dụng"})`,
    ""
  );
  if (raw === null) return;
  const clean = normalizeVnPhoneJs(raw);
  if (!clean) {
    showToast("SĐT không hợp lệ (cần 10 số di động VN bắt đầu bằng 03/05/07/08/09, không chứa dấu *).", 4500);
    return;
  }
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/vieclamtot/save-phone`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        phone: clean,
        job_id: job.id,
        list_id: job.list_id || "",
        apply_url: job.apply_url || "",
        source: "manual_ui",
        title: job.title || ""
      })
    });
    const data = await resp.json();
    if (!resp.ok || !data.ok) {
      showToast("Chưa lưu được SĐT: " + (data.error || `HTTP ${resp.status}`), 4500);
      return;
    }
    await loadVieclamtotData(true);
    renderVieclamtotView();
    showToast(`✓ Đã lưu SĐT ${clean} và chuyển tin sang tab Có Zalo / SĐT!`, 4500);
  } catch (err) {
    showToast("Lỗi kết nối server 8787: " + err.message);
  }
}

function filterVltNoContactPartTime() {
  const srcSel = document.getElementById("vlt-filter-source");
  const ctSel = document.getElementById("vlt-filter-contract");
  VLT_ACTIVE_SOURCE = "Việc Làm Tốt";
  if (srcSel) srcSel.value = "Việc Làm Tốt";
  if (ctSel) ctSel.value = "part_time_all";
  VLT_CURRENT_PAGE = 1;
  renderVieclamtotView();
  showToast("Đã lọc: Việc Làm Tốt Part-Time chưa có SĐT công khai.");
}

function openNextVltForPhoneReveal() {
  const buckets = partitionVltJobs(getModeFilteredVltJobs());
  const filtered = getFilteredVltBucketJobs(buckets.no_contact || []).filter(j => j.apply_url);
  if (!filtered.length) {
    showToast("Không có tin nào có link trong danh sách hiện tại.");
    return;
  }
  const vltPrefer = filtered.filter(j => j.source_platform === "vieclamtot");
  const pool = vltPrefer.length ? vltPrefer : filtered;
  if (VLT_REVEAL_STEP_IDX >= pool.length) VLT_REVEAL_STEP_IDX = 0;
  const target = pool[VLT_REVEAL_STEP_IDX++];
  window.open(target.apply_url, "_blank", "noopener,noreferrer");
  showToast(`Đang mở tin #${VLT_REVEAL_STEP_IDX}/${pool.length}: ${target.title}. Hãy bấm "Nhấn để hiện số" trên Chrome!`);
}

function appendZaloLog(msg) {
  const box = document.getElementById("zalo-bulk-log");
  if (!box) return;
  const ts = new Date().toLocaleTimeString("vi-VN");
  box.textContent += `\n[${ts}] ${msg}`;
  box.scrollTop = box.scrollHeight;
}

function updateZaloEnvBadges() {
  const envEl = document.getElementById("zalo-pc-status-badge");
  const qEl = document.getElementById("zalo-quota-badge");
  const totEl = document.getElementById("zalo-sent-total-badge");
  const lim = Math.min(40, Math.max(1, Number(document.getElementById("zalo-daily-limit")?.value || 25)));
  if (envEl) {
    if (ZALO_ENV && ZALO_ENV.zalo_running) {
      envEl.textContent = `Zalo PC Đang Mở ✓ (${ZALO_ENV.window_title || "Zalo"})`;
    } else if (ZALO_ENV && ZALO_ENV.zalo_installed) {
      envEl.textContent = "Đã cài Zalo PC (Mở Zalo PC để gửi tự động)";
    } else {
      envEl.textContent = "Chưa nhận diện Zalo PC / Chạy chế độ Web";
    }
  }
  if (qEl) qEl.textContent = `Hôm nay: ${ZALO_TODAY_COUNT} / ${lim} tin`;
  if (totEl) totEl.textContent = `Đã nhắn lịch sử: ${ZALO_SENT_PHONES.size} SĐT`;
}

async function refreshZaloStatus(silent = true) {
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/zalo/status`);
    const data = await resp.json();
    if (data && data.ok) {
      ZALO_ENV = data.env || {};
      ZALO_TODAY_COUNT = Number(data.today_count || 0);
      ZALO_SENT_TOTAL = Number(data.sent_total || 0);
      if (Array.isArray(data.sent_phones)) {
        data.sent_phones.forEach(p => { const cp = normalizeVnPhoneJs(p); if (cp) ZALO_SENT_PHONES.add(cp); });
      }
      if (Array.isArray(data.sent_ids)) {
        data.sent_ids.forEach(id => { if (id) ZALO_SENT_IDS.add(String(id)); });
      }
      updateZaloEnvBadges();
      return data;
    }
  } catch (e) {
    if (!silent) showToast("Không lấy được trạng thái Zalo từ server.");
  }
  return null;
}

function getZaloModalJobsWithStats() {
  const combined = getCombinedSystemJobsPool();
  const byId = new Map(combined.map(j => [j.id, j]));
  let pool;
  if (ZALO_BULK_PARTTIME_ONLY) {
    pool = combined;
  } else if (ZALO_BULK_QUEUE_IDS.length > 0) {
    pool = ZALO_BULK_QUEUE_IDS.map(id => byId.get(id)).filter(Boolean);
  } else {
    const buckets = partitionVltJobs(getVltJobs());
    pool = VLT_SELECTED_IDS.size > 0
      ? (buckets.zalo_phone || []).filter(j => VLT_SELECTED_IDS.has(j.id))
      : getFilteredVltBucketJobs(buckets.zalo_phone || []);
  }
  const deduped = dedupeUnsentZaloJobs(pool, { partTimeOnly: ZALO_BULK_PARTTIME_ONLY });
  return {
    jobs: deduped.jobs.slice(0, 200),
    allCount: deduped.jobs.length,
    stats: deduped.stats
  };
}

function renderZaloBulkTable(statusMap = {}) {
  const tbody = document.getElementById("zalo-bulk-tbody");
  if (!tbody) return;
  const { jobs, allCount, stats } = getZaloModalJobsWithStats();
  const ptAvail = getGlobalUnsentPartTimeZaloJobs().length;

  const ptBar = document.getElementById("zalo-parttime-bar");
  const ptBtn = document.getElementById("btn-zalo-parttime-only");
  const startBtn = document.getElementById("btn-zalo-start-batch");
  const sumEl = document.getElementById("zalo-dedupe-summary");
  if (ptBar) ptBar.classList.toggle("is-active", ZALO_BULK_PARTTIME_ONLY);
  if (ptBtn) {
    ptBtn.className = ZALO_BULK_PARTTIME_ONLY ? "btn btn-success btn-sm" : "btn btn-warning btn-sm";
    ptBtn.innerHTML = ZALO_BULK_PARTTIME_ONLY
      ? `<i class="fa-solid fa-check-double"></i> Đang Lọc: Chỉ Job Part-Time (${allCount} SĐT) — Bấm để tắt`
      : `<i class="fa-solid fa-clock"></i> Chỉ Lọc Toàn Bộ Job Part-Time (<span id="zalo-parttime-avail-count">${ptAvail.toLocaleString("en-US")}</span> SĐT)`;
  }
  if (startBtn) {
    startBtn.innerHTML = ZALO_BULK_PARTTIME_ONLY
      ? `<i class="fa-solid fa-paper-plane"></i> Gửi Zalo Chỉ Job Part-Time (${jobs.length} SĐT)`
      : `<i class="fa-solid fa-paper-plane"></i> Bắt Đầu Gửi Hàng Loạt (${jobs.length} SĐT)`;
  }
  if (sumEl) {
    const ptPart = ZALO_BULK_PARTTIME_ONLY ? ` + ${stats.nonPartTimeSkipped} job không phải Part-time` : "";
    sumEl.textContent = `Đã khóa ${stats.alreadySentSkipped} SĐT đã nhắn trước đó + ${stats.dupPhoneSkipped} trùng SĐT${ptPart} → Hiển thị ${jobs.length}/${allCount} SĐT duy nhất sẵn sàng.`;
  }

  if (jobs.length === 0) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align:center;padding:22px;color:#64748b;">Không còn SĐT chưa nhắn trong bộ lọc này. Hãy sang tab "Không có liên lạc" để mở Việc Làm Tốt &amp; lấy thêm SĐT!</td></tr>`;
    return;
  }

  tbody.innerHTML = jobs.map((j, idx) => {
    const stTag = statusMap[j.id] || (idx === ZALO_STEP_INDEX
      ? `<span class="status-badge st-queued">Sắp mở (#${idx + 1})</span>`
      : `<span class="status-badge st-queued">Sẵn sàng</span>`);
    return `
      <tr id="zalo-row-${escapeAttr(j.id)}">
        <td>${idx + 1}</td>
        <td>
          <strong>${escapeHtml(j.company)}</strong>
          ${isPartTimeJob(j) ? `<span class="parttime-pill" style="margin-left:4px;">Part-Time</span>` : ""}
          <div style="font-size:0.75rem;color:#64748b;">${escapeHtml(j.title)}</div>
        </td>
        <td><strong>${escapeHtml(j.contact_phone)}</strong></td>
        <td style="font-size:0.78rem;">${escapeHtml(j.location || "TP.HCM")}</td>
        <td id="zalo-res-${escapeAttr(j.id)}">${stTag}</td>
      </tr>
    `;
  }).join("");
}

async function openZaloBulkModal(options = {}) {
  const partTimeOnly = Boolean(options && typeof options === "object" && !options.target && options.partTimeOnly);
  ZALO_BULK_PARTTIME_ONLY = partTimeOnly;
  ZALO_STEP_INDEX = 0;
  ZALO_BULK_QUEUE_IDS = Array.isArray(options?.presetIds) ? [...options.presetIds] : [];
  const tplEl = document.getElementById("zalo-bulk-template");
  if (tplEl && !tplEl.value.trim()) tplEl.value = ZALO_DEFAULT_TPL;
  await refreshZaloStatus(true);
  renderZaloBulkTable();
  document.getElementById("zalo-bulk-backdrop")?.classList.add("open");
}

function closeZaloBulkModal() {
  document.getElementById("zalo-bulk-backdrop")?.classList.remove("open");
}

function toggleZaloPartTimeOnly() {
  ZALO_BULK_PARTTIME_ONLY = !ZALO_BULK_PARTTIME_ONLY;
  ZALO_STEP_INDEX = 0;
  renderZaloBulkTable();
  const { jobs } = getZaloModalJobsWithStats();
  appendZaloLog(
    ZALO_BULK_PARTTIME_ONLY
      ? `Bật lọc CHỈ ZALO PART-TIME (${jobs.length} SĐT sẵn sàng).`
      : `Tắt lọc chỉ Part-Time (${jobs.length} SĐT sẵn sàng).`
  );
}

async function quickSendOneZalo(jobId) {
  const job = findJobById(jobId);
  if (!job) return;
  if (isZaloPhoneAlreadySent(job)) {
    showToast("SĐT / tin này đã được nhắn Zalo trước đó!");
    return;
  }
  const ph = normalizeVnPhoneJs(job.contact_phone);
  if (!ph) {
    showToast("Tin này chưa có SĐT hợp lệ.");
    return;
  }
  showToast(`Đang chép tin nhắn & mở Zalo PC tới ${ph}...`);
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/zalo/send-one`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        mode: "desktop_paste_only",
        job_id: job.id,
        company: job.company,
        title: job.title,
        location: job.location,
        apply_url: job.apply_url,
        phone: ph
      })
    });
    const data = await resp.json();
    if (!resp.ok || !data.ok) {
      showToast("Không mở được Zalo PC: " + (data.error || `HTTP ${resp.status}`), 5000);
      return;
    }
    showToast(`✓ Đã mở & dán sẵn nội dung tới ${ph} trên Zalo PC! Hãy kiểm tra và bấm Enter gửi.`, 5500);
  } catch (err) {
    showToast("Lỗi gọi /api/zalo/send-one: " + err.message);
  }
}

async function runZaloDryRun() {
  const { jobs } = getZaloModalJobsWithStats();
  if (!jobs.length) {
    showToast("Không có SĐT nào trong danh sách.");
    return;
  }
  const tpl = document.getElementById("zalo-bulk-template")?.value || ZALO_DEFAULT_TPL;
  const dailyLimit = Number(document.getElementById("zalo-daily-limit")?.value || 25);
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/zalo/bulk-start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        mode: "dry_run",
        part_time_only: ZALO_BULK_PARTTIME_ONLY,
        daily_limit: dailyLimit,
        template: tpl,
        items: jobs
      })
    });
    const data = await resp.json();
    if (!resp.ok || !data.ok) {
      appendZaloLog("Dry-run lỗi: " + (data.error || `HTTP ${resp.status}`));
      return;
    }
    const sm = {};
    (data.results || []).forEach(r => {
      if (r.status === "validated_dry_run") {
        sm[r.id] = `<span class="status-badge st-sent">Hợp lệ (Dry-run)</span>`;
      } else {
        sm[r.id] = `<span class="status-badge st-rejected">${escapeHtml(r.status)}</span>`;
      }
    });
    renderZaloBulkTable(sm);
    appendZaloLog(`Dry-Run xong: ${data.ready_count} SĐT sẵn sàng, bỏ qua ${data.skipped_count} (Giới hạn ngày: ${data.today_count}/${data.daily_limit}).`);
  } catch (err) {
    appendZaloLog("Dry-run lỗi kết nối: " + err.message);
  }
}

async function runZaloStepNext() {
  const { jobs } = getZaloModalJobsWithStats();
  if (!jobs.length) { showToast("Hết danh sách SĐT!"); return; }
  if (ZALO_STEP_INDEX >= jobs.length) ZALO_STEP_INDEX = 0;
  const job = jobs[ZALO_STEP_INDEX];
  const tpl = document.getElementById("zalo-bulk-template")?.value || ZALO_DEFAULT_TPL;
  const mode = document.getElementById("zalo-mode-select")?.value === "webhook_custom" ? "webhook_custom" : "desktop_paste_only";
  const whUrl = document.getElementById("zalo-webhook-url")?.value || "";
  appendZaloLog(`[Bước ${ZALO_STEP_INDEX + 1}/${jobs.length}] Mở & dán tới ${job.contact_phone} (${job.company})...`);
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/zalo/send-one`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        mode,
        job_id: job.id,
        company: job.company,
        title: job.title,
        location: job.location,
        apply_url: job.apply_url,
        phone: job.contact_phone,
        template: tpl,
        webhook_url: whUrl
      })
    });
    const data = await resp.json();
    const cell = document.getElementById(`zalo-res-${job.id}`);
    if (data.ok) {
      if (cell) cell.innerHTML = `<span class="status-badge st-queued">${escapeHtml(data.status)}</span>`;
      appendZaloLog(`✓ ${job.contact_phone}: ${data.detail || "Đã dán lên Zalo PC — hãy kiểm tra & bấm Enter, rồi bấm 'Đánh Dấu Đã Nhắn'"}`);
      if (data.recorded) {
        ZALO_SENT_PHONES.add(normalizeVnPhoneJs(job.contact_phone));
        ZALO_SENT_IDS.add(String(job.id));
        ZALO_TODAY_COUNT = Number(data.today_count || ZALO_TODAY_COUNT + 1);
        updateZaloEnvBadges();
        renderVieclamtotView();
      }
    } else {
      if (cell) cell.innerHTML = `<span class="status-badge st-rejected">${escapeHtml(data.status || "Lỗi")}</span>`;
      appendZaloLog(`✗ ${job.contact_phone}: ${data.error || "Lỗi"}`);
    }
  } catch (err) {
    appendZaloLog("Lỗi kết nối server: " + err.message);
  }
}

async function markCurrentZaloStepSent() {
  const { jobs } = getZaloModalJobsWithStats();
  const job = jobs[ZALO_STEP_INDEX];
  if (!job) { showToast("Không có mục hiện tại để đánh dấu."); return; }
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/zalo/mark-sent`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        phone: job.contact_phone,
        job_id: job.id,
        apply_url: job.apply_url,
        company: job.company,
        title: job.title
      })
    });
    const data = await resp.json();
    if (data.ok) {
      ZALO_SENT_PHONES.add(normalizeVnPhoneJs(job.contact_phone));
      ZALO_SENT_IDS.add(String(job.id));
      ZALO_TODAY_COUNT = Number(data.today_count || ZALO_TODAY_COUNT + 1);
      appendZaloLog(`✓ Đã khóa vĩnh viễn ${job.contact_phone} (${job.company}) — KHÔNG gửi trùng lại.`);
      updateZaloEnvBadges();
      renderZaloBulkTable();
      renderVieclamtotView();
    }
  } catch (err) {
    appendZaloLog("Lỗi lưu trạng thái đã nhắn: " + err.message);
  }
}

async function startZaloBatchRun() {
  const mode = document.getElementById("zalo-mode-select")?.value || "desktop_paste_only";
  if (mode === "dry_run") {
    await runZaloDryRun();
    return;
  }
  const { jobs } = getZaloModalJobsWithStats();
  if (!jobs.length) {
    showToast("Không có SĐT chưa nhắn để chạy.");
    return;
  }
  const minD = Number(document.getElementById("zalo-delay-min")?.value || 25);
  const maxD = Number(document.getElementById("zalo-delay-max")?.value || 45);
  const lim = Number(document.getElementById("zalo-daily-limit")?.value || 25);
  const tpl = document.getElementById("zalo-bulk-template")?.value || ZALO_DEFAULT_TPL;
  const whUrl = document.getElementById("zalo-webhook-url")?.value || "";

  if (mode === "desktop_auto") {
    const ok = window.confirm(
      `Bạn sắp bật GỬI ZALO TỰ ĐỘNG trên Zalo PC tới tối đa ${Math.min(jobs.length, lim)} SĐT (giãn cách ${minD}–${maxD}s).\n\nĐảm bảo cửa sổ Zalo PC đang mở và đăng nhập sẵn, không thao tác chuột phím trong lúc chạy.\n\nTiếp tục?`
    );
    if (!ok) return;
  }

  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/zalo/bulk-start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        mode,
        part_time_only: ZALO_BULK_PARTTIME_ONLY,
        min_delay_sec: minD,
        max_delay_sec: maxD,
        daily_limit: lim,
        template: tpl,
        webhook_url: whUrl,
        items: jobs
      })
    });
    const data = await resp.json();
    if (!resp.ok || !data.ok) {
      showToast("Không khởi chạy được: " + (data.error || `HTTP ${resp.status}`), 5000);
      return;
    }
    document.getElementById("zalo-progress-panel")?.classList.remove("hidden");
    pollZaloRunStatus();
  } catch (err) {
    showToast("Lỗi gọi /api/zalo/bulk-start: " + err.message);
  }
}

function pollZaloRunStatus() {
  if (ZALO_POLL_TIMER) clearInterval(ZALO_POLL_TIMER);
  ZALO_POLL_TIMER = setInterval(async () => {
    const data = await refreshZaloStatus(true);
    if (!data || !data.state) return;
    const st = data.state;
    const pct = st.total > 0 ? Math.min(100, Math.round((st.done / st.total) * 100)) : 100;
    const lblEl = document.getElementById("zalo-progress-label");
    const pctEl = document.getElementById("zalo-progress-pct");
    const fillEl = document.getElementById("zalo-progress-fill");
    const pauseBtn = document.getElementById("btn-zalo-pause");
    const logBox = document.getElementById("zalo-bulk-log");
    if (lblEl) lblEl.textContent = st.phase || "Đang chạy...";
    if (pctEl) pctEl.textContent = `${pct}%`;
    if (fillEl) fillEl.style.width = `${pct}%`;
    if (pauseBtn) pauseBtn.textContent = st.paused ? "Tiếp tục" : "Tạm dừng";
    if (logBox && Array.isArray(st.logs) && st.logs.length) {
      logBox.textContent = st.logs.join("\n");
      logBox.scrollTop = logBox.scrollHeight;
    }
    const sm = {};
    (st.results || []).forEach(r => {
      const ok = r.status === "sent" || r.status === "opened_pasted";
      sm[r.id] = `<span class="status-badge ${ok ? "st-sent" : "st-rejected"}">${escapeHtml(r.status)}</span>`;
    });
    renderZaloBulkTable(sm);

    if (!st.running) {
      clearInterval(ZALO_POLL_TIMER);
      ZALO_POLL_TIMER = null;
      renderVieclamtotView();
      showToast(st.phase || "Hoàn tất đợt Zalo!", 4500);
    }
  }, 1500);
}

async function controlZaloRun(action) {
  let act = action;
  if (action === "pause") {
    const pauseBtn = document.getElementById("btn-zalo-pause");
    act = pauseBtn && pauseBtn.textContent.includes("Tiếp tục") ? "resume" : "pause";
  }
  try {
    await fetch(`${getBulkMailerBaseUrl()}/api/zalo/control`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: act })
    });
  } catch (e) {}
}

function exportTrackerCSV() {
  const rows = [["ID", "Title", "Company", "Category", "Email", "Phone/Zalo", "Status", "URL"]];
  const seen = new Set();
  getCombinedSystemJobsPool().forEach(j => {
    if (!j || !j.id || seen.has(j.id)) return;
    seen.add(j.id);
    const st = getJobState(j.id);
    if (isJobAlreadySent(j) || (st.status && st.status !== "new")) {
      rows.push([
        j.id, j.title, j.company, getCategoryLabel(j.category),
        getEffectiveHrEmail(j, st), j.contact_phone || "", st.status || "sent", normalizeJobUrl(j.apply_url)
      ]);
    }
  });
  const csv = rows.map(r => r.map(v => `"${String(v || "").replace(/"/g, '""')}"`).join(",")).join("\n");
  const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8;" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `job_hub_tracker_${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
}

// ============================================================================
// STUDENT SCHOLARSHIPS, EXCHANGES, CONFERENCES & YOUTH TRAINING MODULE
// ============================================================================

function getYouthOpportunities() {
  return Array.isArray(YOUTH_DATA && YOUTH_DATA.opportunities) ? YOUTH_DATA.opportunities : [];
}

function saveYouthTrackerLocal() {
  try { localStorage.setItem(STORAGE_KEY_YOUTH_TRACKER, JSON.stringify(YOUTH_TRACKER)); } catch (e) {}
}

function getYouthTrackStatus(oppId) {
  return (YOUTH_TRACKER[oppId] && YOUTH_TRACKER[oppId].status) || "";
}

async function setYouthTrackStatus(oppId, status) {
  const clean = String(status || "").trim();
  if (!clean) {
    delete YOUTH_TRACKER[oppId];
  } else {
    YOUTH_TRACKER[oppId] = {
      ...(YOUTH_TRACKER[oppId] || {}),
      status: clean,
      updated_at: new Date().toISOString()
    };
  }
  saveYouthTrackerLocal();
  renderYouthView();
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/youth/track`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id: oppId, status: clean || "none", note: YOUTH_TRACKER[oppId]?.note || "" })
    });
    const data = await resp.json();
    if (data && data.ok && data.tracker) {
      YOUTH_TRACKER = { ...YOUTH_TRACKER, ...data.tracker };
      if (!clean) delete YOUTH_TRACKER[oppId];
      saveYouthTrackerLocal();
    }
  } catch (e) {}
  showToast(clean ? "Đã cập nhật trạng thái theo dõi cơ hội!" : "Đã bỏ đánh dấu theo dõi.");
}

function setYouthType(oppType) {
  YOUTH_ACTIVE_TYPE = oppType || "all";
  YOUTH_CURRENT_PAGE = 1;
  renderYouthView();
}

function setYouthSource(srcName) {
  YOUTH_ACTIVE_SOURCE = srcName || "all";
  YOUTH_CURRENT_PAGE = 1;
  renderYouthView();
}

function resetYouthFilters() {
  const setVal = (id, val) => { const el = document.getElementById(id); if (el) el.value = val; };
  setVal("youth-search-input", "");
  setVal("youth-filter-funding", "all");
  setVal("youth-filter-region", "all");
  setVal("youth-filter-level", "all");
  setVal("youth-filter-status", "all");
  setVal("youth-sort-by", "fit_desc");
  const cf = document.getElementById("youth-only-funded-toggle");
  const cu = document.getElementById("youth-only-undergrad-toggle");
  if (cf) cf.checked = false;
  if (cu) cu.checked = false;
  YOUTH_ACTIVE_TYPE = "all";
  YOUTH_ACTIVE_SOURCE = "all";
  YOUTH_CURRENT_PAGE = 1;
  renderYouthView();
}

function getFilteredYouthOpportunities(allOpps) {
  const q = (document.getElementById("youth-search-input")?.value || "").trim().toLowerCase();
  const funding = document.getElementById("youth-filter-funding")?.value || "all";
  const region = document.getElementById("youth-filter-region")?.value || "all";
  const level = document.getElementById("youth-filter-level")?.value || "all";
  const stFilter = document.getElementById("youth-filter-status")?.value || "all";
  const sortBy = document.getElementById("youth-sort-by")?.value || "fit_desc";
  const onlyFunded = Boolean(document.getElementById("youth-only-funded-toggle")?.checked);
  const onlyUndergrad = Boolean(document.getElementById("youth-only-undergrad-toggle")?.checked);

  const out = allOpps.filter(o => {
    if (YOUTH_ACTIVE_TYPE !== "all" && o.opp_type !== YOUTH_ACTIVE_TYPE) return false;
    if (YOUTH_ACTIVE_SOURCE !== "all" && o.source !== YOUTH_ACTIVE_SOURCE) return false;
    if (onlyFunded && o.funding_level !== "fully_funded") return false;
    else if (funding !== "all" && o.funding_level !== funding) return false;
    if (region !== "all" && o.region !== region) return false;
    if (onlyUndergrad && o.education_level !== "undergrad_open") return false;
    else if (level !== "all" && o.education_level !== level) return false;

    const st = getYouthTrackStatus(o.id);
    if (stFilter !== "all" && st !== stFilter) return false;

    if (q) {
      const hay = `${o.title || ""} ${o.summary || ""} ${o.source || ""} ${o.country_hint || ""} ${o.opp_type_label || ""} ${(o.tags || []).join(" ")}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  out.sort((a, b) => {
    if (sortBy === "deadline_asc") {
      const da = a.deadline || "9999-12-31";
      const db = b.deadline || "9999-12-31";
      if (da !== db) return da.localeCompare(db);
      return (b.fit_score || 0) - (a.fit_score || 0);
    }
    if (sortBy === "recent") {
      return String(b.published_at || "").localeCompare(String(a.published_at || ""));
    }
    const fDiff = Number(b.fit_score || 0) - Number(a.fit_score || 0);
    if (fDiff !== 0) return fDiff;
    return String(b.published_at || "").localeCompare(String(a.published_at || ""));
  });
  return out;
}

function renderYouthSourcePills(allOpps) {
  const wrap = document.getElementById("youth-source-pills");
  if (!wrap) return;
  const counts = {};
  for (const o of allOpps) {
    const s = o.source || "Nguồn khác";
    counts[s] = (counts[s] || 0) + 1;
  }
  if (YOUTH_ACTIVE_SOURCE !== "all" && !counts[YOUTH_ACTIVE_SOURCE]) {
    YOUTH_ACTIVE_SOURCE = "all";
  }
  const sorted = Object.entries(counts).sort((a, b) => b[1] - a[1]);
  const pills = [{ key: "all", label: "Tất cả nguồn", cnt: allOpps.length }, ...sorted.map(([s, c]) => ({ key: s, label: s, cnt: c }))];
  wrap.innerHTML = pills.map(p => `
    <button type="button" class="vlt-platform-pill ${YOUTH_ACTIVE_SOURCE === p.key ? "active" : ""}" onclick="setYouthSource('${escapeAttr(p.key)}')">
      <span>${escapeHtml(p.label)}</span>
      <span>(${p.cnt.toLocaleString("en-US")})</span>
    </button>
  `).join("");
}

function renderYouthView() {
  const allOpps = getYouthOpportunities();
  const setTxt = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = Number(v || 0).toLocaleString("en-US"); };

  setTxt("tab-count-youth", allOpps.length);
  setTxt("wm-gate-youth-cnt", allOpps.length);

  const byType = { all: allOpps.length, scholarship: 0, exchange: 0, conference: 0, training: 0, fellowship: 0, competition: 0 };
  for (const o of allOpps) {
    if (byType[o.opp_type] !== undefined) byType[o.opp_type]++;
  }
  Object.entries(byType).forEach(([k, cnt]) => setTxt(`youth-cnt-${k}`, cnt));
  document.querySelectorAll(".youth-cat-card").forEach(btn => {
    btn.classList.toggle("active", btn.dataset.youthType === YOUTH_ACTIVE_TYPE);
  });

  const metaEl = document.getElementById("youth-meta-line");
  if (metaEl) {
    const gen = YOUTH_DATA.generated_at || "Chưa quét";
    const srcCnt = Object.keys((YOUTH_DATA.stats && YOUTH_DATA.stats.by_source) || {}).length || 17;
    const fundedCnt = allOpps.filter(o => o.funding_level === "fully_funded").length;
    metaEl.textContent = `Cập nhật: ${gen} • ${srcCnt} nguồn uy tín VN & Quốc tế • ${allOpps.length.toLocaleString("en-US")} cơ hội sạch (${fundedCnt.toLocaleString("en-US")} Toàn phần / Miễn phí 100%).`;
  }

  renderYouthSourcePills(allOpps);

  const filtered = getFilteredYouthOpportunities(allOpps);
  const grid = document.getElementById("youth-grid");
  const pag = document.getElementById("youth-pagination");
  const countEl = document.getElementById("youth-results-count");
  if (!grid) return;

  const total = filtered.length;
  const totalPages = Math.max(1, Math.ceil(total / YOUTH_PAGE_SIZE));
  if (YOUTH_CURRENT_PAGE > totalPages) YOUTH_CURRENT_PAGE = totalPages;
  if (YOUTH_CURRENT_PAGE < 1) YOUTH_CURRENT_PAGE = 1;
  const startIdx = (YOUTH_CURRENT_PAGE - 1) * YOUTH_PAGE_SIZE;
  const slice = filtered.slice(startIdx, startIdx + YOUTH_PAGE_SIZE);

  if (countEl) {
    countEl.innerHTML = `Tìm thấy <strong>${total.toLocaleString("en-US")}</strong> cơ hội • Đang xem trang <strong>${YOUTH_CURRENT_PAGE}/${totalPages}</strong>`;
  }

  if (allOpps.length === 0) {
    grid.innerHTML = `
      <div class="panel-section-card" style="grid-column:1/-1; text-align:center; padding:36px 20px;">
        <h3 style="margin:0 0 6px;">Chưa có dữ liệu Học Bổng &amp; Thanh Thiếu Niên</h3>
        <p style="margin:0 0 14px; color:#64748b;">Bấm nút quét ở trên để thu thập học bổng, trao đổi sinh viên, hội nghị thanh niên &amp; tập huấn từ 17 nguồn.</p>
        <button class="btn btn-primary btn-sm" type="button" onclick="startYouthCrawl()" style="background:#7c3aed; border-color:#6d28d9;">Quét Ngay</button>
      </div>
    `;
    if (pag) pag.innerHTML = "";
    return;
  }

  if (slice.length === 0) {
    grid.innerHTML = `
      <div class="panel-section-card" style="grid-column:1/-1; text-align:center; padding:32px 20px;">
        <h3 style="margin:0 0 6px;">Không có cơ hội nào khớp bộ lọc</h3>
        <p style="margin:0 0 12px; color:#64748b;">Thử xóa từ khóa hoặc chuyển sang nhóm khác.</p>
        <button class="btn btn-primary btn-sm" type="button" onclick="resetYouthFilters()">Đặt lại bộ lọc</button>
      </div>
    `;
    if (pag) pag.innerHTML = "";
    return;
  }

  grid.innerHTML = slice.map(o => {
    const fit = Number(o.fit_score || 75);
    const fitCls = fit >= 85 ? "fit-high" : (fit >= 70 ? "fit-mid" : "fit-low");
    const fundCls = o.funding_level === "fully_funded" ? "fully" : (o.funding_level === "partial" ? "partial" : "other");
    const trSt = getYouthTrackStatus(o.id);
    const applyUrl = normalizeJobUrl(o.apply_url);

    let dlBadge = "";
    if (o.deadline) {
      const dl = o.days_left;
      const dlCls = (dl !== null && dl <= 14) ? "urgent" : ((dl !== null && dl <= 35) ? "soon" : "");
      const daysTxt = dl !== null ? (dl >= 0 ? `Còn ${dl} ngày` : "Mới hết hạn") : "";
      dlBadge = `<span class="deadline-pill ${dlCls}"><i class="fa-regular fa-clock"></i> Hạn: ${escapeHtml(o.deadline)}${daysTxt ? ` (${daysTxt})` : ""}</span>`;
    }

    const viCached = YOUTH_VI_CACHE[o.id];
    const viBox = viCached
      ? `<div class="youth-card-translated"><strong>Bản dịch VI:</strong> ${escapeHtml(viCached.titleVi)}<div style="margin-top:3px;color:#475569;">${escapeHtml(viCached.summaryVi)}</div></div>`
      : "";

    return `
      <article class="job-card ${trSt ? "is-selected" : ""}">
        <div class="job-card-top">
          <span class="youth-type-pill ${escapeAttr(o.opp_type)}">${escapeHtml(o.opp_type_label)}</span>
          <div class="card-top-badges">
            <span class="funding-pill ${fundCls}">${escapeHtml(o.funding_label)}</span>
            <span class="fit-pill ${fitCls}">${fit}% Fit</span>
          </div>
        </div>

        <div class="job-card-body">
          <h3 class="job-title">
            <a href="${escapeAttr(applyUrl)}" target="_blank" rel="noopener noreferrer">${escapeHtml(o.title)}</a>
          </h3>
          <div class="job-company-row">
            <span><i class="fa-solid fa-globe"></i> ${escapeHtml(o.source || "")}</span>
            <span class="source-pill">${escapeHtml(o.country_hint || o.region_label || "Quốc tế")}</span>
          </div>
          <div class="job-meta-row">
            <span><i class="fa-solid fa-user-graduate"></i> ${o.education_level === "undergrad_open" ? "Phù hợp SV ĐH / Thanh niên" : "Sau Đại học (Thạc sĩ/TS)"}</span>
            ${o.published_at ? `<span><i class="fa-regular fa-calendar"></i> ${escapeHtml(o.published_at)}</span>` : ""}
            ${dlBadge}
          </div>
          <p class="job-summary-snippet">${escapeHtml(o.summary || "")}</p>
          ${viBox}
        </div>

        ${o.contact_email ? `
          <div class="contact-strip email-ok">
            <div class="contact-strip-main">
              <i class="fa-solid fa-envelope-circle-check"></i>
              <span class="contact-val">${escapeHtml(o.contact_email)}</span>
            </div>
            <button class="btn btn-xs" type="button" onclick="navigator.clipboard?.writeText('${escapeAttr(o.contact_email)}'); showToast('Đã copy email BTC!')">Copy</button>
          </div>
        ` : ""}

        <div class="job-card-footer">
          <a class="btn btn-xs btn-primary" href="${escapeAttr(applyUrl)}" target="_blank" rel="noopener noreferrer" style="background:#7c3aed; border-color:#6d28d9; color:#fff;">
            <i class="fa-solid fa-arrow-up-right-from-square"></i> Xem &amp; Đăng ký
          </a>
          <button class="btn btn-xs" type="button" onclick="translateYouthCardVi('${escapeAttr(o.id)}')" title="Dịch tiêu đề &amp; tóm tắt sang Tiếng Việt">
            <i class="fa-solid fa-language"></i> Dịch VI
          </button>
          <select class="filter-select" style="height:28px; font-size:0.74rem; min-width:118px; padding:0 6px;" onchange="setYouthTrackStatus('${escapeAttr(o.id)}', this.value)" title="Đánh dấu tiến độ hồ sơ">
            <option value="" ${trSt === "" ? "selected" : ""}>+ Theo dõi</option>
            <option value="saved" ${trSt === "saved" ? "selected" : ""}>★ Đã lưu</option>
            <option value="preparing" ${trSt === "preparing" ? "selected" : ""}>📝 Chuẩn bị</option>
            <option value="applied" ${trSt === "applied" ? "selected" : ""}>✓ Đã nộp</option>
            <option value="accepted" ${trSt === "accepted" ? "selected" : ""}>🎉 Trúng tuyển</option>
          </select>
        </div>
      </article>
    `;
  }).join("");

  if (pag) {
    pag.innerHTML = `
      <span style="font-size:0.8rem; color:#475569;">Hiển thị ${startIdx + 1}–${Math.min(startIdx + slice.length, total)} trên <strong>${total.toLocaleString("en-US")}</strong> cơ hội</span>
      <div class="pagination-btns">
        <button class="btn btn-xs" type="button" ${YOUTH_CURRENT_PAGE <= 1 ? "disabled" : ""} onclick="goYouthPage(1)">« Đầu</button>
        <button class="btn btn-xs" type="button" ${YOUTH_CURRENT_PAGE <= 1 ? "disabled" : ""} onclick="goYouthPage(${YOUTH_CURRENT_PAGE - 1})">‹ Trước</button>
        <span style="font-size:0.8rem; font-weight:700; padding:0 8px;">Trang ${YOUTH_CURRENT_PAGE} / ${totalPages}</span>
        <button class="btn btn-xs" type="button" ${YOUTH_CURRENT_PAGE >= totalPages ? "disabled" : ""} onclick="goYouthPage(${YOUTH_CURRENT_PAGE + 1})">Sau ›</button>
        <button class="btn btn-xs" type="button" ${YOUTH_CURRENT_PAGE >= totalPages ? "disabled" : ""} onclick="goYouthPage(${totalPages})">Cuối »</button>
      </div>
    `;
  }
}

function goYouthPage(p) {
  YOUTH_CURRENT_PAGE = Math.max(1, Number(p) || 1);
  renderYouthView();
  window.scrollTo({ top: 140, behavior: "smooth" });
}

async function translateYouthCardVi(oppId) {
  const item = getYouthOpportunities().find(x => x.id === oppId);
  if (!item) return;
  showToast("Đang dịch sang Tiếng Việt...");
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/translate-vi`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ texts: [item.title || "", item.summary || ""] })
    });
    const data = await resp.json();
    if (data && data.ok && Array.isArray(data.translations)) {
      YOUTH_VI_CACHE[oppId] = {
        titleVi: data.translations[0] || item.title,
        summaryVi: data.translations[1] || item.summary
      };
      renderYouthView();
    } else {
      showToast("Không dịch được nội dung này.");
    }
  } catch (e) {
    showToast("Lỗi kết nối server dịch: " + e.message);
  }
}

async function loadYouthData(silent = true) {
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/youth/data`);
    const data = await resp.json();
    if (data && data.ok) {
      YOUTH_DATA = data;
      if (data.tracker && typeof data.tracker === "object") {
        YOUTH_TRACKER = { ...YOUTH_TRACKER, ...data.tracker };
        saveYouthTrackerLocal();
      }
      updateWorkModeGateCounts();
      if (ACTIVE_VIEW === "youth") renderYouthView();
      if (!silent) showToast(`Đã tải ${(data.opportunities || []).length.toLocaleString("en-US")} cơ hội Học bổng & Thanh niên!`);
    }
  } catch (e) {
    if (!silent) showToast("Chưa tải được dữ liệu Học bổng từ server local.");
  }
}

function updateYouthCrawlProgressUI(st) {
  const box = document.getElementById("youth-crawl-progress");
  const phaseEl = document.getElementById("youth-crawl-phase");
  const pctEl = document.getElementById("youth-crawl-pct");
  const fillEl = document.getElementById("youth-crawl-bar-fill");
  const statsEl = document.getElementById("youth-crawl-live-stats");
  const startBtn = document.getElementById("btn-youth-crawl");
  const stopBtn = document.getElementById("btn-youth-crawl-stop");

  const running = Boolean(st && st.running);
  if (startBtn) startBtn.disabled = running;
  if (stopBtn) stopBtn.classList.toggle("hidden", !running);
  if (box) box.classList.toggle("hidden", !running && !st?.error);

  if (phaseEl) phaseEl.textContent = st?.phase || "Đang quét...";
  const tTotal = Number(st?.tasks_total || 0);
  const tDone = Number(st?.tasks_done || 0);
  const pct = tTotal > 0 ? Math.min(99, Math.round((tDone / tTotal) * 100)) : (running ? 8 : 100);
  if (pctEl) pctEl.textContent = `${running ? pct : 100}%`;
  if (fillEl) fillEl.style.width = `${running ? pct : 100}%`;
  if (statsEl) {
    statsEl.textContent = `Nguồn: ${tDone}/${tTotal} • Cơ hội thô: ${(st?.raw_scanned || 0).toLocaleString("en-US")} • Thời gian: ${st?.elapsed_sec || 0}s`;
  }
  const srcLive = document.getElementById("youth-crawl-sources-live");
  if (srcLive && st?.sources_status) {
    srcLive.innerHTML = Object.values(st.sources_status).map(ps => {
      const done = ps.status === "done";
      return `<span class="vlt-platform-live-badge ${done ? "done" : ""}">${escapeHtml(ps.label)}: ${ps.count || 0}${done ? " ✓" : "..."}</span>`;
    }).join("");
  }
}

function pollYouthCrawlStatus() {
  if (YOUTH_CRAWL_POLL_TIMER) clearInterval(YOUTH_CRAWL_POLL_TIMER);
  YOUTH_CRAWL_POLL_TIMER = setInterval(async () => {
    try {
      const resp = await fetch(`${getBulkMailerBaseUrl()}/api/youth/crawl-status`);
      const st = await resp.json();
      updateYouthCrawlProgressUI(st);
      if (!st.running) {
        clearInterval(YOUTH_CRAWL_POLL_TIMER);
        YOUTH_CRAWL_POLL_TIMER = null;
        await loadYouthData(true);
        if (st.error) {
          showToast("Quét Học bổng lỗi: " + st.error, 5000);
        } else {
          showToast(`Quét xong ${st.matched || getYouthOpportunities().length} cơ hội học bổng, trao đổi & thanh niên!`, 5000);
        }
      }
    } catch (e) {}
  }, 1400);
}

async function startYouthCrawl() {
  try {
    const resp = await fetch(`${getBulkMailerBaseUrl()}/api/youth/crawl`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "start" })
    });
    const data = await resp.json();
    if (!data.ok) {
      showToast("Không khởi chạy được quét Học bổng: " + (data.error || "Unknown"));
      return;
    }
    updateYouthCrawlProgressUI(data.state || { running: true, phase: "Đang quét 17 nguồn..." });
    pollYouthCrawlStatus();
    showToast("Đang quét song song 17 nguồn Học bổng, Trao đổi & Hội nghị Thanh niên!", 4000);
  } catch (err) {
    showToast("Lỗi kết nối server local (/api/youth/crawl): " + err.message);
  }
}

async function stopYouthCrawl() {
  try {
    await fetch(`${getBulkMailerBaseUrl()}/api/youth/crawl`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "stop" })
    });
    showToast("Đang dừng quét...");
  } catch (e) {}
}

// ============================================================================
// DOM WIREUP & BOOT
// ============================================================================

document.addEventListener("DOMContentLoaded", () => {
  loadPersistence();

  // Header Tabs
  document.querySelectorAll(".nav-tab").forEach(btn => {
    btn.addEventListener("click", () => switchMainView(btn.dataset.view));
  });

  // More menu dropdown
  const moreBtn = document.getElementById("hdr-more-btn");
  const moreMenu = document.getElementById("hdr-more-menu");
  if (moreBtn && moreMenu) {
    moreBtn.addEventListener("click", e => {
      e.stopPropagation();
      const open = moreMenu.classList.toggle("open");
      moreBtn.setAttribute("aria-expanded", String(open));
    });
    document.addEventListener("click", () => moreMenu.classList.remove("open"));
  }

  // Startup Work-Mode Gate + System Hero Bar + Header action buttons
  document.getElementById("hdr-account-pill")?.addEventListener("click", () => openAccountsModal(false));
  document.getElementById("btn-open-accounts-menu")?.addEventListener("click", () => { moreMenu?.classList.remove("open"); openAccountsModal(false); });
  document.getElementById("btn-crawl-worldwide")?.addEventListener("click", triggerWorldwideCrawl);
  document.getElementById("btn-open-bulk")?.addEventListener("click", () => openBulkModal());
  document.getElementById("btn-send-all-system-mail")?.addEventListener("click", () => openSendAllSystemMail());
  document.getElementById("btn-send-all-system-both")?.addEventListener("click", () => openSendAllSystemMail("all"));
  document.getElementById("btn-reopen-workmode-gate")?.addEventListener("click", openWorkModeGateModal);
  document.getElementById("close-workmode-gate-btn")?.addEventListener("click", () => closeWorkModeGateModal(false));
  document.querySelectorAll(".wm-pill[data-wm]").forEach(btn => {
    btn.addEventListener("click", () => setGlobalWorkMode(btn.dataset.wm, { closeGate: true }));
  });
  document.querySelectorAll("[data-gate-mode]").forEach(btn => {
    btn.addEventListener("click", () => setGlobalWorkMode(btn.dataset.gateMode, { closeGate: true }));
  });
  document.getElementById("btn-gate-youth")?.addEventListener("click", () => {
    WORKMODE_PICKED = true;
    document.body.classList.remove("gate-locked");
    document.getElementById("close-workmode-gate-btn")?.classList.remove("hidden");
    closeWorkModeGateModal(true);
    switchMainView("youth");
  });
  document.getElementById("btn-add-custom")?.addEventListener("click", () => { moreMenu?.classList.remove("open"); openCustomJobModal(); });
  document.getElementById("btn-ai-guard")?.addEventListener("click", () => {
    moreMenu?.classList.remove("open");
    const box = document.getElementById("aiguard-phrases");
    if (box) box.innerHTML = getBannedPhrases().map(p => `<span class="chip-info">${escapeHtml(p)}</span>`).join("");
    document.getElementById("aiguard-backdrop")?.classList.add("open");
  });
  document.getElementById("btn-quick-zalo-filter")?.addEventListener("click", () => { moreMenu?.classList.remove("open"); selectCategory("zalo_phone"); });
  document.getElementById("btn-quick-hrhunt-filter")?.addEventListener("click", () => { moreMenu?.classList.remove("open"); selectCategory("hr_hunt"); });

  // KPI clicks
  document.getElementById("kpi-card-total")?.addEventListener("click", () => { switchMainView("cards"); resetAllFilters(); });
  document.getElementById("kpi-card-email")?.addEventListener("click", () => {
    switchMainView("cards");
    ACTIVE_CATEGORY = "all";
    const m = document.getElementById("filter-market"); if (m) m.value = "has_email";
    CURRENT_PAGE = 1; renderAll();
  });
  document.getElementById("kpi-card-zalo")?.addEventListener("click", () => selectCategory("zalo_phone"));
  document.getElementById("kpi-card-sent")?.addEventListener("click", () => switchMainView("tracker"));
  document.getElementById("kpi-card-interview")?.addEventListener("click", () => {
    switchMainView("replies");
    ACTIVE_REPLY_FILTER = "human";
    document.querySelectorAll("#reply-filter-pills .reply-pill").forEach(b => b.classList.toggle("active", b.dataset.rf === "human"));
    renderGmailRepliesView();
  });

  // Toolbar controls
  document.getElementById("search-input")?.addEventListener("input", () => { CURRENT_PAGE = 1; renderAll(); });
  document.getElementById("filter-market")?.addEventListener("change", () => { CURRENT_PAGE = 1; renderAll(); });
  document.getElementById("filter-status")?.addEventListener("change", () => { CURRENT_PAGE = 1; renderAll(); });
  document.getElementById("sort-by")?.addEventListener("change", () => { CURRENT_PAGE = 1; renderAll(); });
  document.getElementById("page-size-select")?.addEventListener("change", e => {
    PAGE_SIZE = Number(e.target.value) || 24;
    CURRENT_PAGE = 1;
    try { localStorage.setItem(STORAGE_KEY_UI, JSON.stringify({ pageSize: PAGE_SIZE })); } catch (err) {}
    renderCards(getFilteredJobs(getModeFilteredHubJobs()));
  });
  document.getElementById("btn-select-page")?.addEventListener("click", toggleSelectCurrentPage);
  document.getElementById("btn-reset-filters")?.addEventListener("click", resetAllFilters);

  // Category Picker Box + Modal
  document.getElementById("btn-category-picker")?.addEventListener("click", openCategoryPicker);
  document.getElementById("btn-cat-clear")?.addEventListener("click", () => selectCategory("all"));
  document.getElementById("close-cat-picker-btn")?.addEventListener("click", closeCategoryPicker);
  document.getElementById("cat-picker-search")?.addEventListener("input", e => renderCategoryPicker(e.target.value));
  document.querySelectorAll("[data-cat-pick]").forEach(btn => {
    btn.addEventListener("click", () => selectCategory(btn.dataset.catPick));
  });

  // Floating bar + Queue + Tracker
  document.getElementById("btn-float-select-clear")?.addEventListener("click", clearSelection);
  document.getElementById("btn-float-add-queue")?.addEventListener("click", () => {
    Array.from(SELECTED_IDS).forEach(id => {
      JOB_STATES[id] = { ...(JOB_STATES[id] || {}), status: "queued", updatedAt: new Date().toISOString() };
    });
    saveState();
    showToast(`Đã đưa ${SELECTED_IDS.size} job vào Hàng chờ!`);
    renderAll();
  });
  document.getElementById("btn-float-bulk-send")?.addEventListener("click", () => openBulkModal());
  document.getElementById("btn-queue-open-bulk")?.addEventListener("click", () => openBulkModal());
  document.getElementById("btn-export-csv")?.addEventListener("click", exportTrackerCSV);

  // Replies inline view
  document.getElementById("btn-sync-gmail-inline")?.addEventListener("click", () => syncGmailReplies(true));
  document.getElementById("reply-account-filter")?.addEventListener("change", renderGmailRepliesView);
  document.getElementById("reply-search-input")?.addEventListener("input", renderGmailRepliesView);
  document.querySelectorAll("#reply-filter-pills .reply-pill").forEach(btn => {
    btn.addEventListener("click", () => {
      ACTIVE_REPLY_FILTER = btn.dataset.rf || "all";
      document.querySelectorAll("#reply-filter-pills .reply-pill").forEach(b => b.classList.toggle("active", b === btn));
      renderGmailRepliesView();
    });
  });
  document.getElementById("btn-translate-all-replies")?.addEventListener("click", async () => {
    const replies = (GMAIL_SYNC_DATA.replies || []).slice(0, 12);
    for (let i = 0; i < replies.length; i++) {
      if (!INLINE_VI_CACHE[i]) await translateInlineReply(i);
    }
    showToast("Đã dịch các phản hồi hiển thị sang Tiếng Việt.");
  });

  // Radar filters & External Repo controls
  document.getElementById("radar-search")?.addEventListener("input", () => { RADAR_PAGE = 1; renderSourceRadar(); });
  document.getElementById("radar-region-select")?.addEventListener("change", () => { RADAR_PAGE = 1; renderSourceRadar(); });
  document.getElementById("btn-sync-external-repos")?.addEventListener("click", syncExternalReposNow);
  document.getElementById("btn-radar-crawl-now")?.addEventListener("click", triggerWorldwideCrawl);

  // Account Manager modal
  document.getElementById("close-accounts-btn")?.addEventListener("click", closeAccountsModal);
  document.getElementById("form-add-account")?.addEventListener("submit", handleAddAccount);

  // Studio modal
  document.getElementById("close-studio-btn")?.addEventListener("click", closeStudio);
  document.querySelectorAll(".studio-tab").forEach(b => b.addEventListener("click", () => switchStudioTabByName(b.dataset.tab)));
  document.getElementById("st-approve-btn")?.addEventListener("click", () => {
    if (!CURRENT_JOB_ID) return;
    setJobState(CURRENT_JOB_ID, { status: "approved" });
    SELECTED_IDS.add(CURRENT_JOB_ID);
    updateSelectionUI();
    showToast("Đã duyệt sẵn sàng gửi & đưa vào Hàng chờ!");
  });
  document.getElementById("st-save-notes-btn")?.addEventListener("click", () => {
    if (!CURRENT_JOB_ID) return;
    setJobState(CURRENT_JOB_ID, {
      status: document.getElementById("st-status-select")?.value || "new",
      notes: document.getElementById("st-notes")?.value || ""
    });
    showToast("Đã lưu trạng thái & ghi chú!");
  });
  document.getElementById("cv-lang-en")?.addEventListener("click", () => { CURRENT_CV_LANG = "en"; renderTailoredCV(); });
  document.getElementById("cv-lang-vi")?.addEventListener("click", () => { CURRENT_CV_LANG = "vi"; renderTailoredCV(); });
  document.getElementById("cv-tpl-visual-btn")?.addEventListener("click", () => { CURRENT_CV_TEMPLATE = "visual"; renderTailoredCV(); });
  document.getElementById("cv-tpl-ats-btn")?.addEventListener("click", () => { CURRENT_CV_TEMPLATE = "ats"; renderTailoredCV(); });
  document.getElementById("cv-reset-btn")?.addEventListener("click", () => { renderTailoredCV(); showToast("Đã khôi phục nội dung CV gốc."); });
  document.getElementById("cv-download-pdf-btn")?.addEventListener("click", () => { switchStudioTabByName("cv"); setTimeout(() => window.print(), 120); });

  document.getElementById("cl-lang-en")?.addEventListener("click", () => { CURRENT_CL_LANG = "en"; renderCoverLetterPane(); });
  document.getElementById("cl-lang-vi")?.addEventListener("click", () => { CURRENT_CL_LANG = "vi"; renderCoverLetterPane(); });
  document.getElementById("cl-textarea")?.addEventListener("input", e => {
    if (CURRENT_JOB_ID) setJobState(CURRENT_JOB_ID, { customCl: e.target.value });
    updateAiBanner("cl-ai-banner", e.target.value);
  });
  document.getElementById("cl-copy-btn")?.addEventListener("click", () => {
    navigator.clipboard?.writeText(document.getElementById("cl-textarea")?.value || "");
    showToast("Đã copy Cover Letter!");
  });
  document.getElementById("cl-print-btn")?.addEventListener("click", () => {
    const ps = document.getElementById("print-cl-sheet");
    if (ps) ps.textContent = document.getElementById("cl-textarea")?.value || "";
    window.print();
  });

  // Studio Email / Zalo / .EML
  document.getElementById("em-cv-lang-en")?.addEventListener("click", () => { CURRENT_EMAIL_CV_LANG = "en"; renderEmailCvAttachmentCard(); });
  document.getElementById("em-cv-lang-vi")?.addEventListener("click", () => { CURRENT_EMAIL_CV_LANG = "vi"; renderEmailCvAttachmentCard(); });
  document.getElementById("em-cv-preview-btn")?.addEventListener("click", () => {
    const meta = getCvMetaByLang(CURRENT_EMAIL_CV_LANG);
    const lb = document.getElementById("lightbox");
    const img = document.getElementById("lightbox-img");
    if (lb && img) { img.src = meta.pngPath; lb.classList.add("open"); }
  });
  document.getElementById("lightbox")?.addEventListener("click", () => document.getElementById("lightbox")?.classList.remove("open"));
  document.getElementById("subj-btn-reset-std")?.addEventListener("click", () => {
    const job = findJobById(CURRENT_JOB_ID);
    if (!job) return;
    const std = formatApplicationSubject(job);
    if (JOB_STATES[CURRENT_JOB_ID]) {
      JOB_STATES[CURRENT_JOB_ID].userEditedSubject = false;
      JOB_STATES[CURRENT_JOB_ID].customSubject = "";
      saveState();
    }
    const subjEl = document.getElementById("em-subject");
    if (subjEl) subjEl.value = std;
    const styleEl = document.getElementById("em-subject-style");
    if (styleEl) styleEl.textContent = "Chuẩn Bắt Buộc";
    updateAiBanner("em-ai-banner", std + "\n" + (document.getElementById("em-body")?.value || ""));
    showToast("Đã khôi phục tiêu đề chuẩn!");
  });
  document.getElementById("em-subject")?.addEventListener("input", e => {
    if (!CURRENT_JOB_ID) return;
    JOB_STATES[CURRENT_JOB_ID] = {
      ...(JOB_STATES[CURRENT_JOB_ID] || {}),
      customSubject: e.target.value,
      userEditedSubject: true,
      updatedAt: new Date().toISOString()
    };
    saveState();
    const styleEl = document.getElementById("em-subject-style");
    if (styleEl) styleEl.textContent = "Đã chỉnh thủ công";
    updateAiBanner("em-ai-banner", e.target.value + "\n" + (document.getElementById("em-body")?.value || ""));
  });
  document.getElementById("em-zalo-copy-btn")?.addEventListener("click", () => {
    navigator.clipboard?.writeText(document.getElementById("em-zalo-preview")?.value || "");
    showToast("Đã copy mẫu tin nhắn Zalo!");
  });
  document.getElementById("em-copy-url-btn")?.addEventListener("click", () => {
    navigator.clipboard?.writeText(document.getElementById("em-top-job-url")?.textContent || "");
    showToast("Đã copy link tuyển dụng!");
  });
  document.getElementById("em-copy-btn")?.addEventListener("click", () => {
    const txt = `To: ${document.getElementById("em-to")?.value}\nSubject: ${document.getElementById("em-subject")?.value}\n\n${document.getElementById("em-body")?.value}`;
    navigator.clipboard?.writeText(txt);
    showToast("Đã copy Email!");
  });
  document.getElementById("em-mailto-btn")?.addEventListener("click", () => {
    const to = encodeURIComponent(document.getElementById("em-to")?.value || "");
    const subj = encodeURIComponent(document.getElementById("em-subject")?.value || "");
    const body = encodeURIComponent(document.getElementById("em-body")?.value || "");
    window.open(`mailto:${to}?subject=${subj}&body=${body}`, "_blank");
  });
  document.getElementById("em-eml-btn")?.addEventListener("click", downloadCurrentJobEml);
  document.getElementById("em-send-oneclick-btn")?.addEventListener("click", sendSingleJobDirectly);

  // Custom modal + Anti-AI modal
  document.getElementById("close-custom-btn")?.addEventListener("click", closeCustomJobModal);
  document.getElementById("cancel-custom-btn")?.addEventListener("click", closeCustomJobModal);
  document.getElementById("btn-parse-raw-post")?.addEventListener("click", parseRawPostIntoForm);
  document.getElementById("custom-job-form")?.addEventListener("submit", submitCustomJob);
  document.getElementById("close-aiguard-btn")?.addEventListener("click", () => document.getElementById("aiguard-backdrop")?.classList.remove("open"));

  // Bulk modal actions
  document.getElementById("close-bulk-btn")?.addEventListener("click", closeBulkModal);
  document.getElementById("bulk-account-select")?.addEventListener("change", e => {
    if (e.target.value) handleSwitchAccount(e.target.value);
  });
  document.getElementById("btn-bulk-manage-accounts")?.addEventListener("click", () => openAccountsModal(true));
  document.getElementById("btn-quota-switch-next")?.addEventListener("click", switchToNextAccountAndResume);
  document.getElementById("btn-quota-add-new")?.addEventListener("click", () => openAccountsModal(true));
  document.getElementById("btn-bulk-verify-mx")?.addEventListener("click", verifyBulkEmailsAction);
  document.querySelectorAll("[data-bulk-wm]").forEach(btn => {
    btn.addEventListener("click", () => setBulkWorkModeFilter(btn.dataset.bulkWm));
  });
  document.getElementById("btn-bulk-dryrun")?.addEventListener("click", () => runBulkSend("dry_run"));
  document.getElementById("btn-bulk-live")?.addEventListener("click", () => runBulkSend("live"));
  document.getElementById("btn-bulk-resume-remaining")?.addEventListener("click", () => runBulkSend("live"));
  document.getElementById("btn-bulk-export-eml")?.addEventListener("click", () => {
    const jobs = getBulkJobsList();
    if (!jobs.length) { showToast("Chưa có job nào trong danh sách gửi."); return; }
    const rows = [["Company", "Title", "Email", "Subject", "Body"]];
    jobs.forEach(j => {
      const st = getJobState(j.id);
      const em = getEffectiveHrEmail(j, st);
      const cvLang = getMatchedCvLang(j, st);
      const t = j.tailored || {};
      const subj = getEffectiveEmailSubject(j, st);
      const body = st.customBody || (cvLang === "vi" ? (t.email_body_vi || t.email_body || t.email_body_en) : (t.email_body_en || t.email_body || t.email_body_vi)) || "";
      rows.push([j.company, j.title, em, subj, body]);
    });
    const csv = rows.map(r => r.map(v => `"${String(v || "").replace(/"/g, '""')}"`).join(",")).join("\n");
    const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8;" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `bulk_mail_merge_${new Date().toISOString().slice(0, 10)}.csv`;
    document.body.appendChild(a); a.click(); a.remove();
    showToast(`Đã xuất file Mail-Merge CSV (${jobs.length} job)!`);
  });
  document.getElementById("btn-bulk-pause")?.addEventListener("click", () => {
    BULK_SEND_STATE.paused = !BULK_SEND_STATE.paused;
    document.getElementById("btn-bulk-pause").textContent = BULK_SEND_STATE.paused ? "Tiếp tục" : "Tạm dừng";
  });
  document.getElementById("btn-bulk-stop")?.addEventListener("click", () => {
    BULK_SEND_STATE.stopped = true;
    BULK_SEND_STATE.paused = false;
    BULK_SEND_STATE.abortCtrl?.abort();
  });

  // Backdrop click / Escape closes active modal cleanly (gate stays locked until first mode choice)
  ["category-picker-backdrop", "accounts-modal-backdrop", "studio-backdrop", "custom-modal-backdrop", "aiguard-backdrop", "bulk-backdrop", "zalo-bulk-backdrop", "workmode-gate-backdrop"].forEach(id => {
    document.getElementById(id)?.addEventListener("click", e => {
      if (e.target && e.target.id === id) {
        if (id === "workmode-gate-backdrop") closeWorkModeGateModal(false);
        else e.target.classList.remove("open");
      }
    });
  });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape") {
      ["category-picker-backdrop", "accounts-modal-backdrop", "studio-backdrop", "custom-modal-backdrop", "aiguard-backdrop", "bulk-backdrop", "zalo-bulk-backdrop", "lightbox"].forEach(id => {
        document.getElementById(id)?.classList.remove("open");
      });
      closeWorkModeGateModal(false);
    }
  });

  // Vieclamtot dedicated tab controls
  document.querySelectorAll(".vlt-subtab-card").forEach(btn => {
    btn.addEventListener("click", () => setVltBucket(btn.dataset.vltBucket));
  });
  document.getElementById("btn-vlt-crawl")?.addEventListener("click", startVltCrawl);
  document.getElementById("btn-vlt-crawl-stop")?.addEventListener("click", stopVltCrawl);
  document.getElementById("btn-vlt-sync-sent")?.addEventListener("click", syncVltSentSystemNow);
  document.getElementById("btn-vlt-bulk-parttime")?.addEventListener("click", () => openVltBulkSend({ partTimeOnly: true }));
  document.getElementById("btn-vlt-bulk-send-all")?.addEventListener("click", () => openVltBulkSend({ partTimeOnly: false }));
  document.getElementById("vlt-hide-sent-toggle")?.addEventListener("change", () => { VLT_CURRENT_PAGE = 1; renderVieclamtotView(); });
  document.getElementById("vlt-hide-zalo-sent-toggle")?.addEventListener("change", () => { VLT_CURRENT_PAGE = 1; renderVieclamtotView(); });
  document.getElementById("btn-vlt-zalo-parttime")?.addEventListener("click", () => openZaloBulkModal({ partTimeOnly: true }));
  document.getElementById("btn-vlt-zalo-open-studio")?.addEventListener("click", () => openZaloBulkModal({ partTimeOnly: false }));
  document.getElementById("btn-vlt-filter-vlt-pt")?.addEventListener("click", filterVltNoContactPartTime);
  document.getElementById("btn-vlt-open-next-reveal")?.addEventListener("click", openNextVltForPhoneReveal);
  document.getElementById("btn-vlt-toggle-ext-guide")?.addEventListener("click", () => {
    document.getElementById("vlt-ext-guide-box")?.classList.toggle("hidden");
  });

  // Zalo Bulk Studio controls
  document.getElementById("close-zalo-bulk-btn")?.addEventListener("click", closeZaloBulkModal);
  document.getElementById("btn-zalo-parttime-only")?.addEventListener("click", toggleZaloPartTimeOnly);
  document.getElementById("zalo-mode-select")?.addEventListener("change", e => {
    document.getElementById("zalo-webhook-wrap")?.classList.toggle("hidden", e.target.value !== "webhook_custom");
  });
  document.getElementById("zalo-daily-limit")?.addEventListener("input", updateZaloEnvBadges);
  document.getElementById("btn-zalo-reset-tpl")?.addEventListener("click", () => {
    const el = document.getElementById("zalo-bulk-template");
    if (el) el.value = ZALO_DEFAULT_TPL;
    showToast("Đã khôi phục mẫu tin nhắn Zalo chuẩn.");
  });
  document.getElementById("btn-zalo-dryrun")?.addEventListener("click", runZaloDryRun);
  document.getElementById("btn-zalo-step-next")?.addEventListener("click", runZaloStepNext);
  document.getElementById("btn-zalo-step-mark-sent")?.addEventListener("click", markCurrentZaloStepSent);
  document.getElementById("btn-zalo-start-batch")?.addEventListener("click", startZaloBatchRun);
  document.getElementById("btn-zalo-pause")?.addEventListener("click", () => controlZaloRun("pause"));
  document.getElementById("btn-zalo-stop")?.addEventListener("click", () => controlZaloRun("stop"));
  window.addEventListener("focus", () => {
    if (ACTIVE_VIEW === "vieclamtot") loadVieclamtotData(true);
  });
  document.getElementById("vlt-search-input")?.addEventListener("input", () => { VLT_CURRENT_PAGE = 1; renderVieclamtotView(); });
  document.getElementById("vlt-filter-source")?.addEventListener("change", e => setVltSource(e.target.value));
  document.getElementById("vlt-filter-category")?.addEventListener("change", () => { VLT_CURRENT_PAGE = 1; renderVieclamtotView(); });
  document.getElementById("vlt-filter-contract")?.addEventListener("change", () => { VLT_CURRENT_PAGE = 1; renderVieclamtotView(); });
  document.getElementById("vlt-filter-sent")?.addEventListener("change", () => { VLT_CURRENT_PAGE = 1; renderVieclamtotView(); });
  document.getElementById("vlt-sort-by")?.addEventListener("change", () => { VLT_CURRENT_PAGE = 1; renderVieclamtotView(); });
  document.getElementById("vlt-page-size-select")?.addEventListener("change", e => {
    VLT_PAGE_SIZE = Number(e.target.value) || 24;
    VLT_CURRENT_PAGE = 1;
    try {
      const curUi = JSON.parse(localStorage.getItem(STORAGE_KEY_UI) || "{}");
      localStorage.setItem(STORAGE_KEY_UI, JSON.stringify({ ...curUi, pageSize: PAGE_SIZE, vltPageSize: VLT_PAGE_SIZE }));
    } catch (err) {}
    renderVieclamtotView();
  });
  document.getElementById("btn-vlt-select-page")?.addEventListener("click", toggleVltSelectPage);
  document.getElementById("btn-vlt-reset-filters")?.addEventListener("click", resetVltFilters);

  // Youth scholarships / exchanges / conferences module controls
  document.querySelectorAll(".youth-cat-card").forEach(btn => {
    btn.addEventListener("click", () => setYouthType(btn.dataset.youthType));
  });
  document.getElementById("btn-youth-crawl")?.addEventListener("click", startYouthCrawl);
  document.getElementById("btn-youth-crawl-stop")?.addEventListener("click", stopYouthCrawl);
  document.getElementById("youth-search-input")?.addEventListener("input", () => { YOUTH_CURRENT_PAGE = 1; renderYouthView(); });
  document.getElementById("youth-filter-funding")?.addEventListener("change", () => { YOUTH_CURRENT_PAGE = 1; renderYouthView(); });
  document.getElementById("youth-filter-region")?.addEventListener("change", () => { YOUTH_CURRENT_PAGE = 1; renderYouthView(); });
  document.getElementById("youth-filter-level")?.addEventListener("change", () => { YOUTH_CURRENT_PAGE = 1; renderYouthView(); });
  document.getElementById("youth-filter-status")?.addEventListener("change", () => { YOUTH_CURRENT_PAGE = 1; renderYouthView(); });
  document.getElementById("youth-sort-by")?.addEventListener("change", () => { YOUTH_CURRENT_PAGE = 1; renderYouthView(); });
  document.getElementById("youth-only-funded-toggle")?.addEventListener("change", () => { YOUTH_CURRENT_PAGE = 1; renderYouthView(); });
  document.getElementById("youth-only-undergrad-toggle")?.addEventListener("change", () => { YOUTH_CURRENT_PAGE = 1; renderYouthView(); });
  document.getElementById("btn-youth-reset")?.addEventListener("click", resetYouthFilters);

  // Boot initial render & background sync
  renderAll();
  checkLocalMailerHealth(true);
  loadAccountsState(true);
  loadCachedGmailStatus();
  loadVieclamtotData(true);
  loadYouthData(true);
  refreshZaloStatus(true);
  fetch(`${getBulkMailerBaseUrl()}/api/vieclamtot/crawl-status`)
    .then(r => r.json())
    .then(st => {
      if (st && st.running) {
        updateVltCrawlProgressUI(st);
        pollVltCrawlStatus();
      }
    })
    .catch(() => {});
  fetch(`${getBulkMailerBaseUrl()}/api/youth/crawl-status`)
    .then(r => r.json())
    .then(st => {
      if (st && st.running) {
        updateYouthCrawlProgressUI(st);
        pollYouthCrawlStatus();
      }
    })
    .catch(() => {});

  const params = new URLSearchParams(window.location.search);
  const deepJobId = params.get("job");
  if (deepJobId && findJobById(deepJobId)) {
    WORKMODE_PICKED = true;
    document.body.classList.remove("gate-locked");
    closeWorkModeGateModal(true);
    setTimeout(() => openStudio(deepJobId, "cv"), 120);
  } else {
    openWorkModeGateModal();
  }
});
