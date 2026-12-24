#!/usr/bin/env python3
"""Channel collectors and XML/Atom/RSS helpers for yuhe-ai-setup-guides daily patrol."""

from __future__ import annotations

import concurrent.futures
import email.utils
import gzip
import hashlib
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import scan_aihot  # noqa: E402

USER_AGENT = "yuhe-ai-setup-guides-patrol/2.0 (+https://www.yuhe.win/guides/)"
MAX_FEED_BYTES = 4 * 1024 * 1024  # 4 MB safety cap per feed

# Tiered security patterns with strict word boundaries (avoids 'rce' matching 'resource'/'source')
SECURITY_ID_RE = re.compile(
    r"(?<![a-z0-9])(?:cve-\d{4}-\d{4,7}|ghsa-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4})(?![a-z0-9])",
    re.IGNORECASE,
)
SECURITY_STRONG_RE = re.compile(
    r"(?<![a-z0-9])(?:rce|zero-click|remote code execution|command injection|supply chain attack|arbitrary code execution|backdoor|malicious package|malicious skill)(?![a-z0-9])"
    r"|远程代码执行|供应链攻击|投毒|恶意技能|高危漏洞",
    re.IGNORECASE,
)
SECURITY_ADVISORY_RE = re.compile(
    r"(?<![a-z0-9])(?:prompt injection|privilege escalation|security advisory|vulnerability)(?![a-z0-9])",
    re.IGNORECASE,
)
NOISE_PRERELEASE_RE = re.compile(
    r"(?:^|[-._/\s])(?:nightly|bleeding|canary|alpha\.\d+|dev\.\d+|snapshot)(?:$|[-._/\s])",
    re.IGNORECASE,
)

AI_FILTER_KEYWORDS: tuple[str, ...] = scan_aihot.TOOL_KEYWORDS + (
    "llm",
    "gemini",
    "claude",
    "openai",
    "gpt-",
    "deepseek",
    "qwen",
    "agent",
    "ai ",
    "model",
    "reasoning",
    "inference",
    "token",
    "embedding",
    "rag",
    "coding",
    "cli",
    "sdk",
    "api",
)

UTM_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "ref",
    "source",
}


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def parse_any_datetime(raw: str | None) -> datetime | None:
    if not raw:
        return None
    s = raw.strip()
    if not s:
        return None
    iso = scan_aihot._parse_iso_utc(s)
    if iso is not None:
        return iso
    try:
        dt = email.utils.parsedate_to_datetime(s)
        if dt is not None:
            return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        pass
    return None


def strip_html(raw: str | None, max_len: int = 280) -> str:
    if not raw:
        return ""
    text = re.sub(r"<[^>]+>", " ", raw)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_len:
        return text[: max_len - 1].rstrip() + "…"
    return text


def normalize_url(url: str | None) -> str:
    if not url:
        return ""
    raw = url.strip()
    try:
        parts = urllib.parse.urlsplit(raw)
        if not parts.scheme or not parts.netloc:
            return raw
        qs = [
            (k, v)
            for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=False)
            if k.lower() not in UTM_PARAMS
        ]
        norm_path = parts.path.rstrip("/") or "/"
        return urllib.parse.urlunsplit(
            (
                parts.scheme.lower(),
                parts.netloc.lower(),
                norm_path,
                urllib.parse.urlencode(qs),
                "",
            )
        )
    except ValueError:
        return raw


def make_item_key(url: str, title: str, channel: str) -> str:
    norm = normalize_url(url)
    if norm:
        return f"url:{hashlib.sha1(norm.encode('utf-8')).hexdigest()[:16]}"
    norm_title = re.sub(r"\W+", "", title.lower())[:120]
    return f"{channel}:{hashlib.sha1(norm_title.encode('utf-8')).hexdigest()[:16]}"


