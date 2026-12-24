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
    assert len(guides) == 163, f"Expected 163 guide articles, found {len(guides)}"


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


def test_p0_grok_build_tokedex_and_cursor_rebrand():
    pages = {
        "grok_build": ROOT / "site" / "coding-tools" / "grok-build" / "index.html",
        "tokedex": ROOT / "site" / "self-hosted" / "tokedex" / "index.html",
        "cursor": ROOT / "site" / "coding-tools" / "cursor" / "index.html",
        "cursor_avail": ROOT / "site" / "coding-tools" / "cursor-model-availability" / "index.html",
    }
    htmls: dict[str, str] = {}
    texts: dict[str, str] = {}
    for key, path in pages.items():
        assert path.is_file(), f"Missing built page: {path}"
        content = path.read_text(encoding="utf-8")
        htmls[key] = content
        texts[key] = re.sub(r"<[^>]+>", "", content)
        assert 'data-direct-answer="true"' in content, f"{key} missing GEO direct answer marker"
        expected_dates = {
            "tokedex": "2026-12-19",
            "cursor": "2026-12-24",
            "grok_build": "2026-12-24",
            "cursor_avail": "2026-12-15",
        }
        expected_date = expected_dates[key]
        assert f'<p class="yh-doc-updated">最近更新：<time datetime="{expected_date}">{expected_date}</time></p>' in content, (
            f"{key} missing right-aligned last_updated badge"
        )
        assert 'id="_1"' not in content, f"{key} has fallback numeric heading anchor"

    for key in ("cursor", "cursor_avail"):
        assert "Grok Build" in texts[key]
        assert "2026-11-30" in texts[key]
        assert "@Build" in texts[key]
        assert "❗" in texts[key]
        assert "https://www.yuhe.win/keys" in htmls[key]
        assert "../grok-build/" in htmls[key]

    assert "📝" in texts["cursor"]

    assert "x.ai/cli/install.sh" in texts["grok_build"]
    assert "install.ps1" in texts["grok_build"]
    assert "api_backend" in texts["grok_build"]
    assert "grok agent" in texts["grok_build"]
    assert "https://www.yuhe.win/keys" in htmls["grok_build"]

    assert "docker compose up --no-build" in texts["tokedex"]
    assert "AA_OPERATOR_KEY_" in texts["tokedex"]
    assert "printf gateway-ok" in texts["tokedex"]
    assert "codex app-server daemon restart" in texts["tokedex"]
    assert "https://www.yuhe.win/keys" in htmls["tokedex"]


RAW_GFM_ALERT_RE = re.compile(r"\[!(?:NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]", re.I)
FENCE_OPEN_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
HTML_CODE_BLOCK_RE = re.compile(r"<(pre|code)\b[^>]*>.*?</\1>", re.I | re.S)


def _strip_markdown_code(text: str) -> str:
    kept: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    for line in text.splitlines():
        if fence_char is not None:
            if re.match(rf"^\s*{re.escape(fence_char)}{{{fence_len},}}\s*$", line):
                fence_char = None
                fence_len = 0
            continue
        fm = FENCE_OPEN_RE.match(line)
        if fm and (fm.group(1)[0] != "`" or "`" not in fm.group(2)):
            fence_char = fm.group(1)[0]
            fence_len = len(fm.group(1))
            continue
        kept.append(re.sub(r"`[^`]*`", "", line))
    return "\n".join(kept)


def test_zero_raw_gfm_alerts_in_source_and_built_site():
    source_violations: list[str] = []
    for path in sorted((ROOT / "guides").rglob("*.md")):
        if "overrides" in path.parts:
            continue
        stripped = _strip_markdown_code(path.read_text(encoding="utf-8"))
        if RAW_GFM_ALERT_RE.search(stripped):
            source_violations.append(path.relative_to(ROOT).as_posix())
    assert not source_violations, "Found raw GFM alert markers in Markdown source:\n" + "\n".join(source_violations[:30])

    site_dir = ROOT / "site"
    assert site_dir.is_dir(), "Built site/ directory is required; run `mkdocs build --strict` first"
    html_violations: list[str] = []
    for path in sorted(site_dir.rglob("*.html")):
        stripped = HTML_CODE_BLOCK_RE.sub("", path.read_text(encoding="utf-8"))
        if RAW_GFM_ALERT_RE.search(stripped):
            html_violations.append(path.relative_to(ROOT).as_posix())
    assert not html_violations, "Found raw GFM alert markers in built HTML:\n" + "\n".join(html_violations[:30])


