---
title: OpenGuardrail 自托管部署与 MCP 证据门禁教程（v1alpha1 预览）
description: 基于 alibaba/open-guardrail（Apache-2.0，Go 1.27+）源码与官方文档，覆盖开发预览边界、源码构建、Scenario Pack、Claude Code/Codex PreToolUse Hook、MCP 代理与证据真实性限制。
last_updated: 2026-12-19
applies_to: v0.1.0-alpha.1 / main（v1alpha1 预览）
reading_time: 8 分钟
rollback_level: 仅增删本地 Hook / 代理配置（随时可卸载）
---

# OpenGuardrail 自托管部署与 MCP 证据门禁教程

[← 返回教程目录](../教程总目录.md)

> ⚠️ **开发预览提醒**：截至 `2026-12-19`，`alibaba/open-guardrail` 的公开 GitHub Release 仍为预发布版本 **`v0.1.0-alpha.1`（`2026-11-12`）**，`main` 分支文档已开始准备 `v0.1.0-beta.1` 升级说明，HTTP API 协议仍处于 **`v1alpha1`** 预览阶段（接口、CLI、策略字段与存储格式均可能调整）。**请勿直接将其视为生产安全唯一防线**，也不要把无鉴权的默认控制台暴露到公网。

> 📝 **说明**：OpenGuardrail 是与模型供应商解耦的 Go 核心服务，它**不接管**你的模型 API 请求，也不需要修改雨禾 AI 的 `Base URL` 或 `API Key`。搭配 Claude Code、Codex CLI 或 Cline 等已接入雨禾 AI（国内直连 `https://api.yuhe.win` / 海外加速 `https://cf.yuhe.win`，可在 [雨禾 AI 控制台](https://www.yuhe.win/keys) 管理分组 Key）的客户端时，OpenGuardrail 只负责在高风险命令或 MCP 工具调用前做证据门禁校验。

**直接回答：OpenGuardrail（`alibaba/open-guardrail`，Apache-2.0）是一个面向 AI Agent 高风险动作的“证据门禁”自托管服务，用结构化检查和限时 `ALLOW`/`DENY` 决策替代单纯的系统提示词提醒。** 它通过 `guardrailctl hook` 拦截 Claude Code / Codex CLI 的 `PreToolUse` 命令，或通过 `guardrailctl mcp` 包装本地 stdio MCP 工具；但**当前公开版本仅校验“提交结构、策略版本与目标参数匹配”，并不验证提交证据本身是否真实**，也不能替代操作系统级沙箱。

## 1. 核心定位与必须了解的边界 {#overview-and-boundaries}

传统做法要么靠 System Prompt 嘱咐模型“别删库”，要么靠正则黑名单拦截危险字符串。OpenGuardrail 的做法是：**动作提案方 → 独立只读评估器提交结构化证据 → 门禁核心给出带过期时间的 `ALLOW`/`DENY` 决策 → 执行侧核验 Run ID 与参数摘要后放行**。

在引入之前，先看清官方文档明确列出的四条边界：

| 维度 | 当前实际能力 | 明确不提供的保证 |
| :--- | :--- | :--- |
| **证据校验** | 冻结策略版本与 `changeSet` 上下文，核对 Run 状态（`FINISHED` / `PASS` / `ALLOW`）、参数摘要与 `decisionExpiresAt` | **不独立核验提交证据的真实性**；若评估器本身被绕过或伪造了证据字段，门禁无法凭空识破 |
| **隔离层级** | 帮团队抓模型盲区、自我合理化和误操作，留下完整审计记录 | **不是操作系统级沙箱**；对与当前用户同权限运行的恶意 Shell/PTY 进程没有硬隔离 |
| **拦截范围** | 仅覆盖接入了 Hook 或 MCP 代理的通道（用 `guardrailctl hook doctor` 查看覆盖率） | 不会拦截人在终端手动敲的命令或 IDE 按钮操作；`ALLOW` 也不等于赋予业务系统权限 |
| **管理面鉴权** | 单机 SQLite / PostgreSQL 部署，默认控制台监听 `http://127.0.0.1:8080` | **默认控制台和管理 API 无认证**；凡能连到端口的客户端都可操作，多人共享须前置受信内网或鉴权反向代理 |

> 💡 **提示**：如果你真正需要的是隔离执行环境而非动作审批门禁，应搭配容器、虚拟机或专用微虚拟机沙箱一起使用，参见 [Modal Sandboxes](../developer-integration/modal-sandboxes.md) 与 [E2B 代码沙箱](../developer-integration/e2b.md)。

## 2. 安装或源码构建 {#install-or-build}

官方提示旧版预发布包（如 `v0.1.0-alpha.1`）**不含完整插件集**（`guardrailctl-hook`、`guardrailctl-pack`、`guardrailctl-mcp` 与内置 `registry`）。若你想完整体验 Hook 与 MCP 代理，建议直接用 **`Go 1.27.5+`**（见仓库 `go.mod`）从源码构建全套二进制：

<div class="yh-steps" markdown>

1. **检查 Go 版本并克隆仓库构建**

   ```bash
   go version
   git clone https://github.com/alibaba/open-guardrail.git
   cd open-guardrail
   make build
   export PATH="$PWD/bin:$PATH"
   guardrailctl --client-version
   ```

   如果下载了原生压缩包（macOS/Linux `arm64`/`amd64`），也务必运行 `guardrailctl --client-version` 检查离线插件版本是否一致。

2. **按需查看官方安装脚本（仅试玩预发布二进制时）**

   先下载到临时目录审阅脚本内容，再决定是否执行：

   ```bash
   (
     cd "$(mktemp -d)" || exit 1
     curl -fsSL https://alibaba.github.io/open-guardrail/install.sh -o install.sh || exit 1
     less install.sh
     # 审阅无误后再取消注释运行，例如固定到已发布标签：
     # sh install.sh v0.1.0-alpha.1
   )
   ```

   脚本默认将程序放入 `~/.local/share/open-guardrail/`，并在 `~/.local/bin` 创建软链，不要求 `sudo` 或后台常驻服务。

</div>

## 3. 两种最快上手方式 {#quickstart-modes}

### 方式 A：项目级直接命令门禁（无需 Git / `ocr`） {#direct-hook-guard}

最适合先在测试仓库验证一条高风险命令拦截流程：

```bash
cd /path/to/test-repo
guardrailctl hook add --command 'artifact promote' --spec ./examples/policies/artifact-check.yaml
guardrailctl hook check --command 'artifact promote --env staging'
```

### 方式 B：内置 Scenario Pack（`ocr-push-gate`） {#scenario-pack-ocr}

如果希望在 Claude Code 或 Codex CLI 执行 `git push` 前触发独立代码审查，需要提前安装 `open-code-review`（`ocr`）`1.14.8+`：

```bash
cd /path/to/test-repo
guardrailctl pack install ocr-push-gate --agent all --scope project
guardrailctl hook doctor --agent all --scope project
```

这会启动本地 SQLite 后端，并分别写入项目级非破坏性 `PreToolUse` 配置（Claude Code 为 `.claude/settings.json`，Codex CLI 为 `.codex/hooks.json`；Codex 需在 `/hooks` 中手动审阅信任一次），同时生成 `.guardrail/specs/ocr-push-gate.yaml`。

编辑 `.guardrail/specs/ocr-push-gate.yaml` 中的 `spec.instructions` 后，务必同步冻结规则：

```bash
guardrailctl hook eval
```

规则变更会自动让旧审批失效；历史 `Run` 仍保留当时生效的规则文本。普通命令直接透传，不产生 HTTP 开销。不需要时可一键卸载：

```bash
guardrailctl hook uninstall --agent all
```

## 4. 包装本地 stdio MCP Server {#mcp-proxy}

`guardrailctl mcp` 会调用 `guardrailctl-mcp` 插件包裹下游 stdio MCP Server（支持最大 `16 MiB` 换行分隔 JSON-RPC 2.0 帧，拒绝重复键与非法 UTF-8）：

- **单工具快速试跑**（未匹配工具离线直通，匹配工具自动拉起本地受管服务并要求携带 `_guardrail_run_id` 复试，代理会剥离该票据后转发，且**从不缓存**放行结果）：

  ```bash
  guardrailctl mcp --tool promote_artifact --spec ./examples/policies/artifact-check.yaml \
    -- /absolute/path/to/artifact-mcp
  ```

- **多规则 / 远程服务模式**（需先启动服务并创建 Scene）：

  ```bash
  open-guardrail serve
  guardrailctl scene create --server http://127.0.0.1:8080 \
    --key db-write-guard --name db-write-guard \
    --spec integrations/mcp-proxy/db-write-guard.yaml

  guardrailctl mcp \
    --config integrations/mcp-proxy/example-policy.yaml \
    --server http://127.0.0.1:8080 -- /absolute/path/to/your-mcp-server arg1
  ```

接入 Cursor（`.cursor/mcp.json`）、Claude Code（`.mcp.json`）或 Cline 时，只需把原来的 `command` 替换为 `guardrailctl` 的绝对路径，并把原 MCP 服务命令放到 `--` 之后。

> ⚠️ **警告**：代理收到客户端 `stdin EOF` 后只会等待 `1 秒` 收尾下游响应，然后关闭子进程；客户端脚本请保持 `stdin` 开启直到读取完所有待返回结果。

## 5. 与现有权限与安全体系怎么搭配 {#pairing-with-others}

- 先做好客户端自身权限边界：[Claude Code 权限与工具](../coding-tools/claude-code-permissions.md) 与 [MCP 入门与安全配置](../basics/mcp-basics-security.md)；
- 再在关键不可逆动作（发布产物、数据库变更、推主分支）上叠加 OpenGuardrail 的自然语言 Spec 与审计记录；
- 若部署为共享服务，务必在 `open-guardrail serve` 前加 TLS 与统一认证反向代理，并定期备份 SQLite 或 PostgreSQL 数据。

## 6. 常见问题与验收清单 {#troubleshooting-and-checklist}

| 现象 | 原因与处理 |
| :--- | :--- |
| 提示缺少 `guardrailctl-mcp` / `guardrailctl-pack` | 旧版 `v0.1.0-alpha.1` 原生包未包含完整插件；改用 Go `1.27.5+` 执行 `make build` 或拉取包含全插件的最新发行包，再用 `guardrailctl --client-version` 校验 |
| Codex CLI 没触发 Hook | 安装后需在 Codex 内打开 `/hooks` 审阅并信任新加入的 `.codex/hooks.json` |
| 修改 Spec 后仍被旧结果拦截或放行 | 修改 `.guardrail/specs/*.yaml` 后须运行 `guardrailctl hook eval` 同步并冻结新版本 |
| 同网段他人能直接打开 Web 控制台 | 默认控制台无认证；仅绑定 `127.0.0.1:8080`，远程访问必须经鉴权反向代理或内网隔离 |

最小验收清单：

- [ ] `guardrailctl --client-version` 插件版本一致；
- [ ] 普通只读命令 / 未命中 MCP 工具可离线直通；
- [ ] 命中受保护工具时首次调用被拦截，返回冻结的检查要求与提交指引；
- [ ] 服务仅监听回环地址 `127.0.0.1:8080`，或已前置鉴权反向代理；
- [ ] 团队知晓“门禁不验证证据真伪、非 OS 沙箱、仍属 `v1alpha1` 预览”。

## 7. 官方资料与延伸阅读 {#references}

- [OpenGuardrail GitHub 仓库（`alibaba/open-guardrail`，Apache-2.0）](https://github.com/alibaba/open-guardrail)
- [OpenGuardrail MCP Proxy 文档](https://github.com/alibaba/open-guardrail/blob/main/integrations/mcp-proxy/README.md)
- [OpenGuardrail 原生安装说明](https://github.com/alibaba/open-guardrail/blob/main/docs/native-install.md)
- [Claude Code 权限与工具](../coding-tools/claude-code-permissions.md) · [MCP 入门与安全配置](../basics/mcp-basics-security.md) · [API Key 安全与轮换](../basics/api-key-security-rotation.md)
