---
title: API 中转站是什么、怎么用、怎么选：AI API 接入与验证指南
description: 解释 AI API 中转站、官方 API 与聊天订阅的区别，提供 Base URL、API Key、模型 ID、协议兼容、计费、安全、稳定性和错误排查清单。
last_verified: 2026-12-15
last_updated: 2026-12-15
---

# API 中转站是什么、怎么用、怎么选：完整使用指南

**直接回答：API 中转站是位于 AI 客户端与模型接口之间的兼容服务。** 用户仍然通过 Base URL、API Key 和模型 ID 发起请求，但请求先到兼容服务，再由服务按其公开能力完成转发、计费和使用记录。它适合需要统一接入多个模型、使用国内支付方式或集中查看调用记录的开发者；是否适合长期使用，必须通过协议、功能、计费、安全和稳定性测试判断。

本文不提供未经持续核验的排行榜；文中使用本站提供的兼容 API 入口 `https://api.yuhe.win` 作为演示示例，但验收方法同样适用于任何符合对应协议的兼容服务。价格和模型状态变化很快，选择前应查看服务当前公开页面，并用小额真实任务验证。

## API 中转站、官方 API 和聊天订阅有什么区别 {#comparison}

| 方式 | 主要用途 | 常见认证 | 应重点核验 |
|---|---|---|---|
| 聊天订阅 | 在官方网页或客户端中对话 | 账号登录 | 产品额度、客户端功能、地区要求 |
| 官方 API | 在程序和第三方工具中调用模型 | 官方 API Key | 模型权限、账单、速率限制、数据政策 |
| 兼容 API / 中转服务 | 用统一入口连接模型和工具 | 服务生成的 API Key | 协议兼容、模型能力、计费、稳定性、退出方案 |

聊天订阅通常不等于 API 额度，API Key 也不是网页登录密码。先看[订阅、官方 API 与兼容 API 怎么选](subscription-api-selection.md)，再决定接入方式。

## API 中转站怎么用 {#how-to-use}

接入通常需要四项信息：

1. **Base URL**：请求入口，需根据客户端是否自动拼接 `/v1` 区分写法：
   - **不带 `/v1` 的根地址**（如页面顶部双线路复制条提供的 `https://api.yuhe.win` / `https://cf.yuhe.win`）：适合会自动拼接版本路径的客户端（如 Claude Code 的 `ANTHROPIC_BASE_URL` 及部分桌面客户端）；
   - **带 `/v1` 的 API 根地址**（如 `https://api.yuhe.win/v1`）：适合 OpenAI SDK、Codex CLI，以及下文 `curl` 直接拼接 `/models`、`/chat/completions` 或 `/responses` 的场景；
   - 切勿默认两种写法在服务端等价，必须以目标客户端与服务当前文档为准。
