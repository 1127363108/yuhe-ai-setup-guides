---
title: Claude Code 进阶配置：CLAUDE.md、Rules、Skills、Hooks、Subagents、/eval-builder 与 Plugins API
description: 系统讲解 Claude Code 的 CLAUDE.md、Rules、Skills、Hooks、Subagents 配置边界，并覆盖 /eval-builder 历史 Bug 回归评测、Enterprise Plugins API GA 与 VS Code 集成终端排错。
last_verified: 2026-12-24
last_updated: 2026-12-24
applies_to: Claude Code v2.1.348–v2.1.358
reading_time: 约 13 分钟
rollback_level: 低（调整 settings.json 与插件配置）
---

# Claude Code 进阶配置：CLAUDE.md、Rules、Skills、Hooks 与 Subagents

[← 返回教程目录](../教程总目录.md)

> 📝 **说明**：开始前请先完成 [Claude Code 基础接入](./claude-code.md)。本文同时覆盖兼容 API 与官方订阅/企业版专有能力（文内会明确标注哪些功能仅支持官方订阅或企业版）；还没有测试 Key 时，可查看 [雨禾 AI 控制台](https://www.yuhe.win/keys)（国内直连 `https://api.yuhe.win` / 海外加速 `https://cf.yuhe.win`）。

**直接回答：Claude Code 的进阶配置应按职责分层——常驻短事实放 `CLAUDE.md`，目录约束放 `.claude/rules/`，按需流程做成 Skill，硬门禁交给 Hook，重上下文检索拆给 Subagent。** 除此之外，官方已推出用于历史 Bug 审查回归的 `/eval-builder`（公测）以及面向企业发布流水线的 **Plugins API（GA）**；在 VS Code 内嵌终端遇到乱码、找不到 CLI 或界面卡死时，也可以按固定排查顺序快速恢复。

## 1. 五种扩展各自解决什么问题 {#extension-overview}

| 能力 | 作用 | 最适合 |
|---|---|---|
| `CLAUDE.md` | 每次会话加载的持久说明 | 项目事实、命令、长期约定 |
| `.claude/rules/` | 模块化、可按路径加载的规则 | 单体仓库、不同语言或目录 |
| Skills | 按需加载的知识与可复用流程 | 发布、审查、领域手册 |
| Hooks | 在生命周期事件中确定执行 | 校验、阻止危险动作、记录 |
| Subagents | 独立上下文中的专门执行者 | 大量检索、专项审查、隔离任务 |

选择原则：

- 每次都要知道的短事实写 `CLAUDE.md`；
- 只对特定目录生效的要求写 Rules；
- 反复使用的流程做成 Skill；
- 必须在固定事件执行的检查用 Hook；
- 会产生大量中间上下文的独立任务交给 Subagent。

## 2. `CLAUDE.md` 的加载范围 {#claude-md-scope}

常用位置：

| 范围 | 位置 |
|---|---|
| 用户级 | `~/.claude/CLAUDE.md`（Windows 为 `%USERPROFILE%\.claude\CLAUDE.md`） |
| 项目级 | `./CLAUDE.md` 或 `./.claude/CLAUDE.md` |
| 本地项目偏好 | `./CLAUDE.local.md` |
| 目录级 | 子目录中的 `CLAUDE.md` |

Claude Code 会把启动目录上方发现的文件按层级加入上下文，而不是简单“最近文件覆盖上级文件”。子目录中的 `CLAUDE.md` 会在读取该目录文件时按需加载。

项目级文件适合提交到 Git；`CLAUDE.local.md` 适合个人设置，应加入 `.gitignore`。

## 3. 写一份有效的 `CLAUDE.md` {#writing-claude-md}

示例：

```markdown
# 项目说明

## 技术栈
- Node.js 22、TypeScript、pnpm。
- 前端使用 React，后端使用 Fastify。

## 必须使用的命令
- 安装依赖：pnpm install
- 单元测试：pnpm test
- 生产构建：pnpm build

## 约定
- 不运行 npm install。
- API 输入在路由入口校验。
- 修复缺陷时补充回归测试。
- 不提交 .env、Token、证书或生产数据。

## 完成标准
- 运行相关测试和类型检查。
- 用 git diff 确认没有无关修改。
- 未经明确要求不要推送远端。
```

避免：

- “写得漂亮一点”这类模糊要求；
- 复制整份 API 手册；
- 互相冲突的规则；
- 把 Key、数据库密码写进去；
- 用行为提示代替真正的权限控制。

`CLAUDE.md` 是上下文，不是强制安全机制。必须阻止的操作应使用权限设置、沙箱或 `PreToolUse` Hook。

## 4. `/init`、`/memory` 与 Auto Memory {#init-memory}

运行：

```text
/init
```

可让 Claude 分析项目并生成 `CLAUDE.md` 初稿；如果文件已存在，它会提出改进建议。生成内容必须人工删减和校正。

运行：

```text
/memory
```

可以查看当前加载的 `CLAUDE.md`、Rules 和 Auto Memory，也可以切换 Auto Memory。

Auto Memory 与 `CLAUDE.md` 不同：

- `CLAUDE.md` 由人维护，用于明确要求；
- Auto Memory 由 Claude 根据工作过程记录；
- Auto Memory 默认按仓库存放在本机；
- 启动时只加载 `MEMORY.md` 的前 200 行或 25KB；
- 可随时用 `/memory` 审查、编辑或删除。

不要依赖旧教程中的 `#` 快捷写入说法。需要长期明确规则时，直接编辑 `CLAUDE.md` 或明确要求“把这条加入 `CLAUDE.md`”。

## 5. 用 Rules 拆分大型项目约定 {#rules}

目录结构：

```text
.claude/rules/
├── frontend.md
├── backend.md
└── security.md
```

Rules 适合让不同文件路径加载不同说明，避免根 `CLAUDE.md` 过长。示例：

```markdown
---
paths:
  - "frontend/**/*.{ts,tsx}"
---

# 前端约定

- 所有用户文案使用 i18n。
- 组件必须支持亮色与暗色主题。
- 提交前运行 pnpm --dir frontend build。
```

路径规则应与仓库真实目录一致。可以用 `/memory` 检查某次会话加载了哪些说明。

## 6. Skills：按需加载流程与知识 {#skills}

项目 Skill 的典型结构：

```text
.claude/skills/release-check/
└── SKILL.md
```

```markdown
---
name: release-check
description: 发布前检查版本、测试、构建和敏感信息
---

# 发布检查

1. 查看工作区状态和目标分支。
2. 运行相关测试与生产构建。
3. 检查依赖锁文件。
4. 扫描密钥和私钥。
5. 展示提交文件清单。
6. 未经确认不要推送或部署。
```

Skill 适合多步骤流程和低频参考资料。内容只有相关时才加载，比把所有细节塞进 `CLAUDE.md` 更节省常驻上下文。

## 7. Hooks：确定性执行检查 {#hooks}

Hook 命令会从标准输入接收 JSON，而不是依赖未经确认的环境变量。下面示例在 Bash 工具执行前阻止明显的强制推送。

`.claude/settings.json`：

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": ".claude/hooks/check-bash.sh"
          }
        ]
      }
    ]
  }
}
```

`.claude/hooks/check-bash.sh`：

```bash
#!/usr/bin/env bash
set -euo pipefail

