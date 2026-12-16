#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Parallel Multi-Platform Vietnamese Job Crawler for Nguyen Tran Tien Phuc.

Crawls 13 additional live Vietnamese job platforms in parallel alongside
Việc Làm Tốt (Chợ Tốt), extracts verified HR emails & Zalo/phone contacts,
detects Part-Time roles accurately, and normalizes all records into the
unified Việc Làm Tốt + VN Hub schema:
  1. CareerLink.vn
  2. Vieclam24h.vn / Timviecnhanh.com (via __NEXT_DATA__ JSON)
  3. ViecNgay.vn (via post sitemaps + job detail pages)
  4. Timviec365.vn (via HCM / student / category pages + JSON-LD)
  5. VietnamWorks.com (via public job-search POST JSON API)
  6. 123job.vn (high HR email yield)
  7. Lamthem.Hoteljob.vn (part-time & shift jobs with direct email/phone)
  8. Hoteljob.vn (hospitality office/reception/events/sales)
  9. Vieclam88.vn (high HR email & phone yield)
 10. Vieclam123.vn
 11. Job3s.ai
 12. YBox.vn (high intern / part-time / startup email & Zalo yield)
 13. LinkedIn VN (vn.linkedin.com guest API)

Pure Python stdlib only. Never attempts to bypass CAPTCHAs or access controls.
"""

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError, as_completed
from datetime import datetime
import gzip
import html
import json
import re
import ssl
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
import urllib.error
import urllib.parse
import urllib.request

import email_hygiene
import scraper

SSL_CTX = ssl.create_default_context()

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json,*/*;q=0.8",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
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

PART_TIME_RE = re.compile(
    r"(?:part[\s\-_]*time|parttime|bán\s*thời\s*gian|làm\s*thêm|bán\s*tg|thời\s*vụ|"
    r"ca\s*gãy|ca\s*linh\s*hoạt|linh\s*hoạt\s*ca|ca\s*sáng|ca\s*chiều|ca\s*tối|"
    r"cuối\s*tuần|theo\s*giờ|\d{2,3}\s*k\s*\/\s*(?:h|giờ)|[3-6]\s*(?:h|giờ|tiếng)\s*\/\s*ngày|"
    r"xoay\s*ca|sinh\s*viên\s*làm|ctv\b|cộng\s*tác\s*viên)",
    re.I,
)

FULL_TIME_ONLY_RE = re.compile(
    r"(?:full[\s\-_]*time|toàn\s*thời\s*gian|giờ\s*hành\s*chính)",
    re.I,
)

VN_SPAM_EXCLUDE_RE = re.compile(
    r"(?:nhà\s*cái|cá\s*độ|cá\s*cược|8xbet|hi88|kubet|789bet|jun88|new88|mb66|f8bet|"
    r"shbet|okvip|texas\s*holdem|poker|slot\s*game|xổ\s*số|lô\s*đề|casino|đá\s*gà|"
    r"bắn\s*cá|rút\s*tiền\s*nhanh|thám\s*tử)",
    re.I,
)

TITLE_HARD_EXCLUDE_RE = re.compile(
    r"(?:phụ bếp|đầu bếp|bếp chính|bếp á|bếp âu|nấu ăn|rửa chén|rửa bát|tạp vụ|"
    r"bảo vệ|giữ xe|trông xe|vệ sĩ|tài xế|lái xe|phụ xe|shipper|giao hàng|bốc xếp|"
    r"công nhân|lao động phổ thông|lđpt|thợ hàn|thợ may|công nhân may|thợ điện|"
    r"thợ mộc|thợ cơ khí|thợ tiện|thợ phay|thợ xây|thợ hồ|phu hồ|sơn nước|"
    r"sửa xe|rửa xe|chà nhám|lắp đặt máy lạnh|điện lạnh|điện nước|cân hóa chất|"
    r"nhuộm|chế biến|nướng bánh|giúp việc|vệ sinh công nghiệp|dọn nhà|buồng phòng|"
    r"kỹ thuật viên spa|massage|làm nail|cắt tóc|gội đầu|bảo mẫu|giữ trẻ|điều dưỡng|"
    r"y tá|bác sĩ|dược sĩ|karaoke|quán nhậu|bia ôm|beer club|tiếp viên|pha chế|barista|"
    r"hủ tiếu|bún bò|phở|cơm tấm|bánh mì|gà rán|"
    r"autocad|solidworks|revit|cnc|khuôn mẫu|bảo trì máy|vận hành máy|"
    r"giặt là|trông coi|vệ sinh|thợ sửa)",
    re.I,
)

BODY_BLUE_COLLAR_RE = re.compile(
    r"(?:tuyển phụ bếp|tuyển đầu bếp|tuyển tạp vụ|tuyển bảo vệ|tuyển tài xế|"
    r"tuyển shipper|giao hàng xe máy|giao nước|tuyển công nhân|lao động phổ thông|"
    r"tuyển nam nữ lđpt|thợ hàn|thợ may|thợ mộc|thợ xây|phu hồ|bốc xếp hàng|"
    r"dọn dẹp vệ sinh|giúp việc nhà|phục vụ quán nhậu|phục vụ karaoke|rửa xe|chà nhám|"
    r"bảo trì điện nước|spa kỹ thuật)",
    re.I,
)

SENIOR_EXCLUDE_RE = re.compile(
    r"\b(?:giám đốc|phó giám đốc|trưởng phòng|phó phòng|quản lý nhà hàng|"
    r"quản lý cửa hàng|cửa hàng trưởng|bếp trưởng|tổ trưởng|chỉ huy trưởng|"
    r"kế toán trưởng|kiểm toán trưởng|senior|principal|director|head of|"
    r"kỹ sư phần mềm|lập trình viên senior|full[- ]?stack|backend|frontend|"
    r"devops|embedded|plc|kỹ sư)\b",
    re.I,
)

SENIOR_OVERRIDE_RE = re.compile(
    r"\b(?:thực tập|intern|trợ lý|phụ tá|cộng tác viên|ctv)\b",
    re.I,
)

HCMC_LOC_RE = re.compile(
    r"(?:hồ chí minh|tp\.?\s*hcm|hcmc|sài gòn|saigon|thủ đức|quận\s*\d+|"
    r"bình thạnh|tân bình|phú nhuận|gò vấp|tân phú|bình tân|bình chánh|nhà bè|hóc môn|củ chi)",
    re.I,
)

REMOTE_HINT_RE = re.compile(
    r"(?:remote|online|tại nhà|toàn quốc|wfh|work from home|làm qua mạng)",
    re.I,
)

OTHER_PROVINCE_RE = re.compile(
    r"(?:hà nội|hanoi|đà nẵng|hải phòng|cần thơ|bình dương|đồng nai|long an|"
    r"bắc ninh|bắc giang|hải dương|hưng yên|vĩnh phúc|thái nguyên|quảng ninh|"
    r"thanh hóa|nghệ an|huế|khánh hòa|nha trang|lâm đồng|đà lạt|vũng tàu|"
    r"bà rịa|tây ninh|tiền giang|bến tre|vĩnh long|an giang|kiên giang|phú quốc|"
    r"gia lai|đắk lắk|bình định|quy nhơn|phú yên|quảng nam|quảng ngãi|"
    r"thái bình|nam định|ninh bình|hòa bình|sóc trăng|bạc liêu|cà mau|trà vinh|"
    r"hậu giang|đồng tháp|bình phước|bình thuận|ninh thuận|kon tum|lào cai|sơn la|"
    r"tuyên quang|phú thọ|yên bái|điện biên|lai châu|hà giang|cao bằng|bắc kạn|lạng sơn|quảng bình|quảng trị|hà tĩnh)",
    re.I,
)

# Platform customer support / footer hotlines that are NOT employer HR numbers
PLATFORM_HOTLINE_NUMBERS: Set[str] = {
    "02473092424", "02873092424", "02436366699", "02838226060",
    "0981920999", "0906289618", "02871091234", "02471091234",
    "0869154226", "0945314548", "0588747489", "0981509188",
    "0919490330", "0973067853", "0963936060", "0961469398",
    "0989340342",
}

OTHER_PROVINCE_SLUG_RE = re.compile(
    r"(?:ha-noi|hanoi|nam-tu-liem|bac-tu-liem|ha-dong|cau-giay|ba-dinh|hoan-kiem|"
    r"dong-da|hai-ba-trung|long-bien|thanh-xuan|hoang-mai|tay-ho|da-nang|hai-phong|"
    r"can-tho|binh-duong|dong-nai|bien-hoa|long-an|vung-tau|ba-ria|tien-giang|tay-ninh|"
    r"bac-ninh|bac-giang|hung-yen|hai-duong|vinh-phuc|thai-nguyen|quang-ninh|khanh-hoa|"
    r"nha-trang|lam-dong|da-lat|nghe-an|thanh-hoa|hue|binh-dinh|quy-nhon|an-giang|"
    r"kien-giang|phu-quoc|dak-lak|gia-lai|binh-thuan|thai-binh|nam-dinh|ninh-binh|"
    r"dong-thap|ben-tre|vinh-long|tra-vinh|soc-trang|ca-mau|bac-lieu|binh-phuoc|"
    r"quang-nam|quang-ngai|phu-yen|ha-tinh|quang-binh|quang-tri|lao-cai|son-la|phu-tho|"
    r"hoa-binh|lang-son|tuyen-quang|yen-bai|ninh-thuan|kon-tum|hau-giang|dien-bien|"
    r"lai-chau|ha-giang|cao-bang|bac-kan)",
    re.I,
)

HCMC_SLUG_RE = re.compile(
    r"(?:ho-chi-minh|tp-hcm|tphcm|hcm|sai-gon|saigon|thu-duc|binh-thanh|tan-binh|"
    r"phu-nhuan|go-vap|tan-phu|binh-tan|binh-chanh|nha-be|hoc-mon|cu-chi|"
    r"quan-1\b|quan-2\b|quan-3\b|quan-4\b|quan-5\b|quan-6\b|quan-7\b|quan-8\b|"
    r"quan-9\b|quan-10\b|quan-11\b|quan-12\b)",
    re.I,
)


def detect_is_part_time(
    title: str,
    work_mode: str = "",
    contract_type_id: int = 0,
    desc_intro: str = "",
    tags: Optional[List[str]] = None,
) -> bool:
    """Detect reliably whether a job is Part-Time / Casual / Seasonal / CTV."""
    try:
        ct_num = int(contract_type_id or 0)
    except Exception:
        ct_num = 0
    if ct_num in (2, 3):
        return True
    tags_txt = " ".join(str(x) for x in (tags or []) if x)
    hay = f"{title} {work_mode} {tags_txt} {str(desc_intro or '')[:320]}"
    return bool(PART_TIME_RE.search(hay))


def clean_html(raw: str) -> str:
    """Convert raw HTML fragment to readable plain text cleanly."""
    if not raw:
        return ""
    txt = str(raw)
    txt = re.sub(r"(?is)<!--.*?-->", " ", txt)
    txt = re.sub(r"(?is)<(script|style|noscript|svg).*?>.*?</\1>", " ", txt)
    txt = re.sub(r"(?i)<(?:br|p|div|li|tr|h[1-6])[^>]*>", "\n", txt)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = html.unescape(txt)
    txt = re.sub(r"\r\n?", "\n", txt)
    txt = re.sub(r"[ \t]+", " ", txt)
    txt = re.sub(r"\n{3,}", "\n\n", txt)
    return txt.strip()


def extract_jobposting_ld(html_text: str) -> Optional[Dict[str, Any]]:
    """Extract the first JSON-LD object with @type == JobPosting from HTML."""
    if not html_text:
        return None
    blocks = re.findall(
        r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html_text,
        re.I | re.S,
    )
    for raw_block in blocks:
        raw_block = raw_block.strip()
        if "JobPosting" not in raw_block:
            continue
        try:
            parsed = json.loads(raw_block, strict=False)
        except Exception:
            continue
        queue: List[Any] = [parsed]
        while queue:
            cur = queue.pop(0)
            if isinstance(cur, list):
                queue.extend(cur)
            elif isinstance(cur, dict):
                tp = cur.get("@type")
                if isinstance(tp, list) and any("JobPosting" in str(x) for x in tp):
                    return cur
                if "JobPosting" in str(tp or ""):
                    return cur
                if "@graph" in cur:
                    queue.append(cur["@graph"])
    return None


def strip_page_chrome(raw_html: str) -> str:
    """Remove header, footer, nav, and aside chrome before extracting body/contact text."""
    if not raw_html:
        return ""
    stripped = re.sub(
        r"(?is)<(?:header|footer|nav|aside)\b[^>]*>.*?</(?:header|footer|nav|aside)>",
        " ",
        str(raw_html),
    )
    return clean_html(stripped)


def _is_cf_or_captcha(raw: str) -> bool:
    low = (raw or "")[:12000].lower()
    return any(
        sig in low
        for sig in (
            "cf-turnstile",
            "just a moment",
            "attention required! | cloudflare",
            "challenge-platform",
            "không phải robot",
            "xác nhận bạn không phải",
            "verify you are human",
            "recaptcha",
            "hcaptcha",
        )
    )


def fetch_text(
    url: str,
    headers: Optional[Dict[str, str]] = None,
    timeout: int = 8,
    post_json: Optional[Any] = None,
    stop_event: Optional[threading.Event] = None,
    deadline: Optional[float] = None,
    max_attempts: int = 2,
) -> str:
    """Fetch HTTP text/JSON/gzip politely using pure stdlib; stops cleanly on 403/404, CAPTCHA, or deadline."""
    hdrs = dict(DEFAULT_HEADERS)
    if headers:
        hdrs.update(headers)
    data_bytes = None
    method = "GET"
    if post_json is not None:
        data_bytes = json.dumps(post_json).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
        hdrs["Accept"] = "application/json"
        method = "POST"

    attempts = max(1, int(max_attempts or 1))
    for attempt in range(attempts):
        if stop_event and stop_event.is_set():
            return ""
        if deadline is not None and time.monotonic() >= deadline:
            return ""
        req_timeout = timeout
        if deadline is not None:
            rem = deadline - time.monotonic()
            if rem <= 0.5:
                return ""
            req_timeout = min(timeout, max(1.5, rem))
        try:
            req = urllib.request.Request(url, data=data_bytes, headers=hdrs, method=method)
            with urllib.request.urlopen(req, timeout=req_timeout, context=SSL_CTX) as resp:
                raw_bytes = resp.read()
                if raw_bytes[:2] == b"\x1f\x8b":
                    try:
                        raw_bytes = gzip.decompress(raw_bytes)
                    except Exception:
                        pass
                raw = raw_bytes.decode("utf-8", errors="ignore")
                if _is_cf_or_captcha(raw):
                    return ""
                return raw
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403, 404, 410):
                return ""
            if exc.code in (429, 500, 502, 503, 504) and attempt < attempts - 1:
                if deadline is not None and time.monotonic() + 0.6 >= deadline:
                    return ""
                time.sleep(0.5 * (attempt + 1))
                continue
            return ""
        except Exception:
            if attempt >= attempts - 1:
                return ""
            if deadline is not None and time.monotonic() + 0.5 >= deadline:
                return ""
            time.sleep(0.4 * (attempt + 1))
    return ""


def _extract_matched_skills(subject: str, body: str, cat: str) -> List[str]:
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


def _format_ld_salary(ld: Optional[Dict[str, Any]]) -> str:
    if not isinstance(ld, dict):
        return ""
    bs = ld.get("baseSalary")
    if not isinstance(bs, dict):
        return ""
    val = bs.get("value")
    cur = str(bs.get("currency") or "VNĐ")
    if isinstance(val, dict):
        mn = val.get("minValue")
        mx = val.get("maxValue")
        exact = val.get("value")
        try:
            if mn and mx:
                return f"{int(float(mn)):,} - {int(float(mx)):,} {cur}".replace(",", ".")
            if mn:
                return f"Từ {int(float(mn)):,} {cur}".replace(",", ".")
            if exact:
                return f"{int(float(exact)):,} {cur}".replace(",", ".")
        except Exception:
            pass
    elif isinstance(val, (int, float, str)) and str(val).strip():
        return f"{val} {cur}"
    return ""


def _format_ld_location(ld: Optional[Dict[str, Any]]) -> str:
    if not isinstance(ld, dict):
        return ""
    jl = ld.get("jobLocation")
    if isinstance(jl, list) and jl:
        jl = jl[0]
    if isinstance(jl, dict):
        addr = jl.get("address")
        if isinstance(addr, dict):
            parts = [
                str(addr.get("addressLocality") or "").strip(),
                str(addr.get("addressRegion") or "").strip(),
            ]
            joined = ", ".join([p for p in parts if p and p.lower() not in ("vn", "vietnam")])
            if joined:
                return joined
            street = str(addr.get("streetAddress") or "").strip()
            if street:
                return street[:64]
        elif isinstance(addr, str) and addr.strip():
            return addr.strip()[:64]
    return ""


def _compute_contract_and_work_mode(
    title: str,
    body: str,
    emp_type_raw: str,
    is_hcmc: bool,
    is_remote: bool,
    default_ct: int = 1,
) -> Tuple[int, str, str]:
    hay = f"{title} {emp_type_raw} {body[:320]}".lower()
    if is_remote or REMOTE_HINT_RE.search(hay):
        if PART_TIME_RE.search(hay):
            return 2, "Bán thời gian", "Part-time / Remote"
        return 5, "Làm tại nhà / Sản phẩm", "Remote / Làm tại nhà"
    if any(k in hay for k in ("thực tập", "intern", "trainee")):
        return 7, "Thực tập / Dự án", "Thực tập TP.HCM" if is_hcmc else "Thực tập / Dự án"
    if any(k in hay for k in ("sự kiện", "thời vụ", "pg", "pb", "roadshow", "event", "lương ngày")):
        return 3, "Thời vụ", "Sự kiện / Thời vụ"
    if default_ct == 2 or PART_TIME_RE.search(hay) or "part" in emp_type_raw.lower():
        return 2, "Bán thời gian", "Part-time TP.HCM" if is_hcmc else "Bán thời gian"
    if default_ct == 6 or "theo ca" in hay or "xoay ca" in hay:
        return 6, "Làm theo ca", "Làm theo ca"
    return 1, "Toàn thời gian", "Toàn thời gian"


def build_vn_job_record(
    *,
    platform_key: str,
    source_name: str,
    external_id: str,
    title: str,
    company: str,
    apply_url: str,
    location: str = "",
    salary: str = "",
    desc: str = "",
    raw_contact_text: str = "",
    explicit_email: str = "",
    explicit_phone: str = "",
    pub_date: str = "",
    emp_type_raw: str = "",
    default_ct: int = 1,
    scope: str = "hcmc_and_remote",
    tags: Optional[List[str]] = None,
    list_ts: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    """
    Validate, filter, contact-extract, and normalize a job from any Vietnamese
    job board into the exact unified schema consumed by Vieclamtot + VN tab.
    """
    subj = re.sub(r"\s+", " ", html.unescape(str(title or ""))).strip()
    if len(subj) < 5:
        return None
    body = html.unescape(str(desc or "")).strip()
    body_intro = body[:400]

    # 1. Spam, manual-labor, and senior-tech bans
    if VN_SPAM_EXCLUDE_RE.search(f"{subj} {body_intro}"):
        return None
    if TITLE_HARD_EXCLUDE_RE.search(subj) or BODY_BLUE_COLLAR_RE.search(body_intro):
        return None
    if SENIOR_EXCLUDE_RE.search(subj) and not SENIOR_OVERRIDE_RE.search(subj):
        return None

    clean_url = email_hygiene.normalize_job_url(apply_url)
    if not clean_url:
        return None

    # 2. Extract HR email & VN phone/Zalo safely
    # Email scanning may inspect raw_contact_text (guarded by email_hygiene),
    # whereas phone extraction ONLY scans explicit_phone and job description body
    # to avoid picking up portal footer support hotlines.
    contact_hay = f"{subj}\n{body}\n{raw_contact_text}"
    raw_email = (explicit_email or "").strip()
    if raw_email:
        v_ex = email_hygiene.validate_email_for_send(raw_email, check_mx=False)
        if not v_ex["ok"]:
            raw_email = ""
    if not raw_email:
        raw_email = email_hygiene.extract_hiring_email(contact_hay)

    phone, zalo_url = ("", "")
    if explicit_phone and "*" not in explicit_phone:
        phone, zalo_url = email_hygiene.extract_vn_phone_zalo(explicit_phone)
    if not phone:
        phone, zalo_url = email_hygiene.extract_vn_phone_zalo(f"{subj}\n{body}")
    if phone in PLATFORM_HOTLINE_NUMBERS:
        phone, zalo_url = "", ""

    # 3. Scope check (TP.HCM + Remote/Online when scope == 'hcmc_and_remote')
    loc_raw = re.sub(r"\s+", " ", html.unescape(str(location or ""))).strip()
    loc_check_text = f"{loc_raw} {subj} {body[:260]}"
    is_hcmc = bool(HCMC_LOC_RE.search(loc_check_text))
    is_remote = bool(REMOTE_HINT_RE.search(f"{loc_raw} {subj} {body[:220]}"))
    is_other_prov = bool(OTHER_PROVINCE_RE.search(loc_raw or subj))

    if scope == "hcmc_and_remote":
        if not (is_hcmc or is_remote):
            if is_other_prov:
                return None
            # Generic / blank location: keep ONLY if it has direct HR email/Zalo or part-time signal
            if not (raw_email or phone or PART_TIME_RE.search(f"{subj} {body[:240]}")):
                return None

    if is_hcmc and not loc_raw:
        loc_str = "TP.HCM"
    elif is_hcmc and "hồ chí minh" not in loc_raw.lower() and "hcm" not in loc_raw.lower():
        loc_str = f"TP.HCM ({loc_raw})"
    else:
        loc_str = loc_raw or ("Remote / Toàn quốc" if is_remote else "Việt Nam")

    # 4. Contract type, work_mode, part-time detection & domain classification
    ct_id, ct_name, work_mode = _compute_contract_and_work_mode(
        subj, body, emp_type_raw, is_hcmc, is_remote, default_ct=default_ct
    )
    is_pt = detect_is_part_time(subj, work_mode, ct_id, body[:320], tags)
    if is_pt and ct_id == 1:
        ct_id = 2
        ct_name = "Bán thời gian"
        if work_mode == "Toàn thời gian":
            work_mode = "Part-time TP.HCM" if is_hcmc else "Bán thời gian"

    cat = scraper.classify_live_job(subj, body, list(tags or [source_name]))
    if cat == "zalo_phone":
        cat = "assistant_ops"
    matched_skills = _extract_matched_skills(subj, body, cat)

    # Fit score & 5 dimensions
    score = 73
    sl = subj.lower()
    hay_l = f"{sl} {body[:500].lower()}"
    if is_pt or ct_id in (2, 3, 5, 7):
        score += 6
    if is_hcmc or is_remote:
        score += 4
    if any(k in sl for k in ("thực tập", "intern", "part-time", "part time", "bán thời gian", "thời vụ", "ctv", "cộng tác viên", "online", "remote", "sinh viên", "không cần kinh nghiệm", "ko cần kn")):
        score += 5
    if any(k in hay_l for k in ("excel", "word", "văn phòng", "nhân sự", "marketing", "data", "tiếng anh", "ielts", "tài chính", "chứng khoán", "sự kiện", "gia sư", "trợ giảng", "ai", "video")):
        score += 4
    score += min(4, len(matched_skills))
    if raw_email:
        score += 2
    elif phone or zalo_url:
        score += 1
    fit_score = max(68, min(97, score))

    dims = {
        "UEH & Kiến thức ngành": min(98, fit_score + (2 if cat in ("stock", "finance", "business_sales", "sales_esg", "hr_talent") else -1)),
        "Ngoại ngữ IELTS 6.0": min(97, fit_score + (2 if any(k in hay_l for k in ("tiếng anh", "ielts", "english", "quốc tế", "remote")) else -2)),
        "Tin học & Data (MOS/SQL)": min(98, fit_score + (2 if any(k in hay_l for k in ("excel", "word", "data", "nhập liệu", "kế toán", "báo cáo", "văn phòng")) else -2)),
        "Kinh nghiệm CLB & Sự kiện": min(97, fit_score + (3 if cat in ("hr_talent", "event_seasonal", "tutor_ta", "admissions_sale") else -2)),
        "Tự động hóa AI": min(98, fit_score + (3 if cat in ("ai_vibe", "marketing_content", "freelance_gig") else -3)),
    }

    comp = re.sub(r"\s+", " ", html.unescape(str(company or f"Nhà tuyển dụng {source_name}"))).strip()[:64] or f"Nhà tuyển dụng {source_name}"
    sal = re.sub(r"\s+", " ", html.unescape(str(salary or ""))).strip()[:44] or "Thỏa thuận"

    clean_body = re.sub(r"\r\n?", "\n", body)
    clean_body = re.sub(r"[ \t]+", " ", clean_body)
    clean_body = re.sub(r"\n{3,}", "\n\n", clean_body).strip()
    summary = re.sub(r"\s+", " ", clean_body).strip()
    if len(summary) > 420:
        summary = summary[:417] + "..."

    pub_str = str(pub_date or "").strip()[:10]
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", pub_str):
        pub_str = datetime.now().strftime("%Y-%m-%d")

    ts_val = int(list_ts or int(time.time() * 1000))
    safe_ext = re.sub(r"[^A-Za-z0-9_\-]", "", str(external_id))[:48]
    if not safe_ext:
        safe_ext = str(abs(hash(clean_url)) % 10_000_000_000)

    tag_list = [source_name, ct_name] + [str(t)[:24] for t in (tags or []) if t][:2] + matched_skills[:1]

    return {
        "id": f"{platform_key}_{safe_ext}",
        "list_id": safe_ext,
        "title": subj[:110],
        "company": comp,
        "category": cat,
        "job_type_id": 0,
        "job_type_name": source_name,
        "contract_type_id": ct_id,
        "contract_type_name": ct_name,
        "is_part_time": bool(is_pt),
        "market": "Vietnam",
        "location": loc_str[:64],
        "region_name": "TP. Hồ Chí Minh" if is_hcmc else loc_str[:32],
        "area_name": "",
        "work_mode": work_mode,
        "salary": sal,
        "source": source_name,
        "source_platform": platform_key,
        "apply_url": clean_url,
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
        "tags": tag_list[:4],
        "published_at": pub_str,
        "list_time": ts_val,
        "summary": summary or subj,
        "full_desc": clean_body[:1500] or subj,
        "matched_evidence": [
            "UEH Song ngành Chứng khoán & Kinh doanh QT • IELTS 6.0 • MOS Expert • Google Data Analytics",
            f"Phù hợp kỹ năng: {', '.join(matched_skills)}",
        ],
        "honest_gap": f"Tin thực tế từ {source_name}; kiểm tra kỹ địa điểm, ca làm và mức lương trước khi ứng tuyển.",
        "recruiter_critique": [
            f"Nguồn {source_name}: {ct_name} • Khu vực: {loc_str[:48]}."
        ],
        "is_vieclamtot": True,
        "is_hr_hunt": False,
    }


def _prioritize_urls(urls: List[str]) -> List[str]:
    def _score(u: str) -> int:
        ul = u.lower()
        s = 0
        if any(k in ul for k in ("part-time", "parttime", "ban-thoi-gian", "lam-them", "thoi-vu")):
            s += 5
        if any(k in ul for k in ("ho-chi-minh", "hcm", "tp-hcm", "sai-gon")):
            s += 4
        if any(k in ul for k in ("thuc-tap", "intern", "marketing", "nhan-su", "hr", "tai-chinh", "ke-toan", "tro-ly", "hanh-chinh", "cskh", "kinh-doanh", "gia-su", "su-kien")):
            s += 3
        if any(k in ul for k in ("online", "remote", "ctv", "cong-tac-vien")):
            s += 3
        return s

    return sorted(urls, key=_score, reverse=True)


_CAREERLINK_ACRONYMS: Dict[str, str] = {
    "hcm": "HCM", "tphcm": "TP.HCM", "tp": "TP.", "hr": "HR", "cskh": "CSKH",
    "ctv": "CTV", "it": "IT", "ai": "AI", "qa": "QA", "qc": "QC", "b2b": "B2B",
    "b2c": "B2C", "pr": "PR", "seo": "SEO", "mkt": "MKT", "fb": "F&B", "cv": "CV",
    "ielts": "IELTS", "kpi": "KPI", "crm": "CRM", "erp": "ERP", "c&b": "C&B",
    "cb": "C&B", "telesales": "Telesales", "parttime": "Part-time", "mc": "MC",
    "pg": "PG", "pb": "PB", "kol": "KOL", "koc": "KOC", "esg": "ESG",
}

_CAREERLINK_BLUE_COLLAR_SLUG_RE = re.compile(
    r"(?:phu-bep|dau-bep|tap-vu|bao-ve|tai-xe|lai-xe|shipper|cong-nhan|tho-han|"
    r"tho-may|tho-dien|tho-co-khi|tho-xay|giup-viec|buong-phong|spa|massage|"
    r"cat-toc|barista|pha-che|ky-su|lap-trinh|developer|autocad|cnc|bac-si|"
    r"dieu-duong|duoc-si)",
    re.I,
)


def _title_from_careerlink_slug(slug: str) -> str:
    txt = str(slug or "").replace("-.-", " ").replace(".-", " ")
    tokens = [t for t in re.split(r"[-_]+", txt) if t]
    words: List[str] = []
    for tok in tokens:
        low = tok.lower()
        if low in _CAREERLINK_ACRONYMS:
            words.append(_CAREERLINK_ACRONYMS[low])
        elif tok.isupper() and len(tok) <= 4:
            words.append(tok)
        else:
            words.append(tok.capitalize())
    title = " ".join(words)
    title = re.sub(r"\bTP\.\s*HCM\b", "TP.HCM", title, flags=re.I)
    title = re.sub(r"\bHo Chi Minh\b", "Hồ Chí Minh", title, flags=re.I)
    title = re.sub(r"\bPart Time\b", "Part-time", title, flags=re.I)
    title = re.sub(r"\bBan Thoi Gian\b", "Bán thời gian", title, flags=re.I)
    title = re.sub(r"\bThuc Tap\b", "Thực tập", title, flags=re.I)
    title = re.sub(r"\bCong Tac Vien\b", "Cộng tác viên", title, flags=re.I)
    title = re.sub(r"\bNhan Vien\b", "Nhân viên", title, flags=re.I)
    title = re.sub(r"\bChuyen Vien\b", "Chuyên viên", title, flags=re.I)
    title = re.sub(r"\bKinh Doanh\b", "Kinh doanh", title, flags=re.I)
    title = re.sub(r"\bKe Toan\b", "Kế toán", title, flags=re.I)
    title = re.sub(r"\bNhan Su\b", "Nhân sự", title, flags=re.I)
    title = re.sub(r"\bHanh Chinh\b", "Hành chính", title, flags=re.I)
    title = re.sub(r"\bVan Phong\b", "Văn phòng", title, flags=re.I)
    title = re.sub(r"\bTro Ly\b", "Trợ lý", title, flags=re.I)
    title = re.sub(r"\bTu Van\b", "Tư vấn", title, flags=re.I)
    title = re.sub(r"\bBan Hang\b", "Bán hàng", title, flags=re.I)
    title = re.sub(r"\bCham Soc Khach Hang\b", "Chăm sóc khách hàng", title, flags=re.I)
    return title[:110].strip()


# ===========================================================================
# 1. CAREERLINK.VN (Public Gzipped Sitemaps — Zero Robot Check Hits)
# ===========================================================================
def crawl_careerlink(
    scope: str = "hcmc_and_remote",
    stop_event: Optional[threading.Event] = None,
) -> List[Dict[str, Any]]:
    deadline = time.monotonic() + 30.0
    sm_pat = re.compile(
        r"<loc>(https://www\.careerlink\.vn/tim-viec-lam/([^<]+)/(\d+))</loc>(?:<lastmod>(\d{4}-\d{2}-\d{2})[^<]*</lastmod>)?"
    )

    candidates: List[Tuple[str, str, str, str]] = []
    sm2 = fetch_text("https://www.careerlink.vn/sitemaps/sitemap2.xml.gz", timeout=10, stop_event=stop_event, deadline=deadline)
    if sm2:
        candidates.extend(sm_pat.findall(sm2))
    if len(candidates) < 200 and not (stop_event and stop_event.is_set()) and time.monotonic() < deadline:
        sm1 = fetch_text("https://www.careerlink.vn/sitemaps/sitemap1.xml.gz", timeout=10, stop_event=stop_event, deadline=deadline)
        if sm1:
            # Tail of sitemap1 contains the most recent postings before sitemap2
            candidates.extend(sm_pat.findall(sm1)[-1500:])

    out: List[Dict[str, Any]] = []
    seen_ids: Set[str] = set()
    for url, slug, ext_id, lastmod in reversed(candidates):
        if stop_event and stop_event.is_set():
            break
        if ext_id in seen_ids:
            continue
        seen_ids.add(ext_id)
        slug_low = slug.lower()
        if _CAREERLINK_BLUE_COLLAR_SLUG_RE.search(slug_low):
            continue

        is_hcmc = bool(HCMC_SLUG_RE.search(slug_low))
        is_remote = any(k in slug_low for k in ("remote", "online", "tai-nha", "toan-quoc"))
        is_pt = any(k in slug_low for k in ("part-time", "parttime", "ban-thoi-gian", "lam-them", "thoi-vu", "ctv", "cong-tac-vien"))
        is_intern = any(k in slug_low for k in ("thuc-tap", "intern"))
        is_other_prov = bool(OTHER_PROVINCE_SLUG_RE.search(slug_low))

        if scope == "hcmc_and_remote":
            if is_other_prov and not (is_hcmc or is_remote):
                continue
            if not (is_hcmc or is_remote or is_pt or is_intern):
                continue

        title = _title_from_careerlink_slug(slug)
        loc_str = "TP.HCM" if is_hcmc else ("Remote / Toàn quốc" if is_remote else "TP.HCM / Việt Nam")
        def_ct = 2 if is_pt else (7 if is_intern else 1)
        pub_dt = lastmod or datetime.now().strftime("%Y-%m-%d")
        rec = build_vn_job_record(
            platform_key="careerlink",
            source_name="CareerLink",
            external_id=ext_id,
            title=title,
            company="Nhà tuyển dụng CareerLink",
            apply_url=url,
            location=loc_str,
            salary="Cạnh tranh / Theo năng lực",
            desc=f"Tin tuyển dụng mới trên CareerLink (cập nhật {pub_dt}): {title}. Bấm mở trang CareerLink để xem mô tả chi tiết & ứng tuyển.",
            pub_date=pub_dt,
            emp_type_raw=("Bán thời gian" if is_pt else ("Thực tập" if is_intern else "")),
            default_ct=def_ct,
            scope=scope,
            tags=["CareerLink"] + (["Part-time"] if is_pt else []),
        )
        if rec:
            out.append(rec)
            if len(out) >= 250:
                break
    return out


# ===========================================================================
# 2. VIECLAM24H.VN / TIMVIECNHANH.COM
# ===========================================================================
def crawl_vieclam24h(
    scope: str = "hcmc_and_remote",
    stop_event: Optional[threading.Event] = None,
) -> List[Dict[str, Any]]:
    deadline = time.monotonic() + 50.0
    # Note: timviecnhanh.com & mywork.com.vn redirect straight to vieclam24h.vn.
    # ?page=N and .html detail pages return 403, whereas homepage and
    # /tim-kiem-viec-lam-nhanh with ?working_method= or ?province_ids[]=210000187&q= return 200 JSON in __NEXT_DATA__.
    query_urls: List[str] = [
        "https://vieclam24h.vn/",
        "https://vieclam24h.vn/tim-kiem-viec-lam-nhanh",
        "https://vieclam24h.vn/tim-kiem-viec-lam-nhanh?working_method=3",
        "https://vieclam24h.vn/tim-kiem-viec-lam-nhanh?working_method=4",
        "https://vieclam24h.vn/tim-kiem-viec-lam-nhanh?working_method=6",
        "https://vieclam24h.vn/tim-kiem-viec-lam-nhanh?province_ids[]=210000187",
    ]
    kws = [
        "part time", "bán thời gian", "làm thêm", "thực tập", "nhân sự",
        "marketing", "content", "tài chính", "chứng khoán", "kế toán",
        "trợ lý", "hành chính", "sự kiện", "gia sư", "trợ giảng",
        "kinh doanh", "cskh", "shopee", "tiktok", "logistics", "data",
        "cộng tác viên",
    ]
    for kw in kws:
        q = urllib.parse.quote(kw)
        if scope == "hcmc_and_remote":
            query_urls.append(f"https://vieclam24h.vn/tim-kiem-viec-lam-nhanh?province_ids[]=210000187&q={q}")
        else:
            query_urls.append(f"https://vieclam24h.vn/tim-kiem-viec-lam-nhanh?q={q}")
    if scope == "hcmc_and_remote":
        for kw in ("part time", "bán thời gian", "thực tập", "online", "remote", "cộng tác viên"):
            query_urls.append(f"https://vieclam24h.vn/tim-kiem-viec-lam-nhanh?q={urllib.parse.quote(kw)}")

    prov_map: Dict[int, str] = {
        210000187: "TP.HCM",
        110000122: "TP.HCM",
        122: "TP.HCM",
    }
    raw_items: Dict[str, Tuple[Dict[str, Any], str]] = {}
    lock = threading.Lock()

    def _scan_v24(u: str) -> None:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return
        h = fetch_text(u, timeout=10, stop_event=stop_event, deadline=deadline)
        if not h:
            return
        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', h, re.S)
        if not m:
            return
        try:
            nd = json.loads(m.group(1))
        except Exception:
            return
        st = (nd.get("props") or {}).get("initialState") or {}
        api = st.get("api") or {}

        # Extract province lookup tables
        ic_provs = ((api.get("initCommon") or {}).get("data") or {}).get("provinces") or []
        au_provs = (st.get("AuLocation") or {}).get("provinces") or []
        with lock:
            for p in list(ic_provs) + list(au_provs):
                if isinstance(p, dict) and p.get("id") and p.get("name"):
                    try:
                        prov_map[int(p["id"])] = str(p["name"]).strip()
                    except Exception:
                        pass

        # Extract hrefs directly from HTML keyed by id<job_id>.html
        href_by_id: Dict[str, str] = {}
        for rel in re.findall(r'href="(/[^"?#]+id(\d+)\.html)', h):
            href_by_id[rel[1]] = "https://vieclam24h.vn" + rel[0]

        items: List[Dict[str, Any]] = []
        jl = ((api.get("getJobList") or {}).get("data") or {}).get("items") or []
        if isinstance(jl, list):
            items.extend(jl)
        if u.rstrip("/") == "https://vieclam24h.vn":
            for k in ("jobsPremiumVl24hAttractive", "jobsPremiumVl24h"):
                v = api.get(k)
                if isinstance(v, dict):
                    v = v.get("data")
                if isinstance(v, list):
                    items.extend(v)

        with lock:
            for it in items:
                if not isinstance(it, dict) or not it.get("id"):
                    continue
                jid = str(it["id"])
                if jid not in raw_items:
                    raw_items[jid] = (it, href_by_id.get(jid, ""))

    with ThreadPoolExecutor(max_workers=5) as ex:
        list(ex.map(_scan_v24, query_urls))

    out: List[Dict[str, Any]] = []
    for jid, (it, html_href) in raw_items.items():
        title = str(it.get("title") or "").strip()
        if not title:
            continue
        emp = it.get("employer_info") or {}
        comp = str(emp.get("name") or it.get("company_name") or "Nhà tuyển dụng Vieclam24h").strip()
        # Note: NEVER read emp.get("assigned_staff_username") — that is internal CS staff!

        pids = it.get("province_ids") or []
        loc_names = [prov_map[int(p)] for p in pids if str(p).isdigit() and int(p) in prov_map]
        loc_str = ", ".join(dict.fromkeys(loc_names))

        wm_code = int(it.get("working_method") or 0)
        # 3,4 = Bán thời gian; 6 = Thực tập; 2 = Tạm thời; 5 = Hợp đồng tư vấn; 1 = Toàn thời gian
        if wm_code in (3, 4):
            def_ct = 2
            emp_lbl = "Bán thời gian (Part-time)"
        elif wm_code == 6:
            def_ct = 7
            emp_lbl = "Thực tập"
        elif wm_code == 2:
            def_ct = 3
            emp_lbl = "Thời vụ / Tạm thời"
        else:
            def_ct = 1
            emp_lbl = ""

        smin = it.get("salary_min")
        smax = it.get("salary_max")
        sal = ""
        try:
            if smin and smax:
                sal = f"{int(smin):,} - {int(smax):,} VNĐ".replace(",", ".")
            elif smin:
                sal = f"Từ {int(smin):,} VNĐ".replace(",", ".")
        except Exception:
            pass

        desc_parts = [
            clean_html(str(it.get("job_requirement_html") or it.get("job_requirement") or "")),
            clean_html(str(it.get("other_requirement_html") or it.get("other_requirement") or "")),
            clean_html(str(it.get("description") or "")),
            f"Địa chỉ: {it.get('contact_address') or ''}".strip() if it.get("contact_address") else "",
            f"Liên hệ: {it.get('contact_name') or ''}".strip() if it.get("contact_name") else "",
        ]
        desc = "\n".join([p for p in desc_parts if p])
        slug = str(it.get("title_slug") or "").strip()
        apply_u = html_href or (
            f"https://vieclam24h.vn/tim-kiem-viec-lam-nhanh?q={urllib.parse.quote(title[:60])}"
            if not slug
            else f"https://vieclam24h.vn/viec-lam/{slug}-id{jid}.html"
        )
        # Prefer verified listing search URL over guessed slug URL if html_href wasn't captured
        if not html_href:
            apply_u = f"https://vieclam24h.vn/tim-kiem-viec-lam-nhanh?q={urllib.parse.quote(title[:60])}"

        ts_sec = int(it.get("refresh_at") or it.get("updated_at") or it.get("created_at") or time.time())
        if ts_sec > 10_000_000_000:
            ts_ms = ts_sec
            ts_sec = ts_sec // 1000
        else:
            ts_ms = ts_sec * 1000
        try:
            pub_date = datetime.fromtimestamp(ts_sec).strftime("%Y-%m-%d")
        except Exception:
            pub_date = datetime.now().strftime("%Y-%m-%d")

        rec = build_vn_job_record(
            platform_key="vieclam24h",
            source_name="Vieclam24h / Timviecnhanh",
            external_id=jid,
            title=title,
            company=comp,
            apply_url=apply_u,
            location=loc_str,
            salary=sal,
            desc=desc or title,
            emp_type_raw=emp_lbl,
            default_ct=def_ct,
            pub_date=pub_date,
            list_ts=ts_ms,
            scope=scope,
            tags=["Vieclam24h", "Timviecnhanh"],
        )
        if rec:
            out.append(rec)
    return out


# ===========================================================================
# 3. VIECNGAY.VN
# ===========================================================================
def crawl_viecngay(
    scope: str = "hcmc_and_remote",
    stop_event: Optional[threading.Event] = None,
) -> List[Dict[str, Any]]:
    deadline = time.monotonic() + 45.0
    urls: List[str] = []
    seen_u: Set[str] = set()
    blog_slug_re = re.compile(r"(?:cach-|huong-dan|top-|bi-quyet|kinh-nghiem|mau-cv|la-gi)", re.I)

    def _collect_from_text(txt: str) -> None:
        for u in re.findall(r"(https://www\.viecngay\.vn/[^\"<>\s]+-j\d+\.html)", txt):
            if VN_SPAM_EXCLUDE_RE.search(u) or blog_slug_re.search(u):
                continue
            ul = u.lower()
            if scope == "hcmc_and_remote" and OTHER_PROVINCE_SLUG_RE.search(ul) and not (HCMC_SLUG_RE.search(ul) or "remote" in ul or "online" in ul):
                continue
            if u not in seen_u:
                seen_u.add(u)
                urls.append(u)

    sm_xml = fetch_text("https://www.viecngay.vn/sitemap.xml", timeout=8, stop_event=stop_event, deadline=deadline)
    sub_sitemaps = re.findall(r"<loc>(https://www\.viecngay\.vn/post-sitemap\d+\.xml)</loc>", sm_xml)
    seed_sources = sub_sitemaps[:6] + [
        "https://www.viecngay.vn/",
        "https://www.viecngay.vn/tim-viec-lam/",
        "https://www.viecngay.vn/tuyen-dung/",
    ]
    with ThreadPoolExecutor(max_workers=6) as ex:
        for txt in ex.map(lambda s: fetch_text(s, timeout=8, stop_event=stop_event, deadline=deadline), seed_sources):
            if txt:
                _collect_from_text(txt)

    target_urls = _prioritize_urls(urls)[:65]
    out: List[Dict[str, Any]] = []

    def _fetch_vn(u: str) -> Optional[Dict[str, Any]]:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return None
        h = fetch_text(u, timeout=8, stop_event=stop_event, deadline=deadline)
        if not h:
            return None
        ld = extract_jobposting_ld(h)
        m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.I | re.S)
        title = clean_html(ld.get("title")) if (ld and ld.get("title")) else (clean_html(m_h1.group(1)) if m_h1 else "")
        if not title or VN_SPAM_EXCLUDE_RE.search(title):
            return None
        # Skip career advice/article posts masquerading without recruitment cues
        if re.match(r"^(?:cách|hướng dẫn|top \d+|bí quyết|mẹo|kinh nghiệm)\b", title, re.I):
            return None

        company = "Nhà tuyển dụng ViecNgay"
        if ld and isinstance(ld.get("hiringOrganization"), dict):
            company = clean_html(str(ld["hiringOrganization"].get("name") or company))
        else:
            m_comp = re.search(r"^(.+?)\s+(?:tuyển\s+dụng|tuyển)\b", title, re.I)
            if m_comp and len(m_comp.group(1).strip()) >= 3:
                company = m_comp.group(1).strip()

        page_txt = strip_page_chrome(h)
        desc = clean_html(str(ld.get("description") or "")) if ld else page_txt[:1500]
        loc = _format_ld_location(ld)
        sal = _format_ld_salary(ld)
        m_id = re.search(r"-j(\d+)\.html$", u)
        ext_id = m_id.group(1) if m_id else ""
        return build_vn_job_record(
            platform_key="viecngay",
            source_name="ViecNgay",
            external_id=ext_id,
            title=title,
            company=company,
            apply_url=u,
            location=loc,
            salary=sal,
            desc=desc,
            raw_contact_text=page_txt,
            pub_date=str(ld.get("datePosted") or "")[:10] if ld else "",
            emp_type_raw=str(ld.get("employmentType") or "") if ld else "",
            scope=scope,
        )

    with ThreadPoolExecutor(max_workers=8) as ex:
        for rec in ex.map(_fetch_vn, target_urls):
            if rec:
                out.append(rec)
    return out


# ===========================================================================
# 4. TIMVIEC365.VN
# ===========================================================================
def crawl_timviec365(
    scope: str = "hcmc_and_remote",
    stop_event: Optional[threading.Event] = None,
) -> List[Dict[str, Any]]:
    deadline = time.monotonic() + 50.0
    seed_urls: List[str] = [
        "https://timviec365.vn/viec-lam-sinh-vien-lam-them-c46v45?page=1",
        "https://timviec365.vn/viec-lam-sinh-vien-lam-them-c46v45?page=2",
        "https://timviec365.vn/viec-lam-sinh-vien-lam-them-c46v45?page=3",
        "https://timviec365.vn/viec-lam-sinh-vien-lam-them-c46v0?page=1",
        "https://timviec365.vn/viec-lam-sinh-vien-lam-them-c46v0?page=2",
        "https://timviec365.vn/viec-lam-tai-ho-chi-minh-c0v45?page=1",
        "https://timviec365.vn/viec-lam-tai-ho-chi-minh-c0v45?page=2",
        "https://timviec365.vn/viec-lam-tai-ho-chi-minh-c0v45?page=3",
        "https://timviec365.vn/viec-lam-marketing-pr-c14v45?page=1",
        "https://timviec365.vn/viec-lam-nhan-vien-kinh-doanh-c9v45?page=1",
        "https://timviec365.vn/viec-lam-ngan-hang-chung-khoan-dau-tu-c56v45?page=1",
        "https://timviec365.vn/viec-lam-hanh-chinh-van-phong-c2v45?page=1",
        "https://timviec365.vn/viec-lam-nhan-su-c27v45?page=1",
        "https://timviec365.vn/viec-lam-cham-soc-khach-hang-c45v45?page=1",
    ]

    urls: List[str] = []
    seen_u: Set[str] = set()

    def _scan_tv(u: str) -> List[str]:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return []
        h = fetch_text(u, timeout=8, stop_event=stop_event, deadline=deadline)
        if not h:
            return []
        found = []
        for rel in re.findall(r'href="(https://timviec365\.vn/[^"?#]+-p\d+\.html|/[^"?#]+-p\d+\.html)"', h):
            full = rel if rel.startswith("http") else "https://timviec365.vn" + rel
            found.append(full)
        return found

    with ThreadPoolExecutor(max_workers=8) as ex:
        for batch in ex.map(_scan_tv, seed_urls):
            for u in batch:
                if u not in seen_u:
                    seen_u.add(u)
                    urls.append(u)

    target_urls = _prioritize_urls(urls)[:75]
    out: List[Dict[str, Any]] = []

    def _fetch_tv(u: str) -> Optional[Dict[str, Any]]:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return None
        h = fetch_text(u, timeout=8, stop_event=stop_event, deadline=deadline)
        if not h:
            return None
        ld = extract_jobposting_ld(h)
        title = ""
        company = ""
        desc = ""
        loc = ""
        sal = ""
        pub = ""
        emp_type = ""
        if ld:
            title = clean_html(str(ld.get("title") or ""))
            org = ld.get("hiringOrganization")
            if isinstance(org, dict):
                company = clean_html(str(org.get("name") or ""))
            desc = clean_html(str(ld.get("description") or ""))
            loc = _format_ld_location(ld)
            sal = _format_ld_salary(ld)
            pub = str(ld.get("datePosted") or "")[:10]
            emp_type = str(ld.get("employmentType") or "")
        if not title:
            m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.I | re.S)
            title = clean_html(m_h1.group(1)) if m_h1 else ""
        page_txt = strip_page_chrome(h)
        if not desc:
            desc = page_txt[:1500]
        m_id = re.search(r"-p(\d+)\.html$", u)
        ext_id = m_id.group(1) if m_id else ""
        return build_vn_job_record(
            platform_key="timviec365",
            source_name="Timviec365",
            external_id=ext_id,
            title=title,
            company=company or "Nhà tuyển dụng Timviec365",
            apply_url=u,
            location=loc,
            salary=sal,
            desc=desc,
            raw_contact_text=page_txt,
            pub_date=pub,
            emp_type_raw=emp_type,
            scope=scope,
        )

    with ThreadPoolExecutor(max_workers=8) as ex:
        for rec in ex.map(_fetch_tv, target_urls):
            if rec:
                out.append(rec)
    return out


# ===========================================================================
# 5. VIETNAMWORKS.COM (Public Job Search JSON API)
# ===========================================================================
def crawl_vietnamworks(
    scope: str = "hcmc_and_remote",
    stop_event: Optional[threading.Event] = None,
) -> List[Dict[str, Any]]:
    deadline = time.monotonic() + 50.0
    api_url = "https://ms.vietnamworks.com/job-search/v1.0/search"
    queries: List[Tuple[str, int]] = [("", p) for p in range(0, 10)]
    for kw in (
        "part time", "bán thời gian", "intern", "thực tập", "marketing",
        "nhân sự", "hr", "finance", "tài chính", "data", "assistant",
        "trợ lý", "sales", "e-commerce", "event", "customer service", "admin",
    ):
        queries.append((kw, 0))
        queries.append((kw, 1))

    raw_by_id: Dict[str, Dict[str, Any]] = {}
    lock = threading.Lock()

    def _run_q(qp: Tuple[str, int]) -> None:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return
        kw, page = qp
        body = {
            "userId": 0,
            "query": kw,
            "filter": [],
            "ranges": [],
            "order": [],
            "hitsPerPage": 50,
            "page": page,
        }
        raw = fetch_text(api_url, timeout=10, post_json=body, stop_event=stop_event, deadline=deadline)
        if not raw:
            return
        try:
            data = json.loads(raw)
        except Exception:
            return
        rows = data.get("data") or []
        with lock:
            for r in rows:
                jid = str(r.get("jobId") or "").strip()
                if jid and jid not in raw_by_id:
                    raw_by_id[jid] = r

    with ThreadPoolExecutor(max_workers=6) as ex:
        list(ex.map(_run_q, queries))

    out: List[Dict[str, Any]] = []
    for jid, r in raw_by_id.items():
        title = str(r.get("jobTitle") or "").strip()
        comp = str(r.get("companyName") or "Nhà tuyển dụng VietnamWorks").strip()
        u = str(r.get("jobUrl") or "").strip()
        locs = []
        for wl in (r.get("workingLocations") or []):
            if isinstance(wl, dict):
                cn = str(wl.get("cityNameVI") or wl.get("cityName") or "").strip()
                addr = str(wl.get("address") or "").strip()
                if cn:
                    locs.append(cn)
                elif addr:
                    locs.append(addr[:40])
        loc_str = ", ".join(dict.fromkeys(locs))
        desc = "\n".join([
            clean_html(str(r.get("jobDescription") or "")),
            clean_html(str(r.get("jobRequirement") or "")),
            clean_html(str(r.get("summary") or "")),
        ]).strip()
        tw = int(r.get("typeWorkingId") or 1)
        def_ct = 2 if tw in (2, 3) else (7 if "intern" in title.lower() or "thực tập" in title.lower() else 1)
        emp_lbl = "Part-time" if tw in (2, 3) else ""
        rec = build_vn_job_record(
            platform_key="vietnamworks",
            source_name="VietnamWorks",
            external_id=jid,
            title=title,
            company=comp,
            apply_url=u,
            location=loc_str,
            salary=str(r.get("prettySalary") or ""),
            desc=desc or title,
            explicit_email=str(r.get("emailAddress") or ""),
            pub_date=str(r.get("approvedOn") or r.get("createdOn") or "")[:10],
            emp_type_raw=emp_lbl,
            default_ct=def_ct,
            scope=scope,
            tags=["VietnamWorks"],
        )
        if rec:
            out.append(rec)
    return out


# ===========================================================================
# 6. 123JOB.VN
# ===========================================================================
def crawl_123job(
    scope: str = "hcmc_and_remote",
    stop_event: Optional[threading.Event] = None,
) -> List[Dict[str, Any]]:
    deadline = time.monotonic() + 45.0
    seed_urls: List[str] = []
    for p in range(1, 11):
        seed_urls.append(f"https://123job.vn/viec-lam-ban-thoi-gian?page={p}")
    for p in range(1, 7):
        seed_urls.append(f"https://123job.vn/viec-lam-tai-ho-chi-minh?page={p}")
    for p in range(1, 5):
        seed_urls.append(f"https://123job.vn/tuyen-dung?page={p}")

    urls: List[str] = []
    seen_u: Set[str] = set()

    def _scan(u: str) -> List[str]:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return []
        h = fetch_text(u, timeout=8, stop_event=stop_event, deadline=deadline)
        if not h:
            return []
        found = []
        for link in re.findall(r'href="(https://123job\.vn/viec-lam/[^"?#]+)"', h):
            if any(bad in link for bad in ("dang-ky", "nguoi-tim-viec", "so-sanh-luong", "viec-lam-tai-")):
                continue
            found.append(link)
        return found

    with ThreadPoolExecutor(max_workers=8) as ex:
        for batch in ex.map(_scan, seed_urls):
            for u in batch:
                if u not in seen_u:
                    seen_u.add(u)
                    urls.append(u)

    target_urls = _prioritize_urls(urls)[:180]
    out: List[Dict[str, Any]] = []

    def _fetch(u: str) -> Optional[Dict[str, Any]]:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return None
        h = fetch_text(u, timeout=8, stop_event=stop_event, deadline=deadline)
        if not h:
            return None
        ld = extract_jobposting_ld(h)
        title = ""
        company = ""
        desc = ""
        loc = ""
        sal = ""
        pub = ""
        emp_type = ""
        if ld:
            title = clean_html(str(ld.get("title") or ""))
            org = ld.get("hiringOrganization")
            if isinstance(org, dict):
                company = clean_html(str(org.get("name") or ""))
            desc = clean_html(str(ld.get("description") or ""))
            loc = _format_ld_location(ld)
            sal = _format_ld_salary(ld)
            pub = str(ld.get("datePosted") or "")[:10]
            emp_type = str(ld.get("employmentType") or "")
        if not title:
            m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.I | re.S)
            title = clean_html(m_h1.group(1)) if m_h1 else ""
        page_txt = strip_page_chrome(h)
        if not desc:
            desc = page_txt[:1500]
        ext_id = u.rstrip("/").split("-")[-1]
        return build_vn_job_record(
            platform_key="job123",
            source_name="123job.vn",
            external_id=ext_id,
            title=title,
            company=company or "Nhà tuyển dụng 123job",
            apply_url=u,
            location=loc,
            salary=sal,
            desc=desc,
            raw_contact_text=page_txt,
            pub_date=pub,
            emp_type_raw=emp_type,
            scope=scope,
        )

    with ThreadPoolExecutor(max_workers=10) as ex:
        for rec in ex.map(_fetch, target_urls):
            if rec:
                out.append(rec)
    return out


# ===========================================================================
# 7. LAMTHEM.HOTELJOB.VN (Part-time & Shift Jobs)
# ===========================================================================
def crawl_hoteljob_lamthem(
    scope: str = "hcmc_and_remote",
    stop_event: Optional[threading.Event] = None,
) -> List[Dict[str, Any]]:
    deadline = time.monotonic() + 30.0
    seed_urls = [f"https://lamthem.hoteljob.vn/?page={p}" for p in range(1, 13)]
    urls: List[str] = []
    seen_u: Set[str] = set()

    def _scan(u: str) -> List[str]:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return []
        h = fetch_text(u, timeout=8, stop_event=stop_event, deadline=deadline)
        if not h:
            return []
        found = []
        for rel in re.findall(r'href="((?:https://lamthem\.hoteljob\.vn)?/viec-lam/[^"?#]+-\d+)"', h):
            full = rel if rel.startswith("http") else "https://lamthem.hoteljob.vn" + rel
            found.append(full)
        return found

    with ThreadPoolExecutor(max_workers=6) as ex:
        for batch in ex.map(_scan, seed_urls):
            for u in batch:
                if u not in seen_u:
                    seen_u.add(u)
                    urls.append(u)

    target_urls = _prioritize_urls(urls)[:180]
    out: List[Dict[str, Any]] = []

    def _fetch(u: str) -> Optional[Dict[str, Any]]:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return None
        h = fetch_text(u, timeout=8, stop_event=stop_event, deadline=deadline)
        if not h:
            return None
        ld = extract_jobposting_ld(h)
        m_title = re.search(r"<title[^>]*>(.*?)</title>", h, re.I | re.S)
        raw_t = clean_html(m_title.group(1)) if m_title else ""
        raw_t = re.sub(r"\s*-\s*Lamthem\.hoteljob\.vn.*$", "", raw_t, flags=re.I).strip()
        title = clean_html(str(ld.get("title") or "")) if (ld and ld.get("title")) else raw_t
        page_txt = strip_page_chrome(h)

        # Strip province menu noise by locating the job ID / title section
        m_id = re.search(r"-(\d+)$", u)
        ext_id = m_id.group(1) if m_id else ""
        focus_txt = page_txt
        if title and title in page_txt:
            idx = page_txt.find(title)
            focus_txt = page_txt[idx:idx + 2200]
        elif ext_id and ext_id in page_txt:
            idx = page_txt.find(ext_id)
            focus_txt = page_txt[idx:idx + 2200]

        loc = _format_ld_location(ld)
        if not loc:
            m_loc = re.search(r"(?:Quận/\s*Huyện|Địa điểm|Tỉnh/?Thành)\s*[:\n]?\s*([^\n]{2,55})", focus_txt, re.I)
            if m_loc:
                loc = m_loc.group(1).strip()
            if "Hồ Chí Minh" in focus_txt or "TP.HCM" in focus_txt or "TP HCM" in focus_txt:
                loc = f"TP.HCM ({loc})" if loc and "hồ chí minh" not in loc.lower() else "TP.HCM"
            elif "Hà Nội" in focus_txt and "Hồ Chí Minh" not in focus_txt:
                loc = f"Hà Nội ({loc})" if loc and "hà nội" not in loc.lower() else "Hà Nội"

        sal = _format_ld_salary(ld)
        if not sal:
            m_sal = re.search(r"Tối thiểu[^\n]*\n([^\n]+)\s*\nTối đa[^\n]*\n([^\n]+)", focus_txt, re.I)
            if m_sal:
                sal = f"{m_sal.group(1).strip()} - {m_sal.group(2).strip()}"

        company = "Nhà tuyển dụng Lamthem.Hoteljob"
        if ld and isinstance(ld.get("hiringOrganization"), dict):
            company = clean_html(str(ld["hiringOrganization"].get("name") or company))

        return build_vn_job_record(
            platform_key="hoteljob_lamthem",
            source_name="Lamthem.Hoteljob",
            external_id=ext_id,
            title=title,
            company=company,
            apply_url=u,
            location=loc,
            salary=sal,
            desc=focus_txt[:1500],
            raw_contact_text=page_txt,
            emp_type_raw="Part-time / Làm thêm",
            default_ct=2,
            scope=scope,
            tags=["Part-time", "Lamthem.Hoteljob"],
        )

    with ThreadPoolExecutor(max_workers=8) as ex:
        for rec in ex.map(_fetch, target_urls):
            if rec:
                out.append(rec)
    return out


# ===========================================================================
# 8. HOTELJOB.VN
# ===========================================================================
def crawl_hoteljob(
    scope: str = "hcmc_and_remote",
    stop_event: Optional[threading.Event] = None,
) -> List[Dict[str, Any]]:
    deadline = time.monotonic() + 40.0
    seed_urls = [f"https://www.hoteljob.vn/tim-viec?city=79&page={p}" for p in range(1, 7)]
    if scope == "all_vn":
        seed_urls.extend([f"https://www.hoteljob.vn/tim-viec?page={p}" for p in range(1, 4)])

    urls: List[str] = []
    seen_u: Set[str] = set()
    skip_slug = re.compile(r"(?:phu-bep|dau-bep|bep-|tap-vu|buong-phong|pha-che|barista|bao-ve|rua-chen|giat-la)", re.I)

    def _scan(u: str) -> List[str]:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return []
        h = fetch_text(u, timeout=8, stop_event=stop_event, deadline=deadline)
        if not h:
            return []
        found = []
        for rel in re.findall(r'href="((?:https://www\.hoteljob\.vn)?/viec-lam/\d+-[^"?#]+)"', h):
            if skip_slug.search(rel):
                continue
            full = rel if rel.startswith("http") else "https://www.hoteljob.vn" + rel
            found.append(full)
        return found

    with ThreadPoolExecutor(max_workers=6) as ex:
        for batch in ex.map(_scan, seed_urls):
            for u in batch:
                if u not in seen_u:
                    seen_u.add(u)
                    urls.append(u)

    target_urls = _prioritize_urls(urls)[:85]
    out: List[Dict[str, Any]] = []

    def _fetch(u: str) -> Optional[Dict[str, Any]]:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return None
        h = fetch_text(u, timeout=8, stop_event=stop_event, deadline=deadline)
        if not h:
            return None
        ld = extract_jobposting_ld(h)
        title = clean_html(str(ld.get("title") or "")) if ld else ""
        if not title:
            m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.I | re.S)
            title = clean_html(m_h1.group(1)) if m_h1 else ""
        company = "Nhà tuyển dụng Hoteljob"
        if ld and isinstance(ld.get("hiringOrganization"), dict):
            company = clean_html(str(ld["hiringOrganization"].get("name") or company))
        page_txt = strip_page_chrome(h)
        desc = clean_html(str(ld.get("description") or "")) if ld else page_txt[:1500]
        loc = _format_ld_location(ld) or ("TP.HCM" if "hồ chí minh" in page_txt.lower() else "")
        sal = _format_ld_salary(ld)
        m_id = re.search(r"/viec-lam/(\d+)-", u)
        ext_id = m_id.group(1) if m_id else ""
        return build_vn_job_record(
            platform_key="hoteljob",
            source_name="Hoteljob.vn",
            external_id=ext_id,
            title=title,
            company=company,
            apply_url=u,
            location=loc,
            salary=sal,
            desc=desc,
            raw_contact_text=page_txt,
            pub_date=str(ld.get("datePosted") or "")[:10] if ld else "",
            emp_type_raw=str(ld.get("employmentType") or "") if ld else "",
            scope=scope,
        )

    with ThreadPoolExecutor(max_workers=8) as ex:
        for rec in ex.map(_fetch, target_urls):
            if rec:
                out.append(rec)
    return out


# ===========================================================================
# 9. VIECLAM88.VN
# ===========================================================================
def crawl_vieclam88(
    scope: str = "hcmc_and_remote",
    stop_event: Optional[threading.Event] = None,
) -> List[Dict[str, Any]]:
    deadline = time.monotonic() + 35.0
    seed_urls = ["https://vieclam88.vn/"] + [f"https://vieclam88.vn/tim-viec-lam?page={p}" for p in range(1, 9)]
    urls: List[str] = []
    seen_u: Set[str] = set()

    def _scan(u: str) -> List[str]:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return []
        h = fetch_text(u, timeout=8, stop_event=stop_event, deadline=deadline)
        if not h:
            return []
        found = []
        for rel in re.findall(r'href="((?:https://vieclam88\.vn)?/[^"?#]+-job\d+)"', h):
            full = rel if rel.startswith("http") else "https://vieclam88.vn" + rel
            found.append(full)
        return found

    with ThreadPoolExecutor(max_workers=6) as ex:
        for batch in ex.map(_scan, seed_urls):
            for u in batch:
                if u not in seen_u:
                    seen_u.add(u)
                    urls.append(u)

    target_urls = _prioritize_urls(urls)[:140]
    out: List[Dict[str, Any]] = []

    def _fetch(u: str) -> Optional[Dict[str, Any]]:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return None
        h = fetch_text(u, timeout=8, stop_event=stop_event, deadline=deadline)
        if not h:
            return None
        ld = extract_jobposting_ld(h)
        m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.I | re.S)
        h1_txt = clean_html(m_h1.group(1)) if m_h1 else ""
        title = clean_html(str(ld.get("title") or "")) if (ld and ld.get("title")) else re.sub(r"^Tuyển\s+dụng\s+", "", h1_txt, flags=re.I).strip()
        page_txt = strip_page_chrome(h)
        company = "Nhà tuyển dụng Vieclam88"
        m_comp = re.search(r"tại\s+([^\n]{3,70}?)\s*(?:CV xin việc|Tin tức|Mức lương|$)", page_txt, re.I)
        if ld and isinstance(ld.get("hiringOrganization"), dict):
            company = clean_html(str(ld["hiringOrganization"].get("name") or company))
        elif m_comp:
            company = m_comp.group(1).strip()

        loc = _format_ld_location(ld)
        if not loc:
            m_l = re.search(r"(?:Địa điểm|Khu vực|Tỉnh thành)\s*[:\-]\s*([^\n]{2,55})", page_txt, re.I)
            if m_l:
                loc = m_l.group(1).strip()

        m_id = re.search(r"-job(\d+)$", u)
        ext_id = m_id.group(1) if m_id else ""
        return build_vn_job_record(
            platform_key="vieclam88",
            source_name="Vieclam88.vn",
            external_id=ext_id,
            title=title,
            company=company,
            apply_url=u,
            location=loc,
            salary=_format_ld_salary(ld),
            desc=clean_html(str(ld.get("description") or "")) if ld else page_txt[:1500],
            raw_contact_text=page_txt,
            scope=scope,
        )

    with ThreadPoolExecutor(max_workers=8) as ex:
        for rec in ex.map(_fetch, target_urls):
            if rec:
                out.append(rec)
    return out


# ===========================================================================
# 10. VIECLAM123.VN
# ===========================================================================
def crawl_vieclam123(
    scope: str = "hcmc_and_remote",
    stop_event: Optional[threading.Event] = None,
) -> List[Dict[str, Any]]:
    deadline = time.monotonic() + 35.0
    seed_urls = ["https://vieclam123.vn/"] + [
        f"https://vieclam123.vn/viec-lam/viec-lam-tai-ho-chi-minh-c0p45.html?page={p}"
        for p in range(1, 6)
    ]
    urls: List[str] = []
    seen_u: Set[str] = set()

    def _scan(u: str) -> List[str]:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return []
        h = fetch_text(u, timeout=8, stop_event=stop_event, deadline=deadline)
        if not h:
            return []
        found = []
        for rel in re.findall(r'href="((?:https://vieclam123\.vn)?/viec-lam/[^"?#]+-job\d+\.html)"', h):
            full = rel if rel.startswith("http") else "https://vieclam123.vn" + rel
            found.append(full)
        return found

    with ThreadPoolExecutor(max_workers=6) as ex:
        for batch in ex.map(_scan, seed_urls):
            for u in batch:
                if u not in seen_u:
                    seen_u.add(u)
                    urls.append(u)

    target_urls = _prioritize_urls(urls)[:100]
    out: List[Dict[str, Any]] = []

    def _fetch(u: str) -> Optional[Dict[str, Any]]:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return None
        h = fetch_text(u, timeout=8, stop_event=stop_event, deadline=deadline)
        if not h:
            return None
        ld = extract_jobposting_ld(h)
        m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.I | re.S)
        title = clean_html(str(ld.get("title") or "")) if (ld and ld.get("title")) else (clean_html(m_h1.group(1)) if m_h1 else "")
        page_txt = strip_page_chrome(h)
        company = "Nhà tuyển dụng Vieclam123"
        if ld and isinstance(ld.get("hiringOrganization"), dict):
            company = clean_html(str(ld["hiringOrganization"].get("name") or company))
        m_id = re.search(r"-job(\d+)\.html$", u)
        ext_id = m_id.group(1) if m_id else ""
        return build_vn_job_record(
            platform_key="vieclam123",
            source_name="Vieclam123.vn",
            external_id=ext_id,
            title=title,
            company=company,
            apply_url=u,
            location=_format_ld_location(ld) or ("TP.HCM" if "hồ chí minh" in page_txt.lower() else ""),
            salary=_format_ld_salary(ld),
            desc=clean_html(str(ld.get("description") or "")) if ld else page_txt[:1500],
            raw_contact_text=page_txt,
            scope=scope,
        )

    with ThreadPoolExecutor(max_workers=8) as ex:
        for rec in ex.map(_fetch, target_urls):
            if rec:
                out.append(rec)
    return out


# ===========================================================================
# 11. JOB3S.AI
# ===========================================================================
def crawl_job3s(
    scope: str = "hcmc_and_remote",
    stop_event: Optional[threading.Event] = None,
) -> List[Dict[str, Any]]:
    deadline = time.monotonic() + 35.0
    seed_urls = [f"https://job3s.ai/tim-viec-lam?page={p}" for p in range(1, 5)]
    urls: List[str] = []
    seen_u: Set[str] = set()

    def _scan(u: str) -> List[str]:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return []
        h = fetch_text(u, timeout=7, stop_event=stop_event, deadline=deadline)
        if not h:
            return []
        found = []
        for link in re.findall(r'href="(https://job3s\.ai/viec-lam-[^"?#]+-job\d+)"', h):
            found.append(link)
        return found

    with ThreadPoolExecutor(max_workers=6) as ex:
        for batch in ex.map(_scan, seed_urls):
            for u in batch:
                if u not in seen_u:
                    seen_u.add(u)
                    urls.append(u)

    target_urls = _prioritize_urls(urls)[:40]
    out: List[Dict[str, Any]] = []

    def _fetch(u: str) -> Optional[Dict[str, Any]]:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return None
        h = fetch_text(u, timeout=7, stop_event=stop_event, deadline=deadline)
        if not h:
            return None
        ld = extract_jobposting_ld(h)
        title = clean_html(str(ld.get("title") or "")) if ld else ""
        if not title:
            m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.I | re.S)
            title = clean_html(m_h1.group(1)) if m_h1 else ""
        company = "Nhà tuyển dụng Job3s"
        if ld and isinstance(ld.get("hiringOrganization"), dict):
            company = clean_html(str(ld["hiringOrganization"].get("name") or company))
        page_txt = strip_page_chrome(h)
        m_id = re.search(r"-job(\d+)$", u)
        ext_id = m_id.group(1) if m_id else ""
        return build_vn_job_record(
            platform_key="job3s",
            source_name="Job3s.ai",
            external_id=ext_id,
            title=title,
            company=company,
            apply_url=u,
            location=_format_ld_location(ld),
            salary=_format_ld_salary(ld),
            desc=clean_html(str(ld.get("description") or "")) if ld else page_txt[:1500],
            raw_contact_text=page_txt,
            pub_date=str(ld.get("datePosted") or "")[:10] if ld else "",
            emp_type_raw=str(ld.get("employmentType") or "") if ld else "",
            scope=scope,
        )

    with ThreadPoolExecutor(max_workers=8) as ex:
        for rec in ex.map(_fetch, target_urls):
            if rec:
                out.append(rec)
    return out


# ===========================================================================
# 12. YBOX.VN
# ===========================================================================
def crawl_ybox_vn(
    scope: str = "hcmc_and_remote",
    stop_event: Optional[threading.Event] = None,
) -> List[Dict[str, Any]]:
    deadline = time.monotonic() + 45.0
    seed_urls = [f"https://ybox.vn/tuyen-dung?page={p}" for p in range(1, 7)]
    for kw in (
        "TP.HCM", "part-time", "thực tập", "sự kiện",
        "trợ giảng", "marketing", "nhân sự", "cộng tác viên",
    ):
        seed_urls.append(f"https://ybox.vn/tuyen-dung?keyword={urllib.parse.quote(kw)}")

    urls: List[str] = []
    seen_u: Set[str] = set()

    def _scan(u: str) -> List[str]:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return []
        h = fetch_text(u, timeout=8, stop_event=stop_event, deadline=deadline)
        if not h:
            return []
        found = []
        for rel in re.findall(r'href="(/tuyen-dung/[a-z0-9][a-z0-9\-]{12,})"', h):
            found.append("https://ybox.vn" + rel)
        return found

    with ThreadPoolExecutor(max_workers=8) as ex:
        for batch in ex.map(_scan, seed_urls):
            for u in batch:
                if u not in seen_u:
                    seen_u.add(u)
                    urls.append(u)

    target_urls = _prioritize_urls(urls)[:140]
    out: List[Dict[str, Any]] = []

    def _fetch(u: str) -> Optional[Dict[str, Any]]:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return None
        h = fetch_text(u, timeout=8, stop_event=stop_event, deadline=deadline)
        if not h:
            return None

        # YBox embeds full JobPosting JSON-LD (often containing direct HR emails!)
        ld = extract_jobposting_ld(h)
        raw_title = clean_html(str(ld.get("title") or "")) if ld else ""
        if not raw_title:
            m_t = (
                re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S | re.I)
                or re.search(r"<title[^>]*>(.*?)</title>", h, re.S | re.I)
            )
            raw_title = clean_html(m_t.group(1) if m_t else "")
        raw_title = re.sub(r"\s*[\|\-]\s*YBOX.*$", "", raw_title, flags=re.I).strip()
        if not raw_title or len(raw_title) < 8:
            return None

        comp = "YBox Employer"
        if ld and isinstance(ld.get("hiringOrganization"), dict) and ld["hiringOrganization"].get("name"):
            comp = clean_html(str(ld["hiringOrganization"].get("name") or ""))[:56] or comp
        else:
            m_comp = re.search(r"^(?:\[[^\]]+\]\s*)?(.+?)\s+(?:Tuyển\s+Dụng|Tuyển|Recruiting|Hiring)\b", raw_title, re.I)
            if m_comp and len(m_comp.group(1).strip()) >= 2:
                comp = m_comp.group(1).strip()[:56]

        t_low = raw_title.lower()
        is_remote = any(k in t_low for k in ("online", "remote", "toàn quốc", "tại nhà"))
        is_hcm = any(k in t_low for k in ("hcm", "tp.hcm", "hồ chí minh", "sài gòn"))
        is_hn = any(t_low.startswith(p) for p in ("[hn]", "[hà nội]", "hn ", "hà nội")) and not (is_hcm or is_remote)
        if scope == "hcmc_and_remote" and is_hn:
            return None

        page_txt = strip_page_chrome(h)
        ld_desc = clean_html(str(ld.get("description") or "")) if ld else ""
        desc = ld_desc or page_txt[:1500]
        loc = (_format_ld_location(ld) if ld else "") or (
            "Remote / Online VN" if is_remote else ("TP.HCM" if is_hcm else "TP.HCM / Remote")
        )
        sal = (_format_ld_salary(ld) if ld else "") or "Theo năng lực / Trợ cấp"
        pub = str(ld.get("datePosted") or "")[:10] if ld else ""
        emp_type = str(ld.get("employmentType") or "") if ld else ""
        ext_id = u.rstrip("/").split("-")[-1]
        return build_vn_job_record(
            platform_key="ybox",
            source_name="YBox.vn",
            external_id=ext_id,
            title=raw_title,
            company=comp,
            apply_url=u,
            location=loc,
            salary=sal,
            desc=desc,
            raw_contact_text=f"{desc}\n{page_txt}",
            pub_date=pub,
            emp_type_raw=emp_type,
            scope=scope,
            tags=["YBox.vn", "Sinh viên / Trẻ"],
        )

    with ThreadPoolExecutor(max_workers=10) as ex:
        for rec in ex.map(_fetch, target_urls):
            if rec:
                out.append(rec)
    return out


# ===========================================================================
# 13. LINKEDIN VN (vn.linkedin.com Guest API)
# ===========================================================================
def crawl_linkedin_vn(
    scope: str = "hcmc_and_remote",
    stop_event: Optional[threading.Event] = None,
) -> List[Dict[str, Any]]:
    deadline = time.monotonic() + 40.0
    queries: List[Tuple[str, str, int]] = [
        ("Part time", "Ho Chi Minh City", 0),
        ("Part time", "Ho Chi Minh City", 25),
        ("Intern", "Ho Chi Minh City", 0),
        ("Intern", "Ho Chi Minh City", 25),
        ("Human Resources Intern", "Ho Chi Minh City", 0),
        ("Marketing Intern", "Ho Chi Minh City", 0),
        ("Finance Intern", "Ho Chi Minh City", 0),
        ("Data Analyst Intern", "Ho Chi Minh City", 0),
        ("Business Development", "Ho Chi Minh City", 0),
        ("Operations Intern", "Ho Chi Minh City", 0),
        ("Event Coordinator", "Ho Chi Minh City", 0),
        ("Teaching Assistant", "Ho Chi Minh City", 0),
    ]
    if scope == "all_vn":
        queries.extend([("Part time", "Vietnam", 0), ("Intern", "Vietnam", 0)])

    raw_cards: List[Dict[str, str]] = []
    seen_ids: Set[str] = set()
    lock = threading.Lock()

    def _scan_li(q_item: Tuple[str, str, int]) -> None:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline:
            return
        kw, loc, start = q_item
        u = (
            "https://vn.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?"
            f"keywords={urllib.parse.quote(kw)}&location={urllib.parse.quote(loc)}&start={start}"
        )
        html_body = fetch_text(u, timeout=7, stop_event=stop_event, deadline=deadline)
        if not html_body:
            return
        cards = re.split(r'<li>\s*<div[^>]*base-card', html_body)
        local_cards: List[Dict[str, str]] = []
        for block in cards[1:]:
            t_m = re.search(r'base-search-card__title[^>]*>([^<]+)<', block)
            c_m = re.search(r'hidden-nested-link[^>]*>([^<]+)<', block) or re.search(r'base-search-card__subtitle[^>]*>([^<]+)<', block)
            l_m = re.search(r'base-card__full-link[^>]*href="([^"]+)"', block)
            loc_m = re.search(r'job-search-card__location[^>]*>([^<]+)<', block)
            dt_m = re.search(r'datetime="(\d{4}-\d{2}-\d{2})"', block)
            if not t_m or not l_m:
                continue
            raw_url = html.unescape(l_m.group(1))
            id_m = re.search(r'-(\d{7,14})(?:\?|$)', raw_url)
            li_id = id_m.group(1) if id_m else raw_url
            local_cards.append({
                "key": li_id,
                "li_id": li_id if id_m else "",
                "title": html.unescape(t_m.group(1)).strip(),
                "company": html.unescape(c_m.group(1)).strip() if c_m else "LinkedIn Employer",
                "url": email_hygiene.normalize_job_url(raw_url),
                "location": html.unescape(loc_m.group(1)).strip() if loc_m else loc,
                "pub_date": dt_m.group(1) if dt_m else "",
                "kw": kw,
            })
        with lock:
            for lc in local_cards:
                if lc["key"] not in seen_ids:
                    seen_ids.add(lc["key"])
                    raw_cards.append(lc)

    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(_scan_li, queries))

    def _fetch_li_detail(item: Dict[str, str]) -> None:
        if (stop_event and stop_event.is_set()) or time.monotonic() >= deadline or not item.get("li_id"):
            return
        time.sleep(0.15)
        det = fetch_text(
            f"https://vn.linkedin.com/jobs-guest/jobs/api/jobPosting/{item['li_id']}",
            timeout=7,
            stop_event=stop_event,
            deadline=deadline,
        )
        if det:
            item["desc"] = clean_html(det)[:1600]

    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(_fetch_li_detail, raw_cards[:24]))

    out: List[Dict[str, Any]] = []
    for item in raw_cards:
        rec = build_vn_job_record(
            platform_key="linkedin_vn",
            source_name="LinkedIn VN",
            external_id=item["li_id"],
            title=item["title"],
            company=item["company"],
            apply_url=item["url"],
            location=item["location"],
            salary="Competitive",
            desc=item.get("desc") or f"LinkedIn VN: {item['title']} tại {item['company']} ({item['location']}).",
            pub_date=item["pub_date"],
            scope=scope,
            tags=["LinkedIn VN", item["kw"]],
        )
        if rec:
            out.append(rec)
    return out


# ===========================================================================
# PARALLEL MULTI-PLATFORM ORCHESTRATOR
# ===========================================================================
PLATFORM_CRAWLERS: List[Tuple[str, str, Callable[..., List[Dict[str, Any]]]]] = [
    ("careerlink", "CareerLink", crawl_careerlink),
    ("vieclam24h", "Vieclam24h / Timviecnhanh", crawl_vieclam24h),
    ("viecngay", "ViecNgay", crawl_viecngay),
    ("timviec365", "Timviec365", crawl_timviec365),
    ("vietnamworks", "VietnamWorks", crawl_vietnamworks),
    ("job123", "123job.vn", crawl_123job),
    ("hoteljob_lamthem", "Lamthem.Hoteljob", crawl_hoteljob_lamthem),
    ("hoteljob", "Hoteljob.vn", crawl_hoteljob),
    ("vieclam88", "Vieclam88.vn", crawl_vieclam88),
    ("vieclam123", "Vieclam123.vn", crawl_vieclam123),
    ("job3s", "Job3s.ai", crawl_job3s),
    ("ybox", "YBox.vn", crawl_ybox_vn),
    ("linkedin_vn", "LinkedIn VN", crawl_linkedin_vn),
]


def _strip_repeated_portal_hotlines(rows: List[Dict[str, Any]]) -> None:
    """
    Detect any repeating site-wide portal support phone across rows of a single
    platform (>=4 rows with >=2 distinct companies, or >=6 rows total) and strip
    it from contact_phone & zalo_url so portal hotlines never pollute employer leads.
    """
    phone_companies: Dict[str, Set[str]] = {}
    phone_counts: Dict[str, int] = {}
    for r in rows:
        ph = str(r.get("contact_phone") or "").strip()
        if not ph:
            continue
        phone_counts[ph] = phone_counts.get(ph, 0) + 1
        comp_k = re.sub(r"[^a-z0-9\u00c0-\u1ef9]", "", str(r.get("company") or "").lower())
        phone_companies.setdefault(ph, set()).add(comp_k)

    bad_phones = {
        ph
        for ph, cnt in phone_counts.items()
        if cnt >= 6 or (cnt >= 4 and len(phone_companies.get(ph, set())) >= 2)
    }
    if not bad_phones:
        return
    for r in rows:
        if str(r.get("contact_phone") or "").strip() in bad_phones:
            r["contact_phone"] = ""
            r["zalo_url"] = ""


def crawl_all_vn_platforms(
    scope: str = "hcmc_and_remote",
    progress_cb: Optional[Callable[[str, Dict[str, Dict[str, Any]], int], None]] = None,
    stop_event: Optional[threading.Event] = None,
) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    """
    Launch all 13 Vietnamese job platform crawlers concurrently in parallel.
    Each worker has a hard 60s local stop timer and the outer coordinator never
    blocks past 75s, guaranteeing fast reliable completion alongside Chợ Tốt.
    """
    norm_scope = "all_vn" if scope == "all_vn" else "hcmc_and_remote"
    status_lock = threading.Lock()
    platforms_status: Dict[str, Dict[str, Any]] = {
        key: {"label": label, "status": "running", "count": 0}
        for key, label, _ in PLATFORM_CRAWLERS
    }
    all_rows: List[Dict[str, Any]] = []
    local_stops: List[threading.Event] = []

    def _run_one(key: str, label: str, fn: Callable[..., List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        t_start = time.time()
        local_stop = threading.Event()
        with status_lock:
            local_stops.append(local_stop)

        def _sync_parent_and_timeout() -> None:
            local_stop.set()

        timer = threading.Timer(60.0, _sync_parent_and_timeout)
        timer.daemon = True
        timer.start()

        poll_stop = threading.Event()
        if stop_event is not None:
            def _watch_parent() -> None:
                while not poll_stop.is_set():
                    if stop_event.is_set():
                        local_stop.set()
                        break
                    poll_stop.wait(0.4)

            watcher = threading.Thread(target=_watch_parent, daemon=True)
            watcher.start()

        try:
            rows = fn(norm_scope, local_stop)
            _strip_repeated_portal_hotlines(rows)
            with status_lock:
                platforms_status[key] = {
                    "label": label,
                    "status": "done",
                    "count": len(rows),
                    "elapsed_sec": round(time.time() - t_start, 1),
                }
                snap = {k: dict(v) for k, v in platforms_status.items()}
            if progress_cb:
                progress_cb(f"Đã xong {label}: +{len(rows)} tin phù hợp", snap, len(rows))
            return rows
        except Exception as exc:
            with status_lock:
                platforms_status[key] = {
                    "label": label,
                    "status": "error",
                    "count": 0,
                    "error": str(exc)[:100],
                }
                snap = {k: dict(v) for k, v in platforms_status.items()}
            if progress_cb:
                progress_cb(f"Cảnh báo {label}: {exc}", snap, 0)
            return []
        finally:
            timer.cancel()
            poll_stop.set()

    pool = ThreadPoolExecutor(max_workers=len(PLATFORM_CRAWLERS))
    futs = [
        pool.submit(_run_one, key, label, fn)
        for key, label, fn in PLATFORM_CRAWLERS
    ]
    try:
        for fut in as_completed(futs, timeout=75):
            try:
                all_rows.extend(fut.result())
            except Exception:
                pass
    except FuturesTimeoutError:
        with status_lock:
            for ls in local_stops:
                ls.set()
            for key, st in platforms_status.items():
                if st.get("status") == "running":
                    platforms_status[key] = {
                        "label": st.get("label", key),
                        "status": "error",
                        "count": 0,
                        "error": "timeout >75s",
                    }
    finally:
        pool.shutdown(wait=False, cancel_futures=True)

    return all_rows, platforms_status


if __name__ == "__main__":
    def _cli(msg: str, st: Dict[str, Any], _n: int) -> None:
        done = sum(1 for v in st.values() if v.get("status") != "running")
        print(f"[VN-MULTI {done}/{len(st)}] {msg}")

    rows, summary = crawl_all_vn_platforms("hcmc_and_remote", progress_cb=_cli)
    print(json.dumps({
        "total_candidates": len(rows),
        "part_time_count": sum(1 for r in rows if r.get("is_part_time")),
        "with_email_raw": sum(1 for r in rows if r.get("hr_email")),
        "with_phone": sum(1 for r in rows if r.get("contact_phone")),
        "platforms": summary,
    }, ensure_ascii=False, indent=2))