2. **API Key**：认证凭据，优先保存在系统密钥链或受控密钥管理系统；脚本临时使用环境变量时应通过交互式静默输入读取，避免写入 Shell 历史、明文日志或提交到仓库，本地配置文件应限制为仅当前用户可读（Linux/macOS `chmod 600`）；
3. **模型 ID**：接口真实接受的模型名称，应从服务公开模型页（例如[雨禾模型广场](https://www.yuhe.win/model-plaza)）或 `/v1/models` 接口复制，不要凭宣传名猜测；
4. **协议**：常见为 OpenAI Chat Completions、OpenAI Responses 或 Anthropic Messages（部分服务还支持 Gemini 原生协议）。

推荐顺序：

1. 在服务公开页面确认目标工具所需协议与 Base URL 格式；
2. 创建一把仅用于测试的 Key——若平台支持，设置较低额度、限定模型与有效期；若平台不支持细分权限，则使用一次性测试 Key 与最小金额充值，验证完成后立即吊销；
3. 先在公开模型页复制真实模型 ID，或用测试 Key 调用 `/v1/models` 查询可用模型；
4. 用最小请求确认认证、路径、HTTP 状态码和模型都正确；
5. 再测试流式输出、工具调用、图片、长上下文等业务需要的能力；
6. 核对调用记录、Token 用量和余额变化；
7. 验证完成后再接入 Codex、Claude Code、Cursor 或其他客户端。

Base URL 路径拼接规则与常见 404 原理见 [API Base URL、Key、模型 ID 与协议](api-basics.md)。

## API 中转站怎么选 {#how-to-choose}

不要只比较首页单价。长期使用前至少检查以下六项：

### 1. 协议是否匹配 {#check-protocol}

- Codex 类工具通常需要 OpenAI Responses 兼容能力；
- Claude Code 需要 Anthropic Messages 兼容能力；
- 普通聊天客户端常使用 Chat Completions，但 Agent、工具调用和流式事件还要单独测试。

“OpenAI-compatible”不代表所有字段、事件和工具能力都完全一致。

### 2. 能力是否真实可用 {#check-capabilities}

分别验证纯文本、流式输出、工具调用、图片输入、长上下文、Usage 字段，并核对响应返回的 `model` 字段是否与请求一致。不要用一次聊天成功代替完整验收。可直接使用[兼容 API 上线验收清单](compatible-api-evaluation.md)。

### 3. 计费是否可核对 {#check-billing}

确认输入、输出、缓存、图片或其他计费单位，查看每次调用是否能对应到模型、Token 和扣费。用自己的短请求计算一次预期费用，再与账单记录比较。成本公式和 Agent 场景见 [Token、上下文与 Agent 成本](token-context-agent-cost.md)。

### 4. 稳定性是否适合业务 {#check-stability}

在不同时段运行相同测试，记录成功率、首字延迟、总耗时和错误类型。持续任务还要测试并发、429、流中断和重试策略（遇到限流或临时 `5xx` 时，优先遵循 `Retry-After` 响应头，采用带抖动的指数退避并设置最大重试次数与总超时上限），不能只看单次测速。

### 5. 安全和数据边界是否清楚 {#check-security}

- Key 能否限制额度、模型或有效期（若不支持，是否便于随时新建和吊销一次性测试 Key）；
- 是否提供删除、轮换和调用记录；
- 是否公开日志、内容保留和隐私说明；
- 是否能在发现泄露后立即吊销 Key；
- 是否避免要求用户提交账号密码、会话 Cookie 或其他不必要凭据；
- 是否说明上游来源与合规边界，初次测试建议仅做最小金额充值，并提前核对退款与售后条款。

### 6. 是否有退出方案 {#check-exit-plan}

保存标准化配置、模型映射和用量记录，避免把应用写死在单一私有字段上。正式接入前确认如何导出账单、替换 Base URL、轮换 Key 和迁移模型，并避免一次性大额预充。

## 最小请求验证 {#minimal-request}

先不要把真实 Key 写进命令历史。下面按操作系统提供可直接复制运行的最小验证命令（均以 `AI_BASE_URL="https://api.yuhe.win/v1"` 为例，并打印末尾 `HTTP <状态码>` 以便对照排查表）：

=== "macOS / Linux（Bash / zsh 通用）"

    ```bash
    export AI_BASE_URL="https://api.yuhe.win/v1"
    printf 'API Key: ' >&2
    IFS= read -rs AI_API_KEY
    printf '\n' >&2

    # 1) 查询当前可用模型 ID（也可直接从公开模型页复制）
    curl -sS -w '\nHTTP %{http_code}\n' "$AI_BASE_URL/models" \
      -H "Authorization: Bearer $AI_API_KEY"

    # 2) 将下方占位符替换为上一步查到的真实模型 ID 后再发送请求
    curl -sS -w '\nHTTP %{http_code}\n' "$AI_BASE_URL/chat/completions" \
      -H "Authorization: Bearer $AI_API_KEY" \
      -H "Content-Type: application/json" \
      -d '{
        "model": "model-id-from-current-model-list",
        "messages": [{"role": "user", "content": "只回复 OK"}],
        "stream": false
      }'

    unset AI_API_KEY
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    $env:AI_BASE_URL = "https://api.yuhe.win/v1"
    $secKey = Read-Host "API Key" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secKey)
    try {
      $apiKey = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)

      # 1) 查询当前可用模型 ID（使用 curl.exe 避免 PowerShell 5.1 的别名冲突）
      curl.exe -sS -w "`nHTTP %{http_code}`n" "$env:AI_BASE_URL/models" `
        -H "Authorization: Bearer $apiKey"

      # 2) 将下方占位符替换为真实模型 ID 后再发送请求（指定 UTF-8 管道编码，兼容 PowerShell 5.1 中文体）
      $OutputEncoding = [System.Text.UTF8Encoding]::new($false)
      $body = '{"model":"model-id-from-current-model-list","messages":[{"role":"user","content":"只回复 OK"}],"stream":false}'
      $body | curl.exe -sS -w "`nHTTP %{http_code}`n" "$env:AI_BASE_URL/chat/completions" `
        -H "Authorization: Bearer $apiKey" `
        -H "Content-Type: application/json" `
        --data-binary "@-"
    } finally {
      [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
      Remove-Variable apiKey, secKey, bstr -ErrorAction SilentlyContinue
    }
    ```

    > Windows 下若习惯 Unix 命令，也可在 Git Bash 或 WSL 中直接运行左侧 `macOS / Linux` 标签页命令。

上面演示的是 **OpenAI Chat Completions** 协议（`Authorization: Bearer`）。如果目标工具需要 Responses 或 Anthropic Messages，必须换成对应协议与认证头测试，不能因为 Chat Completions 成功就判断 Codex 或 Claude Code 一定可用：

- **OpenAI Responses（Codex CLI 等）**：常见端点 `POST {Base URL}/responses`，认证头 `Authorization: Bearer <KEY>`；
- **Anthropic Messages（Claude Code 等）**：常见端点 `POST {根地址}/v1/messages`，认证头通常为 `x-api-key: <KEY>` 并附带 `anthropic-version: 2023-06-01`（以目标客户端和服务当前说明为准）；
- [Codex CLI API Key 与 config.toml 配置](../coding-tools/codex-cli.md)
- [Claude Code API Key 与自定义 Base URL 配置](../coding-tools/claude-code.md)
- [流式、工具与长上下文测试](streaming-tools-context-testing.md)

## 常见错误排查 {#troubleshooting}

| 现象 | 优先检查 | 不建议做法 |
|---|---|---|
| 401 Unauthorized | Key 是否完整、环境变量是否生效、认证头（`Authorization: Bearer` / `x-api-key`）是否正确 | 把完整 Key 发到群聊或 Issue |
| 403 Forbidden | Key 是否有模型权限、账户或项目范围是否正确 | 无限重试权限错误 |
| 404 Not Found | 先确保已通过认证（部分网关会在路由前先返回 401）；再按响应体错误码区分「模型不存在（如 `model_not_found`，部分服务也会返回 400）」与「路径错误（Base URL、`/v1`、endpoint）」 | 不看错误体就随机增删 `/v1` 直到偶然成功 |
| 429 Too Many Requests | 速率限制、并发量、额度，以及响应头 `Retry-After`（按指数退避并设重试上限） | 所有请求立即同时重试 |
| 5xx / 超时 | 服务状态、请求规模、流式连接和网络路径 | 把同一失败请求无上限循环 |
| 聊天成功但 Agent 失败 | Responses/Messages、工具调用、SSE 事件和 Usage | 只测普通聊天就直接上线 |

完整诊断流程见 [401、404、429 与连接失败排错手册](troubleshooting.md)。

## 安全使用清单 {#security-checklist}

以下清单为上线前自查项（可复制到本地笔记或团队工单逐项打钩）：

- Key 优先保存在系统密钥链或受控密钥系统；脚本临时用环境变量时静默读取、不进历史与仓库，本地配置文件限制仅当前用户可读；
- 测试 Key 优先设置最低必要权限和额度；若平台不支持细分限制，则采用一次性测试 Key 与最小充值，测完即吊销；
- 日志、截图和报错中不出现完整 Key；
- 客户端只安装可信来源的版本；
- 正式使用前核对隐私、退款、数据保留、上游合规说明与联系渠道；
- 定期轮换 Key，发现泄露立即吊销；
- 保留替换 Base URL 和模型 ID 的迁移步骤。

## 常见问题 FAQ {#faq}

### API 中转站是不是换一个 Base URL 就能用 {#faq-base-url}

不一定。Base URL 只是入口，目标工具需要的协议、认证头、模型 ID、流式事件和工具调用也必须兼容。普通聊天成功不代表编程 Agent 一定可用。

### API 中转站和反向代理是一回事吗 {#faq-reverse-proxy}

不是同一概念。反向代理是一种网络转发与部署技术，API 中转站则是面向开发者的模型聚合、鉴权与计费服务形态；中转站通常会用反向代理或 API 网关实现，但并不等同于单纯的反向代理。判断具体服务时不要依赖名称，应核验它公开支持的 endpoint、认证、能力、计费和数据处理方式。

### Codex 和 Claude Code 能共用同一个配置吗 {#faq-codex-claude}

通常不能直接共用。Codex 与 Claude Code 的配置文件、环境变量、主要协议和常见认证头不同，应分别按对应教程验证。

### 价格最低的 API 中转站是不是最划算 {#faq-pricing}

不能只看标价。还要核对 Token 口径、缓存、失败请求、模型真实能力、成功率和账单透明度。低价但频繁失败、能力残缺或退换无保障，实际成本可能更高。

### 提交 API Key 给网页检测安全吗 {#faq-web-check}

**默认不要把生产 Key 或长期 Key 提交给任何第三方网页检测工具。** 对普通用户而言，第三方网页后端是否记录、缓存或留存提交的 Key 通常无法核实。更稳妥的方式是在本机终端用最小权限的一次性测试 Key 发送请求，验证完成后立即轮换或吊销。

## 使用限制 {#limitations}

本文提供通用选择和验证方法，不对任何服务的实时价格、模型来源、可用率或长期经营作保证。接口、客户端和模型能力会变化；正式使用前应重新检查服务公开页面、目标工具官方文档和实际请求结果。

## 延伸阅读 {#further-reading}

- [API 接入基础](api-basics.md)
- [兼容 API 上线验收](compatible-api-evaluation.md)
- [通用排错手册](troubleshooting.md)
- [API Key 安全与轮换](api-key-security-rotation.md)
- [← 返回教程总目录](../教程总目录.md)
