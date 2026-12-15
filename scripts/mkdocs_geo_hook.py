"""MkDocs build hook: annotate GEO direct-answer paragraphs and document update dates."""

from __future__ import annotations

import datetime
import html as html_lib
import re

DIRECT_ANSWER_P_RE = re.compile(r"<p>(\s*<strong>直接回答[：:])")
H1_CLOSE_RE = re.compile(r"</h1>", re.IGNORECASE)
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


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


def on_page_content(html: str, page=None, **kwargs) -> str:
    """Attach data-direct-answer and optional right-aligned last_updated date under H1."""
    html = DIRECT_ANSWER_P_RE.sub(r'<p data-direct-answer="true">\1', html, count=1)

    meta = getattr(page, "meta", None) if page is not None else None
    if isinstance(meta, dict) and "yh-doc-updated" not in html:
        updated = _normalize_date(meta.get("last_updated"))
        if updated:
            safe_date = html_lib.escape(updated, quote=True)
            badge = (
                f'</h1>\n<p class="yh-doc-updated">'
                f'最近更新：<time datetime="{safe_date}">{safe_date}</time></p>'
            )
            html = H1_CLOSE_RE.sub(badge, html, count=1)

    return html
