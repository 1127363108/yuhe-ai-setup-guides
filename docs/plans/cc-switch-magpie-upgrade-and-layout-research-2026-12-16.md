# CC Switch 升级、Magpie 新建教程及文档站排版布局升级提案

> 调研与核验日期：2026-12-16（资料覆盖至 2026-12-17 官方最新发行版）
>
> 目标仓库：`yuhe-ai-setup-guides`（线上站 `https://www.yuhe.win/guides/`，当前 154 篇正式文档）
>
> 当前状态：**调研与方案提案阶段（只读未改动任何正式教程、配置、主题或测试代码）**，待站长拍板后进入编写与落地。

---

## 执行摘要（结论先行）

本次调研围绕三个目标展开：**盘点 CC Switch 与 Magpie 最新一手官方资料**、**拟定两篇教程的更新/新建大纲**、**为雨禾文档站给出可落地的排版与布局升级方案**。核心结论如下：

1. **旧版 `guides/coding-tools/cc-switch.md` 已严重过时，建议整篇重构升级**：现行文档停留在 `2026-07-14`，仅列了 7 款工具，且大篇幅讲解的「通用配置片段」功能**已在官方新版中正式移除**；官网最新 `v4.0.56`（`2026-12-15`）已扩容至 **19 款工具**（明确区分切换式与共存式），新增**聚合模式、新版「应用」多实例管理、授权中心（Beta）、项目切换器、无路由本地用量统计、会话阅读页、首次改写自动备份与内联历史回滚**，且 macOS 已通过 Apple 签名公证支持 Homebrew 安装。此外，旧文缺少本站统一规范的 Frontmatter 更新徽章、GEO「直接回答」段落、英文锚点以及规范化的 `https://www.yuhe.win/keys` 链接。
2. **Magpie 应作为重点新教程独立上线，并第一时间做好「同名项目排雷」**：本次目标对象是开源 AI Agent 模型路由器 **`yetone/magpie`**（官网 `https://usemagpie.ai`，发行仓 `yetone/magpie-releases`，最新 `v0.1.6643`），**绝非** Windows 窗口缩放工具 `Blinue/Magpie`。它已支持 **101 款 Agent**、**5 种运行形态**（桌面/托盘/TUI/Web/守护进程）、**四协议互通本地网关**（`127.0.0.1:3425`）、**14 种路由组模式**、**纯内存本地隐私脱敏**与**完整回滚/卸载链**，与 CC Switch、Tokedex 形成互补三强。
3. **文档站布局升级强烈推荐「方案 A（零换框架高收益增强）」**：经审计，本站基于 `mkdocs-material`，且 `tests/test_yuhe_guides_integrity.py` 强制约束**零外部 `<script>`/`<iframe>`、零 `fetch`/`XHR`/`sendBeacon` 遥测、零原始 GFM Alert**。在不换框架、100% 保持现有部署与测试全绿的前提下，仅通过开启 MkDocs Material 原生未启用特性（全页 OS 联动选项卡、面包屑、代码气泡注释、离线 Mermaid）+ 轻量 CSS/构建钩子升级（元信息胶囊条、「直接回答」高亮卡、垂直步骤条、静态 `/guides/llms.txt` 与零外呼「复制 Markdown 给 AI」），即可获得接近 Anthropic/Cloudflare/Stripe 标杆站的阅读质感。

---

## 第一部分：CC Switch 与 Magpie 最新一手资料与高频痛点实核

### 1.1 CC Switch 最新实核（`v4.0.56` · `2026-12-15`）

- **官方源码与官网**：`https://github.com/farion1231/cc-switch` · 官网 `https://ccswitch.io` · 协议 MIT · 技术栈 Tauri 2 + Rust + React 18 + TypeScript + SQLite。
- **支持工具扩容（7 款 → 19 款）并明确分成两大机制**：
  - **切换式（6 款，同一时间激活 1 个供应商，支持本地路由；带 `*` 同时支持聚合模式）**：`Claude Code*`、`Claude Desktop*`、`Codex*`、`Gemini CLI`、`Grok Build`、`Antigravity*`。
  - **共存式（13 款，多供应商同时写入工具配置，在工具内自由选模型）**：`OpenCode`、`OpenClaw`、`Hermes`、`Pi`、`MiniMax Code`、`Kimi Code`、`DeepSeek Harness`、`Oh My Pi`、`GitHub Copilot CLI`（BYOK 共存，官方登录卡用于按该卡启动终端）、`WorkBuddy`、`CodeBuddy CLI`、`ZCode`、`Qoder CLI`。
- **v4.0.x 核心架构与功能演进（旧文完全缺失或已失效）**：
  1. **三大连接模式清晰分层**：
     - **直连模式**：只替换配置文件里的**关键字段**（请求地址、Key、模型、接口协议，Codex 含推理档位、Gemini CLI 含认证方式），原有插件、Hook、权限、MCP、自定义环境变量与注释全部保留。因此旧版第 13 节的**「通用配置片段」已被官方正式移除**。
     - **本地路由模式**：请求发往本机默认 `http://127.0.0.1:15721`（工具配置写入占位密钥 `PROXY_MANAGED`），支持 Anthropic Messages / OpenAI Chat Completions / OpenAI Responses / Gemini Native 四协议互转（如 Claude Code 用 GPT、Codex/Grok Build 用 Claude）、故障转移队列、熔断器、健康监控与请求整流器（修正 Thinking 签名、不支持图片自动降级）。退出 CC Switch 时会自动写回直连配置（**唯独 Claude Desktop 例外**，它只在启动时读配置，退出时保留路由配置，使用期间须保持 CC Switch 运行）。
     - **聚合模式（Aggregation）**：将多家供应商的模型汇聚到 `Claude Code` / `Claude Desktop` / `Codex` / `Antigravity` 的同一个模型列表中，选哪个模型就发给哪家，无需切回 CC Switch。限制边界：聚合不做故障转移；Claude Code 需 `>=2.1.243`；暂不支持 Claude 官方订阅；Antigravity 仅收同协议供应商；同一会话切模型会重建提示词缓存，首轮费用略高。
  2. **全新「应用（Apps）」管理页（v4.0.56 重构）**：支持按操作系统选择官方安装方式（curl / Homebrew / npm / pnpm / Yarn / Bun / PowerShell / WinGet）、多实例追踪与指定、诊断重复安装、原生升级/卸载，并新增 Claude Desktop / WorkBuddy / ZCode 入口；Windows 下支持管理 WSL 发行版内的工具。
  3. **授权中心（Auth Center，Beta）**：支持登录多个 GitHub Copilot、ChatGPT、xAI（Grok）及 Kimi Code 订阅账号当作供应商使用（除 Codex 的 OpenAI Official 外须经本地路由）。需醒目提示：**在官方客户端外复用订阅可能违反厂商服务条款，请自行评估风险**。
  4. **项目（Project）切换器**：将 Claude Code / Codex 当前的供应商、MCP、Skills 与提示词打包保存为项目，一键整套切换（默认隐藏，在「设置 → 通用」开启）。
  5. **无路由用量统计与托盘额度**：不开本地路由也能自动扫描各工具本地会话记录，统计 Token、缓存命中率、输出速度、费用趋势与全年热力图；供应商卡片与系统托盘直接显示官方订阅与 Coding Plan 剩余额度及重置倒计时。
  6. **会话阅读页与工作区编辑器**：结构化解析正文、思考过程、工具调用与失败标红步骤，支持导出 Markdown 与复制恢复命令；另支持 OpenClaw 工作区与 Hermes 记忆编辑。
  7. **备份、安全与 v4.0.56 稳定性改进**：首次改写任意工具配置前自动备份原件至 `~/.cc-switch/backups/live-first-write/`；支持 UI 内联历史回滚与 Skills 原子 staging 替换；保存按钮改为标红跳转并支持 Save Anyway；上下文/输出上限支持 `128k`/`1.5M` 简写；修复编辑 Grok Build `config.toml` / OpenCode / Gemini CLI 配置误删相邻字段及本地代理占位符回环死锁问题。
  8. **安装与生态更新**：
     - **macOS**：已通过 Apple 签名与公证，官方推荐 `brew install --cask cc-switch`（或官方 `.dmg`）；
     - **Windows**：提供 x64 / arm64 `.msi` 与 Portable `.zip`（便携版仍会在用户目录落盘数据库与配置）；
     - **Linux**：要求 `glibc 2.35+` 与 `WebKitGTK 4.1`（提供 `.deb`/`.rpm`/`.AppImage`，Arch 可 `paru -S cc-switch-bin`，RHEL/Rocky/Alma 8–9 暂不支持）；
     - **无桌面 / SSH 服务器**：桌面版需图形界面，官方推荐社区维护的 `CC Switch CLI`（`SaladDay/cc-switch-cli`，`brew install cc-switch-cli`，共用 `~/.cc-switch` 目录，注意数据库版本可能略滞后桌面版）；
     - **Deep Link（`ccswitch://`）**：支持链接一键导入供应商、MCP、提示词与技能仓库（提供官方生成器 `https://ccswitch.io/deplink.html`）。
