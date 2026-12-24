---
title: Grok Build（grok CLI）安装、自定义模型端点与 ACP 配置教程
description: 覆盖 Grok Build（grok CLI/TUI）在 macOS、Linux 与 Windows 上的安装、认证优先级、自定义 OpenAI/Anthropic 兼容端点配置、无头模式、ACP 编辑器嵌入与常见排错。
last_verified: 2026-12-24
last_updated: 2026-12-24
applies_to: Grok Build（grok CLI/TUI & Cloud Agents）
reading_time: 约 10 分钟
rollback_level: 低（移除或还原 ~/.grok/config.toml）
---

# Grok Build（`grok` CLI）配置教程：安装、自定义端点、ACP 与无头模式

[← 返回教程目录](../教程总目录.md)

> 📝 **说明**：本文适用于官方 API 及任何符合对应协议的兼容服务。还没有测试 Key 时，可前往 [雨禾 AI 控制台](https://www.yuhe.win/keys) 创建分组 Key（国内直连 `https://api.yuhe.win` / 海外加速 `https://cf.yuhe.win`），并在 [模型广场](https://www.yuhe.win/model-plaza) 复制准确模型 ID。原 Cursor 桌面版用户请同步查看 [Cursor（现已更名为 Grok Build）配置说明](cursor.md)。

**直接回答：Grok Build（命令行工具 `grok`）是 SpaceXAI（官方域名 `x.ai`、开源组织沿用 `xai-org`）开源的 Rust 终端 AI 编程代理与 TUI，原生支持在 `~/.grok/config.toml` 中接入自定义 OpenAI Chat Completions、OpenAI Responses 和 Anthropic Messages 端点。** 2026-11-30 Cursor 正式更名为 Grok Build 后，桌面编辑器成为 Grok Build 桌面版，`grok` CLI/TUI 则是其官方终端伴侣与 ACP 运行底座。先完成安装与最小模型配置，再用 `grok models` 与 `grok -p` 验证自定义端点。

## 1. Grok Build 是什么与版本定位 {#overview}

Grok Build（仓库 [`xai-org/grok-build`](https://github.com/xai-org/grok-build)，Apache-2.0 协议开源）以全屏鼠标交互 TUI 运行在终端中，可读写代码库、执行 Shell 命令、管理子代理与后台任务，支持三种核心使用形态：

| 使用形态 | 启动方式 | 典型场景 |
|---|---|---|
| 交互式全屏 TUI | `grok` | 日常终端编程、多轮代码重构、规划与审批 |
| 无头脚本 / CI 模式 | `grok -p "<提示词>"` | 自动化审查、批量脚本、流水线集成与 JSON 消费统计 |
| ACP 编辑器嵌入 / 服务模式 | `grok agent stdio` / `grok agent serve` | 接入 Zed、Neovim、Emacs 或自定义 ACP SDK 客户端 |

> ❗ **重要｜与原 Cursor 桌面版的关系**：Cursor 已于 2026-11-30 正式更名为 **Grok Build**（`@Cursor` 集成触发词同步更名为 `@Build`，既有桌面版第三方模型与配置继续兼容）。如果你主要在桌面编辑器界面中填写 BYOK / Override Base URL，请参考 [Cursor（现 Grok Build 桌面版）配置教程](cursor.md)；如果你想通过配置文件精细控制多协议端点、使用开源终端代理或嵌入其他编辑器，按本文配置 `grok` CLI。

## 2. 安装预编译二进制 {#installation}

官方为 macOS、Linux 与 Windows 提供预编译安装包。安装完成后执行 `grok --version` 核验可执行文件已进入 `PATH`：

=== "macOS / Linux（Bash / zsh / Git Bash）"

    ```bash
    curl -fsSL https://x.ai/cli/install.sh | bash
    grok --version
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    # 老版本 Windows PowerShell 5.1 如遇 TLS 报错，可先执行下面一行启用 TLS 1.2
    # [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    irm https://x.ai/cli/install.ps1 | iex
    grok --version
    ```

安装后默认会在启动时检查自动更新。如果在企业内网、离线环境或固定版本流水线中运行，建议在 `~/.grok/config.toml` 中关闭自动更新，或在单次命令中附加 `--no-auto-update`：

```toml
[cli]
auto_update = false
```

## 3. 认证方式与凭据优先级 {#authentication}

Grok Build 支持四种官方认证路径：

1. **交互式浏览器登录（默认）**：首次运行 `grok` 或显式执行 `grok login`（默认 `--oauth`），通过 SpaceXAI OAuth（`auth.x.ai`）完成登录，凭据保存在 `~/.grok/auth.json`（Unix 权限 `0600`），后台自动刷新。
2. **无浏览器设备码流**：在 SSH 远端主机、容器或无桌面环境使用 `grok login --device-auth`（别名 `--device-code`），在任意设备打开终端打印的链接输入验证码。
3. **全局 API Key**：导出 `XAI_API_KEY` 环境变量（向后兼容 `GROK_CODE_XAI_API_KEY`），适合自动化与 CI/CD。
4. **企业 OIDC SSO 与外部认证脚本**：通过 `[grok_com_config.oidc]` / `GROK_OIDC_*` 对接 Okta、Auth0 等 PKCE IdP，或配置 `[auth] auth_provider_command` 由外部脚本经 `stdout` 返回原始 Token 或含 `access_token`、`expires_in` 的 JSON（日志与链接输出到 `stderr`）。

### 凭据解析优先级（极易踩坑） {#credential-precedence}

每次推理请求发送时，Grok Build 按以下从高到低的顺序选取凭据：

1. 模型块 `[model.<name>]` 中显式填写的 `api_key`；
2. 模型块 `[model.<name>]` 中声明的 `env_key`（支持单个变量名字符串，或按优先级回退的数组，例如 `["YUHE_API_KEY", "LC_YUHE_API_KEY"]`）；
3. `~/.grok/auth.json` 中已登录的会话 Token；
4. 全局环境变量 `XAI_API_KEY`。

> ⚠️ **警告**：**如果你之前跑过 `grok login`，全局 `XAI_API_KEY` 不会生效**，因为已存会话 Token 优先级高于全局 Key。若要回退到 `XAI_API_KEY`，需先运行 `grok logout`（或删除 `~/.grok/auth.json`）；若要接入第三方兼容中转站，推荐直接在自定义 `[model.<name>]` 块中配置 `env_key` 或 `env_http_headers`，既不影响原有登录态，又能确保命中正确凭据。

## 4. 配置自定义 OpenAI / Anthropic 兼容端点 {#custom-models}

主配置文件位于 `~/.grok/config.toml`（Windows 路径为 `%USERPROFILE%\.grok\config.toml`）。配置合并优先级从高到低依次为：**CLI 参数 > 环境变量 > `requirements.toml`/MDM（企业强制锁定） > `GROK_CONFIG`/`GROK_CONFIG_PATH` 叠加层 > `~/.grok/config.toml` > `managed_config.toml`（企业默认基线，非锁定、低于用户配置） > 内置默认值**。

### 支持的三种 `api_backend` 协议 {#supported-backends}

| `api_backend` 取值 | 对应协议与路径 | 关键注意事项 |
|---|---|---|
| `"chat_completions"`（默认） | OpenAI Chat Completions（`/v1/chat/completions`） | 省略 `api_backend` 时的默认协议，适配最广泛 |
| `"responses"` | OpenAI Responses（`/v1/responses`） | 默认请求 `reasoning_summary = "concise"`；遇不支持该字段的网关时改设 `"none"` |
| `"messages"` | Anthropic Messages（`/v1/messages`） | Anthropic 采用 `x-api-key` 而非 Bearer，需配合 `env_http_headers` 或 `extra_headers` 发送认证头与 `anthropic-version` |

### 推荐配置模板：接入雨禾 AI 与本地 Ollama {#config-toml-example}

为了避免把明文密钥写入磁盘，推荐优先使用 `env_key`（针对 Bearer 鉴权）和 `env_http_headers`（针对 `x-api-key` 等自定义头），只在运行时从环境变量读取密钥：

```toml
[cli]
auto_update = false

[models]
default = "yuhe-gpt"

# 1) 共享兼容网关 Provider（国内直连 https://api.yuhe.win/v1，海外加速可改 https://cf.yuhe.win/v1）
[model_providers.yuhe-openai]
base_url = "https://api.yuhe.win/v1"
api_backend = "chat_completions"
max_request_bytes = 50000000

[model.yuhe-gpt]
model = "请替换为模型广场中的准确模型ID"
model_provider = "yuhe-openai"
name = "雨禾 OpenAI 兼容模型"
env_key = "YUHE_API_KEY"
context_window = 128000
max_completion_tokens = 8192

# 2) OpenAI Responses 协议示例（适合推理模型）
[model.yuhe-responses]
model = "请替换为支持Responses的模型ID"
base_url = "https://api.yuhe.win/v1"
name = "雨禾 Responses 模型"
api_backend = "responses"
reasoning_summary = "concise"
env_key = "YUHE_API_KEY"
context_window = 200000

# 3) Anthropic Messages 协议示例（通过 env_http_headers 注入 x-api-key，不落盘明文）
[model.yuhe-claude]
model = "请替换为模型广场中的Claude模型ID"
base_url = "https://api.yuhe.win/v1"
name = "雨禾 Claude（Messages）"
api_backend = "messages"
context_window = 200000
extra_headers = { "anthropic-version" = "2023-06-01" }
env_http_headers = { "x-api-key" = "YUHE_API_KEY" }

# 4) 本地 Ollama 示例（无需 Key，先执行 ollama serve 与 ollama pull）
[model.ollama-local]
model = "qwen2.5-coder:14b"
base_url = "http://localhost:11434/v1"
name = "本地 Ollama"
context_window = 32768
```

配置要点说明：

- **显式设置 `context_window`**：新定义的自定义模型若省略 `context_window`，Grok Build 默认按 `200000` Token 计算自动压缩阈值（默认 85% 触发 `[session] auto_compact_threshold_percent = 85`）。若模型实际窗口更小（如 32K 或 128K），务必显式填准，避免触发上下文超限报错。
- **单模型微调优先**：若只想为某个内置模型更换参数或 Key，只需在 `[model.<id>]` 写要覆盖的字段，未写字段自动继承默认值。
- **目录级全量接管模式**：如果希望启动时自动从自定义网关的 `/v1/models` 拉取模型清单，可在 `[endpoints]` 设置 `models_base_url = "https://api.yuhe.win/v1"`（或导出环境变量 `GROK_MODELS_BASE_URL`）。注意该模式下启动拉取模型列表**固定使用 `XAI_API_KEY`**（或外部 auth provider），绝不复用 `grok login` 会话；各模型的推理请求仍可按自身 `env_key` / `api_key` 独立认证。

### 设置环境变量并完成最小验证 {#minimal-verification}

先以静默方式导入密钥到当前终端会话，避免明文进入 Shell 历史，再运行 `grok models` 和单次无头请求验证：

=== "macOS / Linux（Bash / zsh）"

    ```bash
    printf 'YUHE_API_KEY: ' >&2
    IFS= read -rs YUHE_API_KEY
    printf '\n' >&2
    export YUHE_API_KEY

    # 1) 确认自定义模型已出现在目录中
    grok models

    # 2) 发送最小只读验证请求（不修改文件）
    grok -p "只回复：连接成功" -m yuhe-gpt --tools "read_file,list_dir"

    # 3) 测试结束后如不再需要，清理当前会话变量
    # unset YUHE_API_KEY
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    $secKey = Read-Host "YUHE_API_KEY" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secKey)
    try {
      $env:YUHE_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    } finally {
      [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
      Remove-Variable secKey, bstr -ErrorAction SilentlyContinue
    }

    # 1) 确认自定义模型已出现在目录中
    grok models

    # 2) 发送最小只读验证请求
    grok -p "只回复：连接成功" -m yuhe-gpt --tools "read_file,list_dir"

    # 3) 测试结束后如不再需要，清理当前会话变量
    # Remove-Item Env:YUHE_API_KEY -ErrorAction SilentlyContinue
    ```

在交互式 TUI 中切换自定义模型有三种方式：

- 启动时传参：`grok -m yuhe-gpt`；
- 会话内斜杠命令：`/model yuhe-gpt`（或简写 `/m yuhe-gpt`）；
- 快捷键：光标位于滚动历史区时按 `Ctrl+M` 打开模型选择器（光标在输入框内时 `Ctrl+M` 用于切换多行输入，此时请直接输入 `/model`）。

## 5. 无头模式与 CI / 脚本自动化 {#headless-mode}

传入 `-p`（`--single`）、`--prompt-file` 或 `--prompt-json` 时，Grok Build 进入非交互无头模式，执行完任务后打印结果并退出。

### 常用参数与安全边界 {#headless-flags}

| 参数 | 作用说明 | 适用模式 |
|---|---|---|
| `-p, --single <PROMPT>` | 发送单条提示词并退出 | 无头 |
| `--output-format <FMT>` | 输出格式：`plain`、`json`、`streaming-json`、`streaming-messages-json`（`json` 会包含 `usage`、`modelUsage`、`num_turns` 等统计） | 无头 |
| `--tools <LIST>` | 仅开放指定内置工具（逗号分隔，使用内部 ID 如 `read_file,grep,list_dir`） | 仅无头 |
| `--disallowed-tools <LIST>` | 禁用指定工具（如 `run_terminal_cmd`、禁止派生子代理 `Agent` 或 `Agent(explore)`），优先级高于 `--tools` | 仅无头 |
| `--max-turns <N>` | 限制最大 Agent 轮次，防止失控死循环 | 仅无头 |
| `--effort <LEVEL>` | 推理力度（`none`/`minimal`/`low`/`medium`/`high`/`xhigh`/`max`，须目标模型支持） | TUI + 无头 |
| `--allow` / `--deny <RULE>` | 细粒度权限规则（如 `Bash(npm*)`、`Bash(rm*)`、`Edit(src/**)`），`--deny` 优先于 `--allow` | TUI + 无头 |
| `--yolo` / `--permission-mode bypassPermissions` | 自动批准所有工具调用（仅限可信沙箱或一次性容器，严禁在生产宿主机裸用） | TUI + 无头 |

### 只读代码评审与 JSON 输出示例 {#headless-examples}

=== "macOS / Linux（Bash / zsh）"

    ```bash
    # 只读审查当前目录，输出结构化 JSON（含 Token 统计）
    grok -p "检查当前目录是否存在未脱敏密钥或明显空指针风险，给出文件与行号" \
      -m yuhe-gpt \
      --tools "read_file,grep,list_dir" \
      --disallowed-tools "run_terminal_cmd,Agent" \
      --max-turns 6 \
      --output-format json
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    grok -p "检查当前目录是否存在未脱敏密钥或明显空指针风险，给出文件与行号" `
      -m yuhe-gpt `
      --tools "read_file,grep,list_dir" `
      --disallowed-tools "run_terminal_cmd,Agent" `
      --max-turns 6 `
      --output-format json
    ```

> 💡 **提示**：在无头 `json` 输出中，`usage.input_tokens` 统计的是**未命中缓存的输入 Token**，`cache_read_input_tokens` 单独记录缓存命中，而 `total_tokens` 为全部输入（含缓存）与输出之和。做自动化成本核算时请注意区分，勿重复相加。

## 6. ACP 编辑器嵌入与服务模式 {#acp-integration}

Grok Build 原生实现 **ACP（Agent Client Protocol）**，无需额外适配器即可直接嵌入支持 ACP 的编辑器（Zed、Neovim、Emacs）或 TypeScript / Python / Rust / Go ACP SDK。关于协议原理可同步查阅 [ACP Agent Client Protocol 中文教程](../basics/agent-client-protocol.md)。

### 1. 本地 stdio 模式（编辑器集成默认路径） {#acp-stdio}

编辑器或外部调度器通过标准输入输出（JSON-RPC 2.0）拉起 `grok agent stdio`。如果需要在不修改 `~/.grok/config.toml` 的情况下按会话叠加少量软配置，可通过 `GROK_CONFIG` 环境变量注入 JSON 叠加层（官方采用 fail-closed 白名单机制，仅放行 `models`、`features` 等安全配置，无法借此提权或劫持认证）：

=== "macOS / Linux（Bash / zsh）"

    ```bash
    # 默认审批模式接入编辑器
    grok agent --model yuhe-gpt stdio

    # 叠加默认推理力度（白名单软配置）
    GROK_CONFIG='{"models": {"default_reasoning_effort": "high"}}' \
      grok agent --model yuhe-gpt stdio
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    # 默认审批模式接入编辑器
    grok agent --model yuhe-gpt stdio

    # 叠加默认推理力度
    $env:GROK_CONFIG = '{"models": {"default_reasoning_effort": "high"}}'
    grok agent --model yuhe-gpt stdio
    Remove-Item Env:GROK_CONFIG -ErrorAction SilentlyContinue
    ```

### 2. 本地 WebSocket 服务模式 {#acp-serve}

对于需要长驻会话、支持客户端断线重连的本地 IDE 插件或评估框架，可启动本机 WebSocket 服务：

=== "macOS / Linux（Bash / zsh）"

    ```bash
    printf 'GROK_AGENT_SECRET: ' >&2
    IFS= read -rs GROK_AGENT_SECRET
    printf '\n' >&2
    export GROK_AGENT_SECRET

    grok agent --model yuhe-gpt serve --bind 127.0.0.1:2419
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    $secKey = Read-Host "GROK_AGENT_SECRET" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secKey)
    try {
      $env:GROK_AGENT_SECRET = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    } finally {
      [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
      Remove-Variable secKey, bstr -ErrorAction SilentlyContinue
    }

    grok agent --model yuhe-gpt serve --bind 127.0.0.1:2419
    Remove-Item Env:GROK_AGENT_SECRET -ErrorAction SilentlyContinue
    ```

> 🚨 **注意**：仅在隔离沙箱或受控自动化环境中给 `grok agent` 传入 `--always-approve`（别名 `--yolo`）；`serve` 默认只应绑定 `127.0.0.1`，切勿直接将无 TLS 保护的端口暴露到公网。

## 7. 常见错误排查 {#troubleshooting}

| 常见现象 | 优先排查原因 | 解决方法 |
|---|---|---|
| `grok models` 中看不到自定义模型 / `Model not found` | `~/.grok/config.toml` 区块名拼写错误，或企业主机部署了签名 `requirements.toml` 白名单 | 核对 `[model.<name>]` TOML 语法；若存在企业 `requirements.toml` 的 `allowed_models` 锁定，本地配置无法拓宽白名单，需联系管理员 |
| `401 Unauthorized` 或仍提示登录 SpaceXAI（`auth.x.ai`） | 先前执行过 `grok login`，会话 Token 优先级高于 `XAI_API_KEY`；或 `messages` 后端误用 Bearer | 为自定义模型显式配置 `env_key`（OpenAI）或 `env_http_headers = { "x-api-key" = "..." }`（Messages）；如需全局走 `XAI_API_KEY`，先跑 `grok logout` |
| `404 Not Found` | `base_url` 多写或漏写 `/v1`，或上游不支持所选 `api_backend` | 先用 [API 中转站最小请求验证](../basics/api-relay-guide.md#minimal-request) 确认端点支持 `/v1/chat/completions`、`/v1/responses` 还是 `/v1/messages` |
| Responses 网关报 `reasoning.summary` 不支持（如部分云代理 / Bedrock） | `api_backend = "responses"` 默认发送 `reasoning_summary = "concise"` | 在该模型块显式添加 `reasoning_summary = "none"` |
| 部分第三方兼容端点调用工具时流式报错 | 全局 `[models]` 开启了 `stream_tool_calls = true`，但个别兼容网关要求不传该字段 | 在对应 `[model.<id>]` 块中单独覆盖 `stream_tool_calls = false` |
| 需要定位实际发出的请求与模型匹配过程 | 错误提示信息不足 | 开启本地调试日志并查看包含 `model` / `sampling` 的记录（**分享日志前务必脱敏密钥与源码**） |

### 开启调试日志命令 {#debug-logging}

=== "macOS / Linux（Bash / zsh）"

    ```bash
    RUST_LOG=debug GROK_LOG_FILE=/tmp/grok-debug.log grok -p "只回复 OK" -m yuhe-gpt
    grep -E "model|sampling|status" /tmp/grok-debug.log | tail -n 40
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    $env:RUST_LOG = "debug"
    $env:GROK_LOG_FILE = "$env:TEMP\grok-debug.log"
    grok -p "只回复 OK" -m yuhe-gpt
    Select-String -Path "$env:TEMP\grok-debug.log" -Pattern "model|sampling|status" | Select-Object -Last 40
    Remove-Item Env:RUST_LOG, Env:GROK_LOG_FILE -ErrorAction SilentlyContinue
    ```

## 7.1 2026-12 生态更新与桌面版/消费端消歧 {#updates-2026-12}

- **Cloud Agents 跨平台移动开发支持（2026-12-17）**：Grok Build Cloud Agents 新增 **macOS 虚拟机（Beta）**（预装 Xcode 与 iOS Simulator，无需 Apple 账号签名即可编译测试并回传截图/录屏）及 Linux 嵌套虚拟化 **Android 模拟器**，支持跨 macOS / Linux / Windows 并行编排；3.36 版本另引入 Windows Computer Use 及 CLI 派发云端 Agent 能力。
- **与消费端 `Grok Bot` 及桌面版 IDE 消歧**：近期社区讨论的 **Grok Bot**（接 iMessage 等消费端助手）属于消费级对话产品，与本篇开源 Rust 终端代理 `grok` CLI 不同；此外，`2026-12-21` 披露的 VS Code 分支零点击 RCE 漏洞 **`CVE-2026-70094`** 仅涉及 VS Code 分支桌面编辑器（原 Cursor / 现 Grok Build 桌面版），不波及 `grok` CLI，桌面版安全核查请见 [Cursor / Grok Build 桌面版安全预警](cursor.md#cve-2026-70094)。

## 8. 官方资料与相关教程 {#references}

- [Grok Build 开源仓库（`xai-org/grok-build`）](https://github.com/xai-org/grok-build)
- [Grok Build Cloud Agents 新增 macOS VM 与 Android 模拟器公告（2026-12-17）](https://grok.com/news/grok-build-adds-mac-vms)
- [Grok Build 官方主页与安装说明](https://x.ai/cli)
- [Grok Build 官方 User Guide（认证、配置、自定义模型与 ACP）](https://github.com/xai-org/grok-build/tree/main/crates/codegen/xai-grok-pager/docs/user-guide)
- [Cursor（现已更名为 Grok Build 桌面版）BYOK 配置教程](cursor.md)
- [Tokedex 模型路由与多 Agent 成本管理网关](../self-hosted/tokedex.md)
- [ACP Agent Client Protocol 教程](../basics/agent-client-protocol.md)
- [API 中转站选择与最小验证指南](../basics/api-relay-guide.md)
