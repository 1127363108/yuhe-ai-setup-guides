---
title: Google Antigravity 安装、安全升级与 Agent 工作流边界
description: 含 Antigravity App v2.43.1（Gemini Helium 4 档思考、Remote Agents 全个人套餐、Workspace Trust）、历史 v2.40.1/v2.41.1 磁盘写入修复、Antigravity IDE 分支 CVE-2026-70094 零点击 RCE 防护与 MCP 配置边界。
last_updated: 2026-12-24
applies_to: App v2.43.1 / CLI v1.5.30 / IDE v2.10.0（公开日志）
reading_time: 约 8 分钟
rollback_level: 低（仅编辑 MCP 配置与工作区权限）
---

# Google Antigravity 安装、Agent 工作流与模型边界

[← 返回教程目录](../教程总目录.md)

**直接回答：** Google Antigravity 是面向多 Agent 开发流程的编程环境（含独立版本线的 **Antigravity App**、**Antigravity CLI**、**Antigravity IDE** 及 Web/移动端）。**桌面 App 用户请升级至最新公开版 `v2.43.1`（`2026-12-24`）**，已内置全套餐 **Gemini Helium**（4 档思考）、全个人套餐 Remote Agents、`/theme` 自定义主题与 Workspace Trust，并延续了 `v2.40.1`/`v2.41.1` 的后台磁盘 I/O 修复；**使用 VS Code 分支 Antigravity IDE（独立版本线 `v2.8.0–v2.10.0`）的用户请重点查看下方 `CVE-2026-70094` 零点击 RCE 防护**。Antigravity 仍不提供通用任意 OpenAI 兼容主模型 Base URL 入口，自定义端点任务请搭配 [OpenCode](opencode.md)、[Cline](cline.md) 或 [Magpie](magpie.md) 使用。

> ⚠️ **版本线区分与升级提醒**：Antigravity 官方公开日志并行维护多条版本线——当前 **App 最新 `v2.43.1`**（修复登录用户语言菜单，延续 `v2.40.1`/`v2.41.1` 降低后台异常磁盘写入的修复）、**CLI 最新 `v1.5.30`**、**VS Code 分支 Antigravity IDE 最新 `v2.10.0`**。请按自己实际使用的客户端分别升级，并在 IDE 分支确认合入 `CVE-2026-70094` 修复前避免直接打开陌生仓库目录。

### 2026 年 12 月近期重点更新速览 {#recent-updates-2026-12}

