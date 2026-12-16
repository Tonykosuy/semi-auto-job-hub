#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Email Hygiene, Context-Aware Hiring Email & Zalo/Phone Extraction,
Strict DNS MX Verification, Persistent Bounce Blocklist, and URL Canonicalizer.

Pure Python stdlib (no third-party packages required).
"""

from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
import threading
import time
import urllib.parse
from typing import Any, Dict, List, Optional, Set, Tuple

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
BLOCKLIST_FILE = DATA_DIR / "email_blocklist.json"
MX_CACHE_FILE = DATA_DIR / "mx_cache.json"
GMAIL_SYNC_FILE = DATA_DIR / "gmail_sync.json"

_LOCK = threading.RLock()
_MX_TTL_SEC = 7 * 24 * 3600

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,14}")
STRICT_EMAIL_SYNTAX_RE = re.compile(
    r"^[A-Za-z0-9](?:[A-Za-z0-9._%+\-]{0,62}[A-Za-z0-9])?@"
    r"(?:[A-Za-z0-9](?:[A-Za-z0-9\-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,12}$"
)

# Vietnamese 10-digit mobile prefixes: 03x, 05x, 07x, 08x, 09x
VN_PHONE_RE = re.compile(
    r"(?<!\d)(?:\+?84[ \t.\-_]?|0)(?:[ \t.\-_]?\d){9}(?!\d)"
)
VN_PHONE_O_RE = re.compile(
    r"(?:zalo|sđt|sdt|đt|lh|liên\s*hệ|call|hotline|phone)[^0-9oO\n]{0,14}([oO](?:[ \t.\-_]?\d){9})(?!\d)",
    re.I,
)
VN_PHONE_O_STANDALONE_RE = re.compile(
    r"(?<![A-Za-z0-9])[oO][35789](?:[ \t.\-_]?\d){8}(?!\d)"
)
ZALO_ME_RE = re.compile(
    r"(?:https?://)?zalo\.me/([A-Za-z0-9._\-/]{4,48})",
    re.I,
)

BLOCKED_LOCAL_PREFIXES = {
    "noreply", "no-reply", "no_reply", "donotreply", "do-not-reply", "do_not_reply",
    "mailer-daemon", "postmaster", "abuse", "security", "privacy", "gdpr", "dpo",
    "legal", "compliance", "accommodations", "accommodation", "accessibility",
    "accessiblity", "accessibleinterviewing", "eeo", "disability", "support",
    "help", "helpdesk", "hotro", "cskh", "billing", "invoice", "press", "media",
    "unsubscribe", "bounce", "first.last", "firstname", "yourname", "your.name",
    "name", "user", "test", "demo", "example", "sample", "placeholder",
    "webmaster", "hostmaster", "root", "info-unsubscribe", "pr", "sales",
}

BLOCKED_LOCAL_SUBSTRINGS = (
    "noreply", "no-reply", "donotreply", "do-not-reply", "mailer-daemon",
    "accommodat", "accessib", "privacy", "gdpr", "unsubscribe", "placeholder",
    "first.last", "firstname.lastname", "yourname", "example",
)

BLOCKED_DOMAINS = {
    "example.com", "example.org", "example.net", "domain.com", "company.com",
    "email.com", "test.com", "foo.com", "bar.com", "yourcompany.com",
    "yourdomain.com", "sentry.io", "sentry-next.wixpress.com", "wixpress.com",
    "ycombinator.com", "news.ycombinator.com", "zendesk.com", "freshdesk.com",
    "intercom.io", "helpscout.net", "mailinator.com", "guerrillamail.com",
    "tempmail.com", "yopmail.com", "localhost", "invalid",
    # Vietnamese job portal domains (footer/support addresses, not employer HR)
    "careerlink.vn", "vieclam24h.vn", "nhanlucsieuviet.com", "sieuviet.com",
    "timviecnhanh.com", "timviec365.vn", "123job.vn", "vieclam123.vn",
    "vieclam88.vn", "job3s.ai", "job3s.vn", "hoteljob.vn", "viecngay.vn",
    "vieclamtot.com", "chotot.vn", "vietnamworks.com", "topcv.vn",
    "careerviet.vn", "jobsgo.vn", "vlance.vn", "mywork.com.vn",
    # Common typo domains observed in job postings (typosquatting MX bounce traps)
    "gmai.com", "gmial.com", "gmal.com", "gamil.com", "gnail.com",
    "gmail.con", "gmail.cm", "gmail.co", "gmail.vn", "yaho.com",
    "hotmai.com", "outlok.com", "icloud.co",
}

BLOCKED_EMAIL_EXTENSIONS = (
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".css", ".js", ".ico", ".woff", ".ttf", ".pdf"
)

TRAP_CONTEXT_TERMS = (
    "accommodation", "accommodations", "disability", "reasonable adjustment",
    "accessible", "accessibility", "privacy policy", "gdpr", "data protection",
    "ccpa", "report a bug", "security vulnerability", "support ticket",
    "customer support", "do not accept applications", "not accept resumes",
    "no longer in use", "eeo", "equal opportunity", "unsubscribe",
)

HIRING_EXPLICIT_TRIGGERS = (
    "send resume", "send cv", "send your cv", "send your resume", "apply to",
    "apply at", "email your", "gửi cv", "gửi hồ sơ", "nộp hồ sơ", "ứng tuyển qua",
    "liên hệ tuyển dụng", "hr:", "cv:", "email:", "mail:", "gmail:", "qua mail",
    "về mail", "ứng tuyển", "gửi mail", "nộp cv", "reach out to", "contact us at",
)

HIRING_LOCAL_PREF = (
    "hr", "tuyendung", "recruitment", "recruiting", "recruit", "talent", "career",
    "careers", "jobs", "job", "hiring", "people", "intern", "internship", "apply",
    "ta", "staffing", "founder", "cto", "ceo", "hello", "hi", "contact", "team",
)

# Seeded known bounced/dead/support-trap emails from real Gmail history & audit
KNOWN_TRAP_OR_BOUNCED_EMAILS: Dict[str, str] = {
    "first.last@grafana.com": "Placeholder email in job template (Bounced)",
    "jobs@toggl.com": "Closed Google Group / does not accept applications (Bounced)",
    "hr@ila.edu.vn": "Closed mailing group / rejects external mail (Bounced)",
    "careers@topdev.vn": "Closed mailing group / rejects external mail (Bounced)",
    "ai@ohr.xyz": "Closed mailing group (Bounced)",
    "ryan@vitalize.care": "Address not found (Bounced)",
    "heather@radicalnumerics.ai": "Address not found (Bounced)",
    "jobs@base16.fr": "550 5.1.1 Address not found (Bounced)",
    "herbert@makeshift.software": "Address not found (Bounced)",
    "andreas.kull@ventureone.ae": "Undeliverable mailbox (Bounced)",
    "jobs@coopers.ch": "Blocked by recipient mail server (Bounced)",
    "careers@deephealth.com": "Blocked by recipient mail server (Bounced)",
    "applications@iapwe.org": "Mailbox no longer in use (Auto-notice)",
    "diane@chat.toggl.com": "Support auto-responder, does not accept applications",
    "support@supabase.com": "Support ticket system (not HR)",
    "support@supabase.io": "Support ticket system (not HR)",
    "support@coingecko.com": "Support ticket system (not HR)",
    "hello@coingecko.com": "Support ticket system (not HR)",
    "hello@n8n.io": "General inbox redirecting to careers portal (not direct HR)",
    "hotro@vlance.vn": "Platform customer support portal (not direct HR)",
    "support@toggl.com": "Support desk (not HR)",
    "support@timo.vn": "Customer support inbox (not HR)",
    "support@support-glints.zendesk.com": "Zendesk support ticket inbox",
    "accommodations@hioscar.com": "ADA accommodations trap",
    "accommodations@harvey.ai": "ADA accommodations trap",
    "accommodation@pagerduty.com": "ADA accommodations trap",
    "accessibleinterviewing@samsara.com": "Accessibility accommodations trap",
    "accessiblity@celonis.com": "Accessibility accommodations trap",
    "privacy@justworks.com": "Privacy/GDPR legal trap",
    # Vietnamese job portal platform-owned footer/contact emails (never HR)
    "123job@gmail.com": "123job platform footer email (not HR)",
    "timviec365.vn@gmail.com": "Timviec365 platform footer email (not HR)",
    "contact@careerlink.vn": "CareerLink platform contact email (not HR)",
    "jobthanhxuan@gmail.com": "Vieclam123 platform footer email (not HR)",
    "topcvai@gmail.com": "Vieclam88 platform footer email (not HR)",
    "info@hoteljob.vn": "Hoteljob platform contact email (not HR)",
    "ungvien@hoteljob.vn": "Hoteljob candidate support email (not HR)",
    "support@ybox.vn": "YBox platform support email (not HR)",
    "contact@ybox.vn": "YBox platform contact email (not HR)",
    "info@ybox.vn": "YBox platform info email (not HR)",
    "hotro@vieclam24h.vn": "Vieclam24h platform support email",
    "lienhe@vieclam24h.vn": "Vieclam24h platform contact email",
    "cskh@vieclam24h.vn": "Vieclam24h platform support email",
    "hotro@timviecnhanh.com": "Timviecnhanh platform support email",
    "hotro@timviec365.vn": "Timviec365 platform support email",
}

_NULL_OR_PARKED_MX_PATTERNS = (
    "0.0.0.0", "127.0.0.1", "localhost", "park", "sedoparking", "bodis",
    "parkingcrew", "above.com", "hugedomains", "dan.com", "afternic",
    "nullmx", "blackhole",
)

_BLOCKLIST_CACHE: Optional[Dict[str, Dict[str, Any]]] = None
_MX_CACHE: Optional[Dict[str, Dict[str, Any]]] = None


def _now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _load_blocklist_unlocked() -> Dict[str, Dict[str, Any]]:
    global _BLOCKLIST_CACHE
    if _BLOCKLIST_CACHE is not None:
        return _BLOCKLIST_CACHE

    data: Dict[str, Dict[str, Any]] = {"emails": {}, "domains": {}}
    if BLOCKLIST_FILE.is_file():
        try:
            raw = json.loads(BLOCKLIST_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                data["emails"] = dict(raw.get("emails") or {})
                data["domains"] = dict(raw.get("domains") or {})
        except Exception:
            pass

    mutated = False
    ts = _now_str()
    for em, reason in KNOWN_TRAP_OR_BOUNCED_EMAILS.items():
        low = em.strip().lower()
        if low not in data["emails"]:
            data["emails"][low] = {"reason": reason, "added_at": ts}
            mutated = True

    if GMAIL_SYNC_FILE.is_file():
        try:
            gs = json.loads(GMAIL_SYNC_FILE.read_text(encoding="utf-8"))
            for rep in gs.get("replies") or []:
                if rep.get("reply_type") == "bounced":
                    fem = str(rep.get("failed_email") or rep.get("hr_email") or "").strip().lower()
                    if fem and "@" in fem and fem not in data["emails"]:
                        data["emails"][fem] = {
                            "reason": "Gmail IMAP Bounce (Auto-seeded)",
                            "added_at": ts,
                        }
                        mutated = True
        except Exception:
            pass

    _BLOCKLIST_CACHE = data
    if mutated or not BLOCKLIST_FILE.is_file():
        _save_blocklist_unlocked()
    return _BLOCKLIST_CACHE


def _save_blocklist_unlocked() -> None:
    if _BLOCKLIST_CACHE is None:
        return
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        BLOCKLIST_FILE.write_text(
            json.dumps(_BLOCKLIST_CACHE, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def get_blocklist() -> Dict[str, Dict[str, Any]]:
    with _LOCK:
        data = _load_blocklist_unlocked()
        return {
            "emails": dict(data.get("emails") or {}),
            "domains": dict(data.get("domains") or {}),
        }


def is_blocklisted(email: str) -> Tuple[bool, str]:
    low = (email or "").strip().lower()
    if not low or "@" not in low:
        return False, ""
    dom = low.split("@", 1)[1]
    with _LOCK:
        bl = _load_blocklist_unlocked()
        if low in bl["emails"]:
            return True, str(bl["emails"][low].get("reason") or "Blocklisted bounced/trap email")
        if dom in bl["domains"]:
            return True, str(bl["domains"][dom].get("reason") or "Blocklisted domain")
    return False, ""


def add_to_blocklist(email: str = "", reason: str = "Bounced / Invalid", domain: str = "") -> bool:
    changed = False
    with _LOCK:
        bl = _load_blocklist_unlocked()
        ts = _now_str()
        em = (email or "").strip().lower()
        if em and "@" in em and em not in bl["emails"]:
            bl["emails"][em] = {"reason": str(reason)[:160], "added_at": ts}
            changed = True
        dom = (domain or "").strip().lower()
        if dom and "." in dom and dom not in bl["domains"]:
            bl["domains"][dom] = {"reason": str(reason)[:160], "added_at": ts}
            changed = True
        if changed:
            _save_blocklist_unlocked()
    return changed


def remove_from_blocklist(email: str = "", domain: str = "") -> bool:
    changed = False
    with _LOCK:
        bl = _load_blocklist_unlocked()
        em = (email or "").strip().lower()
        if em and em in bl["emails"]:
            del bl["emails"][em]
            changed = True
        dom = (domain or "").strip().lower()
        if dom and dom in bl["domains"]:
            del bl["domains"][dom]
            changed = True
        if changed:
            _save_blocklist_unlocked()
    return changed


def _load_mx_cache_unlocked() -> Dict[str, Dict[str, Any]]:
    global _MX_CACHE
    if _MX_CACHE is not None:
        return _MX_CACHE
    _MX_CACHE = {}
    if MX_CACHE_FILE.is_file():
        try:
            raw = json.loads(MX_CACHE_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                _MX_CACHE.update(raw)
        except Exception:
            pass
    return _MX_CACHE


def _save_mx_cache_unlocked() -> None:
    if _MX_CACHE is None:
        return
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        MX_CACHE_FILE.write_text(json.dumps(_MX_CACHE, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def flush_mx_cache() -> None:
    with _LOCK:
        _save_mx_cache_unlocked()


def check_strict_mx(domain: str, force_refresh: bool = False, persist: bool = True) -> Tuple[str, bool, List[str], str]:
    """
    Verify real MX records via Google Public DNS (8.8.8.8).
    NEVER falls back to socket.getaddrinfo (A-record) because domains without MX reject email.
    Returns (domain, ok, mx_hosts, reason).
    """
    dom = (domain or "").strip().lower().rstrip(".")
    if not dom or "." not in dom or len(dom) < 4:
        return dom, False, [], "Tên miền không hợp lệ"

    if dom in BLOCKED_DOMAINS or any(dom.endswith("." + bd) for bd in BLOCKED_DOMAINS):
        return dom, False, [], f"Tên miền {dom} nằm trong danh sách chặn"

    now = time.time()
    if not force_refresh:
        with _LOCK:
            cache = _load_mx_cache_unlocked()
            ent = cache.get(dom)
            if ent and (now - float(ent.get("checked_at") or 0)) < _MX_TTL_SEC:
                return dom, bool(ent.get("ok")), list(ent.get("mx") or []), str(ent.get("reason") or "")

    creation_flags = 0x08000000 if os.name == "nt" else 0
    mxs: List[str] = []
    timed_out = False
    for cmd in (["nslookup", "-type=mx", dom, "8.8.8.8"], ["nslookup", "-type=mx", dom]):
        try:
            r = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=creation_flags,
            )
            out = (r.stdout or "") + "\n" + (r.stderr or "")
            pairs = re.findall(r"MX preference = (\d+),\s*mail exchanger = (\S+)", out, re.I)
            if pairs:
                mxs = [m.rstrip(".").lower() for _, m in sorted((int(p), m) for p, m in pairs)]
                break
            plain = re.findall(r"mail exchanger = (\S+)", out, re.I)
            if plain:
                mxs = [x.rstrip(".").lower() for x in plain]
                break
            # Explicit NXDOMAIN or no MX record in DNS answer
            if any(k in out.lower() for k in ("non-existent domain", "can't find", "no internal type", "nameserver")):
                if "mail exchanger" not in out.lower():
                    mxs = []
        except subprocess.TimeoutExpired:
            timed_out = True
            continue
        except Exception:
            continue

    # Filter Null MX / localhost / parked sinkholes
    clean_mxs: List[str] = []
    for mx in mxs:
        if not mx or mx == "." or "." not in mx:
            continue
        if any(pat in mx for pat in _NULL_OR_PARKED_MX_PATTERNS):
            continue
        clean_mxs.append(mx)

    if clean_mxs:
        ok = True
        reason = f"MX OK ({clean_mxs[0]})"
    elif timed_out:
        ok = False
        reason = f"Tra cứu MX cho {dom} bị timeout"
    else:
        ok = False
        reason = f"Tên miền {dom} không có máy chủ nhận thư (No MX)"

    if persist and not timed_out:
        with _LOCK:
            cache = _load_mx_cache_unlocked()
            cache[dom] = {"ok": ok, "mx": clean_mxs, "reason": reason, "checked_at": now}
            if len(cache) % 25 == 0:
                _save_mx_cache_unlocked()

    return dom, ok, clean_mxs, reason


def is_trap_or_placeholder_email(email: str, context: str = "") -> Tuple[bool, str]:
    low = (email or "").strip().lower()
    if "@" not in low:
        return True, "Thiếu @"
    if any(low.endswith(ext) for ext in BLOCKED_EMAIL_EXTENSIONS) or "@2x" in low or "@3x" in low:
        return True, "Không phải email (tên file ảnh/asset)"

    local, dom = low.split("@", 1)
    if len(local) < 2 or len(dom) < 4 or "." not in dom:
        return True, "Địa chỉ quá ngắn"

    if dom in BLOCKED_DOMAINS or any(dom.endswith("." + bd) for bd in BLOCKED_DOMAINS):
        return True, f"Tên miền không nhận hồ sơ ({dom})"

    base_local = local.split("+", 1)[0]
    if base_local in BLOCKED_LOCAL_PREFIXES:
        # Allow sales@ ONLY if context explicitly invites job applications to it
        if base_local == "sales" and context and any(t in context.lower() for t in HIRING_EXPLICIT_TRIGGERS):
            pass
        else:
            return True, f"Hộp thư hệ thống/pháp lý ({base_local}@), không phải HR"

    if any(sub in local for sub in BLOCKED_LOCAL_SUBSTRINGS):
        return True, f"Địa chỉ tự động/giả định ({local}@)"

    if context:
        ctx_low = context.lower()
        has_trap = any(term in ctx_low for term in TRAP_CONTEXT_TERMS)
        has_explicit_apply = any(trig in ctx_low for trig in HIRING_EXPLICIT_TRIGGERS)
        if has_trap and not has_explicit_apply:
            return True, "Ngữ cảnh xung quanh là ADA/Privacy/Support chứ không phải nộp CV"

    return False, ""


def extract_hiring_email(text: str) -> str:
    """
    Extract the most reliable hiring email from job/post text, inspecting ±140 chars
    context around each candidate and rejecting blocklisted, trap, and support emails.
    """
    if not text:
        return ""
    norm_text = re.sub(
        r"([A-Za-z0-9._%+\-])[ \t]?@[ \t]?([A-Za-z0-9.\-]+\.[A-Za-z]{2,14})",
        r"\1@\2",
        text,
    )
    candidates: List[Tuple[int, str]] = []
    for match in EMAIL_RE.finditer(norm_text):
        raw = match.group(0).strip(".,;:)>]\"'")
        low = raw.lower()
        if not STRICT_EMAIL_SYNTAX_RE.match(low):
            continue
        start = max(0, match.start() - 140)
        end = min(len(norm_text), match.end() + 140)
        ctx = norm_text[start:end]

        blocked, _ = is_blocklisted(low)
        if blocked:
            continue
        is_trap, _ = is_trap_or_placeholder_email(low, ctx)
        if is_trap:
            continue

        local = low.split("@", 1)[0]
        score = 0
        if any(local == p or local.startswith(p + ".") or local.startswith(p + "_") for p in HIRING_LOCAL_PREF[:12]):
            score += 10
        elif any(k in local for k in ("hr", "tuyendung", "talent", "career", "job", "recruit", "people")):
            score += 7
        elif "." in local:  # personal recruiter e.g. thao.ptt@company.vn
            score += 5
        if any(trig in ctx.lower() for trig in HIRING_EXPLICIT_TRIGGERS):
            score += 6
        candidates.append((score, raw))

    if not candidates:
        return ""
    candidates.sort(key=lambda x: x[0], reverse=True)
    return candidates[0][1]


def _validate_vn_mobile_digits(digits: str) -> str:
    """Normalize +84/0 prefix and validate a real 10-digit Vietnamese mobile number."""
    if digits.startswith("84") and len(digits) == 11:
        digits = "0" + digits[2:]
    if not re.match(r"^0(?:3[2-9]|5[25689]|7[06-9]|8[1-9]|9[0-9])\d{7}$", digits):
        return ""
    if len(set(digits[2:])) <= 2 or digits[2:] in ("12345678", "87654321"):
        return ""
    return digits


def normalize_vn_mobile(raw: str) -> str:
    """Validate and normalize a Vietnamese 10-digit mobile number (03/05/07/08/09); rejects masked strings."""
    s = str(raw or "").strip()
    if not s or "*" in s:
        return ""
    s_norm = re.sub(r"^(?:[oO])(?=[35789])", "0", s)
    digits = re.sub(r"\D", "", s_norm)
    return _validate_vn_mobile_digits(digits)


def extract_vn_phone_zalo(text: str) -> Tuple[str, str]:
    """
    Extract a valid 10-digit Vietnamese mobile number or zalo.me link from text and return
    (normalized_contact, zalo_me_url) or ("", "").
    """
    if not text:
        return "", ""
    for m in VN_PHONE_RE.finditer(text):
        snippet = m.group(0)
        if "*" in snippet:
            continue
        if m.start() > 0 and text[m.start() - 1] == "@":
            continue
        # Skip matches embedded inside email addresses or non-Zalo URLs
        left_ws = max(text.rfind(" ", 0, m.start()), text.rfind("\n", 0, m.start()), text.rfind("\t", 0, m.start()))
        right_candidates = [i for i in (text.find(" ", m.end()), text.find("\n", m.end()), text.find("\t", m.end())) if i != -1]
        right_ws = min(right_candidates) if right_candidates else len(text)
        token = text[left_ws + 1:right_ws].lower()
        if "@" in token or (("http://" in token or "https://" in token) and "zalo.me/" not in token):
            continue
        # Reject salaries/percentages and incomplete masked tails (markdown ** after 10 valid digits is allowed)
        tail = text[m.end():m.end() + 12].lower()
        if re.match(r"^\s*(?:vnđ|vnd|đồng|k\b|tr\b|triệu|usd|\$|%)", tail):
            continue
        digits = _validate_vn_mobile_digits(re.sub(r"\D", "", snippet))
        if digits:
            return digits, f"https://zalo.me/{digits}"

    # Fallback 1: letter-O obfuscated phone near Zalo/SĐT keywords (e.g. "Zalo: O912.345.678")
    for m in VN_PHONE_O_RE.finditer(text):
        raw_obf = m.group(1)
        if "*" in raw_obf:
            continue
        digits = _validate_vn_mobile_digits("0" + re.sub(r"\D", "", raw_obf[1:]))
        if digits:
            return digits, f"https://zalo.me/{digits}"

    # Fallback 2: standalone letter-O obfuscated mobile number (e.g. "O866 678 722")
    for m in VN_PHONE_O_STANDALONE_RE.finditer(text):
        raw_obf = m.group(0)
        if "*" in raw_obf:
            continue
        tail = text[m.end():m.end() + 12].lower()
        if re.match(r"^\s*(?:vnđ|vnd|đồng|k\b|tr\b|triệu|usd|\$|%)", tail):
            continue
        digits = _validate_vn_mobile_digits("0" + re.sub(r"\D", "", raw_obf[1:]))
        if digits:
            return digits, f"https://zalo.me/{digits}"

    # Fallback 3: explicit zalo.me/<slug> link
    m_zl = ZALO_ME_RE.search(text)
    if m_zl:
        slug = m_zl.group(1).strip(".,;:)>]\"'/")
        if slug and "*" not in slug:
            digits = _validate_vn_mobile_digits(re.sub(r"\D", "", slug)) if slug.isdigit() else ""
            if digits:
                return digits, f"https://zalo.me/{digits}"
            return f"zalo.me/{slug}", f"https://zalo.me/{slug}"

    return "", ""


def validate_email_for_send(email: str, check_mx: bool = True) -> Dict[str, Any]:
    """
    Zero-bounce pre-send guard combining syntax, persistent bounce blocklist,
    trap/placeholder filter, and strict DNS MX lookup.
    """
    addr = (email or "").strip().strip(".,;:)>]\"'")
    low = addr.lower()
    if not STRICT_EMAIL_SYNTAX_RE.match(low):
        return {
            "email": addr,
            "ok": False,
            "verified": False,
            "status": "INVALID_SYNTAX",
            "mx": "",
            "detail": "Định dạng email không hợp lệ",
        }

    blocked, reason = is_blocklisted(low)
    if blocked:
        return {
            "email": addr,
            "ok": False,
            "verified": False,
            "status": "BLOCKLISTED_BOUNCED",
            "mx": "",
            "detail": f"Đã chặn địa chỉ lỗi/bounced: {reason}",
        }

    is_trap, trap_reason = is_trap_or_placeholder_email(low)
    if is_trap:
        return {
            "email": addr,
            "ok": False,
            "verified": False,
            "status": "TRAP_EMAIL",
            "mx": "",
            "detail": f"Chặn email hệ thống/không nhận CV: {trap_reason}",
        }

    if not check_mx:
        return {
            "email": addr,
            "ok": True,
            "verified": True,
            "status": "HYGIENE_OK",
            "mx": "",
            "detail": "Hợp lệ & sạch blocklist",
        }

    dom = low.split("@", 1)[1]
    _, mx_ok, mxs, mx_reason = check_strict_mx(dom)
    if not mx_ok:
        return {
            "email": addr,
            "ok": False,
            "verified": False,
            "status": "NO_MX",
            "mx": "",
            "detail": mx_reason,
        }

    return {
        "email": addr,
        "ok": True,
        "verified": True,
        "status": "MX_VERIFIED",
        "mx": mxs[0] if mxs else "",
        "detail": f"Hộp thư sạch & MX hoạt động ({mxs[0]})" if mxs else "MX OK",
    }


def normalize_job_url(url: str) -> str:
    """
    Canonicalize job & source URLs so every link is clickable from Vietnam:
      - Rewrite www.linkedin.com / linkedin.com -> vn.linkedin.com (fixes ISP TCP resets)
      - Strip LinkedIn tracking parameters on /jobs/view/... URLs
      - Strip utm_* parameters & normalize scheme to https://
    """
    raw = (url or "").strip()
    if not raw:
        return ""
    if raw.startswith("//"):
        raw = "https:" + raw
    if not re.match(r"^https?://", raw, re.I):
        return ""
    try:
        p = urllib.parse.urlparse(raw)
        scheme = "https"
        netloc = (p.netloc or "").strip()
        host_low = netloc.lower()
        if not host_low or "." not in host_low:
            return ""

        # Fix LinkedIn Vietnam TCP-reset issue: rewrite www.linkedin.com / bare linkedin.com -> vn.linkedin.com
        if host_low in ("www.linkedin.com", "linkedin.com", "m.linkedin.com"):
            netloc = "vn.linkedin.com"
        elif host_low == "remoteok.com":
            netloc = "remoteok.com"

        path = p.path or "/"
        query = p.query
        if "linkedin.com" in netloc.lower() and "/jobs/view/" in path:
            # Strip tracking noise (position, pageNum, refId, trackingId) for clean permalink
            query = ""
        elif query:
            qs = urllib.parse.parse_qsl(query, keep_blank_values=True)
            kept = [(k, v) for k, v in qs if not k.lower().startswith("utm_") and k.lower() not in ("refid", "trackingid", "trk")]
            query = urllib.parse.urlencode(kept)

        rebuilt = urllib.parse.urlunparse((scheme, netloc, path, "", query, ""))
        return rebuilt
    except Exception:
        return raw


if __name__ == "__main__":
    bl = get_blocklist()
    print(f"Blocklist emails={len(bl['emails'])}, domains={len(bl['domains'])}")
    for test_em in [
        "first.last@grafana.com",
        "jobs@toggl.com",
        "accommodations@hioscar.com",
        "support@supabase.com",
        "hr@nonexistent-xyz-998877.com",
        "tonyphucnguyen.work@gmail.com",
    ]:
        print(" ", test_em, "->", validate_email_for_send(test_em))