def http_get_bytes(url: str, *, timeout: int = 18, max_bytes: int = MAX_FEED_BYTES) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json, application/atom+xml, application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
            "Accept-Encoding": "gzip",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                chunks.append(chunk[: max(0, max_bytes - (total - len(chunk)))])
                break
            chunks.append(chunk)
        raw = b"".join(chunks)
        encoding = (resp.headers.get("Content-Encoding") or "").lower()
        if "gzip" in encoding or raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
        return raw


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def parse_feed_xml(raw_bytes: bytes, *, max_entries: int = 40) -> list[dict[str, str]]:
    """Parse Atom 1.0 and RSS 2.0 feeds into uniform entry dicts."""
    text = raw_bytes.decode("utf-8", errors="replace").lstrip("\ufeff \t\r\n")
    if not text.startswith("<"):
        raise ValueError("Response is not XML")
    root = ET.fromstring(text)
    root_name = _local_name(root.tag).lower()
    entries: list[dict[str, str]] = []

    if root_name == "feed":
        for child in root:
            if _local_name(child.tag).lower() != "entry":
                continue
            title = link = published = summary = entry_id = ""
            for el in child:
                name = _local_name(el.tag).lower()
                if name == "title" and el.text:
                    title = el.text.strip()
                elif name == "id" and el.text:
                    entry_id = el.text.strip()
                elif name == "link":
                    href = (el.attrib.get("href") or "").strip()
                    rel = (el.attrib.get("rel") or "alternate").strip().lower()
                    if href and (not link or rel == "alternate"):
                        link = href
                elif name in ("published", "updated") and el.text:
                    if not published or name == "published":
                        published = el.text.strip()
                elif name in ("summary", "content") and el.text and not summary:
                    summary = el.text.strip()
            if title or link:
                entries.append(
                    {
                        "id": entry_id or link or title,
                        "title": strip_html(title, 200),
                        "url": link,
                        "publishedAt": published,
                        "summary": strip_html(summary, 280),
                    }
                )
            if len(entries) >= max_entries:
                break
    elif root_name in ("rss", "rdf"):
        channel = next((c for c in root if _local_name(c.tag).lower() == "channel"), None)
        container = channel if channel is not None else root
        for item in container:
            if _local_name(item.tag).lower() != "item":
                continue
            title = link = published = summary = guid = ""
            for el in item:
                name = _local_name(el.tag).lower()
                if name == "title" and el.text:
                    title = el.text.strip()
                elif name == "link" and el.text:
                    link = el.text.strip()
                elif name == "guid" and el.text:
                    guid = el.text.strip()
                elif name in ("pubdate", "date", "published", "updated") and el.text and not published:
                    published = el.text.strip()
                elif name in ("description", "encoded", "summary") and el.text and not summary:
                    summary = el.text.strip()
            if title or link:
                entries.append(
                    {
                        "id": guid or link or title,
                        "title": strip_html(title, 200),
                        "url": link,
                        "publishedAt": published,
                        "summary": strip_html(summary, 280),
                    }
                )
            if len(entries) >= max_entries:
                break
    else:
        raise ValueError(f"Unsupported XML root <{root_name}>")

    return entries


def is_ai_relevant(text: str) -> list[str]:
    lower = text.lower()
    hits: list[str] = []
    for kw in AI_FILTER_KEYWORDS:
        token = kw.strip()
        if len(token) <= 3 and token.isascii():
            if re.search(rf"(?<![a-z0-9]){re.escape(token)}(?![a-z0-9])", lower):
                hits.append(token)
        elif kw in lower:
            hits.append(token)
    return hits


def classify_security_signal(text: str, *, is_release_note: bool = False) -> tuple[bool, str]:
    """Return (is_security_alert, severity) using word boundaries and tiered rules."""
    if not text:
        return False, ""
    if SECURITY_ID_RE.search(text):
        return True, "high"
    if SECURITY_STRONG_RE.search(text):
        return True, "high"
    if not is_release_note and SECURITY_ADVISORY_RE.search(text):
        return True, "medium"
    return False, ""


def extract_security_ids(text: str) -> set[str]:
    return {m.group(0).upper() for m in SECURITY_ID_RE.finditer(text or "")}


def has_security_signal(text: str, *, is_release_note: bool = False) -> bool:
    is_sec, _ = classify_security_signal(text, is_release_note=is_release_note)
    return is_sec


