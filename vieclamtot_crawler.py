#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dedicated Việc Làm Tốt (Chợ Tốt) Crawler for Nguyen Tran Tien Phuc.

Crawls matching jobs across Vieclamtot public listing API (gateway.chotot.com)
filtered for candidate skills and related industries, verifies HR email domains
via strict DNS MX, extracts unmasked phone/Zalo contacts, and strictly partitions
every listing into 1 of 3 mutually exclusive buckets:
  1. email       (has verified non-blocklisted HR email; bulk-apply ready)
  2. zalo_phone  (no email; has valid VN phone or zalo.me link)
  3. no_contact  (no email and no unmasked phone/Zalo; apply via portal)

Outputs:
  - data/vieclamtot_jobs.json
  - data/vieclamtot_jobs.js (window.__VIECLAMTOT_DATA__ = ...;)
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import html
import json
from pathlib import Path
import random
import re
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
import urllib.error
import urllib.parse
import urllib.request

import email_hygiene
import scraper
import vn_platforms_crawler

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
VLT_JSON_PATH = DATA_DIR / "vieclamtot_jobs.json"
VLT_JS_PATH = DATA_DIR / "vieclamtot_jobs.js"
REVEALED_PHONES_FILE = DATA_DIR / "revealed_phones.json"
_REVEALED_LOCK = threading.RLock()

CHOTOT_API_BASE = "https://gateway.chotot.com/v1/public/ad-listing"
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Origin": "https://www.vieclamtot.com",
    "Referer": "https://www.vieclamtot.com/",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
}

# Verified Vieclamtot taxonomy constants
JOB_TYPE_NAMES: Dict[int, str] = {
    2: "Bán hàng",
    6: "Chăm sóc khách hàng",
    15: "Nhân viên kinh doanh",
    18: "Công việc khác",
    28: "Telesales",
    31: "Nhân viên văn phòng",
    32: "Thu ngân",
    41: "Lễ tân",
    43: "Thư ký",
    45: "PG",
    47: "Kế toán",
    53: "Kỹ thuật viên máy tính",
    54: "Giáo viên",
    55: "Gia sư",
    56: "Thiết kế",
}

CONTRACT_TYPE_NAMES: Dict[int, str] = {
    1: "Toàn thời gian",
    2: "Bán thời gian",
    3: "Thời vụ",
    4: "Khác",
    5: "Làm tại nhà / Sản phẩm",
    6: "Làm theo ca",
    7: "Thực tập / Dự án",
}

CORE_JOB_TYPES: List[int] = [31, 43, 47, 6, 15, 28, 41, 45, 54, 55]
MIXED_JOB_TYPES: List[int] = [18, 2, 32, 53, 56]
SKIP_BLUE_COLLAR_JOB_TYPES: Set[int] = {
    3, 7, 17, 23, 24, 25, 26, 27, 29, 30, 33, 34, 35, 36, 37, 38, 39, 40,
    42, 44, 46, 48, 49, 50, 51, 52,
}

SKILL_KEYWORDS: List[str] = [
    "nhân sự", "tuyển dụng", "marketing", "content", "chứng khoán", "tài chính",
    "xuất nhập khẩu", "logistics", "thương mại điện tử", "shopee", "tiktok",
    "trợ lý", "hành chính", "nhập liệu", "excel", "data", "phân tích dữ liệu",
    "ai", "automation", "video", "editor", "sự kiện", "pg", "pb", "roadshow",
    "gia sư", "trợ giảng", "tiếng anh", "ielts", "tư vấn tuyển sinh",
    "cộng tác viên", "thực tập", "remote", "làm tại nhà", "online",
]

# Relevance & exclusion regexes tailored to Nguyen Tran Tien Phuc's profile
VLT_TITLE_HARD_EXCLUDE_RE = re.compile(
    r"(?:phụ bếp|đầu bếp|bếp chính|bếp á|bếp âu|nấu ăn|rửa chén|rửa bát|tạp vụ|"
    r"bảo vệ|giữ xe|trông xe|vệ sĩ|tài xế|lái xe|phụ xe|shipper|giao hàng|bốc xếp|"
    r"công nhân|lao động phổ thông|lđpt|thợ hàn|thợ may|công nhân may|thợ điện|"
    r"thợ mộc|thợ cơ khí|thợ tiện|thợ phay|thợ xây|thợ hồ|phu hồ|sơn nước|"
    r"sửa xe|rửa xe|chà nhám|lắp đặt máy lạnh|điện lạnh|điện nước|cân hóa chất|"
    r"nhuộm|chế biến|nướng bánh|giúp việc|vệ sinh công nghiệp|dọn nhà|buồng phòng|"
    r"kỹ thuật viên spa|massage|làm nail|cắt tóc|gội đầu|bảo mẫu|giữ trẻ|điều dưỡng|"
    r"y tá|bác sĩ|dược sĩ|karaoke|quán nhậu|bia ôm|beer club|tiếp viên|pha chế|barista|"
    r"hủ tiếu|bún bò|phở|cơm tấm|bánh mì|gà rán|"
    r"autocad|solidworks|revit|cnc|khuôn mẫu|bảo trì máy|vận hành máy)",
    re.I,
)

VLT_BODY_BLUE_COLLAR_RE = re.compile(
    r"(?:tuyển phụ bếp|tuyển đầu bếp|tuyển tạp vụ|tuyển bảo vệ|tuyển tài xế|"
    r"tuyển shipper|giao hàng xe máy|giao nước|tuyển công nhân|lao động phổ thông|"
    r"tuyển nam nữ lđpt|thợ hàn|thợ may|thợ mộc|thợ xây|phu hồ|bốc xếp hàng|"
    r"dọn dẹp vệ sinh|giúp việc nhà|phục vụ quán nhậu|phục vụ karaoke|rửa xe|chà nhám|"
    r"bảo trì điện nước|spa kỹ thuật)",
    re.I,
)

VLT_SENIOR_EXCLUDE_RE = re.compile(
    r"\b(?:giám đốc|phó giám đốc|trưởng phòng|phó phòng|quản lý nhà hàng|"
    r"quản lý cửa hàng|cửa hàng trưởng|bếp trưởng|tổ trưởng|chỉ huy trưởng|"
    r"kế toán trưởng|kiểm toán trưởng|senior|principal|director|head of|"
    r"kỹ sư phần mềm|lập trình viên senior|full[- ]?stack|backend|frontend|"
    r"devops|embedded|plc)\b",
    re.I,
)

VLT_SENIOR_OVERRIDE_RE = re.compile(
    r"\b(?:thực tập|intern|trợ lý|phụ tá|cộng tác viên|ctv)\b",
    re.I,
)

VLT_EVENT_OR_OFFICE_OVERRIDE_RE = re.compile(
    r"\b(?:sự kiện|event|banquet|check[- ]?in|hội nghị|triển lãm|secc|roadshow|"
    r"thực tập|intern|văn phòng|hành chính|trợ lý|nhân sự|tuyển dụng|"
    r"marketing|content|trợ giảng|gia sư|ai\b|automation)\b",
    re.I,
)

