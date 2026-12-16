#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Modular Zalo Bulk Sender for Nguyen Tran Tien Phuc.

Chosen Architecture: Local Zalo PC Desktop Bridge + Human-Paced UI Automation +
Pluggable Webhook Bot (zero unofficial cookie/IMEI bots, strict no-resend guard).

Supported modes:
  - dry_run            : Validate phones, Part-time filter, no-resend, daily cap, render text.
  - desktop_paste_only : Copy message to Windows clipboard + open https://zalo.me/<phone>
                         + focus Zalo PC + Ctrl+V paste (user reviews & presses Enter).
  - desktop_auto       : Same as above + automatic Enter + randomized 25-45s human pacing
                         + daily safety cap (max 40/day).
  - webhook_custom     : POST rendered payload {phone, message, company, title, ...} to a
                         user-configured Official OA / Webhook endpoint.
"""

from datetime import datetime
import json
import os
from pathlib import Path
import random
import re
import subprocess
import threading
import time
from typing import Any, Dict, List, Optional, Set, Tuple
import urllib.error
import urllib.parse
import urllib.request

import email_hygiene
import vn_platforms_crawler

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
ZALO_SENT_HISTORY_FILE = DATA_DIR / "zalo_sent_history.json"

DEFAULT_CV_VI_LINK = "https://tonykosuy.github.io/semi-auto-job-hub/assets/CV_Phuc_Nguyen_VI.pdf"
DEFAULT_PORTFOLIO_LINK = "https://tonykosuy.github.io/portfolio/"

DEFAULT_ZALO_TEMPLATE = (
    "Chào anh/chị {company}, em là Nguyễn Trần Tiến Phúc (SV năm 2 song ngành "
    "Chứng khoán & KDQT tại UEH TP.HCM, IELTS 6.0, MOS Expert). Em thấy tin bên mình "
    "đang tuyển vị trí {title} ({location}) nên nhắn Zalo xin ứng tuyển ạ. "
    "Em có thể nhận lịch linh hoạt và đi làm ngay. CV của em: {cv_link} • "
    "Portfolio: {portfolio_link}. Mong anh/chị xem qua, em cảm ơn ạ!"
)

_ZALO_HIST_LOCK = threading.RLock()
_ZALO_RUN_LOCK = threading.RLock()
_ZALO_CONTROL_LOCK = threading.RLock()

_ZALO_CONTROL: Dict[str, bool] = {"paused": False, "stopped": False}
_ZALO_RUN_STATE: Dict[str, Any] = {
    "running": False,
    "paused": False,
    "mode": "desktop_paste_only",
    "phase": "Sẵn sàng",
    "total": 0,
    "done": 0,
    "sent_count": 0,
    "skipped_count": 0,
    "failed_count": 0,
    "current_phone": "",
    "current_company": "",
    "results": [],
    "logs": [],
    "started_at": "",
    "finished_at": "",
}

_SKIP_STATUSES = (
    "skipped_not_part_time",
    "skipped_invalid_phone",
    "skipped_already_sent",
    "skipped_duplicate_phone",
    "skipped_daily_limit",
)


def _today_key() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def _now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def load_zalo_sent_history() -> Dict[str, Dict[str, Any]]:
    """Load persistent Zalo outreach history to enforce strict zero-duplicate sends."""
    base: Dict[str, Dict[str, Any]] = {
        "sent_phones": {},
        "sent_ids": {},
        "sent_urls": {},
        "daily_counts": {},
    }
    with _ZALO_HIST_LOCK:
        if ZALO_SENT_HISTORY_FILE.is_file():
            try:
                raw = json.loads(ZALO_SENT_HISTORY_FILE.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    for k in base:
                        if isinstance(raw.get(k), dict):
                            base[k] = dict(raw[k])
            except Exception:
                pass
    return base


def _save_zalo_sent_history_unlocked(hist: Dict[str, Dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ZALO_SENT_HISTORY_FILE.write_text(
        json.dumps(hist, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def get_today_zalo_count(hist: Optional[Dict[str, Dict[str, Any]]] = None) -> int:
    data = hist if hist is not None else load_zalo_sent_history()
    return int((data.get("daily_counts") or {}).get(_today_key()) or 0)


def record_zalo_sent(
    phone: str,
    job_id: str = "",
    apply_url: str = "",
    company: str = "",
    title: str = "",
    mode: str = "desktop_paste_only",
) -> int:
    """Persist a sent Zalo contact so the same phone/job is never messaged again."""
    clean_ph = email_hygiene.normalize_vn_mobile(phone)
    if not clean_ph:
        return get_today_zalo_count()
    jid = str(job_id or "").strip()
    norm_url = email_hygiene.normalize_job_url(apply_url)
    ts = _now_str()
    day = _today_key()

    with _ZALO_HIST_LOCK:
        hist = load_zalo_sent_history()
        is_new_phone = clean_ph not in hist["sent_phones"]
        hist["sent_phones"][clean_ph] = {
            "job_id": jid,
            "company": str(company or "")[:80],
            "title": str(title or "")[:110],
            "mode": mode,
            "sent_at": ts,
        }
        if jid:
            hist["sent_ids"][jid] = {"phone": clean_ph, "sent_at": ts}
        if norm_url:
            hist["sent_urls"][norm_url] = {"phone": clean_ph, "sent_at": ts}
        if is_new_phone:
            hist["daily_counts"][day] = int(hist["daily_counts"].get(day) or 0) + 1
        _save_zalo_sent_history_unlocked(hist)
        return int(hist["daily_counts"].get(day) or 0)


def _find_zalo_pc_executable() -> str:
    local_app = os.environ.get("LOCALAPPDATA", "")
    if not local_app:
        return ""
    zalo_dir = Path(local_app) / "Programs" / "Zalo"
    if not zalo_dir.is_dir():
        return ""
    direct = zalo_dir / "Zalo.exe"
    if direct.is_file():
        return str(direct)
    for sub in sorted(zalo_dir.glob("Zalo-*"), reverse=True):
        cand = sub / "Zalo.exe"
        if cand.is_file():
            return str(cand)
    return str(zalo_dir)


def _find_zalo_hwnd() -> Tuple[int, str]:
    try:
        import win32gui  # type: ignore
    except Exception:
        return 0, ""

    found: List[Tuple[int, str]] = []

    def _cb(hwnd: int, _extra: Any) -> bool:
        try:
            if not win32gui.IsWindowVisible(hwnd):
                return True
            title = (win32gui.GetWindowText(hwnd) or "").strip()
            if title == "Zalo" or title.startswith("Zalo -") or title.startswith("Zalo PC"):
                found.append((hwnd, title))
        except Exception:
            pass
        return True

    try:
        win32gui.EnumWindows(_cb, None)
    except Exception:
        return 0, ""
    return found[0] if found else (0, "")


def detect_zalo_pc_env() -> Dict[str, Any]:
    """Detect local Zalo PC installation, pywin32 availability, and running window state."""
    zalo_path = _find_zalo_pc_executable()
    pywin32_ok = False
    try:
        import win32api  # type: ignore  # noqa: F401
        import win32clipboard  # type: ignore  # noqa: F401
        import win32con  # type: ignore  # noqa: F401
        import win32gui  # type: ignore  # noqa: F401
        pywin32_ok = True
    except Exception:
        pywin32_ok = False

    hwnd, win_title = _find_zalo_hwnd() if pywin32_ok else (0, "")
    return {
        "os": os.name,
        "zalo_installed": bool(zalo_path),
        "zalo_path": zalo_path,
        "pywin32_ok": pywin32_ok,
        "zalo_running": bool(hwnd),
        "hwnd": hwnd,
        "window_title": win_title,
        "desktop_automation_ready": bool(os.name == "nt" and pywin32_ok),
    }


def copy_text_to_clipboard(text: str) -> Tuple[bool, str]:
    """Copy UTF-8 Unicode Vietnamese text cleanly into the Windows clipboard."""
    payload = str(text or "")
    try:
        import win32clipboard  # type: ignore
        import win32con  # type: ignore

        for _ in range(5):
            try:
                win32clipboard.OpenClipboard()
                try:
                    win32clipboard.EmptyClipboard()
                    win32clipboard.SetClipboardData(win32con.CF_UNICODETEXT, payload)
                finally:
                    win32clipboard.CloseClipboard()
                return True, "win32clipboard"
            except Exception:
                time.sleep(0.12)
    except Exception:
        pass

    if os.name == "nt":
        try:
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-Command", "$input | Set-Clipboard"],
                input=payload,
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=6,
            )
            if proc.returncode == 0:
                return True, "powershell"
        except Exception as exc:
            return False, str(exc)
    return False, "Clipboard helper không khả dụng"


def open_zalo_chat_for_phone(phone: str) -> Tuple[bool, str]:
    """Open https://zalo.me/<phone> on Windows so Zalo PC opens that employer's chat."""
    clean_ph = email_hygiene.normalize_vn_mobile(phone)
    if not clean_ph:
        return False, "SĐT không hợp lệ"
    url = f"https://zalo.me/{clean_ph}"
    try:
        if os.name == "nt" and hasattr(os, "startfile"):
            os.startfile(url)  # type: ignore[attr-defined]
            return True, url
        return False, "Chức năng mở Zalo chỉ hỗ trợ trên Windows"
    except Exception as exc:
        return False, f"Không mở được {url}: {exc}"