def collect_aihot(
    cfg: dict[str, Any],
    since_dt: datetime,
    guides: list[dict[str, str]],
) -> tuple[list[dict[str, Any]], dict[str, Any], str | None]:
    if not cfg.get("enabled", True):
        return [], {"channel": "aihot", "status": "disabled", "fetched": 0, "kept": 0}, None
    try:
        items = scan_aihot.fetch_items(
            mode=cfg.get("mode", "all"),
            window=cfg.get("window", "7d"),
            since_dt=since_dt,
            page_size=int(cfg.get("pageSize", 50)),
            max_pages=int(cfg.get("maxPages", 20)),
        )
        newest_ts: str | None = None
        valid_dts = [
            dt
            for i in items
            if (dt := parse_any_datetime(i.get("discoveredAt") or i.get("publishedAt"))) is not None
        ]
        if valid_dts:
            newest_ts = max(valid_dts).astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")

        min_score = int(cfg.get("minScore", 0))
        out: list[dict[str, Any]] = []
        for item in items:
            score = int(item.get("score") or 0)
            if score < min_score:
                continue
            blob = " ".join(
                str(item.get(k) or "") for k in ("title", "originalTitle", "summary", "category")
            )
            matched = scan_aihot._match_text_to_guides(blob, guides)
            kws = scan_aihot._relevance_hits(blob)
            sec, sev = classify_security_signal(blob, is_release_note=False)
            if not matched and not kws and not sec:
                continue
            orig_url = (item.get("links") or {}).get("original") or ""
            aihot_url = (item.get("links") or {}).get("aihot") or ""
            out.append(
                {
                    "channel": "aihot",
                    "source": f"AIHOT/{(item.get('source') or {}).get('name') or item.get('category') or 'news'}",
                    "title": item.get("title") or item.get("originalTitle") or "",
                    "url": orig_url or aihot_url,
                    "extraUrl": aihot_url if orig_url and aihot_url else "",
                    "publishedAt": item.get("discoveredAt") or item.get("publishedAt") or "",
                    "summary": strip_html(item.get("summary") or "", 280),
                    "score": score,
                    "severity": sev,
                    "matchedGuides": matched,
                    "keywords": kws[:6],
                    "isSecurity": sec,
                }
            )
        return out, {"channel": "aihot", "status": "ok", "fetched": len(items), "kept": len(out)}, newest_ts
    except Exception as exc:
        return [], {"channel": "aihot", "status": "error", "fetched": 0, "kept": 0, "error": str(exc)}, None


