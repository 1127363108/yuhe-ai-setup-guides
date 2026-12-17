"""MkDocs build hook: GEO direct-answer card, doc meta bar, static Copy Markdown, and llms.txt."""

from __future__ import annotations

import datetime
import html as html_lib
import json
from pathlib import Path
import re

DIRECT_ANSWER_P_RE = re.compile(r"<p>(\s*<strong>直接回答[：:])")
H1_CLOSE_RE = re.compile(r"</h1>", re.IGNORECASE)
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
GFM_ALERT_TOKEN_RE = re.compile(r"\[!(?:NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]", re.I)

EXCLUDED_META_BAR_SRCS = {"index.md", "404.md"}

_NAV_SNAPSHOT: list[object] = []
_PAGE_RECORDS: dict[str, dict[str, str]] = {}
_PAGE_RAW_MD: dict[str, str] = {}


def _normalize_date(raw: object) -> str | None:
    """Normalize frontmatter date values (datetime.date or YYYY-MM-DD str)."""
    if isinstance(raw, datetime.datetime):
        return raw.date().isoformat()
    if isinstance(raw, datetime.date):
        return raw.isoformat()
    if isinstance(raw, str):
        text = raw.strip()
        if ISO_DATE_RE.match(text):
            try:
                return datetime.date.fromisoformat(text).isoformat()
            except ValueError:
                return None
    return None


def _clean_meta_str(raw: object, max_len: int = 80) -> str | None:
    """Return trimmed plain string metadata capped at max_len."""
    if not isinstance(raw, str):
        return None
    text = " ".join(raw.split()).strip()
    if not text:
        return None
    return text[:max_len]


def _encode_script_payload(raw_md: str) -> str:
    """Encode raw Markdown as HTML-safe JSON for static <script type='application/json'> embedding."""
    encoded = json.dumps(raw_md, ensure_ascii=False).replace("<", r"\u003c")
    return GFM_ALERT_TOKEN_RE.sub(lambda m: r"\u005b" + m.group(0)[1:], encoded)


def on_config(config, **kwargs):
    """Reset per-build hook caches before building the site."""
    _NAV_SNAPSHOT.clear()
    _PAGE_RECORDS.clear()
    _PAGE_RAW_MD.clear()
    return config


def on_nav(nav, config=None, files=None, **kwargs):
    """Capture top-level navigation structure for structured llms.txt generation."""
    _NAV_SNAPSHOT.clear()
    _NAV_SNAPSHOT.extend(nav.items)
    return nav


def on_page_markdown(markdown: str, page=None, config=None, files=None, **kwargs) -> str:
    """Record clean markdown and metadata for Copy Markdown and llms.txt."""
    if page is not None and getattr(page, "file", None) is not None:
        src_path = page.file.src_path.replace("\\", "/")
        clean_md = markdown.replace("\r\n", "\n").strip() + "\n"
        _PAGE_RAW_MD[src_path] = clean_md

        meta = getattr(page, "meta", None)
        desc = ""
        if isinstance(meta, dict):
            desc = _clean_meta_str(meta.get("description"), max_len=180) or ""
        _PAGE_RECORDS[src_path] = {
            "title": str(getattr(page, "title", "") or src_path),
            "url": str(getattr(page, "url", "") or ""),
            "description": desc,
        }
    return markdown


def _build_meta_bar(meta: dict[str, object], include_copy_md: bool) -> str:
    """Build optional document meta bar beneath H1 while keeping .yh-doc-updated compatibility."""
    pills: list[str] = []
    updated = _normalize_date(meta.get("last_updated"))
    applies_to = _clean_meta_str(meta.get("applies_to"), max_len=64)
    reading_time = _clean_meta_str(meta.get("reading_time"), max_len=32)
    rollback_level = _clean_meta_str(meta.get("rollback_level"), max_len=48)

    if applies_to:
        pills.append(
            f'<span class="yh-meta-pill">适用版本：{html_lib.escape(applies_to)}</span>'
        )
    if reading_time:
        pills.append(
            f'<span class="yh-meta-pill">预计用时：{html_lib.escape(reading_time)}</span>'
        )
    if rollback_level:
        pills.append(
            f'<span class="yh-meta-pill yh-meta-pill--safe">回滚难度：{html_lib.escape(rollback_level)}</span>'
        )
    if updated:
        safe_date = html_lib.escape(updated, quote=True)
        pills.append(
            f'<p class="yh-doc-updated">'
            f'最近更新：<time datetime="{safe_date}">{safe_date}</time></p>'
        )

    if not pills and not include_copy_md:
        return ""

    pills_html = (
        f'<div class="yh-doc-meta-pills">{"".join(pills)}</div>'
        if pills
        else '<div class="yh-doc-meta-pills"></div>'
    )
    btn_html = (
        '<button type="button" class="yh-copy-md-btn" data-copy-md="true" '
        'title="复制本页纯 Markdown（可直接粘贴给 AI 助手阅读）" '
        'aria-label="复制本页 Markdown（给 AI 阅读）">复制 Markdown</button>'
        if include_copy_md
        else ""
    )
    return f'<div class="yh-doc-meta-bar">{pills_html}{btn_html}</div>'


