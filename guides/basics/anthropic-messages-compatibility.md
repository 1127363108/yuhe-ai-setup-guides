---
title: Anthropic Messages API 兼容性怎么验：基础请求、按需压缩与 Claude 5.6 结构化输出避坑
description: 用最小请求验证 Anthropic Messages API 的认证头、模型 ID、流式事件、工具调用、compact-2026-09-04 按需压缩，以及 Claude 5.6 起 Structured Outputs 不再保证严格符合 Schema 的兼容与计费避坑。
last_verified: 2026-12-24
last_updated: 2026-12-24
applies_to: Anthropic Messages API / Claude 5.6 Structured Outputs
reading_time: 约 8 分钟
rollback_level: 低（仅调整客户端请求体与响应校验逻辑）
---

# Anthropic Messages API 兼容性怎么验：Claude Code 之前先测什么

[← 返回教程目录](../教程总目录.md)

> 📝 **说明**：本文适用于官方 Anthropic API 及任何宣称兼容 Anthropic Messages 协议的服务。还没有测试 Key 时，可前往 [雨禾 AI 控制台](https://www.yuhe.win/keys) 获取分组 Key（国内直连 `https://api.yuhe.win` / 海外加速 `https://cf.yuhe.win`），并在 [模型广场](https://www.yuhe.win/model-plaza) 复制准确模型 ID。

**直接回答：Claude Code 等客户端能否稳定接入，关键不只是填对 Base URL，还包括 `x-api-key`、`anthropic-version`、`anthropic-beta`、SSE 流式事件、工具调用，以及新引入的 `compact-2026-09-04` 按需服务端压缩是否被上游完整透传。** 先用最小非流式请求确认通路，再逐层验证流式、工具调用与 Beta 能力，不要一次性叠加全部参数。

## 1. 必须核对的核心字段与请求头 {#required-fields}

| 核验维度 | 必须确认什么 | 常见兼容坑 |
|---|---|---|
| **认证头** | `x-api-key` 或客户端要求的认证方式（如 Claude Code 使用 `ANTHROPIC_AUTH_TOKEN` 时需确保 `ANTHROPIC_API_KEY` 为空） | 中转层只认 `Authorization: Bearer` 导致 `401` |
| **协议版本头** | `anthropic-version: 2023-06-01` 是否被服务端接受 | 漏传导致 `400`，或网关硬编码覆盖版本头 |
| **Beta 特性头** | `anthropic-beta`（如 `compact-2026-09-04`）是否完整透传 | 简化兼容层静默丢弃未知 `anthropic-beta` 导致特性失效 |
| **基础请求体** | `model`、`max_tokens`（必填）、`messages` | 把显示名当模型 ID，或忘记传 `max_tokens` |
| **SSE 流式事件** | `message_start`、`content_block_delta`、`message_delta`、`message_stop` | 伪流式转换丢失 `usage` 或缺少结束事件 |
| **工具调用** | JSON Schema、`tool_use`、`tool_result` 与拒绝/错误回传 | 仅能文本对话，一到多轮工具调用就报 `400` / `422` |

## 2. 最小文本请求验证 {#minimal-request}

先用极短提示和较小的 `max_tokens` 确认返回合法的 Messages JSON（注意：Anthropic Messages 的路径为 `{根地址}/v1/messages`，因此填入客户端 `ANTHROPIC_BASE_URL` 时通常只写根地址 `https://api.yuhe.win`，避免重复拼接 `/v1`）：

=== "macOS / Linux（Bash / zsh）"

    ```bash
    export ANTHROPIC_BASE_URL="https://api.yuhe.win"
    printf 'API Key: ' >&2
    IFS= read -rs ANTHROPIC_TEST_KEY
    printf '\n' >&2

    curl -sS -w '\nHTTP %{http_code}\n' "$ANTHROPIC_BASE_URL/v1/messages" \
      -H "x-api-key: $ANTHROPIC_TEST_KEY" \
      -H "anthropic-version: 2023-06-01" \
      -H "content-type: application/json" \
      -d '{
        "model": "请替换为模型广场中的准确Claude模型ID",
        "max_tokens": 64,
        "messages": [{"role": "user", "content": "只回复 OK"}]
      }'

    unset ANTHROPIC_TEST_KEY
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    $env:ANTHROPIC_BASE_URL = "https://api.yuhe.win"
    $secKey = Read-Host "API Key" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secKey)
    try {
      $apiKey = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
      $OutputEncoding = [System.Text.UTF8Encoding]::new($false)
      $body = '{"model":"请替换为模型广场中的准确Claude模型ID","max_tokens":64,"messages":[{"role":"user","content":"只回复 OK"}]}'
      $body | curl.exe -sS -w "`nHTTP %{http_code}`n" "$env:ANTHROPIC_BASE_URL/v1/messages" `
        -H "x-api-key: $apiKey" `
        -H "anthropic-version: 2023-06-01" `
        -H "content-type: application/json" `
        --data-binary "@-"
    } finally {
      [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
      Remove-Variable apiKey, secKey, bstr -ErrorAction SilentlyContinue
      Remove-Item Env:ANTHROPIC_BASE_URL -ErrorAction SilentlyContinue
    }
    ```

最小非流式通过后，再依次加上 `"stream": true` 与单个只读工具定义，分段定位问题。

## 3. 新特性核验：`compact-2026-09-04` 按需服务端压缩 {#on-demand-compaction}

Anthropic Messages API 通过 Beta 头 **`anthropic-beta: compact-2026-09-04`** 引入了**按需会话压缩（On-Demand Compaction）**。它与早期依赖 `context_management` 在请求中途按阈值被动触发的压缩有本质区别：

| 对比维度 | 早期阈值触发压缩（`context_management`） | 按需服务端压缩（`compact-2026-09-04`） |
|---|---|---|
| **触发时机** | 接近 Token 阈值时在推理中途自动触发 | 由应用自主决定（如阶段完成、用户空闲或重任务前异步调用） |
| **请求方式** | 依赖 `context_management` 自动策略 | 顶层显式传入 `"compaction": {"type": "summarize"}` |
| **返回形态** | 压缩与当轮回答耦合 | 返回单条**带密码学签名的 compaction block**，且 `"stop_reason": "compaction"` |
| **历史裁剪灵活性** | 较难精细保留尾部原文 | 可把签名压缩块放进后续 `messages` 开头替代旧轮次，并在后面原样保留最近几轮对话（含受支持模型的 thinking 块） |

### 关键协议约束与兼容核查点 {#compaction-constraints}

1. **双阶段必带 Beta 头**：无论是**发起压缩**的请求，还是后续**回传签名 compaction block** 的每一轮对话请求，都必须携带 `anthropic-beta: compact-2026-09-04`；
2. **互斥参数禁混用**：在同一请求中，顶层 `"compaction"` 参数**不能与 `context_management` 同时传递**，否则服务端直接报错；
3. **签名块必须原样回传**：服务端生成的 compaction block 带有密码学签名；如果自建代理或第三方兼容网关修改了字段结构、丢弃了签名字段，或者把响应强转成 OpenAI Chat 格式再转回，后续请求校验会直接失败；
4. **模型能力前提**：需确认目标模型与云宿主（Claude API / AWS Bedrock / Google Cloud / Microsoft Foundry 或对应中转上游）在当前能力清单中声明支持 compaction。

### 最小按需压缩探测请求 {#compaction-probe}

=== "macOS / Linux（Bash / zsh）"

    ```bash
    export ANTHROPIC_BASE_URL="https://api.yuhe.win"
    printf 'API Key: ' >&2
    IFS= read -rs ANTHROPIC_TEST_KEY
    printf '\n' >&2

    curl -sS -w '\nHTTP %{http_code}\n' "$ANTHROPIC_BASE_URL/v1/messages" \
      -H "x-api-key: $ANTHROPIC_TEST_KEY" \
      -H "anthropic-version: 2023-06-01" \
      -H "anthropic-beta: compact-2026-09-04" \
      -H "content-type: application/json" \
      -d '{
        "model": "请替换为支持Compaction的Claude模型ID",
        "max_tokens": 1024,
        "compaction": { "type": "summarize" },
        "messages": [
          {"role": "user", "content": "我们正在重构订单服务的幂等校验，采用 Redis SET NX 方案。"},
          {"role": "assistant", "content": "已记录：订单幂等校验采用 Redis SET NX，待补充超时与回滚策略。"}
        ]
      }'

    unset ANTHROPIC_TEST_KEY
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    $env:ANTHROPIC_BASE_URL = "https://api.yuhe.win"
    $secKey = Read-Host "API Key" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secKey)
    try {
      $apiKey = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
      $OutputEncoding = [System.Text.UTF8Encoding]::new($false)
      $body = '{"model":"请替换为支持Compaction的Claude模型ID","max_tokens":1024,"compaction":{"type":"summarize"},"messages":[{"role":"user","content":"我们正在重构订单服务的幂等校验，采用 Redis SET NX 方案。"},{"role":"assistant","content":"已记录：订单幂等校验采用 Redis SET NX，待补充超时与回滚策略。"}]}'
      $body | curl.exe -sS -w "`nHTTP %{http_code}`n" "$env:ANTHROPIC_BASE_URL/v1/messages" `
        -H "x-api-key: $apiKey" `
        -H "anthropic-version: 2023-06-01" `
        -H "anthropic-beta: compact-2026-09-04" `
        -H "content-type: application/json" `
        --data-binary "@-"
    } finally {
      [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
      Remove-Variable apiKey, secKey, bstr -ErrorAction SilentlyContinue
      Remove-Item Env:ANTHROPIC_BASE_URL -ErrorAction SilentlyContinue
    }
    ```

验收标准：返回 HTTP `200`，响应 JSON 中 `stop_reason` 为 `"compaction"`，且 `content` 中包含带签名的 compaction 块；若返回 `400` 提示未知字段或忽略 `compaction` 直接普通回复，说明当前上游或网关尚未透传/支持 `compact-2026-09-04`，此时应回退到客户端本地 `/compact` 策略。

## 3.1 Claude 5.6 结构化输出（Structured Outputs）兼容与计费避坑 {#structured-outputs-5-6}

> ⚠️ **重大接口行为变化（2026-12 官方文档更新）**：Anthropic 官方 [Structured Outputs 排障文档](https://platform.claude.com/docs/en/build-with-claude/structured-outputs/troubleshooting) 与 [早期模型说明](https://platform.claude.com/docs/en/build-with-claude/structured-outputs/earlier-models) 明确：Claude 5.5 及更早版本号模型（含 Claude Haiku 5.5、Claude Fable 5.2、Claude Mythos Preview）不会返回 `schema_enforcement_failed`；而**晚于 Claude 5.5 的模型（如 `claude-opus-5-6` / `claude-sonnet-5-6`）在极少数情况下，JSON 输出（`output_config.format`，`type: "json_schema"`）可能不符合 Schema 并返回 `stop_reason: "schema_enforcement_failed"`**。

生产接入或经中转站切到 Claude 5.6 时，必须核查并改造以下 4 点：

1. **先验 `stop_reason == "end_turn"` 再解析**：直接 Messages API 在发生 `schema_enforcement_failed` 时仍可能返回 `HTTP 200`。按官方恢复步骤，应**丢弃该响应、不要执行其中任何工具调用、也不要将其写入对话历史**（服务端工具可能已运行且重发会再次运行）；Python/TS SDK 的 `client.messages.parse()` 不会自动重试，且截断时抛出的 `ValidationError`/`AnthropicError` 不直接包含 `stop_reason`，生产建议改用 `client.messages.create()` 先检查 `stop_reason == "end_turn"` 再解析。
2. **注意跨接口状态分叉**：Batch API 中失败项的结果类型仍可能标为 `succeeded`；经 **OpenAI SDK 兼容层**调用时，`finish_reason` 会被映射为 **`length`**（与达到 token 上限一致），排错时勿直接归因为网关断流。
3. **控制重试上限与成本**：失败响应及未返回给调用方的生成输出、思考（thinking）token 均计入用量与 `max_tokens` 限制——业务代码仅做有限次重发（如 1 次），若再次失败应检查提示词与 Schema 字段要求是否冲突并转人工/日志，切勿无限重试。
4. **预留约 2 倍 `max_tokens` 与区分工具校验**：官方文档建议 `max_tokens` 至少预留预期输出（含 thinking）约 **2 倍**空间以防 JSON 截断（`stop_reason: "max_tokens"`）；若核心诉求是防止**工具入参**格式错乱，请为工具定义开启 `strict: true`（strict tool use）。

## 4. 排错顺序 {#troubleshooting-order}

1. **401 Unauthorized**：检查 `x-api-key`（或 `ANTHROPIC_AUTH_TOKEN`）、Key 有效性与是否残留冲突环境变量。
2. **404 Not Found**：核对模型 ID（区分大小写、注意 Claude 4.6/4.7/4.8 在 Claude Code 中需使用破折号名）以及路径是否重复拼了 `/v1`。
3. **400 / 422 参数错误**：先去掉 `anthropic-beta`、`compaction`、`thinking` 等扩展参数退回最小消息体；若开启按需压缩报错，核查是否误与 `context_management` 同传。
4. **流式中断**：保存最后一个 SSE 事件名，检查是否缺少 `message_stop` 或反向代理超时切断长连接。
5. **工具调用失败**：单独验证最小单工具 Schema 与 `tool_result` 回传，不要直接归因于网络波动。

## 5. 常见问题 FAQ {#faq}

### OpenAI-compatible API 能直接给 Claude Code 用吗？ {#faq-openai-compatible}

不能直接推断。Claude Code 需要 Anthropic Messages 兼容路径，或经过完整协议转换且能正确处理工具调用与压缩事件的网关（例如 [Tokedex 网关](../self-hosted/tokedex.md) 也明确提醒 Claude Code 绑 OpenAI 模型容易在上下文压缩时因返回工具调用而中断）。

### 兼容中转站不支持 `compact-2026-09-04` 会影响日常使用吗？ {#faq-compaction-fallback}

不影响基础对话与普通工具调用，但依赖服务端签名压缩的长会话自动化程序会报错或无法省 Token。使用前建议用第 3 节的探测命令先确认上游支持情况。

## 6. 官方来源与相关教程 {#references}

- [Anthropic Messages API 官方文档](https://docs.anthropic.com/en/api/messages)
- [Anthropic Structured Outputs 官方文档](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) · [Troubleshooting（`schema_enforcement_failed` 与平台差异）](https://platform.claude.com/docs/en/build-with-claude/structured-outputs/troubleshooting) · [Claude 5.5 及更早模型说明](https://platform.claude.com/docs/en/build-with-claude/structured-outputs/earlier-models)
- [Claude Code 基础接入教程](../coding-tools/claude-code.md) · [Claude Code 进阶配置](../coding-tools/claude-code-advanced.md)
- [API 中转站选择与最小验证指南](api-relay-guide.md)
- [通用排错手册](troubleshooting.md)
