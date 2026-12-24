---
title: Cursor（现已更名为 Grok Build）API Key 配置：Override Base URL、验证与 Agent 限制
description: Cursor 已于 2026-11-30 正式更名为 Grok Build。本文保留原链接，说明更名兼容边界、桌面版 BYOK 与 Override Base URL 配置及 Agent 限制，并导流至 Grok Build 终端与多协议配置教程。
last_verified: 2026-12-24
last_updated: 2026-12-24
applies_to: Grok Build 桌面版（原 Cursor BYOK）
reading_time: 约 8 分钟
rollback_level: 低（关闭 Override Base URL 即可回退）
---

# Cursor（现已更名为 Grok Build）接入自定义 OpenAI 兼容 API：配置、验证与限制说明

[← 返回教程目录](../教程总目录.md)

> ❗ **重要｜品牌更名公告（2026-11-30）**：Cursor 已于 **2026-11-30** 正式更名为 **Grok Build**。原 Cursor 桌面编辑器现为 **Grok Build 桌面版**，Slack / GitHub / Linear / Jira 等协作集成的触发标识由 `@Cursor` 同步更名为 `@Build`；**原有第三方模型支持（如 Claude、Gemini 等）与既有配置继续兼容**。
>
> - 如果你希望安装并使用开源终端代理 **`grok` CLI/TUI**、通过 `~/.grok/config.toml` 配置自定义 OpenAI / Anthropic 兼容端点、使用无头模式或 ACP 编辑器嵌入，请直接前往 **[Grok Build（`grok` CLI）完整配置教程](grok-build.md)**；
> - 如果你正在使用桌面版（原 Cursor / 现 Grok Build 桌面版）的 BYOK（自带 API Key）功能，可继续按本文步骤配置与验收。

