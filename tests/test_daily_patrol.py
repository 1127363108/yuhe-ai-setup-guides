from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import daily_patrol as dp  # noqa: E402
import patrol_collectors as pc  # noqa: E402


def test_patrol_sources_config_integrity():
    cfg_path = SCRIPTS_DIR / "patrol_sources.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    assert cfg["schemaVersion"] == 2
    assert cfg["deepseek"]["model"] == "group/auto-deepseek-v4-1-flash-qudao"
    assert cfg["deepseek"]["gatewayPort"] == 3425
    assert cfg["security_watch"]["maxPages"] >= 2
    for q in cfg["community_discovery"]["github_trending"]["queries"]:
        assert "(" not in q and ")" not in q, f"avoid fragile parenthesized GitHub query: {q}"

    # Every tracked GitHub release must map to an existing local guide
    guides_root = REPO_ROOT / "guides"
    repos = cfg["github_releases"]
    assert len(repos) >= 45
    seen_repos: set[str] = set()
    for entry in repos:
        repo_low = entry["repo"].lower()
        assert repo_low not in seen_repos, f"duplicate repo in patrol_sources.json: {entry['repo']}"
        seen_repos.add(repo_low)
        guide_file = guides_root / entry["guide"]
        assert guide_file.is_file(), f"missing guide for {entry['repo']}: {entry['guide']}"

    assert len(cfg["official_feeds"]) >= 6
    assert cfg["security_watch"]["enabled"] is True
    assert cfg["community_discovery"]["hacker_news"]["enabled"] is True
    assert cfg["community_discovery"]["github_trending"]["enabled"] is True
    assert cfg["community_discovery"]["reddit_rss"]["optional"] is True


def test_parse_atom_and_rss_xml():
    atom_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <id>tag:github.com,2008:Repository/1/v2.1.0</id>
        <title>v2.1.0 Release</title>
        <link rel="alternate" href="https://github.com/anthropics/claude-code/releases/tag/v2.1.0"/>
        <updated>2026-12-24T06:00:00Z</updated>
        <content type="html">&lt;p&gt;Added &lt;b&gt;sandbox&lt;/b&gt; option.&lt;/p&gt;</content>
      </entry>
    </feed>"""
    atom_entries = pc.parse_feed_xml(atom_xml)
    assert len(atom_entries) == 1
    assert atom_entries[0]["title"] == "v2.1.0 Release"
    assert atom_entries[0]["url"].endswith("/v2.1.0")
    assert "Added sandbox option." in atom_entries[0]["summary"]

    rss_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0">
      <channel>
        <item>
          <title>OpenAI Agents Update</title>
          <link>https://openai.com/news/agents/?utm_source=rss</link>
          <pubDate>Thu, 24 Dec 2026 08:00:00 GMT</pubDate>
          <description>New MCP support.</description>
        </item>
      </channel>
    </rss>"""
    rss_entries = pc.parse_feed_xml(rss_xml)
    assert len(rss_entries) == 1
    assert rss_entries[0]["title"] == "OpenAI Agents Update"
    assert pc.parse_any_datetime(rss_entries[0]["publishedAt"]) == datetime(2026, 12, 24, 8, 0, tzinfo=timezone.utc)


def test_deduplicate_merges_cross_channel_utm_urls_and_respects_seen():
    raw = [
        {
            "channel": "github_releases",
            "source": "GitHub Releases (openclaw/openclaw)",
            "title": "OpenClaw 发布 v2026.12.24",
            "url": "https://github.com/openclaw/openclaw/releases/tag/v2026.12.24/",
            "publishedAt": "2026-12-24T05:00:00Z",
            "summary": "Short",
            "score": 90,
            "severity": "",
            "matchedGuides": ["self-hosted/openclaw.md"],
            "keywords": ["openclaw"],
            "isSecurity": False,
        },
        {
            "channel": "aihot",
            "source": "AIHOT/GitHub",
            "title": "OpenClaw v2026.12.24 released",
            "url": "https://github.com/openclaw/openclaw/releases/tag/v2026.12.24?utm_source=aihot",
            "publishedAt": "2026-12-24T05:10:00Z",
            "summary": "Longer summary with full changelog details.",
            "score": 82,
            "severity": "",
            "matchedGuides": ["self-hosted/openclaw.md"],
            "keywords": ["openclaw", "sandbox"],
            "isSecurity": False,
        },
        {
            "channel": "security_ghsa",
            "source": "GHSA (CRITICAL)",
            "title": "[CVE-2026-99999] RCE in mcp-server",
            "url": "https://github.com/advisories/GHSA-xxxx-yyyy-zzzz",
            "publishedAt": "2026-12-24T06:00:00Z",
            "summary": "Critical RCE",
            "score": 100,
            "severity": "critical",
            "matchedGuides": ["basics/mcp-basics-security.md"],
            "keywords": ["mcp"],
            "isSecurity": True,
        },
    ]

    buckets = dp.deduplicate_and_bucket(raw, seen_keys=set())
    assert buckets["totalUniqueNew"] == 2
    assert len(buckets["securityAlerts"]) == 1
    assert len(buckets["existingUpdates"]) == 1
    merged = buckets["existingUpdates"][0]
    assert len(merged["sources"]) == 2
    assert "Longer summary" in merged["summary"]

    # Second pass with seen_keys drops previously processed items
    buckets_next = dp.deduplicate_and_bucket(raw, seen_keys=set(buckets["newKeys"]))
    assert buckets_next["totalUniqueNew"] == 0