def test_p1_updated_guides_quality():
    pages = {
        "claude_adv": ROOT / "site" / "coding-tools" / "claude-code-advanced" / "index.html",
        "messages": ROOT / "site" / "basics" / "anthropic-messages-compatibility" / "index.html",
        "sub_api": ROOT / "site" / "basics" / "subscription-api-selection" / "index.html",
        "effort": ROOT / "site" / "coding-tools" / "codex-reasoning-effort" / "index.html",
        "llama_cpp": ROOT / "site" / "local-models" / "llama-cpp-server" / "index.html",
    }
    htmls: dict[str, str] = {}
    texts: dict[str, str] = {}
    expected_dates = {
        "claude_adv": "2026-12-24",
        "messages": "2026-12-24",
        "sub_api": "2026-12-15",
        "effort": "2026-12-15",
        "llama_cpp": "2026-12-19",
    }
    for key, path in pages.items():
        assert path.is_file(), f"Missing built page: {path}"
        content = path.read_text(encoding="utf-8")
        htmls[key] = content
        texts[key] = re.sub(r"<[^>]+>", "", content)
        assert 'data-direct-answer="true"' in content, f"{key} missing GEO direct answer marker"
        expected_date = expected_dates.get(key)
        assert expected_date is not None, f"{key} missing expected_date mapping"
        assert f'<p class="yh-doc-updated">最近更新：<time datetime="{expected_date}">{expected_date}</time></p>' in content, (
            f"{key} missing right-aligned last_updated badge"
        )
        assert 'id="_1"' not in content, f"{key} has fallback numeric heading anchor"
        assert "https://www.yuhe.win/keys" in htmls[key], f"{key} missing canonical www.yuhe.win/keys link"

    assert "/eval-builder" in texts["claude_adv"]
    assert "Plugins API" in texts["claude_adv"]
    assert "terminal.integrated.gpuAcceleration" in texts["claude_adv"]

    assert "compact-2026-09-04" in texts["messages"]
    assert "context_management" in texts["messages"]
    assert "IFS= read -rs" in texts["messages"]
    assert "curl.exe" in texts["messages"]

    assert "Codex" in texts["sub_api"]
    assert "Devin" in texts["sub_api"]
    assert "Instant" in texts["sub_api"]

    assert "Artificial Analysis" in texts["effort"]
    assert "29 分" in texts["effort"]
    assert "model_reasoning_effort" in texts["effort"]

    assert "DeepSeek-V4.1-Flash-1214" in texts["llama_cpp"]
    assert "Unsloth" in texts["llama_cpp"]
    assert "DeepInfer" in texts["llama_cpp"]


def test_p2_new_and_updated_guides_quality():
    pages = {
        "modal": ROOT / "site" / "developer-integration" / "modal-sandboxes" / "index.html",
        "openrouter_mcp": ROOT / "site" / "developer-integration" / "openrouter-mcp" / "index.html",
        "sakana": ROOT / "site" / "coding-tools" / "sakana-code" / "index.html",
        "skills": ROOT / "site" / "basics" / "agent-skills" / "index.html",
        "llamaindex": ROOT / "site" / "developer-integration" / "llamaindex" / "index.html",
    }
    htmls: dict[str, str] = {}
    texts: dict[str, str] = {}
    for key, path in pages.items():
        assert path.is_file(), f"Missing built page: {path}"
        content = path.read_text(encoding="utf-8")
        htmls[key] = content
        texts[key] = re.sub(r"<[^>]+>", "", content)
        assert 'data-direct-answer="true"' in content, f"{key} missing GEO direct answer marker"
        expected_dates = {
            "skills": "2026-12-24",
            "modal": "2026-12-15",
            "openrouter_mcp": "2026-12-24",
            "sakana": "2026-12-15",
            "llamaindex": "2026-12-15",
        }
        expected_date = expected_dates[key]
        assert f'<p class="yh-doc-updated">最近更新：<time datetime="{expected_date}">{expected_date}</time></p>' in content, (
            f"{key} missing right-aligned last_updated badge"
        )
        assert 'id="_1"' not in content, f"{key} has fallback numeric heading anchor"
        assert "https://www.yuhe.win/keys" in htmls[key], f"{key} missing canonical www.yuhe.win/keys link"
        assert "read -rsp" not in texts[key], f"{key} contains non-portable bash read -rsp"

    assert "modal/base/windows-server" in texts["modal"]
    assert "OutboundPolicy" in texts["modal"]
    assert "snapshot_filesystem" in texts["modal"]
    assert "curl.exe" in texts["modal"]

    assert "https://mcp.openrouter.ai/mcp" in texts["openrouter_mcp"]
    assert "io.modelcontextprotocol/tasks" in texts["openrouter_mcp"]
    assert "send-message" in texts["openrouter_mcp"]
    assert "PKCE" in texts["openrouter_mcp"]

    assert "dl.code.sakana.ai/cli/install.sh" in texts["sakana"]
    assert "sakana login" in texts["sakana"]
    assert "Fugu Max v2" in texts["sakana"]
    assert "Namazu" in texts["sakana"]
    assert "workspace-write" in texts["sakana"]
    assert "bubblewrap" in texts["sakana"]

    assert "facebookresearch/code-proof" in texts["skills"]
    assert "breeze" in texts["skills"]
    assert "CompCert" in texts["skills"]
    assert ".claude-plugin" in texts["skills"]

    assert "BackOfficeBench" in texts["llamaindex"]
    assert "40/71" in texts["llamaindex"]
    assert "OpenAILike" in texts["llamaindex"]
    assert "IFS= read -rs" in texts["llamaindex"]


def _visible_text(html: str) -> str:
    """Strip <script> and <style> blocks before removing HTML tags so hidden JSON cannot satisfy body assertions."""
    without_hidden = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", "", html, flags=re.I | re.S)
    return re.sub(r"<[^>]+>", "", without_hidden)


