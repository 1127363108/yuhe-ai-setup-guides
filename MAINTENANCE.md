# 维护说明

本仓库由雨禾 AI 团队独立维护，面向 `https://yuhe.win/guides/`（及 `api.yuhe.win/guides/`、`cf.yuhe.win/guides/`）提供纯静态文档输出。

## 维护流程

1. 修改 `guides/` 下的 Markdown 文档或 `mkdocs.yml`。
2. 运行 `.venv/Scripts/pytest -q` 确保零失效品牌词、零外部统计脚本与完整链接校验通过。
3. 运行 `.venv/Scripts/mkdocs build --strict` 确保严格模式零告警构建。
4. 验收后运行 `scripts/deploy_guides.ps1` 将 `site/` 原子同步至香港源站 `/srv/ai-setup-guides`。