VLT_POSITIVE_SKILL_RE = re.compile(
    r"(?:nhân sự|tuyển dụng|hr\b|marketing|content|social|tiktok|video|editor|"
    r"sự kiện|event|pg\b|pb\b|roadshow|thực tập|intern|trợ lý|thư ký|"
    r"văn phòng|hành chính|admin|nhập liệu|excel|data|tài chính|kế toán|"
    r"chứng khoán|đầu tư|ngân hàng|xuất nhập khẩu|logistics|tmđt|thương mại điện tử|"
    r"shopee|lazada|cskh|chăm sóc khách hàng|tư vấn|kinh doanh|sales|sale\b|"
    r"chốt đơn|telesale|ctv|cộng tác viên|gia sư|trợ giảng|tiếng anh|ielts|"
    r"ai\b|automation|chatbot|web|dự án|điều phối|vận hành|lễ tân|"
    r"bán thời gian|part[- ]?time|thời vụ|online|remote|làm tại nhà)",
    re.I,
)

VLT_SALES_POSITIVE_RE = re.compile(
    r"(?:online|tmđt|thương mại điện tử|shopee|tiktok|livestream|tư vấn|"
    r"part[- ]?time|bán thời gian|thời vụ|sinh viên|showroom|thời trang|"
    r"mỹ phẩm|điện thoại|laptop|công nghệ|siêu thị|tttm|mall|chốt đơn|"
    r"sale|kinh doanh|cộng tác viên|ctv|tại nhà|sự kiện|event|activation)",
    re.I,
)

VLT_SALES_EXCLUDE_RE = re.compile(
    r"(?:chợ|tạp hóa|tạp hoá|vật liệu xây dựng|phụ tùng|cơm|phở|bún|"
    r"trà sữa|nước ép|hoa tươi|trái cây|thịt|cá|rau|bánh mì|gà rán|"
    r"quán ăn|bida|game net|nhà thuốc|dược sĩ)",
    re.I,
)

VLT_COMPUTER_HARDWARE_EXCLUDE_RE = re.compile(
    r"(?:sửa chữa máy tính|sửa laptop|bơm mực|máy in|lắp ráp pc|kéo dây mạng|"
    r"camera|sửa điện thoại|phần cứng)",
    re.I,
)

VLT_DESIGN_EXCLUDE_RE = re.compile(
    r"(?:autocad|3ds\s*max|sketchup|revit|nội thất|kiến trúc|thiết kế rập|"
    r"cắt may|khuôn mẫu|cơ khí)",
    re.I,
)

VLT_REMOTE_HINT_RE = re.compile(
    r"(?:remote|online|tại nhà|toàn quốc|wfh|work from home|làm qua mạng)",
    re.I,
)

# Rate-limiting state across threads (max 3 workers)
_RATE_LOCK = threading.Lock()
_BACKOFF_UNTIL = 0.0
_NEXT_REQ_AT = 0.0


def _polite_wait() -> None:
    """Enforce global request pacing and shared 429 backoff window across threads."""
    global _NEXT_REQ_AT
    with _RATE_LOCK:
        now = time.monotonic()
        target = max(now, _BACKOFF_UNTIL, _NEXT_REQ_AT)
        jitter = random.uniform(0.10, 0.22)
        _NEXT_REQ_AT = target + jitter
        delay = target - now
    if delay > 0:
        time.sleep(delay)


def _push_backoff(seconds: float) -> None:
    global _BACKOFF_UNTIL
    with _RATE_LOCK:
        _BACKOFF_UNTIL = max(_BACKOFF_UNTIL, time.monotonic() + seconds)


def fetch_chotot_json(
    url: str,
    stop_event: Optional[threading.Event] = None,
    timeout: int = 12,
) -> Optional[Dict[str, Any]]:
    """Fetch JSON from gateway.chotot.com politely with retry/backoff on 429 & 5xx."""
    for attempt in range(4):
        if stop_event and stop_event.is_set():
            return None
        _polite_wait()
        if stop_event and stop_event.is_set():
            return None
        try:
            req = urllib.request.Request(url, headers=DEFAULT_HEADERS)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="ignore")
                return json.loads(raw)
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 504):
                backoff = min(16.0, 2.0 * (2 ** attempt)) + random.uniform(0.2, 0.8)
                _push_backoff(backoff)
                continue
            return None
        except Exception:
            if attempt >= 2:
                return None
            _push_backoff(1.2 * (attempt + 1))
    return None


def _is_hcmc_ad(ad: Dict[str, Any]) -> bool:
    reg_id = str(ad.get("region_v2") or ad.get("region") or "")
    reg_name = str(ad.get("region_name") or "").lower()
    return reg_id == "13000" or "hồ chí minh" in reg_name or "tp.hcm" in reg_name


def _is_remote_ad(ad: Dict[str, Any]) -> bool:
    ct = int(ad.get("contract_type") or 0)
    if ct == 5:
        return True
    txt = f"{ad.get('subject', '')} {str(ad.get('body', ''))[:320]}".lower()
    return bool(VLT_REMOTE_HINT_RE.search(txt))


def _classify_vlt_domain(subject: str, body: str, jt: int) -> str:
    """Map a Vieclamtot posting to one of the candidate's industry/skill categories (never 'zalo_phone')."""
    jt_name = JOB_TYPE_NAMES.get(jt, "")
    cat = scraper.classify_live_job(subject, body, [jt_name])
    sl = subject.lower()

    if cat == "zalo_phone":
        cat = "assistant_ops"

    if jt == 47 and cat == "assistant_ops":
        return "finance"
    if jt == 45 and not any(k in sl for k in ("marketing", "content", "tuyển sinh")):
        return "event_seasonal"
    if jt in (54, 55):
        if any(k in sl for k in ("tuyển sinh", "tư vấn khóa")):
            return "admissions_sale"
        return "tutor_ta"
    if jt == 6 and cat == "assistant_ops":
        return "ecom_cs"
    if jt in (2, 15, 28) and cat == "assistant_ops":
        if any(k in sl for k in ("tuyển sinh", "khóa học", "du học")):
            return "admissions_sale"
        if any(k in sl for k in ("shopee", "lazada", "tiktok shop", "tmđt", "sàn", "cskh")):
            return "ecom_cs"
        return "business_sales"
    if jt == 56 and cat == "assistant_ops":
        return "marketing_content"
    if jt == 53 and cat == "assistant_ops":
        return "ai_vibe"
    return cat


