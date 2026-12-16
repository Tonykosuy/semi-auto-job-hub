#!/usr/bin/env python3
"""
Scaled Semi-Automated Job Scraper, career-ops Enterprise ATS Reverse-Engineer,
8-Category Classifier, Non-AI Subject Optimizer & WP:AISIGNS / cv-voice Guard
for Nguyen Tran Tien Phuc (UEH K51 - Ho Chi Minh City & Global Remote).

Integrates patterns from:
- career-ops-hq/career-ops (ats-vendor.mjs, keyword-match.mjs, ats-payload.mjs, cv-voice.mjs, modes/pdf.md)
- ai-job-search (MadsLorentzen): /setup, /scrape, /rank, /apply, honest gaps
- Jobs_Applier_AI_Agent (feder-cr), JobSpy, remoteintech/remote-jobs, awesome-remote-job
"""

import json
import os
import re
import html
from datetime import datetime
from pathlib import Path
import urllib.request
import email_hygiene
try:
    import requests
except ImportError:
    class _ShimResp:
        def __init__(self, status, raw):
            self.status_code = status
            self.ok = 200 <= status < 300
            self.content = raw
            self.text = raw.decode("utf-8", errors="ignore")
        def json(self):
            return json.loads(self.text)
    class _ShimRequests:
        @staticmethod
        def get(url, headers=None, timeout=12):
            req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return _ShimResp(resp.status, resp.read())
    requests = _ShimRequests()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
JOBS_IMG_DIR = BASE_DIR / "assets" / "jobs"
DATA_DIR.mkdir(parents=True, exist_ok=True)
JOBS_IMG_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# 1. CANDIDATE MASTER PROFILE (SINGLE SOURCE OF TRUTH - NO FABRICATION)
# ---------------------------------------------------------------------------
CANDIDATE_PROFILE = {
    "name_vi": "Nguyễn Trần Tiến Phúc",
    "name_en": "Phuc Nguyen (Nguyen Tran Tien Phuc)",
    "short_name": "Phuc Nguyen",
    "email": "tonyphucnguyen.work@gmail.com",
    "phone": "WhatsApp: +84342381843",
    "phone_vn": "0342381843",
    "portfolio": "https://tonykosuy.github.io/portfolio/",
    "github": "https://github.com/Tonykosuy",
    "facebook": "FB: Nguyễn Phúc",
    "location": "Ho Chi Minh City, Vietnam",
    "education": [
        {
            "school": "University of Economics Ho Chi Minh City (UEH)",
            "school_vi": "Đại học Kinh Tế TP.HCM (UEH)",
            "program_en": "Dual Major: Stock Market & International Business (Batch K51, Sophomore)",
            "program_vi": "Song ngành Thị trường Chứng khoán & Kinh doanh Quốc tế (Khóa K51, Năm 2)"
        },
        {
            "school": "Universitas Airlangga (Indonesia)",
            "school_vi": "Universitas Airlangga (Indonesia)",
            "program_en": "Exchange Program: Sustainable Business and Environmental Law",
            "program_vi": "Chương trình trao đổi: Kinh doanh bền vững và Luật môi trường"
        }
    ],
    "certifications": [
        "IELTS 6.0",
        "MOS Expert (08/2026)",
        "Google Data Analytics",
        "ESG in Business and Law (Universitas Airlangga)",
        "Foundations of Project Management"
    ],
    "awards": [
        "05/2025: Second Prize - Provincial Youth Innovation Contest",
        "08/2025: Top 25 High School Track - Samsung Solve For Tomorrow",
        "2024-2025: Second Prize - Provincial Science and Engineering Fair (2 consecutive years)",
        "12/2024: Second Prize - Central Vietnam Green Innovation Contest"
    ],
    "projects": {
        "stock_bot": {
            "id": "stock_bot",
            "title_en": "Finance AI Investment Bot & VN100 Automated Stock Screener",
            "title_vi": "Bot Đầu Tư Tài Chính AI & Hệ Thống Sàng Lọc Cổ Phiếu VN100",
            "proof_en": "Built an n8n news & technical analysis bot plus a VN100 screener scanning ~130 tickers across 8 quantitative strategies (Fibonacci, Ichimoku, RSI, ADX, backtesting), delivering 10% ROI on a $5,000 portfolio in 3 months.",
            "proof_vi": "Xây dựng bot n8n tổng hợp tin tức và phân tích kỹ thuật cùng hệ thống quét ~130 mã cổ phiếu VN100 qua 8 chiến lược (Fibonacci, Ichimoku, RSI, ADX, backtest), đạt lợi nhuận 10% trên danh mục 5.000 USD trong 3 tháng.",
            "screenshot": "assets/projects/stock-action-plan.png"
        },
        "hurea_hub": {
            "id": "hurea_hub",
            "title_en": "HuReA Hub - Internal HR ERP & 360 Evaluation Platform",
            "title_vi": "HuReA Hub - Hệ Thống Quản Trị Nhân Sự & Đánh Giá 360 Độ",
            "proof_en": "Developed an internal web ERP and landing portal for a 107-113+ member HR organization, digitizing member profiles, project staffing, 360-degree scoring, optimal meeting scheduling, and batch PDF/Excel reporting.",
            "proof_vi": "Phát triển hệ thống ERP nội bộ và landing page cho tổ chức 107-113+ thành viên CLB Nhân sự UEH, số hóa hồ sơ nhân sự, điều phối dự án, chấm điểm 360 độ, xếp lịch họp và xuất báo cáo PDF/Excel hàng loạt.",
            "screenshot": "assets/projects/04_trang_chu_dashboard.png"
        },
        "ai_automation": {
            "id": "ai_automation",
            "title_en": "AI Gen, Vibe Code Portals, n8n Pipelines & Google Omni / Veo 3 Video",
            "title_vi": "AI Gen, Vibe Code Web, Tự Động Hóa n8n/Make & Video AI Veo 3",
            "proof_en": "Shipped rapid web apps and internal portals via AI-assisted vibe coding, automated n8n/Make/Kodular/Botpress workflows, produced AI videos on Google Omni & Veo 3, and built AVI Health (Teachable Machine AI) + AVI Ship.",
            "proof_vi": "Triển khai nhanh web app và landing page bằng vibe code kết hợp tự động hóa n8n, Make, Kodular, Botpress; sản xuất video AI trên Google Omni & Veo 3; xây dựng AVI Health (Teachable Machine AI) và sàn AVI Ship.",
            "screenshot": "assets/projects/avi-health-thumb.png"
        },
        "vndeer": {
            "id": "vndeer",
            "title_en": "VNDEER - Disaster Relief Coordination System (Founder)",
            "title_vi": "VNDEER - Nền Tảng Điều Phối Cứu Trợ Thiên Tai (Founder)",
            "proof_en": "Founded and built a disaster relief coordination platform with real-time SOS mapping, VNeID QR recipient verification, emergency medical records (ICE), and hydropower flood alerts, supporting 30M+ VND in community fundraising.",
            "proof_vi": "Sáng lập và phát triển nền tảng điều phối cứu trợ thiên tai tích hợp bản đồ SOS thời gian thực, xác thực VNeID QR, hồ sơ y tế ICE và cảnh báo xả lũ, đồng hành gây quỹ hơn 30 triệu đồng.",
            "screenshot": "assets/projects/vndeer-thumb.png"
        },
        "leadership_service": {
            "id": "leadership_service",
            "title_en": "Teaching, Mentoring, Leadership & Grounded Customer Service",
            "title_vi": "Gia Sư, Trợ Giảng, Lãnh Đạo CLB & Chăm Sóc Khách Hàng",
            "proof_en": "Taught Physics and Mathematics to 6 students for 3 months in a charity class; Leader of Bond & Benefit team at Human Resources Apprentices Club (UEH); Member of Green Youth Lab at YAI (Unicef); part-time coffee shop service staff.",
            "proof_vi": "Trực tiếp giảng dạy môn Toán và Lý cho 6 học sinh trong 3 tháng tại lớp học tình thương; Leader team Bond & Benefit tại CLB Nhân sự UEH; Thành viên Green Youth Lab - YAI (Unicef); kinh nghiệm phục vụ quán cà phê.",
            "screenshot": "assets/projects/19_xep_lich_hop.png"
        }
    }
}

# ---------------------------------------------------------------------------
# 2. COMBINED WP:AISIGNS + CAREER-OPS CV-VOICE.MJS ANTI-AI RULES
# ---------------------------------------------------------------------------
BANNED_AI_PATTERNS = [
    # Wikipedia Signs of AI writing
    r"\bdelve\w*\b", r"\btapestry\b", r"\btestament\b", r"\bunderscor\w*\b",
    r"\bpivotal\b", r"\bcrucial\b", r"\bvibrant\b", r"\bintricate\w*\b",
    r"\bmeticulous\w*\b", r"\bgarner\w*\b", r"\bbolster\w*\b", r"\bfoster\w*\b",
    r"\binterplay\b", r"\blandscape\b", r"\brealm\b", r"\bsymphony\b",
    r"\bbeacon\b", r"\bembark\w*\b", r"\bunwavering\b", r"\bmultifaceted\b",
    r"\bboasts\b", r"\bshowcas\w*\b", r"\bhighlight(?:ing|s)?\b",
    r"\bemphasiz\w*\b", r"\benduring\b", r"\bsynerg\w*\b", r"\bleverag\w*\b",
    r"\badditionally,", r"\bfurthermore,", r"\bmoreover,",
    r"not only\b.*?\bbut also\b", r"not just\b.*?\bbut\b",
    r"stands as a", r"serves as a", r"marks a shift",
    r"hit the ground running", r"drive operational value",
    # career-ops cv-voice.mjs BANNED_PHRASES
    r"\bpassionate about\b", r"\bresults-oriented\b", r"\bresults-driven\b",
    r"\bproven track record\b", r"\bspearhead\w*\b", r"\bfacilitat\w*\b",
    r"\bcutting-edge\b", r"\bcutting edge\b", r"in today's fast-paced world",
    r"\bdemonstrated ability to\b", r"\bbest practices\b", r"\bsignificant impact\b",
    r"\bmeasurable impact\b", r"\borchestrat\w*\b", r"\bchampion\w*\b", r"\butiliz\w*\b",
    r"—",  # em-dash
    # Vietnamese AI cliches
    r"đóng vai trò then chốt", r"minh chứng sống động", r"bức tranh toàn cảnh",
    r"trong bối cảnh không ngừng", r"hơn thế nữa,", r"không chỉ\b.*?\bmà còn",
    r"khẳng định vị thế", r"tối ưu hóa vượt trội"
]

def check_ai_signs(text: str) -> list:
    hits = []
    low = text.lower()
    for pat in BANNED_AI_PATTERNS:
        m = re.search(pat, low)
        if m:
            hits.append(m.group(0))
    return hits

def sanitize_human_text(text: str) -> str:
    return text.replace("—", "-").replace("–", "-")

# ---------------------------------------------------------------------------
# 3. 15 EXPANDED CATEGORIES (CORE DOMAINS + EVENTS/SEASONAL + ZALO/PHONE + HR HUNT)
# ---------------------------------------------------------------------------
CATEGORIES = {
    "hr_talent": {"label": "Nhân sự (HR), Tuyển dụng (TA) & C&B", "icon": "fa-users-gear", "color": "#0EA5E9", "bg": "#E0F2FE"},
    "business_sales": {"label": "Kinh doanh, Sales, BD & Account", "icon": "fa-briefcase", "color": "#F97316", "bg": "#FFEDD5"},
    "assistant_ops": {"label": "Trợ lý (VA/EA), Vận hành, Admin & PM", "icon": "fa-clipboard-list", "color": "#6366F1", "bg": "#E0E7FF"},
    "marketing_content": {"label": "Marketing, Content, Social & Creator", "icon": "fa-bullhorn", "color": "#EC4899", "bg": "#FCE7F3"},
    "ecom_cs": {"label": "E-Commerce, Logistics & CSKH", "icon": "fa-cart-shopping", "color": "#14B8A6", "bg": "#CCFBF1"},
    "ai_vibe": {"label": "AI Gen, Vibe Code, Automation & Video", "icon": "fa-wand-magic-sparkles", "color": "#8B5CF6", "bg": "#EDE9FE"},
    "tutor_ta": {"label": "Trợ giảng & Gia sư (Toán/Lý, IELTS, MOS)", "icon": "fa-chalkboard-user", "color": "#D946EF", "bg": "#FAE8FF"},
    "admissions_sale": {"label": "Tư vấn Tuyển sinh & EdTech", "icon": "fa-headset", "color": "#F59E0B", "bg": "#FEF3C7"},
    "freelance_gig": {"label": "Outsource, Freelance & Dự án Ngắn hạn", "icon": "fa-laptop-code", "color": "#3B82F6", "bg": "#DBEAFE"},
    "event_seasonal": {"label": "Thời vụ, Sự kiện, PG/PB & Việc làm ngày", "icon": "fa-calendar-check", "color": "#E11D48", "bg": "#FFE4E6"},
    "zalo_phone": {"label": "Liên hệ SĐT / Zalo trực tiếp", "icon": "fa-comment-dots", "color": "#0068FF", "bg": "#DBEAFE"},
    "hr_hunt": {"label": "Săn HR / Gửi Chủ Động (Cold Outreach)", "icon": "fa-crosshairs", "color": "#7C3AED", "bg": "#EDE9FE"},
    "stock": {"label": "Chứng khoán, Phân tích & Đầu tư", "icon": "fa-chart-line", "color": "#0284C7", "bg": "#BAE6FD"},
    "finance": {"label": "Tài chính, Kế toán, Data & Excel/BI", "icon": "fa-coins", "color": "#10B981", "bg": "#D1FAE5"},
    "sales_esg": {"label": "Kinh doanh Quốc tế, XNK, ESG & NGO", "icon": "fa-earth-asia", "color": "#059669", "bg": "#D1FAE5"},
}

BANNED_SENIOR_OR_ENG_TITLE_RE = re.compile(
    r"\b(senior|sr\.?|staff|principal|lead(?!\s+(?:generation|research|gen|list))|head of|directors?|vp|vice president|chief|cto|cfo|cmo|coo|ceo|architects?|managers?|em|ems|founding|"
    r"engineers?|engineering|developers?|devs?|programmers?|swe|devops|sre|sres|sysadmins?|kubernetes|embedded|firmware|kernel|kỹ sư|lập trình viên|"
    r"endocrinologist|physician|nurse|therapist|doctor|clinical|pharmacist|attorney|lawyer|cpa|co-?founder|"
    r"4\+\s*years|5\+\s*years|6\+\s*years|7\+\s*years|8\+\s*years|10\+\s*years)\b",
    re.I,
)
ALLOWED_ROLE_OVERRIDE_RE = re.compile(
    r"\b(no-code|nocode|vibe code|vibe coding|tutor|gia sư|trợ giảng|assistant|trợ lý)\b",
    re.I,
)
HARD_ENGINEER_OR_SENIOR_RE = re.compile(
    r"\b(senior|sr\.?|staff|principal|lead(?!\s+(?:generation|research|gen|list))|head of|directors?|vp|chief|cto|cfo|cmo|coo|ceo|architects?|managers?|"
    r"software engineer\w*|backend|front-?end|full-?stack|devops|sre|platform engineer\w*|systems engineer\w*|ml engineer\w*|ai engineer\w*|"
    r"data engineer\w*|security engineer\w*|mobile engineer\w*|ios engineer\w*|android engineer\w*|blockchain engineer\w*|"
    r"smart contract|firmware|embedded|kernel|hardware engineer\w*|network engineer\w*|cloud engineer\w*|qa engineer\w*|test engineer\w*|kỹ sư)\b",
    re.I,
)
MANUAL_LABOR_BAN_RE = re.compile(
    r"(?:phụ bếp|rửa chén|rửa bát|tạp vụ|bảo vệ|giữ xe|tài xế|lái xe|công nhân|thợ hàn|thợ may|thợ điện|thợ mộc|thợ cơ khí|bốc xếp|phu hồ|thợ hồ|"
    r"giúp việc|vệ sinh công nghiệp|lắp đặt máy lạnh|đầu bếp|buồng phòng|bảo trì điện nước|sản xuất chỉ may|cân hóa chất|vận hành máy nhuộm)",
    re.I,
)
GARBAGE_TITLE_RE = re.compile(
    r"^(?:(?:remote|all|hybrid|onsite|on-site|in person|worldwide|europe|apac|anywhere|usa|uk|canada|full-time|part-time|part time|contract|multiple)(?:\s*(?:[/,|&-]|only|based)\s*(?:remote|all|hybrid|onsite|worldwide|europe|apac|anywhere|usa|uk|canada|full-time|part-time|contract))*$|"
    r"(?:san francisco|london|paris|berlin|dallas|new york|nyc|us-based|toronto|malibu|austin|boston|chicago|seattle|munich|amsterdam|singapore)(?:\s*[,|/].*)?$|"
    r"[\$€£]|hiring\b|equity\b|salary\b|gmt\b)",
    re.I,
)
ALLOWED_WORK_MODE_RE = re.compile(
    r"(remote|freelance|outsource|contract|part-?time|intern|thực tập|ctv|cộng tác|thời vụ|sự kiện|event|pg|pb|săn hr|cold outreach|zalo|entry|junior|fresher|trainee|associate|hybrid)",
    re.I,
)

def is_allowed_job_role(title: str, work_mode: str = "", loc: str = "", desc: str = "", company: str = "") -> bool:
    """Strictly exclude engineers/developers, senior/leadership, and manual labor; keep Intern, Junior, Associate, Part-time, Remote, Outsource, Event/Seasonal, Zalo, HR Hunt."""
    t = re.sub(r"\s+", " ", str(title or "")).strip()
    c = re.sub(r"\s+", " ", str(company or "")).strip()
    wm = str(work_mode or "").strip()
    l = str(loc or "").strip()
    if len(t) < 5:
        return False
    if MANUAL_LABOR_BAN_RE.search(t):
        return False
    if GARBAGE_TITLE_RE.match(t) or re.match(r"^[a-z0-9.-]+\.[a-z]{2,}$", t, re.I):
        return False
    if "," in t[:28] and re.search(r",\s*(?:CA|TX|NY|WA|MA|IL|FL|TN|AZ|ON|UK|DE|NL|CH|IN|MY|SG)\b", t):
        return False
    if HARD_ENGINEER_OR_SENIOR_RE.search(t) or HARD_ENGINEER_OR_SENIOR_RE.search(c):
        return False
    if BANNED_SENIOR_OR_ENG_TITLE_RE.search(t):
        if not ALLOWED_ROLE_OVERRIDE_RE.search(t) or re.search(r"\b(senior|sr\.?|lead(?!\s+(?:generation|research|gen|list))|principal|staff|director|manager|engineer|developer)\b", t, re.I):
            return False
    combined_mode = f"{wm} {t} {l}".lower()
    if not ALLOWED_WORK_MODE_RE.search(combined_mode):
        return False
    if any(bad in wm.lower() for bad in ("onsite only", "global onsite")) and "remote" not in wm.lower() and "intern" not in t.lower() and "part" not in wm.lower():
        return False
    return True

# ---------------------------------------------------------------------------
# 4. CAREER-OPS ATS REVERSE-ENGINEERING MODULE
#    (Mirroring ats-vendor.mjs, keyword-match.mjs, jd-skill-gap.mjs, pdf.md)
# ---------------------------------------------------------------------------
def detect_ats_vendor(apply_url: str, source: str, company: str, is_big_corp: bool = False) -> tuple:
    u = (apply_url or "").lower()
    s = (source or "").lower()
    if "myworkdayjobs" in u or "workday" in s:
        return "Workday ATS", "Enterprise ATS (Strict)"
    if "greenhouse.io" in u or "greenhouse" in s:
        return "Greenhouse ATS", "Enterprise ATS (Strict)"
    if "lever.co" in u or "lever" in s:
        return "Lever ATS", "Enterprise ATS (Strict)"
    if "ashbyhq" in u:
        return "Ashby ATS", "Enterprise ATS (Strict)"
    if "successfactors" in u or "jobs2web" in u or "sap" in s:
        return "SAP SuccessFactors", "Enterprise ATS (Strict)"
    if "taleo" in u or "oraclecloud" in u:
        return "Oracle Taleo ATS", "Enterprise ATS (Strict)"
    if "smartrecruiters" in u:
        return "SmartRecruiters ATS", "Enterprise ATS (Strict)"
    if "bamboohr" in u:
        return "BambooHR ATS", "Mid-Market ATS"
    if "facebook" in u or "fb" in s or "nhóm" in s or "group" in s:
        return "Facebook Group / Direct", "Direct Human Screen"
    if "topcv" in u or "topcv" in s or "vietnamworks" in u or "glints" in u or "vieclam24h" in u or "jobsgo" in u or "careerviet" in u:
        return "VN Portal AI Filter", "VN Portal ATS"
    if "linkedin" in u or "linkedin" in s:
        return "LinkedIn Easy/Recruiter ATS", "Enterprise ATS (Strict)"
    if is_big_corp or any(b in company.lower() for b in ["ssi", "vndirect", "vietcap", "hsc", "momo", "zalopay", "shopee", "fpt", "unilever", "pwc", "deloitte", "kpmg", "ey", "unicef", "undp", "dhl", "grab", "vng", "techcombank", "vpbank", "acb", "canonical", "gitlab", "deel", "wise"]):
        return "Enterprise AI CV Screener", "Enterprise ATS (Strict)"
    return "Direct HR / Startup Inbox", "Direct Human Screen"

def build_ats_profile(job: dict) -> dict:
    cat = job["category"]
    if cat == "assistant_pm":
        cat = "assistant_ops"
    vendor, tier = detect_ats_vendor(job.get("apply_url", ""), job.get("source", ""), job.get("company", ""), job.get("is_enterprise_ats", False))

    existing_map = {
        "hr_talent": ["HuReA Hub HR ERP (113+ users)", "Bond & Benefit Team Leader (UEH)", "360 Evaluation Automation", "MOS Expert", "IELTS 6.0"],
        "business_sales": ["International Business Major (UEH)", "B2B/Student Outreach & Fundraising (30M+ VND)", "Customer Service Experience", "n8n CRM Tracking", "IELTS 6.0"],
        "assistant_ops": ["Foundations of Project Management", "MOS Expert", "Google Data Analytics", "IELTS 6.0", "HuReA Hub ERP Scheduling"],
        "marketing_content": ["AI Video Creation (Google Omni & Veo 3)", "Landing Page & Portfolio Design", "IELTS 6.0 Bilingual Copy", "n8n Content Automation"],
        "ecom_cs": ["AVI Ship E-Commerce Prototype", "International Business (UEH)", "Customer Service Experience", "MOS Expert Excel", "Make/n8n Order Alerts"],
        "ai_vibe": ["n8n", "Make", "Botpress", "Kodular", "Google Omni", "Veo 3", "HTML/CSS/JS", "IELTS 6.0"],
        "tutor_ta": ["IELTS 6.0", "MOS Expert", "Math & Physics Tutoring (3 months)", "UEH Dual Major"],
        "admissions_sale": ["IELTS 6.0", "Customer Service (F&B)", "Fundraising (30M+ VND)", "Team Leadership (107+ members)"],
        "freelance_gig": ["n8n / Make Automation", "Landing Page & Web Portals", "Google Omni / Veo 3", "MOS Expert", "Google Data Analytics"],
        "event_seasonal": ["Bond & Benefit Event Leader (107+ members)", "Customer Service (F&B)", "IELTS 6.0 Bilingual Check-in", "UEH HCMC Campus Schedule"],
        "zalo_phone": ["Direct Phone/Zalo 0342381843", "UEH HCMC Onsite Ready", "IELTS 6.0 & MOS Expert", "Live Portfolio Demos"],
        "hr_hunt": ["UEH Dual Major (Stock Market & IB)", "HuReA Hub 113-User ERP", "n8n Finance Bot (10% ROI)", "IELTS 6.0 & MOS Expert"],
        "stock": ["Stock Market Major (UEH)", "VN100 Screening (~130 stocks)", "n8n Financial Bot (10% ROI)", "MOS Expert", "Google Data Analytics", "IELTS 6.0"],
        "finance": ["Google Data Analytics", "MOS Expert", "Stock Market & IB Major (UEH)", "n8n/Make Reporting", "IELTS 6.0"],
        "sales_esg": ["International Business (UEH)", "Universitas Airlangga Exchange", "ESG & Environmental Law", "YAI (Unicef) Green Youth Lab", "IELTS 6.0"]
    }
    supported_map = {
        "hr_talent": ["Candidate Screening & Interview Scheduling", "HRIS & People Data Hygiene", "Internal Bonding & Engagement Events", "Batch PDF/Excel Onboarding Reports"],
        "business_sales": ["Lead Qualification & Prospecting", "Client Discovery & Follow-Up", "Bilingual Pitch Decks (EN/VI)", "Pipeline Reporting in Excel/CRM"],
        "assistant_ops": ["Executive Scheduling", "360 Performance Tracking", "Cross-Team Coordination", "Bilingual Meeting Minutes"],
        "marketing_content": ["Short-Form Video Storyboarding", "Landing Page CRO & Copy", "Social Calendar Operations", "Competitor Content Research"],
        "ecom_cs": ["Marketplace Listing Optimization", "Ticket & Order Inquiry Handling", "Seller Support & SLA Tracking", "Daily Revenue Reconciliation"],
        "ai_vibe": ["AI Agent Workflows", "Vibe Coding / Rapid Prototyping", "AI Commercial Video Production", "Computer Vision (Teachable Machine)", "Internal ERP Deployment"],
        "tutor_ta": ["Classroom Management", "Lesson Scaffolding", "Bilingual Academic Support", "STEM Contest Mentoring (Top 25 Samsung)"],
        "admissions_sale": ["Consultative Student Advising", "Lead Follow-up CRM (n8n)", "Parent & Student Communication", "Event & Bonding Coordination"],
        "freelance_gig": ["End-to-End Client Delivery", "Automated Webhook Integration", "E-Commerce Storefront UI", "Batch PDF/Excel Reporting"],
        "event_seasonal": ["Guest Check-in & Booth Activation", "Event Logistics & Crowd Support", "Bilingual Visitor Guidance (EN/VI)", "Weekend / Evening Shift Availability"],
        "zalo_phone": ["Fast Zalo / Direct Call Follow-Up", "Instant PDF Portfolio & CV Sharing", "Flexible HCMC Onsite Shifts", "Rapid Interview Turnaround"],
        "hr_hunt": ["Proactive Intern / Part-Time Pitch", "Cross-Functional Support (Finance/HR/Ops/AI)", "Self-Starter Product Proof", "Flexible UEH Sophomore Availability"],
        "stock": ["Quantitative Strategy Backtesting", "Fibonacci / Ichimoku / RSI / ADX", "Risk:Reward & Position Sizing", "Automated News Aggregation"],
        "finance": ["Financial Data Cleaning", "KPI Dashboard Design", "Automated Reconciliation Workflows", "Quantitative Investment Tracking"],
        "sales_esg": ["Cross-Cultural Partnerships", "Disaster Relief GIS Coordination", "International Trade Documentation", "Community Fundraising Outreach"]
    }
    gap_map = {
        "hr_talent": ["2+ years full-cycle executive search agency tenure", "Vietnam Social Insurance (BHXH) offline filing at scale"],
        "business_sales": ["3+ years Enterprise B2B quota ownership", "Full-time 40h/week onsite field travel outside HCMC"],
        "assistant_ops": ["3+ years C-level EA tenure", "Full-time 40h/week onsite fixed schedule"],
        "marketing_content": ["Paid Ads media buying >$10k/month budget", "Studio cinema camera / DaVinci color grading"],
        "ecom_cs": ["Warehouse forklift/ERP SAP WM physical supervision", "3+ years Shopee Mall Key Account Manager tenure"],
        "ai_vibe": ["Production backend microservices at 100k+ QPS", "Custom LLM weight training from scratch"],
        "tutor_ta": ["Formal Ministry Pedagogy Degree (Su pham)", "IELTS 7.5+ (currently IELTS 6.0, ideal for Cap 1-2 & Pre-IELTS TA)"],
        "admissions_sale": ["2+ years full-time center manager quota", "Evening/weekend shifts need alignment with UEH exam weeks"],
        "freelance_gig": ["Long-term agency retainer portfolio", "Complex custom payment gateway security compliance"],
        "event_seasonal": ["Heavy stage rigging / lighting engineering", "Multi-day out-of-province roadshow travel during midterm weeks"],
        "zalo_phone": ["Confirm shift address & pay rate clearly on Zalo before onsite check-in"],
        "hr_hunt": ["Proactive outreach: company may not have an active posting; ask politely to keep CV on file for Intern/Part-time"],
        "stock": ["Full institutional DCF / Bloomberg Terminal tenure", "Securities practicing license (UBCKNN)"],
        "finance": ["BigQuery / SQL multi-million row enterprise DWH", "CPA / ACCA / CFA Level 1"],
        "sales_esg": ["ISO 14064 Greenhouse Gas Auditor License", "3+ years B2B Enterprise Account Executive quota"]
    }

    existing = existing_map.get(cat, existing_map["assistant_ops"])
    supported = supported_map.get(cat, supported_map["assistant_ops"])
    gaps = gap_map.get(cat, gap_map["assistant_ops"])

    base_cov = min(96, max(78, int((job.get("fit_score", 90) * 0.96))))
    return {
        "vendor": vendor,
        "tier": tier,
        "coverage_pct": base_cov,
        "existing_keywords": existing,
        "supported_keywords": supported,
        "honest_gap_keywords": gaps,
        "reverse_tips": [
            f"Vendor: {vendor} ({tier}) - Use single-column ATS layout (`Mẫu ATS Enterprise`) with no text inside images/tables.",
            f"6-Second Clarity Gate: Put exact target title '{job['title']}' + top metric in the first 3 lines of Summary.",
            f"ats-payload.mjs Fold: Convert skill badges into comma-separated text under canonical 'Core Competencies' & 'Skills' headers.",
            "Strict Non-Fabrication: Include only Existing + Supported keywords; address Honest Gaps briefly in Cover Letter."
        ]
    }