def focus_zalo_pc_window() -> Tuple[bool, str]:
    """Bring the visible Zalo PC Desktop window into foreground focus."""
    try:
        import win32api  # type: ignore
        import win32con  # type: ignore
        import win32gui  # type: ignore
        import win32process  # type: ignore
    except Exception as exc:
        return False, f"Thiếu pywin32: {exc}"

    hwnd, title = _find_zalo_hwnd()
    if not hwnd:
        return False, "Chưa thấy cửa sổ Zalo PC đang mở"
    try:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        else:
            win32gui.ShowWindow(hwnd, win32con.SW_SHOW)

        fg_hwnd = win32gui.GetForegroundWindow()
        cur_tid = win32api.GetCurrentThreadId()
        fg_tid = win32process.GetWindowThreadProcessId(fg_hwnd)[0] if fg_hwnd else 0
        target_tid = win32process.GetWindowThreadProcessId(hwnd)[0]

        attached_fg = False
        attached_tg = False
        try:
            if fg_tid and fg_tid != cur_tid:
                win32process.AttachThreadInput(cur_tid, fg_tid, True)
                attached_fg = True
            if target_tid and target_tid != cur_tid:
                win32process.AttachThreadInput(cur_tid, target_tid, True)
                attached_tg = True
            win32gui.BringWindowToTop(hwnd)
            win32gui.SetForegroundWindow(hwnd)
        finally:
            if attached_tg:
                try:
                    win32process.AttachThreadInput(cur_tid, target_tid, False)
                except Exception:
                    pass
            if attached_fg:
                try:
                    win32process.AttachThreadInput(cur_tid, fg_tid, False)
                except Exception:
                    pass
        return True, title
    except Exception as exc:
        return False, f"Không focus được Zalo PC: {exc}"