def test_security_ghsa_filters_unrelated_and_keeps_ai_advisories(monkeypatch):
    sample_advisories = [
        {
            "ghsa_id": "GHSA-1111-2222-3333",
            "cve_id": "CVE-2026-12345",
            "severity": "high",
            "published_at": "2026-12-24T07:00:00Z",
            "summary": "Command injection in fastmcp server",
            "description": "Allows arbitrary execution when untrusted MCP input is parsed.",
            "html_url": "https://github.com/advisories/GHSA-1111-2222-3333",
            "vulnerabilities": [{"package": {"ecosystem": "pip", "name": "fastmcp"}}],
        },
        {
            "ghsa_id": "GHSA-9999-8888-7777",
            "cve_id": "CVE-2026-54321",
            "severity": "critical",
            "published_at": "2026-12-24T07:00:00Z",
            "summary": "SQL injection in WordPress theme plugin",
            "description": "Legacy PHP blog widget vulnerability.",
            "html_url": "https://github.com/advisories/GHSA-9999-8888-7777",
            "vulnerabilities": [{"package": {"ecosystem": "composer", "name": "wp-widget"}}],
        },
    ]
    monkeypatch.setattr(pc, "http_get_bytes", lambda url, **kw: json.dumps(sample_advisories).encode("utf-8"))
    guides = [{"rel": "developer-integration/fastmcp.md", "stem": "fastmcp", "title": "FastMCP", "aliases": "fastmcp"}]
    since_dt = datetime(2026, 12, 24, 0, 0, tzinfo=timezone.utc)
    items, health = pc.collect_security_advisories(
        {"enabled": True, "minSeverities": ["critical", "high"], "ecosystemKeywords": ["mcp", "fastmcp"]},
        since_dt,
        guides,
    )
    assert health["status"] == "ok"
    assert len(items) == 1
    assert "CVE-2026-12345" in items[0]["title"]
    assert items[0]["isSecurity"] is True


def test_deepseek_offline_degrades_gracefully_and_dry_run_preserves_state(tmp_path, monkeypatch):
    cfg = {
        "schemaVersion": 1,
        "retentionDays": 30,
        "defaultLookbackHours": 24,
        "aihot": {"enabled": False},
        "github_releases": [],
        "official_feeds": [],
        "security_watch": {"enabled": False},
        "community_discovery": {
            "hacker_news": {"enabled": False},
            "github_trending": {"enabled": False},
            "reddit_rss": {"enabled": False},
        },
        "deepseek": {
            "enabled": True,
            "gatewayHost": "127.0.0.1",
            "gatewayPort": 3425,
            "runnerScript": str(tmp_path / "fake-runner.mjs"),
            "model": "group/auto-deepseek-v4-1-flash-qudao",
        },
    }
    (tmp_path / "fake-runner.mjs").write_text("// stub", encoding="utf-8")
    cfg_path = tmp_path / "patrol_sources.json"
    cfg_path.write_text(json.dumps(cfg), encoding="utf-8")

    # Offline gateway degradation test
    monkeypatch.setattr(dp, "probe_tcp", lambda h, p, timeout=1.5: False)
    fake_buckets = {
        "totalUniqueNew": 1,
        "newKeys": ["url:abc"],
        "securityAlerts": [],
        "existingUpdates": [
            {
                "title": "Test Release",
                "sources": ["GitHub"],
                "matchedGuides": ["coding-tools/claude-code.md"],
                "severity": "",
                "url": "https://example.com/1",
                "summary": "summary",
            }
        ],
        "newCandidates": [],
        "officialNews": [],
    }
    res = dp.run_deepseek_triage(fake_buckets, [], cfg["deepseek"])
    assert res["ok"] is False
    assert res["degraded"] is True
    assert "未启动" in res["markdown"]

    # End-to-end dry-run must write reports but NOT create state.json
    out_dir = tmp_path / "patrol-out"
    rc = dp.main(
        [
            "--config",
            str(cfg_path),
            "--repo-root",
            str(REPO_ROOT),
            "--out-dir",
            str(out_dir),
            "--dry-run",
        ]
    )
    assert rc == 0
    assert (out_dir / "00-最新巡检日报.md").is_file()
    assert not (out_dir / "state.json").exists()

    # Old report pruning test
    old_file = out_dir / "2020-01-01.md"
    old_file.write_text("old", encoding="utf-8")
    removed = dp.prune_old_reports(out_dir, retention_days=30)
    assert removed == 1
    assert not old_file.exists()


