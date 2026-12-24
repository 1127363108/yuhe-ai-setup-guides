<div align="center">

<img src="./guides/assets/images/social-preview.png" alt="雨禾 AI 工具配置教程站" width="100%" />

<br/>

<h1>雨禾 AI · 工具配置实战教程库</h1>

<p><strong>一把雨禾 Key，畅连 100+ 主流 AI 编程代理、桌面客户端、SDK 与知识库</strong></p>

<p>
  <a href="https://yuhe.win/guides/"><img src="https://img.shields.io/badge/在线教程站-yuhe.win%2Fguides-0F766E?style=for-the-badge&logo=materialformkdocs&logoColor=white" alt="在线教程站" /></a>
  <a href="https://www.yuhe.win/keys"><img src="https://img.shields.io/badge/获取_API_Key-雨禾控制台-D97706?style=for-the-badge&logo=keycdn&logoColor=white" alt="获取 API Key" /></a>
  <a href="https://yuhe.win/model-plaza"><img src="https://img.shields.io/badge/模型广场-实时倍率与协议-059669?style=for-the-badge" alt="模型广场" /></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-0284C7?style=for-the-badge" alt="MIT License" /></a>
</p>

<p>
  <a href="https://github.com/1127363108/yuhe-ai-setup-guides/stargazers"><img src="https://img.shields.io/github/stars/1127363108/yuhe-ai-setup-guides?style=flat-square&color=F59E0B" alt="GitHub Stars" /></a>
  <a href="https://github.com/1127363108/yuhe-ai-setup-guides/commits/main"><img src="https://img.shields.io/github/last-commit/1127363108/yuhe-ai-setup-guides?style=flat-square&color=10B981" alt="Last Commit" /></a>
  <img src="https://img.shields.io/badge/中文实战文档-163_篇-0F766E?style=flat-square" alt="163 篇中文文档" />
  <img src="https://img.shields.io/badge/支持协议-Chat_%7C_Responses_%7C_Messages-14B8A6?style=flat-square" alt="支持三大标准协议" />
</p>

<p>
  <a href="https://yuhe.win">🌿 雨禾主站</a>
  &nbsp;·&nbsp;
  <a href="#-雨禾双线路与工作台生态">⚡ 双线路接入</a>
  &nbsp;·&nbsp;
  <a href="#-按高频问题直达">🔎 问题直达</a>
  &nbsp;·&nbsp;
  <a href="#-163-篇完整中文教程目录">📖 全部目录</a>
  &nbsp;·&nbsp;
  <a href="#-通用报错速查卡">🛠️ 排错速查</a>
  &nbsp;·&nbsp;
  <a href="https://github.com/1127363108/yuhe-ai-setup-guides/issues">💬 纠错反馈</a>
</p>

</div>

---

## ⚡ 雨禾双线路与工作台生态

