---
title: Tokedex 自托管模型路由与 Token 成本管理网关配置教程
description: 覆盖 Artificial Analysis 开源 Tokedex（v0.1.9，MIT）的 Docker 部署、自定义兼容上游（无尾部 /v1、AA_OPERATOR_KEY_、接入雨禾 AI）、分权预算 Key、连接 Claude Code/Codex/Grok Build/OpenCode 与官方排错。
last_verified: 2026-12-19
last_updated: 2026-12-19
applies_to: Tokedex v0.1.9（MIT）
reading_time: 8 分钟
rollback_level: 备份 gateway-data 卷与 .env 后切换镜像标签
---

# Tokedex 自托管部署与多编程 Agent 接入教程

[← 返回教程目录](../教程总目录.md)

> 📝 **说明**：本文基于 Artificial Analysis 开源项目 **Tokedex `v0.1.4`（MIT 协议）** 官方文档核验编写。Tokedex 可统一纳管官方供应商、自建推理服务或第三方兼容 API；还没有上游测试 Key 时，可前往 [雨禾 AI 控制台](https://www.yuhe.win/keys) 创建（国内直连 `https://api.yuhe.win` / 海外加速 `https://cf.yuhe.win`，注意在 Tokedex 中**不要带尾部 `/v1`**）。

**直接回答：Tokedex 是 Artificial Analysis 开源的 AI 模型路由与 Token 成本管理网关，用 `docker compose up --no-build` 即可在本机 `http://127.0.0.1:4000` 拉起，并一站式接入 Claude Code、Codex、Grok Build、OpenCode 等 12 款主流编程 Agent。** 它的核心价值在于把多套上游 API（含雨禾 AI 等自定义兼容端点）统一到受控预算 Key 之下，并自动给每个 Agent 的请求打上 `agent:<id>` 标签追踪 Token 与费用。

## 1. Tokedex 是什么与适用场景 {#overview}

如果你同时在使用 Claude Code、Codex CLI、Grok Build、OpenCode 或多台开发机，很容易遇到三类痛点：上游密钥散落各处、难以分设备设预算限额、以及不知道具体是哪个 Agent 在烧钱。Tokedex 正是围绕这些场景设计的开源网关：

- **三协议统一入口**：对外同时暴露 OpenAI Chat Completions、OpenAI Responses 与 Anthropic Messages 接口；
- **分权预算与多机隔离**：可按人、工作区或单台电脑签发独立 API Key（带有效期与月度预算上限），单点吊销不影响其他设备；
- **编程 Agent 原生联动**：控制台内置 12 款编程 Agent 的一键接入引导（Setup prompt 与手动配置），自动写入 `agent:<id>` 标签并在 Observability / Sessions 中统计 Token 与预估成本；
- **自定义模型准入测试（Qualification）**：接入自己的推理服务或兼容中转站后，默认处于 `pending` 状态，通过自动化资格校验并审批后才会正式对外放行。

> 💡 **提示**：如果你更偏向用声明式 YAML 给业务后端提供轻量统一代理、且已有成熟监控栈，也可以对照阅读 [LiteLLM Proxy 统一模型网关教程](litellm-proxy.md)。Tokedex 的突出优势在于开箱即用的 Web 控制台、编程 Agent 专属接入向导以及面向 Token 成本与会话的可观测能力。

## 2. 快速部署与首次启动 {#deployment}

### 方式一：Docker Compose（官方首选） {#deploy-docker}

拉取官方仓库并使用预构建稳定镜像启动（`--no-build` 直接拉取官方发布的最新稳定镜像，无需本机编译）：

=== "macOS / Linux（Bash / zsh）"

    ```bash
    git clone https://github.com/ArtificialAnalysis/Tokedex.git
    cd Tokedex

    # 可选：首次启动前自定义至少 32 个字符的随机主密钥（不要提交 .env 到 Git）
    # printf 'TOKEDEX_MASTER_KEY=%s\n' "$(openssl rand -hex 24)" > .env

    docker compose up --no-build
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    git clone https://github.com/ArtificialAnalysis/Tokedex.git
    Set-Location Tokedex

    # 可选：首次启动前自定义至少 32 个字符的随机主密钥（不要提交 .env 到 Git）
    # Set-Content -Path .env -Encoding ascii -Value "TOKEDEX_MASTER_KEY=请替换为至少32个字符的高熵随机密钥"
    docker compose up --no-build
    ```

启动完成后，日志会打印一次性生成的 `<master-key>`（容器内路径 `/home/node/.tokedex/master-key`）：

1. 在本机浏览器打开 `http://127.0.0.1:4000`；
2. 粘贴终端打印的 `<master-key>` 登录控制台；
3. **安全必做**：立即点击顶部横幅中的 **Create account** 创建常规密码账号，把 Master Key 妥善离线保存仅用于紧急恢复，不要在日常使用中长期拿着全权限 Master Key 登录，更不要将包含 Master Key 的容器日志分享给他人。

> ⚠️ **警告｜停服切勿加 `-v`**：网关的全部账号、API Key 与已保存的上游凭据都存放在 `gateway-data` Docker 卷中。平时停止服务请使用 `docker compose down`；一旦执行 `docker compose down -v`，数据卷会被彻底清空并重置为全新实例。

### 方式二：Node.js 源码启动 {#deploy-source}

如果环境不方便运行 Docker，可使用受支持的 Node.js LTS 版本从指定发布标签启动（以 `v0.1.4` 为例，数据存放在 `~/.tokedex`，Windows 为 `%USERPROFILE%\.tokedex`）：

```bash
git clone --branch v0.1.4 https://github.com/ArtificialAnalysis/Tokedex.git
cd Tokedex
npm install
npm start
```

### 健康检查 {#health-check}

`/readyz` 端点无需认证，返回 `{"ok":true,...,"service":"tokedex"}` 即表明网关就绪：

=== "macOS / Linux（Bash / zsh）"

    ```bash
    curl -sS http://127.0.0.1:4000/readyz
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    curl.exe -sS http://127.0.0.1:4000/readyz
    ```

## 3. 添加自定义兼容上游（接入雨禾 AI / 自建推理服务） {#custom-upstream}

除了在首页直接绑定 OpenAI、Anthropic、Google 等内置供应商，Tokedex 还支持在 **Models & Routing → + Add model → Connect your own server**（或 Control API / `tdx` CLI）中接入任意兼容上游（例如雨禾 AI 或自建 vLLM / llama-server）。

### 必看五项硬规范 {#custom-model-rules}

| 配置项 | 官方规范与避坑要点 |
|---|---|
| **Base URL** | **严禁带尾部 `/v1`**！接入雨禾 AI 时填写 `https://api.yuhe.win`（或海外加速 `https://cf.yuhe.win`），切勿填成 `https://api.yuhe.win/v1` |
| **Public model ID** | 下游客户端调用的对外模型名，**禁止以 `aa/` 开头**（例如可用 `yuhe/claude-sonnet` 或 `team/gpt-custom`） |
| **Native protocol** | 仅支持三选一：`openai.chat-completions`、`openai.responses` 或 `anthropic.messages`；**自定义模型只响应声明的这一种协议**，走其他协议会返回 `404 model_not_found` |
| **Credential（`AA_OPERATOR_KEY_*`）** | 若选环境变量或 Providers 托管自定义密钥，名称**必须以 `AA_OPERATOR_KEY_` 开头**（如 `AA_OPERATOR_KEY_YUHE`）；网关对 OpenAI 协议自动发送 `Authorization: Bearer`，对 Messages 协议自动发送 `x-api-key` |
| **Price 与准入测试** | 必须填写每百万 Token 美元单价（`input` / `output`，可选缓存读写价）或设为 `free: true`（注意：free 模型不计入预算扣减）。保存后处于 `pending` 状态，**必须执行并审批通过 Qualification 测试**才会真正上线服务 |

> 📝 **说明｜内网 / 本机明文 `http://` 推理服务开关**：若自定义上游指向 `localhost`、内网 IP 或明文 `http://`，默认会被 SSRF 防护拦截，必须在启动网关前显式设置环境变量 `TOKEDEX_ALLOW_PRIVATE_NETWORK_ORIGINS=true`。如果上游是公网 HTTPS（如 `https://api.yuhe.win`），请保持该开关关闭以维持最小攻击面。

### 通过 Dashboard 接入雨禾 AI（推荐） {#connect-yuhe-dashboard}

1. 先在网关容器环境变量中注入 `AA_OPERATOR_KEY_YUHE`（写入 `.env` 并重启容器），或在控制台 **Providers → Custom key…** 存入名为 `AA_OPERATOR_KEY_YUHE` 的托管密钥；
2. 打开 **Models & Routing → + Add model → Connect your own server**；
3. 按需填写：
   - **Public model ID**：如 `yuhe/chat-main`（不要以 `aa/` 开头）；
   - **Native protocol**：根据目标模型选择 `Chat Completions`、`Responses (stateless)` 或 `Messages`（若选 Messages，还需填写默认 `Maximum output tokens` 上限）；
   - **Base URL**：`https://api.yuhe.win`（不带 `/v1`）；
   - **Upstream model id**：从 [雨禾模型广场](https://www.yuhe.win/model-plaza) 复制的准确模型 ID；
   - **Credential**：选择 `AA_OPERATOR_KEY_YUHE`；
   - **Price**：填写折算单价以便预算统计生效；
4. 点击 **Connect server** 保存后，在列表点击运行 **Qualification** 测试并审批通过，模型即正式生效。

### 通过 Control API 批量注册自定义模型 {#connect-yuhe-api}

也可以用带 `admin` 预设权限的管理员 Key（`TOKEDEX_ADMIN_KEY`）直接调用 `POST /control/compiled/custom-models`（以下示范 OpenAI Chat Completions；若接 Anthropic Messages，需把 `protocol` 改为 `anthropic.messages` 并补充 `"messages": {"apiVersion": "2023-06-01", "maxOutputTokens": 8192}`）：

=== "macOS / Linux（Bash / zsh）"

    ```bash
    export TOKEDEX_URL="http://127.0.0.1:4000"
    printf 'TOKEDEX_ADMIN_KEY: ' >&2
    IFS= read -rs TOKEDEX_ADMIN_KEY
    printf '\n' >&2

    curl -sS "$TOKEDEX_URL/control/compiled/custom-models" \
      -H "Authorization: Bearer $TOKEDEX_ADMIN_KEY" \
      -H "Content-Type: application/json" \
      -d '{
        "publicModelId": "yuhe/chat-main",
        "baseUrl": "https://api.yuhe.win",
        "upstreamModelId": "请替换为雨禾模型广场中的准确模型ID",
        "protocol": "openai.chat-completions",
        "credential": { "environment": "AA_OPERATOR_KEY_YUHE" },
        "price": { "input": "0.50", "output": "2.00" },
        "listed": true
      }'

    unset TOKEDEX_ADMIN_KEY
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    $env:TOKEDEX_URL = "http://127.0.0.1:4000"
    $secKey = Read-Host "TOKEDEX_ADMIN_KEY" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secKey)
    try {
      $adminKey = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
      $OutputEncoding = [System.Text.UTF8Encoding]::new($false)
      $body = '{"publicModelId":"yuhe/chat-main","baseUrl":"https://api.yuhe.win","upstreamModelId":"请替换为雨禾模型广场中的准确模型ID","protocol":"openai.chat-completions","credential":{"environment":"AA_OPERATOR_KEY_YUHE"},"price":{"input":"0.50","output":"2.00"},"listed":true}'
      $body | curl.exe -sS "$env:TOKEDEX_URL/control/compiled/custom-models" `
        -H "Authorization: Bearer $adminKey" `
        -H "Content-Type: application/json" `
        --data-binary "@-"
    } finally {
      [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
      Remove-Variable adminKey, secKey, bstr -ErrorAction SilentlyContinue
      Remove-Item Env:TOKEDEX_URL -ErrorAction SilentlyContinue
    }
    ```

接口返回 HTTP `201` 且 `"qualification": { "status": "pending" }`，随后在控制台或执行 `tdx models custom qualify` 并经人工审批即可放行。如果需要给同一上游挂多把 Key 做主备切换，还可通过 `TOKEDEX_PROVIDER_KEY_POOLS_FILE` 配置 `customPools`（默认 `fill-first`，支持 `rotate` 轮询，换 Key 后递增 `healthGeneration` 并重启生效）。

## 4. 创建分权预算 API Key {#api-keys-budgets}

Tokedex 把「个人快速体验」和「团队 / 共享机器」的密钥策略明确分开：

| Key 类型 | 创建位置 | 默认权限与限额 | 推荐场景 |
|---|---|---|---|
| **Quick start key** | Home 首页快速卡片 | 可调用当前用户有权限的全部模型，30 天过期 | 仅限个人可信开发机快速自测 |
| **Coding agent 模板 Key** | API keys 页面 → Coding agent template | 默认 30 天过期 + `$500` 月度预算，可按模型与工作区精细裁剪 | 共享机器、CI 容器、团队分人发卡 |

安全与成本最佳实践：

- **一机一 Key**：给每台电脑（甚至每个独立 Agent）签发单独的 Key。这样 Observability 与消费报表就能按设备拆分用量，且某台机器泄露时吊销单把 Key 不会影响其他工作站。
- **预算边界说明**：当某把 Key 的预算耗尽后，网关会立即拒绝**新发起**的请求，但**已经处于运行中的在途请求**仍可能让最终费用小幅超过预算上限。

## 5. 连接主流编程 Agent 与端到端验证 {#connect-coding-agents}

Tokedex 官方内置了 **12 款编程 Agent** 的接入支持：**Claude Code、Codex、Copilot、Cursor、OpenCode、Pi、Grok Build、Kimi Code、Mistral Vibe、DeepSeek Harness、Mirror、Cline**。

### 标准接入流程 {#agent-setup-steps}

1. 在控制台 **Home → Connect your coding agent**（或 **API keys → 对应 Key → Connect 标签页**）选择目标工具（如 **Claude Code**、**Codex**、**Grok Build** 或 **OpenCode**）；
2. 创建或复用网关 Key，将其导出为终端环境变量 `TOKEDEX_API_KEY`（官方 Setup prompt 会让 Agent 从环境变量读取 Key，**绝不把明文 Key 写进 Prompt**）；
3. 在 **Model** 下拉框选择该 Key 允许调用的兼容模型；
4. 点击 **Copy setup prompt** 粘贴给目标编程 Agent 自动合并配置，或展开 **Manual instructions**（分别提供 CLI 与 Desktop App 标签页）按指引手工写入配置文件。

### 必做的两步验收检查 {#two-step-verification}

官方明确提醒：仅仅调用 `/v1/models` 返回 `200` 只证明网关 Key 有效，**必须再完成 `printf gateway-ok` 端到端工具执行验证**，才能确认编程 Agent 的模型调用、流式与工具链路完全打通。

**第一步：验证网关 Key 与连通性（应输出 `200`）**

=== "macOS / Linux（Bash / zsh）"

    ```bash
    export TOKEDEX_URL="http://127.0.0.1:4000"
    printf 'TOKEDEX_API_KEY: ' >&2
    IFS= read -rs TOKEDEX_API_KEY
    printf '\n' >&2
    export TOKEDEX_API_KEY

    curl -sS -o /dev/null -w '%{http_code}\n' "$TOKEDEX_URL/v1/models" \
      -H "Authorization: Bearer $TOKEDEX_API_KEY"
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    $env:TOKEDEX_URL = "http://127.0.0.1:4000"
    $secKey = Read-Host "TOKEDEX_API_KEY" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secKey)
    try {
      $env:TOKEDEX_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    } finally {
      [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
      Remove-Variable secKey, bstr -ErrorAction SilentlyContinue
    }

    curl.exe -sS -o NUL -w "%{http_code}`n" "$env:TOKEDEX_URL/v1/models" `
      -H "Authorization: Bearer $env:TOKEDEX_API_KEY"
    ```

**第二步：新开 Agent 会话验证 `printf gateway-ok` 与标签追踪**

启动一个全新会话（Claude Code / Codex / Grok Build / OpenCode），向 Agent 发送：

```text
请运行命令：printf gateway-ok，并把命令输出结果原样告诉我。
```

确认 Agent 成功返回 `gateway-ok` 后，打开 Tokedex 控制台的 **Observability** 与 **Sessions** 页面：

- 最新请求中应能看到对应的 Key、完整模型 ID、输入/输出 Token 与预估费用；
- 除 Cursor 和 Mirror 外，其余内置支持 Agent 会自动携带 `agent:<id>` 标签（例如 `agent:claude-code`、`agent:codex`、`agent:opencode`）。

> 💡 **提示｜中途切换模型与 Prompt Cache 成本规律**：在会话中切换模型后，新模型的首轮请求没有缓存命中，会对整段历史按全价计费并增加首字延迟；因此切换前建议先完成当前步骤或执行 `/compact` 压缩上下文。跨供应商切换时，若目标模型不兼容前序推理签名，直接新开会话携带简短文本摘要最稳妥。

## 6. 官方高频排错指南 {#troubleshooting}

下面整理自 Tokedex 官方 `Connect a coding agent` 与 `Your own model server` 文档中最高频的实战坑点：

### Claude Code 报 401 Unauthorized {#troubleshoot-claude-401}

- 必须确保 `ANTHROPIC_AUTH_TOKEN` 持有你的 Tokedex API Key，且 **`ANTHROPIC_API_KEY` 必须为空**（检查当前 Shell 与持久化配置文件，二者并存极易冲突）；
- 在 Claude Code CLI 内输入 `/status`，确认当前显示的 Base URL 指向你的 Tokedex 地址。

### Claude Code 报 422：`$.reasoning.budgetTokens is not supported by this model` {#troubleshoot-claude-422}

- **根因**：Claude Code 仅通过**破折号格式**识别 Claude Opus 4.6/4.7/4.8 与 Sonnet 4.6（例如 `anthropic/claude-opus-4-7`）。如果填成带点号的模型 ID（如 `anthropic/claude-opus-4.7`），Claude Code 会误判并发送手动 thinking budget 字段，触发 `422` 拒绝；
- **解决**：统一改用破折号模型名（如 `anthropic/claude-opus-4-7`）。

### Claude Code 接入 OpenAI 模型触发压缩中断 {#troubleshoot-claude-compaction}

- **现象**：长会话工具循环中上下文填满时，Claude Code 报 `"summarization produced empty response"` 停止；
- **根因**：上下文满载压缩时，Claude Code 会在工具调用仍未闭环的状态下要求模型返回纯文本摘要；OpenAI 系列模型（以及可能路由到 OpenAI 模型的动态路由器）此时可能继续返回新的工具调用，导致摘要为空；
- **解决**：给 Claude Code 选择由 Anthropic 服务的 Claude 模型，不要把 Claude Code 绑到 OpenAI 模型或可回落到 OpenAI 的混合路由上。

### Codex 报 `This chat uses model provider "tokedex", which is no longer configured` {#troubleshoot-codex-daemon}

- **根因**：Codex CLI 在后台常驻了一个 `app-server` 守护进程，它读取的是添加 `tokedex` 之前的旧 `config.toml`；
- **解决**：彻底退出 Codex 后，执行守护进程重启命令再重新启动 Codex：

```bash
codex app-server daemon restart
```

- **其他 Codex 常见坑**：
  - 覆盖旧配置时，必须在 `config.toml` 及激活的 profile 中完整替换整个 `[model_providers.tokedex]` 及其子表，并删除旧版遗留的 `model_catalog_json` 与 `model_instructions_file` 覆盖项；
  - 桌面端读取不到 `TOKEDEX_API_KEY` 时：先彻底退出应用，macOS 需运行 `launchctl setenv TOKEDEX_API_KEY "$TOKEDEX_API_KEY"` 后再 `open -a Codex`（每次注销重登需重设）；Windows 需在「编辑账户的环境变量」中写入 `TOKEDEX_API_KEY` 并完全重启 Codex。

### Kimi Code 跨协议恢复报 `Invalid signature` {#troubleshoot-kimi-signature}

- 当把 Kimi Code 从 OpenAI Responses 切换到 Anthropic Messages 时，切勿直接 resume 旧会话（旧会话可能把原供应商签名过的 thinking 块当成 Anthropic thinking 发出，触发 `Invalid signature`）。请带着工作摘要直接新建会话。

### 自定义兼容模型返回 `404 model_not_found` {#troubleshoot-custom-404}

1. 核对客户端实际使用的协议是否与该自定义模型声明的 **Native protocol** 完全一致（自定义模型拒绝一切非声明协议的调用）；
2. 在 **Models & Routing** 中确认该模型状态已通过 **Qualification** 测试，而非仍停留在 `pending`；
3. 检查上游 **Base URL** 是否误加了尾部 `/v1`（导致实际拼出 `/v1/v1/...`）。

## 7. 生产安全与备份建议 {#production-security}

- **默认仅监听本机**：`127.0.0.1:4000` 仅允许本机访问；开放给局域网或团队成员前，务必在前方部署反向代理并启用 HTTPS（参见官方 HTTPS 指南）；
- **谨慎开启私网访问**：仅在确实需要连接局域网/本机自建推理服务时才设 `TOKEDEX_ALLOW_PRIVATE_NETWORK_ORIGINS=true`；
- **升级前先备份**：Docker 版定期备份 `gateway-data` 卷，源码版停服后加密归档 `~/.tokedex` 与 `.env`（内含全部凭据，切勿明文上传公共网盘或仓库）。

## 8. 官方资料与相关教程 {#references}

> 📝 **`2026-12-19` 版本速刷（`v0.1.4 → v0.1.9`）**：上游已发布至 **`v0.1.9`（`2026-12-18`，导出 `aa-router e42f0d8dedcc`）**，README 现已补充 `npx @tokedex/cli gateway run --docker` / `tdx gateway run --docker` 一键启动命令，近期模型路由目录也已跟进 GPT-6.3 Astra 与 DeepSeek V4.1 Flash 1214；自定义上游“不带尾部 `/v1`”与 `Qualification` 校验规则保持不变。

- [Tokedex 官方文档](https://tokedex.artificialanalysis.ai/)
- [Tokedex Releases（含 `v0.1.9`）](https://github.com/ArtificialAnalysis/Tokedex/releases)
- [Tokedex GitHub 仓库（`ArtificialAnalysis/Tokedex`）](https://github.com/ArtificialAnalysis/Tokedex)
- [Tokedex 连接编程 Agent 官方文档](https://tokedex.artificialanalysis.ai/gateway/coding-agents)
- [Tokedex 自定义模型服务器官方文档](https://tokedex.artificialanalysis.ai/gateway/custom-models)
- [LiteLLM Proxy 统一模型网关部署教程](litellm-proxy.md)
- [CC Switch 配置切换与多模型管理教程（v4）](../coding-tools/cc-switch.md) · [Magpie 多 Agent 模型路由器配置与回滚教程](../coding-tools/magpie.md)
- [Grok Build（`grok` CLI）安装与自定义端点教程](../coding-tools/grok-build.md)
- [Claude Code 接入与配置教程](../coding-tools/claude-code.md) · [Codex CLI 教程](../coding-tools/codex-cli.md) · [OpenCode 教程](../coding-tools/opencode.md)