payload="$(cat)"
command="$(printf '%s' "$payload" | jq -r '.tool_input.command // ""')"

case "$command" in
  *"git push --force"*|*"git push -f"*)
    echo "已阻止强制推送，请使用普通快进推送。" >&2
    exit 2
    ;;
esac

exit 0
```

添加执行权限（macOS / Linux / Git Bash）：

```bash
chmod +x .claude/hooks/check-bash.sh
```

> 📝 **说明｜Windows 原生环境**：原生 Windows 无法直接执行 `.sh` 脚本，请确保在 Git Bash 环境下运行，或将 `command` 改为调用 PowerShell 脚本（如 `pwsh -NoProfile -File .claude/hooks/check-bash.ps1`），并在临时仓库实测返回退出码 `2` 确能阻断危险命令。

先在临时仓库验证。Hook 脚本本身拥有本机进程权限，必须像生产代码一样审查；不要从不可信仓库直接运行项目 Hooks。

## 8. Subagents：隔离上下文 {#subagents}

项目 Subagent：

```text
.claude/agents/security-reviewer.md
```

```markdown
---
name: security-reviewer
description: 审查鉴权、输入校验、敏感信息和高风险变更
tools:
  - Read
  - Grep
  - Glob
model: inherit
permissionMode: plan
maxTurns: 20
---

