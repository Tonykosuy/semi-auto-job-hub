#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Local Static Server + Semi-Automated Bulk Email Dispatcher (Gmail SMTP).

Serves the Semi-Auto Job Hub UI cleanly and exposes:
  - GET  /api/health     : Verifies local server status & available PDF CVs.
  - POST /api/bulk-send  : Sends selected personalized application emails via Gmail SMTP
                           (or runs a safe test-to-self / dry-run batch) with automatic
                           CV PDF attachment (VI or EN).

Usage:
  python bulk_mailer.py --port 8787
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import email
import email.header
import email.utils
import imaplib
import json
import mimetypes
import os
import re
import smtplib
import socket
import subprocess
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from email.message import EmailMessage
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import email_hygiene
import external_sources_bridge
import vieclamtot_crawler
import youth_opportunities_crawler
import zalo_sender

ROOT_DIR = Path(__file__).resolve().parent
SECRET_FILE = ROOT_DIR / ".env.local"
SENT_HISTORY_FILE = ROOT_DIR / "data" / "sent_history.json"
GMAIL_SYNC_FILE = ROOT_DIR / "data" / "gmail_sync.json"
JOBS_DATA_FILE = ROOT_DIR / "data" / "jobs_data.json"
VIECLAMTOT_DATA_FILE = ROOT_DIR / "data" / "vieclamtot_jobs.json"
YOUTH_OPPS_DATA_FILE = ROOT_DIR / "data" / "youth_opportunities.json"
SOURCES_CATALOG_FILE = ROOT_DIR / "data" / "sources_catalog.json"
TRANSLATE_CACHE_FILE = ROOT_DIR / "data" / "translate_cache.json"
ASSETS_DIR = ROOT_DIR / "assets"
CV_FILES = {
    "vi": ASSETS_DIR / "CV_Phuc_Nguyen_VI.pdf",
    "en": ASSETS_DIR / "CV_Phuc_Nguyen_EN.pdf",
}

DEFAULT_SMTP_HOST = "smtp.gmail.com"
DEFAULT_SMTP_PORT = 587
DEFAULT_IMAP_HOST = "imap.gmail.com"
DEFAULT_IMAP_PORT = 993
DEFAULT_SENDER = "tonyphucnguyen.work@gmail.com"

GENERIC_EMAIL_DOMAINS = {
    "gmail.com", "googlemail.com", "yahoo.com", "outlook.com",
    "hotmail.com", "icloud.com", "zendesk.com", "proton.me", "protonmail.com",
}

MX_CACHE: Dict[str, List[str]] = {}
DNS_CACHE: Dict[str, bool] = {}
VERIFY_CACHE: Dict[str, Dict[str, Any]] = {}
TRANSLATE_CACHE: Dict[str, str] = {}
TRANSLATE_CACHE_LOADED = False
CACHE_LOCK = threading.Lock()
TRANSLATE_LOCK = threading.Lock()
CONTROL_LOCK = threading.Lock()
SMTP_LOCK = threading.Lock()
HISTORY_LOCK = threading.Lock()
GMAIL_SYNC_LOCK = threading.Lock()

BULK_CONTROL: Dict[str, bool] = {"paused": False, "stopped": False}
SMTP_POOL: Dict[str, Any] = {"server": None, "sender": "", "password": "", "host": "", "port": 0}

VLT_CRAWL_LOCK = threading.Lock()
VLT_STOP_EVENT = threading.Event()
VLT_CRAWL_STATE: Dict[str, Any] = {
    "running": False,
    "scope": "hcmc_and_remote",
    "phase": "idle",
    "pages_done": 0,
    "pages_total": 0,
    "tasks_done": 0,
    "tasks_total": 0,
    "raw_scanned": 0,
    "matched": 0,
    "counts": {"email": 0, "zalo_phone": 0, "no_contact": 0},
    "platforms_status": {},
    "elapsed_sec": 0.0,
    "error": "",
    "last_result": None,
}

YOUTH_CRAWL_LOCK = threading.Lock()
YOUTH_STOP_EVENT = threading.Event()
YOUTH_CRAWL_STATE: Dict[str, Any] = {
    "running": False,
    "phase": "idle",
    "tasks_done": 0,
    "tasks_total": 0,
    "raw_scanned": 0,
    "matched": 0,
    "sources_status": {},
    "elapsed_sec": 0.0,
    "error": "",
    "last_result": None,
}


