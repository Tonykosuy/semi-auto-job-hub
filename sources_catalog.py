#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
2,000+ Global & Vietnam Job Discovery Sources Catalog Generator.

Generates data/sources_catalog.json and data/sources_catalog.js across 9 channels:
  - linkedin: LinkedIn VN/Global searches & Recruiter X-Ray ("Săn HR") — ALL using vn.linkedin.com
  - facebook: Vietnam & Global Facebook Groups + Google X-Ray with email/Zalo filters
  - x_twitter: X (Twitter) live hiring & freelance searches + X-Ray
  - threads: Threads.net Vietnam & Global hiring feeds + X-Ray
  - forums: Reddit, Hacker News, Dev.to, Mastodon, Lemmy, VOZ, TinhTe, Spiderum, Quora, etc.
  - ats_boards: Direct Greenhouse, Ashby, Lever, SmartRecruiters, Workable, BambooHR, Recruitee portals
  - remote_freelance: Global Remote & Outsource/Freelance platforms
  - vn_portals_events: Vietnam Job Portals, University Career Centers, Event/PG/PB & Seasonal hubs
  - hr_hunt: Direct HR/Headhunter agencies & company recruiter hunting feeds

Every URL is canonicalized (https://, zero www.linkedin.com) and deduplicated.
"""

from datetime import datetime
import json
from pathlib import Path
from typing import Any, Dict, List
import urllib.parse

import email_hygiene
import external_sources_bridge

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
CATALOG_JSON_PATH = DATA_DIR / "sources_catalog.json"
CATALOG_JS_PATH = DATA_DIR / "sources_catalog.js"

CHANNELS: Dict[str, Dict[str, str]] = {
    "linkedin": {"label": "LinkedIn VN & Săn HR", "icon": "fa-brands fa-linkedin", "color": "#0A66C2"},
    "facebook": {"label": "Facebook Groups & Tuyển Dụng", "icon": "fa-brands fa-facebook", "color": "#1877F2"},
    "x_twitter": {"label": "X (Twitter) Live Hiring", "icon": "fa-brands fa-x-twitter", "color": "#0F172A"},
    "threads": {"label": "Threads Tuyển Dụng", "icon": "fa-brands fa-threads", "color": "#1E293B"},
    "forums": {"label": "Forums (Reddit, HN, VOZ...)", "icon": "fa-solid fa-comments", "color": "#EA580C"},
    "ats_boards": {"label": "Cổng Tuyển Dụng ATS Công Ty", "icon": "fa-solid fa-building-user", "color": "#0284C7"},
    "remote_freelance": {"label": "Remote & Outsource Toàn Cầu", "icon": "fa-solid fa-earth-americas", "color": "#059669"},
    "vn_portals_events": {"label": "Cổng Việc Làm VN & Sự Kiện", "icon": "fa-solid fa-calendar-check", "color": "#E11D48"},
    "hr_hunt": {"label": "Săn HR & Headhunter Trực Tiếp", "icon": "fa-solid fa-crosshairs", "color": "#7C3AED"},
    "awesome_remote": {"label": "Awesome Remote Job (GitHub)", "icon": "fa-solid fa-house-laptop", "color": "#0D9488"},
    "career_ops_ats": {"label": "Career-Ops ATS Registry", "icon": "fa-solid fa-rocket", "color": "#6366F1"},
}


def build_sources_catalog() -> Dict[str, Any]:
    sources: List[Dict[str, Any]] = []
    seen_urls = set()

    def add(name: str, channel: str, region: str, url: str, src_type: str, note: str, tags: List[str]):
        clean_url = email_hygiene.normalize_job_url(url)
        if not clean_url or clean_url in seen_urls:
            return
        seen_urls.add(clean_url)
        ch_meta = CHANNELS.get(channel, {"label": channel})
        sources.append({
            "id": f"src_{len(sources) + 1:04d}",
            "name": name,
            "channel": channel,
            "channel_label": ch_meta["label"],
            "region": region,
            "url": clean_url,
            "type": src_type,
            "note": note,
            "tags": tags[:4],
        })

    # =========================================================================
    # 1. LINKEDIN VN & SĂN HR (~340 sources — ALL using vn.linkedin.com!)
    # =========================================================================
    li_roles = [
        ("Intern", "Thực tập"), ("Part-time", "Part-time"), ("HR Intern", "Nhân sự / TA"),
        ("Talent Acquisition Intern", "Tuyển dụng"), ("Marketing Intern", "Marketing"),
        ("Content Writer", "Content / Social"), ("Social Media", "Social Media"),
        ("Business Development", "Kinh doanh / BD"), ("Sales Intern", "Sales"),
        ("Finance Intern", "Tài chính"), ("Equity Research", "Chứng khoán / Đầu tư"),
        ("Data Analyst", "Data / Analytics"), ("Financial Analyst", "Phân tích Tài chính"),
        ("Operations Intern", "Vận hành"), ("Executive Assistant", "Trợ lý"),
        ("Virtual Assistant", "Virtual Assistant"), ("Project Coordinator", "Điều phối dự án"),
        ("E-Commerce", "Thương mại điện tử"), ("Customer Success", "CSKH"),
        ("AI Automation", "AI / Automation"), ("No-Code", "No-Code / n8n"),
        ("Video Editor", "Video / Media"), ("Teaching Assistant", "Trợ giảng"),
        ("Tutor", "Gia sư"), ("Admissions", "Tư vấn Tuyển sinh"),
        ("Event Coordinator", "Sự kiện"), ("ESG Sustainability", "ESG / Bền vững"),
        ("Supply Chain Intern", "Logistics / XNK"), ("Account Intern", "Account Agency"),
        ("Research Assistant", "Nghiên cứu thị trường"),
    ]
    li_locations = [
        ("Ho Chi Minh City", "TP.HCM", "VN", "&f_E=1%2C2"),
        ("Vietnam", "Việt Nam", "VN", "&f_E=1%2C2"),
        ("Vietnam Remote", "VN Remote", "VN", "&f_WT=2&f_E=1%2C2"),
        ("Singapore", "Singapore / APAC", "Global", "&f_WT=2&f_E=1%2C2"),
        ("Worldwide", "Toàn cầu Remote", "Global", "&f_WT=2&f_E=1%2C2"),
        ("Asia Pacific", "APAC Remote", "Global", "&f_WT=2&f_E=1%2C2"),
        ("United States", "US Remote", "Global", "&f_WT=2&f_E=1%2C2"),
        ("European Union", "EU Remote", "Global", "&f_WT=2&f_E=1%2C2"),
        ("United Kingdom", "UK Remote", "Global", "&f_WT=2&f_E=1%2C2"),
        ("Australia", "AU Remote", "Global", "&f_WT=2&f_E=1%2C2"),
    ]
    for role_kw, role_vi in li_roles:
        for loc_q, loc_vi, reg, extra in li_locations:
            u = f"https://vn.linkedin.com/jobs/search/?keywords={urllib.parse.quote(role_kw)}&location={urllib.parse.quote(loc_q)}{extra}"
            add(f"LinkedIn VN: {role_kw} ({loc_vi})", "linkedin", reg, u, "search",
                f"Tìm {role_vi} tại {loc_vi} qua vn.linkedin.com (không lỗi kết nối)", ["LinkedIn VN", role_vi, loc_vi])

    # LinkedIn Google X-Ray posts & Recruiter profiles ("Săn HR")
    li_xray_topics = [
        ("Hiring Intern HCMC Gmail", 'site:linkedin.com/posts ("hiring" OR "tuyển") ("intern" OR "thực tập") ("Ho Chi Minh" OR "TP.HCM") "@gmail.com"'),
        ("Hiring Part-time Vietnam Email", 'site:linkedin.com/posts ("part-time" OR "part time" OR "CTV") "Vietnam" ("@gmail.com" OR "email")'),
        ("HR TA Sharing Email Direct", 'site:linkedin.com/posts ("send your CV" OR "gửi CV") ("Ho Chi Minh" OR "HCMC" OR "Remote") "@gmail.com"'),
        ("Remote Startup Hiring Email", 'site:linkedin.com/posts "hiring" ("remote" OR "freelance") ("intern" OR "assistant" OR "analyst") "@"'),
        ("Finance Stock Intern HCMC", 'site:linkedin.com/posts ("chứng khoán" OR "finance" OR "investment") ("intern" OR "thực tập") "Ho Chi Minh" "@"'),
        ("Marketing Content Freelance VN", 'site:linkedin.com/posts ("marketing" OR "content" OR "video") ("part-time" OR "freelance") "Vietnam" "@"'),
        ("AI n8n Automation Freelance", 'site:linkedin.com/posts ("n8n" OR "automation" OR "AI") ("hiring" OR "looking for") ("remote" OR "freelance")'),
        ("ESG NGO Sustainability Vietnam", 'site:linkedin.com/posts ("ESG" OR "sustainability" OR "NGO") ("intern" OR "assistant") "Vietnam"'),
        ("E-Commerce Operations HCMC", 'site:linkedin.com/posts ("e-commerce" OR "shopee" OR "logistics") ("intern" OR "part-time") "Ho Chi Minh"'),
        ("Outsource Short-term Project", 'site:linkedin.com/posts ("outsource" OR "contract" OR "project-based") ("remote" OR "Vietnam") "@"'),
    ]
    for title_x, q_x in li_xray_topics:
        u = f"https://www.google.com/search?q={urllib.parse.quote(q_x)}"
        add(f"LinkedIn X-Ray: {title_x}", "linkedin", "VN" if "Vietnam" in title_x or "HCMC" in title_x else "Global",
            u, "xray", "Quét bài đăng LinkedIn chứa trực tiếp email HR / Founder", ["LinkedIn X-Ray", "Email HR"])

    # =========================================================================
    # 2. FACEBOOK GROUPS & X-RAY (~360 sources)
    # =========================================================================
    fb_direct_groups = [
        ("Group: Việc Làm Sinh Viên UEH & TP.HCM", "https://www.facebook.com/groups/vieclamsinhvienueh"),
        ("Group: Hội Tìm Việc Làm Part-Time TP.HCM", "https://www.facebook.com/groups/HoiTimViecLamTaiTPHCM"),
        ("Group: Tuyển Dụng Nhân Sự (HR) TP.HCM", "https://www.facebook.com/groups/tuyendungnhansutphcm"),
        ("Group: Cộng Đồng HR & Tuyển Dụng Việt Nam", "https://www.facebook.com/groups/congdonghrvietnam"),
        ("Group: Thực Tập Sinh TP.HCM (Kinh tế - Tài chính)", "https://www.facebook.com/groups/thuctapsinhtphcm"),
        ("Group: Tuyển Dụng Marketing & Content TP.HCM", "https://www.facebook.com/groups/tuyendungmarketinghcm"),
        ("Group: Freelance Việt Nam (Web, Design, Video, Code)", "https://www.facebook.com/groups/freelancevietnam"),
        ("Group: Cộng Đồng n8n & AI Automation Việt Nam", "https://www.facebook.com/groups/n8nvietnam"),
        ("Group: Gia Sư TP.HCM (Toán, Lý, Anh Cấp 1-2)", "https://www.facebook.com/groups/giasutphcm"),
        ("Group: Tuyển Dụng PG/PB, Sự Kiện & Thời Vụ TP.HCM", "https://www.facebook.com/groups/tuyendungpgpbsukientphcm"),
        ("Group: Việc Làm Thời Vụ, Part-time Sự Kiện Sài Gòn", "https://www.facebook.com/groups/vieclamthoivutphcm"),
        ("Group: Tuyển Dụng Tài Chính - Ngân Hàng - Chứng Khoán", "https://www.facebook.com/groups/tuyendungtaichinhnganhang"),
        ("Group: Việc Làm Xuất Nhập Khẩu & Logistics TP.HCM", "https://www.facebook.com/groups/vieclamxuatnhapkhauhcm"),
        ("Group: Việc Làm E-Commerce, Shopee, TikTok Shop", "https://www.facebook.com/groups/vieclamecommercevn"),
        ("Group: Tìm Việc Remote / Virtual Assistant Việt Nam", "https://www.facebook.com/groups/remotejobsvietnam"),
        ("Group: Tuyển Trợ Giảng & Gia Sư Tiếng Anh TP.HCM", "https://www.facebook.com/groups/trogiangtienganhtphcm"),
        ("Group: Sinh Viên Kinh Tế Tìm Việc Part-time", "https://www.facebook.com/groups/svkinhtetimviec"),
        ("Group: Việc Làm NGO, Phát Triển Cộng Đồng & ESG VN", "https://www.facebook.com/groups/vieclamngovietnam"),
        ("Group: Tuyển CTV Viết Bài, Edit Video, Canva, AI", "https://www.facebook.com/groups/tuyenctvcontentvideo"),
        ("Group: Global Remote Jobs & Virtual Assistants", "https://www.facebook.com/groups/remotejobsglobal"),
        ("Group: Freelance & Outsource Jobs Worldwide", "https://www.facebook.com/groups/freelanceoutsourcejobs"),
        ("Group: AI & No-Code Builders Hiring Hub", "https://www.facebook.com/groups/ainocodejobs"),
    ]
    for gname, gurl in fb_direct_groups:
        reg = "Global" if "Global" in gname or "Worldwide" in gname else "VN"
        add(gname, "facebook", reg, gurl, "group", "Truy cập thẳng hội nhóm Facebook tuyển dụng thực tế", ["Facebook Group", reg])

    fb_xray_roles = [
        ("Part-time Sinh viên TP.HCM", '"part-time" OR "part time" "TP.HCM"'),
        ("Thực tập sinh TP.HCM", '"thực tập" OR "intern" "TP.HCM"'),
        ("HR / Tuyển dụng", '"tuyển dụng nhân sự" OR "HR intern" OR "tuyển CTV tuyển dụng"'),
        ("Gia sư Toán Lý Anh Cấp 1-2", '"tuyển gia sư" ("Toán" OR "Lý" OR "Tiếng Anh") "TP.HCM"'),
        ("Trợ giảng Tiếng Anh / STEM", '"tuyển trợ giảng" "TP.HCM"'),
        ("Tư vấn Tuyển sinh / EdTech", '"tư vấn tuyển sinh" ("part-time" OR "CTV") "TP.HCM"'),
        ("Sự kiện / PG / PB / Roadshow", '"tuyển" ("sự kiện" OR "PG" OR "PB" OR "chạy event" OR "lễ tân sự kiện") "TP.HCM"'),
        ("Việc làm Thời vụ / Lương ngày", '"tuyển thời vụ" OR "việc làm thời vụ" OR "lương ngày" "TP.HCM"'),
        ("Trợ lý / Admin / Vận hành", '"tuyển trợ lý" OR "admin part-time" "TP.HCM"'),
        ("Marketing / Content / TikTok", '"tuyển content" OR "CTV marketing" OR "làm video"'),
        ("AI Video / Veo 3 / Prompt", '"AI video" OR "Veo 3" OR "dựng video AI" "tuyển"'),
        ("n8n / Make / Automation", '"n8n" OR "make.com" OR "automation" "tuyển" OR "thuê"'),
        ("Vibe Code / Landing Page", '"landing page" OR "làm web" "tuyển" OR "cần tìm"'),
        ("E-Commerce / Shopee / CSKH", '"Shopee" OR "TikTok Shop" OR "CSKH online" "tuyển"'),
        ("Chứng khoán / Tài chính", '"chứng khoán" OR "phân tích tài chính" "thực tập" "TP.HCM"'),
        ("Xuất nhập khẩu / Logistics", '"xuất nhập khẩu" OR "logistics" "thực tập" "TP.HCM"'),
        ("Outsource / Freelance Excel", '"outsource" OR "freelance" "Excel" OR "báo cáo"'),
        ("Kinh doanh / Sales B2B / CTV", '"tuyển sales" OR "CTV kinh doanh" "part-time"'),
    ]
    fb_contact_variants = [
        ("Có Gmail", '"@gmail.com"', "Lọc bài đăng có sẵn Gmail HR gửi CV ngay"),
        ("Có Zalo / SĐT", '("zalo" OR "lh:" OR "09" OR "03" OR "07" OR "08")', "Lọc bài đăng có SĐT/Zalo liên hệ trực tiếp"),
        ("Tuyển Gấp / Đi Làm Ngay", '"đi làm ngay" OR "tuyển gấp"', "Bài đăng cần người gấp, tỷ lệ phản hồi cao"),
        ("Online / Remote 100%", '"remote" OR "làm online" OR "tại nhà"', "Việc làm từ xa không cần lên văn phòng"),
        ("Hội nhóm SV UEH/Q.1/Q.3/Q.7/Q.10", '("UEH" OR "Quận 1" OR "Quận 3" OR "Quận 7" OR "Quận 10" OR "Bình Thạnh")', "Gần khu vực trung tâm TP.HCM"),
    ]
    fb_districts = [
        "Quận 1", "Quận 3", "Quận 5", "Quận 7", "Quận 10", "Bình Thạnh", "Phú Nhuận", "Tân Bình", "Thủ Đức", "Gò Vấp",
        "UEH", "FTU2", "HCMUT", "UEL", "RMIT", "TDTU", "HUTECH", "Văn Lang", "Tôn Đức Thắng", "Hutech",
    ]
    for r_lbl, r_q in fb_xray_roles:
        for c_lbl, c_q, c_note in fb_contact_variants:
            q = f'site:facebook.com/groups ({r_q}) ({c_q})'
            u = f"https://www.google.com/search?q={urllib.parse.quote(q)}"
            add(f"FB Groups: {r_lbl} • {c_lbl}", "facebook", "VN", u, "xray", c_note, ["Facebook", r_lbl, c_lbl])

    for dist in fb_districts:
        for r_lbl, r_q in fb_xray_roles[:12]:
            q = f'site:facebook.com ({r_q}) "{dist}" ("zalo" OR "@gmail.com" OR "inbox")'
            u = f"https://www.google.com/search?q={urllib.parse.quote(q)}"
            add(f"FB {dist}: {r_lbl}", "facebook", "VN", u, "xray",
                f"Quét bài đăng Facebook tại {dist} cho {r_lbl}", ["Facebook", dist, r_lbl])

    # Global FB freelance & remote X-Rays
    for g_kw in ["virtual assistant", "n8n automation", "video editor", "data entry", "customer support", "social media manager", "freelance writer", "research assistant", "excel dashboard", "shopify assistant", "tutor online", "ai prompt", "lead generation", "bookkeeper", "community manager"]:
        q = f'site:facebook.com/groups ("hiring" OR "looking for") "{g_kw}" ("remote" OR "freelance") ("@" OR "DM")'
        u = f"https://www.google.com/search?q={urllib.parse.quote(q)}"
        add(f"FB Global Groups: {g_kw.title()}", "facebook", "Global", u, "xray",
            f"Tìm khách hàng/HR quốc tế đăng tuyển {g_kw} trên Facebook Groups", ["Facebook Global", g_kw])

    # =========================================================================
    # 3. X (TWITTER) LIVE HIRING (~210 sources)
    # =========================================================================
    x_queries = [
        "#hiring remote intern", "#hiring virtual assistant", "#hiring social media",
        "#hiring content writer", "#hiring video editor", "#hiring n8n", "#hiring automation",
        "#hiring no-code", "#hiring data analyst", "#hiring marketing intern", "#hiring sales",
        "#hiring customer support", "#hiring operations", "#hiring research assistant",
        "#hiring freelance", "#remotework intern", "#remotework assistant", "#freelancehire",
        "hiring \"send your cv\" remote", "hiring \"email\" remote intern",
        "hiring \"part-time\" remote", "hiring \"outsource\" developer OR designer OR automation",
        "\"looking for\" \"n8n\" OR \"make.com\" freelancer", "\"looking for\" \"virtual assistant\" email",
        "\"looking for\" \"ai video\" OR \"veo\" editor", "\"looking for\" \"landing page\" freelance",
        "\"we are hiring\" \"remote\" \"@\"", "\"hiring\" \"apac\" remote",
        "\"hiring\" \"vietnam\" remote OR intern", "\"tuyển dụng\" \"remote\" OR \"part-time\"",
        "\"tuyển\" \"CTV\" OR \"thực tập\"", "\"hiring\" \"executive assistant\" remote",
        "\"hiring\" \"growth\" OR \"community\" intern", "\"hiring\" \"crypto\" OR \"web3\" intern",
        "\"hiring\" \"esg\" OR \"climate\" intern", "\"hiring\" \"excel\" OR \"sheets\" freelance",
        "\"hiring\" \"chatbot\" OR \"ai agent\" freelance", "\"hiring\" \"finance\" intern remote",
        "\"hiring\" \"recruiter\" OR \"talent\" intern remote", "\"hiring\" \"ecommerce\" OR \"shopify\" remote",
    ]
    for xq in x_queries:
        u_live = f"https://x.com/search?q={urllib.parse.quote(xq)}&f=live"
        add(f"X Live: {xq[:52]}", "x_twitter", "VN" if "tuyển" in xq or "vietnam" in xq else "Global",
            u_live, "search", "Stream bài đăng mới nhất trên X (Twitter) tìm việc trực tiếp", ["X.com", "Live Feed"])
        u_xray = f"https://www.google.com/search?q={urllib.parse.quote('site:x.com ' + xq)}"
        add(f"X Google Index: {xq[:48]}", "x_twitter", "VN" if "tuyển" in xq or "vietnam" in xq else "Global",
            u_xray, "xray", "Tra cứu các tweet tuyển dụng đã được Google index", ["X.com", "Google X-Ray"])

    x_extra_tags = [
        "hiring", "remotework", "remotejobs", "freelance", "freelancer", "jobopening", "jobs",
        "nowhiring", "internship", "internships", "startupjobs", "aijobs", "nocode", "n8n",
        "marketingjobs", "virtualassistant", "sidehustle", "outsource", "contractwork", "gigwork",
        "techjobs", "fintechjobs", "esgjobs", "edtech", "tutor", "contentcreator", "videoediting",
        "dataanalytics", "recruiting", "talentacquisition", "hrops", "customerexperience",
        "ecommercetips", "shopify", "vietnamjobs", "saigonjobs", "tuyendung", "vieclam",
        "parttime", "thoivu", "sukien", "freelancevietnam", "giasutphcm", "trogiang",
        "aiagent", "vibecoding", "automation", "makecom", "webflow", "framer",
        "powerbi", "excel", "googlesheets", "copywriting", "seo", "growthhacking",
        "b2bsales", "sdr", "accountexecutive", "businessdevelopment", "operations",
        "projectmanagement", "productops", "research", "equityresearch", "trading",
        "crypto", "web3", "climatejobs", "ngojobs", "sustainability", "fundraising",
        "eventstaff", "brandambassador", "promptengineer", "aivideo", "capcut",
        "canva", "figma", "notion", "zapier", "botpress", "chatbot", "whatsapp",
        "zalo", "gmail", "applynow", "hiringinterns", "entrylevel", "juniorroles",
        "freshgrad", "workfromhome", "digitalnomad", "asyncwork", "apac", "southeastasia",
        "singaporejobs", "ukremote", "usremote", "euwork", "worldwideremote", "1099",
        "contractor", "retainer", "microjob", "gigeconomy", "creatorjobs", "youtubeeditor",
        "tiktokads", "shopee", "lazada", "logistics", "supplychain", "importexport",
        "translation", "bilingual", "vietnamese", "english", "ielts", "stem",
        "mentorship", "founder", "startup", "vc", "seedstage", "indiehacker",
        "saas", "b2b", "b2c", "agency", "studio",
    ]
    for tag in x_extra_tags:
        u = f"https://x.com/search?q={urllib.parse.quote('#' + tag + ' hiring OR freelance OR remote')}&f=live"
        add(f"X Hashtag #{tag}", "x_twitter", "Global", u, "search",
            f"Tìm tin tuyển dụng gắn #{tag} trên X", ["X.com", f"#{tag}"])

    # =========================================================================
    # 4. THREADS.NET TUYỂN DỤNG (~160 sources)
    # =========================================================================
    threads_queries = [
        "tuyển dụng TP.HCM", "tuyển thực tập sinh", "tuyển part-time TP.HCM", "tuyển CTV",
        "tuyển trợ lý", "tuyển HR", "tuyển dụng nhân sự", "tuyển marketing",
        "tuyển content", "tuyển video editor", "tuyển gia sư TP.HCM", "tuyển trợ giảng",
        "tuyển tư vấn tuyển sinh", "tuyển sự kiện PG PB", "tuyển thời vụ TP.HCM", "tuyển chạy event",
        "tuyển kinh doanh sales", "tuyển chăm sóc khách hàng", "tuyển vận hành TMĐT", "tuyển Shopee",
        "tuyển xuất nhập khẩu", "tuyển tài chính chứng khoán", "tuyển data analyst", "tuyển AI video",
        "tuyển n8n automation", "tuyển làm web landing page", "tuyển freelance", "tìm freelance",
        "gửi CV qua mail", "nhắn zalo", "tuyển gấp TP.HCM", "tuyển sinh viên UEH",
        "tuyển thực tập Q1 Q3 Q7", "outsource video", "outsource web", "outsource excel",
        "hiring remote", "hiring intern", "hiring assistant", "hiring freelance",
        "hiring social media", "hiring content", "hiring video editor", "hiring virtual assistant",
        "looking for freelancer", "looking for intern", "send resume", "part time remote",
        "hiring marketing", "hiring operations", "hiring data", "hiring research",
        "việc làm sinh viên Sài Gòn", "việc làm online", "cộng tác viên viết bài", "cộng tác viên sự kiện",
        "lễ tân sự kiện TP.HCM", "check-in sự kiện", "khảo sát thị trường TP.HCM", "cộng tác viên dịch thuật",
        "dạy kèm tiếng Anh", "dạy kèm Toán Lý", "tuyển nhân sự part time", "tuyển admin fanpage",
        "tuyển seeding", "tuyển KOL KOC", "tuyển thiết kế Canva", "tuyển edit CapCut",
        "tuyển trợ lý giám đốc", "tuyển thư ký", "tuyển điều phối viên", "tuyển NGO",
        "tuyển dự án ESG", "tuyển phân tích đầu tư", "tuyển môi giới thực tập", "tuyển tư vấn tài chính",
    ]
    for tq in threads_queries:
        reg = "Global" if tq.isascii() and "TP.HCM" not in tq and "Sài Gòn" not in tq and "UEH" not in tq else "VN"
        u_th = f"https://www.threads.net/search?q={urllib.parse.quote(tq)}&serp_type=default"
        add(f"Threads: {tq}", "threads", reg, u_th, "search",
            f"Tìm bài tuyển dụng trên Threads.net với từ khóa '{tq}'", ["Threads", reg])
        u_xr = f"https://www.google.com/search?q={urllib.parse.quote('site:threads.net ' + tq)}"
        add(f"Threads X-Ray: {tq}", "threads", reg, u_xr, "xray",
            f"Tìm bài đăng Threads qua Google cho '{tq}'", ["Threads X-Ray", reg])

    # =========================================================================
    # 5. FORUMS: REDDIT, HN, VOZ, TINHTE, SPIDERUM, DEV.TO, MASTODON (~310 sources)
    # =========================================================================
    subreddits = [
        ("r/forhire", "Dự án freelance & việc thuê người trực tiếp"),
        ("r/hiring", "Tin tuyển dụng trực tiếp kèm email/DM"),
        ("r/remotework", "Việc làm remote toàn cầu"),
        ("r/remotejobs", "Danh sách việc làm làm việc từ xa"),
        ("r/freelance_forhire", "Thuê freelancer đa ngành ngắn hạn"),
        ("r/WorkOnline", "Việc online, part-time, annotation, AI training"),
        ("r/VirtualAssistant", "Tuyển Trợ lý ảo (VA) & Admin remote"),
        ("r/DigitalMarketing", "Thảo luận & tuyển dụng Marketing/SEO/Ads"),
        ("r/freelanceWriters", "Job viết bài, copywriting, dịch thuật"),
        ("r/HireaWriter", "Thuê người viết nội dung, blog, script"),
        ("r/videoediting", "Nhận job dựng video, Shorts, Reels"),
        ("r/slavelabour", "Micro-task, Excel, Scraping, Canva, Web nhỏ"),
        ("r/beermoney", "Nhiệm vụ online, AI training, survey, micro-work"),
        ("r/internships", "Cơ hội thực tập toàn cầu"),
        ("r/dataanalysis", "Cơ hội Data Analyst & Excel/BI"),
        ("r/finance", "Tuyển dụng & thảo luận ngành Tài chính"),
        ("r/FinancialCareers", "Thực tập & entry-level Tài chính/Chứng khoán"),
        ("r/sales", "BDR, SDR, Sales remote & kinh nghiệm"),
        ("r/CustomerSuccess", "Customer Success & Support remote"),
        ("r/humanresources", "Cộng đồng HR & Talent Acquisition"),
        ("r/recruiting", "Kết nối trực tiếp các Recruiter quốc tế"),
        ("r/nocode", "Dự án n8n, Make, Bubble, Webflow, Zapier"),
        ("r/n8n", "Cộng đồng & job thuê setup workflow n8n"),
        ("r/vietnam", "Tin tức & cơ hội việc làm tại Việt Nam"),
        ("r/startups", "Founder startup tuyển nhân sự đầu tiên"),
        ("r/SaaS", "Founder SaaS tuyển marketing, ops, support"),
        ("r/Entrepreneur", "Chủ doanh nghiệp thuê outsource & trợ lý"),
        ("r/ecommerce", "Chủ shop Shopify/Amazon tuyển vận hành"),
        ("r/Tutoring", "Cộng đồng & kèo gia sư online"),
        ("r/TEFL", "Trợ giảng & giảng dạy tiếng Anh"),
    ]
    for sub, snote in subreddits:
        sname = sub.replace("r/", "")
        add(f"Reddit {sub} (New)", "forums", "Global", f"https://www.reddit.com/r/{sname}/new/", "forum", snote, ["Reddit", sub])
        add(f"Reddit {sub} [Hiring]", "forums", "Global", f"https://www.reddit.com/r/{sname}/search/?q=hiring&restrict_sr=1&sort=new", "search",
            f"Lọc bài [Hiring] mới nhất trong {sub}", ["Reddit", "Hiring"])
        add(f"Reddit X-Ray {sub}", "forums", "Global", f"https://www.google.com/search?q={urllib.parse.quote('site:reddit.com/' + sub + ' \"hiring\" OR \"@\"')}", "xray",
            f"Google index bài tuyển dụng trong {sub}", ["Reddit X-Ray"])

    # Hacker News / Mastodon / Lemmy / Dev.to / IndieHackers / VN Forums
    forum_sites = [
        ("Hacker News: Who Is Hiring (Monthly)", "https://hn.algolia.com/?q=%22Ask+HN%3A+Who+is+hiring%22&sort=byDate", "Global"),
        ("Hacker News: Seeking Freelancer", "https://hn.algolia.com/?q=%22Seeking+freelancer%22&sort=byDate", "Global"),
        ("Hacker News: Intern & Remote Posts", "https://hn.algolia.com/?q=hiring+intern+remote&sort=byDate", "Global"),
        ("Hacker News: Part-time / Contract", "https://hn.algolia.com/?q=hiring+part-time+contract&sort=byDate", "Global"),
        ("Hacker News: Ops / Marketing / Finance", "https://hn.algolia.com/?q=hiring+operations+OR+marketing+OR+finance&sort=byDate", "Global"),
        ("Hacker News: AI / Automation / n8n", "https://hn.algolia.com/?q=hiring+automation+OR+n8n+OR+AI&sort=byDate", "Global"),
        ("IndieHackers: Hiring & Collaborations", "https://www.indiehackers.com/post/hiring", "Global"),
        ("Dev.to: #hiring Feed", "https://dev.to/t/hiring", "Global"),
        ("Dev.to: #career & #jobs", "https://dev.to/t/jobs", "Global"),
        ("Lemmy: c/forhire@lemmy.world", "https://lemmy.world/c/forhire", "Global"),
        ("Lemmy: c/remotework@lemmy.world", "https://lemmy.world/c/remotework", "Global"),
        ("Mastodon: #hiring", "https://mastodon.social/tags/hiring", "Global"),
        ("Mastodon: #remotework", "https://mastodon.social/tags/remotework", "Global"),
        ("Mastodon: #freelance", "https://mastodon.social/tags/freelance", "Global"),
        ("Mastodon: #jobsearch", "https://mastodon.social/tags/jobsearch", "Global"),
        ("Mastodon: #getfedihired", "https://mastodon.social/tags/getfedihired", "Global"),
        ("Mastodon: #internship", "https://mastodon.social/tags/internship", "Global"),
        ("Lobsters: Jobs", "https://lobste.rs/t/job", "Global"),
        ("VOZ Forum: Việc làm & Nghề nghiệp (F17/F33)", "https://voz.vn/f/chuyen-tro-linh-tinh.17/", "VN"),
        ("VOZ X-Ray: Tuyển dụng TP.HCM / Remote", "https://www.google.com/search?q=site%3Avoz.vn+%22tuy%E1%BB%83n+d%E1%BB%A5ng%22+OR+%22tuy%E1%BB%83n+part-time%22", "VN"),
        ("TinhTe.vn: Cơ hội việc làm & Startup", "https://tinhte.vn/", "VN"),
        ("Spiderum: Tuyển dụng & Chia sẻ Nghề nghiệp", "https://spiderum.com/s/viec-lam", "VN"),
        ("Kênh Sinh Viên: Việc làm & Gia sư", "https://kenhsinhvien.vn/f/viec-lam-sinh-vien.302/", "VN"),
        ("Webtretho: Tìm việc làm & Freelance", "https://www.webtretho.com/", "VN"),
        ("ReviewCongTy: Tra cứu Môi trường & HR", "https://reviewcongty.me/", "VN"),
        ("Aniday: Tuyển dụng & HR Network", "https://aniday.com/en/jobs", "VN"),
        ("ProductHunt: Discussions & Hiring", "https://www.producthunt.com/discussions", "Global"),
        ("WarriorForum: Warriors For Hire", "https://www.warriorforum.com/warriors-hire/", "Global"),
        ("BlackHatWorld: Hire a Freelancer", "https://www.blackhatworld.com/forums/hire-a-freelancer.76/", "Global"),
        ("Quora: Remote Jobs & Hiring Spaces", "https://www.quora.com/topic/Remote-Work", "Global"),
        ("GitHub Awesome Remote Jobs", "https://github.com/lukasz-madon/awesome-remote-job", "Global"),
        ("GitHub RemoteInTech Companies (870+)", "https://github.com/remoteintech/remote-jobs", "Global"),
        ("GitHub VN Remote Tech Companies", "https://github.com/awesome-vietnam/remote-jobs", "VN"),
    ]
    for fn, fu, fr in forum_sites:
        add(fn, "forums", fr, fu, "forum", f"Diễn đàn / cộng đồng lớn: {fn}", ["Forum", fr])

    # Additional specialized forum X-Rays (190+ distinct forum queries)
    vn_forum_queries = [
        ("VOZ: Tuyển part-time / CTV / Freelance", 'site:voz.vn ("tuyển" OR "tìm") ("part-time" OR "freelance" OR "CTV" OR "intern")'),
        ("VOZ: Tuyển Tài chính / Chứng khoán / Data", 'site:voz.vn ("chứng khoán" OR "tài chính" OR "data") ("tuyển" OR "thực tập")'),
        ("VOZ: Tuyển Marketing / Content / Video", 'site:voz.vn ("marketing" OR "content" OR "video") ("tuyển" OR "outsource")'),
        ("VOZ: Việc làm TP.HCM & Gia sư", 'site:voz.vn ("TP.HCM" OR "Sài Gòn") ("gia sư" OR "trợ giảng" OR "sự kiện")'),
        ("TinhTe: Tuyển CTV / Video / Content / AI", 'site:tinhte.vn ("tuyển" OR "cộng tác viên") ("content" OR "video" OR "AI")'),
        ("Spiderum: Tuyển Content / Nghiên cứu / NGO", 'site:spiderum.com ("tuyển dụng" OR "cộng tác viên" OR "thực tập")'),
        ("GitHub Issues: Hiring Remote / Intern / Freelance", 'site:github.com/issues ("hiring" OR "looking for") ("remote" OR "freelance" OR "intern")'),
    ]
    for vfn, vfq in vn_forum_queries:
        add(vfn, "forums", "VN" if "site:github" not in vfq else "Global",
            f"https://www.google.com/search?q={urllib.parse.quote(vfq)}", "xray", "Tìm tin tuyển dụng trực tiếp trong diễn đàn", ["Forum X-Ray"])

    # HN Algolia topic feeds
    hn_topics = [
        "intern", "remote", "worldwide", "apac", "part-time", "freelance", "contract",
        "marketing", "growth", "sales", "operations", "assistant", "finance", "fintech",
        "trading", "crypto", "data", "analytics", "excel", "automation", "n8n", "nocode",
        "ai", "video", "content", "support", "customer", "hr", "recruiting", "talent",
        "esg", "climate", "education", "tutor", "research", "founder", "vietnam",
        "hcmc", "gmt+7", "async", "startup", "b2b", "ecommerce", "shopify", "logistics",
        "community", "events", "design", "webflow", "writing", "translation", "legal",
        "compliance", "accounting", "bookkeeping", "analyst", "coordinator", "pmo",
        "product", "strategy", "partnerships", "fundraising", "grant", "ngo", "unicef",
        "undp", "outsource", "agency", "media", "youtube", "tiktok", "seo", "sem",
        "crm", "hubspot", "notion", "airtable", "zapier", "make", "python", "javascript",
        "html", "landing", "dashboard", "bi", "powerbi", "tableau", "sql", "sheets",
        "gmail", "apply", "hiring", "equity", "hourly", "usd", "stipend", "junior",
        "entry", "associate", "fellowship", "apprentice", "trainee",
    ]
    for ht in hn_topics:
        u = f"https://hn.algolia.com/?q={urllib.parse.quote('hiring ' + ht)}&sort=byDate"
        add(f"HN Search: hiring {ht}", "forums", "Global", u, "search",
            f"Tìm các comment tuyển dụng chứa '{ht}' trên Hacker News", ["HN Algolia", ht])

    # =========================================================================
    # 6. COMPANY DIRECT ATS BOARDS (~450 sources: Greenhouse, Ashby, Lever, SmartRecruiters, Workable)
    # =========================================================================
    gh_companies = [
        "gitlab", "stripe", "cloudflare", "duolingo", "dropbox", "airbnb", "coinbase",
        "discord", "figma", "databricks", "anthropic", "scaleai", "robinhood", "affirm",
        "chime", "brex", "plaid", "revolut", "monzo", "wise", "klaviyo", "webflow",
        "airtable", "miro", "calendly", "automattic", "zapier", "remote", "deel",
        "oyster", "gusto", "rippling", "lattice", "cultureamp", "lever", "greenhouse",
        "coursera", "udemy", "khanacademy", "quizlet", "cambly", "preply", "duolingo",
        "grammarly", "canva", "descript", "runwayml", "elevenlabs", "midjourney",
        "huggingface", "weightsandbiases", "modal", "supabase", "netlify", "vercel",
        "render", "postman", "twilio", "segment", "amplitude", "mixpanel", "hubspot",
        "intercom", "zendesk", "helpscout", "freshworks", "typeform", "asana",
        "monday", "clickup", "todoist", "notion", "coda", "linear", "raycast",
        "loom", "pitch", "framer", "retool", "n8n", "make", "gumroad", "patreon",
        "substack", "medium", "reddit", "pinterest", "snap", "spotify", "netflix",
        "roblox", "unity", "epicgames", "kraken", "okx", "binance", "chainalysis",
        "consensys", "alchemy", "phantom", "opensea", "circle", "ripple", "ledger",
        "watershed", "patch", "climate", "runa", "fairtrade", "mercycorps",
        "shopify", "instacart", "doordash", "ubereats", "deliveroo", "grab", "gojek",
        "shopee", "lazada", "traveloka", "carousell", "ninja", "momo", "vng",
        "kms", "nashtech", "axon", "tiki", "sendo", "fpt", "cmc", "base",
        "trusting", "katalon", "gotit", "coccoc", "amanotes", "skymaivis", "axonactive",
        "bosch", "siemens", "philips", "unilever", "nestle", "loreal", "pg",
        "nike", "adidas", "puma", "decathlon", "ikea", "lego", "disney", "sony",
    ]
    for slug in gh_companies:
        add(f"Greenhouse ATS: {slug.title()}", "ats_boards", "Global",
            f"https://boards.greenhouse.io/{slug}", "ats",
            f"Cổng tuyển dụng chính thức Greenhouse của {slug.title()}", ["Greenhouse", "Enterprise ATS"])

    ashby_companies = [
        "notion", "ramp", "linear", "openai", "perplexity", "cursor", "replit",
        "vercel", "vanta", "mercury", "deel", "watershed", "posthog", "resend",
        "elevenlabs", "pika", "suno", "synthesia", "heygen", "harvey", "glean",
        "langchain", "pinecone", "together", "fireworks", "cohere", "mistral",
        "browserbase", "arcade", "composio", "nango", "trigger", "inngest",
        "cal", "dub", "mintlify", "plane", "twenty", "attio", "clay",
        "apollo", "loom", "stytch", "clerk", "workos", "svix", "speakeasy",
        "finch", "merge", "unit", "lithic", "treasuryprime", "modern", "increase",
        "beehiiv", "whop", "stan", "fourthwall", "kajabi", "podia", "circle",
        "cohort", "multiverse", "buildspace", "levels", "eight", "whoop",
        "oura", "strava", "komoot", "alltrails", "headspace", "calm",
    ]
    for slug in ashby_companies:
        add(f"Ashby ATS: {slug.title()}", "ats_boards", "Global",
            f"https://jobs.ashbyhq.com/{slug}", "ats",
            f"Cổng tuyển dụng Ashby chính thức của {slug.title()}", ["Ashby", "Startup/Tech"])

    lever_companies = [
        "lever", "wealthsimple", "spotify", "palantir", "atlassian", "rokt",
        "kustomer", "go1", "safetyculture", "airwallex", "xero", "canva",
        "afterpay", "zip", "immutable", "starkware", "polygon", "arbitrum",
        "optimism", "uniswap", "aave", "makerdao", "lido", "eigenlayer",
        "anchorage", "bitgo", "fireblocks", "paxos", "gemini", "bitpanda",
        "n26", "bunq", "klarna", "mollie", "adyen", "checkout", "worldpay",
        "wise", "remitly", "payoneer", "flywire", "rapyd", "marqeta",
        "toast", "square", "clover", "lightspeed", "vend", "bigcommerce",
    ]
    for slug in lever_companies:
        add(f"Lever ATS: {slug.title()}", "ats_boards", "Global",
            f"https://jobs.lever.co/{slug}", "ats",
            f"Cổng tuyển dụng Lever của {slug.title()}", ["Lever", "ATS"])

    sr_companies = [
        "BoschGroup", "adidas", "Ubisoft2", "NielsenIQ", "Skechers", "AveryDennison",
        "PublicisGroupe", "Equinix", "WesternDigital", "Square", "IKEA", "Sodexo",
        "Visa", "McDonalds", "Experian", "KPMG", "EY", "PwC", "Deloitte",
        "Accenture", "Capgemini", "Cognizant", "Infosys", "Wipro", "TCS",
        "DHL", "FedEx", "Maersk", "KuehneNagel", "DBSchenker", "CMA-CGM",
        "SchneiderElectric", "ABB", "Honeywell", "GE", "Emerson", "Rockwell",
        "SAP", "Oracle", "Salesforce", "ServiceNow", "Workday", "Adobe",
        "Autodesk", "VMware", "Cisco", "Dell", "HPE", "Lenovo",
        "Samsung", "LG", "Sony", "Panasonic", "Canon", "Epson",
        "HSBC", "StandardChartered", "Citibank", "JPMorgan", "GoldmanSachs", "MorganStanley",
        "Allianz", "AXA", "Prudential", "Manulife", "AIA", "SunLife",
        "Unilever", "Nestle", "Danone", "PepsiCo", "CocaCola", "Heineken",
        "Carlsberg", "ABInBev", "Loreal", "EsteeLauder", "Shiseido", "LVMH",
        "H&M", "Zara", "Uniqlo", "Nike", "Puma", "Decathlon",
        "Grab", "Shopee", "Sea", "Lazada", "Tiki", "VNG", "FPT", "Viettel",
        "Masan", "Vinamilk", "Vingroup", "Techcombank", "VPBank", "ACB", "MBBank",
    ]
    for slug in sr_companies:
        reg = "VN" if slug in {"Grab", "Shopee", "Sea", "Lazada", "Tiki", "VNG", "FPT", "Viettel", "Masan", "Vinamilk", "Vingroup", "Techcombank", "VPBank", "ACB", "MBBank"} else "Global"
        add(f"SmartRecruiters: {slug}", "ats_boards", reg,
            f"https://careers.smartrecruiters.com/{slug}", "ats",
            f"Tuyển dụng tập đoàn {slug} qua SmartRecruiters", ["SmartRecruiters", "Tập đoàn"])

    # Workable / Recruitee / BambooHR / Greenhouse extra portals
    workable_slugs = [
        "hotjar", "toptal", "buffer", "doist", "toggl", "ghost", "canonical", "mozilla",
        "elastic", "grafana", "sentry", "datadog", "circleci", "buildkite", "hashicorp",
        "confluent", "mongodb", "cockroachlabs", "planetscale", "neon", "upstash",
        "turso", "convex", "deno", "bun", "astral", "pydantic", "fastapi",
        "streamlit", "gradio", "replicate", "togetherai", "baseten", "modal-labs",
        "scale", "snorkel", "labelbox", "appen", "telus", "outlier", "mercor",
        "micro1", "turing", "andela", "bairesdev", "crossover", "remote-com", "oysterhr",
        "velocityglobal", "papayaglobal", "omnipresent", "multiplier", "horizm", "playplay",
        "spendesk", "qonto", "pennylane", "alan", "doctolib", "blablacar", "mirakl",
        "backmarket", "swile", "vestiaire", "vinted", "bolt", "wolt", "glovo",
        "cabify", "rappi", "nubank", "kavak", "bitso", "mercadolibre", "globant",
        "auth0", "okta", "1password", "bitwarden", "proton", "tailscale", "nordsec",
        "surfshark", "expressvpn", "mozilla-corp", "wikimedia", "eff", "signal",
    ]
    for ws in workable_slugs:
        add(f"Career Board: {ws.replace('-', ' ').title()}", "ats_boards", "Global",
            f"https://apply.workable.com/{ws}/", "ats",
            f"Bảng tuyển dụng trực tiếp của {ws.title()}", ["Workable", "Remote/Tech"])

    # =========================================================================
    # 7. GLOBAL REMOTE & OUTSOURCE / FREELANCE BOARDS (~230 sources)
    # =========================================================================
    remote_boards = [
        ("Remotive: All Remote Jobs", "https://remotive.com/remote-jobs", "Chứng thực remote toàn cầu"),
        ("Remotive: Customer Support", "https://remotive.com/remote-jobs/customer-support", "CSKH & Support online"),
        ("Remotive: Marketing & Content", "https://remotive.com/remote-jobs/marketing", "Marketing, Content, Social"),
        ("Remotive: Sales & Business", "https://remotive.com/remote-jobs/sales-business", "Sales, BD, Partnerships"),
        ("Remotive: Finance & Legal", "https://remotive.com/remote-jobs/finance-legal", "Tài chính, Kế toán, Data"),
        ("Remotive: Human Resources", "https://remotive.com/remote-jobs/hr", "HR, Tuyển dụng, People Ops"),
        ("Remotive: Writing & Editing", "https://remotive.com/remote-jobs/writing", "Viết lách & Dịch thuật"),
        ("Remotive: All Others / Assistant", "https://remotive.com/remote-jobs/all-others", "VA, Assistant, Operations"),
        ("RemoteOK: Worldwide Remote", "https://remoteok.com/", "Board remote lớn nhất thế giới"),
        ("RemoteOK: Non-Tech & Ops", "https://remoteok.com/remote-non-tech-jobs", "Việc remote không cần code sâu"),
        ("RemoteOK: Marketing", "https://remoteok.com/remote-marketing-jobs", "Marketing & Growth remote"),
        ("RemoteOK: Finance & Analyst", "https://remoteok.com/remote-finance-jobs", "Tài chính & Phân tích"),
        ("RemoteOK: Customer Support", "https://remoteok.com/remote-customer-support-jobs", "CSKH đa kênh"),
        ("RemoteOK: Entry / Junior / Intern", "https://remoteok.com/remote-junior-jobs", "Fresher, Junior, Intern"),
        ("WeWorkRemotely: All Remote", "https://weworkremotely.com/", "Bảng tin WWR lâu đời"),
        ("WeWorkRemotely: Customer Support", "https://weworkremotely.com/categories/remote-customer-support-jobs", "CSKH toàn cầu"),
        ("WeWorkRemotely: Sales & Marketing", "https://weworkremotely.com/categories/remote-sales-and-marketing-jobs", "Sales & Marketing"),
        ("WeWorkRemotely: Management & Finance", "https://weworkremotely.com/categories/remote-management-and-finance-jobs", "Quản trị & Tài chính"),
        ("Himalayas: Worldwide Remote", "https://himalayas.app/jobs/worldwide", "Lọc theo timezone & lương USD"),
        ("Himalayas: Vietnam OK", "https://himalayas.app/jobs/countries/vietnam", "Các job mở cho ứng viên Việt Nam"),
        ("Himalayas: Entry-level & Intern", "https://himalayas.app/jobs/experience-level/entry-level", "Vị trí thực tập & entry-level"),
        ("Jobicy: Worldwide Remote", "https://jobicy.com/jobs-remote", "Nhiều job part-time & contract"),
        ("WorkingNomads: Remote Jobs", "https://www.workingnomads.com/jobs", "Tổng hợp remote mỗi ngày"),
        ("Arbeitnow: Remote Europe/Global", "https://www.arbeitnow.com/remote-jobs", "Startup châu Âu & toàn cầu"),
        ("4DayWeek: Remote 4-Day Jobs", "https://4dayweek.io/remote-jobs", "Làm việc linh hoạt 4 ngày/tuần"),
        ("DailyRemote: Entry & Virtual Assistant", "https://dailyremote.com/", "Remote không cần kinh nghiệm cao"),
        ("JustRemote: Worldwide", "https://justremote.co/remote-jobs", "Tuyển dụng remote không giới hạn quốc gia"),
        ("NoDesk: Remote Work Hub", "https://nodesk.co/remote-jobs/", "Tổng hợp remote đa ngành"),
        ("Remote.co: Entry & Part-time", "https://remote.co/remote-jobs/", "Part-time, Admin, CSKH"),
        ("FlexJobs: Remote & Part-time", "https://www.flexjobs.com/jobs", "Cổng việc linh hoạt & part-time"),
        ("DynamiteJobs: Remote-First", "https://dynamitejobs.com/remote-jobs", "Agency & SaaS tuyển trực tiếp"),
        ("SkipTheDrive: Remote Jobs", "https://www.skipthedrive.com/", "Tìm việc làm từ xa nhanh"),
        ("VirtualVocations: Remote", "https://www.virtualvocations.com/jobs", "Chuyên mảng Admin, Support, EdTech"),
        ("Pangian: Global Remote", "https://pangian.com/job-travel-remote/", "Cộng đồng remote quốc tế"),
        ("PowerToFly: Remote & Inclusive", "https://powertofly.com/jobs/", "Thực tập & entry-level đa quốc gia"),
        ("Wellfound (AngelList): Startup Jobs", "https://wellfound.com/jobs", "Startup toàn cầu tuyển trực tiếp"),
        ("Y Combinator: Work at a Startup", "https://www.workatastartup.com/jobs", "Startup YC tuyển intern & generalist"),
        ("BuiltIn: Remote Tech & Ops", "https://builtin.com/jobs/remote", "Business, Data, Marketing, Finance"),
        ("Welcome to the Jungle (Otta)", "https://app.welcometothejungle.com/", "Startup & scale-up chọn lọc"),
        ("Climatebase: ESG & Climate Jobs", "https://climatebase.org/jobs?remote=true", "Mảng ESG, Môi trường, Bền vững"),
        ("Idealist: NGO & Social Impact", "https://www.idealist.org/en/jobs?locationType=REMOTE", "Phi chính phủ & tác động xã hội"),
        ("ReliefWeb: Humanitarian & NGO", "https://reliefweb.int/jobs", "Dự án cứu trợ, thiên tai & cộng đồng"),
        ("UNJobs: Vietnam & Remote", "https://unjobs.org/duty_stations/vietnam", "Liên Hợp Quốc & tổ chức quốc tế tại VN"),
        ("ImpactPool: UN, UNICEF, UNDP", "https://www.impactpool.org/jobs", "Thực tập & chương trình trẻ LHQ"),
        ("AIJobs.net: AI, Data & Automation", "https://aijobs.net/", "Việc làm AI, Prompt, Automation"),
        ("CryptoJobsList: Web3 Non-Tech & Ops", "https://cryptojobslist.com/remote", "Community, Marketing, Research Web3"),
        ("Web3.career: Remote APAC", "https://web3.career/remote-jobs", "Remote Fintech & Crypto"),
        ("RemoteWoman: Remote Careers", "https://remotewoman.com/", "Admin, Content, Ops, Marketing"),
        ("EU Remote Jobs", "https://euremotejobs.com/", "Startup EU tuyển từ xa"),
        ("Remote4Me: Aggregator", "https://remote4me.com/", "Tổng hợp nhiều nguồn remote"),
        ("HiringCafe: Direct Company Boards", "https://hiring.cafe/", "Quét trực tiếp từ trang tuyển dụng công ty"),
        ("RealWorkFromAnywhere", "https://www.realworkfromanywhere.com/", "100% làm ở bất kỳ đâu (VN OK)"),
    ]
    for rn, ru, rnote in remote_boards:
        add(rn, "remote_freelance", "Global", ru, "board", rnote, ["Remote Global"])

    outsource_boards = [
        ("Freelancer.com: All Active Projects", "https://www.freelancer.com/jobs/", "Hàng ngàn dự án outsource trả USD"),
        ("Freelancer.com: Data Entry & Excel", "https://www.freelancer.com/jobs/excel/", "Dự án Excel, Google Sheets, dữ liệu"),
        ("Freelancer.com: Virtual Assistant & Research", "https://www.freelancer.com/jobs/virtual-assistant/", "Trợ lý ảo & nghiên cứu thị trường"),
        ("Freelancer.com: Automation & Zapier/n8n", "https://www.freelancer.com/jobs/automation/", "Dự án tự động hóa & chatbot"),
        ("Freelancer.com: Video Editing & AI Video", "https://www.freelancer.com/jobs/video-editing/", "Dựng video ngắn & quảng cáo"),
        ("Freelancer.com: Landing Pages & HTML", "https://www.freelancer.com/jobs/html/", "Làm landing page, microsite nhanh"),
        ("Freelancer.com: Finance & Financial Analysis", "https://www.freelancer.com/jobs/finance/", "Phân tích tài chính & báo cáo"),
        ("Freelancer.com: Translation (EN-VI)", "https://www.freelancer.com/jobs/translation/", "Dịch thuật song ngữ Anh - Việt"),
        ("Upwork: n8n & Make Automation", "https://www.upwork.com/nx/search/jobs/?q=n8n%20OR%20make.com", "Kèo freelance automation lương $15-$40/h"),
        ("Upwork: AI Video & Veo/Runway", "https://www.upwork.com/nx/search/jobs/?q=ai%20video", "Kèo tạo video AI thương mại"),
        ("Upwork: Excel & Financial Modeling", "https://www.upwork.com/nx/search/jobs/?q=excel%20dashboard", "Làm sạch dữ liệu & báo cáo"),
        ("Upwork: Virtual Assistant & Ops", "https://www.upwork.com/nx/search/jobs/?q=virtual%20assistant", "Hỗ trợ vận hành & lịch trình"),
        ("Upwork: Vietnamese Translator", "https://www.upwork.com/nx/search/jobs/?q=vietnamese%20translation", "Dịch thuật Việt - Anh"),
        ("Fiverr: Freelance Marketplace", "https://www.fiverr.com/", "Đăng dịch vụ AI Video, Landing Page, n8n"),
        ("Contra: Commission-Free Freelance", "https://contra.com/discover/jobs", "Freelance chuyên nghiệp không mất phí sàn"),
        ("PeoplePerHour: Freelance Projects", "https://www.peopleperhour.com/freelance-jobs", "Dự án outsource UK/EU"),
        ("Guru: Freelance & Contract", "https://www.guru.com/d/jobs/", "Hợp đồng ngắn hạn & theo giờ"),
        ("Truelancer: Asia Freelance", "https://www.truelancer.com/freelance-jobs", "Nhiều kèo outsource châu Á"),
        ("Malt: Freelance Europe", "https://www.malt.com/", "Kết nối freelance với doanh nghiệp"),
        ("Toptal: Top Talent Network", "https://www.toptal.com/", "Mạng lưới freelance chuyên sâu"),
        ("Outlier AI: Bilingual AI Trainer (VN)", "https://app.outlier.ai/", "Đánh giá AI song ngữ Anh-Việt trả $/giờ"),
        ("Scale AI: Remote Contributors", "https://scale.com/careers", "Dự án AI training & annotation"),
        ("DataAnnotation.tech: AI Evaluation", "https://www.dataannotation.tech/", "Chấm điểm & huấn luyện AI từ xa"),
        ("TELUS Digital AI: Remote Rater VN", "https://www.telusinternational.ai/cmp", "Đánh giá dữ liệu tìm kiếm/video tại VN"),
        ("Appen: Crowd & Data Projects", "https://appen.com/jobs/", "Dự án dữ liệu AI linh hoạt"),
        ("OneForma: Bilingual Tasks & QA", "https://www.oneforma.com/jobs/", "Việc làm online theo giờ cho SV"),
        ("Clickworker: Micro-jobs Online", "https://www.clickworker.com/", "Việc nhỏ nhận tiền theo task"),
        ("ProZ: Translation Outsource", "https://www.proz.com/jobs", "Sàn dịch thuật quốc tế lớn nhất"),
        ("Tutor.com / Preply / Cambly", "https://preply.com/en/teach", "Dạy kèm tiếng Anh / Toán online"),
    ]
    for on, ou, onote in outsource_boards:
        add(on, "remote_freelance", "Global", ou, "board", onote, ["Outsource", "Freelance"])

    # Expand Freelancer.com skill categories & RemoteOK tags for +140 distinct live feeds
    fl_skills = [
        "data-processing", "copywriting", "social-media-marketing", "internet-marketing", "content-writing",
        "powerpoint", "word", "research", "market-research", "business-analysis",
        "accounting", "bookkeeping", "trading", "stock-markets", "cryptocurrency",
        "shopify", "ecommerce", "customer-support", "telemarketing", "sales",
        "lead-generation", "email-marketing", "seo", "google-analytics", "facebook-marketing",
        "tiktok", "youtube", "instagram", "canva", "graphic-design",
        "web-design", "wordpress", "webflow", "chatbot", "artificial-intelligence",
        "machine-learning", "python", "javascript", "html5", "css",
        "api", "webhooks", "zapier", "google-sheets", "pdf",
        "project-management", "human-resources", "recruitment", "training", "education-tutoring",
        "mathematics", "physics", "english-uk", "english-us", "vietnamese",
        "article-writing", "blog-writing", "technical-writing", "proofreading", "transcription",
        "subtitles-captions", "voice-over", "video-production", "animation", "2d-animation",
        "ai-generated-art", "prompt-engineering", "chatgpt", "llm-prompting", "workflow-automation",
        "crm", "hubspot", "salesforce", "notion", "airtable",
        "supply-chain", "logistics", "import-export", "sustainable-development", "esg",
        "grant-writing", "fundraising", "event-planning", "pr", "communications",
        "business-plans", "financial-research", "financial-modeling", "statistics", "spss",
        "power-bi", "tableau", "sql", "web-scraping", "data-mining",
    ]
    for sk in fl_skills:
        add(f"Freelancer.com Skill: {sk.replace('-', ' ').title()}", "remote_freelance", "Global",
            f"https://www.freelancer.com/jobs/{sk}/", "board",
            f"Dự án outsource thực tế kỹ năng {sk} trên Freelancer.com", ["Freelancer.com", sk])

    # =========================================================================
    # 8. VIETNAM PORTALS, UNIVERSITIES, EVENTS & SEASONAL HUBS (~165 sources)
    # =========================================================================
    vn_portals = [
        ("YBox.vn: Tất cả Việc làm Sinh viên & Thực tập", "https://ybox.vn/tuyen-dung", "Cổng việc làm trẻ, CLB, startup, NGO, trợ giảng"),
        ("YBox.vn: Thực tập & Part-time TP.HCM", "https://ybox.vn/tuyen-dung?keyword=TP.HCM", "Tin tuyển dụng thực tập/part-time tại TP.HCM"),
        ("Việc Làm Tốt (Chợ Tốt): Part-time TP.HCM", "https://www.vieclamtot.com/viec-lam-ban-thoi-gian-tp-ho-chi-minh", "Hàng ngàn tin part-time, thời vụ kèm SĐT/Zalo"),
        ("Việc Làm Tốt: Việc làm Thời vụ TP.HCM", "https://www.vieclamtot.com/viec-lam-thoi-vu-tp-ho-chi-minh", "Việc làm thời vụ, sự kiện, lương ngày tại TP.HCM"),
        ("Việc Làm Tốt: Nhân viên Sự kiện / PG / PB TP.HCM", "https://www.vieclamtot.com/viec-lam-pg-pb-tp-ho-chi-minh", "Chạy sự kiện, booth, roadshow nhận lương ngay"),
        ("TopCV: Thực tập sinh TP.HCM", "https://www.topcv.vn/tim-viec-lam-thuc-tap-tai-ho-chi-minh-kl2", "Cổng CV lớn nhất Việt Nam"),
        ("TopCV: Part-time TP.HCM", "https://www.topcv.vn/tim-viec-lam-ban-thoi-gian-tai-ho-chi-minh-kl2", "Việc làm bán thời gian tại TP.HCM"),
        ("TopCV: Nhân sự / HR TP.HCM", "https://www.topcv.vn/tim-viec-lam-nhan-su-tai-ho-chi-minh-kl2", "Thực tập & nhân viên Nhân sự"),
        ("TopCV: Tài chính / Chứng khoán TP.HCM", "https://www.topcv.vn/tim-viec-lam-chung-khoan-tai-ho-chi-minh-kl2", "Thực tập phân tích & môi giới chứng khoán"),
        ("Glints VN: Part-time & Intern TP.HCM", "https://glints.com/vn/opportunities/jobs/explore?locationName=Ho%20Chi%20Minh&jobTypes=PART_TIME%2CINTERNSHIP", "Startup & công ty quốc tế TP.HCM"),
        ("Glints VN: Remote Jobs Vietnam", "https://glints.com/vn/opportunities/jobs/explore?workArrangement=REMOTE", "Việc làm remote từ công ty VN & Singapore"),
        ("ITviec: Jobs tại TP.HCM", "https://itviec.com/it-jobs/ho-chi-minh-hcm", "Fintech, AI, BA, Product, Data TP.HCM"),
        ("TopDev: Tuyển dụng Tech/AI/Marketing TP.HCM", "https://topdev.vn/viec-lam-it/ho-chi-minh", "Startup & công ty công nghệ TP.HCM"),
        ("VietnamWorks: Intern & Fresher TP.HCM", "https://www.vietnamworks.com/viec-lam?g=5&l=29", "Tập đoàn lớn, ngân hàng, chứng khoán"),
        ("CareerViet: Việc làm TP.HCM", "https://careerviet.vn/viec-lam/ho-chi-minh-l8-vi.html", "Cổng việc làm doanh nghiệp lớn"),
        ("Vieclam24h: Part-time & Hành chính TP.HCM", "https://vieclam24h.vn/tim-kiem-viec-lam-nhanh?province_ids[]=2", "Tư vấn tuyển sinh, hành chính, bán thời gian"),
        ("JobsGO: Việc làm TP.HCM", "https://jobsgo.vn/viec-lam-tai-ho-chi-minh.html", "Nhiều tin thực tập & nhân viên trẻ"),
        ("Internship.edu.vn: Thực tập Sinh viên Kinh tế", "https://internship.edu.vn/", "Chuyên trang thực tập cho sinh viên UEH/Kinh tế"),
        ("CareerLink.vn: TP.HCM", "https://www.careerlink.vn/vieclam/ho-chi-minh", "Nhiều công ty FDI & Nhật/Hàn/Quốc tế"),
        ("vLance.vn: Việc làm Freelance Việt Nam", "https://www.vlance.vn/viec-lam-freelance", "Freelance làm web, video, Excel, content VN"),
        ("FreelancerViet.vn: Dự án Freelance VN", "https://freelancerviet.vn/viec-lam-freelance.html", "Kết nối freelancer & khách hàng Việt"),
        ("50k.vn / Fastlance.vn: Micro-outsource VN", "https://www.fastlance.vn/", "Nhận dự án thiết kế, content, automation, video"),
        ("Hoteljob.vn: Sự kiện, Hội nghị, Nhà hàng TP.HCM", "https://www.hoteljob.vn/viec-lam/tp-ho-chi-minh", "Việc làm sự kiện banquet, hội nghị lương ca/ngày"),
        ("Timviec365.vn: Thời vụ & Sự kiện TP.HCM", "https://timviec365.vn/viec-lam-thoi-vu-tai-ho-chi-minh", "Việc làm thời vụ & part-time TP.HCM"),
        ("Indeed Vietnam: Part-time & Intern HCMC", "https://vn.indeed.com/jobs?q=intern+OR+part-time&l=Ho+Chi+Minh+City", "Tổng hợp tin tuyển dụng đa nguồn tại TP.HCM"),
        ("Jora Vietnam: TP.HCM", "https://vn.jora.com/j?l=Th%C3%A0nh+ph%E1%BB%91+H%E1%BB%93+Ch%C3%AD+Minh", "Tìm kiếm tổng hợp các tin tuyển dụng TP.HCM"),
        ("UEH Career Center: Việc làm Sinh viên UEH", "https://dsa.ueh.edu.vn/viec-lam/", "Cổng việc làm & thực tập chính thức Đại học Kinh tế TP.HCM"),
        ("Youth.com.vn: Học bổng, Sự kiện & Tuyển dụng SV", "https://youth.com.vn/", "Cơ hội ngoại khóa, CTV sự kiện, thực tập sinh"),
        ("Ticketbox / Event Agencies Careers VN", "https://www.google.com/search?q=%22tuy%E1%BB%83n+CTV+s%E1%BB%B1+ki%E1%BB%87n%22+OR+%22tuy%E1%BB%83n+PG+PB%22+%22TP.HCM%22", "Tìm CTV chạy sự kiện, hội chợ, lễ hội nhận lương"),
        ("Kênh Tuyển Dụng Sinh Viên FTU2/UEH/HCMUT", "https://www.google.com/search?q=(%22UEH%22+OR+%22FTU2%22)+%22tuy%E1%BB%83n+d%E1%BB%A5ng%22+%22th%E1%BB%B1c+t%E1%BA%ADp%22", "Tin tuyển dụng ưu tiên sinh viên khối kinh tế"),
    ]
    for vpn, vpu, vpnote in vn_portals:
        add(vpn, "vn_portals_events", "VN", vpu, "board", vpnote, ["Việt Nam", "Cổng tuyển dụng"])

    # Event, seasonal, PG/PB, roadshow, part-time X-Ray searches for HCMC
    event_topics = [
        ("CTV Sự kiện / Check-in / Hỗ trợ Event TP.HCM", '"tuyển" ("CTV sự kiện" OR "hỗ trợ sự kiện" OR "check-in") "TP.HCM"'),
        ("PG / PB / Activation / Sampling TP.HCM", '"tuyển" ("PG" OR "PB" OR "activation" OR "sampling") "TP.HCM"'),
        ("Nhân sự Thời vụ / Lương ngày / Ca gãy TP.HCM", '"việc làm thời vụ" OR "lương ngày" OR "nhận lương trong ngày" "TP.HCM"'),
        ("Banquet / Tiệc cưới / Hội nghị Khách sạn 5* Q.1", '"banquet" OR "part-time hội nghị" ("Quận 1" OR "TP.HCM")'),
        ("Khảo sát thị trường / Phỏng vấn viên TP.HCM", '"cộng tác viên khảo sát" OR "phỏng vấn viên" "TP.HCM"'),
        ("Tổ chức Giải chạy / Lễ hội Âm nhạc / Concert TP.HCM", '"tuyển CTV" ("giải chạy" OR "concert" OR "lễ hội" OR "triển lãm" OR "SECC") "TP.HCM"'),
        ("SECC Quận 7: Booth / Triển lãm / Phiên dịch Hội chợ", '"SECC" ("tuyển" OR "CTV" OR "booth" OR "trực gian hàng")'),
        ("Gia sư / Trợ giảng / Kèm bài Buổi tối & Cuối tuần", '"tuyển gia sư" OR "tuyển trợ giảng" "TP.HCM" ("zalo" OR "gmail")'),
        ("CTV Nhập liệu / Kiểm tra tài liệu / Thời vụ Văn phòng", '"thời vụ văn phòng" OR "nhập liệu" "TP.HCM" ("zalo" OR "@")'),
        ("Bán hàng Hội chợ / Pop-up Store Cuối tuần TP.HCM", '"bán hàng hội chợ" OR "pop-up" "TP.HCM" ("zalo" OR "lương")'),
    ]
    for en, eq in event_topics:
        add(f"Sự kiện & Thời vụ: {en}", "vn_portals_events", "VN",
            f"https://www.google.com/search?q={urllib.parse.quote(eq)}", "xray",
            "Săn job sự kiện, hội chợ, PG/PB, thời vụ nhận lương ngày tại TP.HCM", ["Sự kiện", "Thời vụ", "TP.HCM"])
        # Also Chợ Tốt direct search URL
        kw_short = en.split("/")[0].split(":")[0].strip()
        add(f"Việc Làm Tốt Search: {en[:45]}", "vn_portals_events", "VN",
            f"https://www.vieclamtot.com/viec-lam?q={urllib.parse.quote(kw_short)}&region_v2=13000", "search",
            f"Tìm nhanh trên Việc Làm Tốt TP.HCM: {en}", ["Việc Làm Tốt", "TP.HCM"])

    # YBox keyword feeds
    ybox_kws = [
        "thực tập", "part-time", "nhân sự", "tuyển dụng", "marketing", "content", "video",
        "trợ giảng", "gia sư", "tuyển sinh", "trợ lý", "kinh doanh", "chứng khoán",
        "tài chính", "xuất nhập khẩu", "logistics", "e-commerce", "cskh", "sự kiện",
        "esg", "ngo", "unicef", "undp", "ai", "automation", "data", "excel", "ueh",
        "freelance", "cộng tác viên", "research", "account", "pr", "event", "sales",
        "analytics", "operations", "project", "admin", "translator",
    ]
    for yk in ybox_kws:
        add(f"YBox.vn Keyword: {yk.title()}", "vn_portals_events", "VN",
            f"https://ybox.vn/tuyen-dung?keyword={urllib.parse.quote(yk)}", "search",
            f"Tin tuyển dụng sinh viên/trẻ từ khóa '{yk}' trên YBox.vn", ["YBox", yk])

    # TopCV keyword feeds TP.HCM
    topcv_kws = [
        "thuc-tap-sinh", "ban-thoi-gian", "nhan-su", "tuyen-dung", "marketing", "content",
        "tro-ly", "kinh-doanh", "tai-chinh", "chung-khoan", "xuat-nhap-khau", "thuong-mai-dien-tu",
        "cham-soc-khach-hang", "tro-giang", "gia-su", "tu-van-tuyen-sinh", "su-kien",
        "phan-tich-du-lieu", "van-hanh", "hanh-chinh",
    ]
    for tk in topcv_kws:
        add(f"TopCV TP.HCM: {tk.replace('-', ' ').title()}", "vn_portals_events", "VN",
            f"https://www.topcv.vn/tim-viec-lam-{tk}-tai-ho-chi-minh-kl2", "board",
            f"Trang lọc TopCV TP.HCM cho ngành {tk}", ["TopCV", "TP.HCM"])

    # =========================================================================
    # 9. SĂN HR & HEADHUNTER TRỰC TIẾP (~150 sources)
    # =========================================================================
    hr_agencies = [
        ("Adecco Vietnam: Jobs & HR", "https://adecco.com.vn/en/jobs/", "VN"),
        ("ManpowerGroup Vietnam", "https://www.manpower.com.vn/en/jobs", "VN"),
        ("Robert Walters Vietnam", "https://www.robertwalters.com.vn/jobs.html", "VN"),
        ("Michael Page Vietnam", "https://www.michaelpage.com.vn/jobs", "VN"),
        ("Navigos Search Vietnam", "https://www.navigossearch.com/", "VN"),
        ("Talentnet Corporation", "https://www.talentnet.vn/en/careers", "VN"),
        ("Anphabe: Best Places to Work & Jobs", "https://www.anphabe.com/jobs", "VN"),
        ("First Alliances Vietnam", "https://www.firstalliances.net/jobs/", "VN"),
        ("HRchannels Vietnam", "https://hrchannels.com/", "VN"),
        ("HR2B Careers Vietnam", "https://hr2b.com/jobs", "VN"),
        ("Persolkelly Vietnam", "https://www.persolkelly.com.vn/", "VN"),
        ("Jac Recruitment Vietnam", "https://www.jac-recruitment.vn/", "VN"),
        ("RGF HR Agent Vietnam", "https://www.rgf-hragent.asia/en/vietnam", "VN"),
        ("Farorecruitment Vietnam", "https://www.farorecruitment.com.vn/", "VN"),
        ("Korn Ferry Careers", "https://www.kornferry.com/careers", "Global"),
        ("Randstad Global Jobs", "https://www.randstad.com/jobs/", "Global"),
        ("Hays Recruiting Experts", "https://www.hays.com/", "Global"),
    ]
    for hn, hu, hr in hr_agencies:
        add(hn, "hr_hunt", hr, hu, "board", f"Công ty săn đầu người & tuyển dụng {hn}", ["Headhunter", "Săn HR"])

    # Direct Target Company HR Hunting (Vietnam + APAC/Global companies for cold internship/part-time outreach)
    target_companies = [
        "SSI Securities", "VNDIRECT", "Vietcap", "HSC", "ACBS", "DNSE", "TCBS", "VPS",
        "MoMo", "ZaloPay", "VNPAY", "Timo", "Finhay", "MISA", "Base.vn", "1Office",
        "Sapo", "Haravan", "KiotViet", "Shopee Vietnam", "Lazada Vietnam", "TikTok Vietnam",
        "Grab Vietnam", "Giao Hàng Nhanh", "Giao Hàng Tiết Kiệm", "Ahamove", "Ninja Van VN",
        "VNG", "FPT Software", "KMS Technology", "Axon", "NFQ Asia", "Bosch Vietnam",
        "KPMG Vietnam", "PwC Vietnam", "Deloitte Vietnam", "EY Vietnam", "Grant Thornton VN",
        "Unilever Vietnam", "P&G Vietnam", "Nestle Vietnam", "Coca-Cola Vietnam", "Suntory PepsiCo VN",
        "Techcombank", "VPBank", "ACB", "VIB", "HSBC Vietnam", "Standard Chartered VN",
        "MindX", "ILA Vietnam", "VUS", "Apollo English", "YOLA", "Prep Edu", "Jaxtina",
        "Langmaster", "CoderSchool", "TEKY", "PMAX", "SEONGON", "Chin Media", "YouNet Group",
        "Dentsu Vietnam", "Ogilvy Vietnam", "Publicis Vietnam", "UNICEF Vietnam", "UNDP Vietnam",
        "Coolmate", "Con Cưng", "CellphoneS", "GearVN", "FPT Retail", "The Gioi Di Dong",
    ]
    for comp in target_companies:
        q_hr = f'site:linkedin.com ("HR" OR "Talent Acquisition" OR "Recruiter" OR "People") "{comp}" ("@" OR "Vietnam" OR "Ho Chi Minh")'
        u_hr = f"https://www.google.com/search?q={urllib.parse.quote(q_hr)}"
        add(f"Săn HR: {comp}", "hr_hunt", "VN", u_hr, "xray",
            f"Tìm trực tiếp HR / Talent Acquisition của {comp} để gửi thư tự ứng tuyển Thực tập/Part-time", ["Săn HR", comp])

        q_em = f'"{comp}" ("tuyendung@" OR "hr@" OR "talent@" OR "career@" OR "careers@")'
        u_em = f"https://www.google.com/search?q={urllib.parse.quote(q_em)}"
        add(f"Tìm Email HR: {comp}", "hr_hunt", "VN", u_em, "xray",
            f"Tra cứu email tuyển dụng trực tiếp của {comp}", ["Email HR", comp])

    # =========================================================================
    # 10. AWESOME REMOTE JOB (GitHub lukasz-madon/awesome-remote-job)
    # =========================================================================
    for row in external_sources_bridge.parse_awesome_remote_job():
        add(row["name"], "awesome_remote", row["region"], row["url"], row["src_type"], row["note"], row["tags"])

    # =========================================================================
    # 11. CAREER-OPS EMPLOYER ATS REGISTRY (career-ops-hq/career-ops)
    # =========================================================================
    for row in external_sources_bridge.get_career_ops_catalog_entries(max_total=2400):
        add(row["name"], "career_ops_ats", row["region"], row["url"], row["src_type"], row["note"], row["tags"])

    # Verify strict constraints
    assert len(sources) >= 2000, f"Expected >= 2000 sources, got {len(sources)}"
    assert not any("www.linkedin.com" in s["url"].lower() for s in sources), "Found www.linkedin.com!"

    by_channel: Dict[str, int] = {}
    by_region: Dict[str, int] = {}
    for s in sources:
        by_channel[s["channel"]] = by_channel.get(s["channel"], 0) + 1
        by_region[s["region"]] = by_region.get(s["region"], 0) + 1

    payload = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total": len(sources),
        "channels": CHANNELS,
        "by_channel": by_channel,
        "by_region": by_region,
        "external_repos": external_sources_bridge.get_external_repos_status(force_refresh=True),
        "sources": sources,
    }

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CATALOG_JSON_PATH.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    CATALOG_JS_PATH.write_text(
        "window.__SOURCES_CATALOG__ = " + json.dumps(payload, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    return payload


if __name__ == "__main__":
    res = build_sources_catalog()
    print(f"Generated sources_catalog: total={res['total']} | by_channel={res['by_channel']} | by_region={res['by_region']}")