def _extract_matched_skills(subject: str, body: str, cat: str) -> List[str]:
    """Generate 2-4 factual skill badges explaining why this posting fits Nguyen Tran Tien Phuc."""
    hay = f"{subject} {body[:600]}".lower()
    skills: List[str] = []

    checks: List[Tuple[str, str]] = [
        (r"(?:chứng khoán|tài chính|kế toán|đầu tư|ngân hàng|phân tích)", "Song ngành UEH (CK & KDQT)"),
        (r"(?:nhân sự|tuyển dụng|hr\b|c&b|hành chính|văn phòng|thư ký)", "CLB Nhân sự UEH & HuReA Hub"),
        (r"(?:excel|nhập liệu|data|dữ liệu|báo cáo|word|powerpoint|văn phòng)", "MOS Expert & Google Data Analytics"),
        (r"(?:tiếng anh|ielts|english|song ngữ|xuất nhập khẩu|quốc tế)", "IELTS 6.0 & Kinh doanh QT"),
        (r"(?:ai\b|automation|n8n|make|chatbot|video|editor|vibe|web|landing)", "AI / Automation / Video Veo 3"),
        (r"(?:sự kiện|event|pg\b|pb\b|roadshow|hội chợ|check[- ]?in|thời vụ)", "Leader Sự kiện UEH (107+ TV)"),
        (r"(?:gia sư|trợ giảng|giáo viên|toán|lý|tiếng anh|tuyển sinh)", "Gia sư Toán Lý & IELTS 6.0"),
        (r"(?:cskh|chăm sóc khách hàng|bán hàng|tmđt|shopee|tiktok|telesale|kinh doanh|sale)", "CSKH thực tế & Sales / TMĐT"),
    ]
    for pat, label in checks:
        if re.search(pat, hay) and label not in skills:
            skills.append(label)
        if len(skills) >= 4:
            break

    defaults_by_cat = {
        "hr_talent": ["CLB Nhân sự UEH & HuReA Hub", "MOS Expert"],
        "finance": ["Song ngành UEH (CK & KDQT)", "MOS Expert & Google Data Analytics"],
        "stock": ["Song ngành UEH (CK & KDQT)", "Google Data Analytics"],
        "business_sales": ["IELTS 6.0 & Kinh doanh QT", "CSKH thực tế & Sales / TMĐT"],
        "marketing_content": ["AI / Automation / Video Veo 3", "IELTS 6.0 & Kinh doanh QT"],
        "ecom_cs": ["CSKH thực tế & Sales / TMĐT", "MOS Expert & Google Data Analytics"],
        "ai_vibe": ["AI / Automation / Video Veo 3", "Google Data Analytics"],
        "tutor_ta": ["Gia sư Toán Lý & IELTS 6.0", "MOS Expert"],
        "admissions_sale": ["IELTS 6.0 & Kinh doanh QT", "Leader Sự kiện UEH (107+ TV)"],
        "event_seasonal": ["Leader Sự kiện UEH (107+ TV)", "IELTS 6.0"],
        "freelance_gig": ["AI / Automation / Video Veo 3", "MOS Expert"],
        "sales_esg": ["IELTS 6.0 & Kinh doanh QT", "Trao đổi ESG Indonesia"],
        "assistant_ops": ["MOS Expert & Google Data Analytics", "Project Management Cert"],
    }
    for d in defaults_by_cat.get(cat, ["Song ngành UEH (CK & KDQT)", "MOS Expert"]):
        if d not in skills:
            skills.append(d)
        if len(skills) >= 3:
            break
    return skills[:4]


def _compute_fit_and_dims(
    subject: str,
    body: str,
    cat: str,
    jt: int,
    ct: int,
    matched_skills: List[str],
    has_email: bool,
    has_phone: bool,
) -> Tuple[int, Dict[str, int]]:
    score = 72
    sl = subject.lower()
    hay = f"{sl} {body[:500].lower()}"

    if jt in (31, 43, 47, 6, 45, 54, 55):
        score += 6
    elif jt in (15, 28, 41, 56):
        score += 4

    if ct in (2, 3, 5, 6, 7):
        score += 5
    if any(k in sl for k in ("thực tập", "intern", "part-time", "part time", "bán thời gian", "thời vụ", "ctv", "cộng tác viên", "online", "remote", "sinh viên", "ko cần kn", "không cần kinh nghiệm")):
        score += 6
    if any(k in hay for k in ("excel", "word", "văn phòng", "nhân sự", "marketing", "data", "tiếng anh", "ielts", "tài chính", "chứng khoán", "sự kiện", "gia sư", "trợ giảng", "ai", "video")):
        score += 4
    score += min(4, len(matched_skills))
    if has_email:
        score += 2
    elif has_phone:
        score += 1

    fit = max(68, min(97, score))
    dims = {
        "UEH & Kiến thức ngành": min(98, fit + (2 if cat in ("stock", "finance", "business_sales", "sales_esg", "hr_talent") else -1)),
        "Ngoại ngữ IELTS 6.0": min(97, fit + (2 if any(k in hay for k in ("tiếng anh", "ielts", "english", "quốc tế", "remote")) else -2)),
        "Tin học & Data (MOS/SQL)": min(98, fit + (2 if any(k in hay for k in ("excel", "word", "data", "nhập liệu", "kế toán", "báo cáo", "văn phòng")) else -2)),
        "Kinh nghiệm CLB & Sự kiện": min(97, fit + (3 if cat in ("hr_talent", "event_seasonal", "tutor_ta", "admissions_sale") else -2)),
        "Tự động hóa AI": min(98, fit + (3 if cat in ("ai_vibe", "marketing_content", "freelance_gig") else -3)),
    }
    return fit, dims


def _detect_vlt_work_mode(ct: int, subject: str, body: str, is_hcmc: bool) -> str:
    hay = f"{subject} {body[:260]}".lower()
    if ct == 5 or VLT_REMOTE_HINT_RE.search(hay):
        return "Remote / Làm tại nhà"
    if ct == 7 or any(k in hay for k in ("thực tập", "intern")):
        return "Thực tập TP.HCM" if is_hcmc else "Thực tập / Dự án"
    if ct == 3 or any(k in hay for k in ("sự kiện", "thời vụ", "pg", "pb", "roadshow", "event", "lương ngày")):
        return "Sự kiện / Thời vụ"
    if ct == 2 or any(k in hay for k in ("part-time", "part time", "bán thời gian")):
        return "Part-time TP.HCM" if is_hcmc else "Bán thời gian"
    if ct == 6 or "theo ca" in hay or "xoay ca" in hay:
        return "Làm theo ca"
    return CONTRACT_TYPE_NAMES.get(ct, "Toàn thời gian")


def _format_vlt_salary(ad: Dict[str, Any]) -> str:
    ps = str(ad.get("price_string") or "").strip()
    if ps:
        return ps[:44]
    min_s = ad.get("min_salary")
    max_s = ad.get("max_salary")
    try:
        if min_s and max_s:
            return f"{int(min_s):,} - {int(max_s):,} VNĐ".replace(",", ".")
        if min_s:
            return f"Từ {int(min_s):,} VNĐ".replace(",", ".")
        if max_s:
            return f"Đến {int(max_s):,} VNĐ".replace(",", ".")
    except Exception:
        pass
    return "Thỏa thuận"