- **最新完整数据目录（`~/.cc-switch/`，Windows 为 `%USERPROFILE%\.cc-switch\`）**：
  - `cc-switch.db`（SQLite 主库）、`settings.json`（设备级设置，不参与云同步）、`backups/`（默认每 24h 备 1 次留 10 份）、`backups/live-first-write/`（首次改写前原配置，留本机）、`live-state.json`（当前直连/路由/聚合状态，留本机）、`codex-login-stash.json`（暂存的 Codex 官方登录，留本机）、`skills/` 与 `skill-backups/`、`copilot_auth.json` / `codex_oauth_auth.json` / `xai_oauth_auth.json`（OAuth 凭据）、`logs/cc-switch.log` 与 `crash.log`。
- **高频真实排障点（官方 FAQ + Issues 实核）**：
  1. **Codex 聚合模式下 `/model` 看不到聚合模型**：所有终端 `codex` 共用后台守护进程，单关终端无效，必须点击 CC Switch 顶部提示「重启 Codex 守护进程」（桌面版需 `⌘Q` 彻底退出重开，编辑器插件需重开窗口）。
  2. **在工具内 `/model` 切模型后，切走再切回又还原**：模型归属供应商关键字段，CC Switch 不再将工具内临时变更反向存回原供应商，长期换模型需在 CC Switch 内编辑供应商。
  3. **「检测连通」通过但实际对话报 401/404**：检测连通仅测地址可达，不发真实模型请求，不校验 Key、模型 ID 与上游格式。
  4. **Windows 管理 WSL 工具遇本地路由不通**：需在「设置 → 应用配置」填 `\\wsl.localhost\<发行版>\home\<用户>\.claude`；WSL2 默认 NAT 模式下 WSL 内 `127.0.0.1` 连不到 Windows 宿主路由，必须开启 WSL `mirrored` 网络模式。
  5. **Linux Wayland/NVIDIA 点击失效或 WebKitGTK 2.54.4+ 白屏崩溃**：前者用 `CC_SWITCH_GDK_BACKEND=wayland`（tiling 合成器反向设 `x11`），后者用 `CC_SWITCH_DISABLE_GPU=1` 切软件渲染。
  6. **无法删除唯一活动供应商**：最小侵入设计保护，须先切到其他供应商（或切回官方供应商）后再删；聚合模式默认供应商亦须先更换默认项。

---

### 1.2 Magpie 最新实核（`v0.1.6643` · `2026-12-17`）

- **项目身份与同名排雷**：
  - **正确项目**：AI Agent 模型路由器与本地统一网关 **`yetone/magpie`**（MIT 开源，不收 PR，反馈走 Discord），发行与签章仓 `https://github.com/yetone/magpie-releases`（含 GitHub Actions Build Attestation 校验 `gh attestation verify` 与 macOS 公证），官网 `https://usemagpie.ai`，文档 `https://usemagpie.ai/docs/start`。
  - **常见混淆提醒**：GitHub 上另有知名 Windows 游戏窗口缩放软件 `Blinue/Magpie`，与本文介绍的 AI 网关毫无关系，检索和下载时务必认准 `usemagpie.ai` 与 `yetone/magpie-releases`。
- **规模与核心定位**：
  - 官方实核已原生适配 **101 款 AI 工具与 Agent**（覆盖 Claude Code、Claude Desktop、Codex、Gemini CLI、Antigravity CLI、OpenCode、Cursor CLI、Zed、VS Code Chat、Copilot CLI、Grok Build CLI、Kimi Code、DeepSeek Harness、Cline、Qoder、Hermes Agent、OpenClaw、Cherry Studio、AionUi 等）；任何支持自定义 Base URL 的客户端也可直接连本地网关 `http://127.0.0.1:3425`（四协议互通翻译：OpenAI Chat `/v1`、OpenAI Responses、Anthropic Messages、Gemini，包含流式、工具调用与思考链）。
- **安装与校验**：
  - 一键脚本：`curl -fsSL https://usemagpie.ai/install.sh | sh`（支持 `--gui`/`--tui`/`--proxy`/`--mirror`；卸载走 `sh -s -- --uninstall`，连同配置清除需显式加 `--purge`）；
  - 其他官方方式：Nix（`nix profile install github:yetone/magpie-releases`）、Go（`go install github.com/yetone/magpie@latest`）、Docker（`ghcr.io/yetone/magpie`）、Termux；支持 macOS / Windows / Linux 全平台与自更新。
