#!/usr/bin/env python3
"""Incremental AIHOT (/api/v1/items) scanner for yuhe-ai-setup-guides.

Internal editorial helper: fetches recent AI news via AIHOT's official
anonymous read-only JSON API (gzip-compressed, cursor-paginated), matches
items against existing local guides under `guides/`, and outputs a concise
Markdown or JSON triage report without needing a browser.
"""

from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

API_BASE = "https://aihot.news/api/v1/items"
USER_AGENT = "aihot-api/2.0.0"
DEFAULT_REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_STATE_FILE = DEFAULT_REPO_ROOT / ".agent-memory" / "aihot-last-scan.json"

# High-signal keywords aligned with yuhe-ai-setup-guides positioning
TOOL_KEYWORDS: tuple[str, ...] = (
    "claude code",
    "codex",
    "opencode",
    "cline",
    "cursor",
    "grok build",
    "antigravity",
    "sakana",
    "cc switch",
    "magpie",
    "tokedex",
    "mcp",
    "a2a",
    "ag-ui",
    "webmcp",
    "skill",
    "agent plugin",
    "sandbox",
    "llama.cpp",
    "llama-server",
    "ollama",
    "vllm",
    "sglang",
    "dify",
    "openclaw",
    "hermes",
    "n8n",
    "litellm",
    "openrouter",
    "vercel ai sdk",
    "langchain",
    "llamaindex",
    "fastmcp",
    "openbot",
    "openguardrail",
    "workbuddy",
    "codebuddy",
    "perplexity",
    "optima",
    "conductor",
    "managed agents",
    "byok",
    "openai compatible",
    "anthropic messages",
    "base url",
    "api gateway",
    "self-host",
    "自托管",
    "开源",
    "沙箱",
    "网关",
    "路由",
    "编码",
    "智能体",
    "权限",
    "蠕虫",
    "收购",
)

# Short/ambiguous slugs excluded from naïve substring match unless whole-word
SHORT_SLUG_MIN_LEN = 4