# ---------------------------------------------------------------------------
# 5. NATURAL NON-AI SUBJECT LINE OPTIMIZER & TAILORED PACKAGE BUILDER
# ---------------------------------------------------------------------------

VERIFIED_DOMAIN_EMAILS = {
    "make.com": "hr@make.com",
    "haravan.com": "hr@haravan.com",
    "sapo.vn": "tuyendung@sapo.vn",
    "mindx.edu.vn": "tuyendung@mindx.edu.vn",
    "topcv.vn": "hr@topcv.vn",
    "mservice.com.vn": "tuyendung@mservice.com.vn",
    "imerit.net": "hr@imerit.net",
    "automattic.com": "jobs@automattic.com",
    "canonical.com": "hr@canonical.com",
    "buffer.com": "hello@buffer.com",
    "certik.com": "careers@certik.com",
    "glints.com": "hi@glints.com",
    "kms-technology.com": "career@kms-technology.com",
    "ahamove.com": "talent@ahamove.com",
    "ghn.vn": "talent@ghn.vn",
    "giaohangtietkiem.vn": "tuyendung@giaohangtietkiem.vn",
    "coolmate.me": "tuyendung@coolmate.me",
    "concung.com": "hr@concung.com",
    "cellphones.com.vn": "tuyendung@cellphones.com.vn",
    "gearvn.com": "tuyendung@gearvn.com",
    "kpmg.com": "career@kpmg.com",
    "acbs.com.vn": "hr@acbs.com.vn",
    "vnpay.vn": "tuyendung@vnpay.vn",
    "topdev.vn": "hr@topdev.vn",
    "vieclam24h.vn": "hr@vieclam24h.vn",
    "apollo.edu.vn": "hr@apollo.edu.vn",
    "prepedu.com": "tuyendung@prepedu.com",
    "jaxtina.com": "tuyendung@jaxtina.com",
    "langmaster.edu.vn": "tuyendung@langmaster.edu.vn",
    "stepup.edu.vn": "hr@stepup.edu.vn",
    "funix.edu.vn": "tuyendung@funix.edu.vn",
    "coderschool.vn": "hr@coderschool.vn",
    "sapp.edu.vn": "tuyendung@sapp.edu.vn",
    "seongon.com": "tuyendung@seongon.com",
    "chinmedia.vn": "hr@chinmedia.vn",
    "pmax.com.vn": "hr@pmax.com.vn",
    "1office.vn": "hr@1office.vn",
    "base.vn": "hr@base.vn",
}


def resolve_hr_email(company: str, apply_url: str, desc_txt: str, market: str = "Global Remote") -> str:
    """Extract explicit hiring email verbatim from JD (filtering traps/bounces) or match clean verified domain."""
    extracted = email_hygiene.extract_hiring_email(desc_txt or "")
    if extracted:
        return extracted
    try:
        from urllib.parse import urlparse
        host = urlparse(apply_url or "").netloc.lower()
        clean_host = re.sub(r"^(www\.|careers\.|jobs\.|about\.|tuyendung\.)", "", host)
        if clean_host in VERIFIED_DOMAIN_EMAILS:
            cand = VERIFIED_DOMAIN_EMAILS[clean_host]
            blocked, _ = email_hygiene.is_blocklisted(cand)
            if not blocked:
                return cand
    except Exception:
        pass
    return ""

def format_application_subject(title: str) -> str:
    """Build mandatory standardized email subject line for Nguyen Tran Tien Phuc."""
    clean_role = re.sub(r"^\s*(?:\[[^\]]+\]\s*)+", "", str(title or "")).strip()
    clean_role = re.sub(r"\s+", " ", clean_role).strip(" -–—:|")
    if len(clean_role) > 90:
        clean_role = clean_role[:87].rsplit(" ", 1)[0].strip()
    if not clean_role:
        clean_role = "ỨNG TUYỂN"
    return f"MAIL ỨNG TUYỂN VỊ TRÍ {clean_role.upper()} - NGUYỄN TRẦN TIẾN PHÚC"


def build_subject_variants(job: dict) -> dict:
    """Return standardized application email subject across all variants."""
    std = sanitize_human_text(format_application_subject(job.get("title", "")))
    return {
        "hr_natural": std,
        "proof_direct": std,
        "fb_hcm_parttime": std,
        "short_casual": std,
    }

def build_tailored_package(job: dict) -> dict:
    cat = job["category"]
    if cat == "assistant_pm":
        cat = "assistant_ops"
    company = job["company"]
    title = job["title"]
    is_vn = job.get("market") == "Vietnam"

    cv_configs = {
        "hr_talent": {
            "en": "UEH sophomore and Bond & Benefit team leader at the Human Resources Apprentices Club (107+ members). Built HuReA Hub, an internal HR ERP supporting member records, project staffing, 360 evaluations, scheduling, and PDF/Excel exports.",
            "vi": "Sinh viên năm 2 UEH, Leader team Bond & Benefit tại CLB Chuyên viên Nhân sự Tập sự (107+ thành viên). Tự xây cổng quản trị nhân sự HuReA Hub quản lý hồ sơ, điều phối dự án, đánh giá 360 độ, xếp lịch họp và xuất PDF/Excel.",
            "project_order": ["hurea_hub", "leadership_service", "vndeer", "ai_automation"],
            "skills": ["HR Operations & Bonding (107+ members)", "HuReA Hub ERP & 360 Eval", "Candidate Screening & Scheduling", "MOS Expert Excel", "IELTS 6.0"]
        },
        "business_sales": {
            "en": "International Business & Stock Market sophomore at UEH with IELTS 6.0, Indonesia exchange study, 30M+ VND community fundraising outreach, and practical customer service experience. Uses n8n and MOS Expert Excel to track B2B/B2C leads reliably.",
            "vi": "Sinh viên năm 2 song ngành Kinh doanh Quốc tế & Chứng khoán UEH, IELTS 6.0, từng trao đổi tại Indonesia, tham gia gây quỹ hơn 30 triệu đồng và có kinh nghiệm phục vụ khách hàng. Thành thạo Excel MOS Expert và n8n để theo dõi data khách hàng.",
            "project_order": ["vndeer", "leadership_service", "hurea_hub", "ai_automation"],
            "skills": ["B2B/B2C Lead Outreach", "IELTS 6.0 Communication", "Fundraising (30M+ VND)", "Customer Service", "CRM & n8n Automation", "MOS Expert"]
        },
        "assistant_ops": {
            "en": "Organized UEH sophomore holding Foundations of Project Management and MOS Expert certifications. Led Bond & Benefit team operations for 107+ members and built the HuReA Hub ERP (scheduling, 360 evaluations, batch PDF/Excel exports).",
            "vi": "Sinh viên năm 2 UEH sở hữu chứng chỉ Foundations of Project Management và MOS Expert. Giữ vai trò Leader team Bond & Benefit (107+ thành viên) và tự xây cổng quản trị HuReA Hub (xếp lịch họp, đánh giá 360 độ, xuất PDF/Excel).",
            "project_order": ["hurea_hub", "leadership_service", "vndeer", "ai_automation"],
            "skills": ["Foundations of Project Management", "MOS Expert & Scheduling", "Executive Calendar & Minutes", "n8n Inbox & Sheet Automation", "IELTS 6.0"]
        },
        "marketing_content": {
            "en": "Creative UEH International Business sophomore producing commercial AI videos on Google Omni and Veo 3, rapid landing pages, bilingual EN/VI copy (IELTS 6.0), and automated social/news workflows using n8n and Make.",
            "vi": "Sinh viên năm 2 Kinh doanh Quốc tế UEH trực tiếp sản xuất video AI trên Google Omni & Veo 3, dựng Landing Page bán hàng, viết nội dung song ngữ EN/VI (IELTS 6.0) và tự động hóa đăng tin/báo cáo qua n8n, Make.",
            "project_order": ["ai_automation", "vndeer", "hurea_hub", "leadership_service"],
            "skills": ["AI Video (Google Omni & Veo 3)", "Bilingual Copywriting (EN/VI)", "Landing Page Building", "n8n Social & Content Workflows", "IELTS 6.0"]
        },
        "ecom_cs": {
            "en": "International Business sophomore at UEH combining hands-on F&B customer service habits, the AVI Ship e-commerce prototype, MOS Expert Excel tracking, and Make/n8n workflows for fast order & ticket support.",
            "vi": "Sinh viên năm 2 Kinh doanh Quốc tế UEH kết hợp kinh nghiệm CSKH trực tiếp, dự án sàn thương mại AVI Ship, chứng chỉ Excel MOS Expert và tự động hóa đơn hàng qua Make/n8n.",
            "project_order": ["ai_automation", "leadership_service", "hurea_hub", "vndeer"],
            "skills": ["Customer Support & Service", "E-Commerce Ops (AVI Ship)", "MOS Expert Order Reconciliation", "n8n/Botpress Ticket Routing", "IELTS 6.0"]
        },
        "ai_vibe": {
            "en": "UEH sophomore building rapid web apps via AI-assisted vibe coding, n8n/Make/Botpress/Kodular automation, and commercial AI videos on Google Omni and Veo 3. Shipped an n8n stock bot (10% ROI in 3 months) and a 113-user internal web ERP.",
            "vi": "Sinh viên năm 2 UEH chuyên triển khai nhanh ứng dụng web bằng vibe code, luồng tự động hóa n8n/Make/Botpress/Kodular và sản xuất video AI trên Google Omni, Veo 3. Đã hoàn thiện bot tài chính n8n (10% ROI/3 tháng) và web ERP cho 113+ thành viên.",
            "project_order": ["ai_automation", "stock_bot", "hurea_hub", "vndeer"],
            "skills": ["n8n & Make Automation", "Vibe Coding Web Apps", "Google Omni & Veo 3 AI Video", "Botpress & Kodular", "Teachable Machine CV", "IELTS 6.0"]
        },
        "tutor_ta": {
            "en": "UEH Dual-Major sophomore with 3 months of hands-on Physics and Math teaching experience for 6 students, IELTS 6.0, MOS Expert, and Top 25 Samsung Solve For Tomorrow recognition. Available onsite across HCMC districts or online.",
            "vi": "Sinh viên năm 2 song ngành UEH có 3 tháng kinh nghiệm trực tiếp giảng dạy Toán và Lý cho 6 học sinh lớp tình thương, chứng chỉ IELTS 6.0, MOS Expert và Top 25 Samsung Solve For Tomorrow. Linh hoạt dạy trực tiếp tại TP.HCM hoặc online.",
            "project_order": ["leadership_service", "ai_automation", "hurea_hub", "vndeer"],
            "skills": ["Math & Physics Tutoring (Cấp 1-2)", "IELTS 6.0 Teaching Support", "MOS Expert (Office/Excel)", "STEM & Scratch/Web Mentoring", "Patience & Clear Explanation"]
        },
        "admissions_sale": {
            "en": "International Business & Stock Market sophomore at UEH with IELTS 6.0, Indonesia exchange experience (Universitas Airlangga), 30M+ VND community fundraising outreach, and frontline customer service experience. Ready for HCMC onsite part-time or remote advising.",
            "vi": "Sinh viên năm 2 song ngành Kinh doanh Quốc tế & Chứng khoán tại UEH, IELTS 6.0, từng trao đổi tại Indonesia (Universitas Airlangga), tham gia gây quỹ hơn 30 triệu đồng và có kinh nghiệm phục vụ khách hàng trực tiếp. Linh hoạt ca làm tại TP.HCM hoặc remote.",
            "project_order": ["leadership_service", "vndeer", "hurea_hub", "ai_automation"],
            "skills": ["Consultative Student Advising", "IELTS 6.0 Communication", "Customer Service & Empathy", "CRM & n8n Lead Tracking", "MOS Expert", "Teamwork (107+ members)"]
        },
        "freelance_gig": {
            "en": "Independent builder offering rapid turnaround on landing pages, internal web portals, n8n/Make/Botpress automations, AI promotional videos (Google Omni/Veo 3), and Excel/Google Data Analytics reporting. Portfolio with 5 live demos ready to review.",
            "vi": "Freelancer thực chiến nhận triển khai nhanh Landing Page, web quản trị nội bộ, tự động hóa n8n/Make/Botpress, video AI quảng cáo (Google Omni/Veo 3) và làm sạch dữ liệu Excel/Báo cáo. Đã có 5 sản phẩm chạy thật trên Portfolio.",
            "project_order": ["ai_automation", "hurea_hub", "stock_bot", "vndeer"],
            "skills": ["Landing Page & Web Portals", "n8n / Make / Botpress Setup", "AI Video (Google Omni, Veo 3)", "Excel MOS Expert & Data Cleaning", "Fast Remote Delivery"]
        },
        "event_seasonal": {
            "en": "Energetic UEH sophomore living in Ho Chi Minh City with IELTS 6.0, frontline coffee shop customer service experience, and club leadership organizing bonding events for 107+ students. Available for weekend/evening events, exhibitions, roadshows, and seasonal shifts.",
            "vi": "Sinh viên năm 2 UEH sinh sống tại TP.HCM, có IELTS 6.0, từng đi làm thêm phục vụ quán cà phê và giữ vai trò Leader team Bond & Benefit điều phối sự kiện cho 107+ thành viên CLB Nhân sự. Sẵn sàng nhận ca sự kiện, hội chợ, check-in, PG/PB và việc làm thời vụ.",
            "project_order": ["leadership_service", "hurea_hub", "vndeer", "ai_automation"],
            "skills": ["Event Check-in & Coordination", "Customer Service (F&B)", "Bilingual Guest Support (IELTS 6.0)", "Team Bonding (107+ members)", "Flexible HCMC Shifts"]
        },
        "zalo_phone": {
            "en": "UEH sophomore in Ho Chi Minh City available immediately for onsite part-time, event, tutoring, or remote support work. Fast direct communication via Phone/Zalo (0342381843) with verifiable portfolio and MOS Expert / IELTS 6.0 credentials.",
            "vi": "Sinh viên năm 2 UEH tại TP.HCM sẵn sàng đi làm ngay các vị trí part-time, sự kiện, trợ giảng hoặc văn phòng linh hoạt. Trao đổi trực tiếp qua SĐT/Zalo 0342381843 kèm hồ sơ Portfolio và chứng chỉ IELTS 6.0, MOS Expert.",
            "project_order": ["leadership_service", "hurea_hub", "ai_automation", "vndeer"],
            "skills": ["Direct Phone/Zalo 0342381843", "HCMC Onsite Ready", "IELTS 6.0 & MOS Expert", "Customer Service & Ops", "Fast Turnaround"]
        },
        "hr_hunt": {
            "en": "Proactive UEH sophomore dual-majoring in Stock Market & International Business (Indonesia exchange alum) reaching out for Internship or Part-time opportunities. Proven builder of HuReA Hub (113-user HR ERP), n8n stock screener (10% ROI), and AI commercial videos.",
            "vi": "Sinh viên năm 2 song ngành Thị trường Chứng khoán & Kinh doanh Quốc tế (UEH), từng trao đổi tại Indonesia, chủ động liên hệ bộ phận HR bày tỏ nguyện vọng Thực tập hoặc Part-time. Đã tự triển khai cổng quản trị HuReA Hub (113+ thành viên), bot chứng khoán n8n (10% ROI) và video AI.",
            "project_order": ["hurea_hub", "stock_bot", "ai_automation", "vndeer"],
            "skills": ["Proactive Intern / Part-time", "UEH Stock Market & IB", "HuReA Hub & n8n Automation", "MOS Expert & Google Data Analytics", "IELTS 6.0"]
        },
        "stock": {
            "en": "Dual-major sophomore in Stock Market & International Business at UEH. Built an n8n investment news and technical analysis bot plus a VN100 stock screener (~130 tickers across 8 quantitative strategies), earning 10% ROI on a $5,000 portfolio in 3 months.",
            "vi": "Sinh viên năm 2 song ngành Thị trường Chứng khoán & Kinh doanh Quốc tế tại UEH. Tự xây dựng bot n8n tổng hợp tin tức và bộ lọc kỹ thuật ~130 mã VN100 (Fibonacci, Ichimoku, RSI, ADX), đạt 10% lợi nhuận trên vốn 5.000 USD sau 3 tháng.",
            "project_order": ["stock_bot", "ai_automation", "hurea_hub", "vndeer"],
            "skills": ["VN100 Quantitative Screening", "n8n Financial News Bot", "Backtesting & Risk:Reward", "Google Data Analytics", "MOS Expert", "IELTS 6.0"]
        },
        "finance": {
            "en": "UEH Stock Market & International Business sophomore combining Google Data Analytics and MOS Expert credentials with automated n8n financial analysis (10% ROI in 3 months) and real-time reporting dashboards for 113+ users.",
            "vi": "Sinh viên năm 2 UEH kết hợp nền tảng Tài chính - Chứng khoán với chứng chỉ Google Data Analytics, MOS Expert, bot phân tích tài chính n8n (10% lợi nhuận/3 tháng) và hệ thống báo cáo cho 113+ thành viên.",
            "project_order": ["stock_bot", "hurea_hub", "ai_automation", "vndeer"],
            "skills": ["Google Data Analytics", "MOS Expert (Excel)", "Financial Data Analysis", "n8n & Make Pipelines", "Batch PDF/Excel Reporting", "IELTS 6.0"]
        },
        "sales_esg": {
            "en": "International Business & Stock Market sophomore at UEH with exchange study in Sustainable Business & Environmental Law (Universitas Airlangga), Green Youth Lab (Unicef), AVI Ship e-commerce prototype, and VNDEER founder (30M+ VND raised).",
            "vi": "Sinh viên năm 2 song ngành Kinh doanh Quốc tế & Chứng khoán UEH, từng trao đổi Kinh doanh Bền vững & Luật Môi trường tại Indonesia, hoàn thành Green Youth Lab (Unicef), sáng lập VNDEER (quỹ 30+ triệu đồng) và xây sàn TMĐT AVI Ship.",
            "project_order": ["vndeer", "ai_automation", "leadership_service", "hurea_hub"],
            "skills": ["International Business & Trade", "ESG & Environmental Law", "Unicef Green Youth Lab", "E-Commerce Ops (AVI Ship)", "IELTS 6.0"]
        }
    }

    cfg = cv_configs.get(cat, cv_configs["assistant_ops"])
    work_email = "tonyphucnguyen.work@gmail.com"
    sig_phone_en = "Phone: 0342381843" if is_vn else "WhatsApp: +84342381843"
    sig_phone_vi = "SĐT/Zalo: 0342381843" if is_vn else "WhatsApp: +84342381843"

    # Cover letters written in crisp, human-like voice (0 banned words)
    if cat == "tutor_ta":
        cl_en = (
            f"Dear {company} Academic Team,\n\n"
            f"I am applying for the {title} role in Ho Chi Minh City / online. I am a second-year student at UEH holding an IELTS 6.0 score, MOS Expert certification, and Top 25 recognition in Samsung Solve For Tomorrow.\n\n"
            f"Previously, I spent 3 months teaching Physics and Mathematics to 6 students in a charity class. That experience taught me how to break down abstract formulas into simple step-by-step exercises and stay patient when primary or middle-school students lose focus. I also led member activities for over 107 students in our university club.\n\n"
            f"I live in Ho Chi Minh City and can commit to fixed evening or weekend shifts across central districts or online sessions. Thank you for reviewing my profile at https://tonykosuy.github.io/portfolio/.\n\n"
            f"Best regards,\nNguyen Tran Tien Phuc\n{sig_phone_en} | Email: {work_email}"
        )
        cl_vi = (
            f"Kính gửi Anh/Chị Phụ trách Tuyển dụng {company},\n\n"
            f"Em là Nguyễn Trần Tiến Phúc, sinh viên năm 2 song ngành Thị trường Chứng khoán và Kinh doanh Quốc tế tại Đại học Kinh tế TP.HCM (UEH). Em viết thư này để ứng tuyển vị trí {title}.\n\n"
            f"Trước đây, em có 3 tháng trực tiếp đứng lớp dạy môn Toán và Vật lý cho 6 em học sinh tại lớp học tình thương. Quá trình kèm cặp sát sao giúp em biết cách giải thích chậm rãi, đặt câu hỏi gợi mở và giữ không khí lớp học thoải mái cho học sinh Cấp 1, Cấp 2. Ngoài ra, em có chứng chỉ IELTS 6.0, MOS Expert và từng đạt Top 25 cuộc thi Samsung Solve For Tomorrow cùng nhiều giải Nhì Khoa học kỹ thuật cấp Tỉnh.\n\n"
            f"Hiện em đang sinh sống tại TP.HCM nên rất thuận tiện nhận lớp onsite hoặc trợ giảng theo ca linh hoạt buổi tối và cuối tuần. Anh/Chị có thể xem thêm hồ sơ và các dự án giáo dục/công nghệ của em tại https://tonykosuy.github.io/portfolio/.\n\n"
            f"Em rất mong có cơ hội trao đổi thêm hoặc tham gia dạy thử theo sắp xếp của trung tâm/quý phụ huynh.\n\n"
            f"Trân trọng,\nNguyễn Trần Tiến Phúc\n{sig_phone_vi} | Email: {work_email}"
        )
    elif cat == "admissions_sale":
        cl_en = (
            f"Dear {company} Team,\n\n"
            f"I am applying for the {title} part-time role. As an International Business sophomore at UEH with IELTS 6.0 and exchange experience at Universitas Airlangga in Indonesia, I enjoy talking with students and parents about study pathways and practical skills.\n\n"
            f"I combine frontline service habits from working at a coffee shop with structured coordination from leading the Bond & Benefit team at my university HR club (107+ members) and raising over 30M VND for our VNDEER community project. I also use n8n and Excel (MOS Expert) to keep student follow-up sheets clean without dropping leads.\n\n"
            f"I am based in Ho Chi Minh City and ready for flexible onsite shifts or remote counseling. My portfolio is available at https://tonykosuy.github.io/portfolio/.\n\n"
            f"Best regards,\nNguyen Tran Tien Phuc\n{sig_phone_en} | Email: {work_email}"
        )
        cl_vi = (
            f"Kính gửi Anh/Chị Bộ phận Tuyển dụng {company},\n\n"
            f"Em là Nguyễn Trần Tiến Phúc, sinh viên năm 2 song ngành Kinh doanh Quốc tế & Thị trường Chứng khoán tại UEH. Em xin ứng tuyển vị trí {title}.\n\n"
            f"Điểm phù hợp của em cho công việc tư vấn tuyển sinh đến từ 3 trải nghiệm thực tế: (1) từng đi làm thêm phục vụ quán cà phê nên quen giao tiếp lịch sự và xử lý yêu cầu khách hàng nhanh; (2) giữ vai trò Leader team Bond & Benefit tại CLB Nhân sự UEH (107+ thành viên) và tham gia gây quỹ hơn 30 triệu đồng cho dự án VNDEER; (3) có chứng chỉ IELTS 6.0, từng đi trao đổi sinh viên tại Indonesia và thành thạo Excel (MOS Expert) để theo dõi danh sách học viên.\n\n"
            f"Em đang ở TP.HCM nên sẵn sàng làm part-time tại văn phòng/trung tâm hoặc tư vấn online theo ca linh hoạt. Em gửi kèm Portfolio cá nhân tại https://tonykosuy.github.io/portfolio/ để Anh/Chị tham khảo.\n\n"
            f"Cảm ơn Anh/Chị đã xem xét hồ sơ!\n\n"
            f"Trân trọng,\nNguyễn Trần Tiến Phúc\n{sig_phone_vi} | Email: {work_email}"
        )
    elif cat in ("ai_vibe", "freelance_gig"):
        cl_en = (
            f"Dear {company} Team,\n\n"
            f"I am applying for the {title} opportunity. I build practical web tools, n8n/Make automation workflows, chatbots, and AI video assets alongside my finance studies at UEH.\n\n"
            f"You can inspect working examples directly on my portfolio (https://tonykosuy.github.io/portfolio/):\n"
            f"- AI Automation & Bots: Built an n8n news and technical analysis bot (10% ROI on $5,000 in 3 months) plus Botpress/Kodular/Make workflows.\n"
            f"- Vibe-Coded Web & ERP: Built landing pages and HuReA Hub, a real-time web ERP managing 113+ members, 360 evaluations, and batch Excel/PDF exports.\n"
            f"- AI Video Production: Conceptualized and produced AI promotional clips using Google Omni and Veo 3.\n\n"
            f"I turn briefs around quickly, communicate clearly in English (IELTS 6.0) and Vietnamese, and am available immediately for remote or HCMC part-time collaboration.\n\n"
            f"Best regards,\nNguyen Tran Tien Phuc\n{sig_phone_en} | Email: {work_email}"
        )
        cl_vi = (
            f"Kính gửi Anh/Chị {company},\n\n"
            f"Em là Nguyễn Trần Tiến Phúc, sinh viên năm 2 UEH chuyên triển khai sản phẩm thực tế bằng Vibe Code Web, Automation (n8n, Make, Botpress) và sản xuất Video AI (Google Omni, Veo 3). Em gửi hồ sơ ứng tuyển cho đầu việc {title}.\n\n"
            f"Anh/Chị có thể xem ngay sản phẩm chạy thật (có video demo và ảnh giao diện) trên Portfolio của em tại https://tonykosuy.github.io/portfolio/:\n"
            f"- Tự động hóa n8n & Make: Làm bot tổng hợp tin tức & lọc ~130 mã cổ phiếu VN100 (đạt 10% lợi nhuận/3 tháng trên vốn $5,000), cùng trợ lý AI AVI Health tích hợp Teachable Machine.\n"
            f"- Vibe Code Web App & Landing Page: Tự xây dựng hệ thống quản trị nội bộ HuReA Hub cho 113+ thành viên, sàn thương mại AVI Ship và bản đồ cứu trợ VNDEER.\n"
            f"- Dựng Video AI: Lên ý tưởng kịch bản và tạo phim quảng cáo AI trên Google Omni và Veo 3.\n\n"
            f"Em có thể nhận việc ngay theo hình thức remote, freelance theo đầu sản phẩm hoặc part-time tại TP.HCM. Rất mong được trao đổi về yêu cầu cụ thể và làm bài test ngắn nếu cần.\n\n"
            f"Trân trọng,\nNguyễn Trần Tiến Phúc\n{sig_phone_vi} | Email: {work_email}"
        )
    elif cat == "hr_hunt":
        cl_en = (
            f"Dear {company} Human Resources & Talent Team,\n\n"
            f"I am reaching out proactively to express my strong interest in any upcoming Internship, Trainee, or Part-time opportunities at {company}, even if a matching role is not currently listed publicly.\n\n"
            f"I am a second-year dual-major student in Stock Market and International Business at UEH (Ho Chi Minh City) and completed an exchange term in Sustainable Business at Universitas Airlangga (Indonesia). Outside classes, I shipped practical work that you can inspect at https://tonykosuy.github.io/portfolio/:\n"
            f"- HR & Operations: Led the Bond & Benefit team (107+ members) and built HuReA Hub, an internal HR web ERP with 360 evaluations, scheduling, and batch PDF/Excel exports.\n"
            f"- Finance, Data & Automation: Built an n8n news & VN100 screener bot (10% ROI on $5,000 in 3 months) alongside Google Data Analytics and MOS Expert credentials.\n"
            f"- Media & Communication: IELTS 6.0 and hands-on AI video creation (Google Omni & Veo 3).\n\n"
            f"If your team ever needs an energetic sophomore to support operations, research, data, HR, or marketing part-time in Ho Chi Minh City (or remotely), I would be grateful if you could keep my CV on file.\n\n"
            f"Best regards,\nNguyen Tran Tien Phuc\n{sig_phone_en} | Email: {work_email}"
        )
        cl_vi = (
            f"Kính gửi Anh/Chị Bộ phận Nhân sự & Tuyển dụng {company},\n\n"
            f"Em là Nguyễn Trần Tiến Phúc, hiện là sinh viên năm 2 song ngành Thị trường Chứng khoán và Kinh doanh Quốc tế tại Đại học Kinh tế TP.HCM (UEH), từng tham gia chương trình trao đổi sinh viên tại Universitas Airlangga (Indonesia).\n\n"
            f"Dù hiện tại bên mình chưa mở tin tuyển dụng phù hợp công khai, em xin phép chủ động gửi CV để bày tỏ mong muốn được đồng hành cùng {company} ở vị trí Thực tập sinh, CTV hoặc Part-time trong thời gian tới.\n\n"
            f"Một vài sản phẩm thực tế em đã hoàn thiện (xem trực tiếp tại https://tonykosuy.github.io/portfolio/):\n"
            f"- Nhân sự & Vận hành: Leader team Bond & Benefit tại CLB Nhân sự UEH (107+ thành viên) và tự xây cổng quản trị HuReA Hub hỗ trợ xếp lịch họp, đánh giá 360 độ và xuất báo cáo PDF/Excel.\n"
            f"- Dữ liệu, Tài chính & Tự động hóa: Sở hữu chứng chỉ Google Data Analytics, MOS Expert, IELTS 6.0; tự xây bot n8n tổng hợp tin và sàng lọc ~130 mã VN100 (đạt 10% lợi nhuận/3 tháng).\n"
            f"- Nội dung & Sản phẩm số: Dựng Landing Page, Chatbot Botpress và video AI trên Google Omni / Veo 3.\n\n"
            f"Nếu quý công ty có nhu cầu cần sinh viên nhanh nhẹn hỗ trợ part-time tại TP.HCM hoặc làm từ xa, rất mong Anh/Chị lưu hồ sơ và cho em cơ hội trao đổi ngắn.\n\n"
            f"Trân trọng cảm ơn Anh/Chị!\nNguyễn Trần Tiến Phúc\n{sig_phone_vi} | Email: {work_email}"
        )
    elif cat in ("event_seasonal", "zalo_phone"):
        cl_en = (
            f"Dear {company} Team,\n\n"
            f"I am applying for the {title} opportunity in Ho Chi Minh City. I am a second-year student at UEH with IELTS 6.0, MOS Expert certification, frontline customer service experience, and club leadership coordinating activities for 107+ students.\n\n"
            f"I am reliable, punctual, comfortable communicating in both Vietnamese and English with guests or customers, and ready to take immediate evening, weekend, or flexible daytime shifts.\n\n"
            f"Best regards,\nNguyen Tran Tien Phuc\n{sig_phone_en} | Email: {work_email}"
        )
        cl_vi = (
            f"Kính gửi Anh/Chị {company},\n\n"
            f"Em là Nguyễn Trần Tiến Phúc, sinh viên năm 2 ĐH Kinh tế TP.HCM (UEH). Em xin đăng ký tham gia công việc {title}.\n\n"
            f"Em từng đi làm thêm phục vụ quán cà phê nên quen giao tiếp lịch sự, nhanh nhẹn xử lý tình huống trực tiếp với khách; đồng thời là Leader team Bond & Benefit tại CLB Nhân sự UEH (107+ thành viên) nên quen điều phối hoạt động sự kiện và làm việc nhóm. Em có IELTS 6.0 nên hỗ trợ tốt cả khách Việt Nam lẫn khách nước ngoài.\n\n"
            f"Em ở TP.HCM và có thể nhận ca linh hoạt buổi tối, cuối tuần hoặc các ngày sự kiện ngay. Rất mong Anh/Chị phản hồi qua SĐT/Zalo 0342381843.\n\n"
            f"Trân trọng,\nNguyễn Trần Tiến Phúc\n{sig_phone_vi} | Email: {work_email}"
        )
    else:
        # Stock, Finance, Assistant/PM, Sales/ESG - crisp human style
        p_id = cfg["project_order"][0]
        proof_en = CANDIDATE_PROFILE["projects"][p_id]["proof_en"]
        proof_vi = CANDIDATE_PROFILE["projects"][p_id]["proof_vi"]
        cl_en = (
            f"Dear {company} Hiring Team,\n\n"
            f"I am writing to apply for the {title} role at {company}. I am a second-year dual-major student in Stock Market and International Business at UEH (Ho Chi Minh City), and I completed an academic exchange in Sustainable Business and Environmental Law at Universitas Airlangga (Indonesia).\n\n"
            f"My practical experience fits this position well:\n"
            f"- {proof_en}\n"
            f"- Verified credentials: IELTS 6.0, Google Data Analytics, MOS Expert (08/2026), and Foundations of Project Management.\n\n"
            f"As a sophomore, I still have much to learn from an experienced team, and I make up for early seniority by documenting workflows clearly and shipping reliable work on time. Live screenshots and demos are available at https://tonykosuy.github.io/portfolio/.\n\n"
            f"Thank you for reading my application. I welcome a brief interview at your convenience.\n\n"
            f"Best regards,\nNguyen Tran Tien Phuc\n{sig_phone_en} | Email: {work_email}"
        )
        cl_vi = (
            f"Kính gửi Anh/Chị Bộ phận Tuyển dụng {company},\n\n"
            f"Em là Nguyễn Trần Tiến Phúc, sinh viên năm 2 song ngành Thị trường Chứng khoán và Kinh doanh Quốc tế tại ĐH Kinh tế TP.HCM (UEH), từng tham gia chương trình trao đổi về Kinh doanh Bền vững tại Universitas Airlangga (Indonesia). Em gửi hồ sơ ứng tuyển vị trí {title} tại {company}.\n\n"
            f"Những minh chứng thực tế của em phù hợp với công việc này:\n"
            f"- {proof_vi}\n"
            f"- Chứng chỉ: IELTS 6.0, Google Data Analytics, MOS Expert (08/2026), Foundations of Project Management.\n\n"
            f"Là sinh viên năm 2, em luôn thẳng thắn nhìn nhận những điểm cần học hỏi thêm từ anh/chị đi trước, đồng thời chủ động sắp xếp lịch học tại TP.HCM (hoặc làm việc từ xa) để đảm bảo tiến độ công việc. Anh/Chị có thể xem chi tiết sản phẩm thực tế tại https://tonykosuy.github.io/portfolio/.\n\n"
            f"Em cảm ơn Anh/Chị đã dành thời gian xem hồ sơ và rất mong có cơ hội phỏng vấn.\n\n"
            f"Trân trọng,\nNguyễn Trần Tiến Phúc\n{sig_phone_vi} | Email: {work_email}"
        )

    subjects = build_subject_variants(job)
    default_subject = subjects["hr_natural"]

    p0 = cfg["project_order"][0]
    if cat == "hr_hunt":
        if is_vn and job.get("lang", "VI/EN") != "EN":
            email_body = (
                f"Chào Anh/Chị Bộ phận Nhân sự {company},\n\n"
                f"Em là Nguyễn Trần Tiến Phúc, sinh viên năm 2 song ngành Thị trường Chứng khoán & Kinh doanh Quốc tế tại ĐH Kinh tế TP.HCM (UEH), từng đi trao đổi sinh viên tại Universitas Airlangga (Indonesia). Dù hiện tại quý công ty chưa đăng tuyển công khai vị trí phù hợp, em xin phép chủ động gửi CV để bày tỏ mong muốn thực tập hoặc cộng tác part-time cùng {company}.\n\n"
                f"Một số kết quả thực tế em đã tự làm:\n"
                f"- {CANDIDATE_PROFILE['projects'][p0]['proof_vi']}\n"
                f"- Chứng chỉ: IELTS 6.0, Google Data Analytics, MOS Expert, Foundations of Project Management.\n\n"
                f"Em gửi kèm CV PDF (CV_Phuc_Nguyen_VI.pdf): https://tonykosuy.github.io/semi-auto-job-hub/assets/CV_Phuc_Nguyen_VI.pdf\nPortfolio kèm demo chạy thật: https://tonykosuy.github.io/portfolio/\n\n"
                f"Nếu team mình có nhu cầu hỗ trợ thực tập hoặc part-time trong thời gian tới, rất mong Anh/Chị lưu hồ sơ và phản hồi cho em nhé.\n\n"
                f"Trân trọng,\nNguyễn Trần Tiến Phúc\n{sig_phone_vi} | Email: {work_email}"
            )
        else:
            email_body = (
                f"Hi {company} Talent & HR Team,\n\n"
                f"I am Nguyen Tran Tien Phuc, a second-year Dual-Major student (Stock Market & International Business at UEH, Ho Chi Minh City; exchange alum at Universitas Airlangga, Indonesia). Even if a matching role is not currently posted, I am writing proactively to express my interest in Internship or Part-time opportunities with {company}.\n\n"
                f"Quick proof of work from my portfolio:\n"
                f"- {CANDIDATE_PROFILE['projects'][p0]['proof_en']}\n"
                f"- Credentials: IELTS 6.0, Google Data Analytics, MOS Expert, Foundations of Project Management.\n\n"
                f"Attached PDF CV (CV_Phuc_Nguyen_EN.pdf): https://tonykosuy.github.io/semi-auto-job-hub/assets/CV_Phuc_Nguyen_EN.pdf\nLive product demos: https://tonykosuy.github.io/portfolio/\n\n"
                f"Thank you for keeping my profile in mind for upcoming openings.\n\n"
                f"Best regards,\nNguyen Tran Tien Phuc\n{sig_phone_en} | Email: {work_email}"
            )
    elif is_vn and job.get("lang", "VI/EN") != "EN":
        email_body = (
            f"Chào Anh/Chị Bộ phận Tuyển dụng {company},\n\n"
            f"Em là Nguyễn Trần Tiến Phúc, sinh viên năm 2 song ngành Thị trường Chứng khoán & Kinh doanh Quốc tế (UEH, TP.HCM). Em xin gửi hồ sơ ứng tuyển vị trí {title} ({job['work_mode']}).\n\n"
            f"Thông tin nhanh phù hợp với yêu cầu bên mình:\n"
            f"- {CANDIDATE_PROFILE['projects'][p0]['proof_vi']}\n"
            f"- Chứng chỉ: IELTS 6.0, Google Data Analytics, MOS Expert, Foundations of Project Management.\n\n"
            f"Em đính kèm CV PDF (CV_Phuc_Nguyen_VI.pdf) đã điều chỉnh riêng cho vị trí này: https://tonykosuy.github.io/semi-auto-job-hub/assets/CV_Phuc_Nguyen_VI.pdf\nAnh/Chị cũng có thể xem thêm ảnh và video demo sản phẩm em từng làm tại: https://tonykosuy.github.io/portfolio/\n\n"
            f"Cảm ơn Anh/Chị đã xem tin nhắn. Mong sớm nhận được phản hồi từ anh/chị.\n\n"
            f"Trân trọng,\nNguyễn Trần Tiến Phúc\n{sig_phone_vi} | Email: {work_email}"
        )
    else:
        email_body = (
            f"Hi {company} Hiring Team,\n\n"
            f"I am Nguyen Tran Tien Phuc, a second-year Dual-Major student (Stock Market & International Business at UEH, Ho Chi Minh City), applying for the {title} ({job['work_mode']}) position.\n\n"
            f"Two relevant examples from my work:\n"
            f"- {CANDIDATE_PROFILE['projects'][p0]['proof_en']}\n"
            f"- Credentials: IELTS 6.0, Google Data Analytics, MOS Expert, Foundations of Project Management.\n\n"
            f"Attached PDF CV (CV_Phuc_Nguyen_EN.pdf): https://tonykosuy.github.io/semi-auto-job-hub/assets/CV_Phuc_Nguyen_EN.pdf\nYou can also inspect live product demos on my portfolio: https://tonykosuy.github.io/portfolio/\n\n"
            f"Thank you for your time, and I look forward to hearing from you.\n\n"
            f"Best regards,\nNguyen Tran Tien Phuc\n{sig_phone_en} | Email: {work_email}"
        )

    zalo_msg = (
        f"Chào anh/chị {company}, em là Phúc (SV năm 2 UEH tại TP.HCM, IELTS 6.0, MOS Expert). "
        f"Em thấy tin bên mình đang cần {title} nên nhắn xin ứng tuyển ạ. "
        f"Em từng làm phục vụ, dạy kèm 3 tháng và Leader team 107+ thành viên, có thể nhận lịch linh hoạt ngay. "
        f"Portfolio của em: https://tonykosuy.github.io/portfolio/ — SĐT/Zalo: 0342381843. Cảm ơn anh/chị!"
    )

    return {
        "cv_summary_en": sanitize_human_text(cfg["en"]),
        "cv_summary_vi": sanitize_human_text(cfg["vi"]),
        "project_order": cfg["project_order"],
        "highlighted_skills": cfg["skills"],
        "cover_letter_en": sanitize_human_text(cl_en),
        "cover_letter_vi": sanitize_human_text(cl_vi),
        "email_subject": default_subject,
        "subject_variants": subjects,
        "email_body": sanitize_human_text(email_body),
        "zalo_message": sanitize_human_text(zalo_msg),
    }