def test_cc_switch_v4_magpie_and_scheme_a_enhancements():
    import importlib.util
    import json
    from types import SimpleNamespace

    cfg = (ROOT / "mkdocs.yml").read_text(encoding="utf-8")
    for feat in ("content.tabs.link", "navigation.path", "content.code.annotate"):
        assert feat in cfg, f"mkdocs.yml missing Scheme A feature: {feat}"

    # Unit-test hook safety: HTML double-escape defense, GFM alert neutralization, and regex backslash resilience
    spec = importlib.util.spec_from_file_location("mkdocs_geo_hook", ROOT / "scripts" / "mkdocs_geo_hook.py")
    assert spec is not None and spec.loader is not None
    hook = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook)

    tricky_md = "# Demo\n<!--<script>alert(1)</script></SCRIPT>\n> [!NOTE] example\n"
    encoded = hook._encode_script_payload(tricky_md)
    assert "<" not in encoded, "Encoded JSON script payload must escape all '<' characters"
    assert not RAW_GFM_ALERT_RE.search(encoded), "Encoded payload must neutralize raw GFM alert tokens"
    assert json.loads(encoded) == tricky_md, "Encoded payload must round-trip exact Markdown via json.loads"

    fake_page = SimpleNamespace(
        meta={"applies_to": r"C:\Users\demo\1", "last_updated": "2026-12-16"},
        file=SimpleNamespace(src_path="coding-tools/demo.md"),
    )
    hook._PAGE_RAW_MD["coding-tools/demo.md"] = tricky_md
    rendered = hook.on_page_content("<h1>Demo</h1><p><strong>直接回答：</strong>ok</p>", page=fake_page)
    assert r"C:\Users\demo\1" in rendered
    assert 'data-direct-answer="true"' in rendered
    assert '<script type="application/json" class="yh-page-md">' in rendered

    llms_txt = ROOT / "site" / "llms.txt"
    assert llms_txt.is_file(), "Built site/llms.txt must be generated by mkdocs_geo_hook.py"
    llms_content = llms_txt.read_text(encoding="utf-8")
    assert "https://api.yuhe.win" in llms_content
    assert "https://cf.yuhe.win" in llms_content
    assert "https://www.yuhe.win/guides/coding-tools/cc-switch/" in llms_content
    assert "https://www.yuhe.win/guides/coding-tools/magpie/" in llms_content
    llms_links = re.findall(r"^- \[[^\]]+\]\((https://www\.yuhe\.win/guides/[^)]+)\)", llms_content, flags=re.M)
    assert len(llms_links) == len(set(llms_links)), "llms.txt must not contain duplicate guide URLs"
    assert len(llms_links) >= 159, f"llms.txt expected >= 159 links (159 guides + toc), found {len(llms_links)}"

    # Homepage must not receive doc meta bar or embedded page markdown; undated legacy page keeps no yh-doc-updated
    index_html = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    assert "yh-doc-meta-bar" not in index_html
    assert 'class="yh-page-md"' not in index_html
    legacy_html = (ROOT / "site" / "basics" / "api-basics" / "index.html").read_text(encoding="utf-8")
    assert "yh-doc-updated" not in legacy_html
    assert 'data-copy-md="true"' in legacy_html

    pages = {
        "cc_switch": ROOT / "site" / "coding-tools" / "cc-switch" / "index.html",
        "magpie": ROOT / "site" / "coding-tools" / "magpie" / "index.html",
    }
    htmls: dict[str, str] = {}
    texts: dict[str, str] = {}
    for key, path in pages.items():
        assert path.is_file(), f"Missing built page: {path}"
        content = path.read_text(encoding="utf-8")
        htmls[key] = content
        texts[key] = _visible_text(content)
        assert 'data-direct-answer="true"' in content, f"{key} missing GEO direct answer marker"
        assert '<p class="yh-doc-updated">最近更新：<time datetime="2026-12-16">2026-12-16</time></p>' in content, (
            f"{key} missing last_updated badge"
        )
        assert "yh-meta-pill" in content, f"{key} missing optional meta pills"
        assert 'data-copy-md="true"' in content, f"{key} missing Copy Markdown button"
        payload_match = re.search(
            r'<script type="application/json" class="yh-page-md">(.*?)</script>',
            content,
            flags=re.S,
        )
        assert payload_match is not None, f"{key} missing static embedded Markdown payload"
        decoded_md = json.loads(payload_match.group(1))
        assert isinstance(decoded_md, str) and decoded_md.startswith("# "), f"{key} payload must decode to Markdown"
        assert 'id="_1"' not in content, f"{key} has fallback numeric heading anchor"
        assert "https://www.yuhe.win/keys" in htmls[key], f"{key} missing canonical www.yuhe.win/keys link"
        assert "read -rsp" not in texts[key], f"{key} contains non-portable bash read -rsp"
        assert "-H @-" in texts[key], f"{key} verification curl should pass Authorization header via stdin (-H @-)"

    # CC Switch v4.0.56 visible-body assertions
    assert "v4.0.56" in texts["cc_switch"]
    assert "19 款" in texts["cc_switch"]
    assert "127.0.0.1:15721" in texts["cc_switch"]
    assert "live-first-write" in texts["cc_switch"]
    assert "ccswitch://v1/import" in texts["cc_switch"]
    assert "SaladDay/cc-switch-cli" in texts["cc_switch"]
    assert "codex app-server daemon restart" in texts["cc_switch"]
    assert "../magpie/" in htmls["cc_switch"]
    assert "../../self-hosted/tokedex/" in htmls["cc_switch"]

    # Magpie v0.1.6643 visible-body assertions
    assert "yetone/magpie" in texts["magpie"]
    assert "Blinue/Magpie" in texts["magpie"]
    assert "101 款" in texts["magpie"]
    assert "127.0.0.1:3425" in texts["magpie"]
    assert "key=-" in texts["magpie"]
    assert "usemagpie.ai/import#" in texts["magpie"]
    assert "--local" in texts["magpie"]
    assert "NO_PROXY" in texts["magpie"]
    assert "magpie uninstall" in texts["magpie"]
    assert "disconnect" in texts["magpie"]
    assert "../cc-switch/" in htmls["magpie"]
    assert "../../self-hosted/tokedex/" in htmls["magpie"]