def load_sent_history() -> Dict[str, Dict[str, Any]]:
    """Load persisted sent job IDs, recipient emails, and normalized apply URLs from data/sent_history.json."""
    with HISTORY_LOCK:
        if not SENT_HISTORY_FILE.is_file():
            return {"sent_ids": {}, "sent_emails": {}, "sent_urls": {}}
        try:
            raw = json.loads(SENT_HISTORY_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return {
                    "sent_ids": dict(raw.get("sent_ids") or {}),
                    "sent_emails": dict(raw.get("sent_emails") or {}),
                    "sent_urls": dict(raw.get("sent_urls") or {}),
                }
        except Exception:
            pass
        return {"sent_ids": {}, "sent_emails": {}, "sent_urls": {}}


def _write_sent_history(history: Dict[str, Dict[str, Any]]) -> None:
    SENT_HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    SENT_HISTORY_FILE.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")


def record_sent_email(
    job_id: str,
    to_email: str,
    company: str = "",
    subject: str = "",
    apply_url: str = "",
) -> None:
    """Persist a single sent email (by ID, email, and normalized URL) immediately so Stop/reload never re-sends it."""
    jid = str(job_id or "").strip()
    em = str(to_email or "").strip().lower()
    norm_url = email_hygiene.normalize_job_url(apply_url) if apply_url else ""
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")
    with HISTORY_LOCK:
        if SENT_HISTORY_FILE.is_file():
            try:
                raw = json.loads(SENT_HISTORY_FILE.read_text(encoding="utf-8"))
                hist = {
                    "sent_ids": dict(raw.get("sent_ids") or {}),
                    "sent_emails": dict(raw.get("sent_emails") or {}),
                    "sent_urls": dict(raw.get("sent_urls") or {}),
                }
            except Exception:
                hist = {"sent_ids": {}, "sent_emails": {}, "sent_urls": {}}
        else:
            hist = {"sent_ids": {}, "sent_emails": {}, "sent_urls": {}}

        entry = {"company": company, "subject": subject, "sent_at": now_str, "email": em, "id": jid, "url": norm_url}
        if jid:
            hist["sent_ids"][jid] = entry
        if em:
            hist["sent_emails"][em] = entry
        if norm_url:
            hist["sent_urls"][norm_url] = entry
        _write_sent_history(hist)


def clear_sent_history() -> None:
    """Reset persisted sent history when user explicitly asks to start fresh."""
    with HISTORY_LOCK:
        _write_sent_history({"sent_ids": {}, "sent_emails": {}, "sent_urls": {}})


def _decode_mime_header(raw_val: Optional[str]) -> str:
    """Decode RFC 2047 MIME-encoded email headers safely."""
    if not raw_val:
        return ""
    out: List[str] = []
    for part, enc in email.header.decode_header(str(raw_val)):
        if isinstance(part, bytes):
            out.append(part.decode(enc or "utf-8", errors="replace"))
        else:
            out.append(str(part))
    return re.sub(r"\s+", " ", "".join(out)).strip()


def _extract_email_body(msg: email.message.Message) -> str:
    """Extract readable plain-text body from MIME message, falling back to stripped HTML."""
    plain_parts: List[str] = []
    html_parts: List[str] = []
    for part in (msg.walk() if msg.is_multipart() else [msg]):
        disp = str(part.get("Content-Disposition") or "").lower()
        if "attachment" in disp:
            continue
        ct = part.get_content_type()
        if ct == "text/plain":
            raw = part.get_payload(decode=True)
            if raw:
                plain_parts.append(raw.decode(part.get_content_charset() or "utf-8", errors="replace"))
        elif ct == "text/html":
            raw = part.get_payload(decode=True)
            if raw:
                html_parts.append(raw.decode(part.get_content_charset() or "utf-8", errors="replace"))

    if plain_parts:
        txt = "\n".join(plain_parts)
    elif html_parts:
        html_raw = "\n".join(html_parts)
        html_raw = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", html_raw)
        html_raw = re.sub(r"(?i)<(?:br|p|div|li|tr|h[1-6])[^>]*>", "\n", html_raw)
        txt = re.sub(r"<[^>]+>", " ", html_raw)
    else:
        txt = ""

    txt = re.sub(r"\r\n?", "\n", txt)
    txt = re.sub(r"[ \t]+", " ", txt)
    txt = re.sub(r"\n{3,}", "\n\n", txt).strip()
    return txt[:4000]


def _clean_reply_subject(subj: str) -> str:
    """Strip reply/auto-reply/portal prefixes repeatedly to recover original application subject."""
    cur = re.sub(r"\s+", " ", subj or "").strip()
    while True:
        nxt = re.sub(
            r"^(?:\[[^\]]+\]\s*)*(?:Re|Fwd|FW|Automatic reply|Auto-Reply|Autoreply|THƯ CẢM ƠN!|Undeliverable|Trả lời|Phản hồi)\s*[:!]?\s*",
            "",
            cur,
            flags=re.I,
        ).strip()
        if nxt == cur:
            break
        cur = nxt
    return cur


def _classify_reply_message(
    from_addr: str,
    from_raw: str,
    subject: str,
    body: str,
    headers: Optional[Dict[str, str]] = None,
) -> Tuple[str, str, str, str, bool]:
    """
    Classify an incoming Gmail message into:
      (reply_type, pipeline_status, label_vi, reason_vi, is_human_verified)
    reply_type in: 'bounced' | 'rejected' | 'offer' | 'interview' | 'auto_reply' | 'human_reply'
    """
    fa = (from_addr or "").lower()
    fr = (from_raw or "").lower()
    sub_low = (subject or "").lower()
    body_low = (body or "").lower()
    txt = f"{sub_low}\n{body_low}"
    hdrs = {str(k).lower(): str(v).lower() for k, v in (headers or {}).items() if v}

    # 1. Hard Bounces & Dead Mailboxes
    if (
        "mailer-daemon" in fa
        or "postmaster@" in fa
        or "delivery-status" in hdrs.get("content-type", "")
        or bool(hdrs.get("x-failed-recipients"))
        or "delivery status notification" in sub_low
        or sub_low.startswith("undeliverable:")
        or "address not found" in txt
        or "couldn't be delivered" in txt
        or "không tìm thấy địa chỉ" in txt
        or "thư đã bị chặn" in txt
        or "550 5.1.1" in txt
        or "mailbox unavailable" in txt
        or "no longer in use" in txt
        or ("group you tried to contact" in txt and "may not exist" in txt)
    ):
        return (
            "bounced",
            "bounced",
            "⚠️ Lỗi gửi / Email không tồn tại",
            "Server nhận thư báo lỗi Bounce / địa chỉ không tồn tại hoặc đã khóa",
            False,
        )

    # 2. Rejections (check BEFORE generic auto-ack so polite ATS rejections don't hide in auto_reply)
    rejection_hits = [
        "unfortunately", "not moving forward", "will not be moving forward",
        "not to move forward", "regret to inform", "other candidates",
        "more closely align", "position has been filled", "not selected",
        "will not be proceeding", "at this time, we do not have",
        "we do not have an opening", "decided not to proceed",
        "chưa phù hợp", "rất tiếc phải thông báo", "không phù hợp ở thời điểm",
        "từ chối hồ sơ", "chưa thể đồng hành", "lựa chọn ứng viên phù hợp hơn",
    ]
    matched_rej = next((k for k in rejection_hits if k in txt), "")
    if matched_rej:
        return (
            "rejected",
            "rejected",
            "❌ Từ chối / Chưa phù hợp",
            f"Phát hiện thông báo từ chối ('{matched_rej}')",
            False,
        )

    # RFC Auto-Reply / Bulk / Ticket Header signals
    auto_submitted = hdrs.get("auto-submitted", "")
    has_auto_hdr = (
        (bool(auto_submitted) and auto_submitted != "no")
        or bool(hdrs.get("x-autoreply"))
        or bool(hdrs.get("x-autorespond"))
        or bool(hdrs.get("x-auto-response-suppress"))
        or hdrs.get("precedence", "") in ("bulk", "junk", "list", "auto_reply")
        or bool(hdrs.get("x-zendesk-ticket-id"))
        or bool(hdrs.get("x-freshdesk-ticket-id"))
        or bool(hdrs.get("list-id"))
    )

    # 3. Formal Offer
    has_offer_negation = any(neg in txt for neg in ("not a job offer", "not an offer", "not a formal offer", "no offer of employment"))
    if not has_offer_negation and any(k in txt for k in (
        "pleased to offer", "job offer", "offer letter", "formal offer",
        "thư mời nhận việc", "chúc mừng bạn đã trúng tuyển", "trúng tuyển vị trí",
    )):
        return (
            "offer",
            "offer",
            "🏆 Đã nhận Offer",
            "Phát hiện nội dung thư mời nhận việc (Offer)",
            True,
        )

    # 4. Interview / Assessment / Next Steps (human or explicit interview scheduling link)
    interview_hits = [
        "schedule an interview", "invite you to an interview", "interview invitation",
        "like to interview", "mời phỏng vấn", "lịch phỏng vấn", "tham gia phỏng vấn",
        "calendly.com", "cal.com/", "coding test", "technical test", "technical assessment",
        "bài test", "discuss next steps", "next steps for", "availability for a call",
        "quick call", "hẹn trao đổi", "google meet", "zoom.us/j/",
    ]
    matched_iv = next((k for k in interview_hits if k in txt), "")
    if matched_iv and (not has_auto_hdr or "interview" in matched_iv or "phỏng vấn" in matched_iv or "calendly" in matched_iv):
        return (
            "interview",
            "interview",
            "🎯 HR Mời Phỏng vấn / Trao đổi",
            f"Có lời mời phỏng vấn / trao đổi bước tiếp ('{matched_iv}')",
            True,
        )

    # 5. Automated Replies / ATS Confirmation / Support Ticket Bots / Portal Redirects
    auto_senders = (
        "noreply", "no-reply", "donotreply", "do-not-reply", "notifications@",
        "mailer@", "support@", "hotro@", "zendesk.com", "freshdesk.com",
        "myworkday", "greenhouse.io", "lever.co", "ashbyhq", "smartrecruiters", "icims", "taleo",
    )
    auto_body_phrases = (
        "this email confirms that we have received",
        "automated response",
        "automatically generated",
        "auto-generated",
        "support ticket",
        "ticket id is",
        "outside of our regular business hours",
        "we have received your support request",
        "we have received your application",
        "we’ve received your application",
        "we've received your application",
        "we have received your email",
        "we will review your message",
        "we will review your qualifications",
        "do not process job applications",
        "submit your application directly",
        "manages applications through the careers page",
        "vielen dank für deine",
        "vielen dank fur deine",
        "thank you for sending your resume",
        "thank you for reaching out",
        "thư cảm ơn",
        "cảm ơn bạn đã quan tâm và gửi hồ sơ",
        "bộ phận nhân sự sẽ xem xét hồ sơ",
        "đã nhận được hồ sơ",
        "xác nhận đã nhận",
        "bạn có thể ứng tuyển theo các bước sau",
    )
    if has_auto_hdr:
        return ("auto_reply", "replied", "🤖 Tự động trả lời (Auto-Reply)", "Header email xác nhận thư tự động / hệ thống Ticket", False)
    if any(k in fa for k in auto_senders):
        return ("auto_reply", "replied", "🤖 Tự động trả lời (Hệ thống/Support)", f"Gửi từ hộp thư hệ thống ({fa})", False)
    if sub_low.startswith(("automatic reply", "auto-reply", "autoreply", "out of office", "thư cảm ơn", "[glints]")):
        return ("auto_reply", "replied", "🤖 Tự động trả lời (Auto-Reply)", "Tiêu đề mẫu trả lời tự động", False)
    if "ai assistant" in fr:
        return ("auto_reply", "replied", "🤖 Tự động trả lời (AI Bot)", "Phản hồi bởi AI Assistant", False)
    matched_auto = next((k for k in auto_body_phrases if k in txt), "")
    if matched_auto:
        return ("auto_reply", "replied", "🤖 Tự động trả lời (ATS/Mẫu sẵn)", f"Nội dung mẫu tự động ('{matched_auto}')", False)

    # 6. Verified Real Human / HR Reply
    return (
        "human_reply",
        "replied",
        "💬 HR / Nhà tuyển dụng Rep Thật",
        "Phản hồi trực tiếp từ người thật (không có dấu hiệu bot/auto-reply)",
        True,
    )


def _load_translate_cache() -> None:
    global TRANSLATE_CACHE_LOADED
    with TRANSLATE_LOCK:
        if TRANSLATE_CACHE_LOADED:
            return
        TRANSLATE_CACHE_LOADED = True
        if TRANSLATE_CACHE_FILE.is_file():
            try:
                raw = json.loads(TRANSLATE_CACHE_FILE.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    TRANSLATE_CACHE.update({str(k): str(v) for k, v in raw.items()})
            except Exception:
                pass


def _save_translate_cache() -> None:
    with TRANSLATE_LOCK:
        try:
            TRANSLATE_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
            TRANSLATE_CACHE_FILE.write_text(json.dumps(TRANSLATE_CACHE, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass


def _offline_recruitment_translate(text: str) -> str:
    """Best-effort phrase translation fallback when Google Translate endpoint is unavailable."""
    out = text
    phrases = [
        (r"\bThank you for your interest\b", "Cảm ơn bạn đã quan tâm"),
        (r"\bThank you for reaching out\b", "Cảm ơn bạn đã liên hệ"),
        (r"\bThank you for applying\b", "Cảm ơn bạn đã ứng tuyển"),
        (r"\bWe have received your application\b", "Chúng tôi đã nhận được hồ sơ ứng tuyển của bạn"),
        (r"\bWe will review your qualifications\b", "Chúng tôi sẽ xem xét năng lực của bạn"),
        (r"\bAddress not found\b", "Không tìm thấy địa chỉ email"),
        (r"\bYour message couldn't be delivered\b", "Thư của bạn không thể gửi tới người nhận"),
        (r"\bThis is not a job offer\b", "Đây chưa phải thư mời nhận việc chính thức"),
        (r"\bUnfortunately\b", "Rất tiếc"),
        (r"\bAutomatic reply\b", "Thư trả lời tự động"),
        (r"\bInterview invitation\b", "Thư mời phỏng vấn"),
        (r"\bBest regards\b", "Trân trọng"),
        (r"\bSincerely\b", "Trân trọng"),
    ]
    for pat, rep in phrases:
        out = re.sub(pat, rep, out, flags=re.I)
    return out


def translate_text_to_vi(text: str) -> str:
    """Translate arbitrary English/German/other email text into natural Vietnamese with disk cache."""
    clean = str(text or "").strip()
    if not clean:
        return ""
    vi_chars = len(re.findall(r"[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", clean, re.I))
    if vi_chars >= 6 and (vi_chars / max(1, len(clean))) > 0.03:
        return clean

    _load_translate_cache()
    with TRANSLATE_LOCK:
        if clean in TRANSLATE_CACHE:
            return TRANSLATE_CACHE[clean]

    chunks: List[str] = []
    cur = ""
    for para in clean.split("\n"):
        if len(cur) + len(para) + 1 > 1400 and cur:
            chunks.append(cur)
            cur = para
        else:
            cur = (cur + "\n" + para) if cur else para
    if cur:
        chunks.append(cur)

    translated_parts: List[str] = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    for ch in chunks:
        if not ch.strip():
            translated_parts.append("")
            continue
        url = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=vi&dt=t&q=" + urllib.parse.quote(ch)
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=6) as resp:
                parsed = json.loads(resp.read().decode("utf-8", errors="ignore"))
                if isinstance(parsed, list) and parsed and isinstance(parsed[0], list):
                    seg_txt = "".join(str(seg[0]) for seg in parsed[0] if isinstance(seg, list) and seg and seg[0])
                    if seg_txt.strip():
                        translated_parts.append(seg_txt)
                        continue
        except Exception:
            pass
        translated_parts.append(_offline_recruitment_translate(ch))

    result = "\n".join(translated_parts).strip()
    if result:
        with TRANSLATE_LOCK:
            TRANSLATE_CACHE[clean] = result
        _save_translate_cache()
    return result


CATEGORY_LABELS_FALLBACK = {
    "hr_talent": "Nhân sự (HR), Tuyển dụng (TA) & C&B",
    "business_sales": "Kinh doanh, Sales, BD & Account",
    "assistant_ops": "Trợ lý (VA/EA), Vận hành, Admin & PM",
    "marketing_content": "Marketing, Content, Social & Creator",
    "ecom_cs": "E-Commerce, Logistics & CSKH",
    "ai_vibe": "AI Gen, Vibe Code, Automation & Video",
    "tutor_ta": "Trợ giảng & Gia sư (Toán/Lý, IELTS, MOS)",
    "admissions_sale": "Tư vấn Tuyển sinh & EdTech",
    "freelance_gig": "Freelance, Dịch thuật & Dự án Ngắn hạn",
    "stock": "Chứng khoán, Phân tích & Đầu tư",
    "finance": "Tài chính, Kế toán, Data & Excel/BI",
    "sales_esg": "Kinh doanh Quốc tế, XNK, ESG & NGO",
}


def _infer_category_from_text(title: str, company: str = "", subj: str = "") -> str:
    txt = f"{title} {company} {subj}".lower()
    if any(k in txt for k in ("hr ", "human resource", "recruiting", "recruiter", "talent", "people ops", "nhân sự", "tuyển dụng")):
        return "hr_talent"
    if any(k in txt for k in ("tutor", "teaching assistant", "teacher", "trợ giảng", "gia sư")):
        return "tutor_ta"
    if any(k in txt for k in ("tuyển sinh", "tư vấn du học", "admission", "enrollment", "student advisor")):
        return "admissions_sale"
    if any(k in txt for k in ("sales", "business dev", "bdr", "sdr", "account executive", "kinh doanh", "partnership")):
        return "business_sales"
    if any(k in txt for k in ("marketing", "content", "copywriter", "writer", "social media", "seo", "creator")):
        return "marketing_content"
    if any(k in txt for k in ("e-commerce", "ecommerce", "shopee", "logistics", "customer success", "customer support", "cskh", "happiness", "tmđt")):
        return "ecom_cs"
    if any(k in txt for k in ("freelance", "contractor", "vlance")):
        return "freelance_gig"
    if any(k in txt for k in ("assistant", "admin", "operations", "project", "coordinator", "trợ lý", "điều phối", "pmo")):
        return "assistant_ops"
    if any(k in txt for k in ("stock", "equity", "trading", "quant", "chứng khoán", "ssi", "dnse", "vietcap", "coingecko")):
        return "stock"
    if any(k in txt for k in ("finance", "financial", "accounting", "data ", "analytics", "momo", "fintech", "tài chính")):
        return "finance"
    if any(k in txt for k in ("esg", "climate", "unicef", "undp", "sustainability", "csr", "ngo")):
        return "sales_esg"
    return "ai_vibe"


def format_application_subject(title: str) -> str:
    """Build mandatory standardized email subject line for Nguyen Tran Tien Phuc."""
    clean_role = re.sub(r"^\s*(?:\[[^\]]+\]\s*)+", "", str(title or "")).strip()
    clean_role = re.sub(r"\s+", " ", clean_role).strip(" -–—:|")
    if len(clean_role) > 90:
        clean_role = clean_role[:87].rsplit(" ", 1)[0].strip()
    if not clean_role:
        clean_role = "ỨNG TUYỂN"
    return f"MAIL ỨNG TUYỂN VỊ TRÍ {clean_role.upper()} - NGUYỄN TRẦN TIẾN PHÚC"


def _extract_title_from_subject(subj: str) -> str:
    s = _clean_reply_subject(subj)
    m0 = re.search(r"MAIL\s+ỨNG\s+TUYỂN\s+VỊ\s+TRÍ\s+(.+?)\s*-\s*NGUYỄN\s+TRẦN\s+TIẾN\s+PHÚC", s, re.I)
    if m0:
        return m0.group(1).strip()
    m1 = re.search(r"Application for (.+?) - Phuc Nguyen", s, re.I)
    if m1:
        return m1.group(1).strip()
    m2 = re.search(r"Ứng tuyển vị trí (.+?) - Nguyễn Trần Tiến Phúc", s, re.I)
    if m2:
        return m2.group(1).strip()
    m3 = re.search(r"Applying for (.+?) at ", s, re.I)
    if m3:
        return m3.group(1).strip()
    return s[:72] if s else "Ứng tuyển vị trí"


def _load_all_system_jobs() -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Load combined jobs from jobs_data.json and vieclamtot_jobs.json for cross-system matching & analytics."""
    jobs_list: List[Dict[str, Any]] = []
    categories_meta = {k: {"label": v, "color": "#38BDF8"} for k, v in CATEGORY_LABELS_FALLBACK.items()}
    seen_ids = set()

    if JOBS_DATA_FILE.is_file():
        try:
            jdata = json.loads(JOBS_DATA_FILE.read_text(encoding="utf-8"))
            if isinstance(jdata.get("categories"), dict) and jdata["categories"]:
                categories_meta = jdata["categories"]
            for j in (jdata.get("jobs") or []):
                jid = str(j.get("id") or "")
                if jid and jid not in seen_ids:
                    seen_ids.add(jid)
                    jobs_list.append(j)
        except Exception:
            pass

    if VIECLAMTOT_DATA_FILE.is_file():
        try:
            vdata = json.loads(VIECLAMTOT_DATA_FILE.read_text(encoding="utf-8"))
            for j in (vdata.get("jobs") or []):
                jid = str(j.get("id") or "")
                if jid and jid not in seen_ids:
                    seen_ids.add(jid)
                    jobs_list.append(j)
        except Exception:
            pass

    return jobs_list, categories_meta


def build_gmail_analytics_payload(cached_sync: Dict[str, Any], hist: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """Build enriched Gmail status + sent items + category/work-mode analytics for UI & replies.html."""
    jobs_list, categories_meta = _load_all_system_jobs()

    jobs_by_id = {j["id"]: j for j in jobs_list if j.get("id")}
    jobs_by_email: Dict[str, Dict[str, Any]] = {}
    for j in jobs_list:
        em = str(j.get("hr_email") or "").strip().lower()
        if em and em not in jobs_by_email:
            jobs_by_email[em] = j

    # Index replies by email & job_id so sent_items know their latest reply/bounce outcome
    replies_raw = list(cached_sync.get("replies") or [])
    reply_by_email: Dict[str, Dict[str, Any]] = {}
    reply_by_jid: Dict[str, Dict[str, Any]] = {}
    rank = {"offer": 6, "interview": 5, "human_reply": 4, "rejected": 3, "auto_reply": 2, "auto_ack": 2, "bounced": 1}

    enriched_replies: List[Dict[str, Any]] = []
    for r in replies_raw:
        item = dict(r)
        # Re-evaluate classifier on cached replies so new precision rules apply immediately
        rt_new, pstat_new, lbl_new, reason_new, is_hum = _classify_reply_message(
            item.get("from_email", ""),
            item.get("from_name", ""),
            item.get("subject", ""),
            item.get("body") or item.get("snippet") or "",
            item.get("headers") or None,
        )
        item["reply_type"] = rt_new
        item["pipeline_status"] = pstat_new
        item["status_label"] = lbl_new
        item["classification_reason"] = reason_new
        item["is_human_verified"] = is_hum
        if rt_new == "bounced" and item.get("failed_email"):
            email_hygiene.add_to_blocklist(item["failed_email"], "Gmail IMAP Bounce")

        jid = item.get("job_id") or ""
        em_key = str(item.get("failed_email") or item.get("hr_email") or item.get("from_email") or "").strip().lower()
        job = jobs_by_id.get(jid) or jobs_by_email.get(em_key)
        hist_entry = (hist.get("sent_ids") or {}).get(jid) or (hist.get("sent_emails") or {}).get(em_key) or {}
        if job:
            item["job_id"] = job["id"]
            item["job_title"] = job["title"]
            item["company"] = job["company"]
            item["category"] = job["category"]
            item["work_mode"] = job.get("work_mode", "")
            item["apply_url"] = email_hygiene.normalize_job_url(job.get("apply_url", ""))
        else:
            if not item.get("company"):
                item["company"] = hist_entry.get("company") or item.get("from_name") or (em_key.split("@")[1] if "@" in em_key else "Nhà tuyển dụng")
            if not item.get("job_title"):
                item["job_title"] = _extract_title_from_subject(hist_entry.get("subject") or item.get("subject") or "")
            item["category"] = item.get("category") or _infer_category_from_text(item["job_title"], item["company"], item.get("subject", ""))
            item["work_mode"] = item.get("work_mode") or "Remote Quốc tế"
        cat_key = item.get("category") or "assistant_ops"
        item["category_label"] = (categories_meta.get(cat_key) or {}).get("label") or CATEGORY_LABELS_FALLBACK.get(cat_key, cat_key)
        item["account_email"] = item.get("account_email") or cached_sync.get("sender_email") or DEFAULT_SENDER
        enriched_replies.append(item)

        rt = item.get("reply_type", "")
        if em_key:
            prev = reply_by_email.get(em_key)
            if not prev or rank.get(rt, 0) > rank.get(prev.get("reply_type", ""), 0):
                reply_by_email[em_key] = item
        if item.get("job_id"):
            prevj = reply_by_jid.get(item["job_id"])
            if not prevj or rank.get(rt, 0) > rank.get(prevj.get("reply_type", ""), 0):
                reply_by_jid[item["job_id"]] = item

    # Build normalized sent_items from sent_history
    sent_items: List[Dict[str, Any]] = []
    seen_sent = set()
    all_hist_rows = list((hist.get("sent_emails") or {}).values()) + list((hist.get("sent_ids") or {}).values())
    for entry in all_hist_rows:
        if not isinstance(entry, dict):
            continue
        em = str(entry.get("email") or "").strip().lower()
        jid = str(entry.get("id") or "").strip()
        dedupe = em or jid
        if not dedupe or dedupe in seen_sent:
            continue
        seen_sent.add(dedupe)
        job = jobs_by_id.get(jid) or jobs_by_email.get(em)
        subj = str(entry.get("subject") or "").strip()
        company = (job["company"] if job else "") or str(entry.get("company") or "").strip() or (em.split("@")[1] if "@" in em else "Nhà tuyển dụng")
        title = (job["title"] if job else "") or _extract_title_from_subject(subj)
        cat = (job["category"] if job else "") or _infer_category_from_text(title, company, subj)
        if cat == "assistant_pm":
            cat = "assistant_ops"
        work_mode = (job.get("work_mode") if job else "") or ("Part-time TP.HCM" if "TP.HCM" in subj else "Remote Quốc tế")
        rep = reply_by_email.get(em) or (reply_by_jid.get(jid) if jid else None)
        if rep:
            rt = rep.get("reply_type", "human_reply")
            deliv = "bounced" if rt == "bounced" else "replied"
            rlabel = rep.get("status_label", "")
        else:
            rt = "delivered"
            deliv = "delivered"
            rlabel = "✅ Đã gửi tới HR"
        sent_items.append({
            "id": jid,
            "email": em,
            "company": company,
            "title": title,
            "subject": subj,
            "sent_at": str(entry.get("sent_at") or ""),
            "category": cat,
            "category_label": (categories_meta.get(cat) or {}).get("label") or CATEGORY_LABELS_FALLBACK.get(cat, cat),
            "work_mode": work_mode,
            "delivery_status": deliv,
            "reply_type": rt,
            "reply_label": rlabel,
        })

    sent_items.sort(key=lambda x: x.get("sent_at") or "", reverse=True)

    # Aggregate jobs summary
    by_cat: Dict[str, int] = {}
    by_mode: Dict[str, int] = {}
    for j in jobs_list:
        c = j.get("category") or "assistant_ops"
        by_cat[c] = by_cat.get(c, 0) + 1
        wm = j.get("work_mode") or "Remote Quốc tế"
        by_mode[wm] = by_mode.get(wm, 0) + 1

    out = dict(cached_sync)
    counts = {
        "offer": sum(1 for r in enriched_replies if r.get("reply_type") == "offer"),
        "interview": sum(1 for r in enriched_replies if r.get("reply_type") == "interview"),
        "human_reply": sum(1 for r in enriched_replies if r.get("reply_type") == "human_reply"),
        "auto_reply": sum(1 for r in enriched_replies if r.get("reply_type") in ("auto_reply", "auto_ack")),
        "rejected": sum(1 for r in enriched_replies if r.get("reply_type") == "rejected"),
        "bounced": sum(1 for r in enriched_replies if r.get("reply_type") == "bounced"),
    }
    st_out = dict(out.get("stats") or {})
    st_out.update(counts)
    st_out["auto_ack"] = counts["auto_reply"]
    st_out["inbox_replies_total"] = len(enriched_replies)
    out["stats"] = st_out
    out["replies"] = enriched_replies
    out["sent_items"] = sent_items
    out["categories_meta"] = categories_meta
    out["jobs_summary"] = {
        "total": len(jobs_list),
        "with_email": sum(1 for j in jobs_list if j.get("hr_email")),
        "with_zalo_phone": sum(1 for j in jobs_list if j.get("contact_phone")),
        "by_category": by_cat,
        "by_work_mode": by_mode,
    }
    out["sent_history_count"] = len(hist.get("sent_emails") or {})
    out["sent_ids"] = list((hist.get("sent_ids") or {}).keys())
    out["sent_emails"] = list((hist.get("sent_emails") or {}).keys())
    out["sent_urls"] = list((hist.get("sent_urls") or {}).keys())
    out["accounts"] = get_public_accounts_state()
    return out


def _build_jobs_lookup() -> Tuple[Dict[str, List[Dict[str, Any]]], Dict[str, List[Dict[str, Any]]], Dict[str, List[Dict[str, Any]]]]:
    """Index all system jobs (jobs_data.json + vieclamtot_jobs.json) by lowercased email, domain, and subject lines."""
    by_email: Dict[str, List[Dict[str, Any]]] = {}
    by_domain: Dict[str, List[Dict[str, Any]]] = {}
    by_subj: Dict[str, List[Dict[str, Any]]] = {}
    jobs, _ = _load_all_system_jobs()
    if not jobs:
        return by_email, by_domain, by_subj

    for j in jobs:
        em = str(j.get("hr_email") or "").strip().lower()
        if em and "@" in em:
            by_email.setdefault(em, []).append(j)
            dom = em.split("@", 1)[1]
            if dom not in GENERIC_EMAIL_DOMAINS:
                by_domain.setdefault(dom, []).append(j)
        t = j.get("tailored") or {}
        subjs = [t.get("email_subject", "")] + list((t.get("subject_variants") or {}).values())
        for s in subjs:
            sc = re.sub(r"\s+", " ", str(s or "")).strip().lower()
            if sc:
                by_subj.setdefault(sc, []).append(j)
    return by_email, by_domain, by_subj


def _match_job_from_email_fields(
    by_email: Dict[str, List[Dict[str, Any]]],
    by_domain: Dict[str, List[Dict[str, Any]]],
    by_subj: Dict[str, List[Dict[str, Any]]],
    addr: str,
    clean_subj: str,
) -> Optional[Dict[str, Any]]:
    """Match an email address + cleaned subject to a job in jobs_data.json."""
    low_addr = (addr or "").strip().lower()
    low_subj = (clean_subj or "").strip().lower()
    dom = low_addr.split("@", 1)[1] if "@" in low_addr else ""

    if low_subj and low_subj in by_subj:
        cands = by_subj[low_subj]
        for c in cands:
            if (c.get("hr_email") or "").strip().lower() == low_addr:
                return c
        if dom:
            for c in cands:
                cdom = (c.get("hr_email") or "").strip().lower().split("@")[-1]
                if cdom and (dom == cdom or dom.endswith("." + cdom) or cdom.endswith("." + dom)):
                    return c
        return cands[0]

    if low_addr and low_addr in by_email:
        return by_email[low_addr][0]

    if dom and dom not in GENERIC_EMAIL_DOMAINS:
        for kdom, jlist in by_domain.items():
            if dom == kdom or dom.endswith("." + kdom) or kdom.endswith("." + dom):
                return jlist[0]
    return None


def _parse_email_date(raw_date: str) -> Tuple[str, str]:
    """Return (display_date_local, iso_sortable) from RFC 2822 Date header."""
    if not raw_date:
        return ("", "")
    try:
        dt = email.utils.parsedate_to_datetime(raw_date)
        if dt.tzinfo is not None:
            dt = dt.astimezone()
        return (dt.strftime("%Y-%m-%d %H:%M"), dt.isoformat())
    except Exception:
        return (raw_date[:25], "")


def load_cached_gmail_sync() -> Dict[str, Any]:
    """Read cached Gmail reply/status snapshot from data/gmail_sync.json."""
    with GMAIL_SYNC_LOCK:
        if not GMAIL_SYNC_FILE.is_file():
            return {"ok": True, "synced_at": "", "stats": {}, "replies": []}
        try:
            data = json.loads(GMAIL_SYNC_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("ok", True)
                return data
        except Exception:
            pass
    return {"ok": True, "synced_at": "", "stats": {}, "replies": []}


def load_cached_gmail_sync_summary() -> Dict[str, Any]:
    data = load_cached_gmail_sync()
    return {
        "synced_at": data.get("synced_at", ""),
        "stats": data.get("stats") or {},
    }


ACCOUNTS_LOCK = threading.RLock()


def _today_str() -> str:
    return time.strftime("%Y-%m-%d")


def _mask_secret(pw: str) -> str:
    s = (pw or "").strip()
    if len(s) <= 4:
        return "****" if s else ""
    return f"{s[:2]}***{s[-2:]}"


def _normalize_account_entry(raw: Dict[str, Any], idx: int = 1) -> Dict[str, Any]:
    today = _today_str()
    em = str(raw.get("email") or raw.get("sender_email") or "").strip()
    pw = str(raw.get("app_password") or "").replace(" ", "").strip()
    qdate = str(raw.get("quota_date") or today).strip()
    sent_today = int(raw.get("sent_today") or 0)
    quota_exhausted = bool(raw.get("quota_exhausted", False))
    last_err = str(raw.get("last_error") or "").strip()
    if qdate != today:
        qdate = today
        sent_today = 0
        quota_exhausted = False
        last_err = ""
    return {
        "id": str(raw.get("id") or f"acc_{idx}"),
        "email": em,
        "display_name": str(raw.get("display_name") or "Nguyen Tran Tien Phuc").strip(),
        "app_password": pw,
        "smtp_host": str(raw.get("smtp_host") or DEFAULT_SMTP_HOST).strip(),
        "smtp_port": int(raw.get("smtp_port") or DEFAULT_SMTP_PORT),
        "imap_host": str(raw.get("imap_host") or DEFAULT_IMAP_HOST).strip(),
        "imap_port": int(raw.get("imap_port") or DEFAULT_IMAP_PORT),
        "daily_limit": max(10, int(raw.get("daily_limit") or 450)),
        "sent_today": sent_today,
        "quota_date": qdate,
        "quota_exhausted": quota_exhausted,
        "last_error": last_err,
    }


def _load_accounts_store() -> Dict[str, Any]:
    """Load multi-account pool from .env.local with 100% backward compatibility for flat schema."""
    with ACCOUNTS_LOCK:
        today = _today_str()
        raw: Dict[str, Any] = {}
        if SECRET_FILE.is_file():
            try:
                parsed = json.loads(SECRET_FILE.read_text(encoding="utf-8"))
                if isinstance(parsed, dict):
                    raw = parsed
            except Exception:
                raw = {}

        accounts: List[Dict[str, Any]] = []
        raw_list = raw.get("accounts")
        if isinstance(raw_list, list) and raw_list:
            for i, row in enumerate(raw_list, 1):
                if isinstance(row, dict) and (row.get("email") or row.get("sender_email")):
                    accounts.append(_normalize_account_entry(row, i))
        elif raw.get("sender_email") or raw.get("email"):
            accounts.append(_normalize_account_entry(raw, 1))

        active_id = str(raw.get("active_account_id") or "").strip()
        if accounts and not any(a["id"] == active_id for a in accounts):
            active_id = accounts[0]["id"]

        return {
            "active_account_id": active_id,
            "accounts": accounts,
            "quota_date": today,
        }


def _save_accounts_store(store: Dict[str, Any]) -> None:
    with ACCOUNTS_LOCK:
        accounts = store.get("accounts") or []
        active_id = store.get("active_account_id") or (accounts[0]["id"] if accounts else "")
        active_acc = next((a for a in accounts if a["id"] == active_id), accounts[0] if accounts else None)
        out = {
            "sender_email": active_acc["email"] if active_acc else DEFAULT_SENDER,
            "app_password": active_acc["app_password"] if active_acc else "",
            "active_account_id": active_id,
            "accounts": accounts,
        }
        SECRET_FILE.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


def get_public_accounts_state() -> Dict[str, Any]:
    store = _load_accounts_store()
    active_id = store["active_account_id"]
    pub_list = []
    for a in store["accounts"]:
        pub_list.append({
            "id": a["id"],
            "email": a["email"],
            "display_name": a["display_name"],
            "smtp_host": a["smtp_host"],
            "smtp_port": a["smtp_port"],
            "imap_host": a["imap_host"],
            "daily_limit": a["daily_limit"],
            "sent_today": a["sent_today"],
            "quota_date": a["quota_date"],
            "quota_exhausted": a["quota_exhausted"],
            "last_error": a["last_error"],
            "has_password": bool(a["app_password"]),
            "masked_password": _mask_secret(a["app_password"]),
            "is_active": a["id"] == active_id,
        })
    return {
        "active_account_id": active_id,
        "total": len(pub_list),
        "available_count": sum(1 for a in pub_list if a["has_password"] and not a["quota_exhausted"] and a["sent_today"] < a["daily_limit"]),
        "accounts": pub_list,
    }


def _get_account_by_id_or_active(account_id: str = "") -> Optional[Dict[str, Any]]:
    store = _load_accounts_store()
    if account_id:
        for a in store["accounts"]:
            if a["id"] == account_id or a["email"].lower() == account_id.lower():
                return a
    aid = store["active_account_id"]
    for a in store["accounts"]:
        if a["id"] == aid:
            return a
    return store["accounts"][0] if store["accounts"] else None


def test_account_smtp(email_addr: str, app_password: str, smtp_host: str = DEFAULT_SMTP_HOST, smtp_port: int = DEFAULT_SMTP_PORT) -> Tuple[bool, str]:
    try:
        srv = smtplib.SMTP(smtp_host, int(smtp_port), timeout=15)
        srv.ehlo()
        srv.starttls()
        srv.ehlo()
        srv.login(email_addr, app_password)
        srv.quit()
        return True, "Đăng nhập SMTP thành công!"
    except Exception as exc:
        return False, f"Đăng nhập SMTP thất bại: {exc}"


def add_or_update_account(payload: Dict[str, Any]) -> Dict[str, Any]:
    em = str(payload.get("email") or "").strip().lower()
    pw = str(payload.get("app_password") or "").replace(" ", "").strip()
    if not em or "@" not in em:
        return {"ok": False, "error": "Địa chỉ Gmail không hợp lệ."}
    display_name = str(payload.get("display_name") or "Nguyen Tran Tien Phuc").strip()
    smtp_host = str(payload.get("smtp_host") or DEFAULT_SMTP_HOST).strip()
    smtp_port = int(payload.get("smtp_port") or DEFAULT_SMTP_PORT)
    imap_host = str(payload.get("imap_host") or DEFAULT_IMAP_HOST).strip()
    daily_limit = max(10, int(payload.get("daily_limit") or 450))
    set_active = bool(payload.get("set_active", True))
    do_test = bool(payload.get("test_connection", False))

    with ACCOUNTS_LOCK:
        store = _load_accounts_store()
        existing = next((a for a in store["accounts"] if a["email"].lower() == em), None)
        if not pw or pw == "__SAVED__":
            pw = existing["app_password"] if existing else ""
        if not pw:
            return {"ok": False, "error": "Vui lòng nhập Gmail App Password (16 ký tự)."}

        if do_test:
            ok_t, msg_t = test_account_smtp(em, pw, smtp_host, smtp_port)
            if not ok_t:
                return {"ok": False, "error": msg_t}

        if existing:
            existing.update({
                "display_name": display_name,
                "app_password": pw,
                "smtp_host": smtp_host,
                "smtp_port": smtp_port,
                "imap_host": imap_host,
                "daily_limit": daily_limit,
                "quota_exhausted": False,
                "last_error": "",
            })
            chosen_id = existing["id"]
        else:
            used_ids = {a["id"] for a in store["accounts"]}
            idx = len(store["accounts"]) + 1
            while f"acc_{idx}" in used_ids:
                idx += 1
            new_acc = _normalize_account_entry({
                "id": f"acc_{idx}",
                "email": em,
                "display_name": display_name,
                "app_password": pw,
                "smtp_host": smtp_host,
                "smtp_port": smtp_port,
                "imap_host": imap_host,
                "daily_limit": daily_limit,
            }, idx)
            store["accounts"].append(new_acc)
            chosen_id = new_acc["id"]

        if set_active:
            store["active_account_id"] = chosen_id
            close_pooled_smtp()
        _save_accounts_store(store)
    return {"ok": True, "account_id": chosen_id, "state": get_public_accounts_state()}


def switch_active_account(account_id: str = "", next_available: bool = False) -> Dict[str, Any]:
    with ACCOUNTS_LOCK:
        store = _load_accounts_store()
        accounts = store["accounts"]
        if not accounts:
            return {"ok": False, "error": "Chưa có tài khoản Gmail nào được cấu hình."}

        chosen = None
        if next_available:
            cur_id = store["active_account_id"]
            for a in accounts:
                if a["id"] != cur_id and a["app_password"] and not a["quota_exhausted"] and a["sent_today"] < a["daily_limit"]:
                    chosen = a
                    break
            if not chosen:
                return {"ok": False, "error": "Không còn tài khoản Gmail dự phòng nào khả dụng hôm nay. Hãy thêm Gmail mới!"}
        else:
            chosen = next((a for a in accounts if a["id"] == account_id or a["email"].lower() == account_id.lower()), None)
            if not chosen:
                return {"ok": False, "error": "Không tìm thấy tài khoản Gmail cần chuyển."}

        store["active_account_id"] = chosen["id"]
        _save_accounts_store(store)
        close_pooled_smtp()
    return {"ok": True, "active_account_id": chosen["id"], "active_email": chosen["email"], "state": get_public_accounts_state()}


def delete_account(account_id: str) -> Dict[str, Any]:
    with ACCOUNTS_LOCK:
        store = _load_accounts_store()
        if len(store["accounts"]) <= 1:
            return {"ok": False, "error": "Cần giữ lại ít nhất 1 tài khoản Gmail chính."}
        new_list = [a for a in store["accounts"] if a["id"] != account_id]
        if len(new_list) == len(store["accounts"]):
            return {"ok": False, "error": "Không tìm thấy tài khoản."}
        store["accounts"] = new_list
        if store["active_account_id"] == account_id:
            store["active_account_id"] = new_list[0]["id"]
            close_pooled_smtp()
        _save_accounts_store(store)
    return {"ok": True, "state": get_public_accounts_state()}


def reset_account_quota(account_id: str) -> Dict[str, Any]:
    with ACCOUNTS_LOCK:
        store = _load_accounts_store()
        acc = next((a for a in store["accounts"] if a["id"] == account_id), None)
        if not acc:
            return {"ok": False, "error": "Không tìm thấy tài khoản."}
        acc["quota_exhausted"] = False
        acc["sent_today"] = 0
        acc["last_error"] = ""
        acc["quota_date"] = _today_str()
        _save_accounts_store(store)
    return {"ok": True, "state": get_public_accounts_state()}


def record_account_sent(email_addr: str) -> None:
    with ACCOUNTS_LOCK:
        store = _load_accounts_store()
        acc = next((a for a in store["accounts"] if a["email"].lower() == (email_addr or "").lower()), None)
        if acc:
            acc["sent_today"] = int(acc.get("sent_today") or 0) + 1
            acc["quota_date"] = _today_str()
            _save_accounts_store(store)


def mark_account_quota_exhausted(email_addr: str, reason: str = "") -> None:
    with ACCOUNTS_LOCK:
        store = _load_accounts_store()
        acc = next((a for a in store["accounts"] if a["email"].lower() == (email_addr or "").lower()), None)
        if acc:
            acc["quota_exhausted"] = True
            acc["last_error"] = str(reason)[:140]
            acc["quota_date"] = _today_str()
            _save_accounts_store(store)


def load_local_smtp_secret() -> Dict[str, str]:
    """Load active Gmail App Password credentials from .env.local (backward compatible)."""
    acc = _get_account_by_id_or_active()
    if acc:
        return {"sender_email": acc["email"], "app_password": acc["app_password"]}
    return {}


def sync_gmail_inbox_and_sent(payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Connect via IMAP SSL across active or all configured Gmail accounts, sync Sent + INBOX replies/bounces."""
    payload = payload or {}
    store = _load_accounts_store()
    req_email = str(payload.get("sender_email") or "").strip()
    req_pass = str(payload.get("app_password") or "").replace(" ", "").strip()
    sync_all = bool(payload.get("sync_all_accounts", True))

    target_accounts: List[Dict[str, str]] = []
    if req_email and req_pass and req_pass != "__SAVED__":
        target_accounts.append({"email": req_email, "app_password": req_pass, "imap_host": DEFAULT_IMAP_HOST})
    elif sync_all and store["accounts"]:
        for a in store["accounts"]:
            if a.get("email") and a.get("app_password"):
                target_accounts.append({"email": a["email"], "app_password": a["app_password"], "imap_host": a.get("imap_host") or DEFAULT_IMAP_HOST})
    elif store["accounts"]:
        acc = _get_account_by_id_or_active()
        if acc and acc.get("app_password"):
            target_accounts.append({"email": acc["email"], "app_password": acc["app_password"], "imap_host": acc.get("imap_host") or DEFAULT_IMAP_HOST})

    if not target_accounts:
        return {
            "ok": False,
            "error": "Thiếu Gmail hoặc App Password trong .env.local để kết nối IMAP.",
            "synced_at": "",
            "stats": {},
            "replies": [],
        }

    by_email, by_domain, by_subj = _build_jobs_lookup()
    hist = load_sent_history()
    sent_gmail_total = 0
    replies: List[Dict[str, Any]] = []
    seen_msg_keys = set()
    synced_accounts: List[str] = []
    last_err = ""

    for acc in target_accounts:
        sender_email = acc["email"]
        raw_pass = acc["app_password"]
        imap_host = acc.get("imap_host") or DEFAULT_IMAP_HOST
        try:
            imap = imaplib.IMAP4_SSL(imap_host, DEFAULT_IMAP_PORT, timeout=20)
            imap.login(sender_email, raw_pass)
        except Exception as exc:
            last_err = f"{sender_email}: {exc}"
            continue

        synced_accounts.append(sender_email)
        try:
            # 1. Sync Gmail Sent folder
            sent_folder = None
            _, folder_rows = imap.list()
            for row in (folder_rows or []):
                line = row.decode("utf-8", errors="replace") if isinstance(row, bytes) else str(row)
                if "\\Sent" in line:
                    sent_folder = line.split(' "/" ')[-1].strip().strip('"')
                    break

            if sent_folder:
                typ, _ = imap.select(f'"{sent_folder}"', readonly=True)
                if typ == "OK":
                    _, sdata = imap.search(None, "ALL")
                    sent_ids = (sdata[0] or b"").split()
                    sent_gmail_total += len(sent_ids)
                    target_sent = sent_ids[-2000:]
                    for start in range(0, len(target_sent), 150):
                        batch = target_sent[start:start + 150]
                        if not batch:
                            continue
                        _, fetched = imap.fetch(b",".join(batch), "(BODY.PEEK[HEADER.FIELDS (TO SUBJECT DATE)])")
                        for item in (fetched or []):
                            if not isinstance(item, tuple) or len(item) < 2:
                                continue
                            msg = email.message_from_bytes(item[1])
                            subj = _decode_mime_header(msg.get("Subject"))
                            if "[TEST-SELF" in subj.upper():
                                continue
                            clean_subj = _clean_reply_subject(subj)
                            date_disp, _ = _parse_email_date(msg.get("Date") or "")
                            to_addrs = [a.strip().lower() for _, a in email.utils.getaddresses([msg.get("To") or ""]) if "@" in a]
                            for to_em in to_addrs:
                                if to_em == sender_email.lower():
                                    continue
                                matched_job = _match_job_from_email_fields(by_email, by_domain, by_subj, to_em, clean_subj)
                                jid = matched_job["id"] if matched_job else ""
                                comp = matched_job["company"] if matched_job else ""
                                murl = email_hygiene.normalize_job_url(matched_job.get("apply_url", "")) if matched_job else ""
                                sent_entry = {
                                    "company": comp,
                                    "subject": subj,
                                    "sent_at": date_disp or time.strftime("%Y-%m-%d %H:%M"),
                                    "email": to_em,
                                    "id": jid,
                                    "url": murl,
                                }
                                if to_em and to_em not in hist["sent_emails"]:
                                    hist["sent_emails"][to_em] = sent_entry
                                if jid and jid not in hist["sent_ids"]:
                                    hist["sent_ids"][jid] = sent_entry
                                if murl and murl not in hist.get("sent_urls", {}):
                                    hist.setdefault("sent_urls", {})[murl] = sent_entry

            # 2. Sync INBOX replies, interview requests, rejections & bounces
            typ, _ = imap.select("INBOX", readonly=True)
            if typ == "OK":
                _, idata = imap.search(None, "ALL")
                inbox_ids = (idata[0] or b"").split()
                target_inbox = inbox_ids[-180:]
                raw_msgs: List[Tuple[str, bytes]] = []
                for start in range(0, len(target_inbox), 40):
                    batch = target_inbox[start:start + 40]
                    if not batch:
                        continue
                    _, fetched = imap.fetch(b",".join(batch), "(RFC822)")
                    for item in (fetched or []):
                        if isinstance(item, tuple) and len(item) >= 2:
                            head_info = item[0].decode("utf-8", errors="ignore") if isinstance(item[0], bytes) else str(item[0])
                            m_seq = re.match(r"(\d+)\s+\(", head_info)
                            seq_id = m_seq.group(1) if m_seq else ""
                            raw_msgs.append((seq_id, item[1]))

                for seq_id, raw_bytes in raw_msgs:
                    msg = email.message_from_bytes(raw_bytes)
                    subj = _decode_mime_header(msg.get("Subject"))
                    if "[TEST-SELF" in subj.upper():
                        continue
                    from_raw = _decode_mime_header(msg.get("From"))
                    from_name, from_addr = email.utils.parseaddr(from_raw)
                    from_addr = (from_addr or "").strip().lower()
                    if from_addr == sender_email.lower():
                        continue

                    body_txt = _extract_email_body(msg)
                    hdrs = {
                        k.lower(): _decode_mime_header(msg.get(k))
                        for k in (
                            "Auto-Submitted", "X-Autoreply", "X-Autorespond",
                            "X-Auto-Response-Suppress", "Precedence", "List-Id",
                            "X-Zendesk-Ticket-Id", "X-Freshdesk-Ticket-Id",
                            "X-Failed-Recipients", "Content-Type",
                        )
                        if msg.get(k)
                    }
                    reply_type, pipeline_status, status_label, reason_vi, is_human = _classify_reply_message(
                        from_addr, from_raw, subj, body_txt, headers=hdrs
                    )

                    raw_str = raw_bytes.decode("utf-8", errors="replace")
                    failed_em = ""
                    if reply_type == "bounced":
                        m_fail = msg.get("X-Failed-Recipients")
                        if not m_fail:
                            m_list = re.findall(r"Final-Recipient:\s*rfc822;\s*([^\s\r\n;]+)", raw_str, re.I)
                            if not m_list:
                                m_list = re.findall(
                                    r"Your message to\s+([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})\s+couldn't be delivered",
                                    raw_str,
                                    re.I,
                                )
                            m_fail = m_list[0] if m_list else ""
                        failed_em = (m_fail or "").strip().lower()
                        if failed_em and "@" in failed_em:
                            email_hygiene.add_to_blocklist(failed_em, f"Gmail IMAP Bounce ({subj[:40]})")
                    elif reply_type == "auto_reply" and any(
                        p in body_txt.lower() for p in ("do not process job applications", "no longer in use")
                    ):
                        if from_addr and "@" in from_addr:
                            email_hygiene.add_to_blocklist(from_addr, "Không nhận hồ sơ qua email")

                    msg_id = _decode_mime_header(msg.get("Message-ID")) or f"inbox_{sender_email}_{seq_id}_{len(replies)}"
                    dedupe_k = (sender_email.lower(), msg_id)
                    if dedupe_k in seen_msg_keys:
                        continue
                    seen_msg_keys.add(dedupe_k)

                    clean_subj = _clean_reply_subject(subj)
                    lookup_addr = failed_em if (reply_type == "bounced" and failed_em) else from_addr
                    matched_job = _match_job_from_email_fields(by_email, by_domain, by_subj, lookup_addr, clean_subj)

                    date_disp, date_iso = _parse_email_date(msg.get("Date") or "")
                    snippet = re.sub(r"\s+", " ", body_txt).strip()[:240]
                    replies.append({
                        "msg_id": msg_id,
                        "seq": seq_id,
                        "account_email": sender_email,
                        "from_name": (from_name or from_addr or "Unknown").strip(),
                        "from_email": from_addr,
                        "failed_email": failed_em,
                        "subject": subj or "(Không có tiêu đề)",
                        "date": date_disp,
                        "date_iso": date_iso,
                        "snippet": snippet,
                        "body": body_txt,
                        "headers": hdrs,
                        "reply_type": reply_type,
                        "pipeline_status": pipeline_status,
                        "status_label": status_label,
                        "classification_reason": reason_vi,
                        "is_human_verified": is_human,
                        "job_id": matched_job["id"] if matched_job else "",
                        "job_title": matched_job["title"] if matched_job else "",
                        "company": matched_job["company"] if matched_job else "",
                        "hr_email": matched_job.get("hr_email", "") if matched_job else (failed_em or from_addr),
                        "apply_url": email_hygiene.normalize_job_url(matched_job.get("apply_url", "")) if matched_job else "",
                    })
        finally:
            try:
                imap.logout()
            except Exception:
                pass

    if not synced_accounts:
        return {
            "ok": False,
            "error": f"Đăng nhập Gmail IMAP thất bại: {last_err}",
            "synced_at": "",
            "stats": {},
            "replies": [],
        }

    with HISTORY_LOCK:
        _write_sent_history(hist)

    replies.sort(key=lambda r: (r.get("date_iso") or "", int(r.get("seq") or 0) if str(r.get("seq") or "").isdigit() else 0), reverse=True)

    counts = {
        "offer": sum(1 for r in replies if r["reply_type"] == "offer"),
        "interview": sum(1 for r in replies if r["reply_type"] == "interview"),
        "human_reply": sum(1 for r in replies if r["reply_type"] == "human_reply"),
        "auto_reply": sum(1 for r in replies if r["reply_type"] in ("auto_reply", "auto_ack")),
        "rejected": sum(1 for r in replies if r["reply_type"] == "rejected"),
        "bounced": sum(1 for r in replies if r["reply_type"] == "bounced"),
    }
    matched_job_ids = {r["job_id"] for r in replies if r.get("job_id")}
    synced_at = time.strftime("%Y-%m-%d %H:%M:%S")
    primary_sender = synced_accounts[0]
    result = {
        "ok": True,
        "synced_at": synced_at,
        "sender_email": primary_sender,
        "synced_accounts": synced_accounts,
        "stats": {
            "sent_gmail_total": sent_gmail_total,
            "sent_history_count": len(hist["sent_emails"]),
            "inbox_replies_total": len(replies),
            "matched_jobs_count": len(matched_job_ids),
            "offer": counts["offer"],
            "interview": counts["interview"],
            "human_reply": counts["human_reply"],
            "auto_reply": counts["auto_reply"],
            "auto_ack": counts["auto_reply"],
            "rejected": counts["rejected"],
            "bounced": counts["bounced"],
        },
        "sent_ids": list(hist["sent_ids"].keys()),
        "sent_emails": list(hist["sent_emails"].keys()),
        "sent_urls": list(hist.get("sent_urls", {}).keys()),
        "replies": replies,
    }
    with GMAIL_SYNC_LOCK:
        GMAIL_SYNC_FILE.parent.mkdir(parents=True, exist_ok=True)
        GMAIL_SYNC_FILE.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def dns_domain_exists(domain: str) -> bool:
    """Strict DNS MX check via email_hygiene (never accepts bare A-record without MX)."""
    _, ok, _, _ = email_hygiene.check_strict_mx(domain)
    return ok


def get_mx_hosts(domain: str) -> List[str]:
    """Return strict DNS MX hosts via email_hygiene."""
    _, ok, mxs, _ = email_hygiene.check_strict_mx(domain)
    return mxs if ok else []


def verify_recipient_mailbox(email: str, force_refresh: bool = False) -> Dict[str, Any]:
    """
    Zero-bounce recipient check:
      1. Syntax + Persistent Bounce Blocklist + Trap/Support filter + Strict DNS MX via email_hygiene.
      2. Optional quick port-25 RCPT probe (falling back gracefully to MX_VERIFIED if ISP blocks port 25!).
    """
    hyg = email_hygiene.validate_email_for_send(email, check_mx=True)
    if not hyg["ok"]:
        return {
            "email": hyg["email"],
            "ok": False,
            "verified": False,
            "status": hyg["status"],
            "code": 0,
            "mx": "",
            "detail": hyg["detail"],
        }

    addr = hyg["email"]
    key = addr.lower()
    if not force_refresh:
        with CACHE_LOCK:
            cached = VERIFY_CACHE.get(key)
            if cached:
                return dict(cached)

    dom = key.split("@", 1)[1]
    mxs = get_mx_hosts(dom)
    for mx in mxs[:1]:
        try:
            s = smtplib.SMTP(mx, 25, timeout=3)
            s.ehlo("gmail.com")
            s.mail(DEFAULT_SENDER)
            code, raw_msg = s.rcpt(addr)
            bogus_code, _ = s.rcpt(f"nonexistent_zz998877@{dom}")
            try:
                s.quit()
            except Exception:
                pass
            msg_str = raw_msg.decode("utf-8", errors="ignore") if isinstance(raw_msg, bytes) else str(raw_msg)
            if code == 250 and bogus_code != 250:
                res = {"email": addr, "ok": True, "verified": True, "status": "VERIFIED_250", "code": code, "mx": mx, "detail": f"Hộp thư tồn tại thật ({mx})"}
                with CACHE_LOCK:
                    VERIFY_CACHE[key] = res
                return res
            if code >= 500:
                email_hygiene.add_to_blocklist(addr, f"SMTP {code}: {msg_str[:60]}")
                res = {"email": addr, "ok": False, "verified": False, "status": "INVALID_550", "code": code, "mx": mx, "detail": f"Từ chối {code}: {msg_str[:80]}"}
                with CACHE_LOCK:
                    VERIFY_CACHE[key] = res
                return res
            res = {"email": addr, "ok": True, "verified": True, "status": "CATCHALL_250" if code == 250 else "MX_VERIFIED", "code": code, "mx": mx, "detail": f"Sạch & MX hoạt động ({mx})"}
            with CACHE_LOCK:
                VERIFY_CACHE[key] = res
            return res
        except Exception:
            break

    # ISP blocks outbound port 25 -> rely on strict MX + blocklist + trap hygiene
    res = {
        "email": addr,
        "ok": True,
        "verified": True,
        "status": "MX_VERIFIED",
        "code": 0,
        "mx": hyg["mx"],
        "detail": hyg["detail"],
    }
    with CACHE_LOCK:
        VERIFY_CACHE[key] = res
    return res


def close_pooled_smtp() -> None:
    """Safely close cached authenticated SMTP session."""
    with SMTP_LOCK:
        srv = SMTP_POOL.get("server")
        SMTP_POOL.update({"server": None, "sender": "", "password": "", "host": "", "port": 0})
        if srv is not None:
            try:
                srv.quit()
            except Exception:
                pass


def _get_or_open_smtp(host: str, port: int, sender_email: str, app_password: str, force_new: bool = False) -> smtplib.SMTP:
    """Reuse or open an authenticated TLS SMTP connection."""
    with SMTP_LOCK:
        srv = SMTP_POOL.get("server")
        same_creds = (
            srv is not None
            and not force_new
            and SMTP_POOL.get("sender") == sender_email
            and SMTP_POOL.get("password") == app_password
            and SMTP_POOL.get("host") == host
            and SMTP_POOL.get("port") == port
        )
        if same_creds:
            try:
                code, _ = srv.noop()
                if code == 250:
                    return srv
            except Exception:
                pass
        if srv is not None:
            try:
                srv.quit()
            except Exception:
                pass
            SMTP_POOL["server"] = None

        new_srv = smtplib.SMTP(host, port, timeout=20)
        new_srv.ehlo()
        new_srv.starttls()
        new_srv.ehlo()
        new_srv.login(sender_email, app_password)
        SMTP_POOL.update({"server": new_srv, "sender": sender_email, "password": app_password, "host": host, "port": port})
        return new_srv


def check_cv_assets() -> Dict[str, Any]:
    """Check presence and byte size of candidate PDF CVs in assets/."""
    info: Dict[str, Any] = {}
    for lang, path in CV_FILES.items():
        if path.is_file():
            info[lang] = {
                "filename": path.name,
                "exists": True,
                "bytes": path.stat().st_size,
            }
        else:
            info[lang] = {"filename": path.name, "exists": False, "bytes": 0}
    return info


def build_email_message(
    sender_email: str,
    sender_name: str,
    to_email: str,
    subject: str,
    body: str,
    attach_cv: str = "auto",
    job_lang: str = "vi",
) -> EmailMessage:
    """Construct a MIME EmailMessage with optional PDF CV attachment."""
    msg = EmailMessage()
    msg["From"] = f"{sender_name} <{sender_email}>" if sender_name else sender_email
    msg["To"] = to_email
    msg["Subject"] = subject
    msg["Reply-To"] = sender_email
    msg.set_content(body, subtype="plain", charset="utf-8")

    selected_lang = attach_cv
    if attach_cv == "auto":
        selected_lang = "en" if str(job_lang).lower().startswith("en") else "vi"

    if selected_lang in ("vi", "en"):
        cv_path = CV_FILES.get(selected_lang)
        if cv_path and cv_path.is_file():
            mime_type, _ = mimetypes.guess_type(str(cv_path))
            maintype, subtype = (mime_type or "application/pdf").split("/", 1)
            with cv_path.open("rb") as fh:
                msg.add_attachment(
                    fh.read(),
                    maintype=maintype,
                    subtype=subtype,
                    filename=cv_path.name,
                )
    return msg


def _check_work_mode_skip(item: Dict[str, Any], to_addr: str, subj: str, work_mode_filter: str) -> Optional[Dict[str, Any]]:
    """Return a skip result dict when an item does not match work_mode_filter."""
    is_pt = bool(item.get("is_part_time"))
    if work_mode_filter == "part_time" and not is_pt:
        return {
            "id": item.get("id"),
            "company": item.get("company", ""),
            "to": to_addr,
            "subject": subj,
            "status": "skipped_not_part_time",
            "detail": "Bỏ qua vì không phải job Part-time",
        }
    if work_mode_filter == "full_time" and is_pt:
        return {
            "id": item.get("id"),
            "company": item.get("company", ""),
            "to": to_addr,
            "subject": subj,
            "status": "skipped_not_full_time",
            "detail": "Bỏ qua vì là job Part-time (đang lọc chỉ Full-time)",
        }
    return None


def dispatch_bulk_emails(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate and dispatch (or dry-run / test-to-self) a batch of application emails.

    Expected payload:
      {
        "sender_email": "tonyphucnguyen.work@gmail.com",
        "sender_name": "Nguyen Tran Tien Phuc",
        "app_password": "xxxx xxxx xxxx xxxx",
        "smtp_host": "smtp.gmail.com",
        "smtp_port": 587,
        "mode": "dry_run" | "test_self" | "live",
        "attach_cv": "auto" | "vi" | "en" | "none",
        "delay_sec": 1.2,
        "items": [
          {"id": "...", "company": "...", "to": "...", "subject": "...", "body": "...", "lang": "vi"}
        ]
      }
    """
    mode = str(payload.get("mode", "dry_run")).strip().lower()
    req_account_id = str(payload.get("account_id") or "").strip()
    auto_rotate = bool(payload.get("auto_rotate_on_quota", False))
    acc_obj = _get_account_by_id_or_active(req_account_id)
    saved_secret = load_local_smtp_secret()
    sender_email = str(payload.get("sender_email") or (acc_obj["email"] if acc_obj else "") or saved_secret.get("sender_email") or DEFAULT_SENDER).strip()
    sender_name = str(payload.get("sender_name") or (acc_obj["display_name"] if acc_obj else "") or "Nguyen Tran Tien Phuc").strip()
    raw_pass = str(payload.get("app_password") or "").replace(" ", "").strip()
    if not raw_pass or raw_pass == "__SAVED__":
        raw_pass = (acc_obj["app_password"] if acc_obj and acc_obj["email"].lower() == sender_email.lower() else "") or saved_secret.get("app_password", "")
    app_password = raw_pass
    smtp_host = str(payload.get("smtp_host") or (acc_obj["smtp_host"] if acc_obj else DEFAULT_SMTP_HOST)).strip()
    smtp_port = int(payload.get("smtp_port") or (acc_obj["smtp_port"] if acc_obj else DEFAULT_SMTP_PORT))
    attach_cv = str(payload.get("attach_cv") or "auto").strip().lower()
    delay_sec = max(0.0, min(10.0, float(payload.get("delay_sec", 0.6))))
    items: List[Dict[str, Any]] = payload.get("items") or []
    reuse_session = bool(payload.get("reuse_session", len(items) == 1))
    close_after = bool(payload.get("close_after", not reuse_session))
    verify_before_send = bool(payload.get("verify_before_send", True))
    fast_send = bool(payload.get("fast_send", False))
    part_time_only = bool(payload.get("part_time_only", False))
    raw_wmf = str(payload.get("work_mode_filter") or ("part_time" if part_time_only else "all")).strip().lower()
    work_mode_filter = raw_wmf if raw_wmf in ("part_time", "full_time", "all") else ("part_time" if part_time_only else "all")
    # Ironclad policy: never re-send to an email already in sent_history or duplicated in batch
    allow_resend = False
    reset_control = bool(payload.get("reset_control", False))

    if reset_control:
        with CONTROL_LOCK:
            BULK_CONTROL["paused"] = False
            BULK_CONTROL["stopped"] = False

    if not items:
        return {"ok": False, "error": "Danh sách email trống.", "results": []}

    sent_history = load_sent_history()
    results: List[Dict[str, Any]] = []
    skip_statuses = ("skipped_already_sent", "skipped_duplicate_email", "skipped_not_part_time", "skipped_not_full_time")

    if mode == "dry_run":
        batch_seen_emails = set()
        for item in items:
            to_addr = str(item.get("to") or "").strip()
            em_low = to_addr.lower()
            item_id = str(item.get("id") or "").strip()
            raw_url = email_hygiene.normalize_job_url(str(item.get("apply_url") or ""))
            subj = str(item.get("subject") or "").strip() or format_application_subject(
                str(item.get("title") or item.get("company") or "")
            )
            body = str(item.get("body") or "").strip()

            wm_skip = _check_work_mode_skip(item, to_addr, subj, work_mode_filter)
            if wm_skip is not None:
                results.append(wm_skip)
                continue

            if (
                (item_id and item_id in sent_history["sent_ids"])
                or (em_low and em_low in sent_history["sent_emails"])
                or (raw_url and raw_url in sent_history["sent_urls"])
            ):
                results.append(
                    {
                        "id": item.get("id"),
                        "company": item.get("company", ""),
                        "to": to_addr,
                        "subject": subj,
                        "status": "skipped_already_sent",
                        "detail": "Đã gửi email này trước đó (đồng bộ toàn hệ thống) — nguyên tắc KHÔNG gửi trùng",
                    }
                )
                continue

            if em_low and em_low in batch_seen_emails:
                results.append(
                    {
                        "id": item.get("id"),
                        "company": item.get("company", ""),
                        "to": to_addr,
                        "subject": subj,
                        "status": "skipped_duplicate_email",
                        "detail": "Email trùng lặp trong đợt gửi — tự động bỏ qua",
                    }
                )
                continue

            if em_low:
                batch_seen_emails.add(em_low)

            valid = bool(to_addr and "@" in to_addr and subj and body)
            if valid and verify_before_send:
                v = verify_recipient_mailbox(to_addr)
                if v["status"] in ("INVALID_550", "NO_MX", "INVALID_SYNTAX", "BLOCKLISTED_BOUNCED", "TRAP_EMAIL"):
                    results.append(
                        {
                            "id": item.get("id"),
                            "company": item.get("company", ""),
                            "to": to_addr,
                            "subject": subj,
                            "status": "blocked_invalid_email",
                            "detail": f"Chặn gửi vì không tồn tại/blocklist ({v['status']}): {v['detail']}",
                        }
                    )
                    continue
                detail_msg = f"Hợp lệ & {v['status']} ({v['mx']})"
            else:
                detail_msg = "Kiểm tra hợp lệ (chưa gửi thật)" if valid else "Thiếu email/tiêu đề/nội dung"
            results.append(
                {
                    "id": item.get("id"),
                    "company": item.get("company", ""),
                    "to": to_addr,
                    "subject": subj,
                    "status": "validated_dry_run" if valid else "skipped_invalid",
                    "detail": detail_msg,
                }
            )
        return {
            "ok": True,
            "mode": mode,
            "sent_count": sum(1 for r in results if r["status"] == "validated_dry_run"),
            "skipped_count": sum(1 for r in results if r["status"] in skip_statuses),
            "failed_count": sum(1 for r in results if r["status"] not in ("validated_dry_run", *skip_statuses)),
            "results": results,
        }

    if not sender_email or "@" not in sender_email:
        return {"ok": False, "error": "Email người gửi không hợp lệ.", "results": []}
    if not app_password:
        return {
            "ok": False,
            "error": "Thiếu Gmail App Password (16 ký tự). Tạo tại Google Account > Security > App Passwords.",
            "results": [],
        }

    if mode == "live" and not allow_resend:
        pending_check = []
        pre_seen_emails = set()
        for it in items:
            iid = str(it.get("id") or "").strip()
            iem = str(it.get("to") or "").strip().lower()
            iurl = email_hygiene.normalize_job_url(str(it.get("apply_url") or ""))
            isubj = str(it.get("subject") or "").strip() or format_application_subject(
                str(it.get("title") or it.get("company") or "")
            )
            wm_skip = _check_work_mode_skip(it, iem, isubj, work_mode_filter)
            if wm_skip is not None:
                results.append(wm_skip)
                continue
            if (
                (iid and iid in sent_history["sent_ids"])
                or (iem and iem in sent_history["sent_emails"])
                or (iurl and iurl in sent_history["sent_urls"])
            ):
                results.append(
                    {
                        "id": it.get("id"),
                        "company": it.get("company", ""),
                        "to": iem,
                        "subject": isubj,
                        "status": "skipped_already_sent",
                        "detail": "Đã gửi email này trước đó (đồng bộ toàn hệ thống) — nguyên tắc KHÔNG gửi trùng",
                    }
                )
            elif iem and iem in pre_seen_emails:
                results.append(
                    {
                        "id": it.get("id"),
                        "company": it.get("company", ""),
                        "to": iem,
                        "subject": isubj,
                        "status": "skipped_duplicate_email",
                        "detail": "Email trùng lặp trong đợt gửi — tự động bỏ qua",
                    }
                )
            else:
                if iem:
                    pre_seen_emails.add(iem)
                pending_check.append(it)
        if not pending_check:
            return {
                "ok": True,
                "mode": mode,
                "sent_count": 0,
                "skipped_count": sum(1 for r in results if r["status"] in skip_statuses),
                "failed_count": 0,
                "results": results,
            }
        items = pending_check

    try:
        server = _get_or_open_smtp(smtp_host, smtp_port, sender_email, app_password)
    except Exception as exc:
        return {
            "ok": False,
            "error": f"Kết nối/Đăng nhập SMTP thất bại: {exc}",
            "results": [],
        }

    batch_seen_emails = set()
    try:
        for idx, item in enumerate(items):
            while True:
                with CONTROL_LOCK:
                    stopped = BULK_CONTROL["stopped"]
                    paused = BULK_CONTROL["paused"]
                if stopped:
                    close_pooled_smtp()
                    return {
                        "ok": True,
                        "mode": mode,
                        "stopped": True,
                        "sent_count": sum(1 for r in results if r["status"] == "sent"),
                        "skipped_count": sum(1 for r in results if r["status"] in skip_statuses),
                        "failed_count": sum(1 for r in results if r["status"] not in ("sent", *skip_statuses)),
                        "results": results,
                    }
                if not paused:
                    break
                time.sleep(0.15)

            raw_to = str(item.get("to") or "").strip()
            item_id = str(item.get("id") or "").strip()
            raw_url = email_hygiene.normalize_job_url(str(item.get("apply_url") or ""))
            target_to = sender_email if mode == "test_self" else raw_to
            target_low = target_to.lower()
            subj = str(item.get("subject") or "").strip() or format_application_subject(
                str(item.get("title") or item.get("company") or "")
            )
            if mode == "test_self":
                subj = f"[TEST-SELF -> {raw_to}] {subj}"
            body = str(item.get("body") or "").strip()
            job_lang = str(item.get("lang") or "vi")

            wm_skip = _check_work_mode_skip(item, target_to, subj, work_mode_filter)
            if wm_skip is not None:
                results.append(wm_skip)
                continue

            if mode == "live":
                latest_hist = load_sent_history()
                already_by_id = bool(item_id and (item_id in sent_history["sent_ids"] or item_id in latest_hist["sent_ids"]))
                already_by_email = bool(target_low and (target_low in sent_history["sent_emails"] or target_low in latest_hist["sent_emails"]))
                already_by_url = bool(raw_url and (raw_url in sent_history["sent_urls"] or raw_url in latest_hist["sent_urls"]))
                if already_by_id or already_by_email or already_by_url:
                    results.append(
                        {
                            "id": item.get("id"),
                            "company": item.get("company", ""),
                            "to": target_to,
                            "subject": subj,
                            "status": "skipped_already_sent",
                            "detail": "Đã gửi email này trước đó (đồng bộ toàn hệ thống) — nguyên tắc KHÔNG gửi trùng",
                        }
                    )
                    continue
                if target_low and target_low in batch_seen_emails:
                    results.append(
                        {
                            "id": item.get("id"),
                            "company": item.get("company", ""),
                            "to": target_to,
                            "subject": subj,
                            "status": "skipped_duplicate_email",
                            "detail": "Email trùng lặp trong đợt gửi — tự động bỏ qua",
                        }
                    )
                    continue

            if not target_to or "@" not in target_to or not subj or not body:
                results.append(
                    {
                        "id": item.get("id"),
                        "company": item.get("company", ""),
                        "to": target_to,
                        "subject": subj,
                        "status": "skipped_invalid",
                        "detail": "Thiếu email nhận hoặc nội dung",
                    }
                )
                continue

            if mode == "live" and verify_before_send:
                hyg = email_hygiene.validate_email_for_send(target_to, check_mx=True)
                if not hyg["ok"]:
                    results.append(
                        {
                            "id": item.get("id"),
                            "company": item.get("company", ""),
                            "to": target_to,
                            "subject": subj,
                            "status": "blocked_invalid_email",
                            "detail": f"Đã chặn gửi để tránh bounce ({hyg['status']}): {hyg['detail']}",
                        }
                    )
                    continue

            if mode == "live" and target_low:
                batch_seen_emails.add(target_low)

            try:
                msg = build_email_message(
                    sender_email=sender_email,
                    sender_name=sender_name,
                    to_email=target_to,
                    subject=subj,
                    body=body,
                    attach_cv=attach_cv,
                    job_lang=job_lang,
                )
                try:
                    server.send_message(msg)
                except smtplib.SMTPServerDisconnected:
                    server = _get_or_open_smtp(smtp_host, smtp_port, sender_email, app_password, force_new=True)
                    server.send_message(msg)
                if mode == "live":
                    record_sent_email(item_id, target_to, str(item.get("company") or ""), subj, apply_url=raw_url)
                    record_account_sent(sender_email)
                    if item_id:
                        sent_history["sent_ids"][item_id] = {"email": target_to.lower(), "url": raw_url}
                    if target_to:
                        sent_history["sent_emails"][target_to.lower()] = {"id": item_id, "url": raw_url}
                    if raw_url:
                        sent_history["sent_urls"][raw_url] = {"id": item_id, "email": target_to.lower()}
                results.append(
                    {
                        "id": item.get("id"),
                        "company": item.get("company", ""),
                        "to": target_to,
                        "subject": subj,
                        "sender": sender_email,
                        "status": "sent",
                        "detail": f"Đã gửi từ {sender_email} kèm CV",
                    }
                )
            except Exception as send_exc:
                err_str = str(send_exc)
                err_low = err_str.lower()
                is_quota = any(k in err_low for k in ("5.4.5", "daily user sending quota", "sending limit", "exceeded", "421 ", "454 ", "try again later"))
                if is_quota:
                    mark_account_quota_exhausted(sender_email, err_str[:120])
                    if auto_rotate:
                        rot = switch_active_account(next_available=True)
                        if rot.get("ok"):
                            new_acc = _get_account_by_id_or_active(rot["active_account_id"])
                            if new_acc and new_acc.get("app_password"):
                                sender_email = new_acc["email"]
                                sender_name = new_acc.get("display_name") or sender_name
                                app_password = new_acc["app_password"]
                                smtp_host = new_acc.get("smtp_host") or DEFAULT_SMTP_HOST
                                smtp_port = int(new_acc.get("smtp_port") or DEFAULT_SMTP_PORT)
                                server = _get_or_open_smtp(smtp_host, smtp_port, sender_email, app_password, force_new=True)
                                msg2 = build_email_message(
                                    sender_email=sender_email,
                                    sender_name=sender_name,
                                    to_email=target_to,
                                    subject=subj,
                                    body=body,
                                    attach_cv=attach_cv,
                                    job_lang=job_lang,
                                )
                                server.send_message(msg2)
                                if mode == "live":
                                    record_sent_email(item_id, target_to, str(item.get("company") or ""), subj, apply_url=raw_url)
                                    record_account_sent(sender_email)
                                    if item_id:
                                        sent_history["sent_ids"][item_id] = {"email": target_to.lower(), "url": raw_url}
                                    if target_to:
                                        sent_history["sent_emails"][target_to.lower()] = {"id": item_id, "url": raw_url}
                                    if raw_url:
                                        sent_history["sent_urls"][raw_url] = {"id": item_id, "email": target_to.lower()}
                                results.append(
                                    {
                                        "id": item.get("id"),
                                        "company": item.get("company", ""),
                                        "to": target_to,
                                        "subject": subj,
                                        "sender": sender_email,
                                        "switched_account": sender_email,
                                        "status": "sent",
                                        "detail": f"Đã tự động chuyển sang {sender_email} & gửi kèm CV",
                                    }
                                )
                                continue

                    close_pooled_smtp()
                    pub_accounts = get_public_accounts_state()
                    results.append(
                        {
                            "id": item.get("id"),
                            "company": item.get("company", ""),
                            "to": target_to,
                            "subject": subj,
                            "status": "quota_exceeded",
                            "quota_exceeded": True,
                            "detail": f"Tài khoản {sender_email} đã chạm giới hạn gửi Gmail ({err_str[:100]}). Chọn Gmail khác để gửi tiếp ngay!",
                        }
                    )
                    return {
                        "ok": True,
                        "mode": mode,
                        "quota_exceeded": True,
                        "exhausted_email": sender_email,
                        "accounts": pub_accounts,
                        "sent_count": sum(1 for r in results if r["status"] == "sent"),
                        "skipped_count": sum(1 for r in results if r["status"] in skip_statuses),
                        "failed_count": sum(1 for r in results if r["status"] not in ("sent", *skip_statuses)),
                        "results": results,
                    }

                results.append(
                    {
                        "id": item.get("id"),
                        "company": item.get("company", ""),
                        "to": target_to,
                        "subject": subj,
                        "status": "failed",
                        "quota_exceeded": False,
                        "detail": err_str,
                    }
                )

            if idx < len(items) - 1 and delay_sec > 0:
                time.sleep(delay_sec)
    finally:
        if close_after or not reuse_session:
            close_pooled_smtp()

    return {
        "ok": True,
        "mode": mode,
        "sent_count": sum(1 for r in results if r["status"] == "sent"),
        "skipped_count": sum(1 for r in results if r["status"] in skip_statuses),
        "failed_count": sum(1 for r in results if r["status"] not in ("sent", *skip_statuses)),
        "results": results,
    }


def load_vieclamtot_payload() -> Dict[str, Any]:
    """Load persisted Vieclamtot dataset along with freshest system-wide sent & Zalo histories."""
    hist = load_sent_history()
    zalo_hist = zalo_sender.load_zalo_sent_history()
    rev_store = vieclamtot_crawler.load_revealed_phones()
    payload: Dict[str, Any] = {
        "ok": True,
        "generated_at": "",
        "scope": "hcmc_and_remote",
        "stats": {
            "total": 0,
            "raw_scanned": 0,
            "pages_done": 0,
            "elapsed_sec": 0,
            "counts": {"email": 0, "zalo_phone": 0, "no_contact": 0},
            "unique_emails": 0,
            "by_category": {},
            "by_job_type": {},
        },
        "jobs": [],
    }
    if VIECLAMTOT_DATA_FILE.is_file():
        try:
            raw = json.loads(VIECLAMTOT_DATA_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                payload.update(raw)
                payload["ok"] = True
        except Exception:
            pass
    payload["sent_ids"] = list(hist["sent_ids"].keys())
    payload["sent_emails"] = list(hist["sent_emails"].keys())
    payload["sent_urls"] = list(hist["sent_urls"].keys())
    payload["zalo_sent_count"] = len(zalo_hist["sent_phones"])
    payload["zalo_sent_phones"] = list(zalo_hist["sent_phones"].keys())
    payload["zalo_sent_ids"] = list(zalo_hist["sent_ids"].keys())
    payload["revealed_phones_count"] = len(rev_store.get("by_id") or {})
    payload["zalo_env"] = zalo_sender.detect_zalo_pc_env()
    return payload


def _get_vieclamtot_count() -> int:
    if not VIECLAMTOT_DATA_FILE.is_file():
        return 0
    try:
        raw = json.loads(VIECLAMTOT_DATA_FILE.read_text(encoding="utf-8"))
        return int((raw.get("stats") or {}).get("total") or len(raw.get("jobs") or []))
    except Exception:
        return 0


def start_vieclamtot_crawl_bg(scope: str = "hcmc_and_remote") -> Dict[str, Any]:
    """Launch Vieclamtot full crawl in a background thread and track live progress."""
    norm_scope = "all_vn" if scope == "all_vn" else "hcmc_and_remote"
    with VLT_CRAWL_LOCK:
        if VLT_CRAWL_STATE.get("running"):
            return {"ok": True, "already_running": True, "state": dict(VLT_CRAWL_STATE)}
        VLT_STOP_EVENT.clear()
        VLT_CRAWL_STATE.update({
            "running": True,
            "scope": norm_scope,
            "phase": "Đang khởi chạy quét song song Việc Làm Tốt + 13 nền tảng VN...",
            "pages_done": 0,
            "pages_total": 0,
            "tasks_done": 0,
            "tasks_total": 0,
            "raw_scanned": 0,
            "matched": 0,
            "counts": {"email": 0, "zalo_phone": 0, "no_contact": 0},
            "platforms_status": {},
            "elapsed_sec": 0.0,
            "error": "",
            "last_result": None,
        })

    def _worker() -> None:
        try:
            import vieclamtot_crawler

            def _on_progress(snap: Dict[str, Any]) -> None:
                with VLT_CRAWL_LOCK:
                    VLT_CRAWL_STATE.update(snap)

            res = vieclamtot_crawler.crawl_vieclamtot_full(
                scope=norm_scope,
                progress_cb=_on_progress,
                stop_event=VLT_STOP_EVENT,
            )
            with VLT_CRAWL_LOCK:
                VLT_CRAWL_STATE.update({
                    "running": False,
                    "phase": "Đã dừng quét theo yêu cầu" if res.get("stopped") else f"Hoàn tất quét {res.get('platforms_total', 14)} nền tảng VN!",
                    "matched": int(res.get("total") or 0),
                    "counts": res.get("counts") or {"email": 0, "zalo_phone": 0, "no_contact": 0},
                    "platforms_status": res.get("platforms_status") or VLT_CRAWL_STATE.get("platforms_status") or {},
                    "elapsed_sec": float(res.get("elapsed_sec") or 0.0),
                    "last_result": res,
                    "error": "",
                })
        except Exception as exc:
            with VLT_CRAWL_LOCK:
                VLT_CRAWL_STATE.update({
                    "running": False,
                    "phase": f"Lỗi quét: {exc}",
                    "error": str(exc),
                })

    threading.Thread(target=_worker, daemon=True).start()
    with VLT_CRAWL_LOCK:
        return {"ok": True, "started": True, "scope": norm_scope, "state": dict(VLT_CRAWL_STATE)}


def _get_youth_opps_count() -> int:
    if not YOUTH_OPPS_DATA_FILE.is_file():
        return 0
    try:
        raw = json.loads(YOUTH_OPPS_DATA_FILE.read_text(encoding="utf-8"))
        return int(raw.get("total") or len(raw.get("opportunities") or []))
    except Exception:
        return 0


def load_youth_opps_payload() -> Dict[str, Any]:
    """Load cached youth opportunities dataset plus persisted student tracker map."""
    payload: Dict[str, Any] = {
        "ok": True,
        "generated_at": "",
        "total": 0,
        "stats": {"total": 0, "by_type": {}, "by_funding": {}, "by_region": {}, "by_source": {}},
        "opportunities": [],
    }
    if YOUTH_OPPS_DATA_FILE.is_file():
        try:
            raw = json.loads(YOUTH_OPPS_DATA_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                payload.update(raw)
                payload["ok"] = True
        except Exception:
            pass
    payload["tracker"] = youth_opportunities_crawler.load_youth_tracker()
    return payload


def start_youth_crawl_bg() -> Dict[str, Any]:
    """Launch student scholarships & youth opportunities crawl in a background thread."""
    with YOUTH_CRAWL_LOCK:
        if YOUTH_CRAWL_STATE.get("running"):
            return {"ok": True, "already_running": True, "state": dict(YOUTH_CRAWL_STATE)}
        YOUTH_STOP_EVENT.clear()
        YOUTH_CRAWL_STATE.update({
            "running": True,
            "phase": "Đang khởi chạy quét 17 nguồn Học Bổng, Trao Đổi & Hội Nghị Thanh Niên...",
            "tasks_done": 0,
            "tasks_total": 0,
            "raw_scanned": 0,
            "matched": 0,
            "sources_status": {},
            "elapsed_sec": 0.0,
            "error": "",
            "last_result": None,
        })

    def _worker() -> None:
        try:
            def _on_progress(snap: Dict[str, Any]) -> None:
                with YOUTH_CRAWL_LOCK:
                    YOUTH_CRAWL_STATE.update(snap)

            res = youth_opportunities_crawler.crawl_youth_opportunities(
                progress_cb=_on_progress,
                stop_event=YOUTH_STOP_EVENT,
            )
            with YOUTH_CRAWL_LOCK:
                YOUTH_CRAWL_STATE.update({
                    "running": False,
                    "phase": "Đã dừng quét" if res.get("stopped") else f"Hoàn tất quét {res.get('total', 0)} cơ hội học bổng & thanh niên!",
                    "matched": int(res.get("total") or 0),
                    "elapsed_sec": float(res.get("elapsed_sec") or 0.0),
                    "sources_status": res.get("sources_status") or YOUTH_CRAWL_STATE.get("sources_status") or {},
                    "last_result": {k: res.get(k) for k in ("generated_at", "total", "stats", "elapsed_sec")},
                    "error": "",
                })
        except Exception as exc:
            with YOUTH_CRAWL_LOCK:
                YOUTH_CRAWL_STATE.update({
                    "running": False,
                    "phase": f"Lỗi quét: {exc}",
                    "error": str(exc),
                })

    threading.Thread(target=_worker, daemon=True).start()
    with YOUTH_CRAWL_LOCK:
        return {"ok": True, "started": True, "state": dict(YOUTH_CRAWL_STATE)}


class JobHubRequestHandler(SimpleHTTPRequestHandler):
    """Serves static UI files from ROOT_DIR + JSON APIs for health & bulk SMTP."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT_DIR), **kwargs)

    def end_headers(self) -> None:
        clean_path = (self.path or "").split("?")[0].lower()
        if clean_path in ("", "/") or clean_path.endswith((".html", ".css", ".js")) or clean_path.startswith("/api/"):
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
            self.send_header("Pragma", "no-cache")
            self.send_header("Expires", "0")
        super().end_headers()

    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, status_code: int, data: Dict[str, Any]) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(raw)

    def _read_json_body(self, max_bytes: int = 2 * 1024 * 1024) -> Dict[str, Any]:
        content_len = int(self.headers.get("Content-Length", "0"))
        if content_len <= 0:
            return {}
        if content_len > max_bytes:
            raise ValueError("Payload size exceeds limit.")
        raw = self.rfile.read(content_len).decode("utf-8")
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    def do_GET(self) -> None:
        clean_path = self.path.split("?")[0]
        if clean_path == "/api/health":
            saved = load_local_smtp_secret()
            hist = load_sent_history()
            zalo_hist = zalo_sender.load_zalo_sent_history()
            rev_store = vieclamtot_crawler.load_revealed_phones()
            bl = email_hygiene.get_blocklist()
            src_cnt = 0
            if SOURCES_CATALOG_FILE.is_file():
                try:
                    src_cnt = int(json.loads(SOURCES_CATALOG_FILE.read_text(encoding="utf-8")).get("total") or 0)
                except Exception:
                    pass
            self._send_json(
                200,
                {
                    "ok": True,
                    "service": "Phuc Nguyen Semi-Auto Bulk Mailer",
                    "root": str(ROOT_DIR),
                    "cv_assets": check_cv_assets(),
                    "default_sender": saved.get("sender_email") or DEFAULT_SENDER,
                    "has_saved_app_password": bool(saved.get("app_password")),
                    "accounts": get_public_accounts_state(),
                    "blocklist_count": len(bl.get("emails") or {}),
                    "sources_count": src_cnt,
                    "external_repos": external_sources_bridge.get_external_repos_status(),
                    "vieclamtot_count": _get_vieclamtot_count(),
                    "youth_opps_count": _get_youth_opps_count(),
                    "sent_history_count": len(hist["sent_emails"]),
                    "sent_ids": list(hist["sent_ids"].keys()),
                    "sent_emails": list(hist["sent_emails"].keys()),
                    "sent_urls": list(hist["sent_urls"].keys()),
                    "zalo_sent_count": len(zalo_hist["sent_phones"]),
                    "zalo_sent_phones": list(zalo_hist["sent_phones"].keys()),
                    "zalo_sent_ids": list(zalo_hist["sent_ids"].keys()),
                    "revealed_phones_count": len(rev_store.get("by_id") or {}),
                    "zalo_env": zalo_sender.detect_zalo_pc_env(),
                    "gmail_sync": load_cached_gmail_sync_summary(),
                },
            )
            return
        if clean_path == "/api/vieclamtot/data":
            self._send_json(200, load_vieclamtot_payload())
            return
        if clean_path == "/api/vieclamtot/revealed-phones":
            self._send_json(200, {"ok": True, **vieclamtot_crawler.load_revealed_phones()})
            return
        if clean_path == "/api/zalo/status":
            self._send_json(200, zalo_sender.get_zalo_status_payload())
            return
        if clean_path == "/api/vieclamtot/crawl-status":
            with VLT_CRAWL_LOCK:
                snap = dict(VLT_CRAWL_STATE)
            self._send_json(200, {"ok": True, **snap})
            return
        if clean_path == "/api/youth/data":
            self._send_json(200, load_youth_opps_payload())
            return
        if clean_path == "/api/youth/crawl-status":
            with YOUTH_CRAWL_LOCK:
                snap = dict(YOUTH_CRAWL_STATE)
            self._send_json(200, {"ok": True, **snap})
            return
        if clean_path == "/api/external-repos/status":
            self._send_json(200, {"ok": True, **external_sources_bridge.get_external_repos_status()})
            return
        if clean_path == "/api/accounts":
            self._send_json(200, {"ok": True, **get_public_accounts_state()})
            return
        if clean_path == "/api/blocklist":
            bl = email_hygiene.get_blocklist()
            self._send_json(200, {"ok": True, "total": len(bl.get("emails") or {}), **bl})
            return
        if clean_path == "/api/gmail-status":
            cached = load_cached_gmail_sync()
            hist = load_sent_history()
            payload_out = build_gmail_analytics_payload(cached, hist)
            self._send_json(200, payload_out)
            return
        super().do_GET()

    def do_POST(self) -> None:
        clean_path = self.path.split("?")[0]
        if clean_path == "/api/accounts/add":
            try:
                content_len = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(content_len).decode("utf-8")) if content_len > 0 else {}
                res = add_or_update_account(payload)
                self._send_json(200 if res.get("ok") else 400, res)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Account error: {exc}"})
            return
        if clean_path == "/api/accounts/switch":
            try:
                content_len = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(content_len).decode("utf-8")) if content_len > 0 else {}
                res = switch_active_account(
                    account_id=str(payload.get("account_id") or ""),
                    next_available=bool(payload.get("next_available", False)),
                )
                self._send_json(200 if res.get("ok") else 400, res)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Switch account error: {exc}"})
            return
        if clean_path == "/api/accounts/delete":
            try:
                content_len = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(content_len).decode("utf-8")) if content_len > 0 else {}
                res = delete_account(str(payload.get("account_id") or ""))
                self._send_json(200 if res.get("ok") else 400, res)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Delete account error: {exc}"})
            return
        if clean_path == "/api/accounts/test":
            try:
                content_len = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(content_len).decode("utf-8")) if content_len > 0 else {}
                acc = _get_account_by_id_or_active(str(payload.get("account_id") or ""))
                if not acc or not acc.get("app_password"):
                    self._send_json(400, {"ok": False, "error": "Tài khoản chưa có App Password."})
                    return
                ok_t, msg_t = test_account_smtp(acc["email"], acc["app_password"], acc["smtp_host"], acc["smtp_port"])
                self._send_json(200 if ok_t else 400, {"ok": ok_t, "message": msg_t, "email": acc["email"]})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Test account error: {exc}"})
            return
        if clean_path == "/api/accounts/reset-quota":
            try:
                content_len = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(content_len).decode("utf-8")) if content_len > 0 else {}
                res = reset_account_quota(str(payload.get("account_id") or ""))
                self._send_json(200 if res.get("ok") else 400, res)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Reset quota error: {exc}"})
            return
        if clean_path == "/api/blocklist":
            try:
                content_len = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(content_len).decode("utf-8")) if content_len > 0 else {}
                act = str(payload.get("action") or "add").strip().lower()
                em = str(payload.get("email") or "").strip()
                if act == "remove":
                    email_hygiene.remove_from_blocklist(em)
                else:
                    email_hygiene.add_to_blocklist(em, str(payload.get("reason") or "Chặn thủ công"))
                bl = email_hygiene.get_blocklist()
                self._send_json(200, {"ok": True, "total": len(bl.get("emails") or {}), **bl})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Blocklist error: {exc}"})
            return
        if clean_path == "/api/translate-vi":
            try:
                content_len = int(self.headers.get("Content-Length", "0"))
                if content_len <= 0 or content_len > 2 * 1024 * 1024:
                    self._send_json(400, {"ok": False, "error": "Payload size invalid."})
                    return
                payload = json.loads(self.rfile.read(content_len).decode("utf-8"))
                texts = payload.get("texts")
                if texts is None and "text" in payload:
                    texts = [payload.get("text")]
                if not isinstance(texts, list):
                    self._send_json(400, {"ok": False, "error": "Expected 'texts' array."})
                    return
                batch = [str(t or "") for t in texts[:50]]
                with ThreadPoolExecutor(max_workers=6) as ex:
                    translated = list(ex.map(translate_text_to_vi, batch))
                self._send_json(200, {"ok": True, "translations": translated})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Translate error: {exc}"})
            return
        if clean_path == "/api/gmail-sync":
            try:
                content_len = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(content_len).decode("utf-8")) if content_len > 0 else {}
                result = sync_gmail_inbox_and_sent(payload)
                if result.get("ok"):
                    result = build_gmail_analytics_payload(result, load_sent_history())
                self._send_json(200 if result.get("ok") else 400, result)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Gmail sync error: {exc}"})
            return
        if clean_path == "/api/download-eml":
            try:
                content_len = int(self.headers.get("Content-Length", "0"))
                if content_len <= 0 or content_len > 2 * 1024 * 1024:
                    self._send_json(400, {"ok": False, "error": "Payload size invalid."})
                    return
                payload = json.loads(self.rfile.read(content_len).decode("utf-8"))
                sender_email = str(payload.get("sender_email") or DEFAULT_SENDER).strip()
                sender_name = str(payload.get("sender_name") or "Nguyen Tran Tien Phuc").strip()
                to_email = str(payload.get("to") or "").strip()
                subject = str(payload.get("subject") or "Job Application").strip()
                body = str(payload.get("body") or "").strip()
                attach_cv = str(payload.get("attach_cv") or "auto").strip().lower()
                job_lang = str(payload.get("lang") or "vi").strip()
                msg = build_email_message(
                    sender_email=sender_email,
                    sender_name=sender_name,
                    to_email=to_email,
                    subject=subject,
                    body=body,
                    attach_cv=attach_cv,
                    job_lang=job_lang,
                )
                msg["X-Unsent"] = "1"
                raw_eml = msg.as_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "message/rfc822")
                self.send_header("Content-Disposition", 'attachment; filename="application_draft.eml"')
                self.send_header("Content-Length", str(len(raw_eml)))
                self._send_cors_headers()
                self.end_headers()
                self.wfile.write(raw_eml)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Server error: {exc}"})
            return

        if clean_path == "/api/crawl-worldwide":
            try:
                content_len = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(content_len).decode("utf-8")) if content_len > 0 else {}
                target_total = int(payload.get("target_total") or 7500)
                import worldwide_crawler
                result = worldwide_crawler.crawl_and_merge_worldwide(target_total=target_total)
                self._send_json(200, result)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Crawl error: {exc}"})
            return

        if clean_path == "/api/external-repos/sync":
            try:
                res = external_sources_bridge.sync_external_repos()
                self._send_json(200, res)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"External repos sync error: {exc}"})
            return

        if clean_path == "/api/vieclamtot/save-phone":
            try:
                payload = self._read_json_body()
                res = vieclamtot_crawler.save_revealed_phone(
                    phone=str(payload.get("phone") or ""),
                    job_id=str(payload.get("job_id") or payload.get("id") or ""),
                    list_id=str(payload.get("list_id") or ""),
                    apply_url=str(payload.get("apply_url") or ""),
                    source=str(payload.get("source") or "manual"),
                    title=str(payload.get("title") or ""),
                )
                self._send_json(200 if res.get("ok") else 400, res)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Save phone error: {exc}"})
            return

        if clean_path == "/api/vieclamtot/save-phones-batch":
            try:
                payload = self._read_json_body(max_bytes=5 * 1024 * 1024)
                res = vieclamtot_crawler.save_revealed_phones_batch(payload.get("entries") or [])
                self._send_json(200 if res.get("ok") else 400, res)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Batch save phone error: {exc}"})
            return

        if clean_path == "/api/zalo/send-one":
            try:
                payload = self._read_json_body()
                res = zalo_sender.send_one_assisted(payload)
                self._send_json(200 if res.get("ok") else 400, res)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Zalo send error: {exc}"})
            return

        if clean_path == "/api/zalo/mark-sent":
            try:
                payload = self._read_json_body()
                res = zalo_sender.mark_zalo_sent_manual(payload)
                self._send_json(200 if res.get("ok") else 400, res)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Zalo mark-sent error: {exc}"})
            return

        if clean_path == "/api/zalo/bulk-start":
            try:
                payload = self._read_json_body(max_bytes=5 * 1024 * 1024)
                res = zalo_sender.start_zalo_bulk_bg(payload)
                self._send_json(200 if res.get("ok") else 400, res)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Zalo bulk-start error: {exc}"})
            return

        if clean_path == "/api/zalo/control":
            try:
                payload = self._read_json_body()
                res = zalo_sender.control_zalo_bulk(str(payload.get("action") or ""))
                self._send_json(200, res)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Zalo control error: {exc}"})
            return

        if clean_path == "/api/vieclamtot/crawl":
            try:
                content_len = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(content_len).decode("utf-8")) if content_len > 0 else {}
                action = str(payload.get("action") or "start").strip().lower()
                if action == "stop":
                    VLT_STOP_EVENT.set()
                    self._send_json(200, {"ok": True, "stopping": True})
                    return
                scope = str(payload.get("scope") or "hcmc_and_remote").strip()
                res = start_vieclamtot_crawl_bg(scope=scope)
                self._send_json(200, res)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Vieclamtot crawl error: {exc}"})
            return

        if clean_path == "/api/youth/crawl":
            try:
                payload = self._read_json_body()
                action = str(payload.get("action") or "start").strip().lower()
                if action == "stop":
                    YOUTH_STOP_EVENT.set()
                    self._send_json(200, {"ok": True, "stopping": True})
                    return
                res = start_youth_crawl_bg()
                self._send_json(200, res)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Youth crawl error: {exc}"})
            return

        if clean_path == "/api/youth/track":
            try:
                payload = self._read_json_body()
                res = youth_opportunities_crawler.update_youth_tracker(
                    opp_id=str(payload.get("id") or ""),
                    status=str(payload.get("status") or ""),
                    note=str(payload.get("note") or ""),
                )
                self._send_json(200 if res.get("ok") else 400, res)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Youth tracker error: {exc}"})
            return

        if clean_path == "/api/verify-emails":
            try:
                content_len = int(self.headers.get("Content-Length", "0"))
                if content_len <= 0 or content_len > 2 * 1024 * 1024:
                    self._send_json(400, {"ok": False, "error": "Payload size invalid."})
                    return
                payload = json.loads(self.rfile.read(content_len).decode("utf-8"))
                raw_emails = payload.get("emails") or []
                force = bool(payload.get("force", False))
                unique_list: List[str] = []
                seen = set()
                for e in raw_emails:
                    s = str(e or "").strip()
                    if s and s.lower() not in seen:
                        seen.add(s.lower())
                        unique_list.append(s)
                with ThreadPoolExecutor(max_workers=12) as ex:
                    results = list(ex.map(lambda em: verify_recipient_mailbox(em, force_refresh=force), unique_list))
                self._send_json(200, {
                    "ok": True,
                    "total": len(results),
                    "verified_count": sum(1 for r in results if r["status"] == "VERIFIED_250"),
                    "ok_count": sum(1 for r in results if r["ok"]),
                    "results": results,
                })
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Server error: {exc}"})
            return

        if clean_path == "/api/bulk-control":
            try:
                content_len = int(self.headers.get("Content-Length", "0"))
                payload = json.loads(self.rfile.read(content_len).decode("utf-8")) if content_len > 0 else {}
                action = str(payload.get("action") or "").strip().lower()
                with CONTROL_LOCK:
                    if action == "pause":
                        BULK_CONTROL["paused"] = True
                    elif action == "resume":
                        BULK_CONTROL["paused"] = False
                    elif action == "stop":
                        BULK_CONTROL["paused"] = False
                        BULK_CONTROL["stopped"] = True
                    elif action == "reset":
                        BULK_CONTROL["paused"] = False
                        BULK_CONTROL["stopped"] = False
                    elif action == "clear_sent_history":
                        clear_sent_history()
                    state = dict(BULK_CONTROL)
                if action in ("stop", "reset", "close_smtp"):
                    close_pooled_smtp()
                self._send_json(200, {"ok": True, "action": action, "state": state})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Server error: {exc}"})
            return

        if clean_path == "/api/bulk-send":
            try:
                content_len = int(self.headers.get("Content-Length", "0"))
                if content_len <= 0 or content_len > 5 * 1024 * 1024:
                    self._send_json(400, {"ok": False, "error": "Payload size invalid."})
                    return
                raw_body = self.rfile.read(content_len).decode("utf-8")
                payload = json.loads(raw_body)
                result = dispatch_bulk_emails(payload)
                self._send_json(200 if result.get("ok") else 400, result)
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"Server error: {exc}"})
            return
        self._send_json(404, {"ok": False, "error": "Endpoint not found."})

    def log_message(self, format: str, *args) -> None:
        # Keep console output clean and readable
        print(f"[BulkMailer] {self.address_string()} - {format % args}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Semi-Auto Job Hub Local Server & Bulk Mailer")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8787, help="Bind port (default 8787)")
    parser.add_argument("--open-browser", action="store_true", help="Open web UI automatically after startup")
    args = parser.parse_args()

    os.chdir(ROOT_DIR)
    server = ThreadingHTTPServer((args.host, args.port), JobHubRequestHandler)
    print(f"=== Phuc Nguyen Semi-Auto Job Hub + Bulk Mailer ===")
    print(f"UI & API running at: http://{args.host}:{args.port}/")
    print(f"CV assets: {json.dumps(check_cv_assets(), ensure_ascii=False)}")
    print("Press Ctrl+C to stop.")
    if args.open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(f"http://{args.host}:{args.port}/")).start()
    threading.Thread(
        target=external_sources_bridge.get_external_repos_status,
        kwargs={"force_refresh": True},
        daemon=True,
    ).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Bulk Mailer...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