def send_paste_and_optional_enter(press_enter: bool = False) -> Tuple[bool, str]:
    """Focus Zalo PC composer, send Ctrl+V, and optionally press Enter."""
    ok_fg, fg_info = focus_zalo_pc_window()
    if not ok_fg:
        return False, fg_info
    try:
        import win32api  # type: ignore
        import win32con  # type: ignore
        import win32gui  # type: ignore
    except Exception as exc:
        return False, f"Thiếu pywin32: {exc}"

    hwnd, _ = _find_zalo_hwnd()
    if hwnd:
        try:
            left, top, right, bottom = win32gui.GetWindowRect(hwnd)
            width = max(300, right - left)
            height = max(250, bottom - top)
            click_x = left + int(width * 0.62)
            click_y = bottom - 48
            if click_y > top + 80:
                win32api.SetCursorPos((click_x, click_y))
                time.sleep(0.08)
                win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
                win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
                time.sleep(0.18)
        except Exception:
            pass

    try:
        # Send Ctrl+V cleanly
        win32api.keybd_event(win32con.VK_CONTROL, 0, 0, 0)
        win32api.keybd_event(ord("V"), 0, 0, 0)
        time.sleep(0.05)
        win32api.keybd_event(ord("V"), 0, win32con.KEYEVENTF_KEYUP, 0)
        win32api.keybd_event(win32con.VK_CONTROL, 0, win32con.KEYEVENTF_KEYUP, 0)
        time.sleep(0.35)

        if press_enter:
            win32api.keybd_event(win32con.VK_RETURN, 0, 0, 0)
            time.sleep(0.05)
            win32api.keybd_event(win32con.VK_RETURN, 0, win32con.KEYEVENTF_KEYUP, 0)
            return True, "Đã dán và bấm Enter gửi trên Zalo PC"
        return True, "Đã mở Zalo chat & dán sẵn nội dung (chờ bạn kiểm tra & bấm Enter)"
    except Exception as exc:
        return False, f"Lỗi gửi phím tới Zalo PC: {exc}"