- **五种运行形态（按使用环境自由切换）**：
  1. **桌面应用（`magpie`）**：完整主窗口 + 系统托盘图标 + 内置本地网关，适合日常个人主力机；
  2. **轻驻留托盘（`magpie tray` / `magpie panel`）**：仅驻留状态栏与快捷面板，配合 `magpie autostart on` 开机自启；
  3. **终端 TUI（`magpie tui [--gateway]`）**：纯终端交互界面，无桌面进程时自动托管网关，`--gateway` 切为纯网关视图；
  4. **浏览器 Web UI（`magpie web [--addr host:port] [--lan] [--no-open] [--gateway] [--tls-cert/--tls-key]`）**：适配 WSL、SSH 远端服务器与无桌面环境，支持 `MAGPIE_WEB_KEY`（持久化 400 天登录态）与反代 `MAGPIE_WEB_URL`；
  5. **纯后台守护进程（`magpie serve` / `magpie daemon [install|start|stop|restart|status]`）**：原生集成 Linux `systemd --user` 与 macOS `launchd`，支持局域网共享（`magpie lan on`）、自签/自定义 HTTPS、客户端双向证书认证（`magpie mtls`）、细粒度分权网关密钥（`magpie gateway-key`：按模型/账号/预算/并发/会话/只读/TTL/GitHub Actions OIDC 短期签发）与 Docker `HEALTHCHECK`（`magpie healthcheck`）。
- **自定义中转站（雨禾 AI）与多供应商接入能力**：
  - **安全添加命令**：`magpie provider add <name> url=... anthropic=... responses=... gemini=... key=-`（用 `key=-` 从标准输入读 Key，不留终端历史）；
  - **高阶中转站适配参数**：
    - `codex=as-sent`（原样透传 Codex Responses，减少转换损毁）；
    - `compaction=native|magpie`（控制上下文压缩由上游或 Magpie 处理）；
    - `key-rate` / `endpoint-rate`（中转站充值折扣或分组倍率折算真实成本）；
    - `spend-cap` / `budget`（单 Key 消费上限保护）；
    - `addresses=`（备用线路自动切换，例如同时配雨禾国内直连 `https://api.yuhe.win` 与海外加速 `https://cf.yuhe.win` 互为热备！）；
    - `resolve.<host>=<IP>`（自定义连接目标 IP 同时保持 TLS SNI 与 Host 头）；
    - `balance=` + `balance.path=`（直接对接 New API 等中转站余额接口实时展示剩余额度）；
    - **零门槛迁移**：支持直接从 CC Switch、Claude Code、Codex、Alma 一键 Import，或用 `magpie import <magpie://import?...>` 链接导入。
- **14 种路由组模式 + 中间件**：
  - 支持将多供应商/多订阅模型打包成虚拟模型 `group/<id>`，提供 **`smart`、`order`、`rotate`、`usage`、`pace`、`weight`、`free`、`fast`、`cheap`、`drain`、`pace-drain`、`expiring`、`free-cheap`、`fit`** 共 14 种策略，配合会话粘性（`stays=auto|session|turn|off`）保提示词缓存命中率；还支持 Intent Routing 与 JavaScript Gateway Middleware（如参数覆写、模型名映射、敏感词拦截、思考标签处理等）。
- **本地隐私脱敏（Privacy Masking，默认关闭）**：
  - 开启路径：`Settings → Privacy`；采用「确定性规则（API Key、私钥、Token、邮箱、校验和银行卡/证件号）+ 可选 1.6GB 本地 CPU 识别模型」双引擎；
  - 核心工程特性：请求离机前替换为稳定占位符（如 `{{API_KEY_k3v9x2mq}}`），响应流式文本与工具调用参数双向还原；映射仅驻留内存不落盘；保持同一值占位符一致以不破坏提示词缓存与思考签名；脱敏引擎故障时 **fail-closed 直接返回 503** 绝不裸发；可在 **Insights → Masking** 审计前后对照，针对需排错的原值可加入 **Never mask** 白名单。
- **完整回滚、快照、备份与卸载链路**：
  - 单 Agent 立即脱钩还原：`magpie <agent> disconnect`（移出 Magpie 并恢复接入前原配置）与 `magpie <agent> default`；
  - 全局场景快照：`magpie save <name>` / `magpie use <name>` 一键切换整套 Agent 模型方案；
  - 加密整机备份与跨端同步：`magpie backup` / `magpie restore`（口令密封加密，可选 `--no-keys`/`--no-library`/`--sign-ins`/`--agent-settings`），原生支持 WebDAV、S3/R2/MinIO、加密 GitHub 仓、Azure Blob、Google Drive 五种同步后端；
  - 安全卸载：`magpie uninstall`（先自动断开全部 Agent 还原原配置再清理服务与程序，`--keep-data` 保留配置与用量数据）。
- **MCP Library 与防泄露红线**：
  - 支持用 `magpie library` 统一向所有 Agent 下发共享指令、MCP 服务器与 Skills（并内置 `mcp router` 与 `skill router` 减少上下文膨胀）；
  - **关键安全红线**：凡指向本机 `127.0.0.1` / `localhost` 或携带本机私有 Bearer Token 的 MCP 服务，添加时**必须加 `--local`**（或事后执行 `magpie library mcp local <name> on`），防止该条本机敏感配置随 WebDAV/S3/GitHub 云同步外泄到其他机器；多机仅启动命令不同时可用 `magpie library mcp here <name> ...` 做本机覆写。
- **高频真实排障点**：
  1. **系统代理（Clash / Mihomo / 企业代理）劫持 `127.0.0.1:3425` 导致 `502` 或请求卡死**：必须在系统与终端环境变量显式排除回环地址 `NO_PROXY=127.0.0.1,localhost,::1`（以及 `no_proxy` 小写变量）。
  2. **长流式断连、`tls: bad record MAC`、HTTP/2 多路复用异常与插件流挂起 `499`**：需排查代理链路的 TLS/HTTP2 复用或中转超时，利用 `magpie log -f` 与 `magpie status` 定位是上游断流还是客户端提前取消。
  3. **订阅自动发现与系统钥匙串弹窗/隔离**：Magpie 默认自动读取已登录 Agent 的订阅凭据与系统钥匙串（macOS Keychain / Linux Secret Service / Windows 凭据管理器）；若希望纯用 API Key 或避免触碰系统钥匙串，应关闭自动发现（`magpie accounts discovery off` 或单次 `MAGPIE_NO_ACCOUNTS=1`），或设 `MAGPIE_NO_KEYCHAIN=1`；不希望 Magpie 代理官方订阅流量时可启用 `magpie accounts switch-only <codex|claude>`（仅切号不走网关）或 `magpie accounts apart claude on`（隔离 Claude 账号目录）。
  4. **Windows 常驻拉起与 WSL 跨端接线**：Windows 终端或子进程中直接起 `magpie serve` 容易在宿主退出时被 Job Object 连带回收，应使用 `magpie` 桌面托盘/开机自启或独立脱离进程启动；WSL 内 Agent 访问宿主 Magpie 需留意 NAT 与镜像网络（mirrored）或开启 `magpie lan on` 配合 `gateway-key` 认证。
  5. **用量核对误区**：排查 `usage.jsonl` 或消费账单时，需区分 `operation=generate_content`（真实发往上游模型的计费调用）与 `operation=execute_tool`（MCP/工具本地轮询），避免误判重复扣费。

