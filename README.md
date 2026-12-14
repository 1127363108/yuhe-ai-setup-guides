# 雨禾 AI · 工具配置教程（`yuhe-ai-setup-guides`）

面向中文用户的 AI API 接入与主流工具配置实战文档库，共收录 **149 篇**中文教程，覆盖 AI 编程工具、桌面聊天客户端、SDK 与 Agent 框架、知识库、自动化工作流与协议排错指南。

- **在线教程站**：`https://yuhe.win/guides/`（国内直连：`https://api.yuhe.win/guides/` · 海外加速：`https://cf.yuhe.win/guides/`）
- **雨禾 AI 控制台**：`https://yuhe.win`
- **获取 API Key**：`https://yuhe.win/keys`
- **模型广场**：`https://yuhe.win/model-plaza`

## 雨禾 AI 接入线路

| 线路 | Base URL | 适用场景 |
|---|---|---|
| 国内直连（推荐） | `https://api.yuhe.win` | 中国大陆网络直连，低延迟稳定访问 |
| 海外 / 代理加速 | `https://cf.yuhe.win` | 海外服务器或开启全局代理环境 |

> OpenAI 兼容客户端通常在末尾加 `/v1`（如 `https://api.yuhe.win/v1`）；Anthropic / Claude Code 填写根地址即可。

## 本地构建与预览

```bash
uv venv .venv
uv pip install --python .venv/Scripts/python.exe -r requirements-docs.txt pytest

# 质量与去品牌门禁测试
.venv/Scripts/pytest -q

# 严格模式构建静态站点（产出到 site/）
.venv/Scripts/mkdocs build --strict

# 本地预览（测试完及时 Ctrl+C 停止）
.venv/Scripts/mkdocs serve
```

## 部署到香港源站

验收完成后，执行仓库内置脚本一键完成测试、构建与同步至香港源站 `/srv/ai-setup-guides`：

```powershell
pwsh -File scripts/deploy_guides.ps1
```

## 开源许可

本仓库文档遵循 [MIT License](LICENSE) 开源协议。
