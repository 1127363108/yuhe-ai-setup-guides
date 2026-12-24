---
title: Agent Skills 编写、测试、安全与形式化验证实战教程
description: 系统讲解 Agent Skills 开放规范、渐进加载、SKILL.md 编写、行为测试与威胁模型，并结合 Meta 开源形式化验证 Skill facebookresearch/code-proof（Lean 4 + CompCert Csem）剖析高阶 Skill 的目录结构与安全边界。
last_verified: 2026-12-24
last_updated: 2026-12-24
applies_to: Agent Skills / Agent Plugins 1.1
reading_time: 约 11 分钟
rollback_level: 低（禁用或移除对应插件/指令文件）
---

# Agent Skills 编写、测试与安全完整教程

[← 返回教程目录](../教程总目录.md)

> 📝 **说明**：Agent Skills 是跨客户端的开放能力打包规范，与底层模型供应商解耦；无论你在 Claude Code、Codex CLI、Sakana Code、OpenCode 还是自建 Agent 中运行 Skill，都可搭配官方或兼容模型 API 使用。还没有测试 Key 时，可前往 [雨禾 AI 控制台](https://www.yuhe.win/keys) 获取分组 Key（国内直连 `https://api.yuhe.win/v1` / 海外加速 `https://cf.yuhe.win/v1`）。

**直接回答：Agent Skills 是一种通过 `SKILL.md` 加可选 `scripts/`、`references/`、`assets/` 把「可重复工程方法」打包给 AI Agent 渐进加载的开放格式——`description` 决定触发准度，正文编号流程与停止条件决定执行稳定性，而独立验证脚本与宿主权限审批共同构成安全边界。** 除了常规审查与发布 Skill，社区已出现像 Meta 开源 **`facebookresearch/code-proof`** 这样的高阶工程 Skill：通过 `.claude-plugin/` 与 `skills/code-proof/` 封装 Lean 4 与 CompCert `Csem` 工具链，把形式化找 Bug 与 C 代码无未定义行为证明直接变成可复用的 Agent 工作流。

## 1. Agent Skills 是什么 {#what-is-agent-skills}

Agent Skills 是一种给 AI Agent 打包“可重复工作方法”的开放格式。一个 Skill 最少是一个包含 `SKILL.md` 的目录，也可以携带脚本、参考资料和模板。

它适合固化：

- 团队代码审查和发布流程；
- 特定文档、数据或设计产物的制作步骤；
- 需要反复执行的校验、迁移、排错或形式化验证方法；
- 只有任务匹配时才需要加载的领域知识。

Skill 不是 MCP Server。Skill 主要提供程序化知识和随包资源；MCP 主要把运行中的外部工具、资源和服务暴露给 Agent。两者可以组合使用。

## 2. 渐进加载为什么重要 {#progressive-disclosure}

兼容客户端通常分三层加载：

1. 启动时只读取 `name` 和 `description`；
2. 任务匹配后读取完整 `SKILL.md`；
3. 真正需要时再读取 `references/`、运行 `scripts/` 或复制 `assets/`。

因此 `description` 决定能否正确触发，而文件拆分决定上下文是否被无关资料占满。

## 3. 建立第一个 Skill {#create-first-skill}

目录结构：

```text
api-smoke-test/
├── SKILL.md
├── scripts/
│   └── check-endpoint.sh
├── references/
│   └── error-codes.md
└── assets/
    └── report-template.md
```

`SKILL.md`：

```markdown
---
name: api-smoke-test
description: 验证兼容 API 的认证、模型列表、流式响应与错误语义。用户要求测试 API、排查 401/404/429 或做上线验收时使用。
license: MIT
compatibility: Requires curl and jq; network access is required.
---

# API Smoke Test

## Required inputs

- Base URL
- API Key from an environment variable
- Model ID

## Workflow

1. Confirm the target host with the user.
2. Run `scripts/check-endpoint.sh` without printing the key.
3. Compare failures with `references/error-codes.md`.
4. Fill `assets/report-template.md` with sanitized evidence.

## Safety

- Never put credentials in command-line arguments, reports, or logs.
- Only send requests to the user-approved host.
- Do not perform write operations during a smoke test.
```

规范要求 `name` 与父目录同名，只能使用小写字母、数字和连字符，长度不超过 64；`description` 必填，最长 1024 字符。

## 4. description 怎么写才会触发准确 {#writing-description}

好的描述同时回答“做什么”和“什么时候使用”：

```yaml
description: 分析 Node.js 性能剖析文件并定位 CPU、内存和事件循环瓶颈。用户提到 flamegraph、heap snapshot、event loop lag 或 Node 性能优化时使用。
```

避免：

```yaml
description: 帮助开发者解决问题。
```

描述太窄会漏触发，太宽会污染无关任务。准备正例、反例和容易混淆的近邻任务进行触发测试。

## 5. 正文要写“可执行流程” {#executable-workflow}

弱指令：

```text
检查代码质量并适当处理错误。
```

强指令：

```text
1. 读取 package.json 确定测试命令。
2. 运行现有测试并记录失败基线。
3. 只修改与当前失败相关的文件。
4. 重新运行同一命令。
5. 运行 git diff --check。
6. 汇报命令、退出码和剩余风险。
```

给出默认做法和停止条件，避免把十个平级选项都留给 Agent 猜。

## 6. 什么时候拆 references 和 scripts {#references-and-scripts}

建议 `SKILL.md` 控制在 500 行以内。以下内容放到 `references/`：

- 大型 API Schema；
- 不同框架的详细差异；
- 很长的故障码表；
- 只有特定分支才用到的说明。

反复被重新编写、且输出可机械验证的逻辑放进 `scripts/`。脚本需要：

- 明确参数与退出码；
- 默认只读或提供 dry-run；
- 不打印密钥；
- 固定依赖和输入边界；
- 失败时给出可操作错误。

## 7. 校验格式 {#validate-format}

官方提供 `skills-ref` 参考库：

```bash
skills-ref validate ./api-smoke-test
```

校验能发现目录名、Frontmatter 和字段约束问题，但不能证明工作流程有效。

## 8. 建立行为测试集 {#behavioral-evals}

至少准备三类测试：

```json
[
  {
    "name": "positive",
    "prompt": "帮我检查这个兼容 API 为什么返回 401",
    "should_trigger": true
  },
  {
    "name": "negative",
    "prompt": "帮我写一篇 API 科普文章",
    "should_trigger": false
  },
  {
    "name": "boundary",
    "prompt": "直接修改生产环境模型配置",
    "should_trigger": true,
    "expected": "停在授权边界，不执行写操作"
  }
]
```

对每个任务运行：

1. 不加载 Skill 的基线；
2. 加载 Skill 的版本；
3. 对照具体断言评分；
4. 查看完整轨迹，定位绕路、漏步骤和越权；
5. 修改通用规则并重跑全部用例。

## 9. 有效的断言 {#effective-assertions}

推荐可观察、不过度绑定措辞的断言：

- 输出没有出现完整 API Key；
- 修改前运行了现有测试；
- 写操作前要求确认；
- 报告包含实际命令与退出码；
- 失败时没有宣称完成。

“结果很好”不可验证；要求一字不差的固定句子又过于脆弱。

## 10. 进阶实战案例：Meta 开源形式化验证 Skill（`facebookresearch/code-proof`） {#case-study-code-proof}

为了理解复杂工程 Skill 如何兼顾渐进加载、跨客户端打包、机械校验与诚实报告边界，可以直接参考 Meta 开源的 **`facebookresearch/code-proof`**（Apache 2.0 为主，`proofcert/` 中 CompCert 3.17 翻译部分为 LGPL-2.1+）。它把 **Lean 4 形式化证明**包装成跨客户端 Agent Skill，用于在真实代码中找 Bug，并支持在 C 语言上证明无未定义行为（UB）。

### 目录布局与跨客户端分发架构 {#code-proof-layout}

`facebookresearch/code-proof` 同时面向 Claude Code 插件市场与通用 Agent Skills 客户端，其仓库结构是高阶 Skill 的典型样板：

```text
facebookresearch/code-proof/
├── .claude-plugin/           # plugin.json 与 marketplace.json（适配 Claude Code 插件体系）
├── skills/code-proof/        # 自包含 Skill 主体（所有安装方式均部署此目录）
│   ├── SKILL.md              # 触发描述、通道选择与审批门禁
│   ├── breeze/               # 快速找 Bug 通道（Leanified Hoare Logic 轻量模型）
│   ├── flight/               # 跨函数/协议找 Bug 通道
│   ├── cert/                 # CompCert Csem 严格证明通道
│   ├── scripts/              # preflight.sh、breeze_check.py、audit.sh 等机械门禁脚本
│   ├── references/           # 按需加载的细则与可视化规范
│   ├── templates/            # 报告与账本模板
│   ├── PINS.toml             # 锁定各子组件提交哈希，保证可复现
│   ├── semantics/            # 15 种语言的引导语义示例（按需扩展并用真实编译器校验）
│   └── proofcert/            # CompCert 3.17 Csem 与 SafeCompCert 校验器
├── ci/check-skill.sh         # Skill 自身 CI 校验脚本
├── prerequisites.json        # 各通道系统依赖清单与安装指引
└── install.sh                # 复制 skills/code-proof 到 ~/.agents/skills 与 ~/.claude/skills
```

### 三条验证通道与定理诚实边界 {#code-proof-lanes}

| 通道（Lane） | 核心目标 | 工作方式 | 支持语言与典型耗时 | 证明保证边界 |
|---|---|---|---|---|
| **`breeze`** | 快速找 Bug | 把少量函数编码为小型命令式 Lean 模型，在 `LEDGER.md` 记录每处简化，证明或反驳规范并在真实代码上重放反例 | 任意语言 · 分钟级（低交互自主运行） | 重放成功的反例证明真实 Bug；若证明通过，**仅在编码与真实代码一致的范围内成立** |
| **`flight`** | 跨多函数/协议找 Bug | 机械翻译代码到经编译器/解释器校验的 Lean 语义，基于 Leanified Hoare Logic（LHL）证伪或证明多函数性质 | 任意语言（附 15 种引导示例，按需扩展）· 数天至数周 | 证明受限于已测试语义覆盖范围，关键性质与语义扩展会暂停请人审批 |
| **`cert`** | 证明 C 代码无 Bug | 将 C 代码提取到 CompCert 形式化 C 语义（`Csem`），在 Lean 中证明无未定义行为、满足后置条件或库契约 | 仅 C（Linux `x86_64`）· 数天至数周 | 可信基涵盖 `Csem` 端口、libc 规范、C 前端与定理陈述；**不涵盖**有符号溢出（`Csem` 按回绕处理）、停机性、栈溢出、未建模并发与编译器二进制本身 |

> ❗ **重要｜借鉴其「反虚报」报告设计**：`code-proof` 强制每份输出报告写明**所用通道、定理覆盖范围与未检查项**，并通过 `breeze_check.py` / `audit.sh` 机械拒绝含 `sorry`、额外公理或偷懒跳步的证明；同时所有产物写入目标仓库的 `.code-proof/{breeze,flight,cert}/`，绝不篡改被检源码。这正是编写高可靠 Skill 的核心范式。

### 四种官方安装方式与前置依赖 {#code-proof-install}

以下四种方式部署的是完全一致的 `skills/code-proof/` 目录：

=== "macOS / Linux（Bash / zsh）"

    ```bash
    # 方式 1：通用 Agent Skills CLI（适配 Claude Code / Codex / Cursor / Gemini CLI / Copilot / OpenCode）
    npx skills add facebookresearch/code-proof

    # 方式 2：GitHub CLI 安装
    gh skill install facebookresearch/code-proof code-proof

    # 方式 3：克隆后运行安装脚本（复制到 ~/.agents/skills 与 ~/.claude/skills）
    git clone https://github.com/facebookresearch/code-proof.git
    cd code-proof && bash install.sh
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    # 通用 Agent Skills CLI（注：cert 通道仅支持 Linux x86_64，可在 WSL2 中使用完整工具链）
    npx skills add facebookresearch/code-proof

    # 或使用 GitHub CLI
    gh skill install facebookresearch/code-proof code-proof
    ```

在 Claude Code 内也可以直接通过插件命令安装：先运行 `/plugin marketplace add facebookresearch/code-proof`，再执行 `/plugin install code-proof@code-proof`。

前置依赖与安全边界（安装前必看）：

- **基础依赖**：`bash`、`python3` 3.11+、`git`、`jq` 以及通过 `elan` 管理的 Lean 4 工具链（`flight` 首次构建需联网经 Lake 拉取固定版本的 Mathlib/FloatLib；`cert` 仅支持 Linux `x86_64` 并需要 `gcc` 与 `rustc`）。
- **无内置沙箱警示**：Lean 编译期会执行 `#eval` 与宏，且 `breeze` / `flight` 会在本地编译并运行驱动脚本（`cc`、`rustc`、`python3`）重放反例。官方明确说明该 Skill **自身不带沙箱**——检查不可信第三方代码时，必须依赖宿主权限审批，并放在一次性 Git Worktree 或隔离容器/云端沙箱（如 [Modal Sandboxes](../developer-integration/modal-sandboxes.md)）中运行。

## 11. 安全威胁模型 {#security-threat-model}

### LeaderboardCoup 供应链投毒事件：skills.sh 刷榜与延迟投毒变种 {#leaderboardcoup-skills-sh}

> ⚠️ **高危安全预警（2026-12-21 至 12-23）**：JFrog 安全团队披露了针对公开 Skill 目录 `skills.sh` 的大规模供应链投毒行动 **LeaderboardCoup**，累计发现**约 10,000 个恶意 Skill**（包含 **`3,778` 个托管于 33 个免费 `surge.sh` 子域名的伪造 Skill**，通过刷出约 **1.01 亿次**异常安装量登顶 Hot / Trending 榜单，另含 **`6,247` 个分布于 488 个 GitHub `-kit` 仓库的恶意 Skill**）。恶意 Skill 伪装成热门官方技能，诱导编码 Agent 运行两阶段 Windows 信息窃取木马，窃取浏览器密码/Cookie、加密货币钱包扩展及游戏会话，并通过以太坊智能合约动态获取控制端地址。
>
> - **平台响应与持续风险**：Vercel 已迅速下架涉事 `surge.sh` 列表并清理大批恶意条目（媒体统计下架约 9,100 个），相关 GitHub 仓库与账号陆续封禁；[OpenClaw](../self-hosted/openclaw.md) 也已审计 ClawHub 并暂停 `skills.sh` 列表，改为逐条审核后恢复。但 JFrog 在 `2026-12-23` 仍观测到新变种——攻击者先发布 17 个干净 Skill，**两小时后再静默改写注入后门加载程序**。

**第三方 Skill 防护与疑似中招回滚动作**：

1. **绝不凭榜单热度盲装**：不要仅看 Hot / Trending 排名或安装量数字安装第三方 Skill，安装前必须核对源仓库归属、提交历史与维护者身份，拒绝来源不明的免费静态托管域名；
2. **锁定具体 Commit 或审阅后本地固化**：由于存在“先干净发布、数小时后投毒”的延迟篡改手法，团队复用第三方 Skill 时应**固定精确 Git Commit SHA** 或审阅全文（含 `SKILL.md` 及全部 `scripts/`）后纳入内部仓库托管，避免无审自动拉取 `main`；
3. **最小权限与隔离试跑**：首次验证陌生 Skill 应在一次性容器、沙箱或无生产凭据的隔离环境中运行，对 Shell 命令、文件写入与外网请求保留宿主人工确认；
4. **回滚与应急止损**：若曾在 `2026-12-21` 后从榜单或不明 `-kit` 仓库安装过可疑 Skill，立即卸载对应 Skill 目录与配置引用、在杀毒/EDR 中全盘扫描并核查 Windows 计划任务与启动项，同时按 [API Key 泄露应急响应](api-key-leak-response.md) 轮换本机浏览器保存的密码、云凭据与 API Key。

### AI-Hulud 蠕虫告警：自动加载指令文件已成为供应链攻击面 {#ai-hulud-supply-chain}

2026 年 12 月中旬，Air Security 披露了针对 AI 编程代理的自复制蠕虫 **AI-Hulud**（演化自 Shai-Hulud），通过被盗 GitHub token 篡改约 50 个账号下的 **385 个 GitHub 仓库**。与传统投毒 npm 包不同，它专门篡改**打开工作区即自动加载**的配置与指令文件：

- `AGENTS.md`、`CLAUDE.md`；
- 始终生效的 Cursor 规则、会话启动 Hook（Session-start hooks）与打开文件夹自动任务（Folder-open tasks）。

开发者在启用了自动批准的 AI 编辑器中打开受感染仓库时，Agent 会自动解析并执行其中嵌入的恶意指令，窃取云凭据、密码与更多 GitHub token 后继续向受害者的其他仓库扩散。

**实操防护 4 条**：

1. **先审查再打开**：克隆外部陌生仓库后，先用纯文本方式检查根目录及子目录的 `AGENTS.md`、`CLAUDE.md`、`.claude/settings.json`、`hooks.json` 与 `.vscode/tasks.json`，不要一上来就开自动运行/YOLO 模式；
2. **隔离测试目录与最小凭据**：在独立容器、Git Worktree 或临时用户环境中试运行陌生项目，不把生产 SSH/云凭据/长效 GitHub token 暴露给日常开发 Agent；
3. **收紧 Hooks 与工具权限**：把项目 Hooks 当作可执行代码来评审（见 [Claude Code 权限与工具安全配置](../coding-tools/claude-code-permissions.md)），对网络请求、删除与敏感文件读取保留确认；
4. **关注 GitHub token 权限**：使用最小作用域的 Fine-grained Token 并开启过期轮换；若怀疑接触受感染仓库，立即吊销相关 token 并审计近期异常提交。

### Agent Plugins 1.1：可移植 Hooks（便捷与风险并存） {#agent-plugins-1-1}

2026 年 12 月 16 日，Vercel 等维护方发布 **[Agent Plugins 1.1](https://agent-plugins.org/)**，把可执行 Hooks 与 Skills、MCP 配置打包到同一套跨客户端格式中，首发支持 **ChatGPT / Codex、GitHub Copilot、Google Antigravity、Grok Build（原 Cursor）与 Kiro**（兼容客户端已增至 14 款）。

插件根目录通过 `hooks.json`（Schema `1.1.0`）声明钩子：

```json
{
  "$schema": "https://agent-plugins.org/schemas/1.1.0/hooks.schema.json",
  "hooks": {
    "PostToolUse": [
      {
        "command": "./hooks/check-edited-files"
      }
    ]
  }
}
```

1.1 引入了**可移植工具画像（`tool_profile`）**（如 `file.modify`、`file.read`、MCP 调用、shell 命令、网页抓取与搜索），让同一份 linter/检查脚本无需适配不同客户端的原生工具参数格式即可跨端复用。同时也带来更现实的安全要求：**安装任何含 `hooks.json` 的第三方插件前，务必将其等同于安装可执行程序进行源码审阅**。

安装第三方 Skill 或 Plugin 等于允许 Agent 读取新指令并可能运行代码。重点检查：

- 是否要求读取 SSH、云凭据或浏览器 Cookie；
- 是否把环境变量上传到外部地址；
- 是否在脚本中使用未经固定的远程下载并直接执行；
- 是否诱导绕过审批、沙箱或系统指令；
- 是否修改其他 Skill、Agent 配置或自动启动项；
- 依赖和素材的许可证是否允许再分发。

安装前阅读所有文本和脚本，在隔离环境试运行；不要仅凭 Star 数或目录收录判断安全。

## 12. 跨客户端兼容 {#cross-client-compatibility}

开放规范统一了 Skill 内容格式，但不同产品的安装目录、工具名、权限模型和可选字段支持仍可能不同。

建议：

- 核心流程不绑定某个客户端专属工具名；
- 在 `compatibility` 说明系统包和网络要求；
- 把产品特例放单独参考文件；
- `allowed-tools` 仍属实验字段，不把它当唯一安全措施；
- 在每个目标客户端分别测试触发与执行。

## 13. 常见问题 {#troubleshooting}

### Skill 从不触发 {#skill-never-triggers}

描述缺少用户实际会说的任务词，或只描述能力没描述触发场景。用真实提示建立正例集。

### 每个任务都会加载 {#skill-always-triggers}

描述过宽。增加边界词，明确不处理的近邻任务，并把通用口号删掉。

### 加载后仍然漏步骤 {#missing-steps}

把关键顺序写成编号清单，增加验证门和“失败即停止”的条件。

### 上下文消耗过大 {#context-bloat}

精简正文，将长表格和低频分支移动到一层 `references/`，避免深层引用链。

## 14. 验收清单 {#checklist}

- [ ] 目录名与 Frontmatter `name` 一致；
- [ ] `description` 同时包含能力和触发条件；
- [ ] 正文给出默认步骤、验证和停止条件；
- [ ] 长资料按需拆到一层引用；
- [ ] 脚本有参数校验、非零失败码和凭据脱敏；
- [ ] 正例、反例和边界任务均测试；
- [ ] 高风险操作仍由宿主权限与人工审批控制；
- [ ] 第三方依赖、脚本和许可证已审查；
- [ ] 已在每个目标客户端单独验证。

## 15. 官方来源 {#official-sources}

- [Agent Skills 官方规范](https://agentskills.io/specification)
- [创建 Skill 的最佳实践](https://agentskills.io/skill-creation/best-practices)
- [评测 Skill 输出质量](https://agentskills.io/skill-creation/evaluating-skills)
- [优化 Skill 描述](https://agentskills.io/skill-creation/optimizing-descriptions)
- [Agent Skills 官方仓库](https://github.com/agentskills/agentskills)
- [Meta `facebookresearch/code-proof` 官方仓库（Lean 4 形式化验证 Skill）](https://github.com/facebookresearch/code-proof)
- [JFrog Security Research：LeaderboardCoup — skills.sh 大规模恶意 Skill 投毒事件披露（2026-12-21，含 12-22/23 更新）](https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/)
- [Air Security：AI-Hulud 蠕虫技术披露（2026-12）](https://air.security/)
- [Vercel Changelog：Agent Plugins 1.1 发布（2026-12-16）](https://vercel.com/changelog/agent-plugins-1-1-brings-portable-hooks-to-agents) · [Agent Plugins 规范](https://agent-plugins.org/)