def render_zalo_message(item: Dict[str, Any], template: str = "") -> str:
    """Safely render personalized Zalo application message with placeholder fallback."""
    explicit = str(item.get("message") or "").strip()
    if explicit and not template:
        return explicit

    tpl = str(template or "").strip() or DEFAULT_ZALO_TEMPLATE
    comp = str(item.get("company") or "Quý công ty").strip()
    title = str(item.get("title") or "nhân viên").strip()
    loc = str(item.get("location") or "TP.HCM").strip()
    cv_link = str(item.get("cv_link") or DEFAULT_CV_VI_LINK).strip()
    pf_link = str(item.get("portfolio_link") or DEFAULT_PORTFOLIO_LINK).strip()
    mapping = {
        "company": comp,
        "title": title,
        "location": loc,
        "cv_link": cv_link,
        "portfolio_link": pf_link,
    }
    return re.sub(r"\{([a-zA-Z0-9_]+)\}", lambda m: mapping.get(m.group(1), m.group(0)), tpl)


def is_item_part_time(item: Dict[str, Any]) -> bool:
    if not isinstance(item, dict):
        return False
    if item.get("is_part_time") is True:
        return True
    try:
        ct_id = int(item.get("contract_type_id") or 0)
    except Exception:
        ct_id = 0
    return vn_platforms_crawler.detect_is_part_time(
        str(item.get("title") or ""),
        str(item.get("work_mode") or item.get("contract_type_name") or ""),
        ct_id,
        str(item.get("summary") or item.get("full_desc") or ""),
        item.get("tags") if isinstance(item.get("tags"), list) else None,
    )


