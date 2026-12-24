---
title: OpenRouter MCP Server 中文教程：远程接入、PKCE OAuth、异步任务与安全边界
description: 详解 OpenRouter 官方托管远程 MCP 服务（https://mcp.openrouter.ai/mcp）在 Claude Code、Codex CLI、OpenCode、Cursor CLI 与 Claude Desktop 的接入配置、7 天 $10 限额 PKCE 密钥机制、25 个内置工具、MCP 2026-07-28 异步任务与常见排错。
last_verified: 2026-12-24
last_updated: 2026-12-24
applies_to: OpenRouter MCP（https://mcp.openrouter.ai/mcp）
reading_time: 约 8 分钟
rollback_level: 低（在客户端删除 MCP 项并撤销短期 PKCE Key）
---

# OpenRouter MCP Server 中文教程：远程接入、工具调用与安全边界

[← 返回教程目录](../教程总目录.md)

> 📝 **说明**：OpenRouter MCP 定位为**开发期与选型期辅助工具**（在编程代理中实时查模型目录、价格、榜单、余额并做对比试跑）。如果你的应用需要在国内低延迟稳定调用生产模型 API，应直接在代码或客户端中调用标准接口，可前往 [雨禾 AI 控制台](https://www.yuhe.win/keys) 获取分组 Key（国内直连 `https://api.yuhe.win/v1` / 海外加速 `https://cf.yuhe.win/v1`），不要把线上业务流量经由 MCP 代理转发。

**直接回答：OpenRouter MCP Server 是 OpenRouter 官方托管的远程 HTTP MCP 服务，统一端点为 `https://mcp.openrouter.ai/mcp`，无需在本地安装任何服务端进程或容器。** 客户端接入后经浏览器完成 PKCE OAuth 授权，OpenRouter 会自动签发一把独立的短期受限 API Key（固定最长 7 天过期、默认 `$10` 消费上限），让 Claude Code、Codex CLI、OpenCode、Cursor CLI 与 Claude Desktop/Web 在不离开编辑器的前提下检索实时模型与榜单、查询余额文档、试跑模型以及调用基于 MCP `2026-07-28` 的异步媒体/批处理任务。

## 1. OpenRouter MCP 解决什么问题（与直接调 API 的边界） {#overview}

在写代码或做技术选型时，大模型自身的训练知识往往滞后于最新的模型 ID、定价变动与评测排名。OpenRouter MCP 把实时目录与测试能力直接暴露给你的编程代理：

| 对比维度 | OpenRouter MCP Server | 直接调用模型推理 API（含雨禾等兼容网关） |
|---|---|---|
| **最佳用途** | 开发期实时查模型、比价、查榜单/文档、快速对比不同模型输出、查余额与成本明细 | 生产应用后端、批量高并发推理、低延迟线上服务、可控线路路由 |
| **部署方式** | 官方托管远程 HTTP 端点 `https://mcp.openrouter.ai/mcp`（本地零安装） | 通过 OpenAI / Anthropic SDK 或 HTTP 客户端直连 |
| **鉴权与风控** | PKCE OAuth 签发独立短期 Key（最长 7 天、默认 `$10` 上限） | 长期/轮换项目 API Key + 服务端限额与分组隔离 |

> ⚠️ **警告**：OpenRouter 官方明确说明——**只在开发构建期使用该 MCP**；应用上线后的真实模型调用请直接对接 API，不要把 MCP Server 当作生产推理网关。

## 2. 主流客户端接入配置 {#client-setup}

所有客户端均指向唯一有效远程端点 `https://mcp.openrouter.ai/mcp`（2026-06-24 之前的旧路径已废弃，详见排错节）。

### Claude Code {#setup-claude-code}

=== "macOS / Linux（Bash / zsh）"

    ```bash
    claude mcp add --transport http openrouter https://mcp.openrouter.ai/mcp
    claude mcp login openrouter
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    claude mcp add --transport http openrouter https://mcp.openrouter.ai/mcp
    claude mcp login openrouter
    ```

也可以在已打开的 Claude Code 会话中输入 `/mcp`，选中 `openrouter` 后点击 **Authenticate** 完成浏览器授权。

### Codex CLI {#setup-codex-cli}

=== "macOS / Linux（Bash / zsh）"

    ```bash
    codex mcp add openrouter --url https://mcp.openrouter.ai/mcp
    codex mcp login openrouter
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    codex mcp add openrouter --url https://mcp.openrouter.ai/mcp
    codex mcp login openrouter
    ```

### OpenCode {#setup-opencode}

将以下配置写入 `~/.config/opencode/opencode.json`（Windows 请对应放入用户配置目录）。OpenCode 会在首次调用工具时自动拉起浏览器 OAuth，无需额外手动登录命令：

```json
{
  "mcp": {
    "openrouter": {
      "type": "remote",
      "url": "https://mcp.openrouter.ai/mcp",
      "enabled": true
    }
  }
}
```

### Cursor CLI（`cursor-agent`）与 IDE {#setup-cursor}

Cursor CLI 与桌面 IDE 共用 `~/.cursor/mcp.json`（Windows 为 `%USERPROFILE%\.cursor\mcp.json`）。写入以下片段后执行 `cursor-agent mcp list` 核验：

```json
{
  "mcpServers": {
    "openrouter": {
      "url": "https://mcp.openrouter.ai/mcp"
    }
  }
}
```

> 📝 **说明**：如你使用的是已更名后的 Grok Build 桌面版/CLI，请参阅 [Cursor（现已更名为 Grok Build）配置教程](../coding-tools/cursor.md) 与 [Grok Build（`grok` CLI）教程](../coding-tools/grok-build.md) 确认当前配置文件路径。

### Claude Desktop / Claude Web {#setup-claude-desktop}

OpenRouter 尚未内置在 Claude 默认连接器目录中，需以自定义连接器（Custom Connector）添加：

1. 进入 **Settings → Connectors → Customize → Connectors**，点击 **`+`** 并选择 **Add custom connector**；
2. **Name** 填 `OpenRouter MCP`，**Remote MCP server URL** 填 `https://mcp.openrouter.ai/mcp`，**OAuth 字段全部留空**；
3. 点击 **Add** 保存，随后打开该连接器点击 **Connect** 完成浏览器授权。

> 💡 **提示**：部分企业/组织账号默认禁止成员添加自定义连接器；若界面中找不到 **Add custom connector**，请联系组织管理员确认策略。

## 3. 认证原理与最小权限安全边界 {#auth-security}

OpenRouter MCP 采用了无状态代理 + 短期受限子密钥机制，避免把你的主账号 Key 直接暴露给本地编辑器插件：

1. **401 发现与 PKCE 授权**：客户端首次发送未认证请求时，服务端返回 `401` 并指向 OpenRouter OAuth 授权服务器；客户端动态注册后，用户在浏览器同意页确认授权，服务端通过 PKCE 签发 Token。
2. **独立可吊销子密钥**：签发的 Token 本质上是一把标准 OpenRouter API Key，在控制台 [Keys 页面](https://openrouter.ai/settings/keys) 中显示为 `OpenRouter MCP: <app name>`，可随时单独吊销而不影响其他业务 Key。
3. **7 天硬上限与默认 `$10` 消费帽**：
   - 密钥生命周期**由服务端强制封顶 7 天**（即使客户端请求更长有效期也会被忽略）；
   - 如果你在 [Privacy Settings](https://openrouter.ai/settings/privacy) 中为个人或组织设置了更短的最大 Key 有效期，则自动取「策略值」与「7 天」中的较短者；
   - 默认附带 **`$10` 消费上限**（可在浏览器同意页上调低或调整），极大限制失控 Agent 循环调用带来的资损风险。
4. **数据外发边界**：OpenRouter MCP 本地不留状态，所有调用均经由 OpenRouter 转发。调用推理类工具（如 `send-message`）或 `send-feedback` 时，你传入的文本会发送给 OpenRouter 及对应上游模型供应商——**切勿在测试提示词或反馈中粘贴真实密钥、个人隐私数据或涉密源码**。

关于 MCP 通用权限模型与安全基线，可同步阅读 [MCP 入门与安全配置](../basics/mcp-basics-security.md)。

## 4. 核心工具速查（只读查询 vs 计费调用） {#tools-reference}

官方共提供四大类内置工具，使用前务必分清**免费元数据查询**与**会消耗余额的推理调用**：

| 分类 | 工具名称 | 是否消耗额度 | 核心用途 |
|---|---|---|---|
| **模型目录与路由** | `list-models`、`get-model`、`list-model-endpoints`、`list-providers`、`list-image-models`、`list-image-model-endpoints` | 否 | 实时检索模型 ID、上下文窗口、价格、工具调用成功率、ZDR/区域合规、供应商延迟与吞吐 |
| **榜单、文档与账务** | `list-benchmarks`、`list-daily-model-rankings`、`list-app-rankings`、`list-task-classifications`、`search-docs`、`get-credits`、`get-generation`、`ping` | 否 | 查询 Artificial Analysis 指标与 Design Arena ELO、流量趋势、官方文档、剩余余额与单次生成费用明细 |
| **同步试跑与评测** | `send-message`、`spawn-ori-eval`、`install-ori-harness`、`send-feedback` | `send-message` **计费**；`send-feedback` 及仅返回操作指南的 `spawn-ori-eval`、`install-ori-harness` 本身免费（按指南实际执行 Ori 评测时另按模型用量计费） | 直接向指定模型发测试消息（支持 `:online` 联网、`:nitro` 高速、`:floor` 最低价、`:free` 免费后缀），返回 `generation_id` 供 `get-generation` 核对真实花费 |
| **异步媒体与批处理** | `generate-image`、`generate-speech`、`generate-video`、`get-video`、`send-batch`、`get-batch`、`list-batches` | 推理/生成 **计费**；查询免费 | 图像生成/编辑（`n` 为 `1`–`4`）、语音合成（返回 24h 签名链接）、视频生成与 Batch API 24h 折扣批处理 |

### 最小连通性验证 {#minimal-verification}

接入并完成 OAuth 后，先在你的编程代理中执行两条**零费用只读指令**验证连通性，再按需试跑一条小额 `send-message`：

```text
1. 调用 OpenRouter MCP 的 ping 和 get-credits，确认连接正常并告诉我当前剩余额度。
2. 用 list-models 和 list-benchmarks 查出当前支持工具调用、上下文 >= 128k 且性价比靠前的 3 个编程模型，列出价格与服务商策略。
3. （可选计费测试）用 send-message 向其中一个低价或 :free 模型发送“只回复 OK”，再用返回的 generation_id 调用 get-generation 核对实际耗时、费用与服务商。
```

## 5. 异步任务（MCP `2026-07-28` Tasks 扩展） {#async-tasks}

视频生成、多图生成、语音合成与 Batch API 往往耗时长达数十秒甚至数小时，保持同步 HTTP 长连接极易超时断开。OpenRouter MCP 原生实现了 MCP `2026-07-28` 引入的 **`io.modelcontextprotocol/tasks`** 异步任务扩展，覆盖四项长耗时工具：

- `generate-image`（单次任务支持 `n` 取 `1`–`4`，每张图片分别计费；注意 **`n > 1` 必须走 task-augmented 异步调用**）；
- `generate-speech`；
- `generate-video`；
- `send-batch`。

工作机制与客户端差异：

- **自动协商，无需手动改配置**：凡协商支持 MCP `2026-07-28` 且声明 `io.modelcontextprotocol/tasks` 能力的客户端（如 **Claude Code、Claude Desktop、Claude Web**），服务端会立刻返回任务句柄（`resultType: "task"`），客户端再通过 `tasks/get` 轮询拉取最终结果；服务端本身保持无状态，每次 `tasks/get` 均校验你的 API Key，确保仅本人可读结果。
- **2025 版协议客户端自动回退同步**：使用旧版 MCP 协议的客户端（如当前 **Codex CLI、Cursor、OpenCode**）会自动收到同步响应；其中 `generate-video` 会短时等待后返回 `job_id`，再由代理调用 `get-video` 轮询状态。

关于 MCP 2026 新规范与异步扩展的底层机制，可延伸阅读 [MCP 2026-07-28 新规范与迁移](../basics/mcp-2026-07-28.md) 与 [MCP 2026 年 11 月扩展](../basics/mcp-extensions-2026-11.md)。

## 6. 常见问题与排错 {#troubleshooting}

| 问题现象 | 根因定位 | 解决方案 |
|---|---|---|
| 点击 Connect 后立刻报错“无法注册登录服务” | 配置了 2026-06-24 之前已停用的旧 URL（`https://openrouter.ai/mcp/mcp` 或 `https://openrouter.ai/mcp`） | 彻底删除旧配置，重新添加正确端点 **`https://mcp.openrouter.ai/mcp`** |
| 之前能用，隔了一周突然报 `401` / 认证错误 | OAuth 签发的专用 MCP Key 到达 **7 天强制过期上限**（或命中了组织更短的有效期策略，或在后台被手动吊销） | 重新执行对应客户端的登录命令（如 `claude mcp login openrouter`、`codex mcp login openrouter` 或点击重新连接） |
| 添加完配置没有自动弹出浏览器登录页 | 不同客户端对 OAuth 自动触发实现不同 | 显式运行登录命令，或在 Claude Code 内执行 `/mcp` 选择 Authenticate |
| 调用 `generate-image` 设置 `n=2` 以上失败 | 客户端未协商 `io.modelcontextprotocol/tasks` 异步任务扩展 | 改用 `n=1` 分次调用，或切换支持 MCP `2026-07-28` Tasks 的客户端 |
| 触发消费上限拒绝推理 | 默认 `$10` 限额已用尽 | 前往 OpenRouter 控制台 Keys 页面检查对应 `OpenRouter MCP: <app name>` 密钥用量，重新授权并设置合理预算上限 |

## 7. 验收清单 {#checklist}

- [ ] 客户端配置指向当前有效端点 `https://mcp.openrouter.ai/mcp`（非历史废弃路径）；
- [ ] 已在浏览器 OAuth 同意页确认合理的消费上限（建议开发测试保持 `<= $10`），并在控制台可见独立标签 Key；
- [ ] `ping` 与 `get-credits` 只读调用返回正常；
- [ ] 团队已明确区分开发期 MCP 查询与生产期直连 API，不将生产流量走 MCP；
- [ ] 未在 `send-message` 或 `send-feedback` 中发送真实密钥、客户 PII 或未脱敏代码。

## 7.1 2026-12 平台与 MCP 能力增量 {#updates-2026-12}

- **MCP Async Tasks 正式落地（2026-12-20）**：音视频、图像生成及大批量处理任务可通过 MCP 异步任务在后台执行，客户端无需改配置即可避免长时同步调用超时阻塞。
- **底层平台隐私与批处理演进**：OpenRouter 近期同步上线了 **`:tee` 加密推理**、**Verified ZDR（经核验零数据保留）**、提供商安全透明度表以及支持多模态的 **Batch API**；在 MCP 中检索并对比模型时，可直接结合这些隐私与合规维度做生产选型。

## 8. 官方来源 {#official-sources}

- [OpenRouter 官方文档：OpenRouter MCP Server](https://openrouter.ai/docs/guides/overview/mcp-server)
- [OpenRouter MCP 入口页](https://openrouter.ai/mcp)
- [OpenRouter Keys 与隐私有效期设置](https://openrouter.ai/settings/keys)
- [MCP 2026-07-28 新规范与迁移（本站教程）](../basics/mcp-2026-07-28.md)