# ---------------------------------------------------------------------------
# 6. VISUAL JOB SNAPSHOT SVG GENERATOR
# ---------------------------------------------------------------------------
def generate_job_snapshot_svg(job: dict) -> str:
    cat_info = CATEGORIES[job["category"]]
    accent = cat_info["color"]
    bg_pill = cat_info["bg"]

    def esc(s):
        return html.escape(str(s), quote=True)

    title_line = job["title"][:44] + ("..." if len(job["title"]) > 44 else "")
    comp_line = job["company"][:32]
    loc_line = f"{job['location']} | {job['work_mode']}"[:48]
    sal_line = job.get("salary", "Competitive / Negotiable")[:34]
    portal = job.get("source", "Job Board")[:24]
    fit = job.get("fit_score", 90)
    ats_vendor = job.get("ats_profile", {}).get("vendor", "Direct Screen")[:24]
    initials = "".join([w[0] for w in job["company"].split()[:2] if w]).upper() or "JB"

    tags = job.get("tags", [])[:3]
    tag_svgs = []
    x_pos = 24
    for t in tags:
        tw = min(142, max(62, len(t) * 7 + 22))
        if x_pos + tw > 440:
            break
        tag_svgs.append(
            f'<rect x="{x_pos}" y="196" width="{tw}" height="24" rx="6" fill="#1E293B" stroke="#334155" stroke-width="1"/>'
            f'<text x="{x_pos + tw/2}" y="212" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="11" font-weight="600" fill="#CBD5E1" text-anchor="middle">{esc(t[:17])}</text>'
        )
        x_pos += tw + 8

    badge_txt = "LIVE API" if job.get("is_live_scraped") else ats_vendor.upper()[:16]
    badge_bg = "#065F46" if job.get("is_live_scraped") else "#1E293B"
    badge_stroke = "#10B981" if job.get("is_live_scraped") else accent

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="480" height="260" viewBox="0 0 480 260">
  <defs>
    <linearGradient id="bg_{esc(job['id'])}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0F172A"/>
      <stop offset="100%" stop-color="#1E293B"/>
    </linearGradient>
    <linearGradient id="bar_{esc(job['id'])}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{accent}"/>
      <stop offset="100%" stop-color="#38BDF8"/>
    </linearGradient>
  </defs>
  <rect width="480" height="260" rx="14" fill="url(#bg_{esc(job['id'])})"/>
  <rect x="0" y="0" width="480" height="5" fill="url(#bar_{esc(job['id'])})"/>
  <circle cx="24" cy="27" r="4.5" fill="#EF4444"/>
  <circle cx="39" cy="27" r="4.5" fill="#F59E0B"/>
  <circle cx="54" cy="27" r="4.5" fill="#10B981"/>
  <rect x="70" y="18" width="246" height="18" rx="5" fill="#0B1120"/>
  <text x="80" y="31" font-family="Consolas,monospace" font-size="10" fill="#94A3B8">{esc(portal)} | {esc(job['id'])}</text>
  <rect x="328" y="16" width="132" height="22" rx="11" fill="{badge_bg}" stroke="{badge_stroke}" stroke-width="1"/>
  <text x="394" y="31" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="10" font-weight="700" fill="#E2E8F0" text-anchor="middle">{esc(badge_txt)}</text>
  <line x1="20" y1="48" x2="460" y2="48" stroke="#334155" stroke-width="1"/>
  <rect x="24" y="64" width="52" height="52" rx="12" fill="{bg_pill}"/>
  <text x="50" y="97" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="20" font-weight="800" fill="{accent}" text-anchor="middle">{esc(initials)}</text>
  <text x="90" y="83" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="16" font-weight="800" fill="#F8FAFC">{esc(title_line)}</text>
  <text x="90" y="106" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="13" font-weight="600" fill="{accent}">{esc(comp_line)}</text>
  <rect x="24" y="132" width="432" height="50" rx="10" fill="#0B1120" stroke="#1E293B" stroke-width="1"/>
  <text x="38" y="153" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="12" fill="#CBD5E1">Location: {esc(loc_line)}</text>
  <text x="38" y="172" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="12" font-weight="700" fill="#34D399">Pay: {esc(sal_line)}</text>
  <rect x="372" y="140" width="74" height="34" rx="8" fill="{accent}" fill-opacity="0.18" stroke="{accent}" stroke-width="1.2"/>
  <text x="409" y="162" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="13" font-weight="800" fill="#F8FAFC" text-anchor="middle">{fit}% FIT</text>
  {''.join(tag_svgs)}
  <text x="24" y="244" font-family="Inter,Segoe UI,Arial,sans-serif" font-size="10.5" fill="#94A3B8">ATS Coverage: {job.get('ats_profile',{}).get('coverage_pct',90)}% | {esc(job.get('matched_evidence', ['UEH Dual Major'])[0][:48])}</text>