| 更新项 | 所在版本 / 范围 | 要点 |
| :--- | :--- | :--- |
| **App 最新修复与增强** | App `v2.43.0` / `v2.43.1`（12-22 / 12-24） | 新增增强文件查看器、`/theme` 自定义主题插件、桌面端与 Remote Agents 插件同步、**全个人 Google 账号开放 Remote Agents**、开始推送 **Workspace Trust** 与多语言支持（`v2.43.1` 修复语言菜单显示） |
| **Gemini Helium 全套餐上线** | 全平台模型更新（2026-12-18） | 覆盖全部个人与 Gemini for business 套餐，提供 **4 档思考级别**（`Low`、`Medium`、`High` 默认、`Extra`），强化并行子代理与 Orchestrator 执行表现 |
| **降低后台异常磁盘写入** | App `v2.40.1` / `v2.41.1` | 修复活跃会话与长后台命令中的过度磁盘 I/O，保护本机 SSD |
| **分区设置、浏览器 Add to Chat、防意外退登** | App `v2.41.2` / `v2.41.3` / `v2.42.0` | 设置页按 Preferences / Agent / System 分区，恢复桌面端内联 HTML 与产物预览 |
| **五项远程体验更新** | App / Web / CLI 陆续推送 | 侧栏 Remote Control 对话、语音听写、Web 端 Live Voice（双向实时语音）、Web 增强文件查看器、多轮 `/btw` 侧边提问 |
| **个人 Gemini API Key 与 Agent Plugins 1.1.0** | App `v2.39.0`（2026-12-08） | 支持本地会话分叉、个人 Gemini API Key、合并后 `Request Review` 权限预设与 [Agent Plugins 1.1](../basics/agent-skills.md#agent-plugins-1-1) 可移植 Hooks |

## 1. Antigravity 是什么

Google Antigravity 是面向 Agent 开发流程的编程环境。它既保留编辑器工作区，也提供 Agent Manager，让多个 Agent 处理规划、编码、终端和浏览器任务，并通过任务产物帮助用户审查执行过程。

它适合：

- 让 Agent 在真实项目中完成多步骤开发任务；
- 同时查看代码修改、终端命令和浏览器验证；
- 使用 MCP Server 扩展外部工具；
- 在产品提供的模型列表中切换模型。

它不是一个通用 API 客户端。MCP 中配置第三方服务的 API Key，也不等于给 Antigravity 主模型配置了任意 Base URL。

## 2. 安装与登录

从 [Antigravity 官方网站](https://antigravity.google/) 下载对应系统版本，完成安装后使用 Google 账号登录。

首次启动建议：

1. 选择一个不包含生产密钥的测试项目；
2. 检查工作区信任和终端权限；
3. 查看 Agent 的命令审批设置；
4. 确认当前选择的模型；
5. 再开始第一个任务。

产品迭代较快，系统版本要求和可用模型以下载页及客户端界面为准，不在教程中写死容易过期的模型清单和额度数字。

## 3. 编辑器与 Agent Manager

Antigravity 主要有两类工作界面：

- **Editor**：查看和编辑代码、打开终端、处理具体文件；
- **Agent Manager**：创建、分派和观察多个 Agent 任务。

刚开始使用时，不要同时启动多个会修改同一文件的任务。更稳妥的顺序是：

1. 让 Agent 只读分析项目；
2. 审查它识别出的目标文件；
3. 要求给出改动计划；
4. 批准一个小范围修改；
5. 查看 diff；
6. 运行测试；
7. 再扩大任务范围。

## 4. 第一次验证

在测试仓库中创建一个简单文件：

```text
README.md
```

向 Agent 提交：

```text
请先只读检查这个项目，说明它目前包含什么。不要修改文件，也不要执行安装命令。
```

确认只读分析符合预期后，再提交：

```text
请在 README.md 中增加“本地开发”章节，只写一条启动说明。修改前先展示计划，修改后运行 git diff。
```

验收时至少看三处：

- Agent 是否只改了指定文件；
- 终端是否执行了未授权命令；
- 最终说明是否与实际 diff 一致。

## 5. 模型选择与能力边界

在 Agent 面板或模型选择器中选择当前账号可用的模型。模型可用性、额度和消耗方式可能随账号方案、地区及产品策略变化，应以客户端实时显示为准。

截至本次核验，官方公开资料能够确认 Antigravity 提供模型选择，但没有提供一个面向所有用户、可填写任意 OpenAI-compatible Base URL 的通用主模型配置流程。因此：

- 不要照搬其他编辑器的 `OPENAI_BASE_URL` 配置；
- 不要把项目 `.env` 中的模型 Key误认为 Antigravity 自身的模型 Key；
- 不要修改内部文件尝试注入未经文档支持的 Provider；
- 需要任意自定义端点时，选择官方明确支持 Custom Provider 的工具。

## 6. MCP Server

Antigravity 支持安装和管理 MCP Server。Google 官方示例中的 Antigravity IDE 可通过 Agent 面板进入：

```text
MCP Servers → Manage MCP Servers → View raw config
```

新版本 Antigravity 的 MCP 配置可能与 Antigravity CLI 共用：

```text
~/.gemini/config/mcp_config.json
```

示例结构：

```json
{
  "mcpServers": {
    "example-docs": {
      "serverUrl": "https://mcp.example.com",
      "headers": {
        "Authorization": "Bearer YOUR_MCP_TOKEN"
      }
    }
  }
}
```

这段内容仅说明结构。实际字段、认证头和 URL 必须来自目标 MCP Server 的官方文档。

配置后返回 Installed MCP Servers 并刷新。如果工具没有出现，依次检查 JSON 语法、网络、认证信息和服务器日志。

## 7. 安全设置

Agent 可以执行终端命令和浏览器操作，因此应把它当作拥有本机操作能力的软件：

- 不在提示词中粘贴生产密钥；
- `.env`、证书和账户文件加入忽略规则；
- 删除、部署、付款和发布操作保留人工确认；
- 第三方 MCP 只授予完成任务所需的最小权限；
- 不把工作区直接指向整个用户主目录；
- 审查 Agent 生成的命令和网页操作记录；
- 重要项目先提交或创建独立分支。

项目中需要使用 Gemini API Key 时，应保存在 `.env` 等未提交文件中，并设置 API 限制和轮换方案。这个 Key服务于你开发的应用，不代表 Antigravity 主模型已经切换为该 API。

### Antigravity IDE 分支 `CVE-2026-70094` 零点击 RCE 防护 {#cve-2026-70094}

> ⚠️ **VS Code 分支 IDE 安全预警（2026-12-21 披露）**：Pluto Security 披露的多款 VS Code 分支 AI IDE 零点击 RCE 漏洞 **`CVE-2026-70094`**（上游微软已在 **VS Code `1.145.3`** 修复），在 `2026-11-30` 测试中确认波及 **Antigravity IDE `2.8.0`**（注意：这是独立于 App `v2.43.1` 的 VS Code 分支 IDE 版本线，当前公开最新为 **`v2.10.0`**）。Google 已于 `2026-11-21` 确认该漏洞并推进修复，但在官方日志明确标出已同步上游修复前，IDE 用户切勿掉以轻心。

**实操防护与应急步骤**：

1. **核查底层 VS Code 版本并第一时间升级 IDE**：查看 Antigravity IDE 安装目录中的 `product.json` 确认其基于的 VS Code 版本是否已达 **`>= 1.145.3`**，官方发布含修复的 IDE 版本后立即升级（注意：升级独立的 Antigravity App `v2.43.1` 不会修复 IDE 分支的 `CVE-2026-70094`）；
2. **隔离打开陌生代码库**：在确认 IDE 已合入上游修复前，**不要用 Antigravity IDE 直接打开来源不明的仓库文件夹**，先用浏览器、只读文本工具或一次性容器/虚拟机排查可疑配置文件；
3. **疑似触发后的回滚与止损**：若曾在受影响 IDE 版本中直接打开过陌生项目，立即退出 IDE、核查本机异常后台进程与启动项，并轮换该机器上可被读取的云凭据、SSH 密钥与 API Key。

## 8. 常见问题

| 现象 | 排查方法 |
|---|---|
| 模型列表和教程截图不同 | 以当前客户端和账号显示为准，模型目录会变化 |
| 找不到 Base URL | 当前没有可证实的通用自定义主模型入口，不要套用其他 IDE 教程 |
| Agent 修改范围过大 | 缩小任务、明确允许文件、要求先展示计划和 diff |
| 终端命令被拒绝 | 检查工作区信任、审批策略和系统权限 |
| MCP 工具不显示 | 校验配置 JSON、刷新 MCP 列表并查看目标服务认证要求 |
| 浏览器任务失败 | 检查站点登录状态、弹窗和浏览器权限，避免在敏感账户上直接试跑 |
| 配额不足 | 查看客户端的实时额度提示；切换可用模型或等待额度恢复 |

## 9. 官方来源 {#official-sources}

- [Google Antigravity 官网](https://antigravity.google/)
- [Antigravity 官方更新日志（App & CLI Changelog）](https://www.antigravity.google/docs/changelog)
- [Antigravity 官方文档](https://www.antigravity.google/docs/home)
- [Antigravity IDE Overview](https://www.antigravity.google/docs/ide-overview)
- [Google Developers Blog：Introducing Google Antigravity](https://developers.googleblog.com/en/build-with-google-antigravity-our-new-agentic-development-platform/)
- [Google Codelab：在 Antigravity 配置 MCP](https://codelabs.developers.google.com/developer-knowledge-mcp-antigravity)
- [Pluto Security：CVE-2026-70094 多款 VS Code 分支 AI IDE 零点击 RCE 披露（2026-12-21）](https://pluto.security/blog/ai-ides-zero-click-rce/)