def test_security_word_boundaries_prevent_resource_source_false_positives():
    # Ordinary release notes containing 'resource'/'source'/'recent' MUST NOT trigger security alerts
    for benign in (
        "fix: filter acceptance resources and guard duplicate evidence",
        "models: keep second pass on source device",
        "chore: recent dependency updates for vulnerability scanner docs",
    ):
        is_sec, sev = pc.classify_security_signal(benign, is_release_note=True)
        assert is_sec is False, f"false positive security alert on: {benign}"
        assert sev == ""

    # Real CVE / GHSA / standalone RCE MUST trigger
    for real in (
        "Security fix for CVE-2026-70094 in IDE parser",
        "Advisory GHSA-abcd-1234-efgh patched",
        "Zero-click RCE in MCP handler",
    ):
        is_sec, sev = pc.classify_security_signal(real, is_release_note=True)
        assert is_sec is True, f"missed real security alert on: {real}"
        assert sev == "high"


def test_release_burst_aggregation_and_prerelease_noise_filter(monkeypatch):
    atom = b"""<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry><title>v0.1.7451</title><link href="https://github.com/yetone/magpie-releases/releases/tag/v0.1.7451"/><updated>2026-12-24T09:00:00Z</updated><content>Fix context bug</content></entry>
      <entry><title>v0.1.7450</title><link href="https://github.com/yetone/magpie-releases/releases/tag/v0.1.7450"/><updated>2026-12-24T08:00:00Z</updated><content>Fix Claude compression</content></entry>
      <entry><title>v0.1.7449-nightly</title><link href="https://github.com/yetone/magpie-releases/releases/tag/v0.1.7449-nightly"/><updated>2026-12-24T07:00:00Z</updated><content>Nightly build</content></entry>
    </feed>"""
    monkeypatch.setattr(pc, "http_get_bytes", lambda url, **kw: atom)
    since_dt = datetime(2026, 12, 24, 0, 0, tzinfo=timezone.utc)
    items, err = pc._fetch_single_gh_release(
        {"repo": "yetone/magpie-releases", "guide": "coding-tools/magpie.md", "label": "Magpie"},
        since_dt,
    )
    assert err is None
    assert len(items) == 1
    assert "连续发布 2 个版本" in items[0]["title"]
    assert "v0.1.7451" in items[0]["title"]


def test_per_channel_watermark_retains_failed_channel_and_pid_lock_guards_active(tmp_path):
    prev = {"aihot": "2026-12-23T01:00:00Z", "security_ghsa": "2026-12-23T01:00:00Z"}
    health = [
        {"channel": "aihot", "status": "ok", "kept": 5},
        {"channel": "security_ghsa", "status": "error", "kept": 0},
        {"channel": "github_trending", "status": "empty", "kept": 0},
    ]
    next_wm = dp.compute_next_watermarks(prev, health, "2026-12-24T01:00:00Z")
    assert next_wm["aihot"] == "2026-12-24T01:00:00Z"
    assert next_wm["security_ghsa"] == "2026-12-23T01:00:00Z"  # Failed channel MUST NOT advance
    assert next_wm["github_trending"] == "2026-12-24T01:00:00Z"

    # Verify CVE reference hallucination guard
    guarded = dp.verify_triage_security_refs(
        "发现 CVE-2026-11111 与虚构的 CVE-2026-99999",
        '{"securityAlerts":[{"title":"CVE-2026-11111 real issue"}]}',
    )
    assert "CVE-2026-99999" in guarded and "自动引用核验提示" in guarded

    # Active PID lock must reject second acquisition
    lock_file = tmp_path / "patrol.lock"
    dp.acquire_lock(lock_file)
    try:
        with pytest.raises(RuntimeError):
            dp.acquire_lock(lock_file)
    finally:
        dp.release_lock(lock_file)
    assert not lock_file.exists()