def _fetch_single_gh_release(entry: dict[str, str], since_dt: datetime) -> tuple[list[dict[str, Any]], str | None]:
    repo = entry["repo"]
    guide = entry["guide"]
    label = entry.get("label") or repo
    url = f"https://github.com/{repo}/releases.atom"
    try:
        raw = http_get_bytes(url, timeout=16, max_bytes=MAX_FEED_BYTES)
        parsed = parse_feed_xml(raw, max_entries=25)
        recent: list[tuple[datetime | None, dict[str, str]]] = []
        for item in parsed:
            dt = parse_any_datetime(item["publishedAt"])
            if dt and dt < since_dt:
                continue
            recent.append((dt, item))
        if not recent:
            return [], None

        recent.sort(key=lambda pair: pair[0] or datetime.min.replace(tzinfo=timezone.utc), reverse=True)

        security_items: list[dict[str, Any]] = []
        normal_items: list[tuple[datetime | None, dict[str, str]]] = []
        prerelease_skipped = 0

        for dt, item in recent:
            blob = f"{label} {repo} {item['title']} {item['summary']}"
            sec, sev = classify_security_signal(blob, is_release_note=True)
            if sec:
                security_items.append(
                    {
                        "channel": "github_releases",
                        "repo": repo,
                        "source": f"GitHub Releases ({repo})",
                        "title": f"{label} 发布 {item['title']}".strip(),
                        "url": item["url"] or f"https://github.com/{repo}/releases",
                        "extraUrl": "",
                        "publishedAt": dt.isoformat(timespec="seconds").replace("+00:00", "Z") if dt else item["publishedAt"],
                        "summary": item["summary"],
                        "score": 95,
                        "severity": sev,
                        "matchedGuides": [guide],
                        "keywords": [repo.split("/")[-1].lower()],
                        "isSecurity": True,
                    }
                )
            elif NOISE_PRERELEASE_RE.search(item["title"]):
                prerelease_skipped += 1
            else:
                normal_items.append((dt, item))

        results = list(security_items)
        if len(normal_items) == 1:
            dt, item = normal_items[0]
            results.append(
                {
                    "channel": "github_releases",
                    "repo": repo,
                    "source": f"GitHub Releases ({repo})",
                    "title": f"{label} 发布 {item['title']}".strip(),
                    "url": item["url"] or f"https://github.com/{repo}/releases",
                    "extraUrl": "",
                    "publishedAt": dt.isoformat(timespec="seconds").replace("+00:00", "Z") if dt else item["publishedAt"],
                    "summary": item["summary"],
                    "score": 90,
                    "severity": "",
                    "matchedGuides": [guide],
                    "keywords": [repo.split("/")[-1].lower()],
                    "isSecurity": False,
                }
            )
        elif len(normal_items) > 1:
            # Aggregate bursts from monorepos/high-frequency repos into 1 high-signal entry
            latest_dt, latest = normal_items[0]
            other_tags = [it["title"] for _, it in normal_items[1:5]]
            snippets = [it["summary"] for _, it in normal_items[:3] if it["summary"]]
            merged_summary = f"窗口内共发布 {len(normal_items)} 个正式版（另含: {', '.join(other_tags)}）。最新要点: {' | '.join(snippets)}"
            results.append(
                {
                    "channel": "github_releases",
                    "repo": repo,
                    "source": f"GitHub Releases ({repo})",
                    "title": f"{label} 连续发布 {len(normal_items)} 个版本（最新 {latest['title']}）",
                    "url": latest["url"] or f"https://github.com/{repo}/releases",
                    "extraUrl": f"https://github.com/{repo}/releases",
                    "publishedAt": latest_dt.isoformat(timespec="seconds").replace("+00:00", "Z") if latest_dt else latest["publishedAt"],
                    "summary": merged_summary[:320],
                    "score": 92,
                    "severity": "",
                    "matchedGuides": [guide],
                    "keywords": [repo.split("/")[-1].lower()],
                    "isSecurity": False,
                    "releaseCount": len(normal_items),
                }
            )
        elif not results and prerelease_skipped > 0:
            # Only noisy nightly/alpha builds; omit from normal alerts
            return [], None

        return results, None
    except Exception as exc:
        return [], f"{repo}: {type(exc).__name__}: {exc}"


