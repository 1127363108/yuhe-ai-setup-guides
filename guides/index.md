---
title: 雨禾 AI · 工具配置教程
description: 163 篇中文 AI API、Agent 协议、Claude Code、Codex、Pi、FreeToken、Magnitude、NVIDIA NOCA、WorkBuddy、OpenBot、OpenGuardrail、Perplexity CLI、CC Switch、Magpie、Grok Build、Sakana Code、Tokedex、Modal Sandboxes、OpenRouter MCP、Base URL 与主流工具配置和排错教程，适配雨禾 AI 双线路。
---

# 雨禾 AI 工具配置教程

<section class="yh-hero" markdown>

<span class="yh-hero__kicker">雨禾 AI 官方文档站 · 持续更新 · 163 篇中文实战指南</span>

## 一把雨禾 Key，畅连 100+ 主流 AI 工具

<p class="yh-hero__lead" data-direct-answer="true">
这里整理了 <strong>163 篇中文实操文档</strong>，覆盖 AI 编程代理、桌面聊天客户端、开发框架、知识库与自动化工作流。每篇教程都从安装讲到首次成功请求，并把协议边界（Chat Completions / Responses / Anthropic Messages）、MCP 权限与 401/404/429/SSE 排错一次讲清。
</p>

<div class="yh-hero__actions">
  <a class="md-button md-button--primary" href="教程总目录/">浏览全部 163 篇教程</a>
  <a class="md-button yh-hero__key-btn" href="https://www.yuhe.win/keys" target="_blank" rel="noopener noreferrer" data-primary-cta="true">获取雨禾 API Key ↗</a>
  <a class="md-button" href="https://www.yuhe.win/model-plaza" target="_blank" rel="noopener noreferrer">查看模型广场 ↗</a>
</div>

</section>

<div class="yh-endpoints">
  <div class="yh-endpoint-card">
    <span class="yh-endpoint-card__tag">国内直连 · 推荐主力</span>
    <code>https://api.yuhe.win</code>
    <p>OpenAI 兼容客户端末尾加 <code>/v1</code>（即 <code>https://api.yuhe.win/v1</code>）；Anthropic / Claude Code 填根地址即可。</p>
  </div>
  <div class="yh-endpoint-card yh-endpoint-card--amber">
    <span class="yh-endpoint-card__tag">海外 / 代理加速</span>
    <code>https://cf.yuhe.win</code>
    <p>海外网络或开启全局代理时优先使用，协议与模型列表与国内直连线路完全一致。</p>
  </div>
  <div class="yh-endpoint-card">
    <span class="yh-endpoint-card__tag">控制台与密钥管理</span>
    <code>https://www.yuhe.win</code>
    <p>前往控制台创建分组 Key、查看实时余额与模型倍率，并支持在线自助充值。</p>
  </div>
</div>

## 按使用场景快速进入

<div class="guide-grid" markdown>

<a class="guide-card" href="coding-tools/claude-code/">
  <span class="guide-card__icon">⌨️</span>
  <strong>AI 编程工具</strong>
  <span>Claude Code、Codex CLI、Pi、WorkBuddy、CC Switch、Magpie、Grok Build、Cline 等 41 篇</span>
</a>

<a class="guide-card" href="chat-clients/cherry-studio/">
  <span class="guide-card__icon">💬</span>
  <strong>桌面聊天客户端</strong>
  <span>Cherry Studio、Chatbox、LobeChat、ChatWise、SillyTavern 等 10 篇</span>
</a>

<a class="guide-card" href="developer-integration/openai-sdk/">
  <span class="guide-card__icon">🧑‍💻</span>
  <strong>SDK 与 Agent 框架</strong>
  <span>OpenAI SDK、Claude Agent SDK、LangGraph、Vercel AI SDK、Google ADK 等</span>
</a>

<a class="guide-card" href="self-hosted/dify/">
  <span class="guide-card__icon">🏠</span>
  <strong>知识库与自托管</strong>
  <span>Dify、Open WebUI、FastGPT、RAGFlow、MaxKB、Tokedex、LiteLLM Proxy 等</span>
</a>

