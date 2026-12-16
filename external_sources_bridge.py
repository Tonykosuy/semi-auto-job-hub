#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bridge Module for External Open-Source Job Repositories:
  1. lukasz-madon/awesome-remote-job  (curated directory of remote boards, remote-DNA companies, communities, events)
  2. career-ops-hq/career-ops          (employer ATS board registry across 26 ATS vendors)

Provides fast local parsing, summary metrics, balanced Radar catalog entries,
live ATS board slugs for worldwide_crawler.py, and safe git status / pull sync.
"""

import json
from pathlib import Path
import re
import subprocess
import threading
import time
from typing import Any, Dict, Iterator, List, Optional, Set, Tuple

import email_hygiene

ROOT_DIR = Path(__file__).resolve().parent
EXTERNAL_REPOS_DIR = ROOT_DIR / "external_repos"
AWESOME_REMOTE_DIR = EXTERNAL_REPOS_DIR / "awesome-remote-job"
CAREER_OPS_DIR = EXTERNAL_REPOS_DIR / "career-ops"
SOURCES_CATALOG_JSON = ROOT_DIR / "data" / "sources_catalog.json"

_STATUS_LOCK = threading.Lock()
_STATUS_CACHE: Optional[Dict[str, Any]] = None
_STATUS_CACHE_TS: float = 0.0
_STATUS_CACHE_TTL_SEC: float = 600.0
_STATUS_REFRESHING: bool = False

AWESOME_SECTION_TYPES: List[Tuple[str, str, str]] = [
    ("job boards aggregators", "board", "Remote Aggregator"),
    ("job boards", "board", "Remote Job Board"),
    ('companies with "remote dna"', "company", "Remote-DNA Company"),
    ("remote dna", "company", "Remote-DNA Company"),
    ("communities", "community", "Remote Community"),
    ("newsletters", "newsletter", "Remote Newsletter"),
    ("conferences", "event", "Remote Conference"),
    ("events", "event", "Remote Event"),
]

AWESOME_SKIP_HOSTS = ("shields.io", "img.shields.io", "travis-ci.org", "circleci.com")

TOP_CAREER_OPS_VENDORS = [
    "greenhouse", "ashby", "lever", "smartrecruiters", "workable",
    "recruitee", "teamtailor", "rippling", "personio", "breezy",
    "pinpoint", "workday", "join", "homerun",
]

PREFERRED_REGIONS = {"", "global", "remote", "apac", "asia", "sg", "vn", "us", "eu", "uk"}

DEFAULT_CRAWLER_LIMITS: Dict[str, int] = {
    "greenhouse": 140,
    "ashby": 90,
    "lever": 110,
    "workable": 90,
    "smartrecruiters": 45,
}


def _git_info(repo_dir: Path) -> Dict[str, Any]:
    if not (repo_dir / ".git").exists():
        return {"installed": False, "commit": "", "commit_date": ""}
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_dir), "log", "-1", "--format=%h|%cs"],
            capture_output=True,
            text=True,
            timeout=6,
            check=False,
        )
        raw = (proc.stdout or "").strip()
        if proc.returncode == 0 and "|" in raw:
            h, dt = raw.split("|", 1)
            return {"installed": True, "commit": h.strip(), "commit_date": dt.strip()}
    except Exception:
        pass
    return {"installed": True, "commit": "", "commit_date": ""}


def parse_awesome_remote_job() -> List[Dict[str, Any]]:
    """Parse lukasz-madon/awesome-remote-job README.md into structured job discovery entries."""
    readme = AWESOME_REMOTE_DIR / "README.md"
    if not readme.is_file():
        return []

    lines = readme.read_text(encoding="utf-8", errors="ignore").splitlines()
    current_section = ""
    current_type = ""
    current_tag = "Remote Resource"

    entries: List[Dict[str, Any]] = []
    seen_urls: Set[str] = set()

    for line in lines:
        m_head = re.match(r"^(#{2,4})\s+(.+?)\s*$", line)
        if m_head:
            sec_raw = m_head.group(2).strip()
            sec_low = sec_raw.lower()
            current_section = ""
            current_type = ""
            current_tag = "Remote Resource"
            for key_pat, stype, stag in AWESOME_SECTION_TYPES:
                if key_pat in sec_low:
                    current_section = sec_raw
                    current_type = stype
                    current_tag = stag
                    break
            continue

        if not current_section:
            continue

        # Extract markdown link bullets `- [Name](https://...) - desc` or `[Name](https://...)`
        links_in_line = list(re.finditer(r"\[([^\]]{2,90})\]\((https?://[^)\s]+)\)", line))
        if not links_in_line:
            continue

        first_match = links_in_line[0]
        raw_name = first_match.group(1).strip()
        raw_url = first_match.group(2).strip()

        if any(bad in raw_url.lower() for bad in AWESOME_SKIP_HOSTS):
            continue
        if "github.com/lukasz-madon/awesome-remote-job" in raw_url.lower():
            continue

        clean_url = email_hygiene.normalize_job_url(raw_url)
        if not clean_url or clean_url in seen_urls:
            continue
        seen_urls.add(clean_url)

        trailing = line[first_match.end():].strip()
        trailing = re.sub(r"^\s*[-–—:|]+\s*", "", trailing)
        trailing = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r"\1", trailing)
        trailing = re.sub(r"`([^`]+)`", r"\1", trailing)
        trailing = re.sub(r"\s+", " ", trailing).strip()

        note = trailing[:220] if trailing else f"{current_tag} từ danh mục Awesome Remote Job ({current_section})"
        entries.append({
            "name": raw_name[:85],
            "url": clean_url,
            "section": current_section,
            "src_type": current_type,
            "note": note,
            "tags": ["Awesome Remote", current_tag, current_section[:24]],
            "region": "Global",
        })

    return entries


def iter_career_ops_boards(vendors: Optional[List[str]] = None) -> Iterator[Dict[str, Any]]:
    """Stream normalized board dicts from external_repos/career-ops/employers/boards/<ats>/*.ndjson."""
    boards_root = CAREER_OPS_DIR / "employers" / "boards"
    if not boards_root.is_dir():
        return

    if vendors is not None:
        vendor_dirs = [boards_root / v for v in vendors if (boards_root / v).is_dir()]
    else:
        vendor_dirs = sorted(p for p in boards_root.iterdir() if p.is_dir())

    for vdir in vendor_dirs:
        ats_default = vdir.name.lower()
        for ndjson_file in sorted(vdir.glob("*.ndjson")):
            try:
                with ndjson_file.open("r", encoding="utf-8", errors="ignore") as fh:
                    for raw_line in fh:
                        line = raw_line.strip()
                        if not line:
                            continue
                        try:
                            row = json.loads(line)
                        except Exception:
                            continue
                        if not isinstance(row, dict):
                            continue
                        board = str(row.get("board") or "").strip()
                        careers_url = str(row.get("careers_url") or "").strip()
                        name = str(row.get("name") or board).strip()
                        if not board or not careers_url.startswith("http"):
                            continue
                        yield {
                            "ats": str(row.get("ats") or ats_default).lower().strip(),
                            "board": board,
                            "careers_url": careers_url,
                            "name": name,
                            "region": str(row.get("region") or "").strip(),
                            "website": str(row.get("website") or "").strip(),
                        }
            except Exception:
                continue


def get_career_ops_summary() -> Dict[str, Any]:
    """Count total employer boards across all ATS vendors in career-ops/employers/boards."""
    git_meta = _git_info(CAREER_OPS_DIR)
    boards_root = CAREER_OPS_DIR / "employers" / "boards"
    if not boards_root.is_dir():
        return {
            "installed": False,
            "commit": "",
            "commit_date": "",
            "vendors_count": 0,
            "total_boards": 0,
            "by_ats": {},
        }

    by_ats: Dict[str, int] = {}
    total_boards = 0
    for vdir in sorted(p for p in boards_root.iterdir() if p.is_dir()):
        cnt = 0
        for ndjson_file in vdir.glob("*.ndjson"):
            try:
                with ndjson_file.open("r", encoding="utf-8", errors="ignore") as fh:
                    cnt += sum(1 for ln in fh if ln.strip())
            except Exception:
                pass
        if cnt > 0:
            by_ats[vdir.name.lower()] = cnt
            total_boards += cnt

    sorted_ats = dict(sorted(by_ats.items(), key=lambda kv: (-kv[1], kv[0])))
    return {
        "installed": True,
        "commit": git_meta["commit"],
        "commit_date": git_meta["commit_date"],
        "vendors_count": len(sorted_ats),
        "total_boards": total_boards,
        "by_ats": sorted_ats,
    }


def _board_priority_key(row: Dict[str, Any]) -> Tuple[int, int, str]:
    reg = str(row.get("region") or "").lower().strip()
    reg_pref = 0 if reg in PREFERRED_REGIONS else 1
    if reg in ("vn", "sg", "apac", "global", "remote"):
        reg_pref = -1
    has_site = 0 if row.get("website") else 1
    return (reg_pref, has_site, str(row.get("name") or "").lower())


def get_career_ops_catalog_entries(max_total: int = 2400) -> List[Dict[str, Any]]:
    """
    Pick a balanced, deduplicated slice of career-ops ATS boards across major vendors
    so the UI Radar gains ~2,400 rich employer ATS portals while keeping JS load instant.
    """
    if not (CAREER_OPS_DIR / "employers" / "boards").is_dir():
        return []

    buckets: Dict[str, List[Dict[str, Any]]] = {v: [] for v in TOP_CAREER_OPS_VENDORS}
    for row in iter_career_ops_boards(TOP_CAREER_OPS_VENDORS):
        ats = row["ats"]
        if ats in buckets:
            buckets[ats].append(row)

    for ats in buckets:
        buckets[ats].sort(key=_board_priority_key)

    per_vendor_cap = max(60, int(max_total // max(1, len(TOP_CAREER_OPS_VENDORS))) + 45)
    out: List[Dict[str, Any]] = []
    seen_urls: Set[str] = set()

    # Round-robin across vendors to guarantee balanced ATS coverage
    idx = 0
    while len(out) < max_total:
        added_this_round = False
        for ats in TOP_CAREER_OPS_VENDORS:
            rows = buckets[ats]
            if idx >= len(rows) or idx >= per_vendor_cap:
                continue
            r = rows[idx]
            added_this_round = True
            clean_url = email_hygiene.normalize_job_url(r["careers_url"])
            if not clean_url or clean_url in seen_urls:
                continue
            seen_urls.add(clean_url)
            reg_raw = str(r.get("region") or "").upper()
            reg_ui = "VN" if reg_raw == "VN" else "Global"
            ats_label = ats.title()
            note = f"Cổng tuyển dụng chính thức trên {ats_label}" + (f" ({r['website']})" if r.get("website") else "")
            out.append({
                "name": f"{r['name'][:58]} ({ats_label})",
                "url": clean_url,
                "region": reg_ui,
                "src_type": "ats",
                "note": note,
                "tags": ["Career-Ops", ats_label, reg_raw or "Global"],
            })
            if len(out) >= max_total:
                break
        if not added_this_round:
            break
        idx += 1

    return out


def get_career_ops_crawler_slugs(
    limits: Optional[Dict[str, int]] = None,
    exclude_slugs: Optional[Dict[str, Set[str]]] = None,
) -> Dict[str, List[str]]:
    """Return prioritized lists of ATS board slugs from career-ops for live API crawling."""
    eff_limits = dict(DEFAULT_CRAWLER_LIMITS)
    if limits:
        eff_limits.update(limits)
    excl = exclude_slugs or {}

    vendors = list(eff_limits.keys())
    if not (CAREER_OPS_DIR / "employers" / "boards").is_dir():
        return {v: [] for v in vendors}

    buckets: Dict[str, List[Dict[str, Any]]] = {v: [] for v in vendors}
    for row in iter_career_ops_boards(vendors):
        ats = row["ats"]
        if ats in buckets:
            buckets[ats].append(row)

    out: Dict[str, List[str]] = {}
    for v in vendors:
        rows = buckets[v]
        rows.sort(key=_board_priority_key)
        ex_set = {s.lower() for s in excl.get(v, set())}
        seen: Set[str] = set()
        slugs: List[str] = []
        cap = int(eff_limits.get(v, 80))
        for r in rows:
            slug = str(r.get("board") or "").strip()
            low = slug.lower()
            if not slug or low in ex_set or low in seen:
                continue
            seen.add(low)
            slugs.append(slug)
            if len(slugs) >= cap:
                break
        out[v] = slugs
    return out


def _compute_external_repos_status() -> Dict[str, Any]:
    """Compute live clone state and parsed counts for both external repositories."""
    global _STATUS_CACHE, _STATUS_CACHE_TS
    arj_git = _git_info(AWESOME_REMOTE_DIR)
    arj_links = parse_awesome_remote_job() if arj_git["installed"] else []
    co_summary = get_career_ops_summary()
    result = {
        "awesome_remote_job": {
            "repo": "lukasz-madon/awesome-remote-job",
            "installed": arj_git["installed"],
            "commit": arj_git["commit"],
            "commit_date": arj_git["commit_date"],
            "links_count": len(arj_links),
        },
        "career_ops": {
            "repo": "career-ops-hq/career-ops",
            **co_summary,
        },
    }
    with _STATUS_LOCK:
        _STATUS_CACHE = result
        _STATUS_CACHE_TS = time.monotonic()
    return result


def _load_catalog_status_snapshot() -> Optional[Dict[str, Any]]:
    """Read fast cached repo status from data/sources_catalog.json if install states match."""
    if not SOURCES_CATALOG_JSON.is_file():
        return None
    try:
        data = json.loads(SOURCES_CATALOG_JSON.read_text(encoding="utf-8"))
        ext = data.get("external_repos")
        if not isinstance(ext, dict):
            return None
        arj = ext.get("awesome_remote_job")
        co = ext.get("career_ops")
        if not isinstance(arj, dict) or not isinstance(co, dict):
            return None
        arj_installed = (AWESOME_REMOTE_DIR / ".git").exists()
        co_installed = (CAREER_OPS_DIR / ".git").exists()
        if bool(arj.get("installed")) != arj_installed or bool(co.get("installed")) != co_installed:
            return None
        return ext
    except Exception:
        return None


def _trigger_background_status_refresh() -> None:
    """Kick off a single daemon thread to refresh external repo status if not already running."""
    global _STATUS_REFRESHING
    with _STATUS_LOCK:
        if _STATUS_REFRESHING:
            return
        _STATUS_REFRESHING = True

    def _worker() -> None:
        global _STATUS_REFRESHING
        try:
            _compute_external_repos_status()
        except Exception:
            pass
        finally:
            with _STATUS_LOCK:
                _STATUS_REFRESHING = False

    threading.Thread(target=_worker, daemon=True).start()


def get_external_repos_status(
    force_refresh: bool = False,
    allow_fast_fallback: bool = True,
) -> Dict[str, Any]:
    """Return external repo status using TTL cache + fast catalog snapshot + background refresh."""
    global _STATUS_CACHE, _STATUS_CACHE_TS
    if not force_refresh:
        stale_snap: Optional[Dict[str, Any]] = None
        with _STATUS_LOCK:
            if _STATUS_CACHE is not None:
                if (time.monotonic() - _STATUS_CACHE_TS) < _STATUS_CACHE_TTL_SEC:
                    return dict(_STATUS_CACHE)
                if allow_fast_fallback:
                    stale_snap = dict(_STATUS_CACHE)
        if stale_snap is not None:
            _trigger_background_status_refresh()
            return stale_snap

        if allow_fast_fallback:
            snap = _load_catalog_status_snapshot()
            if snap is not None:
                with _STATUS_LOCK:
                    if _STATUS_CACHE is None:
                        _STATUS_CACHE = snap
                        _STATUS_CACHE_TS = time.monotonic()
                _trigger_background_status_refresh()
                return dict(snap)

    return dict(_compute_external_repos_status())


def sync_external_repos() -> Dict[str, Any]:
    """Run git pull --ff-only on both cloned repos and rebuild data/sources_catalog.*."""
    pull_logs: Dict[str, str] = {}
    for key, repo_dir, branch in (
        ("awesome_remote_job", AWESOME_REMOTE_DIR, "master"),
        ("career_ops", CAREER_OPS_DIR, "main"),
    ):
        if not (repo_dir / ".git").exists():
            pull_logs[key] = "not_installed"
            continue
        try:
            proc = subprocess.run(
                ["git", "-C", str(repo_dir), "pull", "--ff-only", "origin", branch],
                capture_output=True,
                text=True,
                timeout=35,
                check=False,
            )
            msg = (proc.stdout or proc.stderr or "").strip()
            pull_logs[key] = msg[:160] or f"exit {proc.returncode}"
        except Exception as exc:
            pull_logs[key] = f"error: {exc}"

    import sources_catalog
    cat_res = sources_catalog.build_sources_catalog()
    return {
        "ok": True,
        "pull": pull_logs,
        "catalog_total": cat_res["total"],
        "by_channel": cat_res["by_channel"],
        "by_region": cat_res["by_region"],
        "external_repos": get_external_repos_status(force_refresh=True),
    }


if __name__ == "__main__":
    st = get_external_repos_status(force_refresh=True)
    print(json.dumps(st, ensure_ascii=False, indent=2))
