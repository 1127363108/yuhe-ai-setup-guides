---
title: Perplexity CLI（perplexity）与 Search API CLI（pplx）配置与选型教程
description: 区分 Perplexity 官方两款同名易混终端工具：订阅制编程代理 perplexity（perplexityai/perplexity）与 API Key 检索工具 pplx（perplexityai/perplexity-cli v0.2.3），说明平台限制、自定义端点边界与 MCP 导入。
last_updated: 2026-12-24
applies_to: perplexity（含 Windows 桌面与 CLI）/ pplx v0.2.3
reading_time: 7 分钟
rollback_level: 直接卸载二进制与本地凭证文件即可
---

# Perplexity CLI（`perplexity`）与 Search API CLI（`pplx`）配置与选型教程

[← 返回教程目录](../教程总目录.md)

> ⚠️ **先看清兼容性边界（不能直连第三方兼容端点）**：Perplexity 官方发布了**两款完全独立、凭证互不通用**的命令行工具——`perplexity`（Perplexity Computer / *Perplexity for Engineering* 终端代理，绑定 **Pro / Max / Enterprise 订阅**）和 `pplx`（Search API JSON 检索工具，绑定 **`PERPLEXITY_API_KEY`**）。**两者目前均不支持填入自定义 OpenAI / Anthropic `Base URL`，因此不能直接对接雨禾 AI 或其他第三方中转站。** 如果你需要使用自定义兼容端点运行终端编程代理，请直接查看 [Claude Code](claude-code.md)、[Codex CLI](codex-cli.md)、[OpenCode](opencode.md) 或 [WorkBuddy / CodeBuddy 5.0](workbuddy-code.md)。

**直接回答：想在终端里调用 Perplexity Computer 跑长任务并连接多台远程开发机，装 `perplexity`（`perplexityai/perplexity`，走订阅登录）；想在脚本或 Claude Code / Codex 等 Agent 里把实时网页搜索结果作为 JSON 管道输入，装 `pplx`（`perplexityai/perplexity-cli` `v0.2.3`，走 `PERPLEXITY_API_KEY`）。** 两款工具可以共存，但账号登录态与计费额度完全分开。

## 1. 一张表分清 `perplexity` 与 `pplx` {#compare-two-clis}

很多读者容易把两款仓库混为一谈（甚至误以为 `pplx` 也走订阅登录），对照官方 README 的准确区别如下：