---

### 1.3 三强选型对照：CC Switch vs Magpie vs Tokedex

在教程中引入清晰的三方定位对比，能帮助读者 10 秒内判断该装哪一个，并打通本站站内互链：

| 对比维度 | CC Switch（`v4.0.56`） | Magpie（`v0.1.6643`） | Tokedex（`v0.1.4`） |
|---|---|---|---|
| **一句话定位** | **轻量桌面配置管理器**，兼顾本地路由与聚合 | **全能型个人模型路由器 + 多协议本地网关** | **团队/自托管预算审计网关**（Docker 服务） |
| **原生适配工具** | 19 款（6 款切换式 + 13 款共存式） | **101 款** + 任意自定义 Base URL 客户端 | 12 款主流编程 Agent + 任意兼容客户端 |
| **运行方式** | 桌面 GUI（Tauri 2）；无桌面需社区 CLI | **5 形态全覆盖**（GUI / 托盘 / TUI / Web / Daemon + Docker） | Docker Compose（首选）或 Node.js 源码服务 |
| **直连不常驻能力** | **极强**（直连模式改完即走，关软件不影响 CLI） | 中（接入后默认经 `127.0.0.1:3425` 网关，需后台运行；订阅可选 `switch-only`） | 弱（纯中心化网关，必须常驻运行） |
| **多号池与路由策略** | 本地路由支持故障转移队列；聚合按模型直达 | **极强**（14 种路由模式 + 会话粘性 + 自动切号 + JS 中间件） | 侧重按人/按机分权预算 Key + 模型准入 Qualification |
| **隐私与安全特色** | 仅改关键字段 + 首次改写自动备份 + UI 内联回滚 | **纯内存本地隐私脱敏** + 加密备份 + mTLS/OIDC + MCP `--local` | `AA_OPERATOR_KEY_*` 隔离 + SSRF 防护 + 预算熔断 |
| **最适合谁** | 主力只用 Claude Code / Codex / Gemini CLI，希望**不开后台常驻、直连最稳**的个人开发者 | 同时用多款 Agent + 多家中转站/订阅，需要**统一模型池、自动容灾、隐私脱敏或 SSH/WSL 无头使用**的重度用户 | 需要给**多台机器或多人团队分权发 Key、设月度美元上限、看精细审计报表**的个人/小团队 |

---

## 第二部分：两篇教程的完整更新 / 新建大纲与逐项修正清单

### 2.1 旧文 `guides/coding-tools/cc-switch.md` 逐项修正清单（共 12 处必改）

对照当前文件 `guides/coding-tools/cc-switch.md`（361 行，最后核验 `2026-07-14`）与本站 `2026-12-15` 新标杆（如 `tokedex.md`、`grok-build.md`）以及 CC Switch `v4.0.56` 官方实核，逐项列出必须修正的问题：

| # | 旧文位置 | 当前问题（已过期或不合规） | 修正动作 |
|---|---|---|---|
| 1 | 文件顶部 | 缺失 YAML Frontmatter（无 `title`/`description`/`last_verified`/`last_updated`），导致页面不渲染右对齐 `yh-doc-updated` 徽章 | 补齐标准 Frontmatter，`last_verified` 与 `last_updated` 设为发布当天 |
| 2 | 开头正文 | 缺少 `**直接回答：...**` 段落，无法触发 `mkdocs_geo_hook.py` 的 `data-direct-answer="true"` GEO 标记 | 篇顶补写高信息密度「直接回答」段落 |
| 3 | 全文标题 | 全部 20 个二级标题无显式英文锚点 `{#...}`，构建后回退为 `id="_1"` 等不稳定数字锚点 | 为全部 `##`/`###` 标题补齐语义化英文锚点 `{#...}` |
| 4 | 第 11 行 | 雨禾控制台链接写成 `https://yuhe.win/keys`（缺 `www.`），与全站 canonical `https://www.yuhe.win/keys` 不一致 | 统一替换为 `https://www.yuhe.win/keys` 并附雨禾双线路说明 |
| 5 | 第 2 节（L27-39） | 仅列出 7 款工具，且未区分「切换式」与「共存式」 | 升级为 **19 款工具完整分类表**（6 款切换式含 4 款聚合 vs 13 款共存式） |
| 6 | 第 5 节（L80-86） | macOS 仅写“官方 DMG 提示无法验证开发者”；Linux 未写 `glibc 2.35+`/`WebKitGTK 4.1`/Arch `paru`/无桌面 `cc-switch-cli` | 更新为 macOS Apple 签名公证 + `brew install --cask cc-switch` 首选，补齐 Windows/Linux 系统门槛与无桌面 CLI 方案 |
| 7 | 第 8 节（L129-153） | Codex 本地路由描述沿用旧按钮名 `Needs Local Routing`，未涵盖新版「高级选项 → 上游格式」四协议互转与 Grok Build | 重构为「直连 / 本地路由 / 聚合模式」三大连接模式专章，明确四协议转换与 `127.0.0.1:15721` + `PROXY_MANAGED` 机制 |
| 8 | **第 13 节（L215-225）及 L320-322** | **整节讲解的「通用配置片段」已被官方正式移除**（新版改为只替换关键字段，天然保留插件/Hook/MCP/注释） | **彻底删除过时的通用配置片段操作指引**，改为讲清「只改关键字段机制 + 首次改写自动备份原件 + 为什么工具内 `/model` 切走后会还原」 |
| 9 | 缺失核心新能力 | 完全缺失 `v4.0.x` 四大杀手级功能：**聚合模式、新版「应用」多实例管理、授权中心（Beta）、项目切换器、无路由用量统计与会话阅读页** | 拆分为结构清晰的新增章节，并对授权中心显式标注服务条款风险边界 |
| 10 | 第 16 节（L253-273） | 数据目录仅列 5 项，漏掉 `backups/live-first-write/`、`live-state.json`、`codex-login-stash.json`、`*_oauth_auth.json`、`logs/` 及云同步排除边界 | 更新完整 `~/.cc-switch/` 目录表，说明自定义配置目录时本机状态文件的留存规则 |
| 11 | 第 17 节（L275-326） | 排障漏掉 `v4.0.56` 最常踩的 5 个真坑（Codex 聚合守护进程重启、检测连通假通过、WSL2 NAT 本地路由不通、Claude Desktop 退出保留路由、Linux `CC_SWITCH_DISABLE_GPU=1`） | 升级为「按症状快速定位」高频排障矩阵（建议配合折叠卡片） |
| 12 | 第 20 节与互链 | 缺官方官网 `https://ccswitch.io`、聚合/跨协议攻略链接，也未与本站 Magpie、Tokedex、Grok Build 教程互链 | 补齐一手官方链接与站内选型互链（含三强选型速查） |

---

### 2.2 更新版 `guides/coding-tools/cc-switch.md` 完整大纲

