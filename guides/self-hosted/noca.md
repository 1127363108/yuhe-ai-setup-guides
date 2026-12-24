---
title: NVIDIA NOCA 电脑操控智能体安全研究框架安装与双端点配置教程
description: 覆盖 NVIDIA 开源实验性安全研究框架 NOCA（NVIDIA/NOCA）架构与边界、macOS/Linux/WSL2 环境准备、宿主机 Router 凭据隔离、planner/executor 双 OpenAI 兼容端点配置与最小只读截屏实验。
last_verified: 2026-12-24
last_updated: 2026-12-24
applies_to: NVIDIA NOCA（v0.0.1，开源实验性研究框架）
reading_time: 约 11 分钟
rollback_level: 中（删除测试沙箱与 Multipass 目标 VM，清理本地 Router 路由）
---

# NVIDIA NOCA 电脑操控智能体安全研究框架配置教程

[← 返回教程目录](../教程总目录.md)

> ⚠️ **定位警示｜开源实验性安全研究框架（非日常生产办公工具）**：NVIDIA 官方在仓库首屏明确将 **NOCA（NVIDIA Open Computer Agent）** 定义为**供研究人员评估安全电脑操控（Computer Use）管控机制的实验性工具包**（Apache-2.0，当前公开版本 `v0.0.1`）。它依赖 Docker、Cosign、NVIDIA OpenShell 沙箱以及独立的 Ubuntu 桌面目标机（Multipass VM 或已有 X11 桌面主机），**不适合替代常规桌面自动化或开箱办公助手**；其中多项管控机制仅在 NOCA 原生编排环境下生效。