| 对比项 | `perplexity`（Perplexity CLI / Computer） | `pplx`（Search API CLI） |
| :--- | :--- | :--- |
| **官方仓库** | [`perplexityai/perplexity`](https://github.com/perplexityai/perplexity)（仅含文档与 Issue，二进制闭源） | [`perplexityai/perplexity-cli`](https://github.com/perplexityai/perplexity-cli)（最新 `v0.2.3`） |
| **核心用途** | 终端启动、跟踪与接管 Perplexity Computer 会话（编码、研究、自动化、跨设备） | 把 Perplexity Search API 封装为 stdout JSON（搜索与网页片段抽取） |
| **登录与凭证** | `perplexity login`（Perplexity 账号完整登录；**不使用** `PERPLEXITY_API_KEY`） | `export PERPLEXITY_API_KEY=...` 或 `pplx auth login` |
| **计费方式** | 消耗 **Pro / Max / Enterprise 订阅**中的 Computer 额度 | 消耗 **API 组织额度**（按 API 计费） |
| **支持平台** | macOS（Apple Silicon / Intel）、Linux（`x86_64` / `arm64`） | macOS（Apple Silicon）、Linux（`x86_64` / `arm64`） |
| **自定义 Base URL** | **不支持** | **不支持** |

## 2. 安装与上手：`perplexity`（订阅制 Computer CLI） {#perplexity-computer-cli}

<div class="yh-steps" markdown>

1. **安装官方二进制（macOS / Linux）**

   建议先审阅脚本再执行：

   ```bash
   curl -fsSL https://releases.perplexity.ai/install.sh -o perplexity-install.sh
   less perplexity-install.sh
   sh perplexity-install.sh
   # 不希望修改 shell 启动文件时可加：--no-modify-path 或 PERPLEXITY_NO_MODIFY_PATH=1
   ```

   默认安装在 `~/.local/bin/perplexity`。若设备连接后台驻留运行，CLI 约每小时检查并自动更新；如需关闭可执行 `perplexity update --auto-update off`。

2. **登录账号与查看状态**

   ```bash
   perplexity login
   perplexity account status
   ```

   无界面单次执行（适合脚本或 CI）：

   ```bash
   perplexity computer exec "总结这个仓库的架构并说明如何运行测试"
   ```

3. **把本机或远程服务器接入 Connected Devices**

   Agent 推理运行在 Perplexity 云端，但 Shell 与文件工具可以执行在你连接的本机、Linux 工作站或 GPU 服务器上：

   ```bash
   perplexity connect --name build-server -C /srv/app
   perplexity device status
   # 需要断开时执行：
   perplexity device disconnect
   ```

   切换策略可通过 `perplexity device edit --switch-mode automatic|ask|never` 控制；交互会话内用 `/devices` 在本机、远程设备与云端之间切换。

</div>

### 从 Claude Code / Codex 导入 MCP 与远程限制 {#perplexity-mcp-import}

`perplexity` 支持预览并导入已有配置中的 MCP 服务（来源包括 `~/.claude.json`、经批准的 `.mcp.json` 与 `~/.codex/config.toml`）：

```bash
perplexity computer import --only mcp --dry-run
perplexity computer import --only mcp
```

但需注意一条关键限制：**自定义 MCP 连接器只支持远程 `https://`（Streamable HTTP 或 SSE），不支持本地 `stdio` MCP Server**。手动添加远程自定义连接器示例：

```bash
perplexity computer connectors create "Issue tracker" \
  --url https://mcp.example.com/mcp --auth api-key
```

> 📝 **说明**：`perplexity doctor` 输出会自动省略 Token 和 Key 并缩短邮箱与家目录路径，但**仍可能暴露设备名与目录结构**；在公开 Issue 粘贴前务必人工检查脱敏。

## 3. 安装与上手：`pplx`（API Key 搜索 CLI，`v0.2.3`） {#pplx-search-cli}

如果你在自己的 Claude Code、Codex CLI、OpenCode 或雨禾 AI 驱动的 Agent 中只缺一个结构化网页检索命令行工具，`pplx` 反而更实用：

<div class="yh-steps" markdown>

1. **安装并自动校验 SHA-256**

   ```bash
   curl -fsSL https://github.com/perplexityai/perplexity-cli/releases/latest/download/install.sh | sh
   ```

   默认落盘 `~/.local/bin/pplx`（可通过 `PPLX_INSTALL_PATH` 修改）。更新使用 `pplx update`（先检查可加 `--check`）。

2. **配置 `PERPLEXITY_API_KEY`（环境变量优先级高于 `auth login`）**

   在 [Perplexity API 控制台](https://www.perplexity.ai/account/api) 创建 Key 后交互写入（避免密钥留在 Shell 历史）：

   ```bash
   pplx auth login
   ```

   或在临时会话中通过环境变量传入 `PERPLEXITY_API_KEY`。

3. **执行搜索与网页片段抽取（全 JSON stdout）**

   ```bash
   # 网页搜索（输出 { hits: [...], total }）
   pplx search web "rust async runtimes" -n 5 --domains wikipedia.org,arxiv.org

   # 从最多 50 个 URL 精准抽取与查询相关的片段（需 v0.2.3+）
   pplx content snippets "rust async runtimes" https://tokio.rs https://docs.rs/smol \
     --max-tokens 256 --max-tokens-per-page 128
   ```

   注意：**`--recency-filter` 不能与 `--published-after-date` / `--published-before-date` 同时使用**；批量 `content snippets` 即使部分网页失败也可能返回退出码 `0`，脚本务必检查每条结果中的 `error` 字段。旧命令 `content fetch` 已废弃，请改用 `content snippets`。

</div>

## 4. 卸载与凭证清理 {#uninstall}

- 卸载 `pplx`：

  ```bash
  rm -f ~/.local/bin/pplx ~/.config/pplx/pplx-receipt.json
  # 如曾执行 pplx auth login，一并删除对应凭证文件：
  # Linux: ~/.config/perplexity/credentials.json
  # macOS: ~/Library/Application Support/perplexity/credentials.json
  ```

- 卸载 `perplexity` 前先执行 `perplexity device disconnect` 断开远程连接，再按官方安装文档移除 `~/.local/bin/perplexity` 与本地账号会话。

> 📝 **2026-12 平台更新注记**：Perplexity for Engineering 已登陆 **Windows**（桌面应用与 CLI 可同会话切换前沿模型，并支持导入 Claude Code / Codex 的聊天记录、技能与远程 MCP）；`pplx` / `pplx fast` Search API 近期同步迭代。上述更新仍遵循“各自独立账号/API Key、不支持自定义第三方 Base URL”边界。

## 5. 官方资料与可接自定义端点的替代方案 {#references}

- [Perplexity CLI（`perplexity`）官方文档仓库](https://github.com/perplexityai/perplexity)
- [Perplexity for Engineering 产品页](https://www.perplexity.ai/hub/solutions/engineering)
- [Search API CLI（`pplx`）仓库与发行版](https://github.com/perplexityai/perplexity-cli)
- [Perplexity Search API CLI 官方文档](https://docs.perplexity.ai/docs/cli/overview)
- 支持接入雨禾 AI（国内直连 `https://api.yuhe.win` / 海外加速 `https://cf.yuhe.win`）的编程代理：[Claude Code](claude-code.md) · [Codex CLI](codex-cli.md) · [OpenCode](opencode.md) · [WorkBuddy / CodeBuddy 5.0](workbuddy-code.md)