def evaluate_vieclamtot_ad(ad: Dict[str, Any], scope: str) -> Optional[Dict[str, Any]]:
    """
    Evaluate whether a raw Vieclamtot ad matches the candidate's skills & related industries.
    Returns a pre-MX job record dict or None if filtered out.
    """
    lid = str(ad.get("list_id") or "").strip()
    if not lid:
        return None

    subj = re.sub(r"\s+", " ", html.unescape(str(ad.get("subject") or ""))).strip()
    body = html.unescape(str(ad.get("body") or "")).strip()
    if len(subj) < 5:
        return None

    jt = int(ad.get("job_type") or 0)
    ct = int(ad.get("contract_type") or 0)

    is_hcmc = _is_hcmc_ad(ad)
    is_remote = _is_remote_ad(ad)
    if scope == "hcmc_and_remote" and not (is_hcmc or is_remote):
        return None

    # 1. Blue-collar job_type check (allow explicit event/office/tutor/intern overrides)
    if jt in SKIP_BLUE_COLLAR_JOB_TYPES:
        if not VLT_EVENT_OR_OFFICE_OVERRIDE_RE.search(subj):
            return None

    # 2. Hard blue-collar / manual-labor / medical / CAD ban on title + intro
    body_intro = body[:350]
    if VLT_TITLE_HARD_EXCLUDE_RE.search(subj) or VLT_BODY_BLUE_COLLAR_RE.search(body_intro):
        return None

    # 3. Senior / leadership / heavy software dev ban unless Intern/Assistant/CTV override
    if VLT_SENIOR_EXCLUDE_RE.search(subj) and not VLT_SENIOR_OVERRIDE_RE.search(subj):
        return None

    # 4. Mixed job_type guardrails
    hay_check = f"{subj} {body[:260]}"
    if jt == 18:  # Công việc khác
        if not VLT_POSITIVE_SKILL_RE.search(hay_check):
            return None
    elif jt == 2:  # Bán hàng
        if VLT_SALES_EXCLUDE_RE.search(hay_check) or not VLT_SALES_POSITIVE_RE.search(hay_check):
            return None
    elif jt == 53:  # Kỹ thuật viên máy tính
        if VLT_COMPUTER_HARDWARE_EXCLUDE_RE.search(hay_check):
            return None
    elif jt == 56:  # Thiết kế
        if VLT_DESIGN_EXCLUDE_RE.search(hay_check):
            return None
    elif jt == 54:  # Giáo viên
        if re.search(r"mầm non|bảo mẫu|nhà trẻ", hay_check, re.I):
            return None
    elif jt not in JOB_TYPE_NAMES and jt not in SKIP_BLUE_COLLAR_JOB_TYPES:
        if not VLT_POSITIVE_SKILL_RE.search(hay_check):
            return None

    # 5. Extract candidate contact channels safely (never unmask ***)
    full_txt = f"{subj}\n{body}"
    raw_email = email_hygiene.extract_hiring_email(full_txt)
    if not raw_email:
        ad_em = str(ad.get("email") or "").strip()
        if ad_em and email_hygiene.validate_email_for_send(ad_em, check_mx=False)["ok"]:
            raw_email = ad_em

    phone, zalo_url = email_hygiene.extract_vn_phone_zalo(full_txt)
    if not phone:
        ad_ph = str(ad.get("phone") or "").strip()
        if ad_ph and "*" not in ad_ph:
            phone, zalo_url = email_hygiene.extract_vn_phone_zalo(ad_ph)

    # 6. Domain classification & skills
    cat = _classify_vlt_domain(subj, body, jt)
    matched_skills = _extract_matched_skills(subj, body, cat)
    fit_score, dims = _compute_fit_and_dims(
        subj, body, cat, jt, ct, matched_skills, bool(raw_email), bool(phone or zalo_url)
    )

    comp = re.sub(r"\s+", " ", html.unescape(str(ad.get("company_name") or ad.get("account_name") or "Nhà tuyển dụng Việc Làm Tốt"))).strip()[:64]
    reg_name = str(ad.get("region_name") or "").strip()
    area_name = str(ad.get("area_name") or "").strip()
    if is_hcmc:
        loc_str = f"TP.HCM ({area_name})" if area_name else "TP.HCM"
    elif area_name and reg_name:
        loc_str = f"{area_name}, {reg_name}"
    else:
        loc_str = reg_name or ("Remote / Toàn quốc" if is_remote else "Việt Nam")

    work_mode = _detect_vlt_work_mode(ct, subj, body, is_hcmc)
    salary = _format_vlt_salary(ad)
    list_time = int(ad.get("list_time") or ad.get("orig_list_time") or 0)
    if list_time > 10_000_000_000:
        pub_ts = list_time / 1000.0
    elif list_time > 0:
        pub_ts = float(list_time)
    else:
        pub_ts = time.time()
    try:
        pub_date = datetime.fromtimestamp(pub_ts).strftime("%Y-%m-%d")
    except Exception:
        pub_date = datetime.now().strftime("%Y-%m-%d")

    clean_body = re.sub(r"\r\n?", "\n", body)
    clean_body = re.sub(r"[ \t]+", " ", clean_body)
    clean_body = re.sub(r"\n{3,}", "\n\n", clean_body).strip()
    summary = re.sub(r"\s+", " ", clean_body).strip()
    if len(summary) > 420:
        summary = summary[:417] + "..."

    jt_name = JOB_TYPE_NAMES.get(jt, ad.get("category_name") or "Việc làm")
    ct_name = CONTRACT_TYPE_NAMES.get(ct, "Khác")
    is_part_time = vn_platforms_crawler.detect_is_part_time(
        subj, work_mode, ct, body[:320], [jt_name, ct_name]
    )

    return {
        "id": f"vlt_{lid}",
        "list_id": lid,
        "title": subj[:110],
        "company": comp,
        "category": cat,
        "job_type_id": jt,
        "job_type_name": jt_name,
        "contract_type_id": ct,
        "contract_type_name": ct_name,
        "is_part_time": bool(is_part_time),
        "market": "Vietnam",
        "location": loc_str[:64],
        "region_name": reg_name,
        "area_name": area_name,
        "work_mode": work_mode,
        "salary": salary,
        "source": "Việc Làm Tốt",
        "source_platform": "vieclamtot",
        "apply_url": f"https://www.vieclamtot.com/viec-lam/{lid}.htm",
        "hr_email": raw_email,
        "hr_email_verified": False,
        "hr_email_status": "",
        "hr_email_mx": "",
        "contact_phone": phone,
        "zalo_url": zalo_url,
        "contact_bucket": "no_contact",
        "contact_type": "portal_only",
        "attached_cv_lang": "vi",
        "lang": "VI",
        "fit_score": fit_score,
        "dimensions": dims,
        "matched_skills": matched_skills,
        "tags": [jt_name, ct_name] + matched_skills[:2],
        "published_at": pub_date,
        "list_time": list_time,
        "summary": summary or subj,
        "full_desc": clean_body[:1500] or subj,
        "matched_evidence": [
            "UEH Song ngành Chứng khoán & Kinh doanh QT • IELTS 6.0 • MOS Expert • Google Data Analytics",
            f"Phù hợp kỹ năng: {', '.join(matched_skills)}",
        ],
        "honest_gap": "Tin thực tế từ Việc Làm Tốt; kiểm tra kỹ địa điểm, ca làm và mức lương trước khi ứng tuyển.",
        "recruiter_critique": [
            f"Ngành Việc Làm Tốt: {jt_name} ({ct_name}) • Khu vực: {loc_str}."
        ],
        "is_vieclamtot": True,
        "is_hr_hunt": False,
    }


