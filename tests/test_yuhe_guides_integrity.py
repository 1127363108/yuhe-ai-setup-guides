from __future__ import annotations

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent

# Encode forbidden terms dynamically so this test file itself does not hold literal competitor tokens.
FORBIDDEN_PATTERNS = [
    ("competitor-brand", re.compile("".join(["nexo", "token"]), re.I)),
    ("upstream-owner", re.compile("".join(["18534", "516725"]), re.I)),
    ("upstream-repo", re.compile("".join(["llm-api-", "setup-guides"]), re.I)),
    ("competitor-cn", re.compile("".join(["纽", "智"]))),
    ("competitor-tool", re.compile("".join(["agent", r"[\s\-]?", "doctor"]), re.I)),
    ("external-traffic", re.compile("".join(["docs-", "traffic", "|", "site-", "traffic"]), re.I)),
    ("competitor-css-var", re.compile("".join(["--ne", "xo-"]), re.I)),
]

BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".woff", ".woff2",
    ".ttf", ".eot", ".zip", ".gz", ".tar", ".pdf", ".exe", ".dll", ".pyc",
}

EXTERNAL_EMBED_RE = re.compile(r"""<(?:script|iframe)\b[^>]*\bsrc=["']https?://([^"']+)["']""", re.I)


def iter_text_files(base: pathlib.Path, include_site: bool = False):
    skip_dirs = {".git", ".venv", "__pycache__", ".pytest_cache"}
    if not include_site:
        skip_dirs.add("site")
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        if any(part in skip_dirs for part in path.parts):
            continue
        if path.suffix.lower() in BINARY_EXTS:
            continue
        yield path


def test_zero_competitor_or_upstream_brand_leaks_in_source():
    violations: list[str] = []
    for path in iter_text_files(ROOT, include_site=False):
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(ROOT).as_posix()
        for label, pat in FORBIDDEN_PATTERNS:
            if pat.search(text):
                violations.append(f"{rel} matched forbidden pattern [{label}]")
    assert not violations, "Found forbidden brand/upstream references in source:\n" + "\n".join(violations[:30])


def test_built_site_has_zero_brand_leaks_zero_external_scripts_and_no_template_exposure():
    site_dir = ROOT / "site"
    assert site_dir.is_dir(), "Built site/ directory is required; run `mkdocs build --strict` first"
    assert (site_dir / "index.html").is_file()
    assert (site_dir / "404.html").is_file()
    assert not (site_dir / "overrides").exists(), "overrides/ must be excluded from built site/"

    violations: list[str] = []
    external_embeds: list[str] = []
    for path in iter_text_files(site_dir, include_site=True):
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(ROOT).as_posix()
        for label, pat in FORBIDDEN_PATTERNS:
            if pat.search(text):
                violations.append(f"{rel} matched [{label}]")
        if path.suffix.lower() == ".html":
            for m in EXTERNAL_EMBED_RE.finditer(text):
                external_embeds.append(f"{rel}: https://{m.group(1)}")

    assert not violations, "Found forbidden references in built site/:\n" + "\n".join(violations[:30])
    assert not external_embeds, "Built HTML must not load external scripts/iframes:\n" + "\n".join(external_embeds[:20])


def test_mit_license_retains_original_and_yuhe_copyright():
    lic = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in lic
    assert "Copyright (c) 2026 LLM API Setup Guides contributors" in lic
    assert "Copyright (c) 2026 Yuhe AI (yuhe.win)" in lic
    assert "Permission is hereby granted, free of charge" in lic
    assert "The above copyright notice and this permission notice shall be included in all" in lic
    assert 'THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND' in lic


def test_git_config_disconnected_from_upstream_repo():
    git_cfg = ROOT / ".git" / "config"
    if git_cfg.is_file():
        cfg = git_cfg.read_text(encoding="utf-8")
        assert "".join(["18534", "516725"]) not in cfg
        assert "".join(["llm-api-", "setup-guides"]) not in cfg


def test_guide_markdown_inventory_count():
    excluded = {"404.md", "教程模板.md", "index.md", "教程总目录.md"}
    guides = [
        p for p in (ROOT / "guides").rglob("*.md")
        if p.name not in excluded and "overrides" not in p.parts
    ]
    assert len(guides) == 149, f"Expected 149 guide articles, found {len(guides)}"