def test_batch1_2026_12_19_guides_and_scan_aihot():
    import importlib.util

    # Offline unit test for scripts/scan_aihot.py (no HTTP calls)
    spec = importlib.util.spec_from_file_location("scan_aihot", ROOT / "scripts" / "scan_aihot.py")
    assert spec is not None and spec.loader is not None
    scanner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scanner)

    local_guides = scanner.load_local_guides(ROOT)
    assert len(local_guides) >= 159
    sample_items = [
        {
            "id": "demo-1",
            "discoveredAt": "2026-12-18T10:00:00Z",
            "category": "ai-products",
            "score": 80,
            "title": "WorkBuddy Code 5.0 release",
            "summary": "Custom OpenAI compatible models.json",
            "links": {"aihot": "https://aihot.news/1", "original": "https://www.workbuddy.ai/"},
        },
        {
            "id": "demo-2",
            "discoveredAt": "2026-12-18T11:00:00Z",
            "category": "ai-products",
            "score": 70,
            "title": "New open source sandbox gateway",
            "summary": "Self-host MCP gateway tool",
            "links": {"aihot": "https://aihot.news/2", "original": "https://example.org/"},
        },
    ]
    report = scanner.build_report(sample_items, local_guides)
    assert report["totalFetched"] == 2
    assert report["existingGuideHits"] == 1
    assert report["newToolCandidates"] == 1
    md = scanner.render_markdown(report)
    assert "WorkBuddy Code 5.0" in md and "https://www.workbuddy.ai/" in md

    # Batch 1 built-page checks
    pages = {
        "workbuddy": ROOT / "site" / "coding-tools" / "workbuddy-code" / "index.html",
        "openbot": ROOT / "site" / "self-hosted" / "openbot" / "index.html",
        "cline": ROOT / "site" / "coding-tools" / "cline" / "index.html",
        "claude_perm": ROOT / "site" / "coding-tools" / "claude-code-permissions" / "index.html",
        "claude_adv": ROOT / "site" / "coding-tools" / "claude-code-advanced" / "index.html",
        "skills": ROOT / "site" / "basics" / "agent-skills" / "index.html",
        "antigravity": ROOT / "site" / "coding-tools" / "google-antigravity" / "index.html",
        "opencode": ROOT / "site" / "coding-tools" / "opencode" / "index.html",
        "codex": ROOT / "site" / "coding-tools" / "codex-cli" / "index.html",
    }
    htmls: dict[str, str] = {}
    texts: dict[str, str] = {}
    expected_batch1_dates = {
        "workbuddy": "2026-12-24",
        "openbot": "2026-12-19",
        "cline": "2026-12-19",
        "claude_perm": "2026-12-19",
        "claude_adv": "2026-12-24",
        "skills": "2026-12-24",
        "antigravity": "2026-12-24",
        "opencode": "2026-12-24",
        "codex": "2026-12-24",
    }
    for key, path in pages.items():
        assert path.is_file(), f"Missing built page: {path}"
        content = path.read_text(encoding="utf-8")
        htmls[key] = content
        texts[key] = _visible_text(content)
        assert 'data-direct-answer="true"' in content, f"{key} missing GEO direct answer marker"
        expected_date = expected_batch1_dates[key]
        assert f'<p class="yh-doc-updated">最近更新：<time datetime="{expected_date}">{expected_date}</time></p>' in content, (
            f"{key} missing {expected_date} last_updated badge"
        )
        assert "yh-meta-pill" in content, f"{key} missing Scheme A meta pills"
        assert 'data-copy-md="true"' in content, f"{key} missing Copy Markdown button"
        assert 'id="_1"' not in content, f"{key} has fallback numeric heading anchor"
        assert "read -rsp" not in texts[key], f"{key} contains non-portable bash read -rsp"

    assert "~/.workbuddy-ai/models.json" in texts["workbuddy"]
    assert "~/.codebuddy/models.json" in texts["workbuddy"]
    assert "agent-harness" in texts["workbuddy"]
    assert "3002" in texts["workbuddy"]
    assert "-H @-" in texts["workbuddy"]
    assert "PtrToStringBSTR" in texts["workbuddy"]

    assert "CopilotKit/OpenBot" in texts["openbot"]
    assert "OPENAI_BASE_URL" in texts["openbot"]
    assert "COPILOTKIT_OPENAI_API" in texts["openbot"]
    assert "/var/lib/postgresql" in texts["openbot"]
    assert "-H @-" in texts["openbot"]
    assert "PtrToStringBSTR" in texts["openbot"]

    assert "2027-01-15" in texts["cline"]
    assert "2027-02-12" in texts["cline"]
    assert "app.cline.bot/refund-request" in htmls["cline"]

    assert "mcp__github__create_pull_request(repo:acme*)" in texts["claude_perm"]
    assert "allowLocalPorts" in texts["claude_perm"]
    assert "pluginRedirects" in texts["claude_perm"]
    assert "v2.1.353" in texts["claude_adv"]

    assert "AI-Hulud" in texts["skills"]
    assert "Agent Plugins 1.1" in texts["skills"]
    assert "tool_profile" in texts["skills"]

    assert "v2.40.1" in texts["antigravity"]
    assert "v2.42.0" in texts["antigravity"]
    assert "Live Voice" in texts["antigravity"]

    assert "Rune" in texts["opencode"]
    assert "-opencode.provider.claude-context-caps" in texts["opencode"]
    assert "SSE4.2" in texts["opencode"]

    assert "YUHE_API_KEY" in texts["codex"]
    assert "NEXO_API_KEY" not in texts["codex"]
    assert "Approve for me" in texts["codex"]
    assert "0.179.0" in texts["codex"]