</svg>'''

    out_path = JOBS_IMG_DIR / f"{job['id']}.svg"
    out_path.write_text(svg, encoding="utf-8")
    return f"assets/jobs/{job['id']}.svg"

# ---------------------------------------------------------------------------
# 7. LIVE MULTI-PORTAL REMOTE SCRAPER (12 CATEGORIES, ZERO ENGINEER/SENIOR)
# ---------------------------------------------------------------------------
def classify_live_job(title: str, desc: str, cats: list) -> str:
    tl = title.lower()
    cat_txt = " ".join([str(c) for c in cats if c]).lower()
    desc_short = desc[:600].lower()

    if any(k in tl for k in ["sự kiện", "thời vụ", "pg", "pb", "roadshow", "activation", "sampling", "lễ tân sự kiện", "check-in", "lương ngày", "hội chợ", "banquet", "event staff", "event crew", "brand ambassador"]):
        return "event_seasonal"
    if any(k in tl for k in ["hr ", "human resource", "talent acquisition", "recruiter", "recruiting", "people ops", "c&b", "payroll", "nhân sự", "tuyển dụng"]):
        return "hr_talent"
    if any(k in tl for k in ["tutor", "teacher", "teaching assistant", "instructor", "mentor", "grader", "gia sư", "trợ giảng"]):
        return "tutor_ta"
    if any(k in tl for k in ["admission", "enrollment", "student advisor", "counselor", "telesales", "tuyển sinh"]):
        return "admissions_sale"
    if any(k in tl for k in ["business development", "bdr", "sdr", "sales", "account executive", "account coordinator", "kinh doanh", "partnership"]):
        return "business_sales"
    if any(k in tl for k in ["marketing", "content", "copywriter", "social media", "seo", "creator", "brand", "writer", "pr ", "communications"]):
        return "marketing_content"
    if any(k in tl for k in ["e-commerce", "ecommerce", "shopee", "tiktok shop", "logistics", "customer success", "customer support", "cskh", "happiness", "order", "merchandis"]):
        return "ecom_cs"
    if any(k in tl for k in ["virtual assistant", "executive assistant", "assistant", "admin", "coordinator", "project", "operations", "pmo", "trợ lý", "hành chính", "điều phối"]):
        return "assistant_ops"
    if any(k in tl for k in ["outsource", "freelance", "contractor", "gig", "upwork", "project-based", "translator", "dịch thuật", "ctv"]):
        return "freelance_gig"
    if any(k in tl for k in ["n8n", "zapier", "make", "automation", "chatbot", "ai ", "no-code", "nocode", "vibe", "video", "prompt", "annotat", "ai trainer"]):
        return "ai_vibe"
    if any(k in tl for k in ["stock", "equity", "trading", "quant", "securities", "investment", "portfolio", "brokerage", "chứng khoán"]):
        return "stock"
    if any(k in tl for k in ["finance", "financial", "accounting", "bookkeep", "data analyst", "analytics", "fintech", "crypto", "bi analyst", "receivable", "kế toán", "tài chính"]):
        return "finance"
    if any(k in tl for k in ["esg", "sustainab", "climate", "ngo", "import", "export", "xuất nhập khẩu", "csr", "unicef", "undp"]):
        return "sales_esg"

    txt = f"{cat_txt} {desc_short}"
    if any(k in txt for k in ["thời vụ", "sự kiện", "roadshow", "lương ngày", "pg/pb"]):
        return "event_seasonal"
    if any(k in txt for k in ["recruiting", "talent acquisition", "human resources", "people operations"]):
        return "hr_talent"
    if any(k in txt for k in ["marketing", "content", "social media", "seo"]):
        return "marketing_content"
    if any(k in txt for k in ["customer support", "e-commerce", "logistics", "fulfillment"]):
        return "ecom_cs"
    if any(k in txt for k in ["sales", "business development", "lead generation"]):
        return "business_sales"
    if any(k in txt for k in ["n8n", "automation", "chatbot", "ai tool", "video"]):
        return "ai_vibe"
    if any(k in txt for k in ["financial", "data analyst", "accounting", "fintech"]):
        return "finance"
    if any(k in txt for k in ["esg", "sustainability", "climate", "international trade"]):
        return "sales_esg"
    return "assistant_ops"

def is_entry_or_junior_friendly(title: str, loc: str, desc: str, work_mode: str = "Remote Quốc tế", company: str = "") -> bool:
    if not is_allowed_job_role(title, work_mode, loc, desc, company):
        return False
    tl = title.lower()
    ll = (loc or "").lower().strip()
    dl = (ll + " " + desc[:700]).lower()

    bad_non_business = [
        "physician", "nurse", "therapist", "endocrinologist", "attorney", "lawyer", "counsel",
        "pharmacist", "patient", "mcat", "clinical", "medical", "veterinar", "dentist",
        "spanish", "french", "german", "japanese", "korean", "portuguese", "italian", "dutch",
        "tier iii", "cpa"
    ]
    if any(bad in tl for bad in bad_non_business):
        return False

    global_ok = any(ok in ll for ok in ["worldwide", "anywhere", "apac", "asia", "vietnam", "global", "remote"]) or ll == ""
    restricted_regions = [
        "united states", "usa", "us only", "canada", "united kingdom", "uk only",
        "emea", "europe", "germany", "france", "switzerland", "latam", "japan", "mexico",
        "brazil", "austria", "belgium", "netherlands", "spain", "poland", "ireland", "menlo park", "texas", "california"
    ]
    if any(reg in ll for reg in restricted_regions) and not any(ok in ll for ok in ["worldwide", "anywhere", "apac", "asia", "vietnam", "global"]):
        return False
    if any(block in dl for block in ["us citizen", "security clearance", "must reside in the us", "must be located in the united states", "authorized to work in the u.s"]):
        return False
    return global_ok

def score_live_job(title: str, loc: str, desc: str) -> tuple:
    base = 80
    tl = title.lower()
    dl = desc.lower()
    ll = loc.lower()
    if any(k in tl for k in ["intern", "junior", "associate", "assistant", "analyst", "coordinator", "part-time", "part time", "tutor", "trainer", "hr", "sales", "marketing"]):
        base += 7
    if any(k in ll for k in ["worldwide", "anywhere", "apac", "asia", "vietnam", "global", "remote"]):
        base += 5
    if any(k in dl for k in ["excel", "data", "n8n", "automation", "ai", "research", "finance", "project", "english", "operations", "recruiting", "crm"]):
        base += 4
    score = min(96, base)
    dims = {
        "skills": min(98, score + 1),
        "evidence": min(95, score - 1),
        "domain": min(96, score),
        "remote_fit": 96 if any(k in ll for k in ["worldwide", "anywhere", "apac", "global"]) else 86,
        "career_value": min(95, score)
    }
    return score, dims

def fetch_live_remote_jobs(max_per_source=14) -> list:
    scraped = []
    seen_keys = set()
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) SemiAutoJobHub/2.0"}

    def add_job(source, title, company, url, location, salary, tags, desc_html, pub_date=""):
        clean_title = html.unescape(str(title or "")).strip()
        clean_comp = html.unescape(str(company or "")).strip()
        if not clean_title or not clean_comp:
            return
        key = re.sub(r"[^a-z0-9]", "", (clean_comp + clean_title).lower())[:40]
        if key in seen_keys:
            return
        desc_txt = re.sub(r"<[^>]+>", " ", html.unescape(str(desc_html or "")))
        desc_txt = re.sub(r"\s+", " ", desc_txt).strip()
        if not is_entry_or_junior_friendly(clean_title, str(location or ""), desc_txt, "Remote Quốc tế", clean_comp):
            return
        seen_keys.add(key)

        cat = classify_live_job(clean_title, desc_txt, tags)
        fit_score, dims = score_live_job(clean_title, str(location or ""), desc_txt)
        clean_url = email_hygiene.normalize_job_url(str(url or ""))
        if not clean_url:
            return
        hr_email = resolve_hr_email(clean_comp, clean_url, desc_txt, "Global Remote")
        if hr_email:
            v = email_hygiene.validate_email_for_send(hr_email, check_mx=False)
            if not v["ok"]:
                hr_email = ""
        phone, zalo_url = email_hygiene.extract_vn_phone_zalo(desc_txt)
        if not hr_email and phone:
            cat = "zalo_phone"

        loc_str = str(location or "Worldwide Remote").strip() or "Worldwide Remote"
        work_mode = "Remote Quốc tế"
        if "freelance" in clean_title.lower() or "contract" in clean_title.lower():
            work_mode = "Freelance Remote"
        elif "part" in clean_title.lower() or "part-time" in desc_txt[:300].lower():
            work_mode = "Part-time Remote"
        elif "intern" in clean_title.lower():
            work_mode = "Remote Intern"

        jid = f"live_{source.lower()}_{len(scraped)+1:03d}"
        proof_map = {
            "hr_talent": CANDIDATE_PROFILE["projects"]["hurea_hub"]["proof_en"],
            "business_sales": CANDIDATE_PROFILE["projects"]["vndeer"]["proof_en"],
            "assistant_ops": CANDIDATE_PROFILE["projects"]["hurea_hub"]["proof_en"],
            "marketing_content": CANDIDATE_PROFILE["projects"]["ai_automation"]["proof_en"],
            "ecom_cs": CANDIDATE_PROFILE["projects"]["leadership_service"]["proof_en"],
            "ai_vibe": CANDIDATE_PROFILE["projects"]["ai_automation"]["proof_en"],
            "tutor_ta": CANDIDATE_PROFILE["projects"]["leadership_service"]["proof_en"],
            "admissions_sale": CANDIDATE_PROFILE["projects"]["leadership_service"]["proof_en"],
            "freelance_gig": CANDIDATE_PROFILE["projects"]["ai_automation"]["proof_en"],
            "event_seasonal": CANDIDATE_PROFILE["projects"]["leadership_service"]["proof_en"],
            "zalo_phone": CANDIDATE_PROFILE["projects"]["leadership_service"]["proof_en"],
            "hr_hunt": CANDIDATE_PROFILE["projects"]["hurea_hub"]["proof_en"],
            "stock": CANDIDATE_PROFILE["projects"]["stock_bot"]["proof_en"],
            "finance": CANDIDATE_PROFILE["projects"]["stock_bot"]["proof_en"],
            "sales_esg": CANDIDATE_PROFILE["projects"]["vndeer"]["proof_en"],
        }

        job_obj = {
            "id": jid,
            "title": clean_title,
            "company": clean_comp,
            "category": cat,
            "market": "Global Remote",
            "location": loc_str[:48],
            "work_mode": work_mode,
            "salary": str(salary or "Competitive Remote USD")[:40],
            "source": source,
            "apply_url": clean_url,
            "hr_email": hr_email,
            "contact_phone": phone,
            "zalo_url": zalo_url,
            "contact_type": "email" if hr_email else ("zalo_phone_only" if phone else "portal_only"),
            "lang": "EN",
            "fit_score": fit_score,
            "dimensions": dims,
            "is_live_scraped": True,
            "is_enterprise_ats": False,
            "is_fb_linkedin": False,
            "published_at": str(pub_date or datetime.now().strftime("%Y-%m-%d"))[:10],
            "tags": [str(t)[:22] for t in (tags or [])[:4] if t] or [CATEGORIES[cat]["label"]],
            "summary": desc_txt[:340] + ("..." if len(desc_txt) > 340 else ""),
            "matched_evidence": [
                proof_map.get(cat, CANDIDATE_PROFILE["projects"]["hurea_hub"]["proof_en"]),
                "IELTS 6.0, Google Data Analytics, MOS Expert & UEH Dual Major"
            ],
            "honest_gap": "Live scraped global remote posting; confirm async GMT+7 overlap and schedule before applying.",
            "recruiter_critique": [
                f"Verified real-time opening from {source} matching your practical portfolio.",
                "Use the ATS Enterprise template for automated portal filtering."
            ]
        }
        job_obj["ats_profile"] = build_ats_profile(job_obj)
        job_obj["tailored"] = build_tailored_package(job_obj)
        scraped.append(job_obj)

    for src, url in [
        ("Remotive", "https://remotive.com/api/remote-jobs?limit=80"),
        ("WorkingNomads", "https://www.workingnomads.com/api/exposed_jobs/"),
        ("Jobicy", "https://jobicy.com/api/v2/remote-jobs?count=50"),
        ("RemoteOK", "https://remoteok.com/api"),
        ("Himalayas", "https://himalayas.app/jobs/api?limit=60"),
        ("Arbeitnow", "https://www.arbeitnow.com/api/job-board-api"),
    ]:
        try:
            r = requests.get(url, headers=headers, timeout=10)
            if r.status_code != 200:
                continue
            data = r.json()
            count_here = 0
            if src == "Remotive":
                for j in data.get("jobs", []):
                    if count_here >= max_per_source: break
                    before = len(scraped)
                    add_job(src, j.get("title"), j.get("company_name"), j.get("url"),
                            j.get("candidate_required_location", "Worldwide"), j.get("salary") or "Competitive Remote USD",
                            j.get("tags") or [j.get("category", "Remote")], j.get("description", ""), j.get("publication_date", ""))
                    if len(scraped) > before: count_here += 1
            elif src == "WorkingNomads":
                for j in data[:120]:
                    if count_here >= max_per_source: break
                    before = len(scraped)
                    add_job(src, j.get("title"), j.get("company_name"), j.get("url"),
                            j.get("location", "Anywhere"), "Remote Competitive USD",
                            [j.get("category_name", "Remote")], j.get("description", ""), j.get("pub_date", ""))
                    if len(scraped) > before: count_here += 1
            elif src == "Jobicy":
                for j in data.get("jobs", []):
                    if count_here >= max_per_source: break
                    sal = f"{j.get('annualSalaryMin')}-{j.get('annualSalaryMax')} {j.get('salaryCurrency','USD')}/yr" if j.get("annualSalaryMin") else "Competitive Remote"
                    ind = j.get("jobIndustry") if isinstance(j.get("jobIndustry"), list) else [j.get("jobIndustry", "Remote")]
                    before = len(scraped)
                    add_job(src, j.get("jobTitle"), j.get("companyName"), j.get("url"),
                            j.get("jobGeo", "Worldwide"), sal, ind, j.get("jobDescription") or j.get("jobExcerpt", ""), j.get("pubDate", ""))
                    if len(scraped) > before: count_here += 1
            elif src == "RemoteOK":
                for j in data[1:120]:
                    if count_here >= max_per_source: break
                    sal = f"${j.get('salary_min')} - ${j.get('salary_max')}/yr" if j.get("salary_min") else "Remote USD"
                    before = len(scraped)
                    add_job(src, j.get("position"), j.get("company"), j.get("apply_url") or j.get("url"),
                            j.get("location") or "Worldwide Remote", sal, j.get("tags") or ["Remote"], j.get("description", ""), j.get("date", ""))
                    if len(scraped) > before: count_here += 1
            elif src == "Himalayas":
                for j in data.get("jobs", []):
                    if count_here >= max_per_source: break
                    locs = ", ".join(j.get("locationRestrictions") or ["Worldwide"])
                    sal = f"{j.get('minSalary')}-{j.get('maxSalary')} {j.get('currency','USD')}" if j.get("minSalary") else "Competitive Remote"
                    before = len(scraped)
                    add_job(src, j.get("title"), j.get("companyName"), j.get("applicationLink") or j.get("guid"),
                            locs, sal, j.get("categories") or ["Remote"], j.get("description") or j.get("excerpt", ""))
                    if len(scraped) > before: count_here += 1
            elif src == "Arbeitnow":
                for j in data.get("data", []):
                    if count_here >= max_per_source: break
                    if not j.get("remote"): continue
                    before = len(scraped)
                    add_job(src, j.get("title"), j.get("company_name"), j.get("url"),
                            "Remote / " + str(j.get("location", "Worldwide")), "Competitive Remote",
                            j.get("tags") or ["Remote"], j.get("description", ""))
                    if len(scraped) > before: count_here += 1
        except Exception as e:
            print(f"{src} error:", e)

    return scraped

def fetch_remoteintech_targets(seen_keys: set) -> list:
    targets = [
        ("buffer.md", "Remote Social Media & Growth Assistant", "marketing_content", ["Social Media Ops", "Async Global", "IELTS 6.0"]),
        ("doist.md", "Junior Operations & Customer Support Specialist (Remote)", "ecom_cs", ["Async Productivity", "Support", "MOS Expert"]),
        ("gitlab.md", "Junior Data & Business Operations Intern (Remote)", "finance", ["Remote-First", "Data Analytics", "Async Ops"]),
        ("automattic.md", "Happiness & Customer Operations Specialist (Remote)", "ecom_cs", ["Customer Success", "Remote Worldwide", "Web Tools"]),
        ("ghost.md", "Junior No-Code & Automation Operations (Remote)", "ai_vibe", ["Open Source Web", "Automation", "Remote"]),
        ("toggl.md", "Junior Product & Operations Assistant (Remote)", "assistant_ops", ["Time Tracking", "Remote Ops", "Project Mgmt"]),
        ("canonical.md", "Junior Business & Market Research Analyst (Remote)", "business_sales", ["Global Market", "Data Analytics", "IELTS 6.0"]),
        ("wise.md", "Fintech Operations & Compliance Intern (Remote APAC)", "finance", ["Cross-Border Fintech", "International Business", "Data"]),
        ("zapier.md", "Workflow Automation Support Specialist (Remote)", "ai_vibe", ["No-Code Automation", "Webhooks", "Remote-First"]),
        ("15five.md", "People Ops & HR Tech Associate (Remote)", "hr_talent", ["HR Tech", "360 Review", "Remote"]),
    ]
    headers = {"User-Agent": "Mozilla/5.0"}
    added = []
    for fname, role_title, cat, tags in targets:
        try:
            r = requests.get(f"https://raw.githubusercontent.com/remoteintech/remote-jobs/main/src/companies/{fname}", headers=headers, timeout=6)
            if r.status_code != 200: continue
            txt = r.text
            title_m = re.search(r'title:\s*"?([^\n"]+)"?', txt)
            careers_m = re.search(r'careers_url:\s*(\S+)', txt)
            comp = title_m.group(1).strip() if title_m else fname.replace(".md", "").title()
            careers_url = email_hygiene.normalize_job_url(careers_m.group(1).strip() if careers_m else "https://github.com/remoteintech/remote-jobs")
            key = re.sub(r"[^a-z0-9]", "", (comp + role_title).lower())[:40]
            if key in seen_keys: continue
            seen_keys.add(key)

            jid = f"rit_{fname.replace('.md','')}"
            resolved_em = resolve_hr_email(comp, careers_url, "", "Global Remote")
            job_obj = {
                "id": jid,
                "title": role_title,
                "company": comp,
                "category": cat,
                "market": "Global Remote",
                "location": "Worldwide / Remote-First",
                "work_mode": "Remote Quốc tế",
                "salary": "Global Remote USD",
                "source": "remoteintech/remote-jobs",
                "apply_url": careers_url,
                "hr_email": resolved_em,
                "contact_type": "email" if resolved_em else "portal_only",
                "lang": "EN",
                "fit_score": 89,
                "dimensions": {"skills": 89, "evidence": 88, "domain": 90, "remote_fit": 98, "career_value": 95},
                "is_live_scraped": True,
                "is_enterprise_ats": True,
                "is_fb_linkedin": False,
                "published_at": datetime.now().strftime("%Y-%m-%d"),
                "tags": tags,
                "summary": f"Verified remote-first company from remoteintech/remote-jobs ({comp}). Apply through their official ATS careers portal for junior/intern/associate remote tracks.",
                "matched_evidence": [
                    CANDIDATE_PROFILE["projects"]["hurea_hub"]["proof_en"],
                    "UEH Dual Major + IELTS 6.0 + Google Data Analytics"
                ],
                "honest_gap": "Target junior/associate postings on their remote careers portal.",
                "recruiter_critique": [f"{comp} uses async remote-first hiring; use the ATS Enterprise CV template."]
            }
            job_obj["ats_profile"] = build_ats_profile(job_obj)
            job_obj["tailored"] = build_tailored_package(job_obj)
            added.append(job_obj)
        except Exception:
            pass
    return added

# ---------------------------------------------------------------------------
# 8. EXPANDED CURATED JOBS (12 CATEGORIES, ZERO ENGINEER/SENIOR, REMOTE/FREELANCE/INTERN/PART-TIME)
# ---------------------------------------------------------------------------
def j_item(jid, title, company, cat, market, loc, mode, sal, src, url, email="", lang="VI/EN", fit=92, tags=None, summary="", ev=None, gap="", crit=None, enterprise=False, fb_li=False, phone="", is_hr_hunt=False):
    clean_url = email_hygiene.normalize_job_url(url)
    clean_em = (email or "").strip()
    if clean_em:
        v = email_hygiene.validate_email_for_send(clean_em, check_mx=False)
        if not v["ok"]:
            clean_em = ""
    clean_phone = (phone or "").strip()
    zalo_url = f"https://zalo.me/{clean_phone}" if clean_phone else ""
    ctype = "email" if clean_em else ("zalo_phone_only" if clean_phone else "portal_only")
    return {
        "id": jid, "title": title, "company": company, "category": cat, "market": market,
        "location": loc, "work_mode": mode, "salary": sal, "source": src, "apply_url": clean_url,
        "hr_email": clean_em, "contact_phone": clean_phone, "zalo_url": zalo_url, "contact_type": ctype,
        "lang": lang, "fit_score": fit,
        "dimensions": {"skills": fit, "evidence": min(99, fit+1), "domain": min(99, fit+2), "remote_fit": 96 if "Remote" in mode else 91, "career_value": min(99, fit)},
        "tags": tags or [], "summary": summary,
        "matched_evidence": ev or [CANDIDATE_PROFILE["projects"]["hurea_hub"]["proof_vi"]],
        "honest_gap": gap or "Sinh viên năm 2 cần sắp xếp lịch ca làm linh hoạt ngoài giờ học tại UEH.",
        "recruiter_critique": crit or ["Hồ sơ có minh chứng thực tế rõ ràng, phù hợp đào tạo nhanh."],
        "is_live_scraped": False, "is_enterprise_ats": enterprise, "is_fb_linkedin": fb_li,
        "is_hr_hunt": is_hr_hunt,
        "published_at": "2026-11-24"
    }

def get_curated_jobs() -> list:
    items = [
        # ==================== 1. NHÂN SỰ (HR), TUYỂN DỤNG (TA) & C&B ====================
        j_item("hr_01", "Thực tập sinh Nhân sự & Tuyển dụng (HR / TA Intern)", "TopCV / Talentnet / Base.vn Partners", "hr_talent", "Vietnam", "TP.HCM (Q.1 / Q.3 / Remote)", "Thực tập TP.HCM", "4.500.000 - 7.000.000 VNĐ", "TopCV Careers", "https://www.topcv.vn/tim-viec-lam-hr-intern-tai-ho-chi-minh-kl2", "hr@topcv.vn", "VI/EN", 98,
               ["HR Intern", "Talent Acquisition", "HuReA Hub", "TP.HCM"],
               "Hỗ trợ đăng tin tuyển dụng, sàng lọc CV, sắp xếp lịch phỏng vấn ứng viên, cập nhật hệ thống nhân sự và tổ chức hoạt động gắn kết nội bộ.",
               ["Leader team Bond & Benefit CLB Chuyên viên Nhân sự Tập sự UEH (107+ thành viên) + tự xây cổng quản trị nhân sự HuReA Hub."]),
        j_item("hr_02", "HR Tech & Internal Bonding Coordinator (Part-time TP.HCM)", "Công ty Công nghệ & Agency TP.HCM", "hr_talent", "Vietnam", "TP.HCM (Q.1 / Bình Thạnh)", "Part-time TP.HCM", "4.500.000 - 7.500.000 VNĐ", "Base.vn / YBox", "https://ybox.vn/tuyen-dung?keyword=HR%20Part-time", "hr@base.vn", "VI/EN", 97,
               ["Internal Bonding", "360 Evaluation", "MOS Expert", "Part-time"],
               "Điều phối chương trình gắn kết nhân viên, tổng hợp điểm đánh giá 360 độ định kỳ và chuẩn hóa báo cáo nhân sự trên Excel/Base.",
               ["Trực tiếp thiết kế luồng chấm điểm 360 độ và xuất báo cáo PDF/Excel hàng loạt cho 113+ thành viên HuReA Hub."]),
        j_item("hr_03", "People Operations & HR Admin Intern (Remote / Hybrid)", "Glints Vietnam", "hr_talent", "Vietnam", "TP.HCM (Q.1 / Remote)", "Thực tập Remote", "4.500.000 - 6.500.000 VNĐ", "Glints Careers", "https://glints.com/vn/companies/glints", "hi@glints.com", "EN/VI", 96,
               ["People Ops", "HRIS Excel", "Onboarding", "Remote Intern"],
               "Quản lý hồ sơ nhân sự onboarding, theo dõi hợp đồng CTV/thực tập sinh, chuẩn hóa bảng chấm công và tự động hóa nhắc lịch phỏng vấn.",
               ["MOS Expert Excel + Foundations of Project Management + kinh nghiệm vận hành dữ liệu nhân sự CLB UEH."]),
        j_item("hr_04", "CTV Tuyển dụng & Sàng lọc Hồ sơ (Recruitment Freelancer)", "Startup Công nghệ & EdTech TP.HCM", "hr_talent", "Vietnam", "Remote 100%", "Freelance Remote", "3.500.000 - 7.500.000 VNĐ + Bonus", "LinkedIn / FB Tuyển dụng HR", "https://www.linkedin.com/jobs/search/?keywords=Recruiting%20Intern%20Vietnam", "hr@1office.vn", "VI/EN", 95,
               ["TA Sourcing", "Candidate Screening", "n8n Automation", "Freelance"],
               "Tìm kiếm ứng viên khối Kinh doanh, Vận hành, Marketing trên LinkedIn/Facebook, gọi điện trao đổi nhanh và gửi danh sách đạt chuẩn cho HR.",
               ["IELTS 6.0 + mạng lưới sinh viên UEH + biết tự động hóa phân loại hồ sơ qua Google Sheets & n8n."], fb_li=True),
        j_item("hr_05", "Remote People Ops & Recruiting Coordinator (APAC)", "15Five / Global Remote Teams", "hr_talent", "Global Remote", "Worldwide Remote (VN OK)", "Remote Part-time", "$12 - $18/giờ", "RemoteOK / Remotive", "https://remotive.com/remote-jobs/hr", "hr@allarahealth.com", "EN", 94,
               ["Remote Recruiting", "360 Feedback", "Scheduling", "IELTS 6.0"],
               "Coordinate global interview calendars across timezones, maintain ATS candidate trackers, and support internal engagement surveys.",
               ["Built HuReA Hub 360 evaluation & optimal meeting scheduler + IELTS 6.0 + MOS Expert."]),
        j_item("hr_06", "Thực tập sinh C&B và Dữ liệu Nhân sự (HR Data Intern)", "KMS Technology / 1Office TP.HCM", "hr_talent", "Vietnam", "TP.HCM (Tân Bình / Remote)", "Thực tập TP.HCM", "4.500.000 - 7.000.000 VNĐ", "1Office / TopCV", "https://1office.vn/tuyen-dung", "tuyendung@sapo.vn", "VI/EN", 95,
               ["C&B Data", "MOS Expert Excel", "Google Data Analytics", "Intern"],
               "Kiểm tra bảng công, hỗ trợ tính KPI thưởng hàng tháng bằng công thức Excel nâng cao và trực quan hóa báo cáo tỷ lệ nghỉ việc.",
               ["MOS Expert + Google Data Analytics + kinh nghiệm xuất báo cáo nhân sự tự động."], enterprise=True),

        # ==================== 2. KINH DOANH, SALES, BD & ACCOUNT ====================
        j_item("biz_01", "Thực tập sinh Kinh doanh & Phát triển Đối tác (BD Intern)", "Sapo / Haravan TP.HCM", "business_sales", "Vietnam", "TP.HCM (Q.3 / Tân Bình / Remote)", "Thực tập TP.HCM", "5.000.000 - 9.000.000 VNĐ + KPI", "TopCV / Glints", "https://www.haravan.com/tuyen-dung", "hr@haravan.com", "VI/EN", 96,
               ["Business Development", "B2B Outreach", "Kinh doanh QT", "Intern"],
               "Tìm kiếm khách hàng SME quan tâm giải pháp bán hàng đa kênh, gửi tài liệu giới thiệu sản phẩm và phối hợp team chốt lịch demo.",
               ["Song ngành Kinh doanh Quốc tế UEH + gây quỹ hơn 30 triệu VNĐ + xây dựng sàn TMĐT AVI Ship."]),
        j_item("biz_02", "Junior Business Development Representative (Remote APAC)", "Deel / Global SaaS Partners", "business_sales", "Global Remote", "Remote APAC (VN OK)", "Remote Quốc tế", "$750 - $1,300/tháng", "Remotive / LinkedIn", "https://www.linkedin.com/jobs/search/?keywords=Business%20Development%20Remote%20APAC", "careers@deel.com", "EN", 93,
               ["APAC BDR", "International Business", "CRM", "IELTS 6.0"],
               "Research APAC target accounts, draft tailored bilingual outreach messages, and book discovery calls for Account teams.",
               ["UEH International Business + Universitas Airlangga Indonesia exchange + n8n lead enrichment + IELTS 6.0."], enterprise=True),
        j_item("biz_03", "CTV Phát triển Kinh doanh & Account Support (Part-time TP.HCM)", "Agency Truyền thông & Thương mại TP.HCM", "business_sales", "Vietnam", "TP.HCM (Q.1 / Bình Thạnh / Hybrid)", "Part-time TP.HCM", "4.500.000 - 8.500.000 VNĐ + Bonus", "YBox / LinkedIn", "https://ybox.vn/tuyen-dung?keyword=Business%20Development%20Part%20Time", "hr@chinmedia.vn", "VI/EN", 95,
               ["Account Support", "Pitch Deck", "Part-time TP.HCM", "UEH"],
               "Hỗ trợ Account làm báo giá, chuẩn bị slide thuyết trình khách hàng bằng PowerPoint/AI, ghi chú yêu cầu dự án và chăm sóc sau bán hàng.",
               ["MOS Expert PowerPoint/Excel + IELTS 6.0 + Leader team tại CLB UEH 107+ thành viên."], fb_li=True),
        j_item("biz_04", "Part-time Global Sales & Lead Research Associate (Remote)", "Tecla / Remote B2B Network", "business_sales", "Global Remote", "Worldwide Remote", "Part-time Remote", "$12 - $20/giờ", "WeWorkRemotely", "https://weworkremotely.com/categories/remote-sales-and-marketing-jobs", "hello@glints.com", "EN", 92,
               ["Lead Research", "Cold Outreach", "MOS Expert", "Part-time Remote"],
               "Build clean prospect lists in spreadsheets, personalize intro emails, and automate follow-up reminders without losing track of warm replies.",
               ["n8n automation pipelines + IELTS 6.0 + Google Data Analytics + International Business major."]),
        j_item("biz_05", "Freelance B2B Lead Generation & CRM Automation Specialist", "Khách hàng SME & Startup trên Upwork / vLance", "business_sales", "Global Remote", "Remote 100%", "Freelance Remote", "$15 - $25/giờ hoặc Khoán", "Upwork / vLance", "https://www.vlance.vn/viec-lam-freelance?q=kinh+doanh+crm", "hotro@vlance.vn", "VI/EN", 96,
               ["Freelance Sales Ops", "CRM Setup", "n8n Leads", "Remote"],
               "Thiết lập bảng theo dõi phễu bán hàng, thu thập dữ liệu khách hàng tiềm năng B2B đúng ngành và gửi email giới thiệu chuẩn hóa.",
               ["Xây dựng luồng tự động hóa n8n/Make + kinh nghiệm gây quỹ 30+ triệu VNĐ cho dự án VNDEER."]),

        # ==================== 3. TRỢ LÝ (VA/EA), VẬN HÀNH, ADMIN & PM ====================
        j_item("ast_01", "Trợ lý Giám đốc / Founder's Associate (Part-time TP.HCM)", "Công ty Tư vấn & Startup Công nghệ TP.HCM", "assistant_ops", "Vietnam", "TP.HCM (Q.1 / Q.3 / Bình Thạnh)", "Part-time TP.HCM", "5.000.000 - 8.500.000 VNĐ", "TopCV / LinkedIn TP.HCM", "https://www.linkedin.com/jobs/search/?keywords=Founder%20Associate%20Ho%20Chi%20Minh", "hr@base.vn", "VI/EN", 97,
               ["Trợ lý Giám đốc", "Part-time TP.HCM", "MOS Expert", "Project Mgmt"],
               "Hỗ trợ Founder sắp xếp lịch họp, ghi chú biên bản song ngữ, tổng hợp báo cáo số liệu từ các bộ phận, chuẩn bị slide thuyết trình và quản lý đầu việc.",
               ["Chứng chỉ Foundations of Project Management + MOS Expert + IELTS 6.0 + tự xây hệ thống quản lý HuReA Hub 113+ thành viên."], fb_li=True),
        j_item("ast_02", "Project Coordinator & Operations Intern (HR Tech / PMO)", "TopCV / Base.vn Partners TP.HCM", "assistant_ops", "Vietnam", "TP.HCM (Q.1 / Q.3 / Phú Nhuận)", "Thực tập TP.HCM", "4.500.000 - 7.000.000 VNĐ", "TopCV Careers", "https://www.topcv.vn/tim-viec-lam-thuc-tap-van-hanh-tai-ho-chi-minh-kl2", "hr@topcv.vn", "VI/EN", 98,
               ["Operations Intern", "HuReA Hub", "Scheduling", "TP.HCM"],
               "Điều phối tiến độ công việc giữa các nhóm, quản lý tài liệu nội bộ, xếp lịch họp tối ưu và chuẩn hóa quy trình vận hành tuần.",
               ["Leader team Bond & Benefit CLB UEH + tự code cổng ERP HuReA Hub cho 113+ thành viên."]),
        j_item("ast_03", "Remote Office & Executive Assistant (Worldwide Async)", "Coalition Technologies", "assistant_ops", "Global Remote", "Worldwide Remote", "Remote Quốc tế", "$700 - $1,300/tháng", "Remotive", "https://remotive.com/remote-jobs", "hr@coalitiontechnologies.com", "EN", 95,
               ["Remote Assistant", "Scheduling", "MOS Expert", "Async"],
               "Support distributed agency executives with calendar coordination, meeting minutes, spreadsheet reporting, and onboarding checklists.",
               ["Foundations of Project Management + MOS Expert + Google Data Analytics + HuReA Hub scheduling tool."]),
        j_item("ast_04", "PMO & Operations Intern (TP.HCM Hybrid / Remote)", "KMS Technology / NFQ Asia TP.HCM", "assistant_ops", "Vietnam", "TP.HCM (Tân Bình / Q.1)", "Thực tập TP.HCM", "5.000.000 - 7.500.000 VNĐ", "KMS Careers", "https://www.kms-technology.com/careers", "career@kms-technology.com", "EN", 94,
               ["PMO Intern", "TP.HCM", "IELTS 6.0", "Project Mgmt"],
               "Track task boards, organize stakeholder meetings, clean resource sheets, and automate weekly project status summaries.",
               ["Foundations of Project Management + Google Data Analytics + managed team/PL allocation in HuReA Hub."], enterprise=True),
        j_item("ast_05", "Executive Virtual Assistant (Part-time Remote GMT+7)", "Remote SaaS & FinTech Founders (APAC/US)", "assistant_ops", "Global Remote", "Worldwide Remote", "Part-time Remote", "$10 - $18/giờ (15-25h/tuần)", "Himalayas / LinkedIn", "https://himalayas.app/jobs/operations-associate", "talent@ahamove.com", "EN", 96,
               ["Virtual Assistant", "n8n Automation", "MOS Expert", "Remote"],
               "Manage founder inbox, prepare competitive research tables, build n8n/Make calendar automations, and draft clean bilingual outreach.",
               ["Built HuReA Hub ERP + automated n8n workflows + IELTS 6.0 + MOS Expert."]),
        j_item("ast_06", "Nhân viên Hành chính & Điều phối Lớp học Part-time TP.HCM", "Trung tâm Đào tạo Kỹ năng & Ngoại ngữ TP.HCM", "assistant_ops", "Vietnam", "TP.HCM (Q.3, Q.10, Bình Thạnh)", "Part-time TP.HCM", "4.000.000 - 6.000.000 VNĐ", "Vieclam24h / JobsGO", "https://jobsgo.vn/viec-lam-dieu-phoi-lop-hoc-tai-ho-chi-minh.html", "hr@vieclam24h.vn", "VI", 93,
               ["Điều phối lớp học", "Part-time TP.HCM", "Xếp lịch", "MOS Expert"],
               "Điểm danh học viên, sắp xếp phòng học/giáo viên, hỗ trợ tài liệu in ấn, tổng hợp bảng công giáo viên cuối tháng bằng Excel.",
               ["Tự xây tính năng vote xếp lịch họp tối ưu cho 113+ thành viên tại CLB UEH + MOS Expert Excel + từng đi dạy lớp tình thương."]),

        # ==================== 4. MARKETING, CONTENT, SOCIAL & CREATOR ====================
        j_item("mkt_01", "Content Marketing & Social Media Intern (Part-time / Remote)", "SEONGON / Chin Media Partners", "marketing_content", "Vietnam", "TP.HCM (Q.3 / Remote)", "Thực tập Remote", "4.500.000 - 7.500.000 VNĐ", "YBox / TopCV", "https://ybox.vn/tuyen-dung?keyword=Content%20Marketing%20Intern", "hr@chinmedia.vn", "VI/EN", 96,
               ["Content Intern", "Social Media", "AI Video Veo 3", "Remote"],
               "Lên ý tưởng bài đăng Facebook/LinkedIn, sản xuất clip ngắn TikTok/Reels bằng Google Veo 3 & CapCut, và theo dõi tương tác bài viết hàng tuần.",
               ["Đã sản xuất video AI trên Google Omni & Veo 3 + quản lý truyền thông dự án VNDEER và CLB UEH 107+ thành viên."]),
        j_item("mkt_02", "Freelance AI Video & Short-Form Content Creator (Veo 3 / Omni)", "PMAX / Brand E-Commerce Agencies", "marketing_content", "Vietnam", "Remote 100%", "Freelance Remote", "3.000.000 - 9.000.000 VNĐ/gói", "FB Group Content / vLance", "https://www.vlance.vn/viec-lam-freelance?q=content+video", "tuyendung@seongon.com", "VI/EN", 96,
               ["AI Video Ads", "Google Veo 3", "Storyboard", "Freelance"],
               "Nhận viết kịch bản ngắn, tạo video sản phẩm bằng công cụ AI (Veo 3, Google Omni) và dựng trang Landing Page chạy chiến dịch truyền thông.",
               ["Có sẵn 3 video AI demo và 5 web sản phẩm thực tế trên Portfolio."], fb_li=True),
        j_item("mkt_03", "Bilingual Content Writer & Copywriter (Remote Part-time)", "IAPWE / Global Content Hubs", "marketing_content", "Global Remote", "Worldwide Remote", "Part-time Remote", "$15 - $25/bài hoặc Theo giờ", "Remotive / WorkingNomads", "https://remotive.com/remote-jobs/writing", "applications@iapwe.org", "EN/VI", 93,
               ["Bilingual Copy", "IELTS 6.0", "SEO Research", "Part-time Remote"],
               "Research industry topics in Finance, Business, and Productivity AI tools; draft clear English/Vietnamese blog posts and newsletter summaries.",
               ["IELTS 6.0 + UEH Stock Market & International Business + clean human-voice writing style."]),
        j_item("mkt_04", "Social Media Growth & PR Event Assistant (Part-time TP.HCM)", "Coolmate / Creative Startup TP.HCM", "marketing_content", "Vietnam", "TP.HCM (Q.7 / Bình Thạnh / Hybrid)", "Part-time TP.HCM", "4.500.000 - 7.000.000 VNĐ", "YBox / TopCV", "https://www.coolmate.me/tuyen-dung", "tuyendung@coolmate.me", "VI/EN", 95,
               ["PR Events", "Community", "AI Creative", "Part-time TP.HCM"],
               "Hỗ trợ điều phối sự kiện sinh viên, viết bài PR truyền thông nội bộ/bên ngoài và phối hợp quay dựng clip ngắn hậu trường.",
               ["Leader team Bond & Benefit tại UEH + kinh nghiệm truyền thông & gây quỹ VNDEER hơn 30 triệu VNĐ."]),
        j_item("mkt_05", "Freelance SEO Blog & Product Description Writer (EN/VI)", "E-Commerce & SaaS Global Remote", "marketing_content", "Global Remote", "Remote 100%", "Freelance Remote", "$12 - $20/giờ", "Upwork / Jobicy", "https://jobicy.com/jobs-marketing", "hello@buffer.com", "EN/VI", 92,
               ["SEO Writing", "E-Commerce Copy", "IELTS 6.0", "Freelance"],
               "Write structured product landing pages, FAQ guides, and email onboarding sequences in natural, non-robotic English and Vietnamese.",
               ["IELTS 6.0 + MOS Expert + anti-AI human writing workflow built directly into portfolio tools."]),

        # ==================== 5. E-COMMERCE, LOGISTICS & CSKH ====================
        j_item("ecm_01", "Vận hành Sàn TMĐT Shopee / TikTok Shop (Part-time / Remote)", "Coolmate / Haravan Retail Partners", "ecom_cs", "Vietnam", "TP.HCM (Tân Bình / Q.10 / Remote)", "Part-time TP.HCM", "5.000.000 - 9.000.000 VNĐ + KPI", "FB Group TMĐT / TopCV", "https://www.facebook.com/search/posts/?q=tuyen%20part%20time%20van%20hanh%20san%20tmdt%20tphcm", "tuyendung@coolmate.me", "EN/VI", 96,
               ["E-Commerce Ops", "Shopee / TikTok", "AVI Ship", "Part-time"],
               "Đăng sản phẩm, tối ưu hình ảnh và video AI giới thiệu hàng hóa, theo dõi tồn kho, xử lý đơn hàng và tổng hợp doanh thu cuối ngày bằng Excel.",
               ["Tự xây sàn thương mại điện tử AVI Ship + chứng chỉ MOS Expert Excel + kỹ năng tạo video sản phẩm Veo 3."], fb_li=True),
        j_item("ecm_02", "Customer Operations & Support Specialist (Remote Worldwide)", "Automattic / Doist Remote", "ecom_cs", "Global Remote", "Worldwide Remote", "Remote Quốc tế", "$750 - $1,250/tháng", "Remotive / RemoteInTech", "https://automattic.com/work-with-us/", "jobs@automattic.com", "EN", 94,
               ["Customer Support", "Remote Worldwide", "IELTS 6.0", "Async"],
               "Help customers troubleshoot account and web workflow questions via email and chat with clear, empathetic English communication.",
               ["IELTS 6.0 + hands-on F&B customer service experience + web/automation troubleshooting skills."]),
        j_item("ecm_03", "Import-Export & Logistics Coordinator Intern (TP.HCM)", "DHL Global / Giao Hàng Nhanh / Ahamove Partners", "ecom_cs", "Vietnam", "TP.HCM (Tân Bình / Q.1)", "Thực tập TP.HCM", "4.500.000 - 6.800.000 VNĐ", "DHL / GHN Careers", "https://careers.dhl.com/asia/en/c/vietnam-jobs", "talent@ghn.vn", "EN/VI", 94,
               ["Logistics Intern", "Kinh doanh QT", "MOS Expert", "TP.HCM"],
               "Chuẩn bị chứng từ xuất nhập khẩu, kiểm tra trạng thái vận đơn trên Excel, phối hợp với kho vận và phản hồi khách hàng doanh nghiệp.",
               ["Song ngành Kinh doanh Quốc tế UEH + mô hình giao vận hỏa tốc AVI Ship + MOS Expert Excel + IELTS 6.0."], enterprise=True),
        j_item("ecm_04", "Chăm sóc Khách hàng Đa kênh & Chatbot CSKH (Remote Part-time)", "Sapo / Haravan / Con Cưng Retail", "ecom_cs", "Vietnam", "Remote / TP.HCM", "Remote Part-time", "4.500.000 - 7.500.000 VNĐ", "TopCV / Glints", "https://tuyendung.sapo.vn/", "tuyendung@sapo.vn", "VI/EN", 95,
               ["CSKH Online", "Chatbot Botpress", "Remote Part-time", "Sapo"],
               "Trực chat Fanpage/Zalo OA giải đáp đơn hàng, nâng cấp kịch bản trả lời tự động và thống kê nhóm vấn đề khách hay gặp mỗi tuần.",
               ["Kinh nghiệm CSKH thực tế + tự làm Chatbot CSKH Botpress & tự động hóa Make/n8n."]),
        j_item("ecm_05", "Freelance Shopee / TikTok Shop Listing & Order Data Assistant", "Chủ Shop TMĐT TP.HCM / vLance", "ecom_cs", "Vietnam", "Remote 100%", "Freelance Remote", "2.000.000 - 5.500.000 VNĐ/gói", "vLance / FB Group TMĐT", "https://www.vlance.vn/viec-lam-freelance?q=shopee+excel", "talent@ahamove.com", "VI", 94,
               ["Shopee Setup", "Excel Reconciliation", "Freelance", "Remote"],
               "Chuẩn hóa bảng giá SKU, đối soát phí sàn Shopee/TikTok Shop cuối tháng bằng Excel và thiết lập thông báo đơn hàng tự động về Telegram/Sheets.",
               ["MOS Expert Excel + sàn AVI Ship + cài đặt webhook Make/n8n."]),

        # ==================== 6. AI GEN, VIBE CODE, AUTOMATION & VIDEO ====================
        j_item("ai_01", "AI Automation & Vibe Coding Builder (Part-time / Remote)", "AI Automation Studio & Agencies VN", "ai_vibe", "Vietnam", "TP.HCM / Remote", "Remote Part-time", "7.000.000 - 12.000.000 VNĐ", "FB Cộng đồng AI / n8n VN", "https://www.facebook.com/search/posts/?q=tuyen%20n8n%20vibe%20code%20automation", "hello@n8n.io", "VI/EN", 97,
               ["Vibe Coding", "n8n / Make", "AI Agent", "Web App"],
               "Xây dựng landing page, web tool nội bộ nhanh bằng vibe coding kết hợp luồng tự động hóa n8n/Make/Botpress cho khách hàng SME.",
               ["Tự xây 5 sản phẩm chạy thật (HuReA Hub ERP 113+ thành viên, Bot chứng khoán n8n 10% ROI, AVI Health, VNDEER)."]),
        j_item("ai_02", "AI Video Producer & Creative Prompt Editor (Veo 3 / Omni)", "Digital Commerce & Media Studio TP.HCM", "ai_vibe", "Vietnam", "TP.HCM (Q.3 / Remote)", "Remote / Part-time TP.HCM", "6.000.000 - 10.000.000 VNĐ", "YBox / FB Tuyển Dụng AI", "https://ybox.vn/tuyen-dung?keyword=AI%20Video%20Content", "hr@chinmedia.vn", "VI/EN", 96,
               ["Google Veo 3", "Google Omni", "AI Film", "Kịch bản"],
               "Lên ý tưởng storyboard, viết prompt tạo video AI thương mại, trailer sản phẩm và clip TikTok/Reels bằng Google Omni, Veo 3, Kling, Runway.",
               ["Đã trực tiếp lên ý tưởng và tạo phim AI bằng Google Omni và Veo 3; có sẵn video demo trên Portfolio."]),
        j_item("ai_03", "Junior n8n & Make Automation Specialist (Remote Worldwide)", "Remote No-Code / Automation Agency", "ai_vibe", "Global Remote", "Worldwide Remote", "Remote Quốc tế", "$15 - $25/giờ (Part-time)", "Remotive / Upwork", "https://remotive.com/remote-jobs", "hr@make.com", "EN", 97,
               ["n8n", "Make.com", "Webhooks", "No-Code Automation"],
               "Build and debug n8n/Make scenarios syncing CRM, Google Sheets, email outreach, and AI summarization pipelines for international clients.",
               ["Built production n8n news & technical analysis bot ($5,000 portfolio, 10% ROI/3 months) + Make/Kodular/Botpress workflows."]),
        j_item("ai_04", "AI Chatbot & Automation Operations Intern (Botpress / n8n)", "AI Studio & EdTech TP.HCM", "ai_vibe", "Vietnam", "TP.HCM (Q.7 / Thủ Đức)", "Thực tập TP.HCM", "5.000.000 - 8.000.000 VNĐ", "1Office / TopCV", "https://fptsoftware.com/career", "hr@1office.vn", "VI/EN", 95,
               ["Botpress", "n8n / Make", "Teachable Machine", "AI Ops"],
               "Thiết kế kịch bản hội thoại AI Chatbot CSKH doanh nghiệp, test prompt, tích hợp webhook vào phần mềm nội bộ và viết tài liệu hướng dẫn.",
               ["Đã triển khai Botpress Chatbot (AVI Health) + Computer Vision Teachable Machine và bot tài chính n8n."], enterprise=True),
        j_item("ai_05", "Vibe Code Web & No-Code Portal Builder (Part-time TP.HCM)", "Startup & Marketing Agency TP.HCM", "ai_vibe", "Vietnam", "TP.HCM (Q.1 / Bình Thạnh / Remote)", "Part-time TP.HCM", "5.000.000 - 9.000.000 VNĐ", "TopDev / YBox", "https://topdev.vn/", "hr@topdev.vn", "VI", 95,
               ["Vibe Coding", "No-Code Web", "Landing Page", "GitHub Pages"],
               "Nhận brief từ team marketing để dựng nhanh landing page bán hàng, microsite sự kiện và dashboard nội bộ trong 1-3 ngày bằng công cụ AI.",
               ["Xây dựng Landing Page, Web nội bộ HuReA Hub cho 107-113+ thành viên và giao diện thương mại AVI Ship."]),
        j_item("ai_06", "AI Trainer & Multimodal Video Annotation (Remote)", "Scale AI / Outlier / iMerit Global", "ai_vibe", "Global Remote", "Worldwide Remote (VN OK)", "Remote Part-time", "$14 - $22/giờ (Linh hoạt)", "WorkingNomads / Outlier", "https://app.outlier.ai/", "hr@imerit.net", "EN/VI", 94,
               ["AI Video Eval", "Bilingual EN/VI", "Prompt Testing", "Finance"],
               "Đánh giá chất lượng video AI, kiểm tra độ chính xác câu trả lời tiếng Anh & tiếng Việt của mô hình AI trong lĩnh vực Tài chính và Kinh doanh.",
               ["IELTS 6.0 + song ngành Chứng khoán UEH + thực chiến Google Omni/Veo 3 & Vibe Code."]),
        j_item("ai_07", "Generative AI Content & Visual Designer Intern", "Haravan / Base.vn Partners", "ai_vibe", "Vietnam", "TP.HCM (Tân Bình / Remote)", "Thực tập / Part-time", "4.500.000 - 7.500.000 VNĐ", "Haravan Careers", "https://www.haravan.com/tuyen-dung", "hr@haravan.com", "VI", 93,
               ["AI Gen Media", "Veo 3", "E-Commerce", "Landing Page"],
               "Ứng dụng AI tạo ảnh sản phẩm, video ngắn giới thiệu tính năng phần mềm bán hàng và tối ưu landing page chuyển đổi.",
               ["Có kinh nghiệm sàn TMĐT AVI Ship + sản xuất phim AI trên Google Omni & Veo 3."]),
        j_item("ai_08", "AI Content & Automation Collaborator (Bài đăng FB Group)", "Cộng đồng Marketing & AI Automation VN", "ai_vibe", "Vietnam", "Remote / TP.HCM", "Remote Part-time", "4.000.000 - 8.000.000 VNĐ", "FB Group Tuyển Dụng AI", "https://www.facebook.com/search/posts/?q=tuyen%20CTV%20AI%20video%20automation", "hr@pmax.com.vn", "VI", 92,
               ["AI Video", "n8n Automation", "Content AI", "FB Group"],
               "Tuyển CTV biết dùng AI tạo video quảng cáo (Veo 3, Kling) và nối luồng tự động đăng bài / chăm sóc khách qua Google Sheets.",
               ["Video AI Veo 3 / Omni trên Portfolio + kỹ năng nối luồng Make/n8n."], fb_li=True),

        # ==================== 7. TRỢ GIẢNG & GIA SƯ (CẤP 1, 2, IELTS, MOS, STEM) ====================
        j_item("tut_01", "Gia sư Toán & Lý Cấp 1, Cấp 2 (Part-time TP.HCM / Online)", "Trung tâm Gia sư & Phụ huynh TP.HCM", "tutor_ta", "Vietnam", "TP.HCM (Q.1, 3, 5, 10, Bình Thạnh)", "Part-time TP.HCM", "180.000 - 300.000 VNĐ/buổi", "FB Group Gia Sư TP.HCM", "https://www.facebook.com/search/posts/?q=tim%20gia%20su%20toan%20ly%20cap%202%20tphcm", "tuyendung@funix.edu.vn", "VI", 98,
               ["Gia sư Toán Lý", "Cấp 1 & Cấp 2", "Dạy tình thương 3 tháng", "TP.HCM"],
               "Kèm cặp Toán, Khoa học tự nhiên / Vật lý cho học sinh Tiểu học và THCS (Lớp 4-9) tại nhà khu vực trung tâm TP.HCM hoặc dạy online 2-3 buổi/tuần.",
               ["Đã dạy thực tế môn Toán và Vật lý cho 6 học sinh trong 3 tháng tại lớp học tình thương + Giải Nhì KHKT cấp Tỉnh 2 năm."], fb_li=True),
        j_item("tut_02", "Trợ giảng Tiếng Anh (Teaching Assistant) Part-time TP.HCM", "ILA / VUS / YOLA TP.HCM", "tutor_ta", "Vietnam", "TP.HCM (Quận 1, 3, 7, 10)", "Part-time TP.HCM", "55.000 - 95.000 VNĐ/giờ", "ILA / VUS Careers", "https://tuyendung.vus.edu.vn/", "hr@ila.edu.vn", "EN/VI", 96,
               ["Teaching Assistant", "IELTS 6.0", "Cấp 1 & Cấp 2", "Part-time TP.HCM"],
               "Hỗ trợ giáo viên nước ngoài ổn định lớp học trẻ em/thiếu niên (6-15 tuổi), chấm bài tập, trao đổi tình hình học tập với phụ huynh vào buổi tối hoặc cuối tuần.",
               ["IELTS 6.0 + 3 tháng kinh nghiệm đứng lớp dạy học sinh nhỏ + khả năng giao tiếp tiếng Anh trao đổi quốc tế tại Indonesia."], enterprise=True),
        j_item("tut_03", "Trợ giảng Tư duy Công nghệ & STEM Robotics (Part-time TP.HCM)", "MindX Technology School TP.HCM", "tutor_ta", "Vietnam", "TP.HCM (Q.1, 3, 7, Gò Vấp, Thủ Đức)", "Part-time TP.HCM", "65.000 - 120.000 VNĐ/giờ", "MindX Careers", "https://mindx.edu.vn/tuyen-dung", "tuyendung@mindx.edu.vn", "VI/EN", 97,
               ["Trợ giảng STEM", "Samsung Top 25", "Cấp 1 & Cấp 2", "No-Code / AI"],
               "Hỗ trợ giảng viên hướng dẫn học sinh Cấp 1, Cấp 2 làm quen tư duy sản phẩm số, thuyết trình và dự án STEM sáng tạo cuối khóa.",
               ["Top 25 Samsung Solve For Tomorrow + Giải Nhì KHKT cấp Tỉnh 2 năm + tự làm web HuReA Hub & app Kodular."]),
        j_item("tut_04", "Trợ giảng STEM, Scratch & Robotics Thiếu Nhi (TP.HCM)", "Apollo / TEKY TP.HCM", "tutor_ta", "Vietnam", "TP.HCM (Q.3, Q.7, Bình Thạnh, Tân Bình)", "Part-time TP.HCM", "60.000 - 110.000 VNĐ/giờ", "Apollo / TEKY Careers", "https://teky.edu.vn/tuyen-dung/", "hr@apollo.edu.vn", "VI", 96,
               ["STEM Kids", "Cấp 1 & Cấp 2", "3 tháng dạy học", "TP.HCM"],
               "Đồng hành cùng học sinh 7-15 tuổi thực hành lắp ráp, kéo thả app (Kodular/Scratch) và hướng dẫn kỹ năng thuyết trình sản phẩm công nghệ.",
               ["Kinh nghiệm làm app Kodular + dạy lớp tình thương 3 tháng + Giải Nhì Sáng tạo Thanh thiếu niên cấp Tỉnh."]),
        j_item("tut_05", "Trợ giảng / Huấn luyện viên Tin học Văn phòng MOS Expert", "StepUp / Trung tâm Tin học TP.HCM", "tutor_ta", "Vietnam", "TP.HCM (Q.5, Q.10, Thủ Đức / Online)", "Part-time TP.HCM", "120.000 - 200.000 VNĐ/giờ", "FB Cộng đồng SV UEH", "https://www.facebook.com/search/posts/?q=tuyen%20tro%20giang%20tin%20hoc%20MOS%20tphcm", "hr@stepup.edu.vn", "VI", 95,
               ["MOS Expert", "Excel / Word / PPT", "Trợ giảng ĐH", "TP.HCM"],
               "Hỗ trợ chấm bài thực hành, giải đáp lỗi công thức Excel/Word/PowerPoint cho sinh viên ôn thi chứng chỉ quốc tế MOS tại TP.HCM hoặc lớp Zoom.",
               ["Sở hữu chứng chỉ MOS Expert (08/2026) + kỹ năng dạy kèm dễ hiểu + sinh viên UEH quen cấu trúc đề thi sinh viên."], fb_li=True),
        j_item("tut_06", "Online English & Math Tutor for Kids / Pre-IELTS (Remote)", "Prep Edu / NativeCamp / EdTech VN", "tutor_ta", "Vietnam", "Remote Toàn quốc / TP.HCM", "Remote Part-time", "120.000 - 220.000 VNĐ/giờ", "TopCV / LinkedIn Jobs", "https://www.linkedin.com/jobs/search/?keywords=Online%20Tutor%20Vietnam", "tuyendung@prepedu.com", "EN/VI", 93,
               ["Online Tutor", "IELTS 6.0", "Math & English", "Part-time"],
               "Dạy kèm 1-1 hoặc nhóm nhỏ môn Tiếng Anh giao tiếp/ngữ pháp cơ bản hoặc Toán tư duy cho học sinh Cấp 1, Cấp 2 qua Zoom/Google Meet buổi tối.",
               ["IELTS 6.0 + từng dạy trực tiếp Toán Lý cho 6 học sinh trong 3 tháng."], fb_li=True),
        j_item("tut_07", "Trợ giảng Lớp Tiếng Anh Giao Tiếp & Luyện Phát Âm (Tối/Cuối tuần)", "Jaxtina English TP.HCM", "tutor_ta", "Vietnam", "TP.HCM (Q.10, Q.3, Bình Thạnh)", "Part-time TP.HCM", "55.000 - 90.000 VNĐ/giờ", "TopCV / Jaxtina", "https://www.topcv.vn/tim-viec-lam-tro-giang-ielts-part-time-tai-ho-chi-minh", "tuyendung@jaxtina.com", "EN/VI", 92,
               ["Trợ giảng Anh ngữ", "IELTS 6.0", "Part-time TP.HCM", "Kèm bài"],
               "Kiểm tra bài tập về nhà, luyện nói 1-1 với học viên mất gốc và hỗ trợ giảng viên đứng lớp tại các cơ sở TP.HCM.",
               ["IELTS 6.0 + Leader CLB Nhân sự UEH quen dẫn dắt hoạt động gắn kết và thuyết trình nhóm."]),
        j_item("tut_08", "Gia sư Tin học, AI & Hướng dẫn làm Slide/Khoa học Kĩ thuật", "CoderSchool / Phụ huynh TP.HCM", "tutor_ta", "Vietnam", "TP.HCM / Remote", "Part-time Linh hoạt", "200.000 - 350.000 VNĐ/buổi", "FB Cộng đồng Phụ huynh TP.HCM", "https://www.coderschool.vn/", "hr@coderschool.vn", "VI", 95,
               ["Gia sư KHKT", "AI & Slide", "Samsung Top 25", "TP.HCM"],
               "Hướng dẫn học sinh THCS/THPT làm dự án thi Khoa học kỹ thuật, Sáng tạo Thanh thiếu niên hoặc Samsung Solve For Tomorrow (ý tưởng, slide, demo web/AI).",
               ["Đạt Giải Nhì KHKT cấp Tỉnh 2 năm liên tiếp, Giải Nhì Sáng tạo Xanh miền Trung & Top 25 Samsung Solve For Tomorrow."], fb_li=True),

        # ==================== 8. TƯ VẤN TUYỂN SINH & EDTECH ====================
        j_item("adm_01", "Nhân viên Tư vấn Tuyển sinh Part-time (Giờ linh hoạt TP.HCM)", "Langmaster / Hệ thống Đào tạo TP.HCM", "admissions_sale", "Vietnam", "TP.HCM (Q.1, Q.3, Q.10, Tân Bình)", "Part-time TP.HCM", "4.500.000 - 8.500.000 VNĐ + Bonus", "TopCV / Vieclam24h", "https://www.topcv.vn/viec-lam-tu-van-tuyen-sinh-part-time-tai-ho-chi-minh", "tuyendung@langmaster.edu.vn", "VI", 94,
               ["Tư vấn Tuyển sinh", "Part-time TP.HCM", "Giao tiếp", "KPI"],
               "Gọi điện, nhắn tin tư vấn lộ trình học tiếng Anh/kỹ năng cho học viên và phụ huynh từ nguồn data sẵn có của trung tâm, sắp xếp lịch test đầu vào.",
               ["Kinh nghiệm phục vụ khách hàng thực tế + IELTS 6.0 + kỹ năng thuyết phục gây quỹ 30+ triệu đồng cho dự án cộng đồng."]),
        j_item("adm_02", "CTV Tư vấn Du học & Chương trình Trao đổi Sinh viên", "Tổ chức Tư vấn Du học / IDP / AIESEC Partners", "admissions_sale", "Vietnam", "TP.HCM (Q.1 / Q.3 / Remote)", "Part-time Remote", "4.500.000 - 8.500.000 VNĐ + Bonus", "LinkedIn / YBox", "https://www.topcv.vn/tim-viec-lam-tu-van-du-hoc-part-time", "careers@langmaster.edu.vn", "EN/VI", 95,
               ["Tư vấn Du học", "Trao đổi Indonesia", "IELTS 6.0", "UEH K51"],
               "Chia sẻ kinh nghiệm săn học bổng/chương trình trao đổi sinh viên quốc tế, tư vấn chuẩn bị hồ sơ ngoại khóa và hỗ trợ sự kiện tuyển sinh tại các trường ĐH TP.HCM.",
               ["Trực tiếp tham gia chương trình trao đổi tại Universitas Airlangga (Indonesia) + IELTS 6.0 + mạng lưới CLB sinh viên UEH."], fb_li=True),
        j_item("adm_03", "Tư vấn Tuyển sinh Khóa học Công nghệ & Data (EdTech Part-time)", "MindX Technology School TP.HCM", "admissions_sale", "Vietnam", "TP.HCM (Q.1, Q.7 / Online)", "Part-time TP.HCM", "5.000.000 - 10.000.000 VNĐ + Bonus", "Glints / TopCV", "https://mindx.edu.vn/tuyen-dung", "tuyendung@mindx.edu.vn", "VI", 95,
               ["EdTech Admissions", "Data & AI Literacy", "MOS Expert", "TP.HCM"],
               "Tư vấn phụ huynh và sinh viên về các khóa học Data Analytics, AI; hiểu rõ lộ trình ứng dụng thực tế để giải đáp thuyết phục và chốt lịch học thử.",
               ["Hiểu sâu ngành nhờ Google Data Analytics, MOS Expert và kinh nghiệm tự làm 5 sản phẩm Web/AI."]),
        j_item("adm_04", "Chuyên viên Chăm sóc Học viên & Hỗ trợ Tuyển sinh Online (Remote)", "Nền tảng Học trực tuyến EdTech VN (Prep / Elsa)", "admissions_sale", "Vietnam", "Remote / TP.HCM", "Remote Part-time", "4.500.000 - 7.500.000 VNĐ", "CareerViet / TopCV", "https://careerviet.vn/viec-lam/tu-van-khoa-hoc-online-k-vi.html", "hr@prepedu.com", "VI/EN", 92,
               ["EdTech CSKH", "Chat/Call Tư vấn", "Remote Part-time", "CRM"],
               "Phản hồi tin nhắn Fanpage/Zalo OA của phụ huynh và học viên quan tâm khóa học IELTS/Toán/Tin học, theo dõi tiến độ nhập học trên Google Sheets/CRM.",
               ["Từng dạy lớp tình thương + kinh nghiệm phục vụ khách hàng + biết dùng n8n/Make tự động hóa theo dõi data khách hàng."]),
        j_item("adm_05", "CTV Truyền thông & Tuyển sinh Sự kiện Sinh viên (Part-time TP.HCM)", "Apollo / CLB Hướng nghiệp TP.HCM", "admissions_sale", "Vietnam", "TP.HCM (Q.3, Q.10, Q.1)", "Part-time TP.HCM", "4.000.000 - 6.500.000 VNĐ", "YBox / FB Sinh viên", "https://www.facebook.com/search/posts/?q=tuyen%20tu%20van%20tuyen%20sinh%20part%20time%20tphcm", "recruitment@apollo.edu.vn", "VI", 93,
               ["Tuyển sinh Event", "UEH Network", "Leadership", "Part-time TP.HCM"],
               "Trực booth tư vấn tại các trường THPT/ĐH ở TP.HCM, thu thập thông tin học sinh quan tâm, thuyết trình ngắn giới thiệu chương trình đào tạo.",
               ["Leader team Bond & Benefit CLB Nhân sự UEH (107+ thành viên) + quen tổ chức sự kiện và giao tiếp sinh viên."], fb_li=True),

        # ==================== 9. FREELANCE, DỊCH THUẬT & DỰ ÁN NGẮN HẠN ====================
        j_item("frl_01", "Freelance Setup Workflow n8n / Make / Chatbot Zalo & Web", "Khách hàng SME trên vLance / FB Group Automation", "freelance_gig", "Vietnam", "Remote 100%", "Freelance Remote", "2.000.000 - 8.000.000 VNĐ/dự án", "vLance / FB n8n VN", "https://www.vlance.vn/viec-lam-freelance?q=automation+n8n+google+sheets", "hotro@vlance.vn", "VI", 97,
               ["Freelance n8n", "Chatbot Botpress", "Google Sheets API", "Remote"],
               "Nhận cài đặt luồng tự động tổng hợp tin nhắn, đồng bộ đơn hàng về Google Sheets/Telegram, gửi email báo cáo tự động và chatbot trả lời câu hỏi thường gặp.",
               ["Đã build bot n8n tổng hợp tin tức + chatbot Botpress AVI Health + tích hợp Make/Kodular."], fb_li=True),
        j_item("frl_02", "Freelance Thiết kế Landing Page & Web Giới thiệu Công ty", "Sapo Partners / Khách hàng Doanh nghiệp", "freelance_gig", "Vietnam", "Remote 100%", "Freelance Remote", "1.500.000 - 5.000.000 VNĐ/trang", "vLance / FreelancerViet", "https://www.vlance.vn/viec-lam-freelance?q=thiet+ke+landing+page+web+app", "tuyendung@sapo.vn", "VI", 96,
               ["Landing Page", "Vibe Code Web", "Responsive UI", "Freelance"],
               "Làm trọn gói Landing Page giới thiệu dịch vụ, trang portfolio cá nhân hoặc form đăng ký sự kiện đẹp, chuẩn mobile và đưa lên GitHub Pages/Vercel.",
               ["Portfolio cá nhân tự code chuyên nghiệp + kinh nghiệm xây Landing Page và Web nội bộ cho tổ chức 107+ người."], fb_li=True),
        j_item("frl_03", "Freelance Dựng Video Quảng Cáo AI (Google Veo 3 / Omni / CapCut)", "Chủ Shop TikTok / Shopee / Brand trên Fiverr & FB", "freelance_gig", "Global Remote", "Remote 100%", "Freelance Remote", "$30 - $150/video", "Upwork / Fiverr / FB Group", "https://www.upwork.com/nx/search/jobs/?q=ai%20video", "tuyendung@seongon.com", "EN/VI", 95,
               ["AI Video Freelance", "Veo 3 & Omni", "E-Commerce Ads", "Remote"],
               "Nhận gói sản xuất 3-10 clip ngắn giới thiệu sản phẩm/app bằng công cụ tạo phim AI (Google Omni, Veo 3), ghép phụ đề và nhạc nền.",
               ["Đã sản xuất phim AI trên Google Omni & Veo 3 + có 3 video demo sản phẩm chạy thật trên Portfolio."], fb_li=True),
        j_item("frl_04", "Freelance Xử lý Dữ liệu Excel, Dashboard & Tự động hóa Báo cáo", "SME & Cá nhân trên Upwork / vLance", "freelance_gig", "Global Remote", "Remote 100%", "Freelance Remote", "$15 - $30/giờ hoặc Khoán", "Upwork / vLance", "https://www.vlance.vn/viec-lam-freelance", "analytics@datareporting.io", "EN/VI", 95,
               ["MOS Expert", "Excel Automation", "Google Data Analytics", "PDF Export"],
               "Làm sạch bảng dữ liệu lộn xộn, viết công thức Excel nâng cao, dựng dashboard theo dõi doanh thu và tạo nút xuất báo cáo PDF/Excel hàng loạt.",
               ["MOS Expert + Google Data Analytics + tự làm tính năng chấm điểm và xuất PDF/Excel hàng loạt cho HuReA Hub."]),
        j_item("frl_05", "Freelance Tạo Chatbot & App Mini Không Code (Kodular / Botpress)", "Startup MVP & Cá nhân kinh doanh", "freelance_gig", "Vietnam", "Remote 100%", "Freelance Remote", "3.000.000 - 10.000.000 VNĐ/app", "FB Group No-Code VN", "https://www.facebook.com/search/posts/?q=nhan%20lam%20app%20chatbot%20freelance", "contact@topdev.vn", "VI", 94,
               ["Kodular", "Botpress", "MVP Prototype", "Remote"],
               "Xây dựng bản demo ứng dụng di động nhanh bằng Kodular hoặc trợ lý ảo tư vấn tự động bằng Botpress cho các dự án khởi nghiệp/thi đấu ý tưởng.",
               ["Đã triển khai thành công AVI Health (Botpress + Teachable Machine) và các pipeline Kodular."], fb_li=True),
        j_item("frl_06", "Freelance Nghiên cứu Thị trường, Dịch thuật Song ngữ EN-VI & Slide Deck", "Startup & Agency Nước ngoài vào Việt Nam", "freelance_gig", "Global Remote", "Remote 100%", "Freelance Remote", "$12 - $22/giờ hoặc Theo gói", "Upwork / LinkedIn", "https://www.upwork.com/", "careers@pmax.com.vn", "EN/VI", 94,
               ["Bilingual EN/VI", "IELTS 6.0", "Slide Deck", "Market Research"],
               "Tổng hợp báo cáo đối thủ tại Việt Nam bằng tiếng Anh, thiết kế slide PowerPoint thuyết trình nhà đầu tư và dịch tài liệu kinh doanh/tài chính.",
               ["Song ngành Kinh doanh Quốc tế & Chứng khoán UEH + IELTS 6.0 + MOS Expert PowerPoint & Excel."], fb_li=True),
        j_item("frl_07", "CTV Cài đặt Workflow Tự động hóa Báo cáo & CSKH cho Shop Online", "Các chủ shop Facebook / Zalo / TikTok TP.HCM", "freelance_gig", "Vietnam", "Remote / TP.HCM", "Freelance Remote", "1.500.000 - 4.000.000 VNĐ/luồng", "FB Cộng đồng Bán hàng Online", "https://www.facebook.com/search/posts/?q=thue%20setup%20make%20n8n%20tu%20dong", "hr@sapo.vn", "VI", 95,
               ["Automation Freelance", "Make / n8n", "Google Sheets", "E-Commerce"],
               "Cài đặt hệ thống tự động đẩy đơn hàng về Google Sheets, gửi tin nhắc xác nhận khách và thống kê doanh thu/lãi lỗ cuối ngày.",
               ["Đã build luồng Make, n8n và sàn TMĐT AVI Ship + MOS Expert Excel."], fb_li=True),

        # ==================== 10. CHỨNG KHOÁN, PHÂN TÍCH & ĐẦU TƯ ====================
        j_item("stk_01", "Thực tập sinh Phân tích Cổ phiếu & Dữ liệu (TP.HCM / Hybrid)", "Chứng khoán ACBS / SSI Partners TP.HCM", "stock", "Vietnam", "TP.HCM (Q.1)", "Thực tập TP.HCM", "4.500.000 - 6.500.000 VNĐ", "ACBS / SSI Careers", "https://www.ssi.com.vn/en/about-ssi/careers", "hr@acbs.com.vn", "VI/EN", 97,
               ["VN100 Research", "Chứng khoán UEH", "Technical Analysis", "Thực tập"],
               "Thu thập dữ liệu báo cáo tài chính doanh nghiệp VN100, theo dõi chỉ báo kỹ thuật/dòng tiền ngành và hỗ trợ cập nhật slide nhận định thị trường.",
               ["Song ngành Thị trường Chứng khoán UEH + tự code bot n8n & sàng lọc ~130 mã VN100 (đạt 10% ROI/3 tháng trên vốn $5,000)."], enterprise=True),
        j_item("stk_02", "Fintech & Quantitative Stock Product Intern (Remote / Hybrid)", "Chứng khoán DNSE Partners", "stock", "Vietnam", "Remote TP.HCM / Hybrid", "Remote Part-time", "5.000.000 - 8.500.000 VNĐ", "DNSE Tuyển Dụng", "https://www.dnse.com.vn/tuyen-dung", "tuyendung@sapp.edu.vn", "VI/EN", 98,
               ["Fintech Chứng khoán", "Backtesting", "n8n Alerts", "Remote"],
               "Phối hợp team sản phẩm chứng khoán số kiểm thử tín hiệu cảnh báo mua/bán, backtest chỉ báo kỹ thuật và xây kịch bản tổng hợp tin tức thị trường.",
               ["Xây dựng hoàn chỉnh bộ quét VN100 (8 chiến lược, Fibonacci, Ichimoku, R:R 1:3.6) và bot tin tức n8n."]),
        j_item("stk_03", "Investment Research & ESG Equities Intern (TP.HCM)", "KPMG / Quỹ Đầu tư ESG TP.HCM", "stock", "Vietnam", "TP.HCM (Q.1)", "Thực tập TP.HCM", "6.000.000 - 9.000.000 VNĐ", "VinaCapital / LinkedIn", "https://vinacapital.com/careers/", "career@kpmg.com", "EN/VI", 94,
               ["Quỹ Đầu tư TP.HCM", "ESG Equities", "Airlangga Exchange", "IELTS 6.0"],
               "Support fund research teams with VN-Index sector trackers, ESG disclosure screening of listed equities, and automated market news digests.",
               ["Dual Major Stock Market UEH + ESG in Business & Law (Indonesia) + VN100 bot + MOS Expert."], enterprise=True, fb_li=True),
        j_item("stk_04", "Thực tập sinh Môi giới & Tư vấn Đầu tư Chứng khoán (TP.HCM)", "Chứng khoán Vietcap / HSC / VNDIRECT TP.HCM", "stock", "Vietnam", "TP.HCM (Q.1 / Q.3)", "Thực tập TP.HCM", "4.000.000 - 7.000.000 VNĐ + Hoa hồng", "Vietcap / VNDIRECT Careers", "https://www.vndirect.com.vn/co-hoi-nghe-nghiep/", "hr@sapp.edu.vn", "VI", 93,
               ["Chứng khoán TP.HCM", "Nhận định thị trường", "n8n Tin tức", "Thực tập"],
               "Theo dõi diễn biến phiên giao dịch, tổng hợp bản tin cổ phiếu sáng/chiều cho khách hàng, hỗ trợ lọc cổ phiếu có dòng tiền tốt.",
               ["Chuyên ngành Thị trường Chứng khoán UEH + có sẵn công cụ lọc cổ phiếu VN100 và bot tổng hợp tin chứng khoán tự động."]),
        j_item("stk_05", "CTV Nội dung & Nghiên cứu Thị trường Chứng khoán (Remote)", "Finhay / Fintech Đầu tư VN", "stock", "Vietnam", "Remote TP.HCM / Toàn quốc", "Remote Part-time", "4.000.000 - 7.000.000 VNĐ", "Finhay Careers", "https://finhay.com.vn/tuyen-dung/", "tuyendung@vnpay.vn", "VI", 94,
               ["Fintech Đầu tư", "Content Chứng khoán", "n8n Bot", "Remote Part-time"],
               "Biên tập bản tin thị trường chứng khoán ngắn gọn mỗi ngày, giải thích khái niệm đầu tư cho người mới và hỗ trợ sản xuất video ngắn tài chính.",
               ["Bot n8n tổng hợp tin chứng khoán + kỹ năng giảng dạy dễ hiểu + làm video AI (Google Omni / Veo 3)."]),
        j_item("stk_06", "Junior Quantitative & Market Data Researcher (Remote APAC)", "CoinGecko (Remote APAC)", "stock", "Global Remote", "Remote APAC (VN OK)", "Remote Quốc tế", "$600 - $1,100/tháng", "CoinGecko Careers", "https://www.coingecko.com/en/careers", "hello@coingecko.com", "EN", 90,
               ["Market Data", "Technical Analysis", "Google Data Analytics", "APAC Remote"],
               "Track market liquidity, backtest momentum indicators, maintain clean market spreadsheets, and automate news/data feeds for APAC.",
               ["n8n market news & TA bot (10% ROI/3 months) + Google Data Analytics + MOS Expert."], enterprise=True),

        # ==================== 11. TÀI CHÍNH, KẾ TOÁN, DATA & EXCEL/BI ====================
        j_item("fin_01", "Data & Business Intelligence Intern (TP.HCM)", "MoMo (M_Service)", "finance", "Vietnam", "TP.HCM (Q.7)", "Thực tập TP.HCM", "5.000.000 - 7.500.000 VNĐ", "MoMo Careers", "https://careers.momo.vn/", "tuyendung@mservice.com.vn", "VI/EN", 95,
               ["Google Data Analytics", "Fintech Q.7", "Dashboard", "Thực tập"],
               "Làm sạch dữ liệu giao dịch ví điện tử, dựng báo cáo theo dõi chỉ số vận hành hàng tuần và tự động hóa quy trình tổng hợp số liệu Excel.",
               ["Google Data Analytics + MOS Expert + tự làm dashboard dữ liệu real-time và xuất báo cáo cho 113+ người (HuReA Hub)."], enterprise=True),
        j_item("fin_02", "Financial Operations & Analytics Intern (TP.HCM)", "Timo Digital Bank", "finance", "Vietnam", "TP.HCM (Q.1 / Q.3)", "Thực tập TP.HCM", "4.500.000 - 6.500.000 VNĐ", "Timo Careers", "https://timo.vn/en/careers/", "support@timo.vn", "EN/VI", 93,
               ["Digital Banking", "TP.HCM", "MOS Expert", "Thực tập"],
               "Support Finance Operations with transaction reconciliation spreadsheets, automated reporting workflows, and clean KPI tracking.",
               ["UEH Dual Major + Google Data Analytics + MOS Expert + IELTS 6.0."]),
        j_item("fin_03", "Fintech Business Analyst Intern (TP.HCM)", "ZaloPay / Fintech Q.7", "finance", "Vietnam", "TP.HCM (Q.7)", "Thực tập TP.HCM", "5.000.000 - 8.000.000 VNĐ", "VNG / MoMo Careers", "https://career.vng.com.vn/", "hr@mservice.com.vn", "VI/EN", 93,
               ["Business Analyst", "Fintech Q.7", "ERP Workflow", "Thực tập"],
               "Hỗ trợ viết đặc tả luồng tính năng thanh toán, kiểm thử giao diện, phân tích hành vi người dùng và tổng hợp báo cáo lỗi sản phẩm.",
               ["Tự thiết kế toàn bộ 20+ màn hình nghiệp vụ của HuReA Hub ERP + sàn TMĐT AVI Ship + VNDEER."], enterprise=True),
        j_item("fin_04", "Data & E-Commerce Analytics Intern (TP.HCM)", "Shopee / Retail Tech TP.HCM", "finance", "Vietnam", "TP.HCM (Q.1)", "Thực tập TP.HCM", "5.000.000 - 7.500.000 VNĐ", "Shopee Careers", "https://careers.shopee.vn/", "tuyendung@cellphones.com.vn", "EN/VI", 92,
               ["Shopee Q.1", "Data Analytics", "E-Commerce", "Thực tập"],
               "Monitor category conversion metrics, automate daily Excel/Sheets performance trackers, and benchmark promotional campaigns.",
               ["Google Data Analytics + MOS Expert + built AVI Ship e-commerce prototype + IELTS 6.0."], enterprise=True),
        j_item("fin_05", "Corporate Finance & FP&A Data Assistant (Part-time TP.HCM)", "Tech & Retail Finance TP.HCM", "finance", "Vietnam", "TP.HCM (Bình Thạnh / Remote)", "Part-time TP.HCM", "4.500.000 - 6.500.000 VNĐ", "TopCV Finance", "https://www.topcv.vn/", "hr@concung.com", "VI", 92,
               ["FP&A", "Excel MOS Expert", "Data Analytics", "Part-time"],
               "Đối chiếu bảng tính doanh thu - chi phí, chuẩn hóa dữ liệu hóa đơn và hỗ trợ tự động hóa báo cáo tài chính tuần bằng Excel/Make.",
               ["MOS Expert + Google Data Analytics + kinh nghiệm xây hệ thống xuất Excel/PDF hàng loạt."]),
        j_item("fin_06", "Remote Junior Financial & Data Analyst (Part-time Worldwide)", "Remote Finance & Bookkeeping Network", "finance", "Global Remote", "Worldwide Remote", "Part-time Remote", "$12 - $18/giờ", "WeWorkRemotely / Jobicy", "https://weworkremotely.com/categories/remote-finance-and-legal-jobs", "career@kpmg.com", "EN", 89,
               ["Financial CSV", "MOS Expert", "n8n Reports", "Remote USD"],
               "Clean financial CSV exports, update weekly startup KPI trackers, and automate spreadsheet reporting via Make/n8n.",
               ["MOS Expert + Google Data Analytics + n8n finance bot tracking $5,000 portfolio."]),

        # ==================== 12. KINH DOANH QUỐC TẾ, XNK, ESG & NGO ====================
        j_item("ses_01", "International Partnerships & Trade Intern (TP.HCM / Hybrid)", "Glints / Trade Advisory VN", "sales_esg", "Vietnam", "TP.HCM (Q.1 / Q.3)", "Thực tập TP.HCM", "4.500.000 - 7.000.000 VNĐ + Bonus", "Glints Careers", "https://glints.com/vn/companies/glints", "hi@glints.com", "EN/VI", 94,
               ["B2B Partnerships", "International Business", "TP.HCM", "Thực tập"],
               "Tìm kiếm đối tác doanh nghiệp SME và quốc tế tại TP.HCM, hỗ trợ lên deck song ngữ và theo dõi tiến độ hợp tác trên CRM.",
               ["Song ngành Kinh doanh Quốc tế UEH + xây dựng nền tảng HR HuReA Hub + gây quỹ 30+ triệu VNĐ."]),
        j_item("ses_03", "Youth & Sustainability Programs Intern (Remote / Hybrid)", "UNICEF Vietnam / YAI Partner Initiatives", "sales_esg", "Vietnam", "Remote TP.HCM / Hybrid", "Thực tập Remote", "Trợ cấp thực tập NGO", "UN Jobs / UNICEF", "https://www.unicef.org/vietnam/careers", "tuyendung@giaohangtietkiem.vn", "EN/VI", 97,
               ["Unicef Green Youth Lab", "ESG", "VNDEER", "Airlangga"],
               "Support youth environmental initiatives, climate resilience documentation, community event coordination, and impact data tracking.",
               ["Thành viên Green Youth Lab - YAI (Unicef) + sáng lập VNDEER (quỹ 30+ triệu) + trao đổi Luật Môi trường tại Indonesia."], enterprise=True),
        j_item("ses_04", "ESG & Sustainable Finance Research Intern (TP.HCM Q.1)", "PwC / KPMG Sustainability Advisory TP.HCM", "sales_esg", "Vietnam", "TP.HCM (Q.1)", "Thực tập TP.HCM", "4.500.000 - 7.000.000 VNĐ", "KPMG / PwC Careers", "https://www.pwc.com/vn/en/careers.html", "career@kpmg.com", "EN/VI", 95,
               ["Big4 ESG Q.1", "Environmental Law", "Google Data Analytics", "Thực tập"],
               "Research GRI/ISSB ESG reporting standards, benchmark sustainability disclosures of Vietnamese listed companies, and organize environmental data.",
               ["Song ngành Chứng khoán UEH + chứng chỉ ESG & Luật Môi trường (Airlangga) + Giải Nhì Sáng tạo Xanh miền Trung."], enterprise=True),
        j_item("ses_05", "Youth4Climate & Sustainable Development Intern (Remote/Hybrid)", "UNDP Vietnam / Climate Partners", "sales_esg", "Vietnam", "Remote TP.HCM / Hybrid", "Thực tập Remote", "Trợ cấp NGO Quốc tế", "UNDP Careers", "https://www.undp.org/vietnam/jobs", "tuyendung@coolmate.me", "EN/VI", 95,
               ["UNDP Climate", "Green Youth Lab", "VNDEER", "IELTS 6.0"],
               "Document green innovation community projects, coordinate youth climate workshops, and synthesize bilingual sustainability datasets.",
               ["Green Youth Lab (Unicef) + VNDEER disaster GIS platform + Central Vietnam Green Innovation Second Prize."], enterprise=True),
        j_item("ses_06", "Social Impact & CSR Coordinator (Part-time TP.HCM)", "LIN Center for Community Development TP.HCM", "sales_esg", "Vietnam", "TP.HCM (Q.1 / Bình Thạnh)", "Part-time TP.HCM", "4.000.000 - 6.000.000 VNĐ", "UN Jobs / NGO VN", "https://unjobs.org/duty_stations/vietnam", "hr@concung.com", "VI/EN", 95,
               ["CSR TP.HCM", "NGO", "VNDEER", "Dạy tình thương"],
               "Kết nối tình nguyện viên và doanh nghiệp tài trợ dự án cộng đồng tại TP.HCM, quản lý hồ sơ tác động xã hội và điều phối sự kiện thiện nguyện.",
               ["Sáng lập VNDEER (quỹ 30+ triệu) + 3 tháng dạy lớp học tình thương + chứng chỉ Project Management."]),
        # ==================== EXTRA EXPANDED CURATED ROLES ACROSS ALL 12 DOMAINS ====================
        j_item("hr_07", "Employer Branding & Campus Recruitment Intern (TP.HCM)", "VNG / MoMo / Glints Campus Team", "hr_talent", "Vietnam", "TP.HCM (Q.7 / Q.1 / Remote)", "Thực tập TP.HCM", "4.500.000 - 7.000.000 VNĐ", "YBox / LinkedIn Campus", "https://career.vng.com.vn/", "hi@glints.com", "VI/EN", 96,
               ["Employer Branding", "Campus HR", "UEH Network", "Thực tập"],
               "Phối hợp tổ chức ngày hội việc làm sinh viên tại các trường Đại học TP.HCM, viết nội dung tuyển dụng và hỗ trợ điều phối CLB đại sứ thương hiệu.",
               ["Leader CLB Nhân sự UEH 107+ thành viên + tổ chức sự kiện bonding và xây dựng cổng nội bộ HuReA Hub."]),
        j_item("hr_08", "Recruitment Assistant & Interview Scheduler (Remote Part-time)", "Remote HR Agency APAC", "hr_talent", "Global Remote", "Remote APAC (VN OK)", "Remote Part-time", "$10 - $16/giờ", "Remotive / WorkingNomads", "https://remotive.com/remote-jobs/hr", "hr@1office.vn", "EN/VI", 94,
               ["TA Scheduling", "ATS Coordinator", "MOS Expert", "Remote Part-time"],
               "Maintain interview pipeline trackers, send candidate status updates, and organize structured interview scorecards for hiring teams.",
               ["HuReA Hub optimal meeting scheduler + 360 scoring workflows + IELTS 6.0."]),
        j_item("hr_09", "Talent Acquisition & HR Operations Intern (TP.HCM)", "Sapo / Haravan People Team", "hr_talent", "Vietnam", "TP.HCM (Tân Bình / Q.3)", "Thực tập TP.HCM", "4.500.000 - 6.500.000 VNĐ", "Haravan Careers", "https://www.haravan.com/tuyen-dung", "hr@haravan.com", "VI", 95,
               ["TA Intern", "HR Ops", "Onboarding", "TP.HCM"],
               "Hỗ trợ sàng lọc hồ sơ thực tập sinh và khối kinh doanh, sắp xếp lịch phỏng vấn và cập nhật dữ liệu nhân sự nội bộ.",
               ["HuReA Hub HR ERP + Leader team Bond & Benefit tại CLB Nhân sự UEH."]),
        j_item("biz_06", "Account Executive Assistant & B2B Proposals (Part-time TP.HCM)", "PMAX / Chin Media Digital Agency", "business_sales", "Vietnam", "TP.HCM (Q.1 / Q.3 / Remote)", "Part-time TP.HCM", "5.000.000 - 8.500.000 VNĐ", "YBox / LinkedIn Agency", "https://ybox.vn/tuyen-dung", "hr@pmax.com.vn", "VI/EN", 95,
               ["Account Intern", "Proposal Deck", "MOS Expert", "TP.HCM"],
               "Hỗ trợ Account chuẩn bị hồ sơ năng lực, tổng hợp báo giá dịch vụ marketing, cập nhật tiến độ hợp đồng và chăm sóc khách hàng doanh nghiệp.",
               ["Song ngành Kinh doanh QT UEH + MOS Expert PowerPoint/Excel + IELTS 6.0."]),
        j_item("biz_07", "Partnership & Corporate Sponsorship Intern (TP.HCM)", "StartupHub / Tổ chức Hướng nghiệp SV", "business_sales", "Vietnam", "TP.HCM (Q.1 / Q.10)", "Thực tập TP.HCM", "4.000.000 - 7.000.000 VNĐ + Bonus", "YBox / UEH Careers", "https://ybox.vn/tuyen-dung", "hr@base.vn", "VI/EN", 95,
               ["Sponsorship", "B2B Outreach", "VNDEER 30M+", "Thực tập"],
               "Liên hệ doanh nghiệp tài trợ học bổng và sự kiện sinh viên tại TP.HCM, gửi hồ sơ hợp tác và theo dõi cam kết quyền lợi đối tác.",
               ["Trực tiếp gây quỹ 30+ triệu VNĐ cho dự án VNDEER + Leader team Bond & Benefit tại UEH."]),
        j_item("biz_08", "Remote SaaS Customer Onboarding & Sales Support (Part-time)", "1Office / Base.vn Cloud Partners", "business_sales", "Vietnam", "Remote / TP.HCM", "Remote Part-time", "5.000.000 - 8.500.000 VNĐ", "TopCV / Glints", "https://1office.vn/tuyen-dung", "hr@1office.vn", "VI/EN", 95,
               ["SaaS Sales Support", "Product Demo", "CRM", "Remote Part-time"],
               "Hướng dẫn khách hàng doanh nghiệp nhỏ làm quen phần mềm quản lý công việc, ghi nhận nhu cầu mở rộng gói dịch vụ và cập nhật CRM.",
               ["Kinh nghiệm tự triển khai hệ thống ERP HuReA Hub cho 113+ user + CSKH thực tế."]),
        j_item("ast_07", "Personal & Research Assistant to Startup Founder (Remote)", "Remote Venture & Consulting Team", "assistant_ops", "Global Remote", "Worldwide Remote (VN OK)", "Remote Part-time", "$12 - $18/giờ", "Remotive / Himalayas", "https://himalayas.app/jobs/worldwide", "hr@allarahealth.com", "EN", 95,
               ["Founder EA", "Market Research", "Async Ops", "IELTS 6.0"],
               "Compile weekly market briefs, organize inbox priorities, prepare concise slide summaries, and track deliverables across remote contributors.",
               ["Foundations of Project Management + IELTS 6.0 + Google Data Analytics + MOS Expert."]),
        j_item("ast_08", "Academic Operations & Class Coordinator Intern (TP.HCM)", "MindX / Prep Edu Partners", "assistant_ops", "Vietnam", "TP.HCM (Q.3 / Q.7 / Online)", "Thực tập TP.HCM", "4.500.000 - 6.800.000 VNĐ", "MindX Careers", "https://mindx.edu.vn/tuyen-dung", "tuyendung@mindx.edu.vn", "VI/EN", 95,
               ["Academic Ops", "Scheduling", "Google Sheets", "Thực tập"],
               "Điều phối lịch giảng viên và trợ giảng, theo dõi tỷ lệ chuyên cần học viên, chuẩn bị báo cáo vận hành lớp học cuối tuần.",
               ["HuReA Hub optimal scheduling system + 3 tháng kinh nghiệm dạy lớp học tình thương."]),
        j_item("mkt_06", "PR & Event Communications Intern (TP.HCM Part-time)", "YBox / Media Partners TP.HCM", "marketing_content", "Vietnam", "TP.HCM (Q.1 / Q.3)", "Part-time TP.HCM", "4.000.000 - 6.500.000 VNĐ", "YBox Careers", "https://ybox.vn/tuyen-dung", "hr@chinmedia.vn", "VI/EN", 94,
               ["PR Content", "Event Comms", "AI Media", "Part-time TP.HCM"],
               "Viết thông cáo báo chí ngắn, bài recap sự kiện sinh viên, sản xuất video hậu trường bằng công cụ AI và quản lý lịch đăng bài.",
               ["Sản xuất video AI Veo 3 + kinh nghiệm truyền thông VNDEER và CLB UEH 107+ thành viên."]),
        j_item("mkt_07", "YouTube Shorts & TikTok Video AI Editor (Freelance Remote)", "E-Commerce & EdTech Creators", "marketing_content", "Vietnam", "Remote 100%", "Freelance Remote", "2.500.000 - 7.000.000 VNĐ/tháng", "vLance / FB Creator Groups", "https://www.vlance.vn/viec-lam-freelance?q=video+tiktok", "tuyendung@seongon.com", "VI/EN", 96,
               ["AI Video Shorts", "Veo 3 / Omni", "Hook Writing", "Freelance"],
               "Viết kịch bản mở đầu thu hút (3s hook), tạo cảnh quay minh họa bằng Google Veo 3/Omni và ghép phụ đề chuẩn khung dọc 9:16.",
               ["Có sẵn 3 video AI thực chiến trên Portfolio cá nhân + tư duy thiết kế chuyển đổi."], fb_li=True),
        j_item("mkt_08", "Marketing Data & Campaign Tracking Assistant (Remote Intern)", "SEONGON / PMAX Digital Performance", "marketing_content", "Vietnam", "Remote TP.HCM / Hybrid", "Remote Intern", "4.500.000 - 7.000.000 VNĐ", "TopCV Marketing", "https://seongon.com/tuyen-dung", "hr@pmax.com.vn", "VI/EN", 94,
               ["Marketing Data", "Google Data Analytics", "MOS Expert", "Remote Intern"],
               "Tổng hợp chỉ số click, tỷ lệ chuyển đổi từ các chiến dịch nội dung về Google Sheets/Excel, hỗ trợ tạo báo cáo tự động gửi khách hàng.",
               ["Google Data Analytics + MOS Expert + tự động hóa báo cáo bằng Make/n8n."]),
        j_item("ecm_06", "Cross-Border Trade & E-Commerce Fulfillment Intern (TP.HCM)", "Giao Hàng Nhanh / Ahamove Partners", "ecom_cs", "Vietnam", "TP.HCM (Q.10 / Tân Bình)", "Thực tập TP.HCM", "4.500.000 - 7.000.000 VNĐ", "Ahamove / GHN Careers", "https://www.ahamove.com/tuyen-dung", "talent@ahamove.com", "VI/EN", 95,
               ["Fulfillment Ops", "AVI Ship", "Excel Analytics", "Thực tập"],
               "Theo dõi tỷ lệ giao hàng đúng hẹn (SLA), phối hợp xử lý khiếu nại đơn hàng hỏa tốc và đối soát COD bằng bảng tính Excel tự động.",
               ["Xây dựng mô hình sàn & giao vận AVI Ship + MOS Expert + Kinh doanh Quốc tế UEH."]),
        j_item("ecm_07", "Remote Customer Success & Onboarding Associate (APAC)", "Buffer / Make Global Partners", "ecom_cs", "Global Remote", "Worldwide Remote (VN OK)", "Remote Quốc tế", "$700 - $1,200/tháng", "Remotive / RemoteOK", "https://buffer.com/journey", "hello@buffer.com", "EN", 93,
               ["Customer Success", "No-Code Onboarding", "IELTS 6.0", "Remote"],
               "Guide new users via email and live chat on setting up automated social/CRM workflows, write clear help docs, and tag product feedback.",
               ["Built Make/n8n/Botpress user workflows + IELTS 6.0 + frontline service experience."]),
        j_item("adm_06", "Chuyên viên Tư vấn Khóa học IELTS & Kỹ năng Sinh viên (Remote)", "Jaxtina / StepUp Education Partners", "admissions_sale", "Vietnam", "Remote / TP.HCM", "Remote Part-time", "4.500.000 - 8.500.000 VNĐ", "TopCV / Glints", "https://jaxtina.com/tuyen-dung/", "tuyendung@jaxtina.com", "VI/EN", 94,
               ["IELTS 6.0", "EdTech Advising", "CRM Follow-up", "Remote Part-time"],
               "Tư vấn lộ trình học IELTS 5.0-6.5 và tin học văn phòng MOS cho sinh viên đại học TP.HCM qua điện thoại và Zalo OA.",
               ["Sinh viên UEH có IELTS 6.0 và MOS Expert nên hiểu rõ tâm lý học viên đại học."]),
        j_item("adm_07", "CTV Tuyển sinh Chương trình Ngoại khóa & Cuộc thi STEM (Part-time)", "TEKY / MindX Events TP.HCM", "admissions_sale", "Vietnam", "TP.HCM (Q.3 / Q.7 / Online)", "Part-time TP.HCM", "4.000.000 - 7.000.000 VNĐ", "YBox / FB Cộng đồng", "https://mindx.edu.vn/tuyen-dung", "hr@apollo.edu.vn", "VI", 94,
               ["STEM Outreach", "Samsung Top 25", "Part-time TP.HCM", "Event"],
               "Giới thiệu sân chơi khoa học công nghệ, trại hè AI cho phụ huynh học sinh Cấp 1-2 và hướng dẫn thí sinh hoàn thiện đơn đăng ký.",
               ["Top 25 Samsung Solve For Tomorrow + Giải Nhì KHKT cấp Tỉnh + 3 tháng dạy lớp tình thương."]),
        j_item("frl_08", "Freelance Làm Dashboard Tài chính Cá nhân / Doanh nghiệp Nhỏ (Google Sheets)", "Khách hàng Startup & SME VN", "freelance_gig", "Vietnam", "Remote 100%", "Freelance Remote", "1.500.000 - 5.000.000 VNĐ/file", "vLance / FB Excel VN", "https://www.vlance.vn/viec-lam-freelance?q=excel+dashboard", "hr@mservice.com.vn", "VI/EN", 96,
               ["Excel Dashboard", "MOS Expert", "Cashflow Sheet", "Freelance"],
               "Thiết kế file Google Sheets / Excel theo dõi dòng tiền thu chi, tự động vẽ biểu đồ doanh thu-lợi nhuận và xuất báo cáo PDF hàng tháng.",
               ["MOS Expert + Google Data Analytics + chức năng xuất PDF/Excel hàng loạt trên HuReA Hub."]),
        j_item("frl_09", "Freelance Thiết kế Trang Portfolio & Web Sự Kiện (Vibe Code Nhanh)", "Cá nhân / CLB / Doanh nghiệp nhỏ", "freelance_gig", "Vietnam", "Remote 100%", "Freelance Remote", "1.500.000 - 4.500.000 VNĐ/site", "FB Freelance Web VN / vLance", "https://www.vlance.vn/viec-lam-freelance?q=landing+page", "hotro@vlance.vn", "VI/EN", 97,
               ["Portfolio Web", "Vibe Code", "GitHub Pages", "Freelance"],
               "Nhận dựng trang Portfolio cá nhân, trang giới thiệu dự án học thuật/cuộc thi kèm hiệu ứng mượt và tối ưu tốc độ tải cho khách hàng.",
               ["Tự xây Portfolio cá nhân trên GitHub Pages và 5 web ứng dụng chạy thật."]),
        j_item("stk_07", "Quantitative Equity Data & News Assistant (Remote Part-time)", "FinTech / Stock Analytics Projects", "stock", "Global Remote", "Remote 100% (VN OK)", "Remote Part-time", "$12 - $18/giờ", "RemoteOK / Jobicy", "https://remotive.com/remote-jobs/finance-legal", "hello@coingecko.com", "EN/VI", 95,
               ["VN100 Bot", "Market News Feed", "Backtesting", "Remote Part-time"],
               "Aggregate daily equities/macro news headlines, maintain structured market ticker sheets, and validate technical signal alerts.",
               ["Built n8n stock bot + ~130 VN100 quantitative screener achieving 10% ROI in 3 months."]),
        j_item("stk_08", "Thực tập sinh Phân tích Dữ liệu Thị trường Vốn & Cổ phiếu", "Chứng khoán ACBS / VNDIRECT Partners TP.HCM", "stock", "Vietnam", "TP.HCM (Q.1 / Q.3)", "Thực tập TP.HCM", "4.500.000 - 7.500.000 VNĐ", "ACBS / TopCV Finance", "https://www.acbs.com.vn/", "hr@acbs.com.vn", "VI/EN", 96,
               ["Chứng khoán UEH", "Excel Valuation", "IELTS 6.0", "Thực tập"],
               "Thu thập chỉ số tài chính P/E, P/B, ROE ngành chứng khoán-ngân hàng-bán lẻ, chuẩn hóa biểu đồ so sánh và hỗ trợ viết báo cáo tuần.",
               ["Sinh viên song ngành Thị trường Chứng khoán UEH + Google Data Analytics + MOS Expert."]),
        j_item("fin_07", "ESG & Green Finance Data Research Assistant (Remote Intern)", "Climate & Impact Advisory Partners", "sales_esg", "Global Remote", "Remote TP.HCM / Global", "Remote Intern", "Trợ cấp / Project Stipend", "Climatebase / UN Partner Feed", "https://climatebase.org/jobs?remote=true", "career@kpmg.com", "EN/VI", 96,
               ["ESG Research", "Airlangga Law", "Green Youth Lab", "Remote Intern"],
               "Track corporate carbon/ESG reporting metrics across ASEAN enterprises, organize regulatory summaries, and update impact scorecards.",
               ["Universitas Airlangga ESG & Environmental Law exchange + Green Youth Lab (Unicef) + VNDEER founder."]),
        j_item("fin_08", "Thực tập sinh Xuất nhập khẩu & Chứng từ Thương mại Quốc tế", "Logistics & Trade Partners TP.HCM", "sales_esg", "Vietnam", "TP.HCM (Q.1 / Tân Bình)", "Thực tập TP.HCM", "4.500.000 - 6.800.000 VNĐ", "TopCV Xuất nhập khẩu", "https://www.topcv.vn/tim-viec-lam-xuat-nhap-khau-thuc-tap-tai-ho-chi-minh-kl2", "talent@ghn.vn", "EN/VI", 95,
               ["Xuất nhập khẩu", "Kinh doanh QT UEH", "MOS Expert", "IELTS 6.0"],
               "Kiểm tra bộ chứng từ Invoice, Packing List, Bill of Lading, liên hệ hãng tàu/forwarder bằng tiếng Anh và cập nhật bảng theo dõi lô hàng.",
               ["Song ngành Kinh doanh Quốc tế UEH + IELTS 6.0 + MOS Expert Excel + trao đổi sinh viên Indonesia."]),

        # ==================== 13. THỜI VỤ, SỰ KIỆN, PG/PB & VIỆC LÀM NGÀY (TP.HCM) ====================
        j_item("evt_01", "CTV Điều phối & Check-in Sự kiện Doanh nghiệp / Hội thảo (Lương ngày TP.HCM)", "Event & Activation Hub TP.HCM", "event_seasonal", "Vietnam", "TP.HCM (Q.1 / Q.3 / SECC Q.7)", "Sự kiện / Thời vụ", "250.000 - 450.000 VNĐ/ngày", "YBox / FB Sự kiện TP.HCM", "https://ybox.vn/tuyen-dung?keyword=s%E1%BB%B1+ki%E1%BB%87n", "hr@chinmedia.vn", "VI/EN", 96,
               ["Sự kiện TP.HCM", "Check-in", "IELTS 6.0", "Lương ngày"],
               "Đón tiếp khách mời, check-in QR code, hướng dẫn đại biểu song ngữ tại hội thảo, triển lãm SECC Quận 7 và sự kiện thương hiệu cuối tuần.",
               ["Leader team Bond & Benefit UEH (107+ thành viên) + IELTS 6.0 + kinh nghiệm phục vụ khách hàng trực tiếp."], fb_li=True),
        j_item("evt_02", "CTV Trực Gian hàng Triển lãm Quốc tế & Phiên dịch Booth (SECC Q.7)", "Trade Expo & Exhibition Partners", "event_seasonal", "Vietnam", "TP.HCM (Quận 7 - SECC)", "Sự kiện / Thời vụ", "350.000 - 600.000 VNĐ/ngày", "YBox / LinkedIn VN", "https://vn.linkedin.com/jobs/search/?keywords=Event%20Coordinator&location=Ho%20Chi%20Minh%20City", "hr@pmax.com.vn", "EN/VI", 95,
               ["SECC Quận 7", "Bilingual Booth", "Kinh doanh QT", "Thời vụ"],
               "Trực gian hàng doanh nghiệp nước ngoài tại triển lãm SECC, giới thiệu tài liệu sản phẩm bằng tiếng Anh và ghi nhận danh thiếp khách B2B.",
               ["Song ngành Kinh doanh Quốc tế UEH + IELTS 6.0 + chương trình trao đổi quốc tế Indonesia."], fb_li=True),
        j_item("evt_03", "Nhân sự Thời vụ Hội chợ Sinh viên & Activation Campus (TP.HCM)", "Brand Activation & Youth Events", "event_seasonal", "Vietnam", "TP.HCM (Q.1, Q.5, Q.10, Thủ Đức)", "Sự kiện / Thời vụ", "220.000 - 380.000 VNĐ/ca", "Việc Làm Tốt / FB SV UEH", "https://www.vieclamtot.com/viec-lam-thoi-vu-tp-ho-chi-minh", "tuyendung@coolmate.me", "VI", 95,
               ["Activation Campus", "UEH Network", "Part-time Sự kiện", "TP.HCM"],
               "Hỗ trợ tổ chức booth minigame, phát voucher, thu thập form đăng ký và khuấy động không khí tại các trường đại học TP.HCM.",
               ["Leader team Bond & Benefit UEH (107+ TV) + quen tổ chức teambuilding và hoạt động gắn kết sinh viên."]),
        j_item("evt_04", "CTV Khảo sát Thị trường & Phỏng vấn Khách hàng Ngắn hạn (TP.HCM)", "Market Research & Retail Field Team", "event_seasonal", "Vietnam", "TP.HCM (Trung tâm & TTTM)", "Sự kiện / Thời vụ", "250.000 - 450.000 VNĐ/ngày", "YBox / Việc Làm Tốt", "https://www.vieclamtot.com/viec-lam?q=s%E1%BB%B1%20ki%E1%BB%87n&region_v2=13000", "hr@base.vn", "VI", 93,
               ["Khảo sát thị trường", "Thời vụ", "Google Sheets", "TP.HCM"],
               "Phỏng vấn nhanh người tiêu dùng theo bảng hỏi chuẩn trên tablet/Google Forms tại TTTM và tổng hợp dữ liệu sạch cuối ngày.",
               ["Google Data Analytics + MOS Expert + tác phong giao tiếp lịch sự từ kinh nghiệm phục vụ."]),
        j_item("evt_05", "Banquet / Hỗ trợ Hội nghị & Sự kiện Cuối tuần (TP.HCM Q.1 / Q.7)", "Hospitality & Conference Event Crew", "event_seasonal", "Vietnam", "TP.HCM (Q.1 / Q.3 / Q.7)", "Sự kiện / Thời vụ", "260.000 - 420.000 VNĐ/ca", "Hoteljob / Việc Làm Tốt", "https://www.hoteljob.vn/viec-lam/tp-ho-chi-minh", "hr@concung.com", "VI/EN", 93,
               ["Hội nghị Q.1", "Cuối tuần", "Giao tiếp EN/VI", "Lương ca"],
               "Hỗ trợ set-up tài liệu hội nghị, hướng dẫn khách quốc tế và phục vụ tiệc trà giữa giờ cho các sự kiện doanh nghiệp tại Quận 1, Quận 7.",
               ["Kinh nghiệm phục vụ F&B thực tế + IELTS 6.0 giao tiếp khách nước ngoài."]),
        j_item("evt_06", "CTV Hỗ trợ Ngày hội Tuyển sinh & Hướng nghiệp THPT/ĐH TP.HCM", "EdTech & Education Fair Teams", "event_seasonal", "Vietnam", "TP.HCM (Q.1, Q.3, Q.10)", "Sự kiện / Thời vụ", "250.000 - 400.000 VNĐ/ngày", "YBox / MindX Events", "https://mindx.edu.vn/tuyen-dung", "tuyendung@mindx.edu.vn", "VI", 95,
               ["Ngày hội Tuyển sinh", "STEM Fair", "TP.HCM", "Lương ngày"],
               "Đón học sinh & phụ huynh tại ngày hội giáo dục, giới thiệu thông tin học bổng/khóa học và nhập liệu danh sách quan tâm.",
               ["IELTS 6.0 + Top 25 Samsung Solve For Tomorrow + 3 tháng dạy học lớp tình thương."]),

        # ==================== 14. SĂN HR / GỬI CHỦ ĐỘNG (PROACTIVE COLD OUTREACH) ====================
        j_item("hrh_01", "Săn HR: Chủ động xin Thực tập / Part-time Chứng khoán & Phân tích", "Chứng khoán ACBS (Phòng Nhân sự)", "hr_hunt", "Vietnam", "TP.HCM (Q.1) / Hybrid", "Săn HR Chủ Động", "Thỏa thuận Thực tập / Part-time", "Săn HR Trực Tiếp", "https://www.acbs.com.vn/", "hr@acbs.com.vn", "VI/EN", 96,
               ["Săn HR", "Chứng khoán UEH", "VN100 Bot", "Cold Outreach"],
               "Gửi thư trực tiếp tới bộ phận HR ACBS bày tỏ mong muốn thực tập/CTV Phân tích Cổ phiếu & Dữ liệu thị trường, đính kèm minh chứng bot lọc ~130 mã VN100 (10% ROI).",
               ["Song ngành Thị trường Chứng khoán UEH + bot chứng khoán n8n + MOS Expert."], is_hr_hunt=True, enterprise=True),
        j_item("hrh_02", "Săn HR: Chủ động xin Thực tập Data / Fintech / Vận hành", "MoMo (M_Service Talent Acquisition)", "hr_hunt", "Vietnam", "TP.HCM (Q.7) / Hybrid", "Săn HR Chủ Động", "Thỏa thuận Thực tập", "Săn HR Trực Tiếp", "https://careers.momo.vn/", "tuyendung@mservice.com.vn", "VI/EN", 96,
               ["Săn HR", "MoMo Q.7", "Google Data Analytics", "Cold Outreach"],
               "Chủ động gửi hồ sơ tới Talent Acquisition của MoMo giới thiệu năng lực Data Analytics, MOS Expert và kinh nghiệm xây web ERP 113+ thành viên.",
               ["Google Data Analytics + MOS Expert + HuReA Hub ERP."], is_hr_hunt=True, enterprise=True),
        j_item("hrh_03", "Săn HR: Chủ động xin Thực tập HR / Operations / B2B", "Base.vn (HR & Talent Team)", "hr_hunt", "Vietnam", "TP.HCM / Remote", "Săn HR Chủ Động", "Thỏa thuận Thực tập / Part-time", "Săn HR Trực Tiếp", "https://vn.linkedin.com/company/basevn", "hr@base.vn", "VI/EN", 97,
               ["Săn HR", "HR Tech", "HuReA Hub", "Cold Outreach"],
               "Liên hệ chủ động bộ phận HR Base.vn (đồng hành hệ sinh thái ERP nội bộ): giới thiệu sản phẩm tự làm HuReA Hub quản lý 113+ user & đánh giá 360.",
               ["Tự xây dựng cổng quản trị HR HuReA Hub + Leader CLB Nhân sự UEH."], is_hr_hunt=True),
        j_item("hrh_04", "Săn HR: Chủ động xin Thực tập HR Tech / SaaS Onboarding", "1Office (People & HR Team)", "hr_hunt", "Vietnam", "TP.HCM / Remote", "Săn HR Chủ Động", "Thỏa thuận Thực tập / Part-time", "Săn HR Trực Tiếp", "https://1office.vn/tuyen-dung", "hr@1office.vn", "VI/EN", 96,
               ["Săn HR", "1Office", "SaaS & HR", "Cold Outreach"],
               "Gửi thư chủ động tới HR 1Office bày tỏ mong muốn thực tập khối Triển khai/HR Tech hoặc Kinh doanh SME.",
               ["Kinh nghiệm tự làm ERP HuReA Hub + Song ngành Kinh doanh Quốc tế UEH."], is_hr_hunt=True),
        j_item("hrh_05", "Săn HR: Chủ động xin Thực tập / Part-time EdTech & STEM", "MindX Technology School (Talent Team)", "hr_hunt", "Vietnam", "TP.HCM (Q.1, Q.3, Q.7) / Online", "Săn HR Chủ Động", "Part-time / Thực tập", "Săn HR Trực Tiếp", "https://mindx.edu.vn/tuyen-dung", "tuyendung@mindx.edu.vn", "VI/EN", 97,
               ["Săn HR", "MindX", "Trợ giảng / Ops", "Cold Outreach"],
               "Chủ động gửi hồ sơ tới MindX cho các vị trí Trợ giảng STEM, Vận hành lớp học hoặc Tư vấn Tuyển sinh tại TP.HCM.",
               ["Top 25 Samsung Solve For Tomorrow + 3 tháng dạy lớp tình thương + IELTS 6.0."], is_hr_hunt=True),
        j_item("hrh_06", "Săn HR: Chủ động xin Thực tập Logistics & E-Commerce Ops", "Giao Hàng Nhanh (GHN Talent)", "hr_hunt", "Vietnam", "TP.HCM (Tân Bình / Q.10)", "Săn HR Chủ Động", "Thỏa thuận Thực tập", "Săn HR Trực Tiếp", "https://vn.linkedin.com/company/giaohangnhanh", "talent@ghn.vn", "VI/EN", 95,
               ["Săn HR", "GHN", "AVI Ship", "Cold Outreach"],
               "Gửi trực tiếp cho bộ phận Talent GHN giới thiệu dự án mô phỏng giao vận AVI Ship và nền tảng Kinh doanh Quốc tế UEH.",
               ["Dự án AVI Ship + Song ngành Kinh doanh Quốc tế UEH + MOS Expert."], is_hr_hunt=True, enterprise=True),
        j_item("hrh_07", "Săn HR: Chủ động xin Thực tập Delivery / Ops / Business", "Ahamove (Talent Team)", "hr_hunt", "Vietnam", "TP.HCM (Q.10 / Q.1)", "Săn HR Chủ Động", "Thỏa thuận Thực tập / Part-time", "Săn HR Trực Tiếp", "https://www.ahamove.com/tuyen-dung", "talent@ahamove.com", "VI/EN", 95,
               ["Săn HR", "Ahamove", "Operations", "Cold Outreach"],
               "Chủ động kết nối HR Ahamove đề xuất hỗ trợ mảng Operations, Đối soát dữ liệu hoặc CSKH/B2B.",
               ["Dự án AVI Ship + n8n automation + MOS Expert Excel."], is_hr_hunt=True),
        j_item("hrh_08", "Săn HR: Chủ động xin Thực tập / Part-time E-Commerce", "Coolmate (HR & Recruitment)", "hr_hunt", "Vietnam", "TP.HCM (Q.7) / Remote", "Săn HR Chủ Động", "Thỏa thuận Thực tập / Part-time", "Săn HR Trực Tiếp", "https://www.coolmate.me/tuyen-dung", "tuyendung@coolmate.me", "VI/EN", 96,
               ["Săn HR", "Coolmate", "TMĐT & AI Video", "Cold Outreach"],
               "Gửi CV tới Coolmate giới thiệu kỹ năng vận hành TMĐT (AVI Ship), tạo video AI Veo 3 và CSKH trực tiếp.",
               ["AVI Ship + Video AI Google Veo 3 / Omni + Kinh doanh Quốc tế UEH."], is_hr_hunt=True),
        j_item("hrh_09", "Săn HR: Chủ động xin Thực tập Tư vấn ESG & Kiểm toán Bền vững", "KPMG Vietnam (Career & Talent)", "hr_hunt", "Vietnam", "TP.HCM (Q.1)", "Săn HR Chủ Động", "Thỏa thuận Thực tập", "Săn HR Trực Tiếp", "https://vn.linkedin.com/company/kpmg-vietnam", "career@kpmg.com", "EN/VI", 95,
               ["Săn HR", "KPMG", "ESG & Finance", "Cold Outreach"],
               "Proactive outreach to KPMG Talent team highlighting UEH Stock Market & IB dual major + Airlangga Sustainable Business exchange + Unicef Green Youth Lab.",
               ["Airlangga ESG & Environmental Law + Green Youth Lab (Unicef) + IELTS 6.0."], is_hr_hunt=True, enterprise=True),
        j_item("hrh_10", "Săn HR: Chủ động xin Thực tập / Part-time Digital & AI Marketing", "PMAX / Chin Media / SEONGON", "hr_hunt", "Vietnam", "TP.HCM (Q.1 / Q.3) / Remote", "Săn HR Chủ Động", "Thực tập / CTV", "Săn HR Trực Tiếp", "https://seongon.com/tuyen-dung", "hr@pmax.com.vn", "VI/EN", 96,
               ["Săn HR", "Digital Agency", "AI Video & Data", "Cold Outreach"],
               "Chủ động gửi Portfolio tới HR Digital Agency giới thiệu 3 video AI thực tế (Veo 3 / Omni), Landing Page và Google Data Analytics.",
               ["Google Omni / Veo 3 AI Video + Google Data Analytics + IELTS 6.0."], is_hr_hunt=True),
        j_item("hrh_11", "Săn HR: Chủ động xin Thực tập Fintech / Payment Ops", "VNPAY (Tuyển dụng)", "hr_hunt", "Vietnam", "Remote / TP.HCM", "Săn HR Chủ Động", "Thỏa thuận Thực tập", "Săn HR Trực Tiếp", "https://tuyendung.vnpay.vn/", "tuyendung@vnpay.vn", "VI/EN", 94,
               ["Săn HR", "VNPAY", "Fintech", "Cold Outreach"],
               "Gửi hồ sơ chủ động tới VNPAY cho mảng Product Ops, Business Analyst hoặc Market Data Intern.",
               ["HuReA Hub ERP + bot tài chính n8n + MOS Expert."], is_hr_hunt=True, enterprise=True),
        j_item("hrh_12", "Săn HR: Chủ động xin Thực tập / Part-time SaaS & Retail Tech", "Sapo & Haravan (HR Team)", "hr_hunt", "Vietnam", "TP.HCM (Tân Bình / Q.3)", "Săn HR Chủ Động", "Thực tập / Part-time", "Săn HR Trực Tiếp", "https://www.haravan.com/tuyen-dung", "tuyendung@sapo.vn", "VI", 95,
               ["Săn HR", "Sapo / Haravan", "E-Commerce", "Cold Outreach"],
               "Chủ động ứng tuyển vị trí Thực tập Kinh doanh, Triển khai hoặc Marketing TMĐT tại Sapo/Haravan.",
               ["AVI Ship e-commerce prototype + Kinh doanh Quốc tế UEH."], is_hr_hunt=True),
        j_item("hrh_13", "Săn HR: Chủ động xin Trợ giảng / CTV Học thuật Tiếng Anh & MOS", "Apollo / Prep Edu / Jaxtina / Langmaster", "hr_hunt", "Vietnam", "TP.HCM (Q.1, Q.3, Q.10) / Online", "Săn HR Chủ Động", "Part-time Theo giờ", "Săn HR Trực Tiếp", "https://jaxtina.com/tuyen-dung/", "tuyendung@prepedu.com", "EN/VI", 96,
               ["Săn HR", "EdTech / English", "IELTS 6.0", "Cold Outreach"],
               "Chủ động gửi hồ sơ tới hệ thống trung tâm Anh ngữ/EdTech cho vị trí Trợ giảng, Chăm sóc học viên hoặc Tư vấn tuyển sinh.",
               ["IELTS 6.0 + 3 tháng dạy lớp tình thương + MOS Expert."], is_hr_hunt=True),
        j_item("hrh_14", "Săn HR: Chủ động xin Thực tập PMO / Automation / Business Ops", "KMS Technology (Career Team)", "hr_hunt", "Vietnam", "TP.HCM (Tân Bình / Q.1)", "Săn HR Chủ Động", "Thỏa thuận Thực tập", "Săn HR Trực Tiếp", "https://www.kms-technology.com/careers", "career@kms-technology.com", "EN/VI", 94,
               ["Săn HR", "KMS Technology", "PMO / BA", "Cold Outreach"],
               "Chủ động bày tỏ mong muốn thực tập PMO, Business Analyst hoặc HR Operations tại KMS Technology TP.HCM.",
               ["Foundations of Project Management + HuReA Hub 113-user ERP + IELTS 6.0."], is_hr_hunt=True, enterprise=True),
        j_item("hrh_15", "Săn HR: Chủ động xin Remote Intern / Part-time APAC", "Glints / Deel / Make / Buffer (Global HR)", "hr_hunt", "Global Remote", "Worldwide Remote (VN OK)", "Săn HR Chủ Động", "Remote USD / Stipend", "Săn HR Global", "https://vn.linkedin.com/jobs/search/?keywords=Remote%20Intern&f_WT=2", "careers@deel.com", "EN", 94,
               ["Săn HR Global", "Remote APAC", "n8n / Make", "Cold Outreach"],
               "Proactive English application to global remote-first teams expressing readiness for async Junior Operations, Automation, Support, or Research roles (GMT+7).",
               ["IELTS 6.0 + n8n/Make workflows + Universitas Airlangga international exchange."], is_hr_hunt=True, enterprise=True),
    ]

    enriched = []
    for j in items:
        j["ats_profile"] = build_ats_profile(j)
        j["tailored"] = build_tailored_package(j)
        enriched.append(j)
    return enriched

# ---------------------------------------------------------------------------
# 9. MULTI-PORTAL SOURCE RADAR (LINKEDIN VN, FB GROUPS, BIG & SMALL PORTALS)
# ---------------------------------------------------------------------------
SOURCE_RADAR = [
    {
        "group": "📱 Hội nhóm Facebook & Bài đăng Tuyển dụng TP.HCM",
        "items": [
            {"name": "FB: Gia sư Toán Lý Cấp 1, 2 & Tiếng Anh TP.HCM", "url": "https://www.facebook.com/groups/giasutphcm", "note": "Tìm lớp dạy kèm trực tiếp hoặc online TP.HCM"},
            {"name": "FB: Việc làm Part-time Sinh viên UEH / TP.HCM", "url": "https://www.facebook.com/groups/vieclamsinhvienueh", "note": "Trợ giảng, tư vấn tuyển sinh, trợ lý, sự kiện"},
            {"name": "FB: Cộng đồng AI Automation, n8n, Vibe Code VN", "url": "https://www.facebook.com/groups/n8nvietnam", "note": "Job freelance, remote setup AI & bot"},
            {"name": "FB: Tuyển Dụng PG/PB, Sự kiện & Thời vụ TP.HCM", "url": "https://www.facebook.com/groups/tuyendungpgpbsukientphcm", "note": "Sự kiện, check-in, booth, roadshow lương ngày"},
            {"name": "FB: Freelance Việt Nam (Web, Video, Excel)", "url": "https://www.facebook.com/groups/freelancevietnam", "note": "Dự án outsource ngắn hạn trả theo sản phẩm"},
            {"name": "Google X-Ray: Tìm bài đăng FB có Email HR tại TP.HCM", "url": "https://www.google.com/search?q=site%3Afacebook.com%2Fgroups+(%22tuy%E1%BB%83n%22+OR+%22intern%22+OR+%22part-time%22)+%22TP.HCM%22+%22gmail.com%22", "note": "Lọc thẳng các bài viết tuyển dụng có email để bấm gửi ngay"}
        ]
    },
    {
        "group": "💼 LinkedIn VN Jobs & X-Ray Săn HR (Đã fix link vn.linkedin.com)",
        "items": [
            {"name": "LinkedIn VN: Intern / Part-time Finance & Stock (TP.HCM)", "url": "https://vn.linkedin.com/jobs/search/?keywords=Finance%20OR%20Stock%20OR%20Data%20Intern&location=Ho%20Chi%20Minh%20City&f_E=1%2C2", "note": "Lọc sẵn cấp độ Internship & Entry-level tại TP.HCM"},
            {"name": "LinkedIn VN: Remote AI Automation / Data / Assistant (APAC)", "url": "https://vn.linkedin.com/jobs/search/?keywords=n8n%20OR%20Automation%20OR%20Assistant%20OR%20Analyst&f_WT=2&f_E=1%2C2", "note": "Lọc 100% Remote quốc tế / APAC"},
            {"name": "LinkedIn VN: Part-time Tutor / Teaching Assistant / Admissions (HCMC)", "url": "https://vn.linkedin.com/jobs/search/?keywords=Teaching%20Assistant%20OR%20Tutor%20OR%20Admissions&location=Ho%20Chi%20Minh%20City", "note": "Các trung tâm quốc tế, trường học TP.HCM"},
            {"name": "Google X-Ray: Bài đăng Tuyển dụng LinkedIn có Email HR", "url": "https://www.google.com/search?q=site%3Alinkedin.com%2Fposts+(%22hiring%22+OR+%22intern%22+OR+%22remote%22)+(%22Ho+Chi+Minh%22+OR+%22Vietnam%22+OR+%22APAC%22)+%22%40%22", "note": "Tìm bài post của HR/Founder kèm email trực tiếp"}
        ]
    },
    {
        "group": "🇻🇳 Cổng Việc làm Việt Nam (Từ Lớn đến Ngách Sinh viên & Sự kiện)",
        "items": [
            {"name": "Việc Làm Tốt (Chợ Tốt): Part-time & Thời vụ TP.HCM (Có Zalo/SĐT)", "url": "https://www.vieclamtot.com/viec-lam-ban-thoi-gian-tp-ho-chi-minh", "note": "Rất nhiều việc thời vụ, sự kiện, bán thời gian kèm SĐT"},
            {"name": "TopCV: Thực tập & Part-time TP.HCM", "url": "https://www.topcv.vn/tim-viec-lam-thuc-tap-tai-ho-chi-minh-kl2", "note": "Cổng lớn nhất cho SV thực tập & part-time"},
            {"name": "YBox.vn: Việc làm SV, Trợ giảng, NGO, Startup", "url": "https://ybox.vn/tuyen-dung", "note": "Rất mạnh mảng CLB, EdTech, ESG, Marketing, Trợ lý"},
            {"name": "Glints Vietnam: Startup & Công ty Quốc tế TP.HCM", "url": "https://glints.com/vn/opportunities/jobs/explore?locationName=Ho%20Chi%20Minh&jobTypes=PART_TIME%2CINTERNSHIP", "note": "Nhiều startup & remote APAC"},
            {"name": "ITviec & TopDev: Tech, AI, Data, BA Intern TP.HCM", "url": "https://itviec.com/it-jobs/ho-chi-minh-hcm", "note": "Chuyên sâu Fintech, AI, Web, PMO"},
            {"name": "VietnamWorks: Doanh nghiệp lớn TP.HCM", "url": "https://www.vietnamworks.com/viec-lam?g=5&l=29", "note": "Ngân hàng, Chứng khoán, Tập đoàn đa quốc gia"},
            {"name": "JobsGO & Internship.edu.vn: Thực tập Sinh viên", "url": "https://internship.edu.vn/", "note": "Trang ngách chuyên săn thực tập sinh khối Kinh tế/UEH"},
            {"name": "UN Jobs Vietnam: UNICEF, UNDP, NGO", "url": "https://unjobs.org/duty_stations/vietnam", "note": "Cổng chính thức các tổ chức phi chính phủ & ESG tại VN"}
        ]
    },
    {
        "group": "🌍 Việc làm Remote, Outsource & Forums Toàn cầu",
        "items": [
            {"name": "Freelancer.com: Outsource Quốc tế (USD)", "url": "https://www.freelancer.com/jobs/", "note": "Hàng ngàn dự án ngắn hạn về Excel, Web, Video, Automation"},
            {"name": "Remotive: Remote Support, Ops, Sales, Tech", "url": "https://remotive.com/remote-jobs", "note": "Đa số mở cho Worldwide Remote"},
            {"name": "Himalayas.app: Remote Startup & Associate", "url": "https://himalayas.app/jobs/worldwide", "note": "Lọc rõ mức lương USD & timezone"},
            {"name": "WeWorkRemotely: Finance, Ops, Design, AI", "url": "https://weworkremotely.com/", "note": "Bảng tin remote lâu đời"},
            {"name": "Reddit r/forhire & r/hiring", "url": "https://www.reddit.com/r/forhire/new/", "note": "Forum tuyển dụng & thuê freelance trực tiếp lớn nhất"},
            {"name": "VOZ Forum & X / Threads Hiring Feeds", "url": "https://x.com/search?q=%23hiring%20remote&f=live", "note": "Săn tin tuyển dụng thời gian thực trên mạng xã hội"},
            {"name": "Upwork: Freelance n8n, AI Video, Web, Data", "url": "https://www.upwork.com/nx/search/jobs/?q=n8n%20OR%20automation%20OR%20ai%20video", "note": "Kèo freelance trả tiền theo giờ/dự án USD"},
            {"name": "vLance & FreelancerViet: Freelance Việt Nam", "url": "https://www.vlance.vn/viec-lam-freelance", "note": "Làm Landing Page, Excel, Video, Chatbot cho khách VN"},
            {"name": "Climatebase: ESG & Climate Tech Remote", "url": "https://climatebase.org/jobs?remote=true", "note": "Phù hợp hồ sơ Green Youth Lab & VNDEER"}
        ]
    }
]

# ---------------------------------------------------------------------------
# 10. MAIN PIPELINE & AUDIT
# ---------------------------------------------------------------------------
def main():
    print("[1/5] Generating 2,000+ Sources Catalog...")
    import sources_catalog
    cat_res = sources_catalog.build_sources_catalog()
    print(f"      -> Catalog ready: {cat_res['total']} unique clickable sources.")

    print("[2/5] Fetching baseline live remote jobs...")
    live_jobs = fetch_live_remote_jobs(max_per_source=30)
    seen = {re.sub(r"[^a-z0-9]", "", (j["company"] + j["title"]).lower())[:40] for j in live_jobs}
    rit_jobs = fetch_remoteintech_targets(seen)
    live_jobs.extend(rit_jobs)
    print(f"      -> Collected {len(live_jobs)} baseline live remote & remoteintech jobs.")

    print("[3/5] Building curated HCMC-onsite + Events + Săn HR + Remote + Outsource jobs...")
    curated_jobs = get_curated_jobs()
    print(f"      -> Built {len(curated_jobs)} curated jobs.")

    all_jobs = curated_jobs + live_jobs
    all_jobs.sort(key=lambda x: (x["fit_score"], not x["is_live_scraped"]), reverse=True)

    print("[4/5] Verifying HCMC-Only Onsite location rule & combined WP:AISIGNS + career-ops cv-voice audit...")
    non_hcmc_onsite = []
    violations = []
    for job in all_jobs:
        is_remote = "remote" in job.get("work_mode", "").lower() or "remote" in job.get("location", "").lower()
        if job.get("market") == "Vietnam" and not is_remote and "tp.hcm" not in job.get("location", "").lower():
            non_hcmc_onsite.append((job["id"], job["location"], job["work_mode"]))
        t = job["tailored"]
        texts_to_check = [
            ("cv_summary_en", t["cv_summary_en"]),
            ("cv_summary_vi", t["cv_summary_vi"]),
            ("cover_letter_en", t["cover_letter_en"]),
            ("cover_letter_vi", t["cover_letter_vi"]),
            ("email_subject", t["email_subject"]),
            ("email_body", t["email_body"]),
            ("zalo_message", t.get("zalo_message", "")),
        ] + [(f"subj_{k}", v) for k, v in t["subject_variants"].items()]
        for field_name, txt in texts_to_check:
            hits = check_ai_signs(txt)
            if hits:
                violations.append((job["id"], field_name, hits))

    assert not non_hcmc_onsite, f"Found non-HCMC onsite jobs: {non_hcmc_onsite}"
    if violations:
        print(f"      [WARNING] Found {len(violations)} AI-writing hits:")
        for v in violations[:15]:
            print("       ", v)
        raise SystemExit(1)
    print("      [PASS] 0 non-HCMC onsite jobs & 0 AI-writing pattern violations across ALL 15 categories!")

    print("[5/5] Exporting data/jobs_data.json and data/jobs_data.js...")
    payload = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "candidate": CANDIDATE_PROFILE,
        "categories": CATEGORIES,
        "source_radar": SOURCE_RADAR,
        "banned_ai_patterns": BANNED_AI_PATTERNS,
        "stats": {
            "total": len(all_jobs),
            "live_scraped": len(live_jobs),
            "curated": len(curated_jobs),
            "with_direct_email": len([j for j in all_jobs if j.get("hr_email")]),
            "with_zalo_phone": len([j for j in all_jobs if j.get("contact_phone")]),
            "hr_hunt_count": len([j for j in all_jobs if j.get("category") == "hr_hunt"]),
            "sources_count": cat_res["total"],
        },
        "jobs": all_jobs
    }

    (DATA_DIR / "jobs_data.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (DATA_DIR / "jobs_data.js").write_text("window.__JOB_HUB_DATA__ = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"Done! Baseline total jobs: {len(all_jobs)}")

if __name__ == "__main__":
    main()