def on_page_content(html: str, page=None, **kwargs) -> str:
    """Attach data-direct-answer, doc meta bar, and static embedded Markdown payload."""
    html = DIRECT_ANSWER_P_RE.sub(r'<p data-direct-answer="true">\1', html, count=1)

    src_path = ""
    if page is not None and getattr(page, "file", None) is not None:
        src_path = page.file.src_path.replace("\\", "/")

    meta = getattr(page, "meta", None) if page is not None else None
    meta_dict = meta if isinstance(meta, dict) else {}
    include_copy_md = bool(src_path and src_path not in EXCLUDED_META_BAR_SRCS and src_path in _PAGE_RAW_MD)

    if "yh-doc-meta-bar" not in html and "yh-doc-updated" not in html:
        bar = _build_meta_bar(meta_dict, include_copy_md=include_copy_md)
        if bar:
            html = H1_CLOSE_RE.sub(lambda m: f"{m.group(0)}\n{bar}", html, count=1)

    if include_copy_md and 'class="yh-page-md"' not in html:
        payload = _encode_script_payload(_PAGE_RAW_MD[src_path])
        html = f'{html}\n<script type="application/json" class="yh-page-md">{payload}</script>'

    return html


def _iter_nav_entries(items: list[object], section_title: str = ""):
    """Yield (section_title, title, src_path) tuples from MkDocs nav tree."""
    for item in items:
        if getattr(item, "is_section", False):
            sub_title = str(getattr(item, "title", "") or section_title)
            yield from _iter_nav_entries(getattr(item, "children", []) or [], sub_title)
        elif getattr(item, "is_page", False) and getattr(item, "file", None) is not None:
            src_path = item.file.src_path.replace("\\", "/")
            title = str(getattr(item, "title", "") or src_path)
            yield (section_title or "导航入口", title, src_path)


def on_post_build(config, **kwargs) -> None:
    """Generate /guides/llms.txt according to llmstxt.org conventions."""
    site_dir = Path(config["site_dir"])
    site_url = str(config.get("site_url") or "https://www.yuhe.win/guides/").rstrip("/") + "/"

    lines: list[str] = [
        "# 雨禾 AI · 工具配置教程",
        "",
        f"> {config.get('site_description', '')}",
        "",
        "## 接入地址与官方入口",
        "",
        "- 国内直连主力：`https://api.yuhe.win`（OpenAI 兼容客户端通常填 `https://api.yuhe.win/v1`，Anthropic Messages 填根路径；部分自动拼接路径的工具如 Tokedex 上游不加 `/v1`，以各篇教程为准）",
        "- 海外 / 代理加速：`https://cf.yuhe.win`（协议与模型列表与国内直连线路一致）",
        "- 控制台与 API Key 管理：https://www.yuhe.win/keys",
        "- 模型广场与实时倍率：https://www.yuhe.win/model-plaza",
        f"- 在线文档站首页：{site_url}",
        "",
    ]

    grouped: dict[str, list[tuple[str, str, str]]] = {}
    seen_srcs: set[str] = set()
    for sec, nav_title, src_path in _iter_nav_entries(_NAV_SNAPSHOT):
        if src_path in EXCLUDED_META_BAR_SRCS or src_path in seen_srcs:
            continue
        rec = _PAGE_RECORDS.get(src_path)
        if not rec:
            continue
        seen_srcs.add(src_path)
        page_url = site_url + rec["url"].lstrip("/")
        display_title = nav_title or rec["title"]
        desc = rec["description"]
        grouped.setdefault(sec, []).append((display_title, page_url, desc))

    for sec, entries in grouped.items():
        lines.append(f"## {sec}")
        lines.append("")
        for title, url, desc in entries:
            if desc:
                lines.append(f"- [{title}]({url}): {desc}")
            else:
                lines.append(f"- [{title}]({url})")
        lines.append("")

    llms_path = site_dir / "llms.txt"
    llms_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8", newline="\n")