def test_batch2_2026_12_19_guides_and_scan_aihot_regressions(monkeypatch):
    import importlib.util
    import io
    from datetime import datetime, timezone

    # 1. Offline regression tests for scripts/scan_aihot.py fixes
    spec = importlib.util.spec_from_file_location("scan_aihot_b2", ROOT / "scripts" / "scan_aihot.py")
    assert spec is not None and spec.loader is not None
    scanner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scanner)

    class _FakeResp:
        def __init__(self, body: bytes):
            self._buf = io.BytesIO(body)
            self.headers = {}

        def read(self) -> bytes:
            return self._buf.read()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(scanner.urllib.request, "urlopen", lambda *a, **kw: _FakeResp(b"[1,2,3]"))
    try:
        scanner._http_get_json("https://example.invalid/items")
        raise AssertionError("Expected RuntimeError for non-dict JSON payload")
    except RuntimeError as exc:
        assert "Expected JSON object" in str(exc)

    dt_utc = scanner._parse_iso_utc("2026-12-18T10:00:00Z")
    dt_plus = scanner._parse_iso_utc("2026-12-18T18:00:00+08:00")
    dt_older = scanner._parse_iso_utc("2026-12-18T09:59:59Z")
    assert dt_utc == dt_plus and dt_older is not None and dt_older < dt_utc

    pages_seq = [
        {
            "items": [
                {"id": "old-1", "discoveredAt": "2026-12-17T00:00:00Z"},
                {"id": "new-1", "discoveredAt": "2026-12-18T12:00:00Z"},
            ],
            "page": {"hasMore": True, "nextCursor": "c2"},
        },
        {
            "items": [
                {"id": "old-2", "discoveredAt": "2026-12-16T00:00:00Z"},
            ],
            "page": {"hasMore": True, "nextCursor": "c3"},
        },
    ]
    calls = []

    def _fake_get(url: str):
        calls.append(url)
        return pages_seq[len(calls) - 1]

    monkeypatch.setattr(scanner, "_http_get_json", _fake_get)
    fetched = scanner.fetch_items(
        since_dt=datetime(2026, 12, 18, 0, 0, tzinfo=timezone.utc),
        delay_sec=0,
    )
    assert [it["id"] for it in fetched] == ["new-1"]
    assert len(calls) == 2

    # 2. Batch 2 built-page checks
    pages = {
        "openguardrail": ROOT / "site" / "self-hosted" / "openguardrail" / "index.html",
        "perplexity": ROOT / "site" / "coding-tools" / "perplexity-cli" / "index.html",
        "mcp_sec": ROOT / "site" / "basics" / "mcp-basics-security" / "index.html",
        "dify": ROOT / "site" / "self-hosted" / "dify" / "index.html",
        "openclaw": ROOT / "site" / "self-hosted" / "openclaw" / "index.html",
        "hermes": ROOT / "site" / "self-hosted" / "hermes-agent" / "index.html",
        "vercel": ROOT / "site" / "developer-integration" / "vercel-ai-sdk" / "index.html",
        "tokedex": ROOT / "site" / "self-hosted" / "tokedex" / "index.html",
        "llamacpp": ROOT / "site" / "local-models" / "llama-cpp-server" / "index.html",
        "continue": ROOT / "site" / "coding-tools" / "continue" / "index.html",
        "librechat": ROOT / "site" / "self-hosted" / "librechat" / "index.html",
    }
    texts: dict[str, str] = {}
    htmls: dict[str, str] = {}
    expected_batch2_dates = {
        "openguardrail": "2026-12-19",
        "perplexity": "2026-12-24",
        "mcp_sec": "2026-12-24",
        "dify": "2026-12-19",
        "openclaw": "2026-12-24",
        "hermes": "2026-12-19",
        "vercel": "2026-12-19",
        "tokedex": "2026-12-19",
        "llamacpp": "2026-12-19",
        "continue": "2026-12-19",
        "librechat": "2026-12-19",
    }
    for key, path in pages.items():
        assert path.is_file(), f"Missing built page: {path}"
        content = path.read_text(encoding="utf-8")
        htmls[key] = content
        texts[key] = _visible_text(content)
        assert 'data-direct-answer="true"' in content, f"{key} missing GEO direct answer marker"
        expected_date = expected_batch2_dates[key]
        assert f'<p class="yh-doc-updated">最近更新：<time datetime="{expected_date}">{expected_date}</time></p>' in content, (
            f"{key} missing {expected_date} last_updated badge"
        )
        assert "yh-meta-pill" in content, f"{key} missing Scheme A meta pills"
        assert 'data-copy-md="true"' in content, f"{key} missing Copy Markdown button"
        assert 'id="_1"' not in content, f"{key} has fallback numeric heading anchor"
        assert "read -rsp" not in texts[key], f"{key} contains non-portable bash read -rsp"

    assert "v1alpha1" in texts["openguardrail"]
    assert "v0.1.0-alpha.1" in texts["openguardrail"]
    assert "guardrailctl mcp" in texts["openguardrail"]
    assert "1.27.5" in texts["openguardrail"]

    assert "PERPLEXITY_API_KEY" in texts["perplexity"]
    assert "perplexity login" in texts["perplexity"]
    assert "v0.2.3" in texts["perplexity"]
    assert "perplexity computer import --only mcp" in texts["perplexity"]

    assert "2027-02-01" in texts["mcp_sec"]
    assert "2027-04-01" in texts["mcp_sec"]
    assert "gwscli" in texts["mcp_sec"]
    assert "5,000" in texts["mcp_sec"]

    assert "DIFY_AGENT_API_TOKEN" in texts["dify"]
    assert "EXTERNAL_AGENTS_ENABLED" in texts["dify"]
    assert "OPENAPI_MCP_ENABLED" in texts["dify"]
    assert "flask export-app-logs" in texts["dify"]

    assert "v2026.12.16" in texts["openclaw"]
    assert "0.179.0" in texts["openclaw"]

    assert "v1.0.7" in texts["hermes"]
    assert "Hermes Mobile" in texts["hermes"]
    assert "50%" in texts["hermes"]

    assert "HarnessAgent v2" in texts["vercel"]
    assert "ai@7.1.15" in texts["vercel"]
    assert "agent.steer()" in texts["vercel"]

    assert "v0.1.9" in texts["tokedex"]
    assert "b13504" in texts["llamacpp"]
    assert "MXFP4" in texts["llamacpp"]

    assert "YUHE_API_KEY" in texts["continue"]
    assert "NEXO_API_KEY" not in texts["continue"]
    assert "YUHE_API_KEY" in texts["librechat"]
    assert "NEXO_API_KEY" not in texts["librechat"]

    # Ensure zero remaining legacy NEXO_API_KEY anywhere under guides/
    for md in (ROOT / "guides").rglob("*.md"):
        assert "NEXO_API_KEY" not in md.read_text(encoding="utf-8"), f"Legacy NEXO_API_KEY left in {md}"