<a class="guide-card" href="automation-platforms/n8n/">
  <span class="guide-card__icon">🔄</span>
  <strong>自动化与效率工具</strong>
  <span>n8n、Flowise、Langflow、沉浸式翻译、Pot、Obsidian Copilot</span>
</a>

<a class="guide-card" href="basics/troubleshooting/">
  <span class="guide-card__icon">🛠️</span>
  <strong>协议基础与排错</strong>
  <span>Base URL 路径、401/404/429/SSE 排错、MCP 安全与成本测算</span>
</a>

</div>

## 新手三步快速接入雨禾 AI

1. **获取密钥与模型 ID**：登录 [雨禾 AI 控制台](https://www.yuhe.win/keys) 创建 API Key，在 [模型广场](https://www.yuhe.win/model-plaza) 复制你准备调用的模型 ID。
2. **确认协议与地址**：先看 [API 接入基础](basics/api-basics.md) 与 [工具兼容性总表](basics/compatibility-matrix.md)，确认客户端需要 OpenAI Chat Completions（`/v1`）、Responses 还是 Anthropic Messages（根路径）。
3. **完成首次请求与排错**：从上方场景进入对应工具教程；若遇到 401、404、429 或流式中断，直接查 [通用排错手册](basics/troubleshooting.md)。

## 高频问题直达

| 你想解决什么问题 | 推荐阅读 |
|---|---|
| 第一次接触中转站与 API 接入 | [API 中转站完整指南](basics/api-relay-guide.md) · [API 接入基础](basics/api-basics.md) |
| 终端写代码（Claude Code / Codex / Grok Build） | [Claude Code](coding-tools/claude-code.md) · [Codex CLI](coding-tools/codex-cli.md) · [Grok Build](coding-tools/grok-build.md) |
| 编辑器与桌面客户端配置 | [Cursor（现 Grok Build）](coding-tools/cursor.md) · [Cherry Studio](chat-clients/cherry-studio.md) · [Chatbox](chat-clients/chatbox.md) |
| Base URL 路径拼错、404 或模型不可用 | [API Base URL 路径与 404 排查](basics/api-base-url-path-troubleshooting.md) · [模型 ID 与 404 排查](basics/openai-model-id-404.md) |
| 401、429、5xx 与 SSE 流式报错 | [通用排错手册](basics/troubleshooting.md) · [SSE 流式响应排查](basics/sse-streaming-debug.md) |
| MCP 协议扩展、权限边界与安全 | [MCP 入门与安全配置](basics/mcp-basics-security.md) · [API Key 安全与轮换](basics/api-key-security-rotation.md) |

## 前沿 Agent 与热门工具专题

| 教程 | 核心内容 |
|---|---|
| [Pi Coding Agent](coding-tools/pi.md) | 极简高扩展终端编码代理、`~/.pi/agent/models.json` 四协议兼容端点配置与 Pi Roam 边界 |
| [FreeToken 弹性显存引擎](local-models/freetoken.md) | UC Berkeley 开源 MoE 引擎、RTX 30/40/50、`1919` 端口 OpenAI/Anthropic 双兼容 API 与 `ft launch` |
| [Magnitude 三层流式引擎](local-models/magnitude.md) | GPU+内存+SSD 跨平台分层推理、`10100` 端口 `/inference/v1` 与 `/inference/anthropic` 双协议接入 |
| [NVIDIA NOCA（实验性安全研究框架）](self-hosted/noca.md) | OpenShell 沙箱、宿主机 Router 凭据隔离、`planner`/`executor` 双 OpenAI 兼容端点与只读截屏验证 |
| [OpenGuardrail 证据门禁（`v1alpha1`）](self-hosted/openguardrail.md) | 阿里开源 Apache-2.0 动作门禁、PreToolUse Hook 与 stdio MCP 代理、预览及证据真实性边界 |
| [Perplexity CLI（`perplexity` / `pplx`）](coding-tools/perplexity-cli.md) | 区分订阅制 Computer CLI 与 API Key 搜索 CLI（`v0.2.3`），说明无自定义 Base URL 边界 |
| [WorkBuddy AI / CodeBuddy 5.0](coding-tools/workbuddy-code.md) | 腾讯自定义 OpenAI API 接入、`~/.workbuddy-ai` 与 `~/.codebuddy` 双路径、安全中心与 `agent-harness` 3002 排错 |
| [CopilotKit OpenBot](self-hosted/openbot.md) | 自托管开源智能体工作区、双许可说明、单容器 Docker/K8s 部署与 `OPENAI_BASE_URL` 网关接入 |
| [Magpie 多 Agent 模型路由器](coding-tools/magpie.md) | 101 款 Agent、本地四协议网关 `127.0.0.1:3425`、`key=-` 读入与 `magpie://import`、隐私脱敏及配置还原卸载 |
| [CC Switch 配置切换工具（v4）](coding-tools/cc-switch.md) | 19 款工具纳管、直连/本地路由/聚合三大模式、`ccswitch://` 模板、Apps 多实例与内联回滚 |
| [Grok Build（`grok` CLI）](coding-tools/grok-build.md) | 预编译安装、自定义 Chat/Responses/Messages 端点、无头模式与 ACP 集成 |
| [Sakana Code（`sakana` CLI）](coding-tools/sakana-code.md) | Apache 2.0 开源 Rust 编程代理、Fugu Max v2 / Namazu、三档权限与 Linux 沙箱边界 |
| [Modal Sandboxes](developer-integration/modal-sandboxes.md) | Linux 与 Windows Server 2025（Beta）microVM 沙箱、快照、出网白名单与清理 |
| [OpenRouter MCP Server](developer-integration/openrouter-mcp.md) | 官方远程 HTTP MCP、7 天 `$10` PKCE 短期 Key、25 个内置工具与异步 MCP Tasks |
| [Tokedex 模型路由网关](self-hosted/tokedex.md) | Docker 部署、自定义兼容上游、分权预算 Key 与 12 款编程 Agent 一站式接入 |
| [DeepSeek SuperAgent](coding-tools/deepseek-superagent.md) | DSH Bundle 安装、GitHub Issue 接单、账号隔离与安全边界 |
| [OpenViking](developer-integration/openviking.md) | 上下文数据库、长期记忆、ov CLI 资源导入与多级检索 |
| [PageIndex](self-hosted/pageindex.md) | 无向量 RAG、本地 PDF 树检索与引用证据验证 |
| [Hermes Agent](self-hosted/hermes-agent.md) | CLI 安装、自定义模型接入、跨会话记忆与权限控制 |
| [DeerFlow](self-hosted/deerflow.md) | Docker 部署、模型配置、沙箱隔离与多 Agent 验收 |
| [AG-UI 1.0](developer-integration/ag-ui.md) | Agent 事件流、工具进度与前端流式接入 |
| [WebMCP](developer-integration/webmcp.md) | `document.modelContext.registerTool` 渐进增强与安全检查 |
| [MCP 2026 年 11 月扩展](basics/mcp-extensions-2026-11.md) | Events、Skills over MCP 与文件传输兼容验收 |
| [FastMCP 4](developer-integration/fastmcp.md) | MCP 工具开发、Client 与 HTTP 服务部署 |
| [LightRAG](self-hosted/lightrag.md) | 知识图谱检索、索引构建与兼容 API 接入 |
| [MinerU 4](document-processing/mineru.md) / [Docling](document-processing/docling.md) | PDF 解析、OCR 与结构化 Markdown 转换 |
| [Firecrawl](data-collection/firecrawl.md) / [Crawl4AI](data-collection/crawl4ai.md) | 网页抓取、正文清洗与采集工具选型 |

## 教程编写原则与纠错反馈

- **真实可执行**：命令、路径与字段对照官方文档实测核验，避免纸上谈兵。
- **先讲兼容边界**：明确区分 Chat Completions、Responses 与 Anthropic Messages 协议。
- **默认密钥安全**：所有示例仅使用占位密钥，严禁把真实 Key 粘贴到截图或公开 Issue。
- **开源共建**：如发现界面或字段更新，欢迎前往 [雨禾教程 GitHub 仓库](https://github.com/1127363108/yuhe-ai-setup-guides/issues) 提交纠错或补充需求。

想一次浏览全部 163 篇分类索引？请进入 [中文教程总目录](教程总目录.md)。