你是只读安全审查员。

只检查当前任务涉及的代码，按严重程度报告：
1. 鉴权与越权；
2. 注入和输入校验；
3. 密钥、日志和隐私；
4. 文件、网络和命令执行风险；
5. 缺失的安全测试。

不要修改文件，不要执行写入命令。
```

Subagent 使用独立上下文，适合读很多文件后只返回总结。通过 `tools`、`permissionMode`、`maxTurns` 和 `disallowedTools` 控制范围。高风险环境不要使用 `bypassPermissions`。

## 9. `/eval-builder`（公测）：用历史 Bug 回归评测审查规则 {#eval-builder}

当你维护了 `REVIEW.md` 代码审查规则或自定义审批分类器（Claude Approvals）时，很难靠主观印象判断“新加的规则到底能不能拦住真实缺陷”。Claude Code 内置的 `/eval-builder`（公测，需 `v2.1.346` 及以上版本）可以把仓库真实 Git 历史变成自动化评测集：

1. **挖掘历史缺陷 PR**：自动扫描完整 Git 历史，找出曾引入缺陷、随后被修复或回滚的 PR 并保存为回归测试集；
2. **还原现场跑 `/code-review`**：在每个 PR 当年合入时的真实代码状态下回放审查，统计哪些 Bug 被抓住了、哪些漏报了；
3. **闭环打磨 `REVIEW.md`**：根据漏报案例辅助补充或收紧 `REVIEW.md` 规则（或自定义分类器规则），再重新运行评测验证检出率是否提升。

> ⚠️ **警告｜`/eval-builder` 使用前提与兼容边界**：
> - **仅限 Claude 官方订阅账号**：不支持按量 API Key，使用前需清理环境变量中的 `ANTHROPIC_API_KEY`；
> - **版本与模型要求**：要求 Claude Code `v2.1.346+`，且须使用官方声明支持 `/eval-builder` 的模型档位（当前不支持 Claude Opus 5，例如可选用 Claude Opus 5.5）；
> - **环境约束**：必须是完整 Git 克隆（浅克隆缺少修复历史）、不可设置 `DISABLE_TELEMETRY` 或 `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`；原生 Windows 运行代码审查评测须使用 **Git Bash**；开启 HIPAA 的企业组织不可用。

## 10. Plugins API 正式版（GA）：企业级插件流水线治理 {#plugins-api}

2026-12-14 起，Anthropic 已面向 **Claude Enterprise** 组织正式全面开放 **Plugins API（GA）**。团队不再依赖人工在网页后台逐个点选插件，而是可以直接将 Skills、命令、Hooks 与 MCP 打包为组织插件并接入 CI/CD 发布流水线：

- **可编程管控**：支持列出组织内全部插件、发布新插件与新版本、指定成员生效版本、按人群控制访问范围；
- **安全审计与一键回滚**：可下载指定版本文件做代码审查、在接入前预检 Git Marketplace 内容；新版本出现异常时，流水线可直接将成员切回上一个稳定版本；
- **鉴权配置**：由组织主管理员在 `Organization settings → API` 创建 **Enterprise Admin API Key**，按最小权限勾选 `read:plugins`（只读查询与下载审查）与 `write:plugins`（发布、切版本、改权限）。

## 11. VS Code 集成终端排查与故障恢复 {#vscode-terminal-troubleshooting}

Claude Code 现已支持在 VS Code 中直接协助排查终端构建与命令报错（无需手动大段复制终端日志）。如果 Claude Code 自身在 VS Code 集成终端或扩展侧栏出现异常，按以下高频场景依次排查：

| 异常现象 | 常见根因 | 优先恢复方案 |
|---|---|---|
| 终端字符乱码、换行错位或重影 | VS Code 终端 GPU 加速渲染与全屏 TUI 冲突 | 在 VS Code `settings.json` 调整 `"terminal.integrated.gpuAcceleration": "off"`（或切换为 `"canvas"`）后重启终端 |
| 报错 `Could not locate the Claude CLI on PATH` 或进程秒退 | 独立 `claude` CLI 未装入全局路径，或 VS Code 未继承最新 `PATH` | 在系统终端验证 `claude --version` 可用后，**完全退出并重开 VS Code**（仅关标签页不刷新进程环境） |
| 应用 Diff 面板卡死且 `Ctrl+C` 无响应 | 终端会话渲染阻塞或扩展通信卡顿 | 新开终端通过 `claude --resume` 接回最近会话，避免丢失已有项目上下文 |
| 扩展按钮或侧栏无响应 | 扩展版本过旧或窗口状态失步 | 先更新 Claude Code 扩展，再按 `Ctrl/Cmd + Shift + P` 执行 `Developer: Reload Window` |

## 11.1 `v2.1.348–v2.1.358` 实用更新速览与兼容边界 {#recent-releases-2026-12}

近期版本新增了多项直接提升日常工作流与排障效率的能力（与雨禾 AI `ANTHROPIC_BASE_URL` 兼容边界分开标注）：

| 更新项 | 版本 | 实用说明 | 雨禾兼容端点可用性 |
| :--- | :--- | :--- | :---: |
| **Claude Opus 5.6 & Sonnet 5.6 成为默认模型** | `v2.1.354` | 新增 `claude-opus-5-6`（1M 上下文，\$4/\$20 per Mtok）与 `claude-sonnet-5-6`（1M，\$2/\$10 per Mtok）；**默认 effort 从 `medium` 起步，旧 5.5 保存的 `/effort` 与 `/autocompact` 不继承，需重新执行设置**（`settings` 中写死的模型 ID 保留，回退用 `/model claude-opus-5-5`） | 取决于上游是否上架 5.6 模型 |
| **Windows Git Bash `auto mode` 安全改进** | `v2.1.358` | 改进 `auto mode` 对未显式写出路径目标的 `rm`（如 `cd out && rm -rf *`）的检查（`v2.1.355–v2.1.357` 为稳定性与 Bug 修复） | 可用 |
| **实验性 Code Mode（以 JS 并行编排工具）** | 2026-12 文档 | 默认关闭；开启后 Claude 通过编写 JavaScript 在单步内并行调用多个工具并仅返回关键输出，减少往返上下文开销（实验特性可能变更或移除） | 按文档受版本与客户端限制 |
| **`UserPromptSubmit` 钩子 `attachments`** | `v2.1.348` | 输入新增随提示发送的图片与文档列表（含图片文件路径），便于钩子先做合规或格式检查 | 可用 |
| **`CLAUDE_CODE_RESTORE_CONFIG_FROM_BACKUP`** | `v2.1.348` | 设为开启后，`claude -p` 遇到损坏的 `~/.claude.json` 会自动从最新有效备份恢复而非直接退出 | 可用 |
| **MCP Skills 正式 GA** | `v2.1.353` | 已连接的 MCP 服务器可直接暴露自身 Skills（Pro/Max/Ultra 默认开启；Team/Enterprise 暂默认关闭，将于 `2027-01-21` 默认开启）；另 `claude -p --output-format json` 新增 `earlier_results` | 可用 |
| **`/code-review --stack`** | `v2.1.352` | 一次审查当前分支及其堆叠父分支（配 `--comment` 将每条意见发回对应 PR） | 可用 |
| **MCP 参数级权限 + `allowLocalPorts` + `pluginRedirects`** | `v2.1.352` | 细则见 [Claude Code 权限与工具安全配置](claude-code-permissions.md) | 可用 |
| **`OTEL_LOG_TOOL_NAMES`** | `v2.1.352` | 在 OpenTelemetry 事件中记录 MCP、Skill 与插件名（**不含工具输入内容**） | 可用 |
| **`ctrl+x d` 快速拒绝** | `v2.1.353` | 拒绝被拦网站或命令并直接继续下一条提示 | 可用 |
| **MCP 事件订阅（opt-in beta）& 内置 Claude Platform 插件** | `v2.1.349` | 订阅服务器事件与交互终端 API 文档搜索（可在 `/plugin` 关闭） | 仅 Pro / Max / Ultra |
| **全屏图片缩略图、链接悬停与手型光标** | `v2.1.353` | Ghostty / kitty / foot 终端增强（`CLAUDE_CODE_IMAGE_THUMBNAILS=0` 可关） | 官方标注第三方 Provider 除外 |

> 另注：`v2.1.349` 新增了 `CLAUDE_CODE_WEB_SEARCH_MODEL` 用于指定联网搜索摘要模型；`v2.1.353` 提醒 **Claude Opus 4.1 将于 2027-01-08 在 Bedrock 退役**（Vertex 已于 2026-09-14 退役），请用 `/model` 及时切换。

## 12. 推荐组合与验证清单 {#recommended-setup}

一个稳妥的项目配置组合：

1. `CLAUDE.md` 只保留技术栈、命令和全局约定；
2. `.claude/rules/` 按前端、后端和数据库分范围；
3. Skills 保存发布、排错和代码审查流程；
4. Hook 阻止确定的危险命令；
5. Subagent 完成只读安全审查；
6. MCP 只连接必要外部系统并使用最小权限。

不要一开始就把全部机制都启用。先解决一个真实重复问题，再增加一个配置。

上线前验证清单：

- [ ] `/memory` 能看到预期 `CLAUDE.md` 和 Rules；
- [ ] 新会话能正确复述项目命令；
- [ ] 路径规则只在对应目录生效；
- [ ] Skill 可按名称调用；
- [ ] Hook 在临时仓库阻止测试命令且不影响普通只读命令；
- [ ] Subagent 只能使用声明的工具；
- [ ] 配置中没有真实 Key，`git diff` 只包含预期文件。

## 13. 常见问题速查 {#troubleshooting}

| 现象 | 处理 |
|---|---|
| `CLAUDE.md` 没加载 | 用 `/memory` 检查位置和当前启动目录 |
| 多层规则冲突 | 删除重复表述，明确单一规则来源 |
| 上下文过大 | 精简 `CLAUDE.md`，改用路径 Rules 或按需 Skill |
| `/compact` 后规则像丢失 | 根 `CLAUDE.md` 会重新注入；子目录规则在再次读取该目录时加载 |
| Skill 不出现 | 检查目录、Frontmatter 和描述 |
| Hook 一直报错 | 直接用保存的 JSON 样例测试脚本，并检查可执行权限与 `jq` |
| Hook 没阻止操作 | 确认事件、matcher 和退出码；`PreToolUse` 用退出码 `2` 阻止 |
| Subagent 权限过大 | 明确 `tools` / `disallowedTools`，使用 `plan` 或默认审批 |
| `/eval-builder` 提示不可用 | 确认使用官方订阅登录（已清除 `ANTHROPIC_API_KEY`）、版本 `>= v2.1.346` 且未禁用遥测 |

## 14. 官方资料 {#references}

- [Claude Code Memory 与 CLAUDE.md](https://code.claude.com/docs/en/memory)
- [Claude Code 扩展能力总览](https://code.claude.com/docs/en/features-overview)
- [Agent Skills](https://code.claude.com/docs/en/skills)
- [Hooks Guide](https://code.claude.com/docs/en/hooks-guide) · [Hooks Reference](https://code.claude.com/docs/en/hooks)
- [Custom Subagents](https://code.claude.com/docs/en/sub-agents) · [Permissions](https://code.claude.com/docs/en/permissions)
- [Plugins API GA 公告（2026-12-14）](https://claude.com/changelog/plugins-api-is-generally-available) · [Plugins API 文档](https://platform.claude.com/docs/en/manage-claude/plugins-api)
- [Claude Code Code Mode 官方文档](https://code.claude.com/docs/en/code-mode)
- [Skills from MCP Servers GA 公告（2026-12-18）](https://claude.com/changelog/skills-from-mcp-servers-are-generally-available)
- [Claude Code Changelog（含 `/eval-builder` 与 VS Code 终端排错更新）](https://claude.com/changelog?product=claude-code)
