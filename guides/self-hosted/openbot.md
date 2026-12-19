---
title: CopilotKit OpenBot 自托管部署教程：接入雨禾 OpenAI 兼容 API 与沙箱边界
description: 基于 CopilotKit/OpenBot（MIT 模板 + v1.2.13 官方 Helm/Docker 文档）的中文实战指南：桌面版、单容器 Docker 与 Kubernetes 三条部署路径、双许可说明、OPENAI_BASE_URL 与 COPILOTKIT_OPENAI_API 配置、/var/lib/postgresql 挂载避坑与隔离边界。
last_updated: 2026-12-19
applies_to: OpenBot v1.2.13（CopilotKit/OpenBot）
reading_time: 约 10 分钟
rollback_level: 低（停容器删测试卷即可，注意保留备份）
---

# CopilotKit OpenBot 自托管部署教程：接入 OpenAI 兼容 API 与沙箱边界

[← 返回教程目录](../教程总目录.md)

**直接回答：** CopilotKit OpenBot（[`CopilotKit/OpenBot`](https://github.com/CopilotKit/OpenBot)，官网 [open.bot](https://open.bot)）是可自托管的开源智能体工作区（**A 级原生支持第三方 OpenAI 兼容端点**），提供桌面端一键体验、单容器 Docker 镜像（`ghcr.io/copilotkit/openbot`）与 Kubernetes Helm 三条路径。通过设置 `OPENAI_BASE_URL=https://api.yuhe.win/v1`（海外 `https://cf.yuhe.win/v1`）与 `OPENAI_API_KEY`，即可把内置 Bot 统一切换到 [雨禾 AI](https://www.yuhe.win/keys)；**部署前务必分清两条边界**：① OpenBot 应用模板为 **MIT**，但记忆/治理后端 **CopilotKit Intelligence** 采用独立许可（个人本机免费、K8s 评估需试用许可、生产需商业许可）；② 单容器版**不包含 Supervisor**，所有 Bot 共用同一台浏览器/文件容器，多租户隔离需另配 Supervisor 或 Kubernetes 沙箱模式。

---

## 1. 架构与双许可说明（看清再部署） {#architecture-and-licensing}

OpenBot 由三部分组成：

1. **OpenBot 前端**：Mac / Windows 桌面客户端（Web / iOS / Android / Slack / Teams 入口见官方仓库）；
2. **OpenBot 后端（MIT 开源）**：Hono API、CopilotKit 运行时、鉴权/策略/审计、内置 LangGraph TypeScript 引擎（`agent-langgraph-ts`）以及带 Chromium 的 Bot 电脑环境；也可经 [AG-UI](../developer-integration/ag-ui.md) 接入 LangChain、Google ADK、Mastra 或 Claude Agent SDK 等外部 Agent；
3. **CopilotKit Intelligence（独立许可）**：负责持久化会话、长期记忆、Automatic Learning 与企业治理。

| 部署场景 | CopilotKit Intelligence 许可要求 | 联网说明 |
| :--- | :--- | :--- |
| **个人笔记本体验（Desktop）** | 需免费本地许可（桌面安装向导自动处理） | 首次下载、登录与每 30 天本地许可续期（`npx copilotkit@latest local renew`）需联网 |
| **Kubernetes 评估测试** | 需免费试用许可（Trial License） | 集群评估通过本地 `port-forward` 访问 |
| **团队 / Kubernetes 生产** | 需生产商业许可 | 启用团队许可后默认会安装管理代理（可通过 `--set openbot.management.enabled=false` 关闭） |

---

## 2. 三条部署路径与实测资源基线 {#deployment-paths}

### 官方单容器实测资源基线（1 个 Bot，arm64） {#resource-baseline}

| 指标 | 官方实测值 | 最低要求 | 推荐配置 |
| :--- | :--- | :--- | :--- |
| **内存** | 空闲 409 MB / 3 页后 498 MB / 快照后 548 MB | **2 GB** | **4 GB**（每多一个并发浏览器页约多 100–200 MB） |
| **vCPU** | 空闲 3–6%，渲染时突增 | **1 vCPU** | **2 vCPU** |
| **磁盘** | 镜像约 1.4 GB | **4 GB** | **8 GB**（为 `/workspace` 留空间） |

=== "路径 A：笔记本桌面版（最快上手）"

    官方提供自包含桌面应用（内嵌前端与 Docker 后端），无需手动搭 Kubernetes：

    - **macOS (Apple Silicon)**：`OpenBot-mac-arm64.dmg`
    - **macOS (Intel)**：`OpenBot-mac-x64.dmg`
    - **Windows (x64)**：`OpenBot-windows-x64-setup.exe`

    下载地址统一以 [`CopilotKit/OpenBot` README](https://github.com/CopilotKit/OpenBot#on-your-laptop) 与 [Releases](https://github.com/CopilotKit/OpenBot/releases) 为准。在引导窗口的 AI Provider 列表中选择 **Any OpenAI-compatible endpoint**，填入雨禾地址、Key 与模型 ID 即可。

    > 若改为从源码运行，Windows 用户须在 **WSL 2（Ubuntu）** 中执行仓库脚本，浏览器访问 `http://127.0.0.1:3010`。

=== "路径 B：单容器 Docker（推荐自托管试用）"

    镜像支持 `linux/amd64` 与 `linux/arm64`，内置应用、API、Bot 引擎、Chromium，并可选内置 PostgreSQL（所有服务统一走端口 `3001`）：

    1. **先准备 `.env`**（务必从仓库 `.env.example` 复制并修改，**严禁提交进 Git**）：

       ```bash
       # 生成 32 字节 base64 加密密钥（生产环境会拒绝 .env.example 中的示例值）
       openssl rand -base64 32
       ```

       必填核心变量：

       ```dotenv
       KEY_ENCRYPTION_KEY=替换为上面生成的base64密钥
       OPENBOT_SINGLE_USER=true
       # Intelligence 三件套（自托管或托管均必填）
       INTELLIGENCE_API_URL=https://你的Intelligence地址
       INTELLIGENCE_GATEWAY_WS_URL=wss://你的Intelligence网关地址
       CPK_INTELLIGENCE_API_KEY=你的Intelligence项目Key
       # 接入雨禾 AI（国内直连 api.yuhe.win；海外加速 cf.yuhe.win）
       OPENAI_BASE_URL=https://api.yuhe.win/v1
       OPENAI_API_KEY=替换为你的雨禾API_Key
       BOT_MODEL=替换为支持工具调用的模型ID
       # 如需强指定走 Chat Completions 或 Responses（详见第 3 节）
       COPILOTKIT_OPENAI_API=chat
       ```

       > 仅内网/单人评估时可留 `OPENBOT_SINGLE_USER=true`（**任何能访问 3001 的人都是管理员**，请勿直接暴露公网！）。正式共享部署需关闭单用户模式并配置 OAuth 登录（Google / Microsoft / Okta / Apple）与 TLS。

    2. **启动容器**（可用 `:v1.2.13` 等版本标签替代 `:latest` 锁版本）：

       ```bash
       docker run -d --name openbot \
         -p 127.0.0.1:3001:3001 \
         --env-file .env \
         -e EMBEDDED_POSTGRES=on \
         -v openbot-data:/var/lib/postgresql \
         ghcr.io/copilotkit/openbot:latest
       ```

    > ⚠️ **关键挂载坑点（必看）**：内置 PostgreSQL 必须挂在父目录 **`/var/lib/postgresql`**，**绝对不要挂到 `/var/lib/postgresql/data`**！在云厂商 ext4 卷下，挂载点自带的 `lost+found` 会让 `initdb` 静默失败，外部表现为容器看似启动但访问持续 502。另外容器已自带 `--disable-dev-shm-usage`，**不需要也不应调整 `/dev/shm`（`sharedMemorySize`）**。

    可选：用官方公钥校验镜像签名：

    ```bash
    cosign verify --key docs/cosign.pub --insecure-ignore-tlog=true ghcr.io/copilotkit/openbot:main
    ```

=== "路径 C：Kubernetes Helm（团队隔离部署）"

    每个 Release 发布两个 Chart（以 `v1.2.13` 为例）：

    - **`openbot-bundle-1.2.13.tgz`**：同装 OpenBot + CopilotKit Intelligence + 单 PostgreSQL（节点总请求约 3.15 vCPU + 安装 Job 约 0.4 vCPU）；
    - **`openbot-1.2.13.tgz`**：仅装 OpenBot，指向已有 Intelligence（`config.intelligence.apiUrl` / `gatewayWsUrl` / `secrets.intelligenceApiKey`）。

    如需**按人隔离电脑**（而非共享电脑），须先安装 `agent-sandbox` 控制器并设置 `openbot.computers.mode=sandbox`；具备 gVisor 环境的节点可将 `COMPUTER_RUNTIME` 设为 `runsc` 以强化内核隔离。

    ```bash
    # 评估示例（默认仅通过本地 port-forward 访问；arm64 节点需加 --set intelligence.embeddings.enabled=false）
    helm install openbot https://github.com/CopilotKit/OpenBot/releases/download/v1.2.13/openbot-bundle-1.2.13.tgz \
      --namespace openbot --create-namespace \
      --values openbot-values.yaml \
      --set openbot.computers.sharedModeAcknowledged=true \
      --set openbot.management.enabled=false \
      --timeout 15m

    kubectl -n openbot port-forward svc/openbot-server 3001:3001
    ```

---

## 3. 接入雨禾 AI 双线路与关键协议变量 {#yuhe-openai-compatible}

<div class="yh-steps" markdown>

1. **创建专用密钥并核对工具调用能力**
   在 [雨禾 AI 控制台](https://www.yuhe.win/keys) 创建 OpenBot 专用 Key，并在 [模型广场](https://www.yuhe.win/model-plaza) 选择明确支持 **Tool Calling（函数/工具调用）** 的模型 ID（不支持工具调用的条目无法驱动浏览器与文件操作）。
2. **区分三类协议覆盖变量**
   - `OPENAI_BASE_URL`：国内填 `https://api.yuhe.win/v1`，海外/代理填 `https://cf.yuhe.win/v1`；**注意此变量会切换整个部署的内置 Agent 与 `BOT_PROVIDER=openai` 的 Bot**，不是仅改单个 Bot。
   - `ANTHROPIC_BASE_URL` / `GOOGLE_GENERATIVE_AI_BASE_URL`：若使用 Anthropic 或 Gemini 原生接口，分别单独设置对应变量，不要混用 URL。
   - `OPENAI_CONTAINER_BASE_URL`：仅在使用 Docker Compose 且容器内与宿主机访问网关的地址不同时覆盖（如宿主机 `127.0.0.1` vs 容器内宿主机网关地址）。
3. **控制 Chat Completions vs Responses（`COPILOTKIT_OPENAI_API`）**
   在非 OpenAI/Azure 官方的 `OPENAI_BASE_URL` 下，内置 Bot **默认调用 `/chat/completions`**；若模型被识别为仅在 Responses API 下支持工具调用（如 `gpt-5.6` 及以上、`-pro`、`gpt-5.3-codex` 等），启动时会自动改走 `/responses` 并打印 `openai-api` 日志。显式设置：
   - `COPILOTKIT_OPENAI_API=chat`：强制全部模型走 Chat Completions；
   - `COPILOTKIT_OPENAI_API=responses`：强制全部模型走 Responses（仅在雨禾所选模型支持 Responses 时使用）。
4. **注意模型列表刷新与语音凭据不继承**
   - OpenBot 会向 `GET <OPENAI_BASE_URL>/models` 拉取模型清单（启动时及每 6 小时后台刷新；设 `OPENBOT_MODEL_CAPABILITIES_URL=off` 可关闭外查 `models.dev`）。
   - **语音听写（`TRANSCRIPTION_PROVIDER=openai-compatible`）和实时语音（`VOICE_API_KEY`）不会自动继承 `OPENAI_BASE_URL` 与 `OPENAI_API_KEY`**，如需启用须显式单独配置。

</div>

---

## 4. 首次验收与安全边界核查 {#verification-and-security}

1. **验证雨禾端到端连通（先跑最小请求）**：

   === "macOS / Linux（Bash / zsh）"

       ```bash
       printf 'YUHE_API_KEY: ' >&2
       IFS= read -rs YUHE_API_KEY
       printf '\n' >&2
       printf 'Authorization: Bearer %s\n' "$YUHE_API_KEY" | \
         curl -sS https://api.yuhe.win/v1/models -H @- | head -c 400
       unset YUHE_API_KEY
       ```

   === "Windows（PowerShell 5.1 / 7+）"

       ```powershell
       $secKey = Read-Host "YUHE_API_KEY" -AsSecureString
       $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secKey)
       try {
         $key = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
         "Authorization: Bearer $key" | curl.exe -sS https://api.yuhe.win/v1/models -H "@-"
       } finally {
         [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
       }
       ```

2. **在 OpenBot 界面按风险递增验收**：
   - 打开 `http://127.0.0.1:3001/bot`，发送只读浏览器任务（例如打开公开网页并提取标题）；
   - 打开 `/admin/audit` 确认每次浏览器/文件工具调用都有审计记录；
   - 打开 `/admin/boundaries` 新增一条拒绝规则后重试同操作，确认策略生效。

3. **看清隔离与默认管理项红线**：
   - 单容器镜像**未内置 Supervisor**，默认所有 Bot 共享一台电脑与文件系统（适合个人或相互信任的小团队，不适合多租户互不信任场景）；
   - 切勿在未配 OAuth 与 TLS 的情况下把 `OPENBOT_SINGLE_USER=true` 暴露到公网；
   - `AGENT_COMPUTER_ALLOW_PRIVATE_HOSTS` 仅限本地开发，在 `NODE_ENV=production` 下会被拒绝；
   - 自 `1.2.14` 起 `Report a bug` 默认发往 CopilotKit（设 `OPENBOT_BUG_REPORTS=off` 可关），每日 GitHub 版本检查可通过 `OPENBOT_UPDATE_CHECK=off` 关闭。

---

## 5. 常见问题与清理回滚 {#troubleshooting}

| 现象 | 常见根因 | 修复方式 |
| :--- | :--- | :--- |
| 启动直接退出并点名某变量 | 缺少 `DATABASE_URL`、`KEY_ENCRYPTION_KEY` 或 Intelligence 三件套，或用了示例加密密钥 | 用 `openssl rand -base64 32` 生成真实密钥，补齐 `.env` 必填项 |
| 容器显示 running 但网页返回 502 | 把卷挂载到了 `/var/lib/postgresql/data`，`lost+found` 阻断 `initdb` | 改为挂载父目录 `-v openbot-data:/var/lib/postgresql` 后重建容器 |
| 外部数据库迁移报 `must be owner of extension vector` | 管理员预先手动启用了 `vector` 扩展 | 交由 `DATABASE_URL` 对应数据库角色自动创建/迁移扩展（不要提前以超管建扩展） |
| Bot 只能聊天、不能操作浏览器/文件 | 模型不支持工具调用，或误把不支持 Responses 的模型走成 `/responses` | 检查 `/models` 与雨禾模型能力，或显式设 `COPILOTKIT_OPENAI_API=chat` |
| 报 `intelligence-entitlement-not-ready` | 自托管 Intelligence 未配置有效许可 | 检查 `COPILOTKIT_LICENSE_TOKEN` 是否有效未过期 |

**回滚/清理**：停止并删除容器 `docker rm -f openbot`，如需彻底清除本地测试数据再执行 `docker volume rm openbot-data`，并到 [雨禾 AI 控制台](https://www.yuhe.win/keys) 撤销测试 Key。

---

## 6. 官方来源 {#official-sources}

- [`CopilotKit/OpenBot` GitHub 仓库（MIT 模板）](https://github.com/CopilotKit/OpenBot)
- [OpenBot `docs/configuration.md`（OpenAI 兼容网关与环境变量）](https://github.com/CopilotKit/OpenBot/blob/main/docs/configuration.md)
- [OpenBot `docs/deployment.md`（单容器部署、资源实测与签名验证）](https://github.com/CopilotKit/OpenBot/blob/main/docs/deployment.md)
- [OpenBot 官方网站](https://open.bot)
- 相关协议与工具：[AG-UI 1.0](../developer-integration/ag-ui.md) · [MCP 入门与安全配置](../basics/mcp-basics-security.md) · [LiteLLM Proxy](../self-hosted/litellm-proxy.md)