def _build_crawl_tasks(scope: str) -> List[Dict[str, Any]]:
    tasks: List[Dict[str, Any]] = []
    all_jts = CORE_JOB_TYPES + MIXED_JOB_TYPES

    if scope == "all_vn":
        for jt in all_jts:
            tasks.append({
                "label": f"Toàn quốc - {JOB_TYPE_NAMES.get(jt, jt)}",
                "params": {"cg": 13010, "job_type": jt},
                "max_offset": 10000,
                "require_hcmc_or_remote": False,
            })
    else:
        for jt in all_jts:
            tasks.append({
                "label": f"TP.HCM - {JOB_TYPE_NAMES.get(jt, jt)}",
                "params": {"cg": 13010, "region_v2": 13000, "job_type": jt},
                "max_offset": 10000,
                "require_hcmc_or_remote": True,
            })

    # Nationwide remote/work-from-home & internships/projects
    for ct in (5, 7):
        tasks.append({
            "label": f"Toàn quốc - {CONTRACT_TYPE_NAMES[ct]}",
            "params": {"cg": 13010, "contract_type": ct},
            "max_offset": 10000,
            "require_hcmc_or_remote": (scope == "hcmc_and_remote"),
        })

    # Targeted skill keyword sweeps across Vietnam
    for kw in SKILL_KEYWORDS:
        tasks.append({
            "label": f"Từ khóa '{kw}'",
            "params": {"cg": 13010, "q": kw},
            "max_offset": 300,
            "require_hcmc_or_remote": (scope == "hcmc_and_remote"),
        })

    return tasks


def _extract_list_id_hint(job_id: str = "", list_id: str = "", apply_url: str = "") -> str:
    lid = re.sub(r"\D", "", str(list_id or ""))
    if lid:
        return lid
    m_jid = re.match(r"^(?:vlt_)?(\d{6,})$", str(job_id or "").strip())
    if m_jid:
        return m_jid.group(1)
    m_url = re.search(r"/(\d{6,})\.htm", str(apply_url or ""))
    return m_url.group(1) if m_url else ""