```markdown
---
title: CC Switch v4 完整配置教程：19 款 AI 编程工具切换、本地路由、聚合与回滚
description: 基于 CC Switch v4.0.56（MIT）官方实核，覆盖 19 款切换/共存工具接入雨禾 AI 等自定义 API、直连/本地路由/聚合三模式、Apps 多实例、授权中心风险、无路由用量统计、WSL 排障与安全回滚。
last_verified: 2026-12-XX
last_updated: 2026-12-XX
---

# CC Switch 完整配置教程：多工具 API 切换、本地路由、聚合与回滚

[← 返回教程目录](../教程总目录.md)
（说明框：基于 v4.0.56 核验 + 雨禾 AI 控制台 https://www.yuhe.win/keys 双线路提示）
**直接回答：...**（一句话讲清定位、19 款工具覆盖、直连免常驻 vs 路由/聚合三模式，以及与 Magpie/Tokedex 怎么选）

## 1. CC Switch 定位与三强速选 {#overview}
   - 解决什么痛点（仅替换关键字段，保留插件/Hook/MCP/注释）
   - 精简对比：何时选 CC Switch / 何时转 Magpie / 何时用 Tokedex（站内互链）
## 2. 支持的 19 款工具：切换式 vs 共存式 {#supported-tools}
   - 6 款切换式工具（标注 4 款支持聚合模式）与 13 款共存式工具分类表
   - 协议匹配铁律（Claude Code / Codex / Gemini CLI / Grok Build 切勿混填协议地址）
## 3. 安装与无桌面替代方案 {#installation}
   - Tab 选项卡：macOS（Apple 已签名公证，首选 `brew install --cask cc-switch`）/ Windows（MSI 与 Portable 落盘说明）/ Linux（glibc 2.35+、WebKitGTK 4.1、Arch `paru`、RHEL 8-9 限制）
   - 无图形界面 / SSH 服务器：社区 `cc-switch-cli` 与数据库版本注意事项
## 4. 首次启动、自动备份与「应用」多实例管理 {#first-run-and-apps}
   - 首次改写前自动备份到 `~/.cc-switch/backups/live-first-write/` 的保护机制
   - 新版「应用（Apps）」页：多方式安装 CLI、多实例追踪、重复安装诊断与升级
   - 正确备份初始官方配置（防误删唯一活动供应商）
## 5. 接入自定义 API（以雨禾 AI 双线路为例） {#connect-custom-api}
   - 5.1 配置 Claude Code（Anthropic Messages，不手动追加 `/v1/messages`）
   - 5.2 配置 Codex & Grok Build（原生 Responses vs 上游格式转换）
   - 5.3 配置共存式工具（OpenCode / Kimi Code / Qoder CLI 等“添加即可共存”心智模型）
   - 5.4 模型自动发现（`/v1/models` 边界与 `128k`/`1.5M` 上限简写）与分层验收（纯回复→只读→工具调用→写入）
## 6. 三大连接模式详解：直连、本地路由与聚合模式 {#connection-modes}
   - 对比表：直连（免常驻） vs 本地路由（`127.0.0.1:15721` + `PROXY_MANAGED` + 协议转换 + 故障转移 + 整流器） vs 聚合模式（同列表多供应商选模型）
   - 本地路由关键行为：退出自动写回直连，唯独 **Claude Desktop 例外**
   - 聚合模式前置条件与缓存成本提示（Claude Code `>=2.1.243`、Codex 改列表后必须重启后台守护进程）
## 7. 进阶工作流：项目切换、用量统计、会话阅读与授权中心 {#advanced-features}
   - 项目（Project）一键打包切换（供应商 + MCP + Skills + 提示词）
   - 无路由用量统计与托盘额度倒计时 + 结构化会话阅读页
   - MCP / 提示词 / Skills 统一管理的安全边界（含 Skills 原子替换防清空）
   - 授权中心（Beta）：GitHub Copilot / ChatGPT / xAI / Kimi Code 订阅接入与 **厂商 ToS 风险声明**
   - 补充说明：为什么旧版「通用配置片段」已被移除（以及工具内 `/model` 切走后还原的原因）
## 8. 数据目录、云同步与隐私边界 {#data-and-sync}
   - 完整 `~/.cc-switch/` 文件树（标清哪些随 WebDAV/S3 云同步、哪些仅留本机、SQLite 非默认加密提醒）
## 9. 高频故障排查（按症状速查） {#troubleshooting}
   - 折叠排障卡覆盖：切换无效 / Codex 聚合看不到模型（重启守护进程）/ 检测连通通过但报 401·404 / Windows 管理 WSL 路由不通（`mirrored` 网络）/ Linux Wayland 黑屏与 `CC_SWITCH_DISABLE_GPU=1` / 429 限流
## 10. 回滚原配置与安全卸载顺序 {#rollback-and-uninstall}
   - UI 内联历史回滚 + 切回官方供应商（`codex-login-stash.json` 还原）
   - 卸载前必做 6 步（先回直连、关路由、脱钩确认后再卸载，防止残留指向 `127.0.0.1:15721`）
## 11. 官方资料 {#references}
```

---

### 2.3 新建 `guides/coding-tools/magpie.md`（暂定路径，归类见决策点 1）完整大纲

```markdown
---
title: Magpie 模型路由器与本地网关教程：101 款 Agent 统一接入、路由组、隐私脱敏与排障
description: 基于 yetone/magpie（v0.1.6643，MIT）官方文档与 CLI 实测，覆盖同名软件排雷、5 种运行形态、接入雨禾 AI 等中转站、14 种路由组策略、纯内存隐私脱敏、MCP Library --local 红线、代理冲突排障与一键回滚卸载。
last_verified: 2026-12-XX
last_updated: 2026-12-XX
---

# Magpie 模型路由器与多协议本地网关配置教程

[← 返回教程目录](../教程总目录.md)
（醒目排雷提示：本文介绍的是开源 AI Agent 模型路由器 `yetone/magpie` / `usemagpie.ai`，不是 Windows 窗口缩放工具 `Blinue/Magpie`；附雨禾 AI 控制台 https://www.yuhe.win/keys 双线路提示）
**直接回答：...**（一句话定位：一个本地网关 `127.0.0.1:3425` 打通四协议，统一调度 101 款 AI Agent 的所有 API Key、中转站、订阅与本地模型，支持 14 种自动容灾路由与纯内存本地隐私脱敏。）

## 1. Magpie 是什么？何时选它而不是 CC Switch / Tokedex {#overview}
   - 核心价值：打破「账号绑死客户端、协议不互通、限流手动切」三大痛点
   - 四协议本地网关架构图（推荐离线 Mermaid 流程图：101 款 Agent → `127.0.0.1:3425` 隐私脱敏/路由组/协议翻译 → 雨禾双线路 / 官方 API / 订阅 / 本地模型）
   - 三强速选对照表（互链 CC Switch、Tokedex、LiteLLM Proxy）
## 2. 安装、校验与五种运行形态选择 {#install-and-modes}
   - Tab 选项卡：一键脚本（macOS/Linux/Windows，附 `--gui`/`--tui`/`--proxy`/`--mirror`）/ Nix & Go / Docker（`ghcr.io/yetone/magpie`）
   - 官方构建签章校验（`gh attestation verify`）
   - 五种运行形态对照表（`magpie` 桌面、`tray/panel`、`tui`、`web` 适配 WSL/SSH、`serve/daemon` + `systemd/launchd`）
## 3. 快速上手：接入雨禾 AI 与自定义中转站 {#connect-relay}
   - 3.1 图形界面接入与一键迁移（从 CC Switch / Claude Code / Codex Import，或 `magpie://import`）
   - 3.2 终端安全接入命令（核心示范 `key=-` 从 stdin 读入 Key 不留历史；演示 `url=`/`anthropic=`/`responses=`/`gemini=` 配置雨禾国内直连 `https://api.yuhe.win`，并配 `addresses=https://cf.yuhe.win/v1` 作为自动灾备地址！）
   - 3.3 中转站进阶调优：`codex=as-sent`、`compaction`、`key-rate`/`endpoint-rate` 倍率折算、`spend-cap` 预算帽、`balance.path` 实时查余额、`resolve.<host>` 定向解析
   - 3.4 给任意 Agent 指定模型与直连通用环境变量（`OPENAI_BASE_URL` / `ANTHROPIC_BASE_URL` / `GOOGLE_GEMINI_BASE_URL`）