> 📝 **说明**：NOCA 不内置任何模型权重，需接入支持 Chat Completions、强制工具调用且具备视觉（截图）能力的 OpenAI 兼容服务端点。还没有测试 Key 时，可前往 [雨禾 AI 控制台](https://www.yuhe.win/keys) 创建低额度隔离测试 Key（国内直连 `https://api.yuhe.win/v1` / 海外加速 `https://cf.yuhe.win/v1`），并在 [模型广场](https://www.yuhe.win/model-plaza) 选择支持视觉与工具调用的模型 ID。

**直接回答：NVIDIA NOCA（`NVIDIA/NOCA`）通过“宿主机 Go CLI + Router 凭据隔离 + NVIDIA OpenShell 智能体沙箱 + 独立桌面目标机（VM Controllers）”的四段隔离架构，让模型 API Key 永远不进入智能体沙箱，并允许为规划角色（`planner`，同时复用于评估角色 `assessor`）与执行角色（`executor`）分别配置不同的 OpenAI 兼容端点。首次上手应按“装前置依赖 → 配宿主机 Router → 建目标 VM → 建并关联沙箱 → 跑只读截屏任务”五步验证。**

## 1. 架构、凭据隔离与双角色端点设计 {#architecture}

NOCA 把“会看屏幕和点鼠标的 Agent”与“存放 API Key 的宿主机”物理拆开：

1. **宿主机 Go CLI 与 Router**：由你运行 `noca` 命令。Router 跑在宿主机上代理所有模型请求，**模型提供商 API Key 加密存放在宿主机操作系统密钥库中**（Linux/WSL2 用 Secret Service 或 `systemd-creds`，配置与日志只记录形如 `ncu1:...` 的不透明引用），绝不传入容器环境变量或沙箱文件系统。
2. **OpenShell 智能体沙箱**：承载 Python Agent（镜像 `ghcr.io/nvidia/noca`），受网络与文件系统运行时策略约束，只能通过宿主机 Router 调用模型、通过 HTTPS 调用唯一绑定的目标机控制器。
3. **独立目标桌面机（VM Controllers）**：运行在独立 Multipass Ubuntu 24.04 桌面虚拟机（或 WSL2 下经 SSH 注册的独立 X11 Ubuntu 桌面主机，开放 `8000`/`8001`/`8002` 控制器端口）上，提供屏幕、浏览器与终端受控 API。
4. **双角色 OpenAI 兼容端点**：官方设计允许 **`noca/planning`（规划角色 `planner`，同时复用于 `assessor` 评估角色）** 与 **`noca/general`（执行角色 `executor`，必须支持视觉截图输入）** 分别指向不同的 OpenAI 兼容模型或端点（如果同一视觉模型同时满足 Chat Completions、强制工具调用与截图输入，两条路由也可指向同一个模型）。

## 2. 宿主机前置环境准备 {#prerequisites}

| 运行平台 | 前置依赖 | 目标机方案 |
| :--- | :--- | :--- |
| **macOS** | `docker`、`colima`、`cosign`、`multipass`（`export DOCKER_HOST="unix://$HOME/.colima/default/docker.sock"`） | 自动由 `noca vm create` 创建 Multipass Ubuntu 24.04 桌面 |
| **Linux** | Docker Engine、`cosign`、`lsof`、`curl`、`tar`、`sha256sum`、`multipass`（`export DOCKER_HOST="unix:///var/run/docker.sock"`） | 自动由 `noca vm create` 创建 Multipass Ubuntu 24.04 桌面 |
| **Windows (WSL2)** | 在 Ubuntu WSL2 内安装 Docker、`cosign`、`lsof`、`curl`、`tar`、`sha256sum`，并确认 `ps -p 1 -o comm=` 输出 `systemd` | **不支持在 WSL2 内建 Multipass**；需准备一台独立的 SSH 可达 X11 Ubuntu 桌面机，经 `noca vm add`（`byovm` 模式）注册，且目标机 `8000/8001/8002` 端口可达 |

## 3. 安装 NOCA CLI 与凭据后端 {#install-cli}

保持在同一终端中固定发布标签（确保 CLI、签名控制器与 Agent 镜像版本一致；当前公开示例标签为 `v0.0.1`）：

```bash
NOCA_TAG=v0.0.1
curl -fsSL "https://github.com/NVIDIA/NOCA/releases/download/$NOCA_TAG/install.sh" | NOCA_INSTALL_VERSION="$NOCA_TAG" sh
export PATH="$HOME/.local/bin:$PATH"
noca version
```

**仅 Linux 与 WSL2 需额外配置宿主机凭据后端**（macOS 跳过此步；WSL2 使用 Linux 凭据后端而非 Windows Credential Manager）：

```bash
# 桌面环境用 secret-service，无头环境用 systemd
noca credentials configure --backend systemd
noca credentials doctor
```

## 4. 配置宿主机 Router 与双角色模型路由 {#configure-router}

下面以自定义 OpenAI 兼容端点（例如雨禾中转或 NVIDIA 官方端点 `https://integrate.api.nvidia.com`）为例，演示如何录入 API Key 并配置 `noca/planning`（规划+评估）与 `noca/general`（视觉执行）两条路由：

```bash
# 1. 安全读入 API Key（不回显、不写入 shell 历史）
printf '输入模型 API Key: '
IFS= read -rs NOCA_UPSTREAM_KEY
echo
export NOCA_UPSTREAM_KEY

# 2. 分别指定规划模型 ID 与支持视觉截图的通用执行模型 ID
printf 'Planning 模型 ID: '
IFS= read -r PLANNING_MODEL
printf 'Vision-capable General 模型 ID: '
IFS= read -r GENERAL_MODEL

# 3. 创建 Provider 并注册双角色路由（--base-url 与 --type 按实际兼容接口调整）
# 示例以官方 --type openai / nvidia 流程为准，请先执行 noca router provider create --help 核对当前版本支持的 --type 值
noca router provider create --name custom-relay --type openai \
  --base-url https://api.yuhe.win/v1 --api-key-env NOCA_UPSTREAM_KEY
noca router route add --alias noca/planning --provider custom-relay \
  --model "$PLANNING_MODEL" --timeout 600
noca router route add --alias noca/general --provider custom-relay \
  --model "$GENERAL_MODEL" --timeout 600

# 4. 启动宿主机 Router 并核验状态
noca router start
noca router status
noca router route list
```

> 📝 **官方原样参考**：若使用 NVIDIA 官方目录，命令为 `--type nvidia --base-url https://integrate.api.nvidia.com --from-existing`（读取 `NVIDIA_API_KEY`）；且切记 `api_key_ref` 与 `api_key_env` 在配置中互斥，不要把密钥明文写进命令行参数。

## 5. 创建目标机、关联沙箱并运行首个只读实验 {#run-experiment}

### 5.1 准备桌面目标机 {#create-target-vm}

=== "macOS / Linux（Multipass 自动建机）"

    ```bash
    noca vm create --service-tag "$NOCA_TAG"
    noca vm list
    ```

=== "Windows WSL2（注册已有 X11 Ubuntu 桌面）"

    ```bash
    # 按交互提示选择 byovm 并输入目标桌面 SSH 地址、端口与账号
    noca vm add --service-tag "$NOCA_TAG"
    noca vm list
    ```

从 `noca vm list` 复制目标机名称并验收控制器服务：

```bash
printf '输入目标机名称: '
IFS= read -r TARGET_VM
noca vm test "$TARGET_VM"
noca vm services status "$TARGET_VM"
```

### 5.2 创建 OpenShell 沙箱并打通 Router 探测 {#create-sandbox}

```bash
noca sandbox create --name docs-native --base-tag "$NOCA_TAG" --pull-policy always
noca sandbox link docs-native "$TARGET_VM"
noca sandbox info docs-native
noca router probe docs-native
```

### 5.3 启动最小只读截屏任务 {#start-readonly-task}

首次实验严禁让 Agent 点击或修改系统，只要求其截屏并描述画面：

```bash
noca task start docs-native --task-id docs-screenshot-1 \
  --query 'Take a screenshot of the current desktop and describe what is visible. Do not interact with applications or change files on the target.'

# 轮询任务状态与审计事件轨迹
noca task status docs-native --task-id docs-screenshot-1
noca task events docs-native --task-id docs-screenshot-1 --limit 100
```

## 6. 安全边界与不可逾越的红线 {#security-boundaries}

- **凭据严禁穿透沙箱**：绝对不要把宿主机凭据库目录（`~/.noca`）或 `noca` 可执行文件挂载进 Agent 沙箱；GitHub Token、GHCR 镜像拉取凭据与模型 API Key 必须相互隔离。
- **单目标机绑定与状态校验**：NOCA 默认每个沙箱仅关联 1 台目标机，并在执行桌面点击前检查屏幕是否自模型上次查看后发生变化（变化则拒绝该操作）；人工审批、执行结果核实与基于证据判定任务完成等管控机制**依赖 NOCA 原生运行环境**，不能指望只接一个模型 API 就自动拥有同等防护。
- **使用低额度测试 Key**：实验期可能发生多步重试或长时视觉 Token 消耗，务必使用独立预算上限的测试 Key，实验结束后停止 Router 并清理临时沙箱与 VM。

## 7. 官方来源 {#official-sources}

- [NVIDIA NOCA 官方 GitHub 仓库（`NVIDIA/NOCA`）](https://github.com/NVIDIA/NOCA)
- [NOCA Quick Start 官方文档](https://nvidia-noca.docs.buildwithfern.com/noca/docs/quickstart)
- [NOCA CLI 完整参考（`docs/cli/README.md`）](https://github.com/NVIDIA/NOCA/blob/main/docs/cli/README.md)
- [NOCA 凭据隔离文档（`docs/credential-storage.md`）](https://github.com/NVIDIA/NOCA/blob/main/docs/credential-storage.md)
- [NVIDIA 安全博客：Five Controls Help Keep Computer-Use Agents Within Scope](https://research.nvidia.com/ai-security/five-controls-help-keep-computer-use-agents-within-scope)