def _http_get_json(url: str, timeout: int = 20, max_retries: int = 2) -> dict[str, Any]:
    headers = {
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "User-Agent": USER_AGENT,
    }
    req = urllib.request.Request(url, headers=headers, method="GET")
    for attempt in range(max_retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                encoding = (resp.headers.get("Content-Encoding") or "").lower()
                if "gzip" in encoding or raw[:2] == b"\x1f\x8b":
                    raw = gzip.decompress(raw)
                payload = json.loads(raw.decode("utf-8"))
                if not isinstance(payload, dict):
                    raise ValueError(f"Expected JSON object from {url}, got {type(payload).__name__}")
                return payload
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < max_retries:
                retry_after = exc.headers.get("Retry-After")
                wait_sec = int(retry_after) if retry_after and retry_after.isdigit() else 5
                time.sleep(min(wait_sec, 30))
                continue
            if 500 <= exc.code < 600 and attempt < max_retries:
                time.sleep(2 * (attempt + 1))
                continue
            raise
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            if isinstance(exc, (urllib.error.URLError, TimeoutError)) and attempt < max_retries:
                time.sleep(2 * (attempt + 1))
                continue
            raise RuntimeError(f"Invalid response from {url}: {exc}") from exc
    raise RuntimeError(f"Failed to fetch {url}")


def load_local_guides(repo_root: Path) -> list[dict[str, str]]:
    """Index local guide slugs and titles for matching."""
    guides_dir = repo_root / "guides"
    entries: list[dict[str, str]] = []
    if not guides_dir.is_dir():
        return entries

    skip_names = {"index.md", "404.md", "README.md", "教程总目录.md"}
    for md in sorted(guides_dir.rglob("*.md")):
        if md.name in skip_names:
            continue
        rel = md.relative_to(guides_dir).as_posix()
        stem = md.stem.lower()
        first_h1 = ""
        try:
            with md.open("r", encoding="utf-8") as fh:
                for _ in range(40):
                    line = fh.readline()
                    if not line:
                        break
                    if line.startswith("# "):
                        first_h1 = line[2:].strip()
                        break
        except OSError:
            pass

        aliases = {stem, stem.replace("-", " ")}
        # Special well-known short tool aliases
        if stem == "codex-cli":
            aliases.update({"codex", "codex cli"})
        elif stem == "llama-cpp-server":
            aliases.update({"llama.cpp", "llama-server"})
        elif stem == "grok-build":
            aliases.add("grok build")
        elif stem == "google-antigravity":
            aliases.add("antigravity")
        elif stem == "hermes-agent":
            aliases.add("hermes")
        elif stem == "vercel-ai-sdk":
            aliases.add("vercel ai sdk")
        elif stem == "agent-skills":
            aliases.update({"agent skills", "agent plugins", "agents.md", "claude.md"})

        entries.append(
            {
                "rel": rel,
                "stem": stem,
                "title": first_h1 or stem,
                "aliases": "|".join(sorted(a for a in aliases if len(a) >= SHORT_SLUG_MIN_LEN or a in {"n8n", "mcp", "a2a", "e2b", "zed"})),
            }
        )
    return entries


def _match_text_to_guides(text: str, guides: list[dict[str, str]]) -> list[str]:
    lower = text.lower()
    hits: list[str] = []
    for g in guides:
        for alias in g["aliases"].split("|"):
            if not alias:
                continue
            if len(alias) <= 4:
                if re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", lower):
                    hits.append(g["rel"])
                    break
            elif alias in lower:
                hits.append(g["rel"])
                break
    return hits


def _relevance_hits(text: str) -> list[str]:
    lower = text.lower()
    matched: list[str] = []
    for kw in TOOL_KEYWORDS:
        if len(kw) <= 3 and kw.isascii():
            if re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", lower):
                matched.append(kw)
        elif kw in lower:
            matched.append(kw)
    return matched


def _parse_iso_utc(raw: str | None) -> datetime | None:
    if not raw:
        return None
    s = raw.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def fetch_items(
    *,
    mode: str = "all",
    window: str = "7d",
    category: str | None = None,
    query: str | None = None,
    since_dt: datetime | None = None,
    page_size: int = 50,
    max_pages: int = 20,
    delay_sec: float = 0.25,
) -> list[dict[str, Any]]:
    collected: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    cursor: str | None = None

    for page_idx in range(max_pages):
        params: dict[str, str] = {
            "mode": mode,
            "window": window,
            "limit": str(page_size),
        }
        if category:
            params["category"] = category
        if query:
            params["q"] = query
        if cursor:
            params["cursor"] = cursor

        url = f"{API_BASE}?{urllib.parse.urlencode(params)}"
        payload = _http_get_json(url)
        items = payload.get("items") or []
        if not items:
            break

        page_has_valid_ts = False
        page_all_older = True
        for item in items:
            iid = str(item.get("id") or "")
            if iid and iid in seen_ids:
                continue
            ts = _parse_iso_utc(item.get("discoveredAt") or item.get("publishedAt"))
            if since_dt and ts:
                page_has_valid_ts = True
                if ts < since_dt:
                    continue
                page_all_older = False
            elif since_dt:
                page_all_older = False
            if iid:
                seen_ids.add(iid)
            collected.append(item)

        page_info = payload.get("page") or {}
        reached_cutoff = bool(since_dt and page_has_valid_ts and page_all_older)
        if reached_cutoff or not page_info.get("hasMore") or not page_info.get("nextCursor"):
            break
        cursor = str(page_info["nextCursor"])
        if page_idx + 1 < max_pages and delay_sec > 0:
            time.sleep(delay_sec)

    return collected


def build_report(
    items: list[dict[str, Any]],
    guides: list[dict[str, str]],
    *,
    min_score: int = 0,
    only_relevant: bool = False,
) -> dict[str, Any]:
    existing_updates: list[dict[str, Any]] = []
    new_candidates: list[dict[str, Any]] = []
    other_items: list[dict[str, Any]] = []

    for item in items:
        score = int(item.get("score") or 0)
        if score < min_score:
            continue
        blob = " ".join(
            str(item.get(k) or "")
            for k in ("title", "originalTitle", "summary", "category")
        )
        matched_guides = _match_text_to_guides(blob, guides)
        kw_hits = _relevance_hits(blob)

        record = {
            "id": item.get("id"),
            "discoveredAt": item.get("discoveredAt"),
            "publishedAt": item.get("publishedAt"),
            "category": item.get("category"),
            "score": score,
            "selected": bool(item.get("selected")),
            "title": item.get("title") or "",
            "originalTitle": item.get("originalTitle") or "",
            "summary": item.get("summary") or "",
            "source": (item.get("source") or {}).get("name") or "",
            "aihotUrl": (item.get("links") or {}).get("aihot") or "",
            "originalUrl": (item.get("links") or {}).get("original") or "",
            "matchedGuides": matched_guides,
            "keywords": kw_hits,
        }

        if matched_guides:
            existing_updates.append(record)
        elif kw_hits:
            new_candidates.append(record)
        elif not only_relevant:
            other_items.append(record)

    return {
        "scannedAtUtc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "totalFetched": len(items),
        "existingGuideHits": len(existing_updates),
        "newToolCandidates": len(new_candidates),
        "otherCount": len(other_items),
        "existingUpdates": existing_updates,
        "newCandidates": new_candidates,
        "others": other_items,
    }


def render_markdown(report: dict[str, Any], limit_per_section: int = 60) -> str:
    lines: list[str] = [
        f"# AIHOT 增量巡检报告（{report['scannedAtUtc']}）",
        "",
        f"- 拉取总量：{report['totalFetched']} 条",
        f"- 命中站内存量教程：{report['existingGuideHits']} 条",
        f"- 站内未收录高相关候选项：{report['newToolCandidates']} 条",
        "",
        "## 一、命中站内存量教程（优先核验是否需要刷新）",
        "",
    ]

    for idx, item in enumerate(report["existingUpdates"][:limit_per_section], 1):
        ts = (item["discoveredAt"] or item["publishedAt"] or "")[:16].replace("T", " ")
        guides_str = ", ".join(f"`{g}`" for g in item["matchedGuides"][:4])
        lines.append(
            f"{idx}. **[{ts}] {item['title']}**（`{item['category']}` · 评分 {item['score']} · 命中 {guides_str}）"
        )
        if item["summary"]:
            lines.append(f"   - 摘要：{item['summary']}")
        lines.append(
            f"   - 链接：[AIHOT]({item['aihotUrl']}) · [原文]({item['originalUrl']})（来源：{item['source']}）"
        )

    lines.extend(["", "## 二、站内未收录高相关候选项（评估是否新建教程）", ""])
    for idx, item in enumerate(report["newCandidates"][:limit_per_section], 1):
        ts = (item["discoveredAt"] or item["publishedAt"] or "")[:16].replace("T", " ")
        kws = ", ".join(item["keywords"][:5])
        lines.append(
            f"{idx}. **[{ts}] {item['title']}**（`{item['category']}` · 评分 {item['score']} · 关键词：{kws}）"
        )
        if item["summary"]:
            lines.append(f"   - 摘要：{item['summary']}")
        lines.append(
            f"   - 链接：[AIHOT]({item['aihotUrl']}) · [原文]({item['originalUrl']})（来源：{item['source']}）"
        )

    return "\n".join(lines) + "\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scan AIHOT /api/v1/items and match against local yuhe-ai-setup-guides."
    )
    parser.add_argument("--mode", choices=("all", "selected"), default="all")
    parser.add_argument("--window", choices=("24h", "7d"), default="7d")
    parser.add_argument(
        "--category",
        choices=("ai-models", "ai-products", "industry", "paper", "tip", "opinion"),
        default=None,
    )
    parser.add_argument("--query", default=None, help="Optional keyword filter")
    parser.add_argument(
        "--since",
        default=None,
        help="ISO date/datetime UTC lower bound (e.g. 2026-12-16 or 2026-12-16T00:00:00Z). Use 'last' to read watermark.",
    )
    parser.add_argument("--min-score", type=int, default=0)
    parser.add_argument("--page-size", type=int, default=50)
    parser.add_argument("--max-pages", type=int, default=15)
    parser.add_argument("--limit-per-section", type=int, default=60)
    parser.add_argument("--only-relevant", action="store_true")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--out", default=None, help="Optional output file path (UTF-8 LF)")
    parser.add_argument(
        "--save-watermark",
        action="store_true",
        help="Save latest discoveredAt timestamp into .agent-memory/aihot-last-scan.json",
    )
    parser.add_argument("--state-file", default=str(DEFAULT_STATE_FILE))
    parser.add_argument("--repo-root", default=str(DEFAULT_REPO_ROOT))
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    repo_root = Path(args.repo_root).resolve()
    state_file = Path(args.state_file)

    since_dt: datetime | None = None
    if args.since == "last":
        if state_file.is_file():
            try:
                state = json.loads(state_file.read_text(encoding="utf-8"))
                since_dt = _parse_iso_utc(state.get("lastDiscoveredAt"))
            except (OSError, json.JSONDecodeError):
                since_dt = None
    elif args.since:
        since_dt = _parse_iso_utc(args.since)
        if since_dt is None:
            print(f"ERROR: invalid --since value: {args.since}", file=sys.stderr)
            return 2

    guides = load_local_guides(repo_root)
    try:
        items = fetch_items(
            mode=args.mode,
            window=args.window,
            category=args.category,
            query=args.query,
            since_dt=since_dt,
            page_size=args.page_size,
            max_pages=args.max_pages,
        )
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    report = build_report(
        items,
        guides,
        min_score=args.min_score,
        only_relevant=args.only_relevant,
    )

    if args.save_watermark and items:
        valid_dts = [
            dt
            for i in items
            if (dt := _parse_iso_utc(i.get("discoveredAt") or i.get("publishedAt"))) is not None
        ]
        if valid_dts:
            newest_dt = max(valid_dts).astimezone(timezone.utc)
            newest = newest_dt.isoformat(timespec="milliseconds").replace("+00:00", "Z")
            state_file.parent.mkdir(parents=True, exist_ok=True)
            state_file.write_text(
                json.dumps(
                    {
                        "lastDiscoveredAt": newest,
                        "savedAtUtc": report["scannedAtUtc"],
                        "totalFetched": report["totalFetched"],
                    },
                    ensure_ascii=False,
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
                newline="\n",
            )

    output_text = (
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        if args.format == "json"
        else render_markdown(report, limit_per_section=args.limit_per_section)
    )

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output_text, encoding="utf-8", newline="\n")
        print(
            f"OK: fetched={report['totalFetched']} existing_hits={report['existingGuideHits']} "
            f"new_candidates={report['newToolCandidates']} -> {out_path}"
        )
    else:
        sys.stdout.buffer.write(output_text.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