def test_batch1a_2026_12_24_security_and_openclaw_updates():
    pages = {
        "skills": ROOT / "site" / "basics" / "agent-skills" / "index.html",
        "openclaw": ROOT / "site" / "self-hosted" / "openclaw" / "index.html",
        "cursor": ROOT / "site" / "coding-tools" / "cursor" / "index.html",
        "antigravity": ROOT / "site" / "coding-tools" / "google-antigravity" / "index.html",
    }
    texts: dict[str, str] = {}
    htmls: dict[str, str] = {}
    for key, path in pages.items():
        assert path.is_file(), f"Missing built page: {path}"
        content = path.read_text(encoding="utf-8")
        htmls[key] = content
        texts[key] = _visible_text(content)
        assert 'data-direct-answer="true"' in content, f"{key} missing GEO direct answer marker"
        assert '<p class="yh-doc-updated">最近更新：<time datetime="2026-12-24">2026-12-24</time></p>' in content, (
            f"{key} missing 2026-12-24 last_updated badge"
        )
        assert "yh-meta-pill" in content, f"{key} missing Scheme A meta pills"
        assert 'data-copy-md="true"' in content, f"{key} missing Copy Markdown button"
        assert 'id="_1"' not in content, f"{key} has fallback numeric heading anchor"

    assert "LeaderboardCoup" in texts["skills"]
    assert "3,778" in texts["skills"]
    assert "6,247" in texts["skills"]
    assert 'id="leaderboardcoup-skills-sh"' in htmls["skills"]
    assert "research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/" in htmls["skills"]

    assert "v2026.12.19" in texts["openclaw"]
    assert "v2026.12.18" in texts["openclaw"]
    assert "LeaderboardCoup" in texts["openclaw"]
    assert "QClaw" in texts["openclaw"]
    assert "2026-12-24 00:00" in texts["openclaw"]
    assert "docs.openclaw.ai/releases/2026.12.19" in htmls["openclaw"]

    assert "CVE-2026-70094" in texts["cursor"]
    assert "1.145.3" in texts["cursor"]
    assert "3.34.14" in texts["cursor"]
    assert "product.json" in texts["cursor"]
    assert 'id="cve-2026-70094"' in htmls["cursor"]
    assert "pluto.security/blog/ai-ides-zero-click-rce/" in htmls["cursor"]

    assert "v2.43.1" in texts["antigravity"]
    assert "v2.43.0" in texts["antigravity"]
    assert "Gemini Helium" in texts["antigravity"]
    assert "Workspace Trust" in texts["antigravity"]
    assert "CVE-2026-70094" in texts["antigravity"]
    assert "v2.10.0" in texts["antigravity"]
    assert "1.145.3" in texts["antigravity"]
    assert "product.json" in texts["antigravity"]
    assert 'id="cve-2026-70094"' in htmls["antigravity"]


