---
title: Cursor（现 Grok Build）自定义模型不可用：模型列表、BYOK 与 Agent 排查
description: Cursor 已于 2026-11-30 正式更名为 Grok Build。本文排查桌面版模型不显示、BYOK 不生效、聊天成功但 Agent 失败等问题，并提供终端版 Grok Build（grok CLI）自定义端点的排查路径。
last_verified: 2026-12-15
last_updated: 2026-12-15
---

# Cursor（现 Grok Build）自定义模型不可用：模型列表、BYOK 与 Agent 排查

[← 返回教程目录](../教程总目录.md)

> ❗ **重要｜品牌更名提示（2026-11-30）**：Cursor 已于 **2026-11-30** 正式更名为 **Grok Build**（协作集成触发词由 `@Cursor` 变更为 `@Build`，第三方模型与原配置继续兼容）。如果你已改用终端版 `grok` CLI，请对照 [Grok Build（`grok` CLI）配置教程](grok-build.md) 检查 `~/.grok/config.toml`；尚未准备测试 Key 可前往 [雨禾 AI 控制台](https://www.yuhe.win/keys) 获取（国内直连 `https://api.yuhe.win` / 海外加速 `https://cf.yuhe.win`）。

**直接回答：Cursor（现 Grok Build 桌面版）的模型列表展示、BYOK 鉴权、Override Base URL 和 Agent 工具调用分属不同层级，不能只看界面里模型名称是否显示就判断可用。** 先在终端用最小 HTTP 请求验证上游模型 ID 与协议正常，再逐层定位是客户端白名单限制、认证优先级冲突，还是工具调用兼容边界。

## 1. 五步标准排查顺序 {#troubleshooting-order}

1. **确认当前形态与入口**：先分清你在排查的是桌面版（原 Cursor / 现 Grok Build 桌面版 `Settings → Models`）还是终端版 `grok` CLI（`~/.grok/config.toml`）。
2. **核对三要素同源**：确认 API Key、Base URL 与模型 ID 来自同一服务商，且模型 ID 直接从控制台（如 [雨禾模型广场](https://www.yuhe.win/model-plaza)）复制，未混用显示名称。
3. **绕过客户端做最小连通性探活**：在终端直接请求 `/v1/models` 与非流式 `/v1/chat/completions`，排除 Key 权限、余额或路径拼错。
4. **分层验证客户端能力**：按「普通短文本 → 流式输出 → 长上下文 → Agent 工具调用」顺序逐步排查。
5. **查看真实状态码与协议头**：不要只看 UI 模糊弹窗，结合 HTTP 状态码（`401` / `403` / `404` / `422` / `429`）和调试日志定位根因。

## 2. 终端最小探活命令 {#minimal-probe}

先用与客户端无关的命令行确认上游本身可用（以雨禾 AI `https://api.yuhe.win/v1` 为例，静默读取 Key 避免落入命令历史）：

=== "macOS / Linux（Bash / zsh）"

    ```bash
    export AI_BASE_URL="https://api.yuhe.win/v1"
    printf 'API Key: ' >&2
    IFS= read -rs AI_API_KEY
    printf '\n' >&2

    curl -sS -w '\nHTTP %{http_code}\n' "$AI_BASE_URL/models" \
      -H "Authorization: Bearer $AI_API_KEY"

    unset AI_API_KEY
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    $env:AI_BASE_URL = "https://api.yuhe.win/v1"
    $secKey = Read-Host "API Key" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secKey)
    try {
      $apiKey = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
      curl.exe -sS -w "`nHTTP %{http_code}`n" "$env:AI_BASE_URL/models" `
        -H "Authorization: Bearer $apiKey"
    } finally {
      [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
      Remove-Variable apiKey, secKey, bstr -ErrorAction SilentlyContinue
    }
    ```

如果终端已返回 `HTTP 200` 且响应中包含目标模型 ID，说明问题在客户端配置或兼容边界，继续对照下表。

## 3. 常见现象与根因对照 {#common-symptoms}

| 常见现象 | 桌面版（原 Cursor / 现 Grok Build 桌面版）原因 | 终端版 `grok` CLI 排查方向 |
|---|---|---|
| 模型不显示 / 找不到模型 | 客户端内置白名单限制，或界面不支持填写任意自定义 ID | 运行 `grok models` 检查 `[model.<name>]` 拼写，并排查是否被企业 `requirements.toml` 的 `allowed_models` 锁定 |
| 聊天可用，Agent 不可用 | 桌面版 BYOK 与 Override Base URL 对 Agent 工具调用不保证全兼容 | 检查 `api_backend`（`chat_completions` / `responses` / `messages`）是否与上游匹配，必要时单模型设 `stream_tool_calls = false` |
| `401 Unauthorized` | Key 未保存、前后混入空格，或同时开启多个 BYOK 导致覆盖 | 注意 `~/.grok/auth.json` 会话 Token 优先级高于全局 `XAI_API_KEY`，建议在模型块显式写 `env_key` 或先 `grok logout` |
| `404 Not Found` | Base URL 漏写或重复写了 `/v1`，或模型 ID 与上游不一致 | 检查 `base_url` 与协议后缀，避免把 `/chat/completions` 整段填进 `base_url` |
| 协作集成 `@Cursor` 无响应 | 2026-11-30 更名后集成提及词已调整 | 将 Slack / GitHub / Linear / Jira 中的提及词由 `@Cursor` 改为 `@Build` |

## 4. 相关教程 {#related-guides}

- [Cursor（现已更名为 Grok Build）桌面版完整配置](cursor.md)
- [Grok Build（`grok` CLI）安装、自定义模型与 ACP 教程](grok-build.md)
- [Tool Calling 兼容性说明](../basics/tool-calling-compatibility.md)
- [API Base URL 路径与 404 排查](../basics/api-base-url-path-troubleshooting.md)
