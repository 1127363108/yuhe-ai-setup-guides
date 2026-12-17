---
title: Magpie 多 Agent 模型路由器配置与回滚教程
description: 基于 Magpie v0.1.6643（yetone/magpie）官方文档与实测命令的中文实战指南：101 款 Agent 统一接入、四协议本地网关 127.0.0.1:3425、雨禾 AI key=- 不留历史导入与 magpie://import 模板、本地隐私脱敏、MCP 防泄露红线及配置还原卸载排错。
last_updated: 2026-12-16
applies_to: Magpie v0.1.6643
reading_time: 约 12 分钟
rollback_level: 低（单 Agent disconnect 与配置还原卸载）
---

# Magpie 多 Agent 模型路由器配置与回滚教程

**直接回答：** Magpie（[`yetone/magpie`](https://github.com/yetone/magpie)，官网 [usemagpie.ai](https://usemagpie.ai)，签章发行仓 [`yetone/magpie-releases`](https://github.com/yetone/magpie-releases)）是一款跨平台、开源（MIT）的本地 AI Agent 模型路由器。它通过本机四协议互通网关 `http://127.0.0.1:3425`（OpenAI Chat `/v1`、OpenAI Responses `/v1`、Anthropic Messages、Google Gemini `/v1beta`），一次配置即可把 [雨禾 AI](https://www.yuhe.win/keys) 的双线路模型分发给 **101 款**主流 AI 编程工具与任意支持自定义 Base URL 的客户端，并同时提供桌面 GUI、托盘、TUI、Web 与系统守护进程五种运行形态，以及完整的单 Agent 脱管与配置还原卸载机制。

!!! warning "防同名混淆：本篇是 AI 模型路由器 `yetone/magpie`，不是窗口缩放器"
    GitHub 上另有一个知名 Windows 游戏/窗口超分工具 `Blinue/Magpie`。本教程介绍的是由 **yetone** 开发的 AI Agent 模型路由器 **`yetone/magpie`**（官网 `https://usemagpie.ai`），安装与下载请务必核对仓库名与官方域名。

!!! info "三强速选：Magpie vs CC Switch vs Tokedex"
    | 维度 | **Magpie（本篇）** | **[CC Switch](cc-switch.md)** | **[Tokedex](../self-hosted/tokedex.md)** |
    | :--- | :--- | :--- | :--- |
    | **核心定位** | 本地多 Agent 四协议统一路由器（GUI / TUI / Web / Daemon） | 桌面 GUI 配置切换与本地代理管家 | 团队自托管 Docker 网关与成本审计平台 |
    | **覆盖工具规模** | **101 款**内置 Agent + 任意 Base URL 客户端 | **19 款**（6 切换 + 13 共存） | **12 款**编程 Agent + 任意兼容客户端 |
    | **最擅长场景** | 跨协议模型路由、14 种智能路由策略、本地隐私脱敏、WSL/SSH 无头常驻、MCP 统一路由 | 图形化轻点切换直连、零常驻开销、Apps 多实例安装器 | 团队成员分权预算 Key、Docker 集中部署、会话级 Token 账单 |
    | **典型端口与回滚** | `127.0.0.1:3425`；支持 `magpie <agent> disconnect` 与 `magpie uninstall` 自动还原 | `127.0.0.1:15721`（仅本地路由时）；首写自动备份 + 内联回滚 | `127.0.0.1:4000`；停服后还原客户端环境变量或配置文件 |

---

## 1. 架构原理与五种运行形态 {#architecture-and-modes}

Magpie 的核心思路是**「上游接一次，下游全互通」**：你在 Magpie 中接入雨禾 AI（及其他自定义中转或官方 API），Magpie 在本机 `http://127.0.0.1:3425` 暴露统一网关并自动完成 OpenAI Chat Completions、OpenAI Responses、Anthropic Messages 与 Google Gemini 四类协议转换，随后按需将各个 Agent 接到本机网关，统一管理模型路由、缓存粘性、隐私脱敏与用量统计。

根据使用环境，Magpie 提供五种官方运行形态：

| 运行形态 | 启动命令 | 适用场景 |
| :--- | :--- | :--- |
| **桌面窗口（Desktop）** | `magpie` | macOS / Windows / Linux 日常主力，带图形界面与系统托盘 |
| **托盘与快捷面板** | `magpie tray` / `magpie panel` | 轻量后台驻留；可用 `magpie autostart on` 设置开机自启 |
| **终端 TUI** | `magpie tui [--gateway]` | SSH 远程开发或纯终端用户；无桌面环境时自动拉起网关（`--gateway` 隐藏 Agents 页） |
| **Web 控制台** | `magpie web [--addr host:port] [--lan] [--no-open] [--tls-cert <file> --tls-key <file>]` | WSL、远程 Linux 服务器、NAS 或局域网跨设备管理（支持 `MAGPIE_WEB_KEY` / `MAGPIE_WEB_URL`） |
| **后台守护进程 / 容器** | `magpie serve` 或 `magpie daemon install [--web] [--lan]` | `systemd --user`（Linux）/ `launchd`（macOS）常驻服务，或 Docker `ghcr.io/yetone/magpie` 长期运行 |

---

## 2. 安装与更新 Magpie {#installation}

Magpie 发行包托管在签章仓 [`yetone/magpie-releases`](https://github.com/yetone/magpie-releases)（含 GitHub Actions 构建证明与 macOS 公证）。按你的环境选择安装方式：

=== "macOS / Linux（官方一键脚本）"

    ```bash
    curl -fsSL https://usemagpie.ai/install.sh | sh
    ```

    常用安装参数（透传给 `sh -s --`）：

    - `--gui` / `--tui`：指定安装桌面 GUI 或轻量终端版；
    - `--proxy <url>` / `--mirror <url>`：在受限网络下指定代理或镜像；
    - 后续升级直接重跑脚本或使用内置升级命令。

=== "Windows"

    前往 [magpie-releases Releases](https://github.com/yetone/magpie-releases/releases) 下载对应架构的 Windows 安装包或压缩包（首次运行桌面版会自动为当前用户注册 `magpie://` 协议）。

    如已安装 Go 1.24+ 工具链，也可以在 PowerShell 中直接源码构建 CLI：

    ```powershell
    go install github.com/yetone/magpie@latest
    ```

=== "Nix / Go / Docker / Termux"

    ```bash
    # Nix
    nix profile install github:yetone/magpie-releases

    # Go 源码安装
    go install github.com/yetone/magpie@latest

    # Docker（服务器 / NAS 共享网关）
    docker pull ghcr.io/yetone/magpie:latest
    ```

    Android 终端用户也可在 Termux 中使用官方安装脚本运行无头 TUI/网关模式。

安装完成后，运行 `magpie --version` 确认命令可用。

!!! tip "仅用雨禾 API Key？首次启动前先设置登录态隔离"
    Magpie 默认会扫描本机已有 Agent 的订阅登录态（`accounts discovery` 默认开启）。如果你只打算使用 **雨禾 AI 标准 API Key**、不希望首次启动时扫描现有工具账号或读取系统钥匙串，请在**首次运行 `magpie` 之前**先设置以下环境变量，并在首次初始化后关闭自动发现（详见第 4.4 节）：

    === "macOS / Linux（Bash / zsh）"

        ```bash
        # 可写入 ~/.zshrc 或 ~/.bashrc（systemd/launchd 守护进程需同步写入对应服务环境）
        export MAGPIE_NO_ACCOUNTS=1
        export MAGPIE_NO_KEYCHAIN=1

        # 持久化关闭账号自动发现
        magpie accounts discovery off
        ```

    === "Windows（PowerShell 5.1 / 7+）"

        ```powershell
        # 当前会话生效；如需长期生效，请在系统「编辑账户的环境变量」中新增同名变量
        $env:MAGPIE_NO_ACCOUNTS = "1"
        $env:MAGPIE_NO_KEYCHAIN = "1"

        # 持久化关闭账号自动发现
        magpie accounts discovery off
        ```

---

## 3. 快速接入雨禾 AI 双线路（三种方式任选） {#yuhe-setup}

开始前请先登录 [雨禾 AI 控制台](https://www.yuhe.win/keys) 创建一个独立给 Magpie 使用的 API Key（便于随时审计与吊销），并在 [模型广场](https://www.yuhe.win/model-plaza) 核对常用模型 ID。

### 雨禾 AI 四协议端点填法对照 {#yuhe-protocol-endpoints}

| 线路类型 | OpenAI Chat (`chat` / `url`) | OpenAI Responses (`responses`) | Anthropic Messages (`anthropic`) | Google Gemini (`gemini`) |
| :--- | :--- | :--- | :--- | :--- |
| **国内直连主力** | `https://api.yuhe.win/v1` | `https://api.yuhe.win/v1` | `https://api.yuhe.win`（**不带 `/v1`**） | `https://api.yuhe.win/v1beta` |
| **海外 / 代理加速** | `https://cf.yuhe.win/v1` | `https://cf.yuhe.win/v1` | `https://cf.yuhe.win`（**不带 `/v1`**） | `https://cf.yuhe.win/v1beta` |

### 方式一：命令行不留历史添加（推荐，`key=-` 从标准输入读入） {#setup-cli}

使用 `key=-` 让 Magpie 从标准输入读取 API Key，避免密钥以明文残留在 `.bash_history`、`.zsh_history` 或 PowerShell 历史记录中：

<div class="yh-steps" markdown>

1. **添加雨禾国内直连主供应商（`yuhe`）**：

    === "macOS / Linux（Bash / zsh）"

        ```bash
        printf 'YUHE_API_KEY: ' >&2
        IFS= read -rs YUHE_API_KEY
        printf '\n' >&2

        printf '%s' "$YUHE_API_KEY" | magpie provider add yuhe \
          url=https://api.yuhe.win/v1 \
          responses=https://api.yuhe.win/v1 \
          anthropic=https://api.yuhe.win \
          gemini=https://api.yuhe.win/v1beta \
          key=-
        unset YUHE_API_KEY
        ```

    === "Windows（PowerShell 5.1 / 7+）"

        ```powershell
        $secKey = $null
        $bstr = [IntPtr]::Zero
        $plainKey = $null
        try {
          $secKey = Read-Host "YUHE_API_KEY" -AsSecureString
          $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secKey)
          $plainKey = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
          $plainKey | magpie provider add yuhe `
            url=https://api.yuhe.win/v1 `
            responses=https://api.yuhe.win/v1 `
            anthropic=https://api.yuhe.win `
            gemini=https://api.yuhe.win/v1beta `
            key=-
        } finally {
          if ($bstr -ne [IntPtr]::Zero) {
            [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
          }
          Remove-Variable secKey, bstr, plainKey -ErrorAction SilentlyContinue
        }
        ```

    !!! tip "中转站常用高级参数"
        - 需要让 Codex Responses 原样透传上游时，可追加 `codex=as-sent`；
        - 需要按汇率或渠道倍率精确折算用量页费用时，可配置 `key-rate=<倍率>` / `endpoint-rate=<倍率>` 或 `spend-cap=<预算>`；
        - 如需再接入海外加速线路作为热备，重复上述命令将名称改为 `yuhe-cf`、域名换为 `https://cf.yuhe.win`，再把 `yuhe` 与 `yuhe-cf` 放入同一个路由组即可自动容灾切换。

2. **将目标 Agent 接入 Magpie**：打开 `magpie` 桌面端（或 `magpie tui` / `magpie web`），进入 **Agents** 页面，选中你常用的工具（如 Claude Code、Codex、Gemini CLI、OpenCode、Grok Build 等），挑选 `yuhe/<模型名>` 或自定义路由组并点击应用即可自动接管。

3. **验证网关连通与首次调用**：按第 5 节最小验收命令确认 `127.0.0.1:3425` 正常返回 `200`，再新开终端会话测试 Agent 响应。

</div>

### 方式二：`magpie://import` 与网页安全导入链接（一键预填） {#setup-deeplink}

Magpie 0.1.8+ 原生支持 **Add to magpie** 一键导入链接。和需要必填 Key 的部分协议不同，Magpie 的导入链接**允许省略 `key` 参数**——当用户点击不含 `key` 的公开预填链接时，Magpie 会弹出清晰的导入预览对话框，展示全部端点地址、提供指向 [雨禾密钥页面](https://www.yuhe.win/keys) 的快捷入口，让用户在本地弹窗内粘贴自己的 Key 并点「添加」后才写入 `~/.config/magpie/providers.json`。

此外，官方提供 `https://usemagpie.ai/import#...` 网页跳转链接，把参数放在 `#` 片段（URL Fragment）之后——浏览器不会随初始 HTTP 请求把 `#` 后的内容发往服务端，也能在文档或聊天软件中直接点击。**但请注意安全边界**：目标页面的前端脚本仍可读取 `location.hash`，剪贴板与浏览器历史也可能留存链接，因此**公开教程与分享链接必须省略 `key` 参数**，仅在本地弹出确认框后再手动粘贴自己的 Key。

=== "雨禾国内直连（不含 Key 安全预填模板）"

    ```text
    https://usemagpie.ai/import#name=Yuhe%20AI&id=yuhe&chat=https%3A%2F%2Fapi.yuhe.win%2Fv1&responses=https%3A%2F%2Fapi.yuhe.win%2Fv1&anthropic=https%3A%2F%2Fapi.yuhe.win&gemini=https%3A%2F%2Fapi.yuhe.win%2Fv1beta&website=https%3A%2F%2Fwww.yuhe.win&keys=https%3A%2F%2Fwww.yuhe.win%2Fkeys
    ```

=== "雨禾海外加速（不含 Key 安全预填模板）"

    ```text
    https://usemagpie.ai/import#name=Yuhe%20AI%20CF&id=yuhe-cf&chat=https%3A%2F%2Fcf.yuhe.win%2Fv1&responses=https%3A%2F%2Fcf.yuhe.win%2Fv1&anthropic=https%3A%2F%2Fcf.yuhe.win&gemini=https%3A%2F%2Fcf.yuhe.win%2Fv1beta&website=https%3A%2F%2Fwww.yuhe.win&keys=https%3A%2F%2Fwww.yuhe.win%2Fkeys
    ```

=== "终端 CLI 导入（`magpie import`）"

    ```bash
    # 会先在终端展示待导入的全部端点与摘要并请求确认；确认无误后再写入
    magpie import 'magpie://import?name=Yuhe%20AI&id=yuhe&chat=https%3A%2F%2Fapi.yuhe.win%2Fv1&responses=https%3A%2F%2Fapi.yuhe.win%2Fv1&anthropic=https%3A%2F%2Fapi.yuhe.win&gemini=https%3A%2F%2Fapi.yuhe.win%2Fv1beta&website=https%3A%2F%2Fwww.yuhe.win&keys=https%3A%2F%2Fwww.yuhe.win%2Fkeys'
    ```

!!! note "官方实核导入参数与安全保障"
    - **协议参数**：`name`（显示名）、`id`（Agent 引用前缀，如 `yuhe/<model>`）、`chat`（带 `/v1`）、`responses`（带 `/v1`）、`anthropic`（根地址不带 `/v1`）、`gemini`（带 `/v1beta`）、`key`（可选，公开页面务必省略）、`models`（可选，不填自动读 `/v1/models`）、`website`、`keys`、`catalog`、`balance` / `balance_path`（未填时会自动识别 New API `/api/usage/token` 与 Sub2API `/v1/usage` 查余接口）；
    - **内置护栏**：只接受 `https`（本机/局域网除外）、导入前强制预览确认、目标 `id` 已存在时明确提示「替换」不会静默覆盖、余额查询地址强制与 Base URL 同域名校验。

### 方式三：从 CC Switch / 已有 Agent 一键导入 {#setup-import-existing}

如果你本机已经在 [CC Switch](cc-switch.md)、Claude Code 或 Codex 中配好了雨禾 AI，可以直接在 Magpie 桌面端的 **Providers → Import** 一键识别并导入已有供应商配置，免去重复填表。

---

## 4. 核心高阶能力：路由组、隐私脱敏、MCP 红线与权限隔离 {#advanced-features}

### 4.1 14 种路由组策略与会话粘性 {#routing-groups}

当你在 Magpie 中同时维护多条线路（例如 `yuhe` 国内直连 + `yuhe-cf` 海外加速，或多组不同模型渠道）时，可以创建 **路由组（Routing Group）**，支持 **14 种调度模式**：

- **常用主力模式**：`smart`（综合健康度、延迟与配额智能选路）、`order`（按优先级顺序故障转移，最适合主备双线路）、`fast`（优先低延迟）、`cheap`（优先低价）、`rotate`（轮询）、`weight`（按权重分流）；
- **配额与成本精细模式**：`usage`、`pace`、`free`、`drain`、`pace-drain`、`expiring`、`free-cheap`、`fit`。

路由组支持**会话粘性（Session Stickiness）**，确保同一场多轮编程对话持续命中同一上游节点，避免频繁切节点导致 Prompt Cache 反复失效与成本飙升；同时支持 **Intent Routing（意图路由）** 与兼容 New API 风格的 **JavaScript Gateway Middleware**（如 `param-override`、`model-map`、`word-guard`、`think-tags`）。

### 4.2 本地隐私脱敏（Local Privacy Masking） {#privacy-masking}

在 **Settings → Privacy** 中可按需开启本地隐私脱敏（**默认关闭**）：

- 支持规则正则 + 可选约 **1.6 GB 本地 CPU 脱敏模型**，全程仅驻留本机内存处理；
- 发往上游前自动将代码中的敏感凭据、内网地址或个人标识替换为占位符，收到流式响应及工具调用参数后再在本机**双向无感还原**；
- 内置 **fail-closed 保护**：若脱敏管线异常会直接返回 `503` 阻断请求，不会带着原文“裸奔”发出；同时支持配置 `Never mask` 放行白名单，防止误伤业务常量。

### 4.3 MCP Library 与本地防泄露红线 {#mcp-library-security}

Magpie 内置 **MCP Library**，可把一套 MCP Server 统一分发给多个 Agent，免去逐个工具维护 JSON：

```text
# 语法模板（将占位词替换为实际名称，勿带尖括号执行）
magpie library mcp help
magpie library mcp agents <server-name> <agent1> <agent2>
magpie library mcp off <server-name>
```

```bash
# 可执行示例：查看帮助、将 context7 分配给 claude-code 与 codex
magpie library mcp help
magpie library mcp agents context7 claude-code codex
```

!!! danger "安全红线：本机 MCP 必须加 `--local` 防止云同步泄露"
    凡是连接到 **`127.0.0.1` / `localhost`**、指向内网服务，或在请求头/环境变量中携带本机私有 Bearer Token 的 MCP 服务，添加时**务必加上 `--local` 标记**：

    ```text
    # 语法模板（本地/内网或含私有 Token 的 MCP 必加 --local）
    magpie library mcp add <name> ... --local
    ```

    不加 `--local` 的库项可能会随云同步备份上传至远端存储；加了 `--local` 后仅保存在本机设备，杜绝内网拓扑与本机凭据外泄。

### 4.4 纯 API Key 用户的订阅自动发现隔离与合规提醒 {#subscription-isolation}

Magpie 默认会扫描本机已安装的 Claude Code / Codex / Gemini CLI 等工具登录态（`accounts discovery` 默认为 `on`）。

!!! caution "合规与风控提示：订阅路由 vs 纯 API Key"
    通过本地网关桥接消费级 OAuth 订阅账号供其他 Agent 共享调用，可能违反部分上游厂商服务条款（ToS）并引发封号或限流风险。请**按你的实际使用目的选择对应方案（以下三类命令用途不同，切勿混跑）**：

    - **场景 A（推荐）：仅使用雨禾 AI 等标准 API Key，不需要订阅账号功能**
      在首次启动前配置 `MAGPIE_NO_ACCOUNTS=1` 与 `MAGPIE_NO_KEYCHAIN=1`（见第 2 节），并执行：
      ```bash
      magpie accounts discovery off
      ```
    - **场景 B：仅用 Magpie 切换官方登录态，请求直连官方不经 Magpie 网关**
      ```bash
      magpie accounts switch-only claude on
      magpie accounts switch-only codex on
      ```
    - **场景 C：希望 Magpie 管理的 Claude 账号存放在独立目录，与本机 Claude Code 原生登录态分离**
      ```bash
      magpie accounts apart claude on
      ```

### 4.5 远程共享与分权 `gateway-key` {#remote-gateway-keys}

在团队服务器或家庭局域网使用 `magpie web --lan` / `magpie daemon install --web --lan` 共享网关时，可用 `magpie gateway-key` 为不同设备、成员或 CI 流水线签发最小权限密钥：

```text
# 语法模板（先用 magpie gateway-key list 查到实际 KEY_ID，再替换占位符）
magpie gateway-key add <name> [--read-only]
magpie gateway-key models <key-id> 'yuhe/*'
magpie gateway-key limit <key-id> add day --cost 5
magpie gateway-key issue --ttl 1h --models yuhe/claude-sonnet-4-6
magpie gateway-key oidc add --key <key-id> --repo owner/repo --ttl 1h
```

```bash
# 可执行示例（注意 'yuhe/*' 加单引号防止 Shell 通配符展开）
magpie gateway-key add teammate-a
magpie gateway-key add monitor-ro --read-only
magpie gateway-key list
```

---

## 5. 最小可验证验收（首次配置必测） {#minimal-verification}

先确认本地网关 `http://127.0.0.1:3425` 正常响应（显式传入 `--noproxy '*'` 避免被系统代理误劫持）；如需同时校验雨禾源站 Key，通过 `curl -H @-` 从标准输入传递请求头（需 `curl >= 7.55.0`，不将 Key 暴露在命令行参数或命令历史中）：

=== "macOS / Linux（Bash / zsh）"

    ```bash
    # 第一步：检查 Magpie 本地网关 /v1/models 是否返回 200
    curl --noproxy '*' -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:3425/v1/models

    # 第二步（可选）：直连雨禾源站验证 Key 本身有效（通过 -H @- 传递请求头）
    printf 'YUHE_API_KEY: ' >&2
    IFS= read -rs YUHE_API_KEY
    printf '\n' >&2
    printf 'Authorization: Bearer %s\n' "$YUHE_API_KEY" | \
      curl -sS -o /dev/null -w '%{http_code}\n' -H @- "https://api.yuhe.win/v1/models"
    unset YUHE_API_KEY
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    # 第一步：检查 Magpie 本地网关 /v1/models 是否返回 200
    curl.exe --noproxy "*" -sS -o NUL -w "%{http_code}`n" http://127.0.0.1:3425/v1/models

    # 第二步（可选）：直连雨禾源站验证 Key 本身有效（通过 -H '@-' 传递请求头）
    $secKey = $null
    $bstr = [IntPtr]::Zero
    $plainKey = $null
    try {
      $secKey = Read-Host "YUHE_API_KEY" -AsSecureString
      $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secKey)
      $plainKey = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
      "Authorization: Bearer $plainKey" | curl.exe -sS -o NUL -w "%{http_code}`n" -H '@-' "https://api.yuhe.win/v1/models"
    } finally {
      if ($bstr -ne [IntPtr]::Zero) {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
      }
      Remove-Variable secKey, bstr, plainKey -ErrorAction SilentlyContinue
    }
    ```

本地网关返回 `200` 后，新开一个已接入的 Agent（如 Claude Code / Codex / OpenCode），发送一句 `请只回复 gateway-ok`，确认回复正常且 Magpie 用量页记录到对应上游请求。

---

## 6. 完整回滚、快照备份与配置还原卸载 {#rollback-and-uninstall}

很多开发者担心多 Agent 路由器把各工具配置改乱后难以恢复，Magpie 提供了四级开箱即用的配置还原与回滚工具链：

1. **单个 Agent 一键脱管并还原接入前配置**：
    ```text
    # 语法模板（将 <agent> 替换为 claude-code / codex / opencode 等实际名称）
    magpie <agent> disconnect
    magpie <agent> default
    ```
    ```bash
    # 可执行示例：将 Claude Code 移出 Magpie 接管并还原原配置
    magpie claude-code disconnect
    ```
2. **多套环境配置快照切换**：
    ```bash
    # 保存当前全部路由/Agent 配置为命名快照
    magpie save work-baseline

    # 试验新配置后随时一键切回快照
    magpie use work-baseline
    ```
3. **整机加密备份与跨设备恢复**：
    ```bash
    # 生成加密备份（另支持 WebDAV / S3 / GitHub / Azure / Google Drive 云同步）
    magpie backup
    ```
    ```text
    # 恢复指定备份文件
    magpie restore <backup-file>
    ```
4. **配置还原与彻底卸载（务必先备份，再从下方两种模式中二选一）**：

    !!! warning "卸载前请先执行 `magpie backup` 备份，并在下方两种模式中**仅选其一**"
        两种模式互斥：直接执行 `magpie uninstall` 会删除设置、供应商与用量数据；若以后还想重装复用，请改用「保留数据」选项卡。强烈推荐使用内置卸载命令，不要手工直接删除二进制文件，以便自动将所有已接入 Agent 还原回原配置。

    === "卸载程序但保留配置与用量（稳妥推荐）"

        ```bash
        # 自动先 disconnect 所有已接入 Agent 并还原原配置，保留 ~/.config/magpie 数据目录
        magpie uninstall --keep-data
        ```

    === "彻底卸载并清理全部本地数据"

        ```bash
        # 自动先 disconnect 所有已接入 Agent 并还原原配置，同时删除设置、供应商与用量数据
        magpie uninstall
        ```

    通过官方一键脚本安装的用户，也可使用 `curl -fsSL https://usemagpie.ai/install.sh | sh -s -- --uninstall`（追加 `--purge` 一并清理配置目录）。

---

## 7. 高频真实排障 FAQ {#troubleshooting}

??? question "1. 开启 Clash / Mihomo / 企业代理后，Agent 连 `127.0.0.1:3425` 报 502 或一直卡住？"
    这是最常见的回环坑：代理软件把本应直达本机的 `127.0.0.1:3425` 转发到了外部代理节点。请务必在终端环境与代理软件的「跳过代理 / Bypass」规则中同时排除本地回环地址：

    === "macOS / Linux（Bash / zsh）"

        ```bash
        export NO_PROXY="127.0.0.1,localhost,::1"
        export no_proxy="$NO_PROXY"
        ```

    === "Windows（PowerShell 5.1 / 7+）"

        ```powershell
        $env:NO_PROXY = "127.0.0.1,localhost,::1"
        ```

??? question "2. 长对话流式输出中途断连、偶发 `tls: bad record MAC` 或插件流挂起报 `499`？"
    - 优先排查本机网络代理或防火墙是否对长连接 TLS / HTTP/2 多路复用做了超时截断；
    - 在雨禾双线路场景下，把 `yuhe`（`api.yuhe.win`）和 `yuhe-cf`（`cf.yuhe.win`）放进 `order` 或 `smart` 路由组做健康探测与自动备线切换，并在网络受限环境验证直连与海外加速哪条更稳；
    - 遇到客户端提前断开（`499`）时，优先检查客户端自身的读取超时设置与 MCP 工具长耗时轮询。

??? question "3. 我只想用雨禾 API Key，如何关闭订阅自动发现并避免读取系统钥匙串？"
    请按第 2 节与第 4.4 节「场景 A」操作：在启动环境或守护进程配置中设置 `MAGPIE_NO_ACCOUNTS=1` 与 `MAGPIE_NO_KEYCHAIN=1`，并执行 `magpie accounts discovery off` 后重启 Magpie，使其工作在纯自定义 API Key 模式（无需叠跑 `switch-only` 或 `apart claude`）。

??? question "4. Windows 下在脚本或终端子进程里启动 `magpie serve`，窗口一关网关就跟着退出？"
    Windows 终端或部分自动化调度器在会话结束时会通过 Job Object 连带回收所有子进程。桌面日常请直接运行独立桌面版 `magpie` / `magpie tray`（并按需开启 `magpie autostart on`）；若在 WSL 内运行 Agent 并访问宿主机 Windows 上的 Magpie，且系统为 **Windows 11 22H2 及以上版本**与支持镜像网络的 WSL 版本，可在 `.wslconfig` 启用 `networkingMode=mirrored` 后执行 `wsl --shutdown` 重启子系统（旧版系统需改用宿主机网关 IP 并放行本机防火墙）。

??? question "5. 排查用量日志 `usage.jsonl` 时，为什么看到大量极短请求记录？"
    排障核对 `usage.jsonl` 时需要区分 `operation` 字段：

    - `operation=generate_content`：代表真正发往上游模型供应商（如雨禾 AI）的对话推理请求；
    - `operation=execute_tool`：代表本机 MCP 工具调用或状态轮询记录，不代表向上游模型发起了一轮计费推理。

    统计真实 API 消耗与定位上游报错时，请先按 `operation=generate_content` 过滤。

---

## 8. 官方资料与延伸阅读 {#references}

- [Magpie 官网与官方文档（`usemagpie.ai`）](https://usemagpie.ai/docs/start) · [Add to magpie 官方中文导入协议文档](https://usemagpie.ai/docs/zh/import)
- [Magpie 官方源码仓（`yetone/magpie`，MIT，不收 PR、反馈走 Discord）](https://github.com/yetone/magpie) · [签章发行仓（`yetone/magpie-releases`）](https://github.com/yetone/magpie-releases)
- **三强选型对比与互链**：[CC Switch 配置切换与多模型管理教程（v4）](cc-switch.md) · [Tokedex 自托管模型路由与 Token 成本网关](../self-hosted/tokedex.md)
- **配套工具与排错教程**：[Claude Code 教程](claude-code.md) · [Codex CLI 教程](codex-cli.md) · [Gemini CLI 教程](gemini-cli.md) · [Grok Build 教程](grok-build.md) · [OpenCode 教程](opencode.md) · [通用排错手册](../basics/troubleshooting.md) · [SSE 流式响应排查](../basics/sse-streaming-debug.md)