def test_batch1b_2026_12_24_core_cli_and_claude_56_updates():
    pages = {
        "claude_code": ROOT / "site" / "coding-tools" / "claude-code" / "index.html",
        "claude_adv": ROOT / "site" / "coding-tools" / "claude-code-advanced" / "index.html",
        "messages": ROOT / "site" / "basics" / "anthropic-messages-compatibility" / "index.html",
        "agent_sdk": ROOT / "site" / "developer-integration" / "claude-agent-sdk" / "index.html",
        "codex": ROOT / "site" / "coding-tools" / "codex-cli" / "index.html",
    }
    texts: dict[str, str] = {}
    htmls: dict[str, str] = {}
    for key, path in pages.items():
        assert path.is_file(), f"Missing built page: {path}"
        content = path.read_text(encoding="utf-8")
        htmls[key] = content
        texts[key] = _visible_text(content)
        assert 'data-direct-answer="true"' in content, f"{key} missing GEO direct answer marker"
        assert '<p class="yh-doc-updated">最近更新：<time datetime="2026-12-24">2026-12-24</time></p>' in content, (
            f"{key} missing 2026-12-24 last_updated badge"
        )
        assert "yh-meta-pill" in content, f"{key} missing Scheme A meta pills"
        assert 'data-copy-md="true"' in content, f"{key} missing Copy Markdown button"
        assert 'id="_1"' not in content, f"{key} has fallback numeric heading anchor"
        assert "https://www.yuhe.win/keys" in htmls[key], f"{key} missing canonical www.yuhe.win/keys link"
        assert "https://yuhe.win/keys" not in htmls[key], f"{key} still has non-www yuhe.win/keys link"

    assert "claude-opus-5-6" in texts["claude_code"]
    assert "claude-sonnet-5-6" in texts["claude_code"]
    assert "v2.1.358" in texts["claude_code"]
    assert "code.claude.com/docs/en/code-mode" in htmls["claude_code"]

    assert "v2.1.358" in texts["claude_adv"]
    assert "claude-opus-5-6" in texts["claude_adv"]
    assert "Code Mode" in texts["claude_adv"]
    assert "2027-01-21" in texts["claude_adv"]
    assert "claude.com/changelog/skills-from-mcp-servers-are-generally-available" in htmls["claude_adv"]

    assert "schema_enforcement_failed" in texts["messages"]
    assert "output_config.format" in texts["messages"]
    assert 'id="structured-outputs-5-6"' in htmls["messages"]
    assert "platform.claude.com/docs/en/build-with-claude/structured-outputs" in htmls["messages"]

    assert "schema_enforcement_failed" in texts["agent_sdk"]
    assert "output_config.format" in texts["agent_sdk"]
    assert "platform.claude.com/docs/en/build-with-claude/structured-outputs" in htmls["agent_sdk"]

    assert "rust-v0.180.0" in texts["codex"]
    assert "--verbosity" in texts["codex"]
    assert "--reasoning-summary" in texts["codex"]
    assert "codex review --effort" in texts["codex"]


def test_batch2_2026_12_24_canonical_www_keys_links():
    md_hits = [
        p.relative_to(ROOT).as_posix()
        for p in sorted((ROOT / "guides").rglob("*.md"))
        if "https://yuhe.win/keys" in p.read_text(encoding="utf-8")
    ]
    assert not md_hits, f"Non-canonical https://yuhe.win/keys left in source guides: {md_hits}"

    html_hits = [
        p.relative_to(ROOT).as_posix()
        for p in sorted((ROOT / "site").rglob("*.html"))
        if "https://yuhe.win/keys" in p.read_text(encoding="utf-8")
    ]
    assert not html_hits, f"Non-canonical https://yuhe.win/keys left in built HTML: {html_hits}"
    assert "https://yuhe.win/keys" not in (ROOT / "README.md").read_text(encoding="utf-8"), (
        "Non-canonical https://yuhe.win/keys left in README.md"
    )