## 4. 路由组与多账号容灾（14 种策略） {#routing-groups}
   - 常用路由模式分类讲解（保额度不浪费：`smart`/`pace`/`expiring`/`drain`；按成本速度：`free`/`cheap`/`free-cheap`/`fast`；经典容灾：`order`/`rotate`/`weight`/`usage`/`fit`）
   - 会话粘性 `stays=auto|session|turn|off` 如何保护提示词缓存命中率
   - 场景快照 `magpie save` / `magpie use` 与按 Agent 限制可见模型列表（`magpie visible`）
   - 订阅账号自动发现与安全隔离开关（`accounts discovery off`、`MAGPIE_NO_ACCOUNTS=1`、`MAGPIE_NO_KEYCHAIN=1`、`switch-only`、`apart claude` + ToS 风险提示）
## 5. 本地隐私脱敏（Privacy Masking）与 MCP Library 防泄露红线 {#privacy-and-library}
   - 开启本地隐私脱敏（默认关）：规则 + 1.6GB 本地 CPU 模型、纯内存不落盘、流式与工具参数双向还原、fail-closed 503 与 `Never mask` 白名单
   - MCP Library & Skills 统一分发（`magpie library mcp add/agents/router`）
   - **必须严守的 `--local` 红线**：本机 `127.0.0.1` MCP 或带本机 Bearer Token 务必加 `--local`，严防随 WebDAV/S3/GitHub 云同步外泄；跨机差异命令用 `here`
## 6. 局域网共享与多设备安全架构（进阶） {#lan-and-security}
   - `magpie lan on` + HTTPS/mTLS + 分权 `gateway-key`（模型/预算/并发/只读/TTL/OIDC 短期签发）
   - 加密备份恢复（`magpie backup`/`restore`）与五大云同步后端
## 7. 高频排障实战 {#troubleshooting}
   - 折叠排障卡 1：开 Clash/Mihomo 等系统代理后报 `502` 或一直卡住 → 配置 `NO_PROXY=127.0.0.1,localhost,::1`
   - 折叠排障卡 2：长流式断连、`tls: bad record MAC`、HTTP/2 异常与 499 挂起排查（`magpie status` / `magpie log -f`）
   - 折叠排障卡 3：不想弹系统钥匙串密码框或自动扫走本机订阅 → `MAGPIE_NO_KEYCHAIN=1` / `accounts discovery off`
   - 折叠排障卡 4：Windows 后台启动后进程意外消失（Job Object 回收）与 WSL 跨端访问网关
   - 折叠排障卡 5：核对消费账单时区分 `usage.jsonl` 中的 `generate_content`（上游计费）与 `execute_tool`（工具轮询）
## 8. 干净回滚与安全卸载 {#rollback-and-uninstall}
   - 单 Agent 立刻脱钩还原：`magpie <agent> disconnect` 与 `magpie <agent> default`
   - 彻底卸载：`magpie uninstall`（自动先还原所有 Agent 配置再移除，附 `--keep-data` 与安装脚本 `--uninstall --purge` 区别）
## 9. 官方资料 {#references}
```

#### 新建 Magpie 教程时的仓库联动清单（供后续落地核对）
- `mkdocs.yml`：在目标栏目 `nav` 新增入口；`site_description` 中的 `154 篇` 更新为 `155 篇`（同步补充 Magpie 关键词）；
- `guides/教程总目录.md`：更新顶部篇数统计、`2026 年 12 月更新` 专题表与对应分类表；
- `guides/coding-tools/cc-switch.md` 与 `guides/self-hosted/tokedex.md`（按需）：补充三强互链；
- `tests/test_yuhe_guides_integrity.py`：`test_guide_markdown_inventory_count` 从 `154` 改为 `155`，并新增 CC Switch v4 + Magpie 核心质检断言。

---

## 第三部分：文档站开发、排版与布局调研及升级方案

### 3.1 本站现有技术基线与三条硬工程约束

经审计 `mkdocs.yml`、`guides/overrides/main.html`、`guides/assets/stylesheets/extra.css`、`guides/assets/javascripts/extra.js`、`scripts/mkdocs_geo_hook.py` 与 `tests/test_yuhe_guides_integrity.py`，本站已有非常扎实的基础，但存在**三条不可违背的自动化测试硬红线**：

1. **已具备的优势**：
   - `mkdocs-material` + 自定义 Teal (`#0f766e`) / Amber (`#d97706`) 双明暗配色，品牌辨识度清晰；
   - 顶部全站「雨禾双线路一键复制 Ribbon」+ 首页 Hero + 3 列 Endpoint 卡 + 6 场景网格；
   - `mkdocs_geo_hook.py` 自动注入 `data-direct-answer="true"` 与右对齐 `yh-doc-updated` 最近更新日期；
   - 已开启 `pymdownx.tabbed`、`admonition`、`pymdownx.details`、`pymdownx.highlight`、`content.code.copy`、`navigation.instant`。
