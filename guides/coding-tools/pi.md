---
title: Pi Coding Agent 安装与自定义 models.json 兼容端点配置教程（含 Pi Roam 边界说明）
description: 覆盖开源终端编码代理 Pi（earendil-works/pi）跨平台安装、~/.pi/agent/models.json 接入 OpenAI/Anthropic 兼容中转端点、常用交互命令与 Pi Roam 生态边界。
last_verified: 2026-12-24
last_updated: 2026-12-24
applies_to: Pi Coding Agent（@earendil-works/pi-coding-agent）
reading_time: 约 9 分钟
rollback_level: 低（移除或还原 ~/.pi/agent/models.json）
---

# Pi Coding Agent 安装与自定义兼容端点配置教程

[← 返回教程目录](../教程总目录.md)

> 📝 **说明**：本文适用于官方 API、本地推理引擎（Ollama / LM Studio / FreeToken / Magnitude / vLLM）及任何符合 OpenAI 或 Anthropic 协议的兼容中转服务。还没有测试 Key 时，可前往 [雨禾 AI 控制台](https://www.yuhe.win/keys) 获取分组 Key（国内直连 `https://api.yuhe.win` / 海外加速 `https://cf.yuhe.win`），并在 [模型广场](https://www.yuhe.win/model-plaza) 复制准确模型 ID。

**直接回答：Pi（`earendil-works/pi`，MIT 协议开源）是一款强调极简内核与高可扩展性的终端编码 Agent 套件（CLI / TUI / RPC / TypeScript SDK）；接入自定义兼容端点无需改动源码，只需在 `~/.pi/agent/models.json` 中声明 `providers`、`baseUrl`、`api`（支持 `openai-completions`、`openai-responses`、`anthropic-messages` 与 `google-generative-ai`）和 `$ENV_NAME` 密钥引用，随后在交互界面运行 `/model` 即可热重载生效。**

## 1. Pi 是什么与生态边界 {#overview}

Pi 的设计哲学是把核心保持精简（不包含写死的 Plan Mode 或内置多子代理框架），而把定制交给扩展（`extensions/`）、技能（`skills/`）、提示词模板（`prompts/`）与可分享的 Pi Package。

- **开源底座与包名**：主仓 [`earendil-works/pi`](https://github.com/earendil-works/pi)（MIT 许可），核心 npm 包为 `@earendil-works/pi-coding-agent`，底层统一多供应商接口包为 `@earendil-works/pi-ai`。
- **多形态运行**：日常交互式终端（`pi`）、脚本与无头 JSON 模式、RPC 进程控制以及 TypeScript SDK 嵌入。

> ⚠️ **产品边界｜Pi Coding Agent 与 Pi Roam 的区别**：Earendil 近期还发布了面向多用户协作与长时运行智能体的开源产品层 **Pi Roam**（配套提供付费托管推理服务 **Radius**）。本教程聚焦 **Pi Coding Agent 本地终端 CLI/TUI 与 `models.json` 兼容端点配置**，不覆盖 Pi Roam 多用户服务器或 Radius 托管计费的部署流程；若仅需在个人开发机通过中转 API 写代码，直接安装本篇的 Pi Coding Agent 即可。

## 2. 安装 Pi Coding Agent {#installation}

Pi 依赖 `Node.js >= 22.19`（官方安装脚本会在缺少合适版本时自动补装）。按系统选择一种方式安装：

=== "macOS / Linux（官方安装脚本）"

    ```bash
    curl -fsSL https://pi.dev/install.sh | sh
    pi --version
    ```

=== "Windows PowerShell（官方安装脚本）"

    ```powershell
    powershell -c "irm https://pi.dev/install.ps1 | iex"
    pi --version
    ```

=== "npm（已有 Node.js >= 22.19）"

    ```bash
    npm install -g --ignore-scripts @earendil-works/pi-coding-agent
    pi --version
    ```

=== "Nix（macOS / Linux）"

    ```bash
    nix profile add github:earendil-works/pi/stable
    pi --version
    ```

## 3. 配置目录与认证优先级 {#config-dir-and-auth}

Pi 的用户级配置默认存放在 **`~/.pi/agent/`**（可通过环境变量 `PI_CODING_AGENT_DIR` 指定自定义目录），项目级配置位于工作目录 `.pi/`（需授予项目信任后加载）。核心文件如下：

| 路径 | 用途 |
| :--- | :--- |
| `~/.pi/agent/models.json` | 自定义兼容端点、新增模型及内置供应商 `baseUrl` 覆盖 |
| `~/.pi/agent/auth.json` | `/login` 保存的 API Key 与 OAuth 凭据 |
| `~/.pi/agent/settings.json` | 偏好设置、默认模型、资源路径与 Pi 包声明 |
| `~/.pi/agent/mcp.json` | 全局可用的 MCP Server 列表 |
| `~/.pi/agent/skills/`、`extensions/` | 用户级 Skills 与扩展插件 |

凭据读取优先级从高到低为：**命令行 `--api-key` > `auth.json` > `models.json` 中的 `apiKey` > 环境变量 / 云凭据**。

## 4. 通过 `models.json` 接入自定义兼容端点 {#configure-models-json}

### 4.1 临时设置环境变量（不落明文 Key） {#set-env-key}

`models.json` 的 `apiKey` 字段支持 `$NAME` / `${NAME}` 环境变量插值（也支持 `!command` 动态读取，注意命令每次请求时执行且不缓存）。建议把 Key 放进环境变量：

=== "macOS / Linux（Bash / zsh）"

    ```bash
    printf '输入雨禾 API Key: '
    IFS= read -rs YUHE_API_KEY
    echo
    export YUHE_API_KEY
    ```

=== "Windows PowerShell"

    ```powershell
    $sec = Read-Host -Prompt "输入雨禾 API Key" -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
    try {
      $env:YUHE_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    } finally {
      [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
      Remove-Variable sec, bstr -ErrorAction SilentlyContinue
    }
    ```

### 4.2 编写 `~/.pi/agent/models.json` {#write-models-json}

下面示例同时演示 **OpenAI Chat Completions**、**OpenAI Responses** 与 **Anthropic Messages** 三类自定义端点配置（按你实际在 [雨禾模型广场](https://www.yuhe.win/model-plaza) 核实到的模型 ID 填写）：

```json
{
  "$schema": "https://pi.dev/schemas/models.schema.json",
  "providers": {
    "yuhe-openai": {
      "name": "Yuhe OpenAI Compatible",
      "baseUrl": "https://api.yuhe.win/v1",
      "api": "openai-completions",
      "apiKey": "$YUHE_API_KEY",
      "models": [
        {
          "id": "gpt-6.3-astra",
          "name": "GPT-6.3 Astra (Yuhe)",
          "input": ["text", "image"]
        }
      ]
    },
    "yuhe-anthropic": {
      "name": "Yuhe Anthropic Messages",
      "baseUrl": "https://api.yuhe.win",
      "api": "anthropic-messages",
      "apiKey": "$YUHE_API_KEY",
      "models": [
        {
          "id": "claude-sonnet-5-6",
          "name": "Claude Sonnet 5.6 (Yuhe)",
          "input": ["text", "image"]
        }
      ]
    }
  }
}
```

> 📝 **仅改内置供应商代理地址**：如果你想保留内置 `anthropic` 或 `openai` 的默认模型清单与认证方式，只把流量改走中转代理，在 `models.json` 中仅覆盖该内置键的 `baseUrl` 即可（例如 `"anthropic": { "baseUrl": "https://api.yuhe.win" }`）。

## 5. 启动与最小验证 {#verify-first-run}

进入一个不含敏感数据的测试仓库，启动 Pi 并验证模型加载：

```bash
pi
```

在交互终端中按顺序核对：

1. 输入 `/model`：Pi 会**自动热重载 `models.json`**；选择刚配置的自定义模型（`Ctrl+S` 可存为默认，`Ctrl+P` 快速切换）；
2. 如需调整思考强度，输入 `/thinking`；
3. 发送一条只读验证指令（例如 `请只读列出当前目录结构，不要修改任何文件或运行安装命令`），确认能够正常流式返回并调用只读工具；
4. 常用维护命令：`pi update` 升级客户端、`pi update --models` 刷新模型目录、`/reload` 重载手工修改的设置与扩展。

## 6. 常见问题与排错 {#troubleshooting}

| 现象 | 排查要点 |
| :--- | :--- |
| `/model` 里看不到新加的模型 | 校验 `~/.pi/agent/models.json` 是否为合法 JSON，且每个自定义 Provider 均填写了 `baseUrl` 与 `api`（如 `openai-completions` 或 `anthropic-messages`） |
| 401 Unauthorized | 核对终端是否已导出 `$YUHE_API_KEY`，以及 `~/.pi/agent/auth.json` 中是否存在旧凭据抢占了更高优先级 |
| 404 Not Found | 核对协议路径：`openai-completions` / `openai-responses` 通常需要带 `/v1`，而 `anthropic-messages` 的 `baseUrl` 通常不重复加 `/v1` |
| 本地模型对接 | 若想对接本机 [FreeToken](../local-models/freetoken.md)（`127.0.0.1:1919`）或 [Magnitude](../local-models/magnitude.md)（`127.0.0.1:10100/inference/v1`），在 `apiKey` 填任意占位字符串（如 `"local"`）即可让 Pi 识别该端点 |

## 7. 官方来源 {#official-sources}

- [Pi 官方 GitHub 仓库（`earendil-works/pi`）](https://github.com/earendil-works/pi)
- [Pi Models 配置说明（`models.md`）](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/models.md)
- [Pi `models.json` 全字段参考（`models-configuration.md`）](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/models-configuration.md)
- [Pi 配置目录参考（`configuration.md`）](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/configuration.md)
