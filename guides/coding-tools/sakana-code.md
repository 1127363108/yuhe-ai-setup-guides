---
title: Sakana Code 中文教程：安装、Fugu Max v2 / Namazu、三档权限与计费边界
description: 基于 Sakana AI 2026-12-15 官方发布文档与源码仓库，详解 Sakana Code（sakana CLI 与 macOS 桌面端）的安装、sakana login 认证、Fugu Max v2 与 Namazu 模型选择、三档权限模式与 Linux bubblewrap 沙箱、无头自动化及 API 计费与数据隐私边界。
last_verified: 2026-12-15
last_updated: 2026-12-15
---

# Sakana Code 中文教程：开源编程代理、Fugu Max v2 与权限边界

[← 返回教程目录](../教程总目录.md)

> 📝 **说明**：Sakana Code 由 Sakana AI 开源（Apache 2.0），软件本身免费，默认对接 Sakana API Platform（`https://api.sakana.ai/v1`）按模型用量付费。若你正在对照多款终端编程代理或准备测试 OpenAI / Anthropic 兼容中转接口，可前往 [雨禾 AI 控制台](https://www.yuhe.win/keys) 获取测试 Key（国内直连 `https://api.yuhe.win/v1` / 海外加速 `https://cf.yuhe.win/v1`）；下文也会明确标出 `SAKANA_BASE_URL` 覆盖与官方原生能力的边界。

**直接回答：Sakana Code（命令行工具 `sakana`，核心库 `sakanacode-core`）是 Sakana AI 于 2026 年 12 月 15 日以 Apache 2.0 协议开源的 Rust 编程与知识工作代理，默认搭配多模型编排旗舰 Fugu Max v2（定价 `$1.00/$4.50/$0.10` 每百万输入/输出/缓存输入 Token），也支持日语与商务专长模型 Sakana Namazu。** 目前官方提供 **macOS 桌面应用 + macOS / Linux CLI**（原生 Windows 尚未发布，可通过 WSL2 使用 Linux CLI），内置 `read-only`、`workspace-write`（默认）与 `full-access` 三档权限及 WebAssembly 中间件扩展机制。

## 1. Sakana Code 定位、平台支持与核心特性 {#overview}

Sakana Code 是 Sakana AI 内部日常用于写代码、写研究报告与数据分析的同款代理框架（Harness），本次开源覆盖了核心引擎、CLI 与插件接口，强调「模型与 Harness 共进化」：

- **围绕 Fugu 编排模型深度调优**：系统提示词模板、工具呈现与输出处理均针对多模型编排做了适配，支持随时通过中间件自定义或重写提示词模板，也支持用 **WebAssembly** 编写自定义中间件跑在 Harness 内。
- **不仅限于源码**：除 Git 代码库外，可直接处理文档、数据集与电子表格生成带引用的分析报告，桌面端支持按单文件粒度选取 Google Drive 文件（无需授权整个网盘）。
- **桌面端与 CLI 共享底座**：macOS 桌面端与 `sakana` CLI 共享同一 Rust 内核、会话存储（`~/.sakana/sessions/`）、Skills 目录与钥匙串凭据，随时可跨端续跑会话。

### 当前平台支持状态（2026-12-15 实测核验） {#platform-support}

| 形态 | 支持平台 | 架构 / 备注 |
|---|---|---|
| **桌面应用（GUI）** | macOS | Apple Silicon / Intel 通用版（`Sakana Code.app`） |
| **命令行工具（`sakana` CLI）** | macOS / Linux | `x86_64` / `aarch64`；Linux 建议同步安装 `bubblewrap` |
| **Windows** | 暂未推出原生版 | 官方已说明原生支持就绪后另行通知；Windows 用户可先在 **WSL2（Ubuntu 等 Linux 发行版）** 中安装并运行 Linux CLI |

## 2. 安装与环境体检 {#installation}

### macOS / Linux（含 Windows WSL2）安装 CLI {#install-cli}

官方安装脚本依赖 `curl`、`tar`、`gzip`、`mktemp` 以及 `sha256sum`（或 `shasum`），默认把 `sakana` 安装到 `~/.local/bin` 并写入 Shell `PATH`：

=== "macOS / Linux / WSL2（Bash / zsh）"

    ```bash
    # 1) 官方预编译脚本安装（默认推荐）
    curl -fsSL https://dl.code.sakana.ai/cli/install.sh | sh

    # 2) 或通过 Rust crates.io 从源码编译安装
    # cargo install sakanacode

    # 3) 验证版本与本机沙箱/配置环境
    sakana --version
    sakana doctor
    ```

=== "Windows（在 PowerShell 中经 WSL2 调起）"

    ```powershell
    # 原生 Windows 版尚未发布，先在 WSL2 发行版中安装并体检
    wsl bash -lc "curl -fsSL https://dl.code.sakana.ai/cli/install.sh | sh && ~/.local/bin/sakana doctor"
    ```

> 💡 **提示**：如果不想让安装器修改你的 Shell 启动脚本，或需要在企业受控环境中关闭 CLI 后台自动更新，可提前导出环境变量 `SAKANA_NO_MODIFY_PATH=1` 与 `SAKANA_DISABLE_AUTOUPDATE=1`。

### macOS 桌面应用安装 {#install-macos-app}

从 [Sakana Code 官网](https://sakana.ai/code/) 或 [GitHub Releases](https://github.com/SakanaAI/SakanaCode/releases) 下载 macOS 安装包（如 `Sakana Code.app.tar.gz` 或通用包 `sakanacode-macos-universal.zip`），解压后将 `Sakana Code.app` 拖入 `/Applications` 启动。签名版 macOS 应用会把凭据保存在系统 Keychain（`sakanacode`）中并与 `sakana` CLI 自动共享。

## 3. 登录认证与首次会话验证 {#auth-quickstart}

Sakana Code 提供三种官方认证方式：

=== "交互式浏览器登录（默认）"

    ```bash
    sakana login
    # 强制浏览器流：sakana login --browser
    ```

=== "无头 / SSH 主机手动粘贴 Key"

    ```bash
    sakana login --manual
    ```

=== "环境变量免登录（适合 CI / 临时会话）"

    ```bash
    printf 'SAKANA_API_KEY: ' >&2
    IFS= read -rs SAKANA_API_KEY
    printf '\n' >&2
    export SAKANA_API_KEY

    # 体检通过后启动交互式 TUI
    sakana doctor
    sakana
    ```

> 📝 **说明**：在 Linux 与非签名源码编译版上，通过 `sakana login` 保存的凭据会写入 `~/.sakana/credentials.json`（权限 `0600`）。如需登出并清除本地存储凭据，执行 `sakana logout`。切勿把任何 API Key 写入 `config.toml`。

### 常用会话启动、恢复与无头模式 {#sessions-headless}

```bash
# 在当前目录或指定仓库启动交互式 TUI
sakana
sakana -C /path/to/repo

# 恢复或分叉历史会话（保留原会话不破坏）
sakana resume --last
sakana resume --last --fork

# 无头单次执行（适合脚本与 CI；只读模式审阅当前目录）
sakana exec "总结当前仓库的模块划分与测试入口" --permission-mode read-only --deny-network

# 输出结构化 JSONL 事件流或仅将最终答复落盘
sakana -p "列出所有待修复的 TODO" --permission-mode read-only --json
sakana exec "起草最近 5 次提交的变更说明" --permission-mode read-only -o RELEASE_NOTES.md
```

交互式 TUI 高频快捷键与斜杠命令：

- `Shift+Tab`：在空闲时快速切换 `workspace-write` 与 `read-only`（如当前在 `full-access` 则退回 `workspace-write`）；
- `Ctrl+O`：打开工具调用检视面板，查看完整命令与输出；
- `/status`（查看当前模型、effort、权限模式与网络状态）、`/model`、`/effort [high|xhigh]`、`/usage`、`/compact`、`/fork`、`/rename`。

## 4. 三档权限模式与 OS 沙箱边界 {#permissions-sandbox}

Sakana Code 以当前本机用户身份在打开的项目目录内运行，通过 `--permission-mode` 控制文件与 Shell 边界：

| 权限模式 | 文件写入范围 | Shell 沙箱与敏感路径保护 | 出网默认状态 |
|---|---|---|---|
| **`read-only`** | 禁止任何磁盘写入 | 只读检查工作区 | **默认允许出网**（需加 `--deny-network` 禁网） |
| **`workspace-write`（默认）** | 仅限当前工作区与临时目录 | 沙箱限制 Shell；文件工具保护 `.git/hooks`、`.git/config`、`.cargo/config.toml`、`.sakana` | **默认允许出网**（需加 `--deny-network` 禁网） |
| **`full-access`（`--yolo`）** | 无限制 | **完全关闭 OS 沙箱**，对整机文件、Shell 与网络无限制 | 完全放开 |

> ⚠️ **警告｜Linux 必须关注 `bubblewrap` 降级与无头信任风险**：
> 1. macOS 使用 `/usr/bin/sandbox-exec` 实施沙箱；Linux 6.2+ 强制启用 Landlock 与 seccomp，但**必须由用户自行安装 `bubblewrap`（`/usr/bin/bwrap`）**才能阻止 Shell 命令修改 `.git/hooks`、`.git/config`、`.cargo/config.toml`、`.sakana` 等敏感路径。缺少 `bwrap` 时会降级并在启动时警告，请务必先跑 `sakana doctor` 核查。
> 2. `--deny-network` 只阻断沙箱内 Shell 命令的外联，**不会**阻断 Sakana Code 自身连接模型 API。
> 3. 无头模式（`sakana exec` / `-p`）会自动加载仓库内的 `AGENTS.md` 等指令而**不弹出信任确认**；审阅不可信第三方代码时，请务必放在一次性容器或无敏感凭据的隔离环境中，并叠加 `--permission-mode read-only --deny-network`。

## 5. 模型选择、API 计费与数据隐私边界 {#models-billing-privacy}

### 内置主力模型与定价 {#models-pricing}

Sakana Code 应用与 CLI 均为免费开源软件，**费用完全按 Sakana API Platform 的模型 Token 用量从量计费**：

| 模型 | 定位与特点 | 推理档位 | 官方定价（2026-12-15 核验） |
|---|---|---|---|
| **Sakana Fugu Max v2（默认）** | 多模型编排旗舰，端到端把子任务调度给最合适的专业模型；支持响应中途故障自适应重路由 | `high` / `xhigh` | **`$1.00` / 1M 输入 · `$4.50` / 1M 输出 · `$0.10` / 1M 缓存输入** |
| **Sakana Namazu** | 日语与复杂商务场景专用推理模型，集成网页搜索能力 | 按官方平台配置 | 以 [Sakana API Platform 实时价格页](https://console.sakana.ai/pricing) 为准 |

> 💡 **提示｜上线启动额度（限时）**：官方公告显示，2026-12-15 至 2027-01-31 23:59 JST 期间，前 5,000 个通过 Sakana Code 登录 Sakana API Platform 且符合资格的新老账户可获赠一次性 **`$10` 启动额度**（自发放起 1 个月有效，领完提前截止，以官方条款为准）。

### 自定义 Base URL 边界 {#custom-base-url}

Sakana Code 暴露了 `SAKANA_BASE_URL`（默认 `https://api.sakana.ai/v1`）与 `SAKANA_MODEL` 环境变量，可用于接入企业内部代理或测试兼容端点。但需注意：**Sakana Code 的默认系统提示词、工具封装与服务端 `web_search`（可用 `--no-web-search` 关闭）是围绕 Sakana API 与 Fugu 编排深度调优的**；若切向第三方 OpenAI 兼容网关（例如雨禾 `https://api.yuhe.win/v1`），应先以 `--no-web-search --permission-mode read-only` 跑通最小只读问答，确认流式与工具调用语义完全兼容后再投入常规编辑。

### 数据训练 Opt-Out 与敏感信息红线 {#privacy-compliance}

> 🚨 **注意｜默认训练条款与禁传数据**：
> 1. 根据 Sakana API Platform 默认条款，**发送给 API 的输入、文件内容、工具输出与模型回复默认可能被用于训练和改进模型，且可能由人工审阅**；如用于企业或私有项目，务必先在账号中关闭训练授权：**Settings → General → Data training → Open console settings**。
> 2. 因 Fugu 编排机制，请求可能根据任务路由至其他模型供应商并受其保留政策约束。
> 3. 官方明确规定（Terms of Use Article 5.1）：**当前严禁向 Sakana Code 提供个人身份、健康医疗或财务敏感信息**（包括代码仓库内的样本数据、粘贴文本、附件以及从 Google Workspace 导入的内容）。

## 6. `config.toml` 配置体系、Skills 与扩展 {#configuration-skills}

Sakana Code 配置按优先级从高到低生效：**CLI 参数 > 环境变量 > 配置文件 > 内置默认值**。全局配置与项目配置职责分离，互不覆盖彼此域：

### 全局配置（`~/.sakana/config.toml`） {#global-config}

```toml
[runtime.client]
# 默认开启/关闭服务端 web_search（也可用 --no-web-search 单次关闭）
web_search = true

[runtime.context]
# 显式指定自动压缩上下文的 Token 阈值（省略时按模型窗口自动推导）
auto_compact_tokens = 272000

[runtime.tool_activation.modules]
"@std/fs" = true
"@std/shell" = true
"@std/continue" = false

[runtime.component_parameters.components."@std/output-limit"]
max_bytes = 40000
```

### 项目配置（`<workspace>/.sakana/config.toml`，可提交 Git） {#project-config}

```toml
[runtime.middleware_activation]
enabled = true

[runtime.middleware_activation.modules]
"@std/agents-md-loader" = true
"@std/read-before-write" = true
"@std/output-limit" = false
```

### 兼容 Agent Skills 与 `AGENTS.md` {#skills-integration}

Sakana Code 原生读取项目根目录的 `AGENTS.md`，并兼容开放 Agent Skills 目录规范（同名 Skill 按以下顺序覆盖，详见 [Agent Skills 编写与安全教程](../basics/agent-skills.md)）：

1. `<project>/.agents/skills/<name>/SKILL.md`（最高优先级）
2. `<project>/.sakana/skills/<name>/SKILL.md`
3. `~/.agents/skills/<name>/SKILL.md`
4. `~/.sakana/skills/<name>/SKILL.md`

如需替换自定义 Agent 循环引擎，可通过 `--engine <path/to/manifest.toml>` 加载 WebAssembly 引擎插件。

## 7. 常见问题与排错 {#troubleshooting}

| 现象 | 常见原因 | 处理方式 |
|---|---|---|
| Linux 启动提示沙箱保护降级警告 | 未安装 `bubblewrap`（`/usr/bin/bwrap`），回退到纯 Landlock + seccomp | 通过系统包管理器安装 `bubblewrap`（如 `sudo apt install bubblewrap`）后重跑 `sakana doctor` |
| SSH 远端执行 `sakana login` 无法打开浏览器 | 无桌面图形环境 | 改用 `sakana login --manual` 粘贴 API Key，或导出 `SAKANA_API_KEY` |
| `read-only` 模式下命令仍然发起了外部请求 | Sakana Code 默认在 `read-only` 与 `workspace-write` 下允许沙箱 Shell 联网 | 显式附加 `--deny-network`（如需连模型端搜索一并关闭，再加 `--no-web-search`） |
| 切换 `SAKANA_BASE_URL` 后工具或搜索报错 | 目标兼容网关未实现 Sakana 专属服务端 `web_search` 或特定字段 | 附加 `--no-web-search`，并在配置中关闭 `[runtime.client] web_search = false` 后先做只读冒烟测试 |
| Windows 用户执行 `curl \| sh` 报错 | 官方尚未提供原生 Windows 二进制 | 在 WSL2（Linux 发行版）中安装运行，勿在原生 PowerShell 中直接执行 `.sh` 安装脚本 |

## 8. 验收清单 {#checklist}

- [ ] `sakana --version` 与 `sakana doctor` 均通过（Linux 环境已确认 `bubblewrap` 生效）；
- [ ] 已核对数据隐私设置：私有代码仓使用前已在控制台完成 Data Training Opt-Out，且未传入个人/健康/财务数据；
- [ ] 默认使用 `workspace-write` 或 `read-only` 权限，审阅不可信仓库时已加 `--deny-network`；
- [ ] 已跑通一次无头只读请求（`sakana exec ... --permission-mode read-only`），确认计费与输出符合预期；
- [ ] 未将任何 API Key 写入 `~/.sakana/config.toml` 或 `.sakana/config.toml`。

## 9. 官方来源 {#official-sources}

- [Sakana Code 官网与桌面端下载](https://sakana.ai/code/)
- [Sakana AI 官方发布博客：Sakana Code and Fugu Max v2（2026-12-15）](https://sakana.ai/sakana-code-release/)
- [Sakana Code GitHub 开源仓库（Apache 2.0）](https://github.com/SakanaAI/SakanaCode)
- [Sakana Code 官方用户手册（USER_GUIDE.md）](https://github.com/SakanaAI/SakanaCode/blob/main/docs/USER_GUIDE.md)
- [Sakana API Platform 实时价格与条款](https://console.sakana.ai/pricing)