2. **三条硬红线（决定所有前端增强的设计边界）**：
   - **红线一（零外链脚本/框架）**：`test_built_site_has_zero_brand_leaks_zero_external_scripts_and_no_template_exposure` 严禁构建后的 HTML 出现任何 `https://` 外部 `<script>` 或 `<iframe>`。→ **推论**：Mermaid 流程图、图标库等**绝不能引 CDN**，必须本地静态托管或构建期预渲染为纯 SVG。
   - **红线二（零遥测与零网络外呼）**：`test_yuhe_visual_assets_and_zero_external_telemetry` 严禁 `extra.js` 出现 `fetch(`、`XMLHttpRequest`、`sendBeacon`。→ **推论**：即便做「复制本页 Markdown」按钮，也**不能用 `fetch()` 去拉 `.md` 文件**，而应由构建钩子将纯 Markdown 静态内嵌进页面（如隐藏 `<template>`/`<script type="text/plain">`）直接从 DOM 剪贴板复制，零外呼且离线秒开！
   - **红线三（零原始 GFM Alert）**：`test_zero_raw_gfm_alerts_in_source_and_built_site` 禁止源码与 HTML 出现原始 GFM Alert 标记。→ **推论**：提示、警告与折叠块统一使用 MkDocs Material 原生 `!!! note/tip/warning/danger` 与 `??? info` 语法，并在 `extra.css` 统一精修圆角和配色。

---

### 3.2 业界标杆文档站排版与交互模式对标

| 标杆文档站 | 代表性设计亮点 | 解决的读者痛点 | 对雨禾教程站的借鉴价值 |
|---|---|---|---|
| **Anthropic Docs / Mintlify**（AI-Native 文档标杆） | 1. 站点提供 `/llms.txt` 与 `/llms-full.txt`；<br>2. 篇顶醒目「**Copy Markdown / 复制给 AI 阅读**」按钮；<br>3. 极简元信息条与高对比度重点卡片 | 开发者现在习惯把教程直接喂给 Claude Code / Cursor / Codex 让 AI 帮忙配环境，手工框选网页复制会带入大量导航噪点 | **极高且成本极低**：雨禾本身是 AI 工具教程站，受众 90%+ 正在用 AI 编程，加 `/guides/llms.txt` + 篇顶「复制 Markdown 给 AI」既是 GEO 利器又是超高频实用功能 |
| **Cloudflare Developers** | 1. 篇顶「元信息胶囊」（适用产品/最近核验/预计耗时）；<br>2. 清晰的架构与数据流图；<br>3. 「前提条件」与「下一步」引导卡片 | 教程动辄三四百行，读者进页先想知道“这篇适不适合我、过没过时、要花几分钟” | **极高**：与本站现有 `last_updated` 徽章天然衔接，升级成元信息条能立刻提升可信度与扫读效率 |
| **Stripe Docs** | 1. 经典桌面三栏（左导航 + 中正文 + 右侧粘性代码块）；<br>2. 多语言/多环境切换全页联动记忆；<br>3. 参数说明与代码高亮行精准对齐 | 配置教程反复在 macOS / Linux / Windows 之间切换选项卡非常烦人；长命令没有行内解释看不懂每个参数干嘛的 | **中高**：全页联动选项卡 MkDocs Material 原生 1 行配置就支持（`content.tabs.link`）；行内注释原生支持（`content.code.annotate`）；全站改三栏侵入太大，仅需在超宽屏按需探索 |
| **Fumadocs / Astro Starlight** | 1. 垂直步骤条（Stepper）把安装→配置→验证串成主线；<br>2. 带文件名顶栏（`title="~/.grok/config.toml"`）的代码块；<br>3. 交互式组件（配置生成器/选型卡片） | 纯数字列表 `1. 2. 3.` 夹杂大段代码后视觉断层严重，容易看丢“我现在做到第几步了” | **高**：垂直步骤条用纯 CSS Counter 即可在 MkDocs Material 中零依赖实现；代码块 `title=""` + `hl_lines=""` 更是 `pymdownx.highlight` 现成能力 |

---

### 3.3 分层落地方案对比：方案 A（推荐） vs 方案 B（进阶/创意）

#### 方案 A：基于现有 MkDocs Material 的「零换框架高收益增强」（推荐首选）

核心思路：**不动框架、不改旧文正文、不增任何外部依赖、100% 兼容现有 15 项 pytest 校验**，用最小改动把全站阅读与 AI 友好度拉升一个台阶。

| 改造项 | 涉及文件 | 实现方式与直观收益 | 改造成本 |
|---|---|---|---|
| **A1. 解锁 MkDocs Material 四大原生杀手级开关** | `mkdocs.yml` | 1. `content.tabs.link`：读者切一次 `Windows`，全页所有命令选项卡同步切到 `Windows`；<br>2. `navigation.path`：顶部显示面包屑（如 `AI 编程工具 > CC Switch`），明确层级；<br>3. `content.code.annotate`：支持在复杂命令/JSON 旁挂 `(1)` `(2)` 气泡解释，不破坏一键复制！<br>4. 代码块 `title="文件名"` + `hl_lines` 规范写入新教程（现已支持 `pymdownx.highlight`）。 | 极低（10 行配置） |
| **A2. 篇顶「元信息胶囊条」+「直接回答」高亮卡** | `scripts/mkdocs_geo_hook.py`、`extra.css` | 1. 扩展 Frontmatter 支持可选 `applies_to`（适用版本）、`reading_time`（预计用时）、`rollback_level`（回滚难度），与现有 `last_updated` 组合成优雅的篇顶信息条（无这些字段的旧文自动降级保持原样）；<br>2. 直接用 CSS 美化现有的 `[data-direct-answer="true"]` 段落为带左侧翡翠绿竖条与浅底色的「一分钟结论卡」，**全站已有 GEO 段落零修改自动生效**！ | 低（~80 行 CSS + 30 行 Python） |
| **A3. CSS 垂直步骤条（Stepper）+ 排障折叠卡 + 表格精修** | `extra.css` | 1. 新增 `.yh-steps` CSS Counter 样式（配合 `attr_list` 的 `{ .yh-steps }`），让「安装 → 接入 → 验收 → 回滚」拥有类似 Fumadocs/Mintlify 的左侧编号时间轴；<br>2. 统一 `admonition`（`!!! tip`/`!!! warning`/`??? info`）圆角、边框与深浅色对比度；<br>3. 宽对比表增加移动端横向顺滑滚动与粘性首列，不再把窄屏撑爆。 | 低（~120 行 CSS） |
| **A4. AI-Native 能力：`/guides/llms.txt` + 零外呼「复制本页 Markdown」按钮** | `scripts/mkdocs_geo_hook.py`、`extra.js`、`extra.css` | 1. 构建钩子 `on_post_build` 自动生成 `/guides/llms.txt`（按栏目列出全站教程标题、摘要与规范 URL），供 AI 爬虫与开发者一键喂给 Agent；<br>2. `on_page_content` 将当前页清洗后的纯净 Markdown 静态内嵌进页面隐藏 `<script type="text/plain" class="yh-page-md">`，篇顶渲染「📋 复制 Markdown（给 AI 看）」按钮——点击直接走 `navigator.clipboard.writeText`，**零 `fetch()`、零外呼、100% 通过零遥测测试**！ | 中低（~90 行 Python + 35 行 JS） |
| **A5. 离线架构图支持（Mermaid 本地化）** | `mkdocs.yml` + 本地 `mermaid.min.js`（或构建期预渲染 SVG） | 严守“零外部 `<script>`”红线：若需在 CC Switch / Magpie 教程画请求流转架构图，将精简版 `mermaid.min.js` 放进 `guides/assets/javascripts/` 本地托管（或构建前渲染成静态 `<svg>`），彻底免 CDN 且离线可用。 | 低–中 |