def load_revealed_phones() -> Dict[str, Dict[str, Any]]:
    """Load persisted user-revealed phone numbers keyed by job ID, Chợ Tốt list_id, and URL."""
    base: Dict[str, Dict[str, Any]] = {"by_id": {}, "by_list_id": {}, "by_url": {}}
    with _REVEALED_LOCK:
        if REVEALED_PHONES_FILE.is_file():
            try:
                raw = json.loads(REVEALED_PHONES_FILE.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    for k in ("by_id", "by_list_id", "by_url"):
                        if isinstance(raw.get(k), dict):
                            base[k] = dict(raw[k])
            except Exception:
                pass
    return base


def _save_revealed_phones_unlocked(store: Dict[str, Dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REVEALED_PHONES_FILE.write_text(
        json.dumps(store, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _lookup_revealed_entry(store: Dict[str, Dict[str, Any]], job: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    jid = str(job.get("id") or "").strip()
    lid = str(job.get("list_id") or "").strip() or _extract_list_id_hint(jid, "", str(job.get("apply_url") or ""))
    url = email_hygiene.normalize_job_url(str(job.get("apply_url") or ""))
    return (
        (store.get("by_id") or {}).get(jid)
        or (store.get("by_list_id") or {}).get(lid)
        or (store.get("by_url") or {}).get(url)
    )


def _apply_phone_to_job_record(job: Dict[str, Any], clean_phone: str, source_note: str = "") -> bool:
    if not clean_phone:
        return False
    changed = False
    zalo_url = f"https://zalo.me/{clean_phone}"
    if job.get("contact_phone") != clean_phone or job.get("zalo_url") != zalo_url:
        job["contact_phone"] = clean_phone
        job["zalo_url"] = zalo_url
        changed = True
    if source_note:
        job["phone_revealed_source"] = source_note
    if job.get("contact_bucket") == "no_contact" and not str(job.get("hr_email") or "").strip():
        job["contact_bucket"] = "zalo_phone"
        job["contact_type"] = "zalo_phone_only"
        crit = job.get("recruiter_critique")
        if not isinstance(crit, list):
            crit = []
            job["recruiter_critique"] = crit
        note = f"Đã đồng bộ SĐT/Zalo: {clean_phone}."
        if note not in crit:
            crit.append(note)
        changed = True
    return changed


def _recompute_and_write_vlt_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Recompute all bucket/platform/part-time counts, sort deterministically, and persist JSON + JS."""
    jobs: List[Dict[str, Any]] = list(payload.get("jobs") or [])
    bucket_rank = {"email": 2, "zalo_phone": 1, "no_contact": 0}
    jobs.sort(
        key=lambda x: (
            bucket_rank.get(str(x.get("contact_bucket") or "no_contact"), 0),
            int(x.get("fit_score") or 0),
            int(x.get("list_time") or 0),
        ),
        reverse=True,
    )

    c_email = sum(1 for j in jobs if j.get("contact_bucket") == "email")
    c_zalo = sum(1 for j in jobs if j.get("contact_bucket") == "zalo_phone")
    c_none = sum(1 for j in jobs if j.get("contact_bucket") == "no_contact")
    assert c_email + c_zalo + c_none == len(jobs), "3-way contact bucket partition mismatch"
    assert len({j["id"] for j in jobs}) == len(jobs), "Duplicate job IDs in output"

    by_category: Dict[str, int] = {}
    by_job_type: Dict[str, int] = {}
    by_source: Dict[str, int] = {}
    by_source_email: Dict[str, int] = {}
    by_platform: Dict[str, int] = {}
    for j in jobs:
        c = str(j.get("category") or "assistant_ops")
        by_category[c] = by_category.get(c, 0) + 1
        jt_lbl = str(j.get("job_type_name") or "Việc làm")
        by_job_type[jt_lbl] = by_job_type.get(jt_lbl, 0) + 1
        src_lbl = str(j.get("source") or "Việc Làm Tốt")
        by_source[src_lbl] = by_source.get(src_lbl, 0) + 1
        if j.get("contact_bucket") == "email":
            by_source_email[src_lbl] = by_source_email.get(src_lbl, 0) + 1
        pk = str(j.get("source_platform") or "vieclamtot")
        by_platform[pk] = by_platform.get(pk, 0) + 1

    part_time_jobs = [j for j in jobs if j.get("is_part_time")]
    part_time_email_jobs = [j for j in part_time_jobs if j.get("contact_bucket") == "email"]

    old_stats = dict(payload.get("stats") or {})
    old_stats.update({
        "total": len(jobs),
        "platforms_total": len(by_source),
        "counts": {
            "email": c_email,
            "zalo_phone": c_zalo,
            "no_contact": c_none,
        },
        "unique_emails": len({str(j.get("hr_email") or "").lower() for j in jobs if j.get("contact_bucket") == "email" and j.get("hr_email")}),
        "part_time_total": len(part_time_jobs),
        "part_time_email": len(part_time_email_jobs),
        "unique_part_time_emails": len({str(j.get("hr_email") or "").lower() for j in part_time_email_jobs if j.get("hr_email")}),
        "by_category": by_category,
        "by_job_type": by_job_type,
        "by_source": by_source,
        "by_source_email": by_source_email,
        "by_platform": by_platform,
    })
    payload["ok"] = True
    payload["stats"] = old_stats
    payload["jobs"] = jobs

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    VLT_JSON_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    VLT_JS_PATH.write_text(
        "window.__VIECLAMTOT_DATA__ = "
        + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        + ";\n",
        encoding="utf-8",
    )
    return payload


def _store_revealed_entry(
    store: Dict[str, Dict[str, Any]],
    clean_phone: str,
    job_id: str,
    list_id: str,
    norm_url: str,
    source: str,
    title: str,
) -> None:
    entry = {
        "phone": clean_phone,
        "zalo_url": f"https://zalo.me/{clean_phone}",
        "job_id": job_id,
        "list_id": list_id,
        "apply_url": norm_url,
        "source": source,
        "title": title[:120],
        "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    if job_id:
        store["by_id"][job_id] = entry
    if list_id:
        store["by_list_id"][list_id] = entry
    if norm_url:
        store["by_url"][norm_url] = entry


def save_revealed_phone(
    phone: str,
    job_id: str = "",
    list_id: str = "",
    apply_url: str = "",
    source: str = "manual",
    title: str = "",
) -> Dict[str, Any]:
    """Validate, persist, and promote a user-revealed VN phone number into vieclamtot_jobs."""
    clean_phone = email_hygiene.normalize_vn_mobile(phone)
    if not clean_phone:
        return {"ok": False, "error": "SĐT không hợp lệ hoặc vẫn đang bị che dấu (****)."}
    if clean_phone in vn_platforms_crawler.PLATFORM_HOTLINE_NUMBERS:
        return {"ok": False, "error": "Đây là hotline hỗ trợ của sàn tuyển dụng, không phải SĐT NTD."}

    jid = str(job_id or "").strip()
    norm_url = email_hygiene.normalize_job_url(apply_url)
    lid = _extract_list_id_hint(jid, list_id, norm_url)
    if not jid and lid:
        jid = f"vlt_{lid}"
    if not (jid or lid or norm_url):
        return {"ok": False, "error": "Thiếu định danh tin tuyển dụng (job_id / list_id / apply_url)."}

    with _REVEALED_LOCK:
        store = load_revealed_phones()
        _store_revealed_entry(store, clean_phone, jid, lid, norm_url, str(source or "manual"), str(title or ""))
        _save_revealed_phones_unlocked(store)

        updated_cnt = 0
        counts: Dict[str, int] = {"email": 0, "zalo_phone": 0, "no_contact": 0}
        if VLT_JSON_PATH.is_file():
            payload = json.loads(VLT_JSON_PATH.read_text(encoding="utf-8"))
            for j in payload.get("jobs") or []:
                j_id = str(j.get("id") or "").strip()
                j_lid = str(j.get("list_id") or "").strip()
                j_url = email_hygiene.normalize_job_url(str(j.get("apply_url") or ""))
                matched = (
                    (jid and j_id == jid)
                    or (lid and (j_lid == lid or j_id == f"vlt_{lid}"))
                    or (norm_url and j_url == norm_url)
                )
                if matched:
                    if _apply_phone_to_job_record(j, clean_phone, source_note=str(source or "manual")):
                        updated_cnt += 1
                    else:
                        updated_cnt += 1
            if updated_cnt > 0:
                payload = _recompute_and_write_vlt_payload(payload)
            counts = dict((payload.get("stats") or {}).get("counts") or counts)

    return {
        "ok": True,
        "phone": clean_phone,
        "zalo_url": f"https://zalo.me/{clean_phone}",
        "job_id": jid,
        "list_id": lid,
        "updated_count": updated_cnt,
        "counts": counts,
        "revealed_total": len(store.get("by_id") or {}),
    }


def save_revealed_phones_batch(entries: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Persist a batch of revealed phone entries with a single JSON/JS rewrite."""
    if not isinstance(entries, list) or not entries:
        return {"ok": False, "error": "Danh sách đồng bộ SĐT trống."}

    valid_items: List[Tuple[str, str, str, str, str, str]] = []
    skipped = 0
    for it in entries:
        if not isinstance(it, dict):
            skipped += 1
            continue
        clean_phone = email_hygiene.normalize_vn_mobile(str(it.get("phone") or ""))
        if not clean_phone or clean_phone in vn_platforms_crawler.PLATFORM_HOTLINE_NUMBERS:
            skipped += 1
            continue
        jid = str(it.get("job_id") or it.get("id") or "").strip()
        norm_url = email_hygiene.normalize_job_url(str(it.get("apply_url") or ""))
        lid = _extract_list_id_hint(jid, str(it.get("list_id") or ""), norm_url)
        if not jid and lid:
            jid = f"vlt_{lid}"
        if not (jid or lid or norm_url):
            skipped += 1
            continue
        valid_items.append((clean_phone, jid, lid, norm_url, str(it.get("source") or "batch"), str(it.get("title") or "")))

    if not valid_items:
        return {"ok": False, "error": "Không có SĐT hợp lệ nào trong batch.", "skipped": skipped}

    with _REVEALED_LOCK:
        store = load_revealed_phones()
        for clean_phone, jid, lid, norm_url, src, ttl in valid_items:
            _store_revealed_entry(store, clean_phone, jid, lid, norm_url, src, ttl)
        _save_revealed_phones_unlocked(store)

        updated_cnt = 0
        counts: Dict[str, int] = {"email": 0, "zalo_phone": 0, "no_contact": 0}
        if VLT_JSON_PATH.is_file():
            payload = json.loads(VLT_JSON_PATH.read_text(encoding="utf-8"))
            for j in payload.get("jobs") or []:
                ent = _lookup_revealed_entry(store, j)
                if ent and ent.get("phone"):
                    if _apply_phone_to_job_record(j, ent["phone"], source_note=str(ent.get("source") or "batch")):
                        updated_cnt += 1
            if updated_cnt > 0:
                payload = _recompute_and_write_vlt_payload(payload)
            counts = dict((payload.get("stats") or {}).get("counts") or counts)

    return {
        "ok": True,
        "saved_entries": len(valid_items),
        "skipped": skipped,
        "updated_count": updated_cnt,
        "counts": counts,
        "revealed_total": len(store.get("by_id") or {}),
    }


def rescan_existing_dataset_phones() -> Dict[str, Any]:
    """
    Merge saved revealed_phones AND re-scan existing no_contact descriptions with
    upgraded public-text regexes, promoting newly discovered phones into zalo_phone.
    """
    if not VLT_JSON_PATH.is_file():
        return {"ok": False, "error": "Chưa có file data/vieclamtot_jobs.json"}

    with _REVEALED_LOCK:
        store = load_revealed_phones()
        payload = json.loads(VLT_JSON_PATH.read_text(encoding="utf-8"))
        jobs = payload.get("jobs") or []
        before_counts = dict((payload.get("stats") or {}).get("counts") or {})
        promoted_store = 0
        promoted_regex = 0

        for j in jobs:
            if j.get("contact_bucket") != "no_contact":
                continue
            ent = _lookup_revealed_entry(store, j)
            if ent and ent.get("phone"):
                c_ph = email_hygiene.normalize_vn_mobile(ent["phone"])
                if c_ph and c_ph not in vn_platforms_crawler.PLATFORM_HOTLINE_NUMBERS:
                    if _apply_phone_to_job_record(j, c_ph, source_note=str(ent.get("source") or "revealed_store")):
                        promoted_store += 1
                        continue
            hay = f"{j.get('title', '')}\n{j.get('full_desc', '')}"
            ph, _ = email_hygiene.extract_vn_phone_zalo(hay)
            if ph and ph not in vn_platforms_crawler.PLATFORM_HOTLINE_NUMBERS and "*" not in ph:
                if _apply_phone_to_job_record(j, ph, source_note="public_desc_regex"):
                    promoted_regex += 1

        if promoted_store + promoted_regex > 0:
            payload = _recompute_and_write_vlt_payload(payload)
        after_counts = dict((payload.get("stats") or {}).get("counts") or {})

    return {
        "ok": True,
        "total": len(jobs),
        "promoted_from_store": promoted_store,
        "promoted_from_regex": promoted_regex,
        "before_counts": before_counts,
        "after_counts": after_counts,
    }


def _norm_dedupe_key(s: str) -> str:
    return re.sub(r"[^a-z0-9\u00c0-\u1ef9]", "", (s or "").lower())


def crawl_vieclamtot_full(
    scope: str = "hcmc_and_remote",
    progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
    stop_event: Optional[threading.Event] = None,
) -> Dict[str, Any]:
    """
    Crawl all matching jobs across Việc Làm Tốt AND 13 major Vietnamese job platforms
    in parallel, verify HR emails via strict DNS MX, enforce strict 3-way mutual
    exclusion (email / zalo_phone / no_contact), strictly deduplicate across all
    sources, and write data/vieclamtot_jobs.json & data/vieclamtot_jobs.js.
    """
    t0 = time.time()
    norm_scope = "all_vn" if scope == "all_vn" else "hcmc_and_remote"
    tasks = _build_crawl_tasks(norm_scope)
    total_units = len(tasks) + len(vn_platforms_crawler.PLATFORM_CRAWLERS)

    state_lock = threading.Lock()
    raw_by_lid: Dict[str, Dict[str, Any]] = {}
    other_platform_rows: List[Dict[str, Any]] = []
    platforms_status: Dict[str, Dict[str, Any]] = {
        "vieclamtot": {"label": "Việc Làm Tốt", "status": "running", "count": 0},
        **{
            k: {"label": lbl, "status": "running", "count": 0}
            for k, lbl, _ in vn_platforms_crawler.PLATFORM_CRAWLERS
        },
    }
    stats_tracker = {
        "tasks_done": 0,
        "tasks_total": total_units,
        "pages_done": 0,
        "raw_scanned": 0,
    }

    def emit_progress(phase: str, **extra: Any) -> None:
        if not progress_cb:
            return
        with state_lock:
            snap = {
                "running": True,
                "scope": norm_scope,
                "phase": phase,
                "pages_done": stats_tracker["pages_done"],
                "pages_total": stats_tracker["tasks_total"],
                "tasks_done": stats_tracker["tasks_done"],
                "tasks_total": stats_tracker["tasks_total"],
                "raw_scanned": stats_tracker["raw_scanned"],
                "matched": len(raw_by_lid) + len(other_platform_rows),
                "platforms_status": {k: dict(v) for k, v in platforms_status.items()},
                "elapsed_sec": round(time.time() - t0, 1),
            }
        snap.update(extra)
        try:
            progress_cb(snap)
        except Exception:
            pass

    emit_progress("Đang khởi chạy quét song song Việc Làm Tốt + 13 nền tảng VN...")

    def run_task(task: Dict[str, Any]) -> None:
        offset = 0
        max_offset = int(task["max_offset"])
        base_params = dict(task["params"])
        while offset < max_offset:
            if stop_event and stop_event.is_set():
                break
            q_params = {**base_params, "limit": 50, "o": offset}
            url = f"{CHOTOT_API_BASE}?{urllib.parse.urlencode(q_params)}"
            data = fetch_chotot_json(url, stop_event=stop_event)
            if not data:
                break
            ads = data.get("ads") or []
            total_api = int(data.get("total") or 0)
            if not ads:
                break

            local_kept: List[Tuple[str, Dict[str, Any]]] = []
            for ad in ads:
                lid = str(ad.get("list_id") or "").strip()
                if not lid:
                    continue
                with state_lock:
                    already = lid in raw_by_lid
                if already:
                    continue
                cand = evaluate_vieclamtot_ad(ad, norm_scope)
                if cand:
                    local_kept.append((lid, cand))

            with state_lock:
                stats_tracker["pages_done"] += 1
                stats_tracker["raw_scanned"] += len(ads)
                for lid, cand in local_kept:
                    if lid not in raw_by_lid:
                        raw_by_lid[lid] = cand
                platforms_status["vieclamtot"]["count"] = len(raw_by_lid)

            emit_progress(f"Đang quét song song: Việc Làm Tốt ({task['label']}) + 13 nền tảng VN...")

            offset += 50
            cap = min(max_offset, total_api if total_api > 0 else max_offset, 10000)
            if len(ads) < 50 or offset >= cap:
                break

        with state_lock:
            stats_tracker["tasks_done"] += 1
        emit_progress(f"Hoàn tất nhóm VLT: {task['label']}")

    def _run_vlt_branch() -> None:
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(run_task, tasks))
        with state_lock:
            platforms_status["vieclamtot"] = {
                "label": "Việc Làm Tốt",
                "status": "done",
                "count": len(raw_by_lid),
            }
        emit_progress(f"Hoàn tất Việc Làm Tốt ({len(raw_by_lid)} tin)")

    def _on_vn_platform_progress(msg: str, p_stat: Dict[str, Dict[str, Any]], new_cnt: int) -> None:
        with state_lock:
            for k, v in p_stat.items():
                platforms_status[k] = dict(v)
            stats_tracker["pages_done"] += 1
            stats_tracker["raw_scanned"] += max(0, int(new_cnt or 0))
            stats_tracker["tasks_done"] = min(total_units, stats_tracker["tasks_done"] + 1)
        emit_progress(msg)

    def _run_other_platforms_branch() -> None:
        rows, p_stat = vn_platforms_crawler.crawl_all_vn_platforms(
            scope=norm_scope,
            progress_cb=_on_vn_platform_progress,
            stop_event=stop_event,
        )
        with state_lock:
            other_platform_rows.extend(rows)
            for k, v in p_stat.items():
                platforms_status[k] = dict(v)

    with ThreadPoolExecutor(max_workers=2) as outer_pool:
        f_vlt = outer_pool.submit(_run_vlt_branch)
        f_other = outer_pool.submit(_run_other_platforms_branch)
        f_vlt.result()
        f_other.result()

    candidates = list(raw_by_lid.values()) + other_platform_rows

    # Merge previously saved user-revealed phones so re-crawls keep all unlocked contacts
    revealed_store = load_revealed_phones()
    for j in candidates:
        ent = _lookup_revealed_entry(revealed_store, j)
        if ent and ent.get("phone"):
            c_ph = email_hygiene.normalize_vn_mobile(ent["phone"])
            if c_ph and c_ph not in vn_platforms_crawler.PLATFORM_HOTLINE_NUMBERS and not j.get("contact_phone"):
                j["contact_phone"] = c_ph
                j["zalo_url"] = f"https://zalo.me/{c_ph}"
                j["phone_revealed_source"] = str(ent.get("source") or "revealed_store")

    # Parallel strict DNS MX verification for all extracted email domains
    emit_progress(f"Đang kiểm tra DNS MX cho {len(candidates)} tin từ {len(platforms_status)} nền tảng...")
    unique_domains = sorted({
        j["hr_email"].split("@", 1)[1].lower()
        for j in candidates
        if j.get("hr_email") and "@" in j["hr_email"]
    })
    mx_map: Dict[str, Tuple[bool, str]] = {}
    if unique_domains:
        with ThreadPoolExecutor(max_workers=24) as mx_pool:
            for dom, ok, mxs, _ in mx_pool.map(email_hygiene.check_strict_mx, unique_domains):
                mx_map[dom] = (ok, mxs[0] if mxs else "")
        email_hygiene.flush_mx_cache()

    # Enforce strict 3-way mutually exclusive contact classification: email > zalo_phone > no_contact
    partitioned_jobs: List[Dict[str, Any]] = []
    for j in candidates:
        em = str(j.get("hr_email") or "").strip()
        mx_ok = False
        mx_host = ""
        if em and "@" in em:
            v = email_hygiene.validate_email_for_send(em, check_mx=False)
            if not v["ok"]:
                em = ""
            else:
                dom = em.split("@", 1)[1].lower()
                mx_ok, mx_host = mx_map.get(dom, (False, ""))
                if not mx_ok:
                    em = ""

        ph = str(j.get("contact_phone") or "").strip()
        zl = str(j.get("zalo_url") or "").strip()

        if em:
            bucket = "email"
            ctype = "email"
            j["hr_email"] = em
            j["hr_email_verified"] = True
            j["hr_email_status"] = "MX_VERIFIED"
            j["hr_email_mx"] = mx_host
            j["recruiter_critique"].append(f"Email HR sạch DNS MX ({mx_host or 'MX OK'}): {em}.")
        elif ph or zl:
            bucket = "zalo_phone"
            ctype = "zalo_phone_only"
            j["hr_email"] = ""
            j["hr_email_verified"] = False
            j["hr_email_status"] = ""
            j["hr_email_mx"] = ""
            j["recruiter_critique"].append(f"Không có email; liên hệ trực tiếp Zalo/SĐT: {ph or zl}.")
        else:
            bucket = "no_contact"
            ctype = "portal_only"
            j["hr_email"] = ""
            j["hr_email_verified"] = False
            j["hr_email_status"] = ""
            j["hr_email_mx"] = ""
            j["recruiter_critique"].append(f"Không có mail/SĐT công khai; nộp trực tiếp trên {j.get('source', 'web tuyển dụng')}.")

        j["contact_bucket"] = bucket
        j["contact_type"] = ctype
        partitioned_jobs.append(j)

    # Sort richest candidates first so cross-platform deduplication preserves the best record
    bucket_rank = {"email": 2, "zalo_phone": 1, "no_contact": 0}
    partitioned_jobs.sort(
        key=lambda x: (
            bucket_rank.get(x["contact_bucket"], 0),
            1 if x.get("is_part_time") else 0,
            int(x.get("fit_score") or 0),
            len(str(x.get("full_desc") or "")),
            int(x.get("list_time") or 0),
        ),
        reverse=True,
    )

    # Strict cross-platform deduplication
    seen_ids: Set[str] = set()
    seen_urls: Set[str] = set()
    seen_comp_title: Set[Tuple[str, str]] = set()
    seen_email_pt: Set[Tuple[str, bool]] = set()
    seen_phone_title: Set[Tuple[str, str]] = set()

    final_jobs: List[Dict[str, Any]] = []
    duplicates_removed = 0

    for j in partitioned_jobs:
        jid = str(j.get("id") or "").strip()
        norm_url = email_hygiene.normalize_job_url(str(j.get("apply_url") or ""))
        j["apply_url"] = norm_url
        comp_k = _norm_dedupe_key(j.get("company", ""))[:28]
        title_k = _norm_dedupe_key(j.get("title", ""))[:42]
        ct_key = (comp_k, title_k)
        em_low = str(j.get("hr_email") or "").strip().lower()
        ph = str(j.get("contact_phone") or "").strip()
        is_pt = bool(j.get("is_part_time"))

        if jid in seen_ids or (norm_url and norm_url in seen_urls) or ct_key in seen_comp_title:
            duplicates_removed += 1
            continue
        if em_low and (em_low, is_pt) in seen_email_pt:
            duplicates_removed += 1
            continue
        if ph and (ph, title_k[:28]) in seen_phone_title:
            duplicates_removed += 1
            continue

        seen_ids.add(jid)
        if norm_url:
            seen_urls.add(norm_url)
        seen_comp_title.add(ct_key)
        if em_low:
            seen_email_pt.add((em_low, is_pt))
        if ph:
            seen_phone_title.add((ph, title_k[:28]))
        final_jobs.append(j)

    elapsed = round(time.time() - t0, 1)
    payload: Dict[str, Any] = {
        "ok": True,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "scope": norm_scope,
        "stopped": bool(stop_event and stop_event.is_set()),
        "stats": {
            "total": len(final_jobs),
            "raw_scanned": stats_tracker["raw_scanned"],
            "pages_done": stats_tracker["pages_done"],
            "elapsed_sec": elapsed,
            "duplicates_removed": duplicates_removed,
            "platforms_total": 0,
            "counts": {},
            "unique_emails": 0,
            "part_time_total": 0,
            "part_time_email": 0,
            "unique_part_time_emails": 0,
            "by_category": {},
            "by_job_type": {},
            "by_source": {},
            "by_source_email": {},
            "by_platform": {},
            "platforms_status": platforms_status,
        },
        "jobs": final_jobs,
    }
    payload = _recompute_and_write_vlt_payload(payload)
    stats_out = payload["stats"]

    emit_progress(
        f"Hoàn tất quét {stats_out['platforms_total']} nền tảng VN ({len(final_jobs)} tin, loại {duplicates_removed} trùng)!",
        running=False,
        matched=len(final_jobs),
        counts=stats_out["counts"],
    )

    return {
        "ok": True,
        "generated_at": payload["generated_at"],
        "scope": norm_scope,
        "stopped": payload["stopped"],
        "elapsed_sec": elapsed,
        **stats_out,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Dedicated Việc Làm Tốt Skill-Matched Crawler")
    parser.add_argument(
        "--scope",
        choices=["hcmc_and_remote", "all_vn"],
        default="hcmc_and_remote",
        help="Crawl TP.HCM + nationwide remote/interns (default) or all Vietnam",
    )
    args = parser.parse_args()

    def _cli_progress(info: Dict[str, Any]) -> None:
        phase = str(info.get("phase") or "")
        if (
            info.get("pages_done", 0) % 25 == 0
            or not info.get("running", True)
            or phase.startswith(("Đã xong", "Hoàn tất", "Cảnh báo", "Đang kiểm tra DNS"))
        ):
            print(
                f"[VLT] {phase} | tasks={info.get('tasks_done')}/{info.get('tasks_total')} "
                f"| pages={info.get('pages_done')} | raw={info.get('raw_scanned')} | matched={info.get('matched')}"
            )

    summary = crawl_vieclamtot_full(scope=args.scope, progress_cb=_cli_progress)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