def _post_webhook_zalo(webhook_url: str, body: Dict[str, Any]) -> Tuple[bool, str]:
    u = str(webhook_url or "").strip()
    if not re.match(r"^https?://", u, re.I):
        return False, "Webhook URL phải bắt đầu bằng http:// hoặc https://"
    try:
        req = urllib.request.Request(
            u,
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            txt = resp.read().decode("utf-8", errors="ignore")[:180]
            if 200 <= resp.status < 300:
                return True, f"Webhook OK ({resp.status}): {txt}"
            return False, f"Webhook HTTP {resp.status}: {txt}"
    except urllib.error.HTTPError as exc:
        return False, f"Webhook lỗi HTTP {exc.code}"
    except Exception as exc:
        return False, f"Webhook lỗi kết nối: {exc}"


def _already_sent_reason(
    hist: Dict[str, Dict[str, Any]],
    clean_ph: str,
    item_id: str,
    norm_url: str,
) -> bool:
    if clean_ph and clean_ph in (hist.get("sent_phones") or {}):
        return True
    if item_id and item_id in (hist.get("sent_ids") or {}):
        return True
    if norm_url and norm_url in (hist.get("sent_urls") or {}):
        return True
    return False


def mark_zalo_sent_manual(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Record a manually confirmed Zalo send cleanly into zalo_sent_history.json."""
    clean_ph = email_hygiene.normalize_vn_mobile(str(payload.get("phone") or ""))
    if not clean_ph:
        return {"ok": False, "error": "SĐT không hợp lệ."}
    today_cnt = record_zalo_sent(
        phone=clean_ph,
        job_id=str(payload.get("job_id") or payload.get("id") or ""),
        apply_url=str(payload.get("apply_url") or ""),
        company=str(payload.get("company") or ""),
        title=str(payload.get("title") or ""),
        mode=str(payload.get("mode") or "desktop_paste_only"),
    )
    hist = load_zalo_sent_history()
    return {
        "ok": True,
        "phone": clean_ph,
        "today_count": today_cnt,
        "sent_total": len(hist["sent_phones"]),
        "sent_phones": list(hist["sent_phones"].keys()),
        "sent_ids": list(hist["sent_ids"].keys()),
    }


def send_one_assisted(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate, enforce zero-resend, copy personalized message, open Zalo chat,
    and optionally auto-paste / auto-send or dispatch via Webhook.
    """
    mode = str(payload.get("mode") or "desktop_paste_only").strip().lower()
    if mode not in ("desktop_paste_only", "desktop_auto", "webhook_custom"):
        mode = "desktop_paste_only"

    raw_ph = str(payload.get("phone") or payload.get("contact_phone") or "")
    clean_ph = email_hygiene.normalize_vn_mobile(raw_ph)
    if not clean_ph:
        return {"ok": False, "status": "skipped_invalid_phone", "error": "SĐT không hợp lệ hoặc đang bị che (****)."}

    item_id = str(payload.get("job_id") or payload.get("id") or "").strip()
    norm_url = email_hygiene.normalize_job_url(str(payload.get("apply_url") or ""))

    # Strict ironclad no-resend guard
    hist = load_zalo_sent_history()
    if _already_sent_reason(hist, clean_ph, item_id, norm_url):
        return {
            "ok": False,
            "status": "skipped_already_sent",
            "phone": clean_ph,
            "error": "SĐT / tin này đã được nhắn Zalo trước đó — KHÔNG gửi trùng.",
        }

    msg = render_zalo_message(payload, str(payload.get("template") or ""))

    if mode == "webhook_custom":
        ok_wh, detail_wh = _post_webhook_zalo(
            str(payload.get("webhook_url") or ""),
            {
                "phone": clean_ph,
                "zalo_url": f"https://zalo.me/{clean_ph}",
                "company": str(payload.get("company") or ""),
                "title": str(payload.get("title") or ""),
                "location": str(payload.get("location") or ""),
                "apply_url": norm_url,
                "job_id": item_id,
                "message": msg,
            },
        )
        if not ok_wh:
            return {"ok": False, "status": "failed", "phone": clean_ph, "message": msg, "error": detail_wh}
        today_cnt = record_zalo_sent(
            clean_ph, item_id, norm_url, str(payload.get("company") or ""), str(payload.get("title") or ""), mode
        )
        return {
            "ok": True,
            "status": "sent",
            "phone": clean_ph,
            "message": msg,
            "detail": detail_wh,
            "today_count": today_cnt,
            "recorded": True,
        }

    ok_clip, clip_detail = copy_text_to_clipboard(msg)
    ok_open, open_detail = open_zalo_chat_for_phone(clean_ph)
    if not ok_open:
        return {"ok": False, "status": "failed", "phone": clean_ph, "message": msg, "error": open_detail}

    open_delay = max(1.0, min(12.0, float(payload.get("open_delay_sec", 3.5))))
    time.sleep(open_delay)
    ok_paste, paste_detail = send_paste_and_optional_enter(press_enter=(mode == "desktop_auto"))

    recorded = False
    today_cnt = get_today_zalo_count(hist)
    if (mode == "desktop_auto" and ok_paste) or bool(payload.get("mark_sent")):
        today_cnt = record_zalo_sent(
            clean_ph, item_id, norm_url, str(payload.get("company") or ""), str(payload.get("title") or ""), mode
        )
        recorded = True

    status = "sent" if (mode == "desktop_auto" and ok_paste) else "opened_pasted"
    detail = f"Clipboard({clip_detail if ok_clip else 'fail'}) • {paste_detail}"
    return {
        "ok": True,
        "status": status,
        "phone": clean_ph,
        "zalo_url": f"https://zalo.me/{clean_ph}",
        "message": msg,
        "detail": detail,
        "recorded": recorded,
        "today_count": today_cnt,
    }


def _append_run_log_unlocked(line: str) -> None:
    logs = list(_ZALO_RUN_STATE.get("logs") or [])
    logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] {line}")
    if len(logs) > 250:
        logs = logs[-250:]
    _ZALO_RUN_STATE["logs"] = logs


def start_zalo_bulk_bg(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate and start a synchronous dry_run or background human-paced Zalo batch run.
    Always enforces strict no-resend, in-batch phone dedup, optional Part-time filter,
    and daily safety cap (max 40/day).
    """
    mode = str(payload.get("mode") or "desktop_paste_only").strip().lower()
    if mode not in ("dry_run", "desktop_paste_only", "desktop_auto", "webhook_custom"):
        mode = "desktop_paste_only"

    items: List[Dict[str, Any]] = payload.get("items") or []
    if not items:
        return {"ok": False, "error": "Danh sách SĐT Zalo trống.", "results": []}

    part_time_only = bool(payload.get("part_time_only", False))
    daily_limit = min(40, max(1, int(payload.get("daily_limit", 25))))
    min_delay = max(1.0, min(120.0, float(payload.get("min_delay_sec", 25 if mode != "webhook_custom" else 3))))
    max_delay = max(min_delay, min(180.0, float(payload.get("max_delay_sec", max(min_delay, 45 if mode != "webhook_custom" else 5)))))
    open_delay = max(1.0, min(12.0, float(payload.get("open_delay_sec", 3.5))))
    template = str(payload.get("template") or "")
    webhook_url = str(payload.get("webhook_url") or "").strip()

    # Ironclad policy: never resend to already-messaged phones
    allow_resend = False  # noqa: F841

    if mode == "webhook_custom" and not re.match(r"^https?://", webhook_url, re.I):
        return {"ok": False, "error": "Vui lòng nhập Webhook URL hợp lệ (http/https).", "results": []}

    hist = load_zalo_sent_history()
    today_count = get_today_zalo_count(hist)

    initial_results: List[Dict[str, Any]] = []
    runnable: List[Dict[str, Any]] = []
    batch_seen_phones: Set[str] = set()
    projected_today = today_count

    for idx, it in enumerate(items):
        if not isinstance(it, dict):
            continue
        item_id = str(it.get("id") or it.get("job_id") or f"item_{idx}").strip()
        comp = str(it.get("company") or "Nhà tuyển dụng").strip()
        title = str(it.get("title") or "").strip()
        raw_ph = str(it.get("contact_phone") or it.get("phone") or "").strip()
        clean_ph = email_hygiene.normalize_vn_mobile(raw_ph)
        norm_url = email_hygiene.normalize_job_url(str(it.get("apply_url") or ""))
        rendered_msg = render_zalo_message(it, template)

        if part_time_only and not is_item_part_time(it):
            initial_results.append({
                "id": item_id,
                "company": comp,
                "title": title,
                "phone": raw_ph,
                "status": "skipped_not_part_time",
                "detail": "Bỏ qua vì không phải job Part-time",
            })
            continue

        if not clean_ph or clean_ph in vn_platforms_crawler.PLATFORM_HOTLINE_NUMBERS:
            initial_results.append({
                "id": item_id,
                "company": comp,
                "title": title,
                "phone": raw_ph,
                "status": "skipped_invalid_phone",
                "detail": "SĐT không hợp lệ hoặc đang bị che dấu (****)",
            })
            continue

        if _already_sent_reason(hist, clean_ph, item_id, norm_url):
            initial_results.append({
                "id": item_id,
                "company": comp,
                "title": title,
                "phone": clean_ph,
                "status": "skipped_already_sent",
                "detail": "Đã nhắn Zalo số / tin này trước đó — KHÔNG gửi trùng",
            })
            continue

        if clean_ph in batch_seen_phones:
            initial_results.append({
                "id": item_id,
                "company": comp,
                "title": title,
                "phone": clean_ph,
                "status": "skipped_duplicate_phone",
                "detail": "Trùng SĐT ngay trong cùng đợt gửi — tự động bỏ qua",
            })
            continue

        if projected_today >= daily_limit:
            initial_results.append({
                "id": item_id,
                "company": comp,
                "title": title,
                "phone": clean_ph,
                "status": "skipped_daily_limit",
                "detail": f"Chạm giới hạn an toàn {daily_limit} tin/ngày (hiện {projected_today}/{daily_limit})",
            })
            continue

        batch_seen_phones.add(clean_ph)
        projected_today += 1
        if mode == "dry_run":
            initial_results.append({
                "id": item_id,
                "company": comp,
                "title": title,
                "phone": clean_ph,
                "zalo_url": f"https://zalo.me/{clean_ph}",
                "message": rendered_msg,
                "status": "validated_dry_run",
                "detail": "Hợp lệ, chưa từng nhắn & trong hạn mức ngày (dry-run)",
            })
        else:
            runnable.append({
                **it,
                "id": item_id,
                "company": comp,
                "title": title,
                "phone": clean_ph,
                "apply_url": norm_url,
                "message": rendered_msg,
            })

    if mode == "dry_run":
        ready_cnt = sum(1 for r in initial_results if r["status"] == "validated_dry_run")
        skipped_cnt = sum(1 for r in initial_results if r["status"] in _SKIP_STATUSES)
        return {
            "ok": True,
            "mode": "dry_run",
            "ready_count": ready_cnt,
            "skipped_count": skipped_cnt,
            "today_count": today_count,
            "daily_limit": daily_limit,
            "results": initial_results,
        }

    with _ZALO_RUN_LOCK:
        if _ZALO_RUN_STATE.get("running"):
            return {
                "ok": False,
                "already_running": True,
                "error": "Đang có tiến trình nhắn Zalo chạy nền.",
                "state": get_zalo_status_payload(),
            }
        with _ZALO_CONTROL_LOCK:
            _ZALO_CONTROL["paused"] = False
            _ZALO_CONTROL["stopped"] = False

        total_items = len(initial_results) + len(runnable)
        _ZALO_RUN_STATE.update({
            "running": bool(runnable),
            "paused": False,
            "mode": mode,
            "phase": (
                f"Chuẩn bị nhắn {len(runnable)} SĐT (chế độ {mode})..."
                if runnable
                else "Không còn SĐT hợp lệ nào để gửi"
            ),
            "total": total_items,
            "done": len(initial_results),
            "sent_count": 0,
            "skipped_count": len(initial_results),
            "failed_count": 0,
            "current_phone": "",
            "current_company": "",
            "results": list(initial_results),
            "logs": [f"[{datetime.now().strftime('%H:%M:%S')}] Khởi chạy {mode}: {len(runnable)} hợp lệ, bỏ qua {len(initial_results)} mục."],
            "started_at": _now_str(),
            "finished_at": "" if runnable else _now_str(),
        })

    if not runnable:
        return {"ok": True, "started": False, "state": get_zalo_status_payload()}

    def _worker() -> None:
        for idx_q, job_item in enumerate(runnable):
            while True:
                with _ZALO_CONTROL_LOCK:
                    stopped = _ZALO_CONTROL["stopped"]
                    paused = _ZALO_CONTROL["paused"]
                with _ZALO_RUN_LOCK:
                    _ZALO_RUN_STATE["paused"] = paused
                    if paused:
                        _ZALO_RUN_STATE["phase"] = "Đang tạm dừng theo yêu cầu..."
                if stopped:
                    with _ZALO_RUN_LOCK:
                        _append_run_log_unlocked("Đã dừng hẳn theo yêu cầu người dùng.")
                        _ZALO_RUN_STATE["phase"] = "Đã dừng bởi người dùng"
                        _ZALO_RUN_STATE["running"] = False
                        _ZALO_RUN_STATE["finished_at"] = _now_str()
                    return
                if not paused:
                    break
                time.sleep(0.4)

            ph = job_item["phone"]
            comp = job_item["company"]
            item_id = job_item["id"]
            n_url = job_item["apply_url"]

            # Re-verify live sent history & daily limit right before each dispatch
            fresh_hist = load_zalo_sent_history()
            fresh_today = get_today_zalo_count(fresh_hist)
            if _already_sent_reason(fresh_hist, ph, item_id, n_url):
                res_row = {
                    "id": item_id,
                    "company": comp,
                    "title": job_item["title"],
                    "phone": ph,
                    "status": "skipped_already_sent",
                    "detail": "Đã gửi trước đó (kiểm tra tức thời)",
                }
                with _ZALO_RUN_LOCK:
                    _ZALO_RUN_STATE["done"] += 1
                    _ZALO_RUN_STATE["skipped_count"] += 1
                    _ZALO_RUN_STATE["results"].append(res_row)
                    _append_run_log_unlocked(f"SKIP {ph} ({comp}): đã gửi trước đó")
                continue

            if fresh_today >= daily_limit:
                res_row = {
                    "id": item_id,
                    "company": comp,
                    "title": job_item["title"],
                    "phone": ph,
                    "status": "skipped_daily_limit",
                    "detail": f"Chạm ngưỡng an toàn {daily_limit} tin/ngày",
                }
                with _ZALO_RUN_LOCK:
                    _ZALO_RUN_STATE["done"] += 1
                    _ZALO_RUN_STATE["skipped_count"] += 1
                    _ZALO_RUN_STATE["results"].append(res_row)
                    _append_run_log_unlocked(f"DỪNG AN TOÀN: đạt giới hạn {daily_limit} tin/ngày")
                    _ZALO_RUN_STATE["phase"] = f"Đã chạm giới hạn an toàn {daily_limit} tin/ngày"
                    _ZALO_RUN_STATE["running"] = False
                    _ZALO_RUN_STATE["finished_at"] = _now_str()
                return

            with _ZALO_RUN_LOCK:
                _ZALO_RUN_STATE["current_phone"] = ph
                _ZALO_RUN_STATE["current_company"] = comp
                _ZALO_RUN_STATE["phase"] = f"[{idx_q + 1}/{len(runnable)}] Đang mở Zalo tới {ph} ({comp})..."

            one_res = send_one_assisted({
                **job_item,
                "mode": mode,
                "webhook_url": webhook_url,
                "open_delay_sec": open_delay,
                "mark_sent": (mode == "desktop_auto"),
            })

            with _ZALO_RUN_LOCK:
                _ZALO_RUN_STATE["done"] += 1
                st_val = str(one_res.get("status") or "failed")
                if st_val in ("sent", "opened_pasted"):
                    _ZALO_RUN_STATE["sent_count"] += 1
                elif st_val in _SKIP_STATUSES:
                    _ZALO_RUN_STATE["skipped_count"] += 1
                else:
                    _ZALO_RUN_STATE["failed_count"] += 1
                _ZALO_RUN_STATE["results"].append({
                    "id": item_id,
                    "company": comp,
                    "title": job_item["title"],
                    "phone": ph,
                    "status": st_val,
                    "detail": one_res.get("detail") or one_res.get("error") or "",
                })
                _append_run_log_unlocked(f"{st_val.upper()} {ph} ({comp}): {one_res.get('detail') or one_res.get('error') or ''}")

            if idx_q < len(runnable) - 1:
                wait_sec = random.uniform(min_delay, max_delay)
                with _ZALO_RUN_LOCK:
                    _ZALO_RUN_STATE["phase"] = f"Giãn cách an toàn {round(wait_sec, 1)}s trước số kế tiếp..."
                deadline_sleep = time.time() + wait_sec
                while time.time() < deadline_sleep:
                    with _ZALO_CONTROL_LOCK:
                        if _ZALO_CONTROL["stopped"]:
                            break
                        paused_now = _ZALO_CONTROL["paused"]
                    if not paused_now:
                        time.sleep(0.4)
                    else:
                        time.sleep(0.4)
                        deadline_sleep += 0.4

        with _ZALO_RUN_LOCK:
            _ZALO_RUN_STATE["running"] = False
            _ZALO_RUN_STATE["current_phone"] = ""
            _ZALO_RUN_STATE["current_company"] = ""
            _ZALO_RUN_STATE["phase"] = f"Hoàn tất đợt Zalo ({_ZALO_RUN_STATE['sent_count']} đã xử lý)"
            _ZALO_RUN_STATE["finished_at"] = _now_str()
            _append_run_log_unlocked(_ZALO_RUN_STATE["phase"])

    threading.Thread(target=_worker, daemon=True).start()
    return {"ok": True, "started": True, "state": get_zalo_status_payload()}


def control_zalo_bulk(action: str) -> Dict[str, Any]:
    act = str(action or "").strip().lower()
    with _ZALO_CONTROL_LOCK:
        if act == "pause":
            _ZALO_CONTROL["paused"] = True
        elif act == "resume":
            _ZALO_CONTROL["paused"] = False
        elif act == "stop":
            _ZALO_CONTROL["paused"] = False
            _ZALO_CONTROL["stopped"] = True
        elif act == "reset":
            _ZALO_CONTROL["paused"] = False
            _ZALO_CONTROL["stopped"] = False
    with _ZALO_RUN_LOCK:
        _ZALO_RUN_STATE["paused"] = _ZALO_CONTROL["paused"]
    return {"ok": True, "action": act, "state": get_zalo_status_payload()}


def get_zalo_status_payload() -> Dict[str, Any]:
    hist = load_zalo_sent_history()
    env = detect_zalo_pc_env()
    with _ZALO_RUN_LOCK:
        state_snap = {
            **{k: v for k, v in _ZALO_RUN_STATE.items() if k not in ("results", "logs")},
            "results": list(_ZALO_RUN_STATE.get("results") or [])[-120:],
            "logs": list(_ZALO_RUN_STATE.get("logs") or [])[-80:],
        }
    return {
        "ok": True,
        "env": env,
        "today_count": get_today_zalo_count(hist),
        "sent_total": len(hist["sent_phones"]),
        "sent_phones": list(hist["sent_phones"].keys()),
        "sent_ids": list(hist["sent_ids"].keys()),
        "sent_urls": list(hist["sent_urls"].keys()),
        "state": state_snap,
    }


if __name__ == "__main__":
    print(json.dumps(get_zalo_status_payload(), ensure_ascii=False, indent=2))