---

#### 方案 B：进阶 / 创意级体验升级与换框架评估（可选叠加）

如果站长希望把教程站做出差异化的“工具站”体验，可在方案 A 基础上按需挑选以下模块（无需一次全做）：

1. **B1. 纯前端零依赖交互微组件（零 `fetch`，适合作为亮点试点）**：
   - **「雨禾接入命令生成器」卡片**：嵌在首页或中转站/Magpie/CC Switch 教程里，让用户勾选「线路（国内直连 `api.yuhe.win` / 海外加速 `cf.yuhe.win`）× 客户端 × 操作系统」，实时拼出带占位 Key 的可复制命令/配置片段，大幅降低新人拼错 `/v1` 路径的 404 率。
   - **「3 题选型决策器」卡片**：在 CC Switch / Magpie / Tokedex 互链区提供一个极简 3 选 1 交互卡（例如“你用几款 Agent？是否愿意后台常驻？是否需要多人预算 Key？”），点选即亮出推荐工具与直达教程链接。
   - **顶部极细阅读进度条 + 长文代码框展开/收起**：提升 300+ 行深度实战教程的阅读节奏感。
2. **B2. 桌面超宽屏（`>=1440px`）局部双栏阅读（借鉴 Stripe）**：
   - 通过 Frontmatter `layout: wide-split` 仅对个别配置密集型教程开启加宽内容区或图文/代码并排布局，避免大改全站 155 篇现有排版。
3. **B3. 是否需要迁移到 Astro Starlight / Fumadocs / Mintlify？——明确不建议近期换框架**：
   - **迁移成本评估**：当前仓库拥有 154 篇按 MkDocs 扩展语法编写的 Markdown（大量 `=== "Tab"`、`!!! admonition`、`{: ...}`）、定制 GEO 钩子、`deploy_guides.ps1` 原子发布流与 15 项自动化集成测试。切换至 Starlight/Fumadocs 需要重写全部 Tab/Admonition 语法、引入 Node.js 构建链与重写测试脚本，耗时高但对纯文档 SEO/阅读体验的边际收益远不如**方案 A**。
   - **拐点判断**：只有当未来雨禾教程站明确需要**“带用户登录态的在线 API 调试 Playground / 动态拉取实时模型价格表”**时，才值得评估迁移至 Astro Starlight 或 Fumadocs；当前阶段坚守 **MkDocs Material + 方案 A（+ 按需精选 B1）** 性价比最高。

---

## 第四部分：待站长拍板的 3 个关键决策点

在正式动笔改写 `cc-switch.md`、新建 `magpie.md` 以及改动站点配置前，请站长就以下 3 个问题拍板（均为推荐项置顶，选定后即可直接进入实施）：

### 决策点 1：新建 Magpie 教程放在哪个栏目？
- **选项 1A（推荐）：放入「AI 编程工具」（`guides/coding-tools/magpie.md`）**
  - **白话解释**：与现有的 `CC Switch`（`coding-tools/cc-switch.md`）放在同一个大类下紧邻展示。用户来找“怎么统一管 Claude Code / Codex / Gemini CLI 的模型和 Key”时，第一时间就能看到 CC Switch 和 Magpie 两个方案并做对比，查找路径最短。
- **选项 1B：放入「自托管与知识库」（`guides/self-hosted/magpie.md`）**
  - **白话解释**：与 `Tokedex`、`LiteLLM Proxy` 归为一类，更强调其「本地网关 / 守护进程 / Docker 共享」属性；但普通单机桌面用户找 AI 编程辅助工具时可能不容易想到去「自托管」里翻。

### 决策点 2：文档站排版与布局升级本次同步做到哪一档？
- **选项 2A（推荐）：两篇教程 + 「方案 A 零换框架高收益改造」同步落地**
  - **白话解释**：一并把全页 OS 联动选项卡（`content.tabs.link`）、面包屑、代码气泡注释、篇顶元信息胶囊条、「直接回答」高亮卡、CSS 垂直步骤条、以及 `/guides/llms.txt` + 零外呼「复制 Markdown 给 AI」按钮上线。全站 155 篇立享体验升级，零外部依赖，构建与测试 100% 稳健。
- **选项 2B：本次仅完成 CC Switch 升级 + Magpie 新建两篇正文，站点样式与配置暂不动**
  - **白话解释**：风险最小、上线最快，排版改造留到下一轮独立做。
- **选项 2C：在方案 A 基础上，本次再加做「方案 B1」里的 1–2 个交互微组件**（如「雨禾 Base URL 与命令生成器」或「三强选型 3 题交互卡」）
  - **白话解释**：站点辨识度更高，新人更不容易填错 URL，但需多做一轮桌面与移动端交互测试。

### 决策点 3：Deep Link 一键导入与「订阅授权中心」怎么把握呈现尺度？
- **选项 3A（推荐）：稳健合规版**
  - **白话解释**：对 CC Switch「授权中心（Beta）」和 Magpie「订阅自动发现/号池」，如实写清能力与**官方服务条款（ToS）风险警示**，并突出“可关闭自动发现、纯用 API Key”的安全路径；雨禾接入示范坚持用标准的手动填写与 `key=-` 安全导入，**暂不在教程里放未经过官方测试的第三方 Deep Link 一键导入按钮**。
- **选项 3B：进阶引流版**
  - **白话解释**：在稳健版基础上，额外调研并补上 `ccswitch://` 与 `magpie://import` 的雨禾预填模板链接说明（用户点一下直接唤起本地软件填好雨禾 Base URL，只需再粘自己的 Key），方便站长后续挂到文档站或控制台。

---

## 附：一手官方核验来源清单

- **CC Switch**：
  - GitHub 仓库：`https://github.com/farion1231/cc-switch`
  - 最新 Release（`v4.0.56`，2026-12-15）：`https://github.com/farion1231/cc-switch/releases/tag/v4.0.56`
  - 中文 README：`https://github.com/farion1231/cc-switch/blob/main/README_ZH.md`
  - 官网与 Deep Link 生成器：`https://ccswitch.io` · `https://ccswitch.io/deplink.html`
  - 社区无桌面版：`https://github.com/SaladDay/cc-switch-cli`
- **Magpie**：
  - GitHub 源码仓：`https://github.com/yetone/magpie`
  - 官方发行与签章仓（`v0.1.6643`，2026-12-17）：`https://github.com/yetone/magpie-releases`
  - 官网与文档：`https://usemagpie.ai` · `https://usemagpie.ai/docs/start` · `https://usemagpie.ai/docs/import`
  - 本机实测 CLI 参考：`magpie --help`、`magpie provider --help`、`magpie library help`（版本 `0.1.6635`）