def test_batch3_2026_12_24_new_s_tier_guides():
    cfg = (ROOT / "mkdocs.yml").read_text(encoding="utf-8")
    assert "163 篇中文" in cfg, "mkdocs.yml site_description must reflect 163 guides"

    pages = {
        "pi": ROOT / "site" / "coding-tools" / "pi" / "index.html",
        "freetoken": ROOT / "site" / "local-models" / "freetoken" / "index.html",
        "magnitude": ROOT / "site" / "local-models" / "magnitude" / "index.html",
        "noca": ROOT / "site" / "self-hosted" / "noca" / "index.html",
    }
    texts: dict[str, str] = {}
    htmls: dict[str, str] = {}
    for key, path in pages.items():
        assert path.is_file(), f"Missing built page: {path}"
        content = path.read_text(encoding="utf-8")
        htmls[key] = content
        texts[key] = _visible_text(content)
        assert 'data-direct-answer="true"' in content, f"{key} missing GEO direct answer marker"
        assert '<p class="yh-doc-updated">最近更新：<time datetime="2026-12-24">2026-12-24</time></p>' in content, (
            f"{key} missing 2026-12-24 last_updated badge"
        )
        assert "yh-meta-pill" in content, f"{key} missing Scheme A meta pills"
        assert 'data-copy-md="true"' in content, f"{key} missing Copy Markdown button"
        assert 'id="_1"' not in content, f"{key} has fallback numeric heading anchor"
        assert "read -rsp" not in texts[key], f"{key} contains non-portable bash read -rsp"
        assert "PtrToStringAuto" not in texts[key], f"{key} contains unsafe PtrToStringAuto"
        assert "https://www.yuhe.win/keys" in htmls[key], f"{key} missing canonical www.yuhe.win/keys link"

    assert "earendil-works/pi" in texts["pi"]
    assert "~/.pi/agent/models.json" in texts["pi"]
    assert "Pi Roam" in texts["pi"]
    assert "PtrToStringBSTR" in texts["pi"]

    assert "FlashML-org/FreeToken" in texts["freetoken"]
    assert "127.0.0.1:1919" in texts["freetoken"]
    assert "ft serve" in texts["freetoken"]
    assert "ft launch" in texts["freetoken"]

    assert "magnitudedev/magnitude" in texts["magnitude"]
    assert "127.0.0.1:10100" in texts["magnitude"]
    assert "/inference/v1" in texts["magnitude"]
    assert "/inference/anthropic" in texts["magnitude"]
    assert "magnitude serve" in texts["magnitude"]

    assert "NVIDIA/NOCA" in texts["noca"]
    assert "OpenShell" in texts["noca"]
    assert "noca/planning" in texts["noca"]
    assert "noca/general" in texts["noca"]
    assert "noca router probe" in texts["noca"]
    assert "实验性安全研究框架" in texts["noca"]


def test_batch4_2026_12_24_p1_ecosystem_updates():
    pages = {
        "grok_build": ROOT / "site" / "coding-tools" / "grok-build" / "index.html",
        "sglang": ROOT / "site" / "local-models" / "sglang" / "index.html",
        "vllm": ROOT / "site" / "local-models" / "vllm" / "index.html",
        "n8n": ROOT / "site" / "automation-platforms" / "n8n" / "index.html",
        "pydantic_ai": ROOT / "site" / "developer-integration" / "pydantic-ai" / "index.html",
        "mastra": ROOT / "site" / "developer-integration" / "mastra" / "index.html",
        "mcp_sec": ROOT / "site" / "basics" / "mcp-basics-security" / "index.html",
        "openrouter_mcp": ROOT / "site" / "developer-integration" / "openrouter-mcp" / "index.html",
        "opencode": ROOT / "site" / "coding-tools" / "opencode" / "index.html",
        "perplexity": ROOT / "site" / "coding-tools" / "perplexity-cli" / "index.html",
        "workbuddy": ROOT / "site" / "coding-tools" / "workbuddy-code" / "index.html",
        "lm_studio": ROOT / "site" / "local-models" / "lm-studio" / "index.html",
    }
    texts: dict[str, str] = {}
    htmls: dict[str, str] = {}
    for key, path in pages.items():
        assert path.is_file(), f"Missing built page: {path}"
        content = path.read_text(encoding="utf-8")
        htmls[key] = content
        texts[key] = _visible_text(content)
        assert 'data-direct-answer="true"' in content, f"{key} missing GEO direct answer marker"
        assert '<p class="yh-doc-updated">最近更新：<time datetime="2026-12-24">2026-12-24</time></p>' in content, (
            f"{key} missing 2026-12-24 last_updated badge"
        )
        assert "yh-meta-pill" in content, f"{key} missing Scheme A meta pills"
        assert 'data-copy-md="true"' in content, f"{key} missing Copy Markdown button"
        assert 'id="_1"' not in content, f"{key} has fallback numeric heading anchor"

    assert "Grok Bot" in texts["grok_build"]
    assert "CVE-2026-70094" in texts["grok_build"]
    assert "v1.0.1" in texts["sglang"]
    assert "sgl-router 0.1.0" in texts["sglang"]
    assert "GLM-5.4" in texts["vllm"]
    assert "Muse Glimmer 1.5" in texts["vllm"]
    assert "Guardrails" in texts["n8n"]
    assert "pydantic-ai-pax" in texts["pydantic_ai"]
    assert "pydantic-ai-harness" in texts["pydantic_ai"]
    assert "Event Engine" in texts["mastra"]
    assert "ZDR" in texts["mastra"]
    assert "2027-01-21" in texts["mcp_sec"]
    assert "MCP Events" in texts["mcp_sec"]
    assert ":tee" in texts["openrouter_mcp"]
    assert "Verified ZDR" in texts["openrouter_mcp"]
    assert "code mode" in texts["opencode"]
    assert "Windows" in texts["perplexity"]
    assert "Hy4.1 flash" in texts["workbuddy"]
    assert "Bionic" in texts["lm_studio"]