def test_mkdocs_config_uses_yuhe_subpath_and_own_repo():
    cfg = (ROOT / "mkdocs.yml").read_text(encoding="utf-8")
    assert "site_url: https://www.yuhe.win/guides/" in cfg
    assert "repo_name: 1127363108/yuhe-ai-setup-guides" in cfg
    assert "repo_url: https://github.com/1127363108/yuhe-ai-setup-guides" in cfg
    assert "overrides/**" in cfg
    assert "雨禾 AI" in cfg
    assert not (ROOT / "guides" / "CNAME").exists()


def test_yuhe_visual_assets_and_zero_external_telemetry():
    images = ROOT / "guides" / "assets" / "images"
    assert (images / "logo.svg").is_file()
    assert (images / "favicon.svg").is_file()
    assert (images / "social-preview.png").is_file()
    assert not (images / "github-social-preview.jpg").exists()

    js = (ROOT / "guides" / "assets" / "javascripts" / "extra.js").read_text(encoding="utf-8")
    for forbidden_call in ("fetch(", "XMLHttpRequest", "sendBeacon"):
        assert forbidden_call not in js, f"extra.js must stay zero-telemetry (found {forbidden_call})"


def test_deploy_script_uses_non_interpolated_remote_script_and_safe_atomic_retention():
    ps1 = (ROOT / "scripts" / "deploy_guides.ps1").read_text(encoding="utf-8")
    assert "$RemoteScript = @'" in ps1, "Remote bash script must use single-quoted here-string"
    assert "[ValidateRange(2, 100)]" in ps1
    assert "flock" in ps1
    assert "ln -sfn" in ps1
    assert "mv -Tf" in ps1
    assert "ACTIVE_NAME=" in ps1
    assert "SWITCHED=0" in ps1
    assert "\\$STAGE" not in ps1


def test_index_contains_yuhe_dual_endpoints():
    index_md = (ROOT / "guides" / "index.md").read_text(encoding="utf-8")
    assert "https://api.yuhe.win" in index_md
    assert "https://cf.yuhe.win" in index_md
    assert "https://www.yuhe.win/keys" in index_md
    assert 'data-direct-answer="true"' in index_md
    assert 'data-primary-cta="true"' in index_md


def test_geo_and_robots_configuration():
    robots = (ROOT / "guides" / "robots.txt").read_text(encoding="utf-8")
    for bot in ("OAI-SearchBot", "ChatGPT-User", "Claude-SearchBot", "PerplexityBot", "GPTBot", "ClaudeBot", "Google-Extended"):
        assert f"User-agent: {bot}" in robots
    assert "Sitemap: https://www.yuhe.win/guides/sitemap.xml" in robots

    caddy = (ROOT / "deploy" / "caddy-guides-snippet.caddy").read_text(encoding="utf-8")
    assert 'X-Frame-Options "DENY"' in caddy
    assert "Permissions-Policy" in caddy

    built_claude = ROOT / "site" / "coding-tools" / "claude-code" / "index.html"
    assert built_claude.is_file()
    assert 'data-direct-answer="true"' in built_claude.read_text(encoding="utf-8")
    built_index = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    assert 'data-direct-answer="true"' in built_index
    assert 'data-primary-cta="true"' in built_index


def test_updated_guide_badge_and_api_relay_guide_quality():
    relay_html = (ROOT / "site" / "basics" / "api-relay-guide" / "index.html").read_text(encoding="utf-8")
    relay_text = re.sub(r"<[^>]+>", "", relay_html)
    assert 'data-direct-answer="true"' in relay_html
    assert '<p class="yh-doc-updated">最近更新：<time datetime="2026-12-15">2026-12-15</time></p>' in relay_html
    assert 'id="minimal-request"' in relay_html
    assert 'id="troubleshooting"' in relay_html
    assert 'id="_1"' not in relay_html
    assert "IFS= read -rs AI_API_KEY" in relay_text
    assert "read -rsp" not in relay_text
    assert "curl.exe -sS" in relay_text

    # Only guides explicitly declaring last_updated in frontmatter render the right-aligned date
    unmodified_html = (ROOT / "site" / "basics" / "api-basics" / "index.html").read_text(encoding="utf-8")
    assert "yh-doc-updated" not in unmodified_html