本仓库由 **雨禾 AI（[yuhe.win](https://yuhe.win)）** 独立整理与长期维护，全部教程严格对照标准协议（OpenAI Chat Completions、OpenAI Responses、Anthropic Messages）编写，从安装讲到首次请求与排错。

### 1. 接入地址速查（按网络环境任选）

| 线路类型 | 根地址（Base URL） | OpenAI 兼容客户端填法 | 适用场景 |
| :--- | :--- | :--- | :--- |
| **国内直连主力** | `https://api.yuhe.win` | `https://api.yuhe.win/v1` | 中国大陆直连低延迟，默认推荐 |
| **海外 / 代理加速** | `https://cf.yuhe.win` | `https://cf.yuhe.win/v1` | 海外服务器或开启全局代理环境 |
| **雨禾主站控制台** | `https://yuhe.win` | 管理密钥 / 充值 / 查状态 | 创建分组 Key、模型广场、监控与创作 |

> **协议小贴士**：OpenAI 兼容客户端（Cherry Studio、Cursor、Chatbox、OpenAI SDK 等）通常填写带 `/v1` 的地址；Anthropic 原生客户端（如 Claude Code）直接填写根地址 `https://api.yuhe.win` 即可。

### 2. 雨禾主站配套能力一览

| 工作台模块 | 直达入口 | 解决什么问题 |
| :--- | :--- | :--- |
| **🔑 API 密钥管理** | [yuhe.win/keys](https://www.yuhe.win/keys) | 按项目创建独立 API Key，隔离分组权限与消费限额 |
| **🗂️ 模型广场** | [yuhe.win/model-plaza](https://yuhe.win/model-plaza) | 实时检索可用模型 ID、核对计费倍率与协议支持 |
| **📡 渠道状态与智商检测** | [渠道状态](https://yuhe.win/monitor) · [智商检测](https://yuhe.win/intelligence) | 透明展示上游渠道健康状态与模型逻辑/图形实测结果 |
| **🌐 网络状态拨测** | [yuhe.win/network-status](https://yuhe.win/network-status) | 每 60 秒真实探针拨测，查看 30 天可用率与 24h 节点延迟 |
| **🎨 AI 创作与无限画布** | [AI 创作](https://yuhe.win/online-image) · [无限画布](https://canvas.yuhe.win) | 在线生图、视频、音乐与可视化无限画布创作 |
| **💳 在线充值与福利中心** | [充值 / 订阅](https://yuhe.win/purchase) · [福利中心](https://yuhe.win/rewards) | 支持支付宝在线自助充值、签到礼盒与邀请返利 |

---

## 🎯 这个仓库帮你省去哪些弯路？

- **不再盲填 Base URL**：明确每个工具到底要不要加 `/v1`，以及 Chat Completions、Responses、Anthropic Messages 三类协议的差异。
- **不再踩 401 / 404 / 429 坑**：每篇教程自带最小可验证请求与常见状态码定位清单。
- **一把 Key 覆盖全栈工具**：从 Claude Code、Codex CLI、Cursor 到 Cherry Studio、Dify、n8n、LangGraph，换工具不用重头查资料。
- **本地零遥测纯静态**：在线教程站（`yuhe.win/guides/`）无任何第三方访客统计脚本，开箱即读、支持全文中文检索与明暗双主题。

---

## 🔎 按高频问题直达

| 你正在解决什么问题 | 直达主教程 |
| :--- | :--- |
| 第一次了解中转站、接入流程与安全核查 | [API 中转站选择与使用](./guides/basics/api-relay-guide.md) |
| 搞清 Base URL、API Key、模型 ID 与三大协议 | [API 接入基础](./guides/basics/api-basics.md) · [兼容性总表](./guides/basics/compatibility-matrix.md) |
| Claude Code 终端编程代理配置与权限控制 | [Claude Code 教程](./guides/coding-tools/claude-code.md) · [进阶指南](./guides/coding-tools/claude-code-advanced.md) |
| Codex CLI `config.toml` 与 Responses 协议配置 | [Codex CLI 教程](./guides/coding-tools/codex-cli.md) · [Windows 配置](./guides/coding-tools/codex-windows-setup.md) |
| Cursor / Windsurf / Cline / Copilot BYOK | [Cursor](./guides/coding-tools/cursor.md) · [Cline](./guides/coding-tools/cline.md) · [Copilot BYOK](./guides/coding-tools/github-copilot-byok.md) |
| Cherry Studio / Chatbox 桌面聊天客户端 | [Cherry Studio](./guides/chat-clients/cherry-studio.md) · [Chatbox](./guides/chat-clients/chatbox.md) |
| 401、404、429、5xx、模型不可用与 SSE 中断 | [通用排错手册](./guides/basics/troubleshooting.md) · [Base URL 404 排查](./guides/basics/api-base-url-path-troubleshooting.md) |

---

## 🚀 前沿 Agent 与热门专题精选

| 专题教程 | 核心内容 |
| :--- | :--- |
| [Pi Coding Agent](./guides/coding-tools/pi.md) | MIT 开源极简高扩展终端代理、`~/.pi/agent/models.json` 四协议端点与 Pi Roam 边界 |
| [FreeToken](./guides/local-models/freetoken.md) / [Magnitude](./guides/local-models/magnitude.md) | UC Berkeley 弹性显存 MoE（`1919` 端口）与 GPU+RAM+SSD 三层流式引擎（`10100` 端口）双协议接入与选型对比 |
| [NVIDIA NOCA（研究框架）](./guides/self-hosted/noca.md) | OpenShell 沙箱、宿主机 Router 凭据隔离与 `planner`/`executor` 双 OpenAI 兼容端点 |
| [OpenGuardrail 证据门禁（`v1alpha1`）](./guides/self-hosted/openguardrail.md) | 阿里开源 Apache-2.0 动作门禁、Hook/MCP 代理与预览边界 |
| [Perplexity CLI（`perplexity` / `pplx`）](./guides/coding-tools/perplexity-cli.md) | 区分订阅制 Computer 与 API Key 搜索（无自定义 Base URL） |
| [WorkBuddy AI / CodeBuddy 5.0](./guides/coding-tools/workbuddy-code.md) | 腾讯自定义 OpenAI API 接入、`~/.workbuddy-ai` 与 `~/.codebuddy` 双路径、安全中心与 `3002` 排错 |
| [CopilotKit OpenBot](./guides/self-hosted/openbot.md) | 自托管开源智能体工作区、双许可、单容器 Docker/K8s 部署与 `OPENAI_BASE_URL` 接入 |
| [Magpie 多 Agent 模型路由器](./guides/coding-tools/magpie.md) | 101 款 Agent、本地四协议网关 `127.0.0.1:3425`、`key=-` 读入与 `magpie://import`、隐私脱敏及配置还原卸载 |
| [CC Switch 配置切换工具（v4）](./guides/coding-tools/cc-switch.md) | 19 款工具纳管、直连 / 本地路由 / 聚合三大模式、`ccswitch://` 模板、Apps 多实例与内联回滚 |
| [Grok Build（`grok` CLI）](./guides/coding-tools/grok-build.md) | 预编译安装、自定义 Chat/Responses/Messages 端点、无头模式与 ACP 集成 |
| [Sakana Code（`sakana` CLI）](./guides/coding-tools/sakana-code.md) | Apache 2.0 开源 Rust 编程代理、Fugu Max v2 / Namazu、三档权限与 Linux 沙箱 |
| [Modal Sandboxes](./guides/developer-integration/modal-sandboxes.md) | Linux 与 Windows Server 2025（Beta）microVM 沙箱、快照、出网控制与清理 |
| [OpenRouter MCP Server](./guides/developer-integration/openrouter-mcp.md) | 远程 HTTP MCP、7 天 `$10` PKCE 短期 Key、25 个内置工具与异步 MCP Tasks |
| [Tokedex 模型路由网关](./guides/self-hosted/tokedex.md) | Docker 部署、自定义兼容上游、分权预算 Key 与 12 款编程 Agent 一站式接入 |
| [DeepSeek SuperAgent](./guides/coding-tools/deepseek-superagent.md) | DSH Bundle 安装、GitHub Issue 接单、账号隔离与安全边界 |
| [OpenViking](./guides/developer-integration/openviking.md) | 上下文数据库、长期记忆、ov CLI 资源导入与 L0/L1/L2 检索 |
| [PageIndex](./guides/self-hosted/pageindex.md) | 无向量 RAG、本地 PDF 树检索与引用证据验证 |
| [Hermes Agent](./guides/self-hosted/hermes-agent.md) | CLI 安装、自定义模型接入、跨会话记忆与权限控制 |
| [DeerFlow](./guides/self-hosted/deerflow.md) | Docker 部署、模型配置、沙箱隔离与多 Agent 验收 |
| [AG-UI 1.0](./guides/developer-integration/ag-ui.md) | Agent 事件流、工具进度与前端实时接入 |
| [WebMCP](./guides/developer-integration/webmcp.md) | `document.modelContext.registerTool` 渐进增强与安全检查 |
| [MCP 2026 年 11 月扩展](./guides/basics/mcp-extensions-2026-11.md) | Events、Skills over MCP 与文件传输兼容验收 |
| [FastMCP 4](./guides/developer-integration/fastmcp.md) | MCP 工具开发、Client 与 HTTP 服务部署 |
| [MinerU 4](./guides/document-processing/mineru.md) / [Docling](./guides/document-processing/docling.md) | PDF 解析、OCR 与结构化 Markdown 转换及选型对照 |
| [Firecrawl](./guides/data-collection/firecrawl.md) / [Crawl4AI](./guides/data-collection/crawl4ai.md) | 网页采集、正文清洗与浏览器交互选型 |

---

## 📖 163 篇完整中文教程目录

> 想一次检索全部文章？访问 **[雨禾在线教程站](https://yuhe.win/guides/)** 或查看 **[中文教程总目录](./guides/教程总目录.md)**。

### ⌨️ AI 编程工具 `guides/coding-tools/`

| 工具 | 核心覆盖内容 | 难度 |
| :--- | :--- | :---: |
| **[Claude Code](./guides/coding-tools/claude-code.md)** | 终端编程代理、Anthropic Messages 兼容接入与首次验证 | ⭐⭐ |
| **[Claude Code 权限与工具](./guides/coding-tools/claude-code-permissions.md)** | 权限模式、工具白名单与安全边界 | ⭐⭐ |
| **[Claude Code 进阶](./guides/coding-tools/claude-code-advanced.md)** | CLAUDE.md、Rules、Skills、Hooks 与 Subagents | ⭐⭐⭐ |
| **[Codex CLI](./guides/coding-tools/codex-cli.md)** | 终端编程代理、OpenAI Responses 协议与 `config.toml` | ⭐⭐ |
| **[Codex reasoning effort](./guides/coding-tools/codex-reasoning-effort.md)** | 推理档位参数与成本/延迟平衡 | ⭐⭐ |
| **[Windows 配置 Codex CLI](./guides/coding-tools/codex-windows-setup.md)** | Windows 路径、环境变量与常见兼容坑 | ⭐⭐ |
| **[Grok Build（`grok` CLI）](./guides/coding-tools/grok-build.md)** | 终端编程代理、三协议自定义端点、无头模式与 ACP 嵌入 | ⭐⭐ |
| **[Sakana Code（`sakana` CLI）](./guides/coding-tools/sakana-code.md)** | 开源 Rust 编程代理、Fugu Max v2 / Namazu、三档权限与 Wasm 中间件 | ⭐⭐ |
| **[Cursor（现 Grok Build 桌面版）](./guides/coding-tools/cursor.md)** | 2026-11-30 更名说明、BYOK、Override Base URL 与 [模型不可用排查](./guides/coding-tools/cursor-model-availability.md) | ⭐⭐ |
| **[VS Code / GitHub Copilot BYOK](./guides/coding-tools/github-copilot-byok.md)** | Custom Endpoint、三大协议与功能边界 | ⭐⭐ |
| **[Gemini CLI](./guides/coding-tools/gemini-cli.md)** | Gemini 协议接入、自定义 Base URL 与安全配置 | ⭐⭐ |
| **[Google Antigravity](./guides/coding-tools/google-antigravity.md)** | Agent Manager、模型选择、MCP 与使用边界 | ⭐⭐ |
| **[Qwen Code](./guides/coding-tools/qwen-code.md)** / **[Qoder CLI](./guides/coding-tools/qoder-cli.md)** | 多 Provider 终端代理与受控 Custom Models | ⭐⭐ |
| **[Windsurf](./guides/coding-tools/windsurf.md)** / **[TRAE](./guides/coding-tools/trae.md)** / **[Kiro](./guides/coding-tools/kiro.md)** | 主流 AI IDE 自定义模型、Specs 与 Hooks | ⭐⭐ |
| **[Cline](./guides/coding-tools/cline.md)** / **[Continue](./guides/coding-tools/continue.md)** / **[Kilo Code](./guides/coding-tools/kilo-code.md)** | VS Code 插件分角色模型配置与 Agent 验证 | ⭐⭐ |
| **[Aider](./guides/coding-tools/aider.md)** / **[OpenCode](./guides/coding-tools/opencode.md)** / **[Pi](./guides/coding-tools/pi.md)** / **[Crush](./guides/coding-tools/crush.md)** / **[goose](./guides/coding-tools/goose.md)** | 开源终端编程助手、分协议配置与 Git 工作流 | ⭐⭐⭐ |
| **[OpenHands](./guides/coding-tools/openhands.md)** / **[AionUi](./guides/coding-tools/aionui.md)** / **[Zed](./guides/coding-tools/zed.md)** | 工程 Agent 工作台与编辑器 AI 助手 | ⭐⭐ |
| **[CC Switch（v4）](./guides/coding-tools/cc-switch.md)** / **[Magpie](./guides/coding-tools/magpie.md)** / **[WorkBuddy / CodeBuddy 5.0](./guides/coding-tools/workbuddy-code.md)** / **[Perplexity CLI](./guides/coding-tools/perplexity-cli.md)** / **[客户端配置备份](./guides/coding-tools/client-config-backup.md)** | 多 CLI 配置切换、101 款 Agent 路由、腾讯 5.0、Perplexity 双 CLI 与安全回滚 | ⭐ |
| **[REA](./guides/coding-tools/rea.md)** / **[Superpowers](./guides/coding-tools/superpowers.md)** / **[agent-browser](./guides/coding-tools/agent-browser.md)** / **[Repomix](./guides/coding-tools/repomix.md)** / **[Context7](./guides/coding-tools/context7.md)** | 逆向分析、开发工作流、网页自动化与代码打包 | ⭐⭐⭐ |

### 💬 桌面与网页聊天客户端 `guides/chat-clients/`

| 客户端 | 说明 | 难度 |
| :--- | :--- | :---: |
| **[Cherry Studio](./guides/chat-clients/cherry-studio.md)** | 全功能多模型桌面客户端，新手首选 | ⭐ |
| **[Chatbox](./guides/chat-clients/chatbox.md)** | 轻量本地优先，三分钟完成首次对话 | ⭐ |
| **[LobeChat](./guides/chat-clients/lobechat.md)** / **[NextChat](./guides/chat-clients/nextchat.md)** | Web / PWA / Docker 私有部署聊天前端 | ⭐⭐ |
| **[ChatWise](./guides/chat-clients/chatwise.md)** / **[BoltAI](./guides/chat-clients/boltai.md)** | macOS / 桌面端自定义 OpenAI & Anthropic Provider | ⭐ |
| **[Jan](./guides/chat-clients/jan.md)** / **[Msty](./guides/chat-clients/msty.md)** / **[TypingMind](./guides/chat-clients/typingmind.md)** / **[SillyTavern](./guides/chat-clients/sillytavern.md)** | 本地混合模型、知识库与角色扮演前端 | ⭐⭐ |

### 🧠 本地模型与推理引擎 `guides/local-models/`

| 工具 | 说明 | 难度 |
| :--- | :--- | :---: |
| **[Ollama](./guides/local-models/ollama.md)** / **[LM Studio](./guides/local-models/lm-studio.md)** | 本地一键运行模型与兼容 API 服务 | ⭐ |
| **[vLLM](./guides/local-models/vllm.md)** / **[SGLang](./guides/local-models/sglang.md)** / **[Xinference](./guides/local-models/xinference.md)** | GPU 高吞吐生产推理、Embedding 与 Rerank | ⭐⭐⭐ |
| **[llama.cpp / llama-server](./guides/local-models/llama-cpp-server.md)** / **[FreeToken](./guides/local-models/freetoken.md)** / **[Magnitude](./guides/local-models/magnitude.md)** / **[LocalAI](./guides/local-models/localai.md)** | GGUF、弹性显存 MoE、三层流式卸载与多模态本地兼容服务 | ⭐⭐⭐ |

### 🏠 自托管平台与知识库 `guides/self-hosted/`

| 平台 | 说明 | 难度 |
| :--- | :--- | :---: |
| **[Dify](./guides/self-hosted/dify.md)** / **[FastGPT](./guides/self-hosted/fastgpt.md)** / **[RAGFlow](./guides/self-hosted/ragflow.md)** / **[MaxKB](./guides/self-hosted/maxkb.md)** | 企业级 RAG 知识库、工作流与应用发布 | ⭐⭐⭐ |
| **[Open WebUI](./guides/self-hosted/open-webui.md)** / **[LibreChat](./guides/self-hosted/librechat.md)** / **[AnythingLLM](./guides/self-hosted/anythingllm.md)** | 多用户自托管聊天平台与本地文档问答 | ⭐⭐ |
| **[Tokedex](./guides/self-hosted/tokedex.md)** / **[OpenBot](./guides/self-hosted/openbot.md)** / **[OpenGuardrail](./guides/self-hosted/openguardrail.md)** / **[NVIDIA NOCA](./guides/self-hosted/noca.md)** / **[LiteLLM Proxy](./guides/self-hosted/litellm-proxy.md)** / **[LightRAG](./guides/self-hosted/lightrag.md)** | 模型路由与成本网关、自托管 Agent 工作区、证据门禁、Computer Use 安全研究框架、统一代理与知识图谱检索 | ⭐⭐⭐ |
| **[OpenClaw](./guides/self-hosted/openclaw.md)** / **[AstrBot](./guides/self-hosted/astrbot.md)** / **[LangBot](./guides/self-hosted/langbot.md)** | 多平台消息机器人、渠道网关与插件扩展 | ⭐⭐⭐ |

### 🧑‍💻 SDK 与 Agent 开发框架 `guides/developer-integration/`

| 框架 / SDK | 说明 | 难度 |
| :--- | :--- | :---: |
| **[OpenAI SDK](./guides/developer-integration/openai-sdk.md)** / **[Python 兼容接入](./guides/developer-integration/python-sdk-compatible-endpoint.md)** / **[Node.js 兼容接入](./guides/developer-integration/node-sdk-compatible-endpoint.md)** | Chat / Responses、流式输出、超时与重试最佳实践 | ⭐⭐ |
| **[OpenAI Agents SDK](./guides/developer-integration/openai-agents-sdk.md)** / **[Claude Agent SDK](./guides/developer-integration/claude-agent-sdk.md)** / **[Google ADK](./guides/developer-integration/google-adk.md)** | 官方多 Agent 循环、工具调用与权限边界 | ⭐⭐⭐ |
| **[LangChain](./guides/developer-integration/langchain.md)** / **[LangGraph](./guides/developer-integration/langgraph.md)** / **[LlamaIndex](./guides/developer-integration/llamaindex.md)** | 状态图、兼容端点接入与 RAG 编排 | ⭐⭐⭐ |
| **[Vercel AI SDK](./guides/developer-integration/vercel-ai-sdk.md)** / **[Spring AI](./guides/developer-integration/spring-ai.md)** / **[PydanticAI](./guides/developer-integration/pydantic-ai.md)** | TypeScript / Java / Python 结构化输出与流式前端 | ⭐⭐⭐ |
| **[CrewAI](./guides/developer-integration/crewai.md)** / **[Agno](./guides/developer-integration/agno.md)** / **[Deep Agents](./guides/developer-integration/deepagents.md)** / **[Mastra](./guides/developer-integration/mastra.md)** / **[smolagents](./guides/developer-integration/smolagents.md)** | 多 Agent 协作框架与工具生态 | ⭐⭐⭐ |
| **[Mem0](./guides/developer-integration/mem0.md)** / **[Langfuse](./guides/developer-integration/langfuse.md)** / **[E2B](./guides/developer-integration/e2b.md)** / **[Daytona](./guides/developer-integration/daytona.md)** / **[Modal Sandboxes](./guides/developer-integration/modal-sandboxes.md)** / **[OpenRouter MCP](./guides/developer-integration/openrouter-mcp.md)** / **[Browser Use](./guides/developer-integration/browser-use.md)** | 长期记忆、链路追踪、Linux/Windows 安全沙箱、远程 MCP 与浏览器代理 | ⭐⭐⭐ |

### 🔄 自动化、效率、文档解析与 API 测试

| 分类 | 收录教程 |
| :--- | :--- |
| **自动化平台** | [n8n](./guides/automation-platforms/n8n.md) · [Flowise](./guides/automation-platforms/flowise.md) · [Langflow](./guides/automation-platforms/langflow.md) |
| **效率工具** | [沉浸式翻译](./guides/productivity-tools/immersive-translate.md) · [Pot 划词翻译](./guides/productivity-tools/pot.md) · [Obsidian Copilot](./guides/productivity-tools/obsidian-copilot.md) |
| **文档解析与网页采集** | [MinerU 4](./guides/document-processing/mineru.md) · [Docling](./guides/document-processing/docling.md) · [MarkItDown](./guides/document-processing/markitdown.md) · [PDF 选型](./guides/document-processing/pdf-parser-comparison.md) · [Firecrawl](./guides/data-collection/firecrawl.md) · [Crawl4AI](./guides/data-collection/crawl4ai.md) · [采集选型](./guides/data-collection/crawler-comparison.md) |
| **API 测试与评测** | [curl 冒烟测试](./guides/api-testing/curl-openai-compatible-smoke-test.md) · [契约测试](./guides/api-testing/api-contract-smoke-test.md) · [Apifox / Postman](./guides/api-testing/apifox-postman.md) · [MCP Inspector](./guides/api-testing/mcp-inspector.md) · [Promptfoo](./guides/api-testing/promptfoo.md) · [Ragas](./guides/api-testing/ragas.md) · [OrcaReplay](./guides/api-testing/orcareplay.md) |
| **协议基础与排错（29 篇）** | [API 接入基础](./guides/basics/api-basics.md) · [MCP 安全配置](./guides/basics/mcp-basics-security.md) · [Agent Skills](./guides/basics/agent-skills.md) · [ACP](./guides/basics/agent-client-protocol.md) · [A2A](./guides/basics/a2a-protocol.md) · [Key 安全轮换](./guides/basics/api-key-security-rotation.md) · [通用排错手册](./guides/basics/troubleshooting.md) |

---

## 🛠️ 通用报错速查卡

<details>
<summary><b>🔴 报错 401 Unauthorized（认证失败）</b></summary>
<br/>

1. 检查 API Key 是否复制完整、首尾是否误带空格或换行。
2. 前往 [雨禾控制台密钥页](https://www.yuhe.win/keys) 确认该 Key 未被禁用、未过期且绑定了正确的模型分组。
</details>

<details>
<summary><b>🔴 报错 404 Not Found（地址或模型不存在）</b></summary>
<br/>

1. **最常见原因**：Base URL 路径多写或漏写了 `/v1`（例如 OpenAI 兼容工具漏加 `/v1`，或 Anthropic 客户端误加了 `/v1/messages`）。
2. 检查模型 ID 是否与 [雨禾模型广场](https://yuhe.win/model-plaza) 中的名称完全一致（区分大小写）。
3. 详见 [API Base URL 路径与 404 排查](./guides/basics/api-base-url-path-troubleshooting.md)。
</details>

<details>
<summary><b>🟡 报错 429 或响应偏慢 / 流式中断</b></summary>
<br/>

1. 国内网络优先切换至国内直连线路 `https://api.yuhe.win`；海外或全局代理环境可切至 `https://cf.yuhe.win`。
2. 查看 [雨禾渠道状态](https://yuhe.win/monitor) 与 [网络状态](https://yuhe.win/network-status) 确认节点实时健康度。
3. 排查客户端并发与重试策略，详见 [429 限流与重试预算](./guides/basics/rate-limit-retry-budget.md) 与 [SSE 流式响应排查](./guides/basics/sse-streaming-debug.md)。
</details>

---

## 🏗️ 本地构建与维护说明

<details>
<summary><b>展开查看本地 MkDocs 构建、完整性门禁测试与一键发布命令</b></summary>

```bash
# 1. 创建独立虚拟环境并安装构建与测试依赖
uv venv .venv
uv pip install --python .venv/Scripts/python.exe -r requirements-docs.txt pytest

# 2. 严格模式构建静态站点（产出至 site/）
.venv/Scripts/mkdocs build --strict --clean

# 3. 运行雨禾品牌完整性与零外呼测试套件
.venv/Scripts/pytest -v

# 4. 本地临时预览（测完 Ctrl+C 停止）
.venv/Scripts/mkdocs serve
```

验收完成后，执行仓库内置脚本原子同步静态产物：

```powershell
pwsh -File scripts/deploy_guides.ps1 -DryRun
pwsh -File scripts/deploy_guides.ps1
```

</details>

---

## 💬 共建与反馈

- 🐛 发现步骤过时、字段变更或失效链接 → [提交教程纠错 Issue](https://github.com/1127363108/yuhe-ai-setup-guides/issues/new?template=guide-correction.yml)
- ➕ 希望补充某款新 AI 工具的接入指南 → [提交教程需求 Issue](https://github.com/1127363108/yuhe-ai-setup-guides/issues/new?template=guide-request.yml)
- ⭐ 如果这套中文教程帮到了你，欢迎点一个 **Star** 收藏仓库，方便随时查阅！

## 📄 开源许可

本仓库文档遵循 [MIT License](./LICENSE) 开源协议。

<div align="center">

<br/>

<img src="./guides/assets/images/github-footer-banner.png" alt="雨禾 AI 底部横幅" width="100%" />

**由 [雨禾 AI（yuhe.win）](https://yuhe.win) 独立维护 · 持续更新**

</div>
