---
title: Claude Code 权限与工具安全配置：MCP 参数级规则、自动审批与沙箱边界
description: 结合 Claude Code v2.1.348–352 官方更新的权限与工具实战指南：MCP 参数级 deny/ask 规则语法、/auto-mode-setup、sandbox.network.allowLocalPorts、pluginRedirects、防 AI-Hulud 指令文件投毒及自定义 ANTHROPIC_BASE_URL 能力边界。
last_verified: 2026-12-19
last_updated: 2026-12-19
applies_to: Claude Code v2.1.348–v2.1.353
reading_time: 约 7 分钟
rollback_level: 低（修改 settings.json 规则即可回退）
---

# Claude Code 权限与工具安全配置：MCP 参数级规则与沙箱边界

[← 返回教程目录](../教程总目录.md)

**直接回答：** 配置 Claude Code 权限遵循**「先在空测试目录验只读，再按工具与参数细粒度放开写入和网络」**的原则。自 **`v2.1.352`** 起，你可以在 `settings.json` 中对单个 MCP 工具的特定参数编写 `deny` / `ask` 规则（例如 `mcp__github__create_pull_request(repo:acme*)`），并配合 macOS 的 `sandbox.network.allowLocalPorts` 与组织级 `pluginRedirects` 收口风险；接外部陌生仓库前务必防范 [AI-Hulud 指令文件投毒](../basics/agent-skills.md#ai-hulud-supply-chain)。

---

## 1. 推荐验证顺序（先限制再放开） {#recommended-order}

<div class="yh-steps" markdown>

1. **使用隔离测试目录**
   创建不含 `.env`、私钥与生产数据的空仓库，初始化 Git 以便随时核对 `git diff`。
2. **先验证普通文本请求**
   确认雨禾 [Anthropic Messages 兼容端点](../basics/anthropic-messages-compatibility.md)（国内 `https://api.yuhe.win` / 海外 `https://cf.yuhe.win`）可正常返回且无 401/404。
3. **只放行只读工具**
   先观察 `Read` / `Grep` / `Glob` 的读取范围，确认未越界访问用户主目录或敏感配置。
4. **逐项批准低风险写入与命令**
   对编辑与 Bash 保留确认；切勿用“模型说已经完成”替代 `git diff` 与真实测试输出。
5. **最后再接入 MCP、网络与自动审批**
   给高危 MCP 写入工具补齐参数级 `deny`/`ask` 规则后再投入日常仓库。

</div>

---

## 2. `v2.1.352` 新增：MCP 参数级权限规则 {#mcp-arg-permissions}

过去放行一个 MCP 工具往往是“全有或全无”。自 **`v2.1.352`** 起，`settings.json` 的 `permissions.ask` 与 `permissions.deny` 支持直接按**单个参数模式**限制 MCP 工具（以官方 release notes 示例语法为准）：

```json
{
  "permissions": {
    "ask": [
      "mcp__github__create_pull_request(repo:acme*)"
    ],
    "deny": [
      "mcp__github__delete_repository(*)"
    ]
  }
}
```

实用建议：

- 先针对**生产仓库、外部组织、发版/删除类参数**配 `ask` 或 `deny`；
- 升级后在测试仓库实际触发一次目标 MCP 调用，确认命中的是预期的参数规则而不是静默放行；
- **`v2.1.349` 修复**：在开启 `permissions.blockReadsOutsideWorkingDirectories` 时，Auto 模式与 Plan 模式不再对普通 shell 命令反复弹窗，由分类器裁决（但 `Read` 依然拒绝读取工作目录外文件）。

---

## 3. 沙箱、受管插件与防投毒加固 {#sandbox-and-supply-chain}

| 新能力 / 配置项 | 引入版本 / 范围 | 解决什么问题 |
| :--- | :--- | :--- |
| `sandbox.network.allowLocalPorts` | `v2.1.352`（macOS） | 允许沙箱内命令只访问指定的本机 `localhost` 端口，避免为了连本地测试服务关掉整个网络隔离 |
| `pluginRedirects` | `v2.1.352`（组织受管设置） | 企业管理员可将员工指向的第三方插件重定向至内部审查过的 marketplace 副本，同时保留启用状态与非敏感选项 |
| `CLAUDE_CONFIG_DIR` 波浪号警告 | `v2.1.352` | 当 `CLAUDE_CONFIG_DIR` 以 `~` 开头时启动会警告——它不会被自动展开，改用绝对路径防止每个项目建出一份孤立配置目录 |
| `rm` 主目录保护（Windows Git Bash） | `v2.1.348` | 拒绝直接在 Git Bash 命令中执行的删除主目录 `rm` 操作（注：脚本内间接执行仍需人工审查） |
| `/auto-mode-setup` | 近期官方交互命令 | 辅助在 `settings.json` 中整理自然语言自动审批规则；启用后仍应配合硬 `deny` 规则与沙箱 |

> ⚠️ **防 AI-Hulud 蠕虫提醒**：克隆外部陌生仓库后，切勿直接对未经审阅的 `CLAUDE.md`、`AGENTS.md`、`.claude/settings.json` Hooks 或第三方插件开启自动批准！先在纯文本编辑器或无权限只读模式下审查自动加载指令与 Hook 脚本（详见 [Agent Skills 安全与 AI-Hulud 防护](../basics/agent-skills.md#ai-hulud-supply-chain)）。

---

## 4. 自定义 API（`ANTHROPIC_BASE_URL`）与官方订阅/平台能力边界 {#custom-api-boundary}

使用 [雨禾 AI 控制台](https://www.yuhe.win/keys) 的兼容端点接入时，请分清哪些权限/能力在本地 CLI 生效，哪些仅限官方账号：

| 能力类别 | 自定义 `ANTHROPIC_BASE_URL`（雨禾 AI） | 官方 Pro / Max / Ultra / Platform |
| :--- | :---: | :---: |
| `settings.json` 权限规则、MCP 参数级 `deny`/`ask` | 可用 | 可用 |
| `sandbox.network.allowLocalPorts`（macOS）、Hooks、`CLAUDE_CODE_RESTORE_CONFIG_FROM_BACKUP` | 可用 | 可用 |
| `v2.1.349` MCP 服务器事件订阅（opt-in beta） | 不可用 | 仅 Pro / Max / Ultra |
| 内置 Claude Platform 文档搜索插件 | 不可用 | 仅 Pro / Max / Ultra 交互终端 |
| `v2.1.353` 全屏图片缩略图、链接悬停提示、手型光标 | 官方标注第三方 Provider 除外 | 仅官方路径（Ghostty/kitty/foot） |
| `/eval-builder` 历史缺陷回归评测 | 不可用（需清除 `ANTHROPIC_API_KEY`） | 仅官方订阅账号 |

---

## 5. 相关教程与官方来源 {#references}

- [Claude Code 基础接入教程](claude-code.md) · [Claude Code 进阶配置](claude-code-advanced.md)
- [Anthropic Messages 兼容性](../basics/anthropic-messages-compatibility.md) · [MCP 入门与安全配置](../basics/mcp-basics-security.md)
- [Agent Skills 与 AI-Hulud 防护](../basics/agent-skills.md#ai-hulud-supply-chain)
- [Claude Code GitHub Releases（`v2.1.348` / `v2.1.349` / `v2.1.352` / `v2.1.353`）](https://github.com/anthropics/claude-code/releases)
- [Claude Code Permissions 官方文档](https://code.claude.com/docs/en/permissions)
