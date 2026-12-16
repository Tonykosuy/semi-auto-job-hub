#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Parallel Crawler & Tracker for Student Scholarships, Exchanges, Youth Conferences,
Trainings, Fellowships & Competitions.

Pure Python stdlib only. Respects public endpoints (WP REST JSON, public RSS, and
public SSR state) and never attempts to bypass CAPTCHAs or access controls.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import html
import json
import os
from pathlib import Path
import re
import ssl
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
import urllib.error
import urllib.parse
import urllib.request

import email_hygiene

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
YOUTH_JSON_FILE = DATA_DIR / "youth_opportunities.json"
YOUTH_JS_FILE = DATA_DIR / "youth_opportunities.js"
YOUTH_TRACKER_FILE = DATA_DIR / "youth_tracker.json"

TRACKER_LOCK = threading.RLock()
SSL_CTX = ssl.create_default_context()

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, application/xml, text/xml, text/html;q=0.9, */*;q=0.8",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
}

OPP_TYPE_LABELS: Dict[str, str] = {
    "scholarship": "Học bổng",
    "exchange": "Trao đổi SV",
    "conference": "Hội nghị TN",
    "training": "Tập huấn / Trại hè",
    "fellowship": "Fellowship",
    "competition": "Cuộc thi / Grants",
}

FUNDING_LABELS: Dict[str, str] = {
    "fully_funded": "Toàn phần / Miễn phí",
    "partial": "Bán phần / Có hỗ trợ",
    "other": "Xem chi tiết tài trợ",
}

REGION_LABELS: Dict[str, str] = {
    "vietnam": "Việt Nam",
    "asean_asia": "ASEAN & Châu Á",
    "europe": "Châu Âu",
    "americas": "Châu Mỹ",
    "oceania": "Úc / NZ",
    "global_online": "Quốc tế / Online",
}

VALID_TRACK_STATUSES = {"", "none", "saved", "preparing", "applied", "accepted"}

SPAM_EXCLUDE_RE = re.compile(
    r"(?:nhà\s*cái|cá\s*độ|cá\s*cược|8xbet|hi88|kubet|789bet|jun88|new88|mb66|f8bet|"
    r"shbet|okvip|casino|slot\s*game|xổ\s*số|lô\s*đề)",
    re.I,
)

JOB_NOISE_RE = re.compile(
    r"(?:\b\d+\s+(?:job|jobs|internships?\s+and\s+jobs?)\s+(?:opportunities|openings)\b|"
    r"\brequest\s+for\s+quotation\b|\bsolicitation\s+no\b|\bvisa\s+update\b|"
    r"\bsecurity\s+alert\b|\btravel\s+advisory\b|\bhiring\s+now\b|"
    r"\btuyển\s+dụng\s+(?:nhân\s+viên|lao\s+động|công\s+nhân)\b)",
    re.I,
)

YOUTH_ALLOW_RE = re.compile(
    r"(?:scholarship|học\s*bổng|exchange|trao\s*đổi|yseali|fulbright|ugrad|erasmus|"
    r"conference|hội\s*nghị|summit|forum|diễn\s*đàn|mun\b|training|tập\s*huấn|"
    r"bootcamp|workshop|academy|summer\s*school|winter\s*school|trại\s*hè|"
    r"fellowship|young\s*leaders|ambassador|youth|thanh\s*niên|sinh\s*viên|"
    r"competition|hackathon|cuộc\s*thi|grant|award|internship)",
    re.I,
)

CONFERENCE_RE = re.compile(
    r"(?:\b(?:conference|summit|forum|symposium|congress|mun\b|model\s+un|model\s+asean|"
    r"youth\s+assembly|climate\s+forum)\b|hội\s*nghị|diễn\s*đàn|hội\s*thảo|gặp\s*gỡ\s*thanh\s*niên)",
    re.I,
)
EXCHANGE_RE = re.compile(
    r"(?:\b(?:exchange|yseali|ugrad|erasmus\+?|cultural\s+exchange|study\s+tour|"
    r"visiting\s+student|student\s+mobility|jenesys|ship\s+for\s+southeast)\b|trao\s*đổi)",
    re.I,
)
TRAINING_RE = re.compile(
    r"(?:\b(?:training|bootcamp|workshop|academy|summer\s*school|winter\s*school|"
    r"leadership\s*camp|youth\s*camp|capacity\s*building|seminar|short\s*course)\b|"
    r"tập\s*huấn|trại\s*hè|khóa\s*huấn\s*luyện|bồi\s*dưỡng|kỹ\s*năng)",
    re.I,
)
FELLOWSHIP_RE = re.compile(
    r"(?:\b(?:fellowship|fellows|young\s+leaders?\s+program|youth\s+ambassador|mentorship)\b)",
    re.I,
)
COMPETITION_RE = re.compile(
    r"(?:\b(?:competition|contest|hackathon|challenge|olympiad|grant|prize|award|pitch)\b|"
    r"cuộc\s*thi|giải\s*thưởng|sáng\s*kiến)",
    re.I,
)
SCHOLARSHIP_RE = re.compile(
    r"(?:\b(?:scholarship|scholarships|bursary|tuition\s+waiver|stipend|funded\s+study)\b|"
    r"học\s*bổng)",
    re.I,
)

FULLY_FUNDED_RE = re.compile(
    r"(?:fully\s*funded|full\s*funding|100%\s*(?:tuition|scholarship|funded)|"
    r"all\s+expenses\s+paid|miễn\s*phí|toàn\s*phần|tài\s*trợ\s*100%|free\s+entry|no\s+fee)",
    re.I,
)
PARTIAL_FUNDED_RE = re.compile(
    r"(?:partially\s*funded|partial\s*funding|tuition\s*fee\s*waiver|stipend|"
    r"bán\s*phần|hỗ\s*trợ\s*chi\s*phí|học\s*bổng\s*từ\s*\d+%|trợ\s*cấp)",
    re.I,
)

GRAD_MARKER_RE = re.compile(
    r"(?:\b(?:master'?s?|masters|phd|ph\.d|doctoral|doctorate|postdoc|post-doctoral|mba)\b|"
    r"thạc\s*sĩ|tiến\s*sĩ|sau\s*đại\s*học)",
    re.I,
)
UNDERGRAD_OR_YOUTH_RE = re.compile(
    r"(?:\b(?:undergraduate|bachelor'?s?|bachelors|college\s+students?|university\s+students?|"
    r"youth|young\s+people|young\s+leaders|high\s+school|all\s+levels|exchange|summer\s+school|"
    r"conference|forum|summit|training|camp|competition|hackathon|fellowship)\b|"
    r"cử\s*nhân|đại\s*học|sinh\s*viên|thanh\s*niên|thanh\s*thiếu\s*niên|trung\s*học)",
    re.I,
)

COUNTRY_PATTERNS: List[Tuple[str, str, str]] = [
    (r"\b(?:viet\s*nam|vietnam|việt\s*nam|hcm|tp\.?\s*hcm|sài\s*gòn|hà\s*nội|đà\s*nẵng)\b", "vietnam", "Việt Nam"),
    (r"\b(?:asean|southeast\s*asia|đông\s*nam\s*á|singapore|thailand|thái\s*lan|malaysia|indonesia|philippines|brunei|cambodia|laos)\b", "asean_asia", "ASEAN"),
    (r"\b(?:japan|nhật\s*bản|tokyo|kyoto|korea|hàn\s*quốc|seoul|china|trung\s*quốc|taiwan|đài\s*loan|india|hong\s*kong|asia)\b", "asean_asia", "Châu Á"),
    (r"\b(?:uk|united\s*kingdom|britain|england|london|oxford|cambridge|anh|germany|đức|france|pháp|netherlands|hà\s*lan|italy|ý|spain|tây\s*ban\s*nha|switzerland|thụy\s*sĩ|sweden|thụy\s*điển|norway|finland|denmark|belgium|austria|áo|ireland|poland|hungary|czech|europe|erasmus)\b", "europe", "Châu Âu"),
    (r"\b(?:usa|united\s*states|america|american|mỹ|hoa\s*kỳ|canada|latin\s*america)\b", "americas", "Mỹ / Canada"),
    (r"\b(?:australia|úc|new\s*zealand|sydney|melbourne)\b", "oceania", "Úc / New Zealand"),
    (r"\b(?:online|virtual|remote|global|worldwide|international|trực\s*tuyến)\b", "global_online", "Quốc tế / Online"),
]

# Country-specific finer hint names for display pill
EXACT_COUNTRY_HINTS: List[Tuple[str, str]] = [
    (r"\b(?:viet\s*nam|vietnam|việt\s*nam)\b", "Việt Nam"),
    (r"\b(?:tp\.?\s*hcm|hcm|sài\s*gòn)\b", "TP.HCM"),
    (r"\b(?:hà\s*nội)\b", "Hà Nội"),
    (r"\b(?:singapore)\b", "Singapore"),
    (r"\b(?:japan|nhật\s*bản|tokyo|kyoto)\b", "Nhật Bản"),
    (r"\b(?:korea|hàn\s*quốc|seoul)\b", "Hàn Quốc"),
    (r"\b(?:china|trung\s*quốc)\b", "Trung Quốc"),
    (r"\b(?:taiwan|đài\s*loan)\b", "Đài Loan"),
    (r"\b(?:thailand|thái\s*lan|bangkok)\b", "Thái Lan"),
    (r"\b(?:malaysia|indonesia|philippines|asean)\b", "ASEAN"),
    (r"\b(?:uk|united\s*kingdom|london|england|britain)\b", "Vương quốc Anh"),
    (r"\b(?:germany|đức)\b", "Đức"),
    (r"\b(?:france|pháp|paris)\b", "Pháp"),
    (r"\b(?:netherlands|hà\s*lan)\b", "Hà Lan"),
    (r"\b(?:italy|ý|rome|milano)\b", "Ý"),
    (r"\b(?:switzerland|thụy\s*sĩ|geneva)\b", "Thụy Sĩ"),
    (r"\b(?:sweden|thụy\s*điển|finland|norway|denmark)\b", "Bắc Âu"),
    (r"\b(?:austria|áo|ireland)\b", "Châu Âu"),
    (r"\b(?:usa|united\s*states|american|mỹ|hoa\s*kỳ|new\s*york|washington)\b", "Hoa Kỳ"),
    (r"\b(?:canada)\b", "Canada"),
    (r"\b(?:australia|úc|sydney|melbourne)\b", "Úc"),
    (r"\b(?:new\s*zealand)\b", "New Zealand"),
    (r"\b(?:online|virtual|trực\s*tuyến)\b", "Online / Quốc tế"),
]

UEH_FIT_BOOST_RE = re.compile(
    r"(?:business|finance|economics|management|fintech|data|analytics|marketing|leadership|"
    r"sustainable|sustainability|esg|climate|startup|innovation|entrepreneurship|kinh\s*doanh|"
    r"tài\s*chính|khởi\s*nghiệp|lãnh\s*đạo|công\s*nghệ|ai\b|english|ielts)",
    re.I,
)

WP_SOURCES: List[Dict[str, Any]] = [
    {
        "key": "opportunitiescorners",
        "name": "Opportunities Corners",
        "base": "https://opportunitiescorners.com",
        "pages": 2,
        "categories": [(66, "conference"), (61, "exchange"), (905, "fellowship"), (64, "scholarship"), (1057, "competition")],
        "per_page": 25,
        "hint_type": None,
        "default_region": "global_online",
    },
    {
        "key": "opportunitydesk",
        "name": "Opportunity Desk",
        "base": "https://opportunitydesk.org",
        "pages": 3,
        "per_page": 30,
        "hint_type": None,
        "default_region": "global_online",
    },
    {
        "key": "youthop",
        "name": "YouthOp",
        "base": "https://www.youthop.com",
        "pages": 3,
        "per_page": 30,
        "hint_type": None,
        "default_region": "global_online",
        "youthop_schema": True,
    },
    {
        "key": "youthopportunitieshub",
        "name": "Youth Opportunities Hub",
        "base": "https://youthopportunitieshub.com",
        "pages": 2,
        "per_page": 30,
        "hint_type": None,
        "default_region": "global_online",
    },
    {
        "key": "opportunitiescircle",
        "name": "Opportunities Circle",
        "base": "https://www.opportunitiescircle.com",
        "pages": 2,
        "per_page": 30,
        "hint_type": None,
        "default_region": "global_online",
    },
    {
        "key": "brightscholarship",
        "name": "Bright Scholarship",
        "base": "https://brightscholarship.com",
        "pages": 2,
        "per_page": 30,
        "hint_type": "scholarship",
        "default_region": "global_online",
    },
    {
        "key": "scholars4dev",
        "name": "Scholars4Dev",
        "base": "https://www.scholars4dev.com",
        "pages": 2,
        "per_page": 30,
        "hint_type": "scholarship",
        "default_region": "global_online",
    },
    {
        "key": "scholarshiproar",
        "name": "ScholarshipRoar",
        "base": "https://scholarshiproar.com",
        "pages": 1,
        "per_page": 25,
        "hint_type": "scholarship",
        "default_region": "global_online",
    },
    {
        "key": "aseanyouthforum",
        "name": "ASEAN Youth Forum",
        "base": "https://aseanyouthforum.org",
        "pages": 1,
        "per_page": 25,
        "hint_type": "conference",
        "default_region": "asean_asia",
    },
    {
        "key": "usembassy_vn",
        "name": "U.S. Embassy Vietnam",
        "base": "https://vn.usembassy.gov",
        "pages": 2,
        "per_page": 25,
        "hint_type": "exchange",
        "default_region": "americas",
        "strict_youth_filter": True,
    },
    {
        "key": "youthforeurope",
        "name": "Youth for Europe (Erasmus+)",
        "base": "https://youthforeurope.eu",
        "pages": 1,
        "per_page": 25,
        "hint_type": "exchange",
        "default_region": "europe",
    },
    {
        "key": "mladiinfo",
        "name": "Mladiinfo",
        "base": "https://www.mladiinfo.eu",
        "pages": 1,
        "per_page": 25,
        "hint_type": "training",
        "default_region": "europe",
    },
    {
        "key": "globalsouth",
        "name": "Global South Opportunities",
        "base": "https://globalsouthopportunities.com",
        "pages": 1,
        "per_page": 20,
        "hint_type": "scholarship",
        "default_region": "global_online",
    },
]


def _clean_text(raw: Any) -> str:
    txt = str(raw or "")
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html.unescape(txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def _fetch_text(
    url: str,
    timeout: float = 11.0,
    stop_event: Optional[threading.Event] = None,
) -> Optional[str]:
    if stop_event and stop_event.is_set():
        return None
    try:
        req = urllib.request.Request(url, headers=DEFAULT_HEADERS)
        with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
            if resp.status >= 400:
                return None
            return resp.read().decode("utf-8", errors="ignore")
    except Exception:
        return None


def _fetch_json(
    url: str,
    timeout: float = 11.0,
    stop_event: Optional[threading.Event] = None,
) -> Any:
    raw = _fetch_text(url, timeout=timeout, stop_event=stop_event)
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        return None


def _compute_days_left(deadline_str: str) -> Optional[int]:
    if not deadline_str:
        return None
    try:
        dt = datetime.strptime(deadline_str[:10], "%Y-%m-%d").date()
        return (dt - datetime.now().date()).days
    except Exception:
        return None


def _parse_deadline_value(val: Any, text_fallback: str = "") -> str:
    if isinstance(val, (int, float)) and val > 1000000:
        try:
            sec = val / 1000.0 if val > 10_000_000_000 else float(val)
            dt = datetime.fromtimestamp(sec, tz=timezone.utc).date()
            if 2024 <= dt.year <= 2032:
                return dt.strftime("%Y-%m-%d")
        except Exception:
            pass
    elif isinstance(val, str) and re.match(r"^\d{4}-\d{2}-\d{2}", val.strip()):
        return val.strip()[:10]

    # Parse readable English / Vietnamese deadline mentions inside text
    if text_fallback:
        m_en = re.search(
            r"(?:deadline|apply\s+by|closes?|hạn\s*chót|hạn\s*nộp)\s*[:\-]?\s*"
            r"(\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
            r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+202[5-9]|"
            r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
            r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2},?\s+202[5-9])",
            text_fallback,
            re.I,
        )
        if m_en:
            raw_d = re.sub(r",", "", m_en.group(1)).strip()
            for fmt in ("%d %B %Y", "%d %b %Y", "%B %d %Y", "%b %d %Y"):
                try:
                    return datetime.strptime(raw_d, fmt).strftime("%Y-%m-%d")
                except Exception:
                    pass
        m_vn = re.search(r"(?:hạn\s*nộp|hạn\s*chót|deadline)\s*[:\-]?\s*(\d{1,2})/(\d{1,2})/(202[5-9])", text_fallback, re.I)
        if m_vn:
            try:
                d_i, m_i, y_i = int(m_vn.group(1)), int(m_vn.group(2)), int(m_vn.group(3))
                return datetime(y_i, m_i, d_i).strftime("%Y-%m-%d")
            except Exception:
                pass
    return ""


def _classify_opp_type(title: str, summary: str, hint_type: Optional[str]) -> str:
    title_low = title.lower()
    blob = f"{title} {summary[:280]}"
    # Strong title signals win over generic hints
    if CONFERENCE_RE.search(title_low):
        return "conference"
    if EXCHANGE_RE.search(title_low):
        return "exchange"
    if TRAINING_RE.search(title_low):
        return "training"
    if FELLOWSHIP_RE.search(title_low):
        return "fellowship"
    if COMPETITION_RE.search(title_low):
        return "competition"
    if SCHOLARSHIP_RE.search(title_low):
        return "scholarship"

    if hint_type in OPP_TYPE_LABELS:
        return hint_type

    if CONFERENCE_RE.search(blob):
        return "conference"
    if EXCHANGE_RE.search(blob):
        return "exchange"
    if TRAINING_RE.search(blob):
        return "training"
    if FELLOWSHIP_RE.search(blob):
        return "fellowship"
    if COMPETITION_RE.search(blob):
        return "competition"
    return "scholarship"


def _detect_funding(blob: str) -> Tuple[str, str]:
    if FULLY_FUNDED_RE.search(blob):
        return "fully_funded", FUNDING_LABELS["fully_funded"]
    if PARTIAL_FUNDED_RE.search(blob):
        return "partial", FUNDING_LABELS["partial"]
    return "other", FUNDING_LABELS["other"]


def _detect_region_and_country(blob: str, default_region: str) -> Tuple[str, str, str]:
    region = default_region if default_region in REGION_LABELS else "global_online"
    country_hint = REGION_LABELS[region]

    for pat, reg_key, default_country in COUNTRY_PATTERNS:
        if re.search(pat, blob, re.I):
            region = reg_key
            country_hint = default_country
            break

    for pat, nice_country in EXACT_COUNTRY_HINTS:
        if re.search(pat, blob, re.I):
            country_hint = nice_country
            break

    return region, REGION_LABELS.get(region, "Quốc tế"), country_hint


def _detect_education_level(title: str, summary: str, opp_type: str) -> str:
    title_blob = title
    has_grad_title = bool(GRAD_MARKER_RE.search(title_blob))
    has_undergrad_or_youth = bool(UNDERGRAD_OR_YOUTH_RE.search(f"{title} {summary[:260]}"))
    if opp_type in ("conference", "training", "competition", "exchange"):
        # Conferences/exchanges/trainings are normally open to students/youth unless purely doctoral
        if has_grad_title and not re.search(r"youth|young|student|bachelor|undergrad|sinh\s*viên|thanh\s*niên", title, re.I):
            return "grad_only"
        return "undergrad_open"
    if has_grad_title and not has_undergrad_or_youth:
        return "grad_only"
    return "undergrad_open"


def _compute_fit_score(
    opp_type: str,
    funding_level: str,
    education_level: str,
    region: str,
    days_left: Optional[int],
    blob: str,
) -> int:
    score = 72
    if funding_level == "fully_funded":
        score += 12
    elif funding_level == "partial":
        score += 5
    if education_level == "undergrad_open":
        score += 7
    else:
        score -= 10
    if opp_type in ("exchange", "conference", "training", "fellowship"):
        score += 4
    if region in ("vietnam", "asean_asia", "global_online"):
        score += 4
    if UEH_FIT_BOOST_RE.search(blob):
        score += 5
    if days_left is not None and 0 <= days_left <= 60:
        score += 3
    return max(55, min(99, score))


def _build_opp_record(
    *,
    source_key: str,
    source_name: str,
    raw_title: str,
    raw_summary: str,
    raw_url: str,
    published_at: str = "",
    raw_deadline: Any = None,
    hint_type: Optional[str] = None,
    default_region: str = "global_online",
    strict_youth_filter: bool = False,
) -> Optional[Dict[str, Any]]:
    title = _clean_text(raw_title)
    if not title or len(title) < 8:
        return None
    if SPAM_EXCLUDE_RE.search(title) or JOB_NOISE_RE.search(title):
        return None

    summary = _clean_text(raw_summary)
    if len(summary) > 340:
        summary = summary[:337].rsplit(" ", 1)[0] + "..."

    blob = f"{title} {summary}"
    if strict_youth_filter and not YOUTH_ALLOW_RE.search(blob):
        return None

    clean_url = email_hygiene.normalize_job_url(raw_url)
    if not clean_url.startswith("http"):
        return None

    deadline = _parse_deadline_value(raw_deadline, blob)
    days_left = _compute_days_left(deadline)
    if days_left is not None and days_left < -7:
        return None

    opp_type = _classify_opp_type(title, summary, hint_type)
    opp_type_label = OPP_TYPE_LABELS.get(opp_type, "Cơ hội")
    funding_level, funding_label = _detect_funding(blob)
    region, region_label, country_hint = _detect_region_and_country(blob, default_region)
    education_level = _detect_education_level(title, summary, opp_type)
    contact_email = email_hygiene.extract_hiring_email(f"{summary} {raw_summary or ''}") or ""
    fit_score = _compute_fit_score(opp_type, funding_level, education_level, region, days_left, blob)

    tags: List[str] = [opp_type_label]
    if funding_level == "fully_funded":
        tags.append("Toàn phần 100%")
    elif funding_level == "partial":
        tags.append("Bán phần")
    if education_level == "undergrad_open":
        tags.append("Phù hợp SV / Thanh niên")
    else:
        tags.append("Bậc Thạc sĩ / Tiến sĩ")
    if country_hint and country_hint not in tags:
        tags.append(country_hint)

    stable_key = hashlib.sha1(f"{clean_url}|{title.lower()}".encode("utf-8", errors="ignore")).hexdigest()[:10]
    pub_clean = str(published_at or "")[:10]

    return {
        "id": f"youth_{source_key}_{stable_key}",
        "title": title,
        "summary": summary or title,
        "apply_url": clean_url,
        "source": source_name,
        "source_key": source_key,
        "published_at": pub_clean,
        "opp_type": opp_type,
        "opp_type_label": opp_type_label,
        "funding_level": funding_level,
        "funding_label": funding_label,
        "region": region,
        "region_label": region_label,
        "country_hint": country_hint,
        "education_level": education_level,
        "deadline": deadline,
        "days_left": days_left,
        "contact_email": contact_email,
        "fit_score": fit_score,
        "tags": tags[:5],
    }


def _crawl_wp_source(
    spec: Dict[str, Any],
    stop_event: Optional[threading.Event] = None,
) -> List[Dict[str, Any]]:
    key = spec["key"]
    name = spec["name"]
    base = spec["base"].rstrip("/")
    per_page = int(spec.get("per_page") or 25)
    hint_type = spec.get("hint_type")
    default_region = spec.get("default_region") or "global_online"
    strict_youth = bool(spec.get("strict_youth_filter"))
    youthop_schema = bool(spec.get("youthop_schema"))

    endpoints: List[Tuple[str, Optional[str]]] = []
    if spec.get("categories"):
        for cat_id, cat_hint in spec["categories"]:
            endpoints.append((
                f"{base}/wp-json/wp/v2/posts?categories={cat_id}&per_page={per_page}&_fields=id,date,link,title,excerpt",
                cat_hint,
            ))
    for p in range(1, int(spec.get("pages") or 1) + 1):
        fields_q = "" if youthop_schema else "&_fields=id,date,link,title,excerpt"
        endpoints.append((f"{base}/wp-json/wp/v2/posts?per_page={per_page}&page={p}{fields_q}", hint_type))

    out: List[Dict[str, Any]] = []
    for url, eff_hint in endpoints:
        if stop_event and stop_event.is_set():
            break
        data = _fetch_json(url, timeout=11.0, stop_event=stop_event)
        if not isinstance(data, list):
            continue
        for row in data:
            if not isinstance(row, dict):
                continue
            if youthop_schema:
                raw_title = row.get("title") or ""
                post_id = row.get("id")
                cat_obj = row.get("category") if isinstance(row.get("category"), dict) else {}
                cat_name = str(cat_obj.get("name") or "")
                cat_link = str(cat_obj.get("link") or "")
                reg_val = row.get("region")
                reg_name = reg_val.get("name", "") if isinstance(reg_val, dict) else str(reg_val or "")
                raw_link = row.get("link") or (
                    f"https://www.youthop.com/?p={post_id}" if post_id else cat_link
                )
                raw_summary = " | ".join(filter(None, [cat_name, reg_name, str(raw_title)]))
                raw_deadline = row.get("deadline") if row.get("has-deadline") else None
                pub_at = ""
            else:
                t_obj = row.get("title")
                raw_title = t_obj.get("rendered", "") if isinstance(t_obj, dict) else str(t_obj or "")
                ex_obj = row.get("excerpt")
                raw_summary = ex_obj.get("rendered", "") if isinstance(ex_obj, dict) else str(ex_obj or "")
                raw_link = str(row.get("link") or "")
                raw_deadline = None
                pub_at = str(row.get("date") or "")[:10]

            rec = _build_opp_record(
                source_key=key,
                source_name=name,
                raw_title=raw_title,
                raw_summary=raw_summary,
                raw_url=raw_link,
                published_at=pub_at,
                raw_deadline=raw_deadline,
                hint_type=eff_hint,
                default_region=default_region,
                strict_youth_filter=strict_youth,
            )
            if rec:
                out.append(rec)
    return out


def _extract_ybox_posts_from_html(html_text: str) -> List[Dict[str, Any]]:
    idx = html_text.find("window.__INITIAL_STATE__")
    if idx < 0:
        return []
    eq = html_text.find("=", idx)
    if eq < 0:
        return []
    try:
        obj, _ = json.JSONDecoder().raw_decode(html_text[eq + 1:].lstrip())
    except Exception:
        return []

    init_posts = (obj.get("app") or {}).get("initialPosts") or {}
    collected: List[Dict[str, Any]] = []
    seen_keys: Set[str] = set()
    for bucket_name in ("NewestPosts", "HighlightPosts", "SelectivePosts", "RecommendedPost30", "RecommendedPost15"):
        bucket = init_posts.get(bucket_name)
        edges = bucket.get("edges") if isinstance(bucket, dict) else bucket
        if not isinstance(edges, list):
            continue
        for post in edges:
            if not isinstance(post, dict):
                continue
            key = str(post.get("_id") or post.get("slug") or "").strip()
            if key and key in seen_keys:
                continue
            if key:
                seen_keys.add(key)
            collected.append(post)
    return collected


def _crawl_ybox_section(
    section_slug: str,
    source_key: str,
    source_name: str,
    hint_type: Optional[str],
    pages: int = 2,
    stop_event: Optional[threading.Event] = None,
) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for p in range(1, pages + 1):
        if stop_event and stop_event.is_set():
            break
        url = f"https://ybox.vn/{section_slug}?page={p}" if p > 1 else f"https://ybox.vn/{section_slug}"
        html_txt = _fetch_text(url, timeout=12.0, stop_event=stop_event)
        if not html_txt:
            continue

        # Map YBox 24-char ObjectId -> full pretty href present in rendered HTML
        id_to_href: Dict[str, str] = {}
        for rel in re.findall(rf'href="(/{re.escape(section_slug)}/[^"?#]+)"', html_txt):
            m_id = re.search(r"([a-f0-9]{24})$", rel)
            if m_id:
                id_to_href.setdefault(m_id.group(1), "https://ybox.vn" + rel)

        posts = _extract_ybox_posts_from_html(html_txt)
        for post in posts:
            post_id = str(post.get("_id") or "").strip()
            slug = str(post.get("slug") or "").strip()
            raw_link = str(post.get("link") or "").strip()
            if raw_link.startswith("/"):
                raw_link = "https://ybox.vn" + raw_link
            post_url = raw_link or id_to_href.get(post_id) or (
                f"https://ybox.vn/{section_slug}/{slug or post_id}" if (slug or post_id) else ""
            )
            if not post_url:
                continue
            raw_title = post.get("title") or post.get("name") or ""
            raw_summary = post.get("summary") or post.get("metaDescription") or ""
            raw_dl = post.get("deadline") or post.get("deadlineNumber")
            rec = _build_opp_record(
                source_key=source_key,
                source_name=source_name,
                raw_title=str(raw_title),
                raw_summary=str(raw_summary),
                raw_url=post_url,
                published_at=str(post.get("publishedAt") or "")[:10],
                raw_deadline=raw_dl,
                hint_type=hint_type,
                default_region="vietnam" if section_slug in ("su-kien", "cuoc-thi") else "global_online",
            )
            if rec:
                out.append(rec)
    return out


def _crawl_youth_com_vn(stop_event: Optional[threading.Event] = None) -> List[Dict[str, Any]]:
    html_txt = _fetch_text("https://youth.com.vn/hoc-bong", timeout=11.0, stop_event=stop_event)
    if not html_txt:
        return []
    out: List[Dict[str, Any]] = []
    seen_u: Set[str] = set()
    for href, inner in re.findall(r'<a[^>]+href="(/posts/[^"?#]+)"[^>]*>(.*?)</a>', html_txt, re.I | re.S):
        full_u = "https://youth.com.vn" + href
        if full_u in seen_u:
            continue
        title = _clean_text(inner)
        if len(title) < 14:
            continue
        seen_u.add(full_u)
        rec = _build_opp_record(
            source_key="youth_com_vn",
            source_name="Youth+ Vietnam",
            raw_title=title,
            raw_summary=title,
            raw_url=full_u,
            hint_type="scholarship",
            default_region="global_online",
        )
        if rec:
            out.append(rec)
    return out


def _title_fingerprint(title: str) -> str:
    return re.sub(r"[^a-z0-9\u00c0-\u1ef9]+", "", title.lower())[:90]


def save_youth_dataset(payload: Dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp_json = YOUTH_JSON_FILE.with_suffix(".json.tmp")
    tmp_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp_json, YOUTH_JSON_FILE)

    tmp_js = YOUTH_JS_FILE.with_suffix(".js.tmp")
    js_body = f"window.__YOUTH_OPPS_DATA__ = {json.dumps(payload, ensure_ascii=False)};\n"
    tmp_js.write_text(js_body, encoding="utf-8")
    os.replace(tmp_js, YOUTH_JS_FILE)


def load_youth_tracker() -> Dict[str, Dict[str, Any]]:
    with TRACKER_LOCK:
        if not YOUTH_TRACKER_FILE.is_file():
            return {}
        try:
            raw = json.loads(YOUTH_TRACKER_FILE.read_text(encoding="utf-8"))
            return dict(raw) if isinstance(raw, dict) else {}
        except Exception:
            return {}


def update_youth_tracker(opp_id: str, status: str, note: str = "") -> Dict[str, Any]:
    oid = str(opp_id or "").strip()
    st = str(status or "").strip().lower()
    if not oid:
        return {"ok": False, "error": "Thiếu ID cơ hội."}
    if st not in VALID_TRACK_STATUSES:
        return {"ok": False, "error": f"Trạng thái không hợp lệ: {st}"}

    with TRACKER_LOCK:
        tracker = load_youth_tracker()
        if st in ("", "none") and not note.strip():
            tracker.pop(oid, None)
        else:
            tracker[oid] = {
                "status": "" if st == "none" else st,
                "note": str(note or "").strip()[:500],
                "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            }
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        tmp = YOUTH_TRACKER_FILE.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(tracker, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, YOUTH_TRACKER_FILE)
        return {"ok": True, "id": oid, "entry": tracker.get(oid), "tracker": tracker}


def crawl_youth_opportunities(
    progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
    stop_event: Optional[threading.Event] = None,
) -> Dict[str, Any]:
    """Run parallel crawl across 17 student/youth scholarship & exchange feeds and persist result."""
    t0 = time.monotonic()
    tasks: List[Tuple[str, str, Callable[[], List[Dict[str, Any]]]]] = []

    for spec in WP_SOURCES:
        tasks.append((
            spec["key"],
            spec["name"],
            lambda s=spec: _crawl_wp_source(s, stop_event=stop_event),
        ))

    tasks.extend([
        ("ybox_hocbong", "YBox Học Bổng", lambda: _crawl_ybox_section("hoc-bong", "ybox_hocbong", "YBox Học Bổng", "scholarship", pages=2, stop_event=stop_event)),
        ("ybox_sukien", "YBox Sự Kiện & Hội Thảo", lambda: _crawl_ybox_section("su-kien", "ybox_sukien", "YBox Sự Kiện & Hội Thảo", "training", pages=2, stop_event=stop_event)),
        ("ybox_cuocthi", "YBox Cuộc Thi & Grants", lambda: _crawl_ybox_section("cuoc-thi", "ybox_cuocthi", "YBox Cuộc Thi & Grants", "competition", pages=2, stop_event=stop_event)),
        ("youth_com_vn", "Youth+ Vietnam", lambda: _crawl_youth_com_vn(stop_event=stop_event)),
    ])

    sources_status: Dict[str, Dict[str, Any]] = {
        k: {"key": k, "label": label, "status": "running", "count": 0}
        for k, label, _ in tasks
    }
    raw_items: List[Dict[str, Any]] = []
    done_count = 0
    total_tasks = len(tasks)

    def _emit(phase: str) -> None:
        if progress_cb:
            progress_cb({
                "phase": phase,
                "tasks_done": done_count,
                "tasks_total": total_tasks,
                "raw_scanned": len(raw_items),
                "elapsed_sec": round(time.monotonic() - t0, 1),
                "sources_status": dict(sources_status),
            })

    _emit(f"Đang quét song song {total_tasks} nguồn Học Bổng, Trao Đổi & Hội Nghị Thanh Niên...")

    with ThreadPoolExecutor(max_workers=10) as ex:
        fut_map = {ex.submit(fn): (k, label) for k, label, fn in tasks}
        for fut in as_completed(fut_map):
            k, label = fut_map[fut]
            try:
                res_list = fut.result() or []
            except Exception:
                res_list = []
            raw_items.extend(res_list)
            sources_status[k] = {"key": k, "label": label, "status": "done", "count": len(res_list)}
            done_count += 1
            _emit(f"Đã quét {done_count}/{total_tasks} nguồn ({len(raw_items)} cơ hội thô)...")

    # Deduplicate strictly by URL and title fingerprint, keeping higher fit_score / richer entry
    raw_items.sort(key=lambda r: (
        1 if r.get("deadline") else 0,
        1 if r.get("funding_level") == "fully_funded" else 0,
        int(r.get("fit_score") or 0),
        str(r.get("published_at") or ""),
    ), reverse=True)

    seen_urls: Set[str] = set()
    seen_titles: Set[str] = set()
    clean_opps: List[Dict[str, Any]] = []
    for item in raw_items:
        u = str(item.get("apply_url") or "")
        fp = _title_fingerprint(str(item.get("title") or ""))
        if u in seen_urls or (fp and fp in seen_titles):
            continue
        seen_urls.add(u)
        if fp:
            seen_titles.add(fp)
        clean_opps.append(item)

    clean_opps.sort(key=lambda r: (
        int(r.get("fit_score") or 0),
        str(r.get("published_at") or ""),
    ), reverse=True)

    by_type: Dict[str, int] = {}
    by_funding: Dict[str, int] = {}
    by_region: Dict[str, int] = {}
    by_source: Dict[str, int] = {}
    for item in clean_opps:
        by_type[item["opp_type"]] = by_type.get(item["opp_type"], 0) + 1
        by_funding[item["funding_level"]] = by_funding.get(item["funding_level"], 0) + 1
        by_region[item["region"]] = by_region.get(item["region"], 0) + 1
        by_source[item["source"]] = by_source.get(item["source"], 0) + 1

    payload: Dict[str, Any] = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "stopped": bool(stop_event and stop_event.is_set()),
        "elapsed_sec": round(time.monotonic() - t0, 1),
        "total": len(clean_opps),
        "stats": {
            "total": len(clean_opps),
            "raw_scanned": len(raw_items),
            "duplicates_removed": len(raw_items) - len(clean_opps),
            "sources_total": total_tasks,
            "by_type": by_type,
            "by_funding": by_funding,
            "by_region": by_region,
            "by_source": by_source,
        },
        "sources_status": sources_status,
        "opportunities": clean_opps,
    }
    save_youth_dataset(payload)
    return payload


if __name__ == "__main__":
    res = crawl_youth_opportunities()
    print(f"Crawled {res['total']} clean opportunities (raw={res['stats']['raw_scanned']}) in {res['elapsed_sec']}s")
    print("By type:", json.dumps(res["stats"]["by_type"], ensure_ascii=False))
    print("By funding:", json.dumps(res["stats"]["by_funding"], ensure_ascii=False))
    print("By source:", json.dumps(res["stats"]["by_source"], ensure_ascii=False))
