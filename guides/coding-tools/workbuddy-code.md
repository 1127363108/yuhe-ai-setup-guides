---
title: 腾讯 WorkBuddy AI / CodeBuddy 5.0 配置教程：接入雨禾自定义 OpenAI API
description: 基于 WorkBuddy AI 5.12.5 与 CodeBuddy 5.0 官方文档的中文实战指南：GUI 与 models.json（~/.workbuddy-ai 与 ~/.codebuddy 双路径区分）、完整 /v1/chat/completions 填法、安全中心网络与 HTTP 拦截白名单、agent-harness 3002 排错与 Ollama 本地模型。
last_updated: 2026-12-24
applies_to: CodeBuddy 5.0 / WorkBuddy AI 5.12.5+
reading_time: 约 9 分钟
rollback_level: 低（删除对应自定义条目即可还原）
---

# 腾讯 WorkBuddy AI / CodeBuddy 5.0 配置教程：接入自定义 OpenAI API

[← 返回教程目录](../教程总目录.md)

**直接回答：** 腾讯 WorkBuddy AI（[`workbuddy.ai`](https://www.workbuddy.ai/)）与升级到 5.0 架构的 CodeBuddy（[`codebuddy.cn`](https://www.codebuddy.cn/)，国内开发者也常称 WorkBuddy Code 5.0）**均原生支持自定义 OpenAI Chat Completions 兼容接口（A 级直连接入）**。通过桌面端 `头像 > 系统设置 > 模型` 或本地 `models.json` 填入 [雨禾 AI](https://www.yuhe.win/keys) 的完整端点 `https://api.yuhe.win/v1/chat/completions`（海外加速 `https://cf.yuhe.win/v1/chat/completions`）、API Key 和准确模型 ID 即可切换推理上游；升级 5.0 后若遇报错 `3002` 或本地请求被拦，请同步放行独立出网进程 `agent-harness` 并在「安全中心」调整网络/HTTP 规则。

!!! info "先分清两个常见版本与配置文件路径"
    腾讯云代码助手生态同时包含面向办公与通用 Agent 的 **WorkBuddy AI 桌面端** 和面向编程开发的 **CodeBuddy IDE / CLI（5.0）**，两者的用户级 `models.json` 路径不同，切勿改错文件：

    | 产品线 | 官网与核验版本 | 默认用户级配置路径 | 地址自动补全规则 |
    | :--- | :--- | :--- | :--- |
    | **WorkBuddy AI 桌面端** | [`workbuddy.ai`](https://www.workbuddy.ai/)（`5.12.5`） | `~/.workbuddy-ai/models.json`<br>Windows：`%USERPROFILE%\.workbuddy-ai\models.json` | 默认关闭「自定义协议」开关时自动规范化补全 `/chat/completions`；开启后按完整 URL 原样请求 |
    | **CodeBuddy IDE / 5.0** | [`codebuddy.cn`](https://www.codebuddy.cn/)（`5.0`） | `~/.codebuddy/models.json`<br>项目级：`<workspace>/.codebuddy/models.json` | **`url` 必须填写完整路径**（一般以 `/chat/completions` 结尾） |

    > 实际目录若被自定义过，请以客户端「模型设置」页显示的本地路径为准。

---

## 1. 接入前准备与计费边界 {#prerequisites}

1. **系统要求**：Windows 10 及以上（不支持 Win 7/8/8.1）或 macOS 12（Monterey）及以上。
2. **获取密钥与模型 ID**：登录 [雨禾 AI 控制台](https://www.yuhe.win/keys) 创建专用分组 API Key（方便独立统计与随时吊销），在 [模型广场](https://www.yuhe.win/model-plaza) 复制准确模型 ID（确认支持 Chat Completions 与工具调用）。
3. **CC Switch 联动（可选）**：如果你同时管理多款编程工具，[CC Switch v4](cc-switch.md) 已将 WorkBuddy 与 CodeBuddy CLI 纳入共存式供应商列表，也可用 [Magpie](magpie.md) 的本地四协议网关统一调度。

> ⚠️ **注意｜BYOK 与平台积分、隐私边界**：自定义模型会把**模型推理请求**发往你指定的 OpenAI 兼容端点并按雨禾 AI 账户计费；但**联网搜索、外部连接器、图像生成或其他在线增值功能**仍可能访问腾讯云/WorkBuddy 官方服务或消耗账号权益，不能笼统视为“所有功能完全零积分或完全离线”。

---

## 2. 方式一：桌面端 GUI 添加自定义模型（推荐） {#gui-setup}

<div class="yh-steps" markdown>

1. **打开模型管理入口**
   启动客户端并登录后，进入 **`头像 > 系统设置 > 模型`**（CodeBuddy IDE 位于设置页对应模型配置面板）。
2. **新增自定义提供商**
   点击添加自定义模型；如果列表无对应预设，选择 **自定义 / Custom**，按下面对照表填写：

   | 字段 | 雨禾国内直连（推荐主力） | 雨禾海外 / 代理加速 | 说明 |
   | :--- | :--- | :--- | :--- |
   | 接口地址 (`url`) | `https://api.yuhe.win/v1/chat/completions` | `https://cf.yuhe.win/v1/chat/completions` | 填写完整 Chat Completions 路径最稳妥；WorkBuddy AI 若未开启「自定义协议」，填 `/v1` 也会自动补全 |
   | API Key (`apiKey`) | 你的雨禾 Key | 你的雨禾 Key | 必须填实际密钥值，**不支持填 `$ENV_VAR` 变量名** |
   | 模型名称 (`id`) | 模型广场复制的准确 ID | 模型广场复制的准确 ID | 传给接口的 `model` 参数值，区分大小写 |
   | 工具调用 (`supportsToolCall`) | 按模型实际能力勾选 | 按模型实际能力勾选 | 仅当上游模型支持原生 function/tool calling 时开启 |
   | 图片输入 (`supportsImages`) | 按模型实际能力勾选 | 按模型实际能力勾选 | 仅代表能识图输入，不代表能生图 |
   | 推理模式 (`supportsReasoning`) | 按模型实际能力勾选 | 按模型实际能力勾选 | 勿给不支持推理参数的模型强行开启 |

3. **先点「测试连接」，再手动选模**
   点击「测试连接」验证基础连通性（测试请求可能产生少量用量）。保存配置**不会自动切换已有会话**，需回到对话框的模型选择器中手动切到刚添加的自定义模型。

</div>

---

## 3. 方式二：直接编辑 `models.json`（含项目级覆盖） {#models-json}

如果你习惯团队共享无密钥模板或在 CodeBuddy IDE 中按项目切换模型，可直接编辑 `models.json`（官方支持热重载）：

```json
{
  "models": [
    {
      "id": "替换为雨禾模型ID",
      "name": "Yuhe Custom Model",
      "vendor": "OpenAI",
      "apiKey": "替换为你的雨禾实际API_Key",
      "url": "https://api.yuhe.win/v1/chat/completions",
      "maxInputTokens": 128000,
      "maxOutputTokens": 8192,
      "supportsToolCall": true,
      "supportsImages": false,
      "supportsReasoning": false
    }
  ],
  "availableModels": [
    "替换为雨禾模型ID"
  ]
}
```

关键字段与优先级坑点：

- **`apiKey` 是明文值，不是环境变量名**：千万不要把含真实 Key 的 `.codebuddy/models.json` 提交到 Git！请立刻把 `.codebuddy/models.json` 加入 `.gitignore`。
- **优先级与 `availableModels` 覆盖规则**：项目级 `models.json` > 用户级 `models.json` > 内置默认配置；其中 `models` 按 `id` 合并覆盖，而 **`availableModels` 为项目级整数组完全覆盖用户级**（留空或省略则显示全部模型）。
- **`maxInputTokens` / `maxOutputTokens` 勿虚填**：填得超过模型真实上限只会延迟压缩并导致服务端报 400。
- **`supportsToolCall` 只是能力声明**：它不能让不支持工具调用的模型凭空学会读文件或跑命令。

### 接入本地 Ollama 模型（可选） {#ollama-local}

如需在本机运行开源模型，安装并启动 Ollama 后，选择 Ollama 预设或填入以下地址（无需 `apiKey`）：

```text
http://localhost:11434/v1/chat/completions
```

本地模型仍会占用本机内存与算力，且若开启了联网搜索或在线连接器，相关步骤仍会出网。

---

## 4. 最小连通性预检（不写历史、不回显 Key） {#smoke-test}

在客户端里测试前，建议先用一行命令确认雨禾 Key 与模型 ID 在 `/v1/chat/completions` 上可用：

=== "macOS / Linux（Bash / zsh）"

    ```bash
    printf 'YUHE_API_KEY: ' >&2
    IFS= read -rs YUHE_API_KEY
    printf '\n' >&2
    printf 'Authorization: Bearer %s\n' "$YUHE_API_KEY" | \
      curl -sS https://api.yuhe.win/v1/chat/completions \
        -H "Content-Type: application/json" \
        -H @- \
        -d '{"model":"替换为模型ID","messages":[{"role":"user","content":"只回复 OK"}],"max_tokens":16}'
    unset YUHE_API_KEY
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    $secKey = Read-Host "YUHE_API_KEY" -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secKey)
    try {
      $key = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
      "Authorization: Bearer $key" | curl.exe -sS https://api.yuhe.win/v1/chat/completions `
        -H "Content-Type: application/json" `
        -H "@-" `
        -d '{\"model\":\"替换为模型ID\",\"messages\":[{\"role\":\"user\",\"content\":\"只回复 OK\"}],\"max_tokens\":16}'
    } finally {
      [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
    }
    ```

海外/代理环境把 `https://api.yuhe.win` 换成 `https://cf.yuhe.win` 即可。

---

## 5. 5.0 重大变化：安全中心白名单与 `agent-harness` 进程（错误 3002） {#security-center-and-3002}

升级到 CodeBuddy 5.0 后，原有的自动运行开关、自定义命令黑名单与安全类别设置**不会自动迁移**，而是由全新的**安全沙箱 + 安全中心**接管（规则修改后**下一轮执行立即生效，无需重启**）：

1. **放行 `agent-harness` 独立出网进程（治错误码 `3002`）**
   从 5.0 起，对话的模型请求不再由主进程发出，而是交给独立进程 **`agent-harness`**（Windows 为 `agent-harness.exe`）。企业防火墙或终端安全软件若只放行了 `CodeBuddy.exe`、未放行 `agent-harness.exe`，会出现「内置终端能联网，但对话提示网络连接失败 / 3002」：
   - 独立版典型路径：`<安装目录>\resources\app\extensions\genie\harness\node_modules\@tencent-ai\agent-harness-win32-x64\bin\agent-harness.exe`
   - VS Code 插件（VSIX）典型路径：`%USERPROFILE%\.vscode\extensions\<扩展目录>\harness\node_modules\@tencent-ai\agent-harness-win32-x64\bin\agent-harness.exe`
   - macOS / Linux：位于对应平台包 `@tencent-ai/agent-harness-darwin-arm64`（等）的 `bin/agent-harness`
   - **不要按进程名宽泛放行 `node.exe`**，按具体路径放行主程序与 `agent-harness` 即可。
2. **安全中心 → 网络安全（连本地网关必查）**
   - **网络规则**：按域名设置允许/询问/拒绝（支持 `api.yuhe.win`、`*.yuhe.win`、IP；末尾加 `*` 可默认阻断其余地址）。
   - **HTTP 请求拦截**：分别控制是否允许未加密的 **HTTP 远程请求** 与 **本地 `localhost` 请求**。连接本机 Ollama、[Magpie](magpie.md)（`127.0.0.1:3425`）或 [CC Switch](cc-switch.md) 本地路由（`127.0.0.1:15721`）时，若请求被拦截，请在此放行本地 HTTP 请求。
3. **文件与命令安全**：规则**自上而下第一条命中生效**，勿在预置敏感文件保护规则上方放宽泛「允许」规则；默认开启自动备份与删除保护（移入回收站，可另启批量删除审批，默认阈值 500 个）。
4. **自定义 Agent 兼容提醒**：5.0 中旧内置命令（`init`、`cr`、`tests`、`fix`、`explain`、`rules`、`summarize`）改以 Skills 提供（压缩用 `/compact`）；自定义 Agent 若声明了 `tools` 列表，MCP 需改为 `mcp__<srv>__*` 或 `mcp__<srv>__<tool>` 写法。

---

## 6. 常见问题与回滚 {#troubleshooting}

| 现象 | 常见根因 | 排查与修复 |
| :--- | :--- | :--- |
| 对话提示网络连接失败 / `3002` | 企业防火墙/杀软拦截了 5.0 新增 `agent-harness` 进程 | 在任务管理器核对完整路径并放行 `agent-harness.exe` / `agent-harness`，再检查系统设置中的网络代理 |
| 报错 `404 Not Found` | `url` 少了 `/v1/chat/completions` 或误开启「自定义协议」 | CodeBuddy 5.0 强制填写完整 `/v1/chat/completions`；WorkBuddy AI 检查「自定义协议」开关是否与 URL 形式匹配 |
| 报错 `401 Unauthorized` | `apiKey` 误填成 `$VAR` 环境变量名，或 Key 分组不匹配 | `models.json` 必须填实际 Key 值；回 [雨禾控制台](https://www.yuhe.win/keys) 核对密钥状态与分组 |
| 本地 `127.0.0.1` 网关连不上 | 安全中心拦截了未加密本地 HTTP 请求 | 在「安全中心 → 网络安全」放行本地 `localhost` / `127.0.0.1` HTTP 请求与对应端口 |
| 能普通聊天但无法改文件/执行任务 | 未勾选 `supportsToolCall: true` 或所选模型不支持工具调用 | 先确认雨禾模型支持 tool calling，再勾选开关并新建短任务实测 |
| 改了 `models.json` 下拉列表没变化 | `availableModels` 过滤掉了新 ID，或改错了 `~/.workbuddy-ai` / `~/.codebuddy` | 检查 JSON 语法与 `availableModels`，核对客户端设置页显示的真实配置路径 |

**回滚方式**：在 `头像 > 系统设置 > 模型` 删除对应自定义条目，或直接从 `~/.workbuddy-ai/models.json` / `~/.codebuddy/models.json` 移除该对象并同步撤销测试 Key 即可，不影响内置模型与历史对话。

> 📝 **2026-12 内置模型池注记**：官方内置模型池近期已新增 **混元 Hy4.1 flash** 与 **Kimi K3.2 Flash**；若你同时使用自定义雨禾中转模型，仍按本文 `models.json` / 自定义 OpenAI 端点配置即可互不冲突。

---

## 7. 官方来源 {#official-sources}

- [WorkBuddy AI 模型配置文档（中文）](https://www.workbuddy.ai/docs/zh/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Model-Configuration)
- [WorkBuddy AI 系统设置与安装指南](https://www.workbuddy.ai/docs/zh/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/System-Settings)
- [CodeBuddy IDE 5.0 升级指南（含 `agent-harness` 与 `3002`）](https://www.codebuddy.cn/docs/ide/Getting-Started/Upgrade-5.0)
- [CodeBuddy IDE 自定义模型 `models.json` 规范](https://www.codebuddy.cn/docs/ide/Features/models)
- [CodeBuddy IDE 安全中心文档](https://www.codebuddy.cn/docs/ide/User-guide/Security-Center)
