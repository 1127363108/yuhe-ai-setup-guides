---
title: CC Switch 配置切换与多模型管理教程（v4）
description: 基于 CC Switch v4.0.56 官方文档的完整中文实战指南：19 款 AI 编程工具纳管、直连/本地路由/聚合三大模式、雨禾 AI 双线路接入、ccswitch:// 一键导入模板、Apps 多实例与安全回滚排错。
last_updated: 2026-12-16
applies_to: CC Switch v4.0.56
reading_time: 约 10 分钟
rollback_level: 低（首写自动备份 + 内联回滚）
---

# CC Switch 配置切换与多模型管理教程（v4）

**直接回答：** CC Switch（[`farion1231/cc-switch`](https://github.com/farion1231/cc-switch)，官网 [ccswitch.io](https://ccswitch.io)）是面向桌面开发者的原生图形化配置管理工具（Tauri 2），截至 `v4.0.56` 已覆盖 **19 款**主流 AI 编程工具（6 款切换式 + 13 款共存式）。它支持**直连**、**本地路由（`127.0.0.1:15721` 协议转换与故障转移）**和**聚合模式**三大连接形态，并内置首次改写自动备份、内联历史回滚、Apps 安装器、MCP/Skills/Prompts 统一管理与本地用量统计，非常适合把 [雨禾 AI](https://www.yuhe.win/keys) 的国内直连（`https://api.yuhe.win`）和海外加速（`https://cf.yuhe.win`）双线路一站式管起来。

!!! info "三强速选：CC Switch vs Magpie vs Tokedex"
    | 维度 | **CC Switch（本篇）** | **[Magpie](magpie.md)** | **[Tokedex](../self-hosted/tokedex.md)** |
    | :--- | :--- | :--- | :--- |
    | **核心定位** | 桌面 GUI 配置切换与本地代理管家 | 本地多 Agent 统一模型路由器（桌面 / TUI / Web / Daemon） | 团队自托管 Docker 网关与 Token 成本管理 |
    | **覆盖工具规模** | **19 款**（6 切换 + 13 共存） | **101 款** + 任意 Base URL 客户端 | **12 款**编程 Agent + 任意兼容客户端 |
    | **最擅长场景** | 图形化点选切线路、管 MCP/Skills/Prompts、Apps 多实例管理 | 多协议四向互通、14 种智能路由策略、本地隐私脱敏、服务器/WSL 常驻 | 团队分权预算 Key、会话级 Token 审计、自定义兼容上游 |
    | **是否必须常驻** | 直连模式无需常驻；本地路由 / 聚合需开启托管 | 接入网关需运行 `magpie` 桌面或 `daemon` | 需运行 Docker Compose / 网关服务 |

---

## 1. 支持的 19 款工具与三大连接模式 {#supported-tools-and-modes}

对比早期版本，CC Switch v4 已将纳管生态扩展至 **19 款工具**，并按底层配置结构分为两类：

| 纳管类型 | 支持工具列表 | 配置机制与能力差异 |
| :--- | :--- | :--- |
| **切换式（6 款）** | Claude Code\*、Claude Desktop\*、Codex\*、Gemini CLI、Grok Build、Antigravity\* | 同一时刻激活一个供应商；全部支持**直连**与**本地路由**；带 `*` 的 4 款同时支持**聚合模式** |
| **共存式（13 款）** | OpenCode、OpenClaw、Hermes Agent、Pi、MiniMax Code、Kimi Code、DeepSeek Harness、Oh My Pi、GitHub Copilot CLI、WorkBuddy、CodeBuddy CLI、ZCode、Qoder CLI | 可同时在目标配置文件中写入多个供应商并在工具内自由选模；其中 GitHub Copilot CLI 额外支持在 CC Switch 内直接打开终端 |

### 三大连接模式怎么选 {#three-connection-modes}

| 模式 | 工作原理 | 适合什么场景 | 关键注意边界 |
| :--- | :--- | :--- | :--- |
| **直连（默认推荐）** | 直接把所选供应商的 Base URL、API Key、模型写入目标工具的真实配置文件，请求直达雨禾 AI | 90% 日常使用场景；不经过本机代理，延迟最低、关掉 CC Switch 依然正常用 | 仅修改关键连接字段，**自动保留**你原有的插件、Hook、MCP 与注释 |
| **本地路由（Local Proxy）** | 目标工具指向本机监听地址（默认 `http://127.0.0.1:15721`，Key 占位 `PROXY_MANAGED`），由 CC Switch 转发上游 | 需要**跨协议用模型**（如 Claude Code 用 GPT、Codex 用 Claude）或开启**多线路自动故障转移**（如主线路 `api.yuhe.win` 异常自动切 `cf.yuhe.win`） | 退出 CC Switch 时会自动把客户端写回直连，**唯一例外是 Claude Desktop**（会保留路由配置，需保持 CC Switch 开启或手动切回直连） |
| **聚合模式（Aggregation）** | 将多家供应商的模型合并到同一个模型列表，由本地路由按所选模型名自动分流 | 在 Claude Code、Claude Desktop、Codex、Antigravity 内无缝按任务切不同厂商模型 | **四项硬限制**：① **不做自动故障转移**；② Claude Code 需 `>= 2.1.243`；③ 不支持官方订阅账号；④ Antigravity 仅汇总同协议供应商，且会话中途跨模型切换会失去首轮 Prompt Cache 命中 |

!!! warning "老用户升级必看：旧版「通用配置片段」已被官方移除"
    如果你读过旧版教程并习惯使用「通用配置片段」把自定义设置塞回配置文件，**CC Switch v4 已彻底移除该功能**。现在无论是切换供应商还是开启/退出本地路由，CC Switch 都会**只精准替换地址、Key、模型与协议等连接字段**，原样保留你手工配置的所有插件、Hook、MCP 与配置文件注释；首次接管前还会自动把原始配置备份到 `~/.cc-switch/backups/live-first-write/`。

---

## 2. 安装与更新 CC Switch {#installation}

CC Switch 提供全平台原生安装包，按你的操作系统选择对应选项卡（全页同名选项卡会自动联动，例如下文的 Shell 命令框）：

=== "macOS"

    从 v4 起，macOS 安装包已通过 **Apple 签名与公证**，不再出现“应用已损坏”拦阻。推荐优先使用 Homebrew Cask 安装与升级：

    ```bash
    brew install --cask cc-switch
    ```

    后续升级：

    ```bash
    brew upgrade --cask cc-switch
    ```

    也可前往 [GitHub Releases](https://github.com/farion1231/cc-switch/releases) 手动下载 Apple Silicon / Intel 对应 `.dmg` 拖入「应用程序」。

=== "Windows"

    前往 [GitHub Releases](https://github.com/farion1231/cc-switch/releases) 按架构下载（支持 `x64` 与 `arm64`）：

    - **安装版（推荐）**：`CC-Switch-v4.x.x-Windows-x64.msi`（自动注册 `ccswitch://` 深度链接协议）；
    - **便携版**：`CC-Switch-v4.x.x-Windows-Portable.zip`（解压即用，适合 U 盘或受控目录）。

=== "Linux"

    Linux 桌面版要求 **`glibc 2.35+`** 与 **`WebKitGTK 4.1`**（Ubuntu 22.04+ / Debian 12+ / Fedora / Arch 均满足；RHEL / Rocky / Alma 8–9 暂不支持）：

    - **Arch Linux（AUR）**：

    ```bash
    paru -S cc-switch-bin
    ```

    - **Debian / Ubuntu / Fedora / 通用**：从 [GitHub Releases](https://github.com/farion1231/cc-switch/releases) 下载 `.deb`、`.rpm` 或 `.AppImage`。

=== "无头服务器 / 纯 SSH 终端"

    桌面版 CC Switch 依赖图形界面。如果你在远程 Linux 服务器、容器或纯 SSH 环境工作，可使用社区维护的命令行版本 [`SaladDay/cc-switch-cli`](https://github.com/SaladDay/cc-switch-cli)：

    ```bash
    # macOS / Linux Homebrew（无需额外 tap）
    brew install cc-switch-cli

    # 或 Linux 一键脚本（安装至 ~/.local/bin）
    curl -fsSL https://github.com/SaladDay/cc-switch-cli/releases/latest/download/install.sh | bash
    ```

    Windows PowerShell 安装 CLI 版：

    ```powershell
    irm https://raw.githubusercontent.com/SaladDay/cc-switch-cli/main/install.ps1 | iex
    ```

---

## 3. 快速接入雨禾 AI 双线路（直连 + 路由） {#yuhe-quick-setup}

开始前请先在 [雨禾 AI 控制台](https://www.yuhe.win/keys) 创建专属 API Key，并在 [模型广场](https://www.yuhe.win/model-plaza) 核对准备使用的模型 ID 与协议类型。

### 雨禾 AI 双线路端点对照 {#yuhe-endpoints}

| 线路类型 | Claude Code / Claude Desktop（Anthropic 原生） | Codex / OpenCode / OpenAI 兼容工具 | Gemini CLI（Gemini 原生） |
| :--- | :--- | :--- | :--- |
| **国内直连主力** | `https://api.yuhe.win`（不加 `/v1`） | `https://api.yuhe.win/v1` | `https://api.yuhe.win`（按工具默认拼 `/v1beta`） |
| **海外 / 代理加速** | `https://cf.yuhe.win`（不加 `/v1`） | `https://cf.yuhe.win/v1` | `https://cf.yuhe.win` |

<div class="yh-steps" markdown>

1. **打开 CC Switch 并选择目标应用**：在左侧应用栏选中要配置的工具（如 **Claude Code**、**Codex**、**Gemini CLI** 或 **OpenCode**）。如果是首次使用，CC Switch 会自动识别现有配置并在改写前完成首写快照备份。

2. **新建雨禾 AI 供应商配置**：点击右上角 **「添加供应商」**，选择 **「自定义配置」**，按上方对照表填入雨禾地址与你的 API Key：
    - **Claude Code**：请求地址填 `https://api.yuhe.win`（国内直连）或 `https://cf.yuhe.win`（海外加速）；使用原版 Claude 模型时默认模型留空即可，若要跨接其他模型则填写对应的 `sonnetModel` / `opusModel` / `haikuModel`；
    - **Codex**：请求地址填 `https://api.yuhe.win/v1`，协议选择 `openai_responses`（Codex 默认 Responses 协议）；
    - **表单小贴士（v4.0.56）**：填写上下文长度与输出上限支持 `128k`、`1.5M` 等简写；点击保存时若有未填校验项，按钮不再置灰，而是自动标红跳转定位，也支持在特殊网关场景点 **Save Anyway** 强制保存。

3. **（可选）新建第二条雨禾备线并开启故障转移**：按同样步骤再建一条 `雨禾 AI · 海外加速`（Claude Code / Anthropic 原生填 `https://cf.yuhe.win`，Codex / OpenAI 兼容填 `https://cf.yuhe.win/v1`）。若想在网络抖动时自动切线，进入该应用顶部开启 **本地路由**，在故障转移队列中把「国内直连」设为优先、「海外加速」设为备选。

4. **点击「启用」并新开终端验收**：点击供应商卡片上的 **启用**，新开一个终端窗口运行对应 CLI，发送最小测试指令验证连通性（见第 6 节验收脚本）。

</div>

---

## 4. `ccswitch://` 深度链接一键导入模板 {#deeplink-import}

CC Switch v4.0.10+ 支持 `ccswitch://v1/import` 深度链接协议，点击链接即可唤起本地 CC Switch 并弹出**导入预览确认框**（用户核对地址、Key 与脚本正文并点击「导入」后才会写入，不会静默覆盖）。

!!! warning "安全红线：URL 编码不等于加密，公开页面切勿放真实 API Key"
    CC Switch 的供应商深度链接协议要求 **`endpoint` 与非空 `apiKey` 同时存在**，缺任一项都会被客户端拒绝导入。请注意：**URL 编码不是加密**，将真实 API Key 拼进深链接可能残留于剪贴板历史、浏览器历史或系统协议处理日志中。因此：
    - **个人日常配置（最稳妥）**：优先直接在本地 CC Switch 图形界面中手动填写真实 Key；
    - **个人 / 团队临时导入**：如确需使用深链接，请将下方模板中的 `sk-your-yuhe-api-key` 替换为你在 [雨禾控制台](https://www.yuhe.win/keys) 生成的专属 Key（用完及时清理剪贴板），或使用官方纯本地生成器 [ccswitch.io/deplink.html](https://ccswitch.io/deplink.html)；
    - **站长 / 内部平台集成**：应在**用户登录后的控制台后端**动态按当前用户拼装链接，切勿将共享密钥写进公开文档或 Git 仓库。

### 雨禾 AI 标准导入模板（实核 `v1` 协议字段） {#deeplink-templates}

=== "Claude Code（雨禾国内直连）"

    ```text
    ccswitch://v1/import?resource=provider&app=claude&name=Yuhe%20AI&homepage=https%3A%2F%2Fwww.yuhe.win&endpoint=https%3A%2F%2Fapi.yuhe.win&apiFormat=anthropic&apiKey=sk-your-yuhe-api-key
    ```

=== "Codex（雨禾国内直连 · Responses）"

    ```text
    ccswitch://v1/import?resource=provider&app=codex&name=Yuhe%20AI&homepage=https%3A%2F%2Fwww.yuhe.win&endpoint=https%3A%2F%2Fapi.yuhe.win%2Fv1&apiFormat=openai_responses&apiKey=sk-your-yuhe-api-key
    ```

=== "带双线路备选地址（逗号分隔 `endpoint`）"

    ```text
    ccswitch://v1/import?resource=provider&app=claude&name=Yuhe%20AI%20Dual&homepage=https%3A%2F%2Fwww.yuhe.win&endpoint=https%3A%2F%2Fapi.yuhe.win%2Chttps%3A%2F%2Fcf.yuhe.win&apiFormat=anthropic&apiKey=sk-your-yuhe-api-key
    ```

### 常用实核参数速查 {#deeplink-params}

| 参数名（区分大小写） | 必填 | 官方实核说明 |
| :--- | :---: | :--- |
| `resource` | 是 | 固定 `provider`（另支持 `mcp` / `prompt` / `skill`） |
| `app` | 是 | 支持 `claude`、`claude-desktop`、`codex`、`gemini`、`agy`、`copilot`、`grokbuild`、`opencode`、`openclaw`、`hermes`、`pi`、`mcode`、`kimi`、`dsh`、`omp`、`workbuddy`、`zcode`（CodeBuddy、Qoder 暂不支持） |
| `name` | 是 | 供应商展示名称 |
| `endpoint` | 须提供 | API 端点地址，支持逗号分隔多个备选 URL（也可放在 `config` 中） |
| `apiKey` | 须提供 | 非空 API 密钥（须配合 `URLSearchParams` 编码） |
| `apiFormat` | 否 | `anthropic` / `openai_chat` / `openai_responses` / `gemini_native`；若与目标应用原生格式不同，需开启本地路由 |
| `model` / `haikuModel` / `sonnetModel` / `opusModel` / `fableModel` | 否 | 默认模型与 Claude 分档模型（`fableModel` 自 v4.0.52 起支持）；使用原版 Claude 模型可全留空，Pi / MiniMax Code / Kimi Code / DeepSeek Harness / Oh My Pi / Copilot CLI / WorkBuddy / ZCode 须填 `model` |
| `usageScript` / `usageEnabled` | 否 | Base64 后再 URL 编码的余额查询脚本（仅允许请求与 `endpoint` 同源的 HTTPS 接口；v4.0.10 起带 `usageScript` 默认启用，脚本源码会在确认框全文展示） |

---

## 5. v4 新增核心能力全景 {#v4-new-features}

1. **全新「应用（Apps）」管理页（v4.0.56 重构）**：支持按操作系统选择官方安装方式（`curl` / Homebrew / `npm` / `pnpm` / Yarn / Bun / PowerShell / WinGet），自动发现并追踪同一工具的**多实例路径**（例如系统自带与自定义目录并存），支持原地升级与一键卸载，并新增 Claude Desktop、WorkBuddy、ZCode 入口。
2. **授权中心（Auth Center · Beta）**：支持登录 GitHub Copilot、ChatGPT、xAI（Grok）、Kimi Code 订阅账号当作供应商（含 Kimi Code 多账号与原生 OAuth 节点保护、隐藏与排序）。
    !!! caution "账号合规与风控提示"
        将个人消费级订阅账号（OAuth / Session Token）跨工具桥接使用，可能触发各上游厂商服务条款（ToS）风控或封号风险。**日常高频编码与团队生产环境，强烈建议优先使用雨禾 AI 等标准 API Key 路径**，计费透明、便于按项目隔离与随时吊销轮换，减少账号级风控风险。
3. **项目（Project）切换器与结构化会话阅读页**：可按代码仓库快速切换活跃项目上下文；内置结构化会话阅读器查看历史对话记录。
4. **不开本地路由也能统计用量**：v4 支持直接读取各工具本地日志汇总 Token 与费用，并在系统托盘展示订阅额度与重置倒计时，不再强依赖常驻本地代理。
5. **MCP / Skills / Prompts 统一治理**：新增 MCP 与 Skills 的 **opt-in 独立开关**（勾选后再接管同步，不再强制改动未启用应用的配置）；Skills 同步升级为**原子 staging 替换**，避免同步中断导致技能目录被清空。

---

## 6. 最小可验证验收（首次配置必测） {#minimal-verification}

配置完雨禾线路后，建议先用最小只读请求核对你的雨禾 Key 与所选线路是否通畅（通过标准输入 `-H @-` 传递请求头，需 `curl >= 7.55.0`，不将 Key 写入命令历史、环境变量或进程命令行参数），再启动目标 CLI 验收：

=== "macOS / Linux（Bash / zsh）"

    ```bash
    YUHE_BASE="https://api.yuhe.win"
    printf 'YUHE_API_KEY: ' >&2
    IFS= read -rs YUHE_API_KEY
    printf '\n' >&2

    # 验证国内直连线路与 Key 鉴权（期望输出 200）
    printf 'Authorization: Bearer %s\n' "$YUHE_API_KEY" | \
      curl -sS -o /dev/null -w '%{http_code}\n' -H @- "$YUHE_BASE/v1/models"
    unset YUHE_API_KEY
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    $yuheBase = "https://api.yuhe.win"
    $secKey = $null
    $bstr = [IntPtr]::Zero
    $plainKey = $null
    try {
      $secKey = Read-Host "YUHE_API_KEY" -AsSecureString
      $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secKey)
      $plainKey = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
      # 验证国内直连线路与 Key 鉴权（期望输出 200）
      "Authorization: Bearer $plainKey" | curl.exe -sS -o NUL -w "%{http_code}`n" -H '@-' "$yuheBase/v1/models"
    } finally {
      if ($bstr -ne [IntPtr]::Zero) {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
      }
      Remove-Variable secKey, bstr, plainKey -ErrorAction SilentlyContinue
    }
    ```

拿到 `200` 后，新开终端执行对应工具（例如 Claude Code 输入 `/status` 检查当前 Base URL，或发送 `请只回复 ok`），若开启了本地路由则确认 CC Switch 代理状态页出现对应请求记录。

---

## 7. 数据目录、云同步边界与安全回滚 {#data-dir-and-rollback}

CC Switch 的所有配置、快照与日志统一存放在用户主目录的 **`~/.cc-switch/`**（Windows 为 `%USERPROFILE%\.cc-switch\`）：

| 路径 | 作用说明 | 是否建议云同步 |
| :--- | :--- | :---: |
| `cc-switch.db` | 主配置数据库（供应商、MCP、Prompts、Skills、设置与历史备份索引） | 支持（建议走内置加密/WebDAV 同步，勿明文传公开仓库） |
| `backups/live-first-write/` | 首次接管各工具前的**原始配置文件完整备份** | 本地留存 |
| `live-state.json` | 本机当前运行态与代理接管状态 | **否（设备本地，官方永不同步）** |
| `codex-login-stash.json` / `*_oauth_auth.json` | 本机 OAuth 与登录态缓存 | **否（设备本地，严禁外传）** |
| `logs/cc-switch.log` / `logs/crash.log` | 运行与崩溃日志（排障提交 Issue 用，上传前需检查脱敏） | **否** |

### 两级安全回滚方法 {#rollback}

1. **单次误改即时回滚（UI 内联历史回滚）**：在 CC Switch 应用设置或备份管理中，选中对应应用的自动快照点一键恢复（v4 支持内联历史版本比对与回滚）。
2. **彻底退出接管并还原接管前配置**：
    - 先在 CC Switch 中关闭所有应用的 **本地路由 / 聚合模式**（让工具自动写回直连，Claude Desktop 须手动切回直连）；
    - 如需恢复安装 CC Switch 之前的原版文件，直接从 `~/.cc-switch/backups/live-first-write/` 拷回对应工具配置目录（如 `~/.claude/settings.json`、`~/.codex/config.toml`）；
    - 最后正常卸载 CC Switch，确认无残留即可。

---

## 8. 高频真实排障 FAQ {#troubleshooting}

??? question "1. Codex 开启聚合模式或切供应商后，提示原供应商不存在或配置未生效？"
    Codex CLI 会在后台常驻共享守护进程（`app-server`），修改配置后旧进程可能仍缓存旧的 `config.toml`。彻底关闭所有 Codex 窗口后，在终端执行守护进程重启：

    ```bash
    codex app-server daemon restart
    ```

    若仍异常，检查当前终端是否被系统环境变量（如旧的 `OPENAI_BASE_URL` / `OPENAI_API_KEY`）覆盖。

??? question "2. 在 CLI 里用 `/model` 切了模型，为什么 CC Switch 卡片上的模型没跟着变？"
    这是预期行为。CLI 内部 `/model` 仅影响当前交互会话，不会反向写回 CC Switch 数据库里的供应商定义；如需长期生效，请在 CC Switch 供应商编辑页修改默认模型后重新启用。

??? question "3. 点「检测连通」绿了，为什么实际发对话还是报 401 或 404？"
    CC Switch 的「检测连通」仅检查目标域名和端口网络是否可达，**不验证你的 API Key 是否有效、余额是否充足或模型 ID 是否在雨禾模型广场开放**。请按第 6 节跑一次带 Key 的 `curl` 请求，或直接对照 [通用排错手册](../basics/troubleshooting.md) 与 [模型 ID 404 排查](../basics/openai-model-id-404.md)。

??? question "4. Windows + WSL2 下开启本地路由连不上 `127.0.0.1:15721`？"
    WSL2 默认 NAT 网络模式下，Linux 子系统内的 `127.0.0.1` 指向子系统自身而非宿主机 Windows。若系统为 **Windows 11 22H2 及以上版本**且 WSL 版本支持镜像网络，可在 Windows 用户目录 `.wslconfig` 中启用：

    ```ini
    [wsl2]
    networkingMode=mirrored
    ```

    保存后在 PowerShell 执行 `wsl --shutdown` 重启子系统即可互通；配置路径也可通过 `\\wsl.localhost\<发行版名>\...` 直接在 Windows 侧 CC Switch 指定（旧版 Windows 10 或不支持镜像网络的环境需改用宿主机网关 IP 并放行本机防火墙）。

??? question "5. 退出 CC Switch 后 Claude Desktop 无法发起对话？"
    在所有切换式应用中，只有 **Claude Desktop** 在退出 CC Switch 时会保留本地路由配置（其余工具会自动还原为直连）。日常若不想常驻 CC Switch，请将 Claude Desktop 切回 **直连模式** 后再退出。

??? question "6. Linux（Wayland / Nvidia）打开 CC Switch 白屏、黑屏或闪退？"
    这是 WebKitGTK 4.1 在部分 Wayland 合成器或显卡驱动下的已知渲染问题。可尝试通过环境变量切换渲染后端或关闭 GPU 加速启动：

    ```bash
    # 方案 A：切换 X11 后端
    CC_SWITCH_GDK_BACKEND=x11 cc-switch

    # 方案 B：禁用 WebKit GPU 合成
    CC_SWITCH_DISABLE_GPU=1 cc-switch
    ```

??? question "7. 开启系统代理（Clash / Mihomo）后，本地路由报 502 或一直转圈？"
    代理软件接管了发往本机 `127.0.0.1:15721` 的流量导致回环。请在终端环境变量与代理软件「绕过列表」中同时加入 `127.0.0.1,localhost,::1`（`NO_PROXY=127.0.0.1,localhost,::1`）。

---

## 9. 官方资料与延伸阅读 {#references}

- [CC Switch 官方 GitHub 仓库（`farion1231/cc-switch`）](https://github.com/farion1231/cc-switch) · [官网（ccswitch.io）](https://ccswitch.io)
- [CC Switch 深度链接在线生成器（`ccswitch.io/deplink.html`）](https://ccswitch.io/deplink.html) · [官方深度链接参数文档](https://github.com/farion1231/cc-switch/blob/main/docs/user-manual/zh/5-faq/5.3-deeplink.md)
- [CC Switch 社区 CLI 版（`SaladDay/cc-switch-cli`）](https://github.com/SaladDay/cc-switch-cli)
- **三强选型对比与互链**：[Magpie 多 Agent 模型路由器配置与回滚教程](magpie.md) · [Tokedex 自托管模型路由与成本网关](../self-hosted/tokedex.md)
- **配套工具教程**：[Claude Code 教程](claude-code.md) · [Codex CLI 教程](codex-cli.md) · [Gemini CLI 教程](gemini-cli.md) · [Grok Build 教程](grok-build.md) · [客户端配置备份](client-config-backup.md) · [通用排错手册](../basics/troubleshooting.md)