> 📝 **说明**：本文适用于任何符合对应协议的 API。还没有测试 Key 时，可查看 [雨禾 AI 控制台](https://www.yuhe.win/keys)（国内直连 `https://api.yuhe.win` / 海外加速 `https://cf.yuhe.win`），并在 [模型广场](https://www.yuhe.win/model-plaza) 复制准确模型 ID。

**直接回答：Cursor（现已更名为 Grok Build 桌面版）的 API Key 配置入口位于 Models 设置中。** `Override Base URL` 只改变部分受支持请求的目标地址，不代表 Agent、Tab 补全和全部内部能力都会经过该接口；如需完整的自定义多协议端点与终端 Agent 能力，建议优先使用 [Grok Build（`grok` CLI）](grok-build.md)，并先按 [API 中转站选择与使用指南](../basics/api-relay-guide.md) 验证协议，再分别测试 Chat 与 Agent 两条链路。

## 1. 先看结论：桌面版 BYOK 的兼容范围比普通聊天客户端窄 {#overview}

原 Cursor 桌面版（现 Grok Build 桌面版）支持在 `Settings → Models` 中填写自己的 API Key，但官方 BYOK 边界明确：

- 自定义 Key 主要适用于标准聊天模型；
- Tab Completion 等依赖专用模型的功能仍使用内置服务；
- OpenAI BYOK 官方默认只承诺标准、非推理聊天模型；
- 即使使用自己的 Key，部分请求仍会经过官方后端完成最终提示词组装；
- “填写了自定义 Base URL”并不代表全部内置模型、Agent、补全和后台功能都会走该地址。

因此，桌面版 BYOK 更适合把 OpenAI 兼容接口用于普通 Chat 或部分模型调用。若你的核心诉求是让编程 Agent 完整走自定义 OpenAI / Anthropic 兼容接口，优先考虑 [Grok Build（`grok` CLI）](grok-build.md)、[Cline](cline.md) 或 [Continue](continue.md)。

## 2. 支持能力速查 {#capability-matrix}

| 能力 | 自定义 OpenAI 兼容接口的预期情况 |
|---|---|
| 标准 Chat | 兼容性最好，仍需实际验证 |
| 自定义模型 ID | 取决于当前版本是否提供添加模型入口 |
| Agent 工具调用 | 不保证；依赖模型、接口和当前桌面版实现 |
| 推理模型 | OpenAI BYOK 官方文档通常不承诺全兼容 |
| Tab Completion | 不走自定义 Key，继续使用内置模型 |
| Apply、索引、后台模型 | 可能依赖自有后端服务，不应视为完全 BYOK |
| 完全直连 | 否；请求仍可能经过桌面端所属后端组装 |

## 3. 准备清单 {#prerequisites}

- 桌面版账号（原 Cursor 账号或 Grok Build 账号）；
- 有效 API Key（建议先用小额测试 Key）；
- 服务商明确提供的 OpenAI 兼容 Base URL；
- 可用的准确模型 ID；
- 一个不含敏感数据的测试项目；
- 服务端至少能处理流式 `POST /v1/chat/completions`。

不要把控制台中的“网站地址”“充值地址”当成 Base URL，也不要把完整的 `/chat/completions` 请求路径填进 Base URL。

## 4. 安装与迁移说明 {#installation}

1. 前往官方下载页（原 [cursor.com/downloads](https://cursor.com/downloads) 或 Grok Build 入口 [x.ai/cli](https://x.ai/cli)）获取匹配 Windows、macOS 或 Linux 的安装包；
2. 完成安装并登录账号（原 Cursor 订阅与第三方模型配置继续兼容，团队集成触发词注意由 `@Cursor` 更新为 `@Build`）；
3. 如需从 VS Code 迁移扩展与快捷键，在设置中的 `General → Account` 使用 VS Code Import。

打开设置的常用快捷键是 `Ctrl/Cmd + Shift + J`，也可通过命令面板搜索设置入口。

## 5. 配置 API Key 与 Base URL {#configure-api-key}

不同版本的设置项名称在更名前后可能略有变化（例如 `Cursor Settings` / `Grok Build Settings`），按以下顺序查找：

1. 打开桌面版设置（`Settings`）；
2. 进入 `Models`；
3. 找到 `API Keys` 或 OpenAI 配置区；
4. 启用 OpenAI API Key；
5. 在 Key 输入框填写你的测试 API Key（占位示例）：

   ```text
   YOUR_API_KEY
   ```

6. 如果界面提供 `Override OpenAI Base URL`，启用后填写服务商给出的地址（例如雨禾 AI 国内直连 `https://api.yuhe.win/v1`，海外加速 `https://cf.yuhe.win/v1`）：

   ```text
   https://api.yuhe.win/v1
   ```

7. 点击 `Verify`；
8. 在模型列表选择或添加控制台给出的准确模型 ID。

### 当前版本没有 Base URL 入口怎么办 {#no-base-url-entry}

不要修改客户端内部数据库、Secret Storage 或未公开配置来“强行写入”。如果当前桌面版本只显示官方 API Key 而没有 `Override OpenAI Base URL`，说明该版本没有可依赖的通用自定义端点配置路径。此时可改用官方终端版 [Grok Build（`grok` CLI）](grok-build.md)（原生通过 `~/.grok/config.toml` 支持任意 OpenAI / Anthropic 兼容端点），或选用 [Cline](cline.md)、[Continue](continue.md)。

### Base URL 应该填到哪一层 {#base-url-format}

填写服务商在 OpenAI 兼容教程中明确给出的地址，常见形式是：

```text
https://api.yuhe.win/v1
```

但不能仅凭“常见形式”手工拼接。部分网关包含额外前缀，删掉或重复添加 `/v1` 都会导致 `404`。

## 6. 模型 ID 的正确填写方式 {#model-id-rules}

模型 ID 是请求 JSON 中 `model` 字段的实际值，不是宣传名称。例如控制台可能同时展示：

- 显示名称：便于人阅读；
- 模型 ID：供 API 请求使用；
- 分组或渠道：平台内部路由信息，不应填入客户端。

只复制“模型 ID”。区分大小写，不要自行去掉日期、版本后缀或厂商前缀。

如果桌面版模型选择器无法添加任意名称，说明当前版本只接受其识别的模型集合。这时即便接口本身兼容，也可能无法在桌面版中选择该模型，可改用 `grok` CLI 自定义 `[model.<name>]` 块绕过 UI 列表限制。

## 7. 分层验证：不要一上来就跑大型 Agent 任务 {#layered-verification}

### 第一步：设置页验证 {#verify-step-1}

点击 `Verify`。成功只代表认证和基础请求通过，不代表 Agent、工具调用和长上下文全部兼容。

### 第二步：纯聊天验证 {#verify-step-2}

新建一个 Chat，先不要附加代码库，输入：

```text
只回复：连接成功
```

### 第三步：只读代码理解 {#verify-step-3}

打开一个测试项目，使用 Ask 或只读模式：

```text
请只读取当前文件并概括它的职责，不要修改文件，不要运行命令。
```

### 第四步：小范围编辑 {#verify-step-4}

选中几行测试代码，让编辑器添加注释或做一次可人工核对的小改动。检查 diff 后再接受。

### 第五步：Agent 验证 {#verify-step-5}

只有前四步正常后，再测试一个可回滚的小任务：

```text
为这个纯函数补一个单元测试。执行前先说明计划；不要安装新依赖。
```

若 Chat 正常、Agent 报工具或参数错误，通常是兼容边界，而非 Key 失效。

## 8. Agent 与工具调用的真实限制 {#agent-limitations}

Agent 会读取代码、发送工具定义、调用终端并进行多轮交互。OpenAI 兼容接口若只实现“输入文本、返回文本”，通常不足以支撑 Agent。

完整 Agent 至少要求：

- 正确接收 OpenAI 风格的 `tools` 和 `tool_choice`；
- 流式返回工具调用名称和增量参数；
- 保留多轮 `tool` 消息；
- 能处理较长的系统提示和项目上下文；
- 不删除客户端使用的请求字段；
- 在上下文超限、限流时返回标准、可解析的错误。

桌面版官方 BYOK 页面并未承诺通用 OpenAI 兼容网关可完整支持全部 Agent 特性，因此不要把“Chat 能回复”等同于“Agent 全功能兼容”。

## 9. 与内置模型共存时的注意事项 {#coexistence-notes}

`Override OpenAI Base URL` 是 OpenAI 路径的全局覆盖项。启用后：

- OpenAI 系列请求可能全部指向自定义地址；
- 某些内置模型可能暂时不再可用；
- 同时启用多个 BYOK 供应商时可能出现路由冲突；
- 关闭 Override 后才会恢复默认 OpenAI 路径。

实际切换时建议一次只启用一组自定义 OpenAI 配置，并新建 Chat 验证，避免旧会话继续引用旧模型。

## 10. 隐私与代码安全 {#privacy-security}

即使在桌面版中填写自定义 API Key，部分请求仍可能经过官方后端进行最终提示词组装。这意味着“使用自己的 Key”不等于“代码只在本机与接口服务商之间传输”。

建议：

- 在 `Settings → General → Privacy Mode` 检查隐私设置；
- 不向公共或个人 Key 发送生产密钥、客户数据和未脱敏日志；
- 用 `.cursorignore`（或对应项目忽略规则）、项目权限与仓库结构排除不应进入上下文的文件；
- 不把 `.env`、私钥、云凭据、数据库导出文件主动附加到 Chat；
- 若组织要求请求必须直连自定义网关或自托管代理，优先使用 [Grok Build（`grok` CLI）](grok-build.md) 或前置 [Tokedex 模型路由网关](../self-hosted/tokedex.md)。

### CVE-2026-70094：打开陌生文件夹零点击 RCE 风险与防护 {#cve-2026-70094}

> ⚠️ **高危安全预警（2026-12-21 披露）**：Pluto Security 披露了波及多款 VS Code 分支 AI IDE 的零点击远程代码执行漏洞 **`CVE-2026-70094`**（源于底层 VS Code 内置 JavaScript Debugger 绕过 Restricted Mode 信任检查，打开不受信任文件夹即可在弹窗询问前执行恶意代码）。微软已于 `2026-11-10` 在上游 **VS Code `1.145.3`** 修复该漏洞，但衍生桌面编辑器存在同步滞后——Pluto 报告实测 **Grok Build 桌面版（原 Cursor，`3.34.14`）** 于 `2026-12-13` 测试时仍受影响（截至 `2026-12-21` 披露表仍待厂商确认修复版本；注意：此漏洞影响的是 VS Code 分支桌面编辑器，不涉及开源 Rust 终端 [`grok` CLI](grok-build.md)）。

**实操自查、升级与隔离防护动作**：

1. **核查底层 VS Code 版本并第一时间升级**：检查桌面版安装目录中的 `product.json`（确认所基于的 VS Code 版本是否已达 **`>= 1.145.3`**），并在厂商发布包含该修复的新版后立即升级至已修复最低安全版本（切勿锁定在受影响旧版本）；
2. **未确认合入修复前严禁直接打开陌生仓库**：在确认已升级至修复版之前，**把“用桌面 IDE 打开陌生文件夹看一眼”视同直接运行代码**——陌生开源仓库或外发压缩包请先通过浏览器、纯文本工具、或在一次性容器 / 虚拟机中隔离审阅；
3. **最小权限与疑似触发回滚**：切勿在保存着生产 SSH 私钥、云凭据或全权限 API Key 的主力用户目录下试跑陌生项目；若曾在未修复版本中直接打开过可疑外部仓库，应立即关闭编辑器、核查异常子进程与持久化启动项，并按 [API Key 泄露应急响应](../basics/api-key-leak-response.md) 轮换本机暴露的凭据与 API Key。

## 11. 常见错误 {#troubleshooting}

更详细的模型列表与 Agent 排错步骤见 [Cursor（现 Grok Build）自定义模型不可用排查](cursor-model-availability.md)。

### Verify 失败或 401 {#error-401}

- Key 复制不完整或已失效；
- Base URL 与 Key 不属于同一个服务；
- Key 前后混入空格或换行；
- 网关认证头与 OpenAI Bearer 认证不兼容；
- 当前版本不接受该通用端点。

重新复制 Key，不要在截图或日志中展示完整值。

### 404 / Not Found {#error-404}

- Base URL 少了或重复了 `/v1`；
- 填入了 `/v1/chat/completions` 完整路径；
- 服务商给的是其他客户端协议地址；
- 模型请求被发往了错误路径。

### Model not found {#error-model-not-found}

- 把显示名称当成模型 ID；
- 模型 ID 大小写或后缀不一致；
- 当前 Key 没有该模型权限；
- 桌面版选择器不接受该自定义 ID。

### Chat 可用，Agent 不可用 {#error-agent-unavailable}

这是最常见的部分兼容：接口不支持原生工具调用，或客户端对该模型未启用 Agent。改用明确支持工具调用的模型，或切换到 [Grok Build（`grok` CLI）](grok-build.md)、[Cline](cline.md) 等对自定义端点支持更完整的工具。

### 429 / Rate limit {#error-429}

缩短任务、减少并行 Agent、等待限流窗口恢复。不要无限自动重试，否则会快速消耗额度。

### Tab Completion 仍计入官方用量 {#error-tab-completion}

这是预期行为。官方明确说明 Tab Completion 等专用功能继续使用内置模型，不走自定义 Key。

## 12. 回滚到默认配置 {#rollback}

1. 打开 `Settings → Models`；
2. 关闭 `Override OpenAI Base URL`；
3. 禁用或移除自定义 OpenAI Key；
4. 重新选择内置模型；
5. 新建 Chat，不要继续复用旧会话；
6. 若界面状态异常，完整退出并重启桌面应用。

不要通过删除应用配置目录来回滚，除非你已备份编辑器设置且普通切换无效。

## 13. 什么时候不建议用桌面版 BYOK 接中转 API {#when-to-switch}

以下情况建议换用 [Grok Build（`grok` CLI）](grok-build.md)、[Cline](cline.md) 或 [Continue](continue.md)：

- 必须让所有 Agent 请求都走自定义接口；
- 需要任意模型 ID；
- 需要完全可控的请求格式（OpenAI Chat Completions / Responses / Anthropic Messages）；
- 服务端只支持特定 OpenAI 兼容字段组合；
- 组织要求请求不得经过桌面端云后端；
- 需要将 Chat、Agent、补全、Embedding 分别配置到不同端点。

## 14. 官方资料与相关教程 {#references}

- [Grok Build（`grok` CLI）安装与自定义模型教程](grok-build.md)
- [Cursor / Grok Build 自定义模型不可用排查](cursor-model-availability.md)
- [Grok Build 官方终端主页（x.ai/cli）](https://x.ai/cli)
- [Cursor / Grok Build 下载页](https://cursor.com/downloads)
- [Cursor API Keys 文档](https://docs.cursor.com/settings/api-keys)
- [Cursor 隐私与安全说明](https://docs.cursor.com/account/privacy)
- [Pluto Security：CVE-2026-70094 多款 VS Code 分支 AI IDE 零点击 RCE 披露（2026-12-21）](https://pluto.security/blog/ai-ides-zero-click-rce/)

## 常见问题 FAQ {#faq}

### Cursor 更名为 Grok Build 后，我原来的配置和第三方模型还能用吗？ {#faq-rebrand}

可以继续使用。2026-11-30 更名后，桌面编辑器升级为 Grok Build 桌面版，第三方模型（如 Claude、Gemini）与原有配置继续兼容；仅协作工具（Slack / GitHub / Linear / Jira）中的提及词从 `@Cursor` 变为 `@Build`。如需更自由的自定义端点能力，建议搭配终端版 [Grok Build（`grok` CLI）](grok-build.md)。

### Override Base URL 打开后为什么 Agent 仍不可用？ {#faq-override-agent}

因为桌面版 BYOK 与自定义 Base URL 的覆盖范围有限，Agent 还可能依赖官方后端和特定模型能力。普通对话成功不能替代 Agent 验收。

### 连接失败先检查什么？ {#faq-connect-fail}

先核对 Key、Base URL 拼接、模型开关和接口协议，再检查网络代理。保留状态码，但不要公开完整密钥。

> 界面和兼容范围可能随版本变化。若官方文档与本文不一致，以 Grok Build / Cursor 当前官方文档和客户端实际界面为准。