def collect_github_releases(
    repos: list[dict[str, str]],
    since_dt: datetime,
    *,
    max_workers: int = 8,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not repos:
        return [], {"channel": "github_releases", "status": "disabled", "kept": 0}
    collected: list[dict[str, Any]] = []
    errors: list[str] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = [pool.submit(_fetch_single_gh_release, r, since_dt) for r in repos]
        for fut in concurrent.futures.as_completed(futs):
            items, err = fut.result()
            collected.extend(items)
            if err:
                errors.append(err)
    status = "ok" if not errors else ("partial" if len(errors) < len(repos) else "error")
    health: dict[str, Any] = {
        "channel": "github_releases",
        "status": status,
        "repos": len(repos),
        "failed": len(errors),
        "kept": len(collected),
    }
    if errors:
        health["sampleErrors"] = errors[:5]
    return collected, health


def _fetch_single_feed(
    feed: dict[str, Any],
    since_dt: datetime,
    guides: list[dict[str, str]],
    channel_name: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    url = feed["url"]
    name = feed.get("name") or feed.get("id") or url
    filter_ai = bool(feed.get("filterAiOnly", False))
    try:
        raw = http_get_bytes(url, timeout=16, max_bytes=MAX_FEED_BYTES)
        parsed = parse_feed_xml(raw, max_entries=30)
        kept: list[dict[str, Any]] = []
        for item in parsed:
            dt = parse_any_datetime(item["publishedAt"])
            if dt and dt < since_dt:
                continue
            blob = f"{name} {item['title']} {item['summary']}"
            matched = scan_aihot._match_text_to_guides(blob, guides)
            kws = is_ai_relevant(blob)
            sec, sev = classify_security_signal(blob, is_release_note=False)
            if filter_ai and not matched and not kws and not sec:
                continue
            kept.append(
                {
                    "channel": channel_name,
                    "source": name,
                    "title": item["title"],
                    "url": item["url"] or url,
                    "extraUrl": "",
                    "publishedAt": dt.isoformat(timespec="seconds").replace("+00:00", "Z") if dt else item["publishedAt"],
                    "summary": item["summary"],
                    "score": 85 if channel_name == "official_feeds" else 60,
                    "severity": sev,
                    "matchedGuides": matched,
                    "keywords": kws[:6],
                    "isSecurity": sec,
                }
            )
        return kept, {"id": feed.get("id", name), "name": name, "status": "ok", "kept": len(kept)}
    except urllib.error.HTTPError as exc:
        return [], {"id": feed.get("id", name), "name": name, "status": f"http_{exc.code}", "kept": 0}
    except Exception as exc:
        return [], {"id": feed.get("id", name), "name": name, "status": f"error:{type(exc).__name__}", "kept": 0}


def collect_official_feeds(
    feeds: list[dict[str, Any]],
    since_dt: datetime,
    guides: list[dict[str, str]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not feeds:
        return [], {"channel": "official_feeds", "status": "disabled", "kept": 0}
    collected: list[dict[str, Any]] = []
    details: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futs = [pool.submit(_fetch_single_feed, f, since_dt, guides, "official_feeds") for f in feeds]
        for fut in concurrent.futures.as_completed(futs):
            items, info = fut.result()
            collected.extend(items)
            details.append(info)
    ok_count = sum(1 for d in details if d["status"] == "ok")
    status = "ok" if ok_count == len(feeds) else ("partial" if ok_count > 0 else "error")
    return collected, {
        "channel": "official_feeds",
        "status": status,
        "sources": len(feeds),
        "ok": ok_count,
        "kept": len(collected),
        "details": details,
    }


def collect_security_advisories(
    cfg: dict[str, Any],
    since_dt: datetime,
    guides: list[dict[str, str]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not cfg.get("enabled", True):
        return [], {"channel": "security_ghsa", "status": "disabled", "kept": 0}
    base_url = cfg.get("ghsaApiUrl") or "https://api.github.com/advisories"
    per_page = int(cfg.get("perPage", 60))
    max_pages = max(1, int(cfg.get("maxPages", 2)))
    allowed_sev = {s.lower() for s in (cfg.get("minSeverities") or ["critical", "high", "medium"])}
    eco_kws = [k.lower() for k in (cfg.get("ecosystemKeywords") or [])]

    try:
        kept: list[dict[str, Any]] = []
        total_fetched = 0
        seen_ids: set[str] = set()
        for page in range(1, max_pages + 1):
            params = {
                "per_page": str(per_page),
                "page": str(page),
                "sort": "published",
                "direction": "desc",
            }
            url = f"{base_url}?{urllib.parse.urlencode(params)}"
            raw = http_get_bytes(url, timeout=18)
            payload = json.loads(raw.decode("utf-8"))
            if not isinstance(payload, list):
                raise ValueError("Expected list from GHSA API")
            if not payload:
                break
            total_fetched += len(payload)
            page_all_older = True
            for adv in payload:
                ghsa_id = str(adv.get("ghsa_id") or "")
                if ghsa_id and ghsa_id in seen_ids:
                    continue
                pub_raw = adv.get("published_at") or adv.get("updated_at") or ""
                dt = parse_any_datetime(pub_raw)
                if dt and dt < since_dt:
                    continue
                page_all_older = False
                if ghsa_id:
                    seen_ids.add(ghsa_id)
                sev = str(adv.get("severity") or "").lower()
                if allowed_sev and sev not in allowed_sev:
                    continue
                pkgs = []
                for v in adv.get("vulnerabilities") or []:
                    pkg = (v.get("package") or {}).get("name")
                    eco = (v.get("package") or {}).get("ecosystem")
                    if pkg:
                        pkgs.append(f"{eco}:{pkg}" if eco else str(pkg))
                summary = str(adv.get("summary") or "")
                desc = strip_html(adv.get("description") or "", 260)
                cve_id = str(adv.get("cve_id") or "")
                blob = " ".join([ghsa_id, cve_id, summary, desc, " ".join(pkgs)])
                matched = scan_aihot._match_text_to_guides(blob, guides)
                lower_blob = blob.lower()
                eco_hits = [
                    kw
                    for kw in eco_kws
                    if (
                        re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", lower_blob)
                        if len(kw) <= 3
                        else kw in lower_blob
                    )
                ]
                if not matched and not eco_hits:
                    continue
                id_tag = f"{cve_id} / {ghsa_id}" if cve_id else ghsa_id
                kept.append(
                    {
                        "channel": "security_ghsa",
                        "source": f"GHSA ({sev.upper()})",
                        "title": f"[{id_tag}] {summary}".strip(),
                        "url": adv.get("html_url") or "",
                        "extraUrl": "",
                        "publishedAt": dt.isoformat(timespec="seconds").replace("+00:00", "Z") if dt else pub_raw,
                        "summary": f"影响包: {', '.join(pkgs[:4])} | {desc}" if pkgs else desc,
                        "score": 100 if sev == "critical" else (95 if sev == "high" else 80),
                        "severity": sev,
                        "matchedGuides": matched,
                        "keywords": eco_hits[:6],
                        "isSecurity": True,
                    }
                )
            if page_all_older or len(payload) < per_page:
                break
        return kept, {"channel": "security_ghsa", "status": "ok", "fetched": total_fetched, "kept": len(kept)}
    except Exception as exc:
        return [], {"channel": "security_ghsa", "status": "error", "kept": 0, "error": str(exc)}


def collect_hacker_news(
    cfg: dict[str, Any],
    since_dt: datetime,
    guides: list[dict[str, str]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not cfg.get("enabled", True):
        return [], {"channel": "hacker_news", "status": "disabled", "kept": 0}
    api_url = cfg.get("apiUrl") or "https://hn.algolia.com/api/v1/search_by_date"
    min_points = int(cfg.get("minPoints", 50))
    hits_per_page = int(cfg.get("hitsPerPage", 60))
    since_epoch = int(since_dt.timestamp())
    params = {
        "tags": "story",
        "numericFilters": f"points>{min_points},created_at_i>{since_epoch}",
        "hitsPerPage": str(hits_per_page),
    }
    url = f"{api_url}?{urllib.parse.urlencode(params)}"
    try:
        raw = http_get_bytes(url, timeout=16)
        payload = json.loads(raw.decode("utf-8"))
        hits = payload.get("hits") or []
        kept: list[dict[str, Any]] = []
        for h in hits:
            title = str(h.get("title") or "").strip()
            story_url = str(h.get("url") or "").strip()
            obj_id = str(h.get("objectID") or "")
            hn_url = f"https://news.ycombinator.com/item?id={obj_id}" if obj_id else ""
            points = int(h.get("points") or 0)
            comments = int(h.get("num_comments") or 0)
            blob = f"{title} {story_url}"
            matched = scan_aihot._match_text_to_guides(blob, guides)
            kws = scan_aihot._relevance_hits(blob)
            sec, sev = classify_security_signal(blob, is_release_note=False)
            if not matched and not kws and not sec:
                continue
            kept.append(
                {
                    "channel": "hacker_news",
                    "source": f"Hacker News ({points}pts/{comments}c)",
                    "title": title,
                    "url": story_url or hn_url,
                    "extraUrl": hn_url if story_url and hn_url else "",
                    "publishedAt": str(h.get("created_at") or ""),
                    "summary": f"HN 热度 {points} 赞 / {comments} 评论",
                    "score": min(100, 50 + points // 10),
                    "severity": sev,
                    "matchedGuides": matched,
                    "keywords": kws[:6],
                    "isSecurity": sec,
                }
            )
        return kept, {"channel": "hacker_news", "status": "ok", "fetched": len(hits), "kept": len(kept)}
    except Exception as exc:
        return [], {"channel": "hacker_news", "status": "error", "kept": 0, "error": str(exc)}


def collect_github_trending(
    cfg: dict[str, Any],
    known_repos: set[str],
    guides: list[dict[str, str]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not cfg.get("enabled", True):
        return [], {"channel": "github_trending", "status": "disabled", "kept": 0}
    api_url = cfg.get("apiUrl") or "https://api.github.com/search/repositories"
    lookback_days = int(cfg.get("lookbackDays", 14))
    min_stars = int(cfg.get("minStars", 150))
    per_page = int(cfg.get("perPage", 20))
    queries = cfg.get("queries") or []
    cutoff_date = (now_utc() - timedelta(days=lookback_days)).strftime("%Y-%m-%d")

    kept: list[dict[str, Any]] = []
    seen_repos: set[str] = set()
    errors: list[str] = []
    for idx, q_base in enumerate(queries):
        if idx > 0:
            time.sleep(1.2)
        q = f"{q_base} created:>{cutoff_date} stars:>={min_stars}"
        url = f"{api_url}?{urllib.parse.urlencode({'q': q, 'sort': 'stars', 'order': 'desc', 'per_page': str(per_page)})}"
        try:
            raw = http_get_bytes(url, timeout=16)
            payload = json.loads(raw.decode("utf-8"))
            for repo in payload.get("items") or []:
                full_name = str(repo.get("full_name") or "")
                low = full_name.lower()
                if not full_name or low in seen_repos or low in known_repos:
                    continue
                seen_repos.add(low)
                stars = int(repo.get("stargazers_count") or 0)
                desc = strip_html(repo.get("description") or "", 240)
                topics = repo.get("topics") or []
                blob = f"{full_name} {desc} {' '.join(topics)}"
                matched = scan_aihot._match_text_to_guides(blob, guides)
                kws = is_ai_relevant(blob)
                kept.append(
                    {
                        "channel": "github_trending",
                        "source": f"GitHub 新锐 (★{stars})",
                        "title": f"{full_name} (★{stars}) — {desc[:90]}".rstrip(" —"),
                        "url": repo.get("html_url") or f"https://github.com/{full_name}",
                        "extraUrl": "",
                        "publishedAt": str(repo.get("created_at") or ""),
                        "summary": f"语言: {repo.get('language') or '未知'} | Stars: {stars} | {desc}",
                        "score": min(95, 55 + stars // 50),
                        "severity": "",
                        "matchedGuides": matched,
                        "keywords": kws[:6],
                        "isSecurity": False,
                    }
                )
        except Exception as exc:
            errors.append(f"{type(exc).__name__}: {exc}")

    if errors:
        status = "partial" if kept else "error"
    else:
        status = "ok" if kept else "empty"
    health: dict[str, Any] = {"channel": "github_trending", "status": status, "kept": len(kept)}
    if errors:
        health["errors"] = errors[:3]
    return kept, health


def collect_reddit_optional(
    cfg: dict[str, Any],
    since_dt: datetime,
    guides: list[dict[str, str]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not cfg.get("enabled", False):
        return [], {"channel": "reddit_rss", "status": "disabled", "kept": 0}
    feeds = cfg.get("feeds") or []
    collected: list[dict[str, Any]] = []
    details: list[dict[str, Any]] = []
    for f in feeds:
        items, info = _fetch_single_feed(f, since_dt, guides, "reddit_rss")
        collected.extend(items)
        details.append(info)
    ok_count = sum(1 for d in details if d["status"] == "ok")
    if ok_count == len(feeds) and feeds:
        status = "ok"
    elif ok_count > 0:
        status = "partial"
    else:
        status = "skipped_rate_limited" if cfg.get("optional", True) else "error"
    return collected, {
        "channel": "reddit_rss",
        "status": status,
        "optional": bool(cfg.get("optional", True)),
        "kept": len(collected),
        "details": details,
    }
