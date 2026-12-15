---
title: Modal Sandboxes 中文教程：Linux 与 Windows Server 2025 沙箱、快照与隔离边界
description: 覆盖 Modal Sandboxes（含 2026-12 Windows Sandboxes Beta）的认证配置、Linux 与 Windows microVM 创建、命令执行、Filesystem/Memory 快照、出网白名单策略、计费与资源清理。
last_verified: 2026-12-15
last_updated: 2026-12-15
---

# Modal Sandboxes 中文教程：Linux / Windows 沙箱、快照与隔离边界

[← 返回教程目录](../教程总目录.md)

> 📝 **说明**：Modal Sandboxes 负责提供隔离的代码与桌面执行环境，与大模型推理 API 属于两套独立凭据。本文沙箱算力凭据使用 Modal 官方 Token；若需在沙箱外或 Agent 编排层调用兼容大模型 API，可前往 [雨禾 AI 控制台](https://www.yuhe.win/keys) 获取测试 Key（国内直连 `https://api.yuhe.win/v1` / 海外加速 `https://cf.yuhe.win/v1`），两套凭据请始终分开管理与计费。

**直接回答：Modal Sandboxes 是面向 AI 编程代理、强化学习轨迹（RL rollouts）与不可信代码执行的云端隔离沙箱，底层提供 gVisor 容器和 KVM 硬件虚拟化 microVM 两种隔离运行时；2026 年 12 月起官方已公测 Windows Sandboxes（Beta），支持在独立 Cloud Hypervisor microVM 中运行正版 Windows Server 2025 与 `1920x1080` 无头桌面，且完全复用与 Linux 一致的 `Sandbox.create()` / `exec()` / `terminate()` API。** 实际落地时应遵循「命名镜像预构建 + 显式超时与清理 + 出网白名单」三步，再接入高并发 Agent 任务。

## 1. Modal Sandboxes 适用场景与隔离架构 {#overview}

与本地容器或手工维护的长驻云主机相比，Modal Sandboxes 主打秒级弹起、大规模并发扇出与用完即毁。它在底层提供两类安全运行时：

| 运行时类型 | 隔离原理 | 典型适用场景 |
|---|---|---|
| **gVisor 容器** | 用户态拦截并实现 Linux 系统调用，避免直接暴露宿主机内核 | 常规 LLM 代码执行、数据分析、CI 单测与高密度短任务 |
| **microVM（KVM）** | 每个沙箱运行在独立硬件虚拟化内核中，不与宿主机或其他租户共享内核 | 强隔离不可信代码、Linux 完整内核特性需求，以及 **Windows Server 2025 沙箱（Cloud Hypervisor + KVM）** |

> ❗ **重要｜Workspace 默认隔离**：与普通 Modal Functions 不同，**Modal Sandboxes 默认无权访问你 Modal Workspace 内的其他资源**（如其他内部函数或默认凭据），可将恶意或失控代码的权限边界限制在当前沙箱实例内（如需进一步阻止数据外泄或外部滥用，须同步配置第 5 节的 `OutboundPolicy` 出网策略）。

## 2. 安装 SDK 与凭据配置 {#installation-auth}

Modal 官方提供 Python SDK（主力）以及 JavaScript / Go SDK（Beta）。下面以 Python 3.11+ 环境为例安装并完成认证：

=== "macOS / Linux（Bash / zsh）"

    ```bash
    uv venv .venv-modal
    source .venv-modal/bin/activate
    uv pip install modal

    # 交互式浏览器认证（将凭据写入 ~/.modal.toml）
    modal setup
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    uv venv .venv-modal
    .\.venv-modal\Scripts\Activate.ps1
    uv pip install modal

    # 交互式浏览器认证
    modal setup
    ```

在 CI/CD 或无浏览器服务器环境中，可通过环境变量 `MODAL_TOKEN_ID` 与 `MODAL_TOKEN_SECRET` 认证，切勿将真实 Token 写入代码仓库或镜像层：

=== "macOS / Linux（Bash / zsh）"

    ```bash
    printf 'MODAL_TOKEN_ID: ' >&2
    IFS= read -rs MODAL_TOKEN_ID
    printf '\nMODAL_TOKEN_SECRET: ' >&2
    IFS= read -rs MODAL_TOKEN_SECRET
    printf '\n' >&2
    export MODAL_TOKEN_ID MODAL_TOKEN_SECRET

    # 验证 SDK 安装版本及当前 Token 与远端 Workspace 连通性
    python -c "import modal; print(modal.__version__)"
    modal app list
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    $idSec = Read-Host "MODAL_TOKEN_ID" -AsSecureString
    $keySec = Read-Host "MODAL_TOKEN_SECRET" -AsSecureString
    $idBstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($idSec)
    $keyBstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($keySec)
    try {
      $env:MODAL_TOKEN_ID = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($idBstr)
      $env:MODAL_TOKEN_SECRET = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($keyBstr)
    } finally {
      [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($idBstr)
      [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($keyBstr)
      Remove-Variable idSec, keySec, idBstr, keyBstr -ErrorAction SilentlyContinue
    }

    # 验证 SDK 安装版本及当前 Token 与远端 Workspace 连通性
    python -c "import modal; print(modal.__version__)"
    modal app list
    ```

## 3. Linux 沙箱：创建、执行命令与安全清理 {#linux-sandbox}

从普通 Python 脚本直接启动沙箱时（无需 `modal run`），先通过 `modal.App.lookup(..., create_if_missing=True)` 绑定一个 App，再在 `try ... finally` 中确保 `sb.terminate()` 执行：

```python
import modal


def main() -> None:
    app = modal.App.lookup("agent-linux-sandbox", create_if_missing=True)

    # 默认最大生命周期为 5 分钟（300 秒），最高可设 24 小时；idle_timeout 防闲置计费
    sb = modal.Sandbox.create(
        app=app,
        timeout=300,
        idle_timeout=60,
    )
    try:
        # 1) 单次同步命令并读取退出码
        proc = sb.exec("python3", "-c", "print(20 + 22)", timeout=10)
        stdout = proc.stdout.read().strip()
        exit_code = proc.wait()
        print(f"output={stdout}, exit_code={exit_code}")
        if exit_code != 0:
            raise RuntimeError(f"命令失败，退出码: {exit_code}")

        # 2) 流式读取持续输出（用 end="" 避免重复空行）
        stream_proc = sb.exec(
            "bash", "-c", "for i in 1 2 3; do echo step-$i; sleep 0.3; done", timeout=10
        )
        for line in stream_proc.stdout:
            print(line, end="")
        stream_proc.wait()
    finally:
        # terminate(wait=True) 发送 SIGKILL（沙箱退出码 137）并等待彻底停止
        sb.terminate(wait=True)
        print("sandbox_returncode:", sb.returncode)


if __name__ == "__main__":
    main()
```

### 预构建命名镜像与 Readiness Probe {#named-images-probes}

生产环境中不要把耗时的 `pip install` 塞进每次 `Sandbox.create()`，应提前把镜像构建并发布为 **Named Image**，启动沙箱时只引用镜像名，确保绝不阻塞冷启动：

```python
import modal

# 构建阶段（放入独立部署脚本或 CI）
app = modal.App.lookup("agent-linux-sandbox", create_if_missing=True)
image = modal.Image.debian_slim().pip_install("pandas", "httpx")
with modal.enable_output():
    image.build(app=app).publish("agent-py-runtime:v1")
```

```python
import modal

# 运行阶段：直接引用已发布命名镜像 + 启动内置服务并用 TCP Probe 等待就绪
app = modal.App.lookup("agent-linux-sandbox", create_if_missing=True)
sb = modal.Sandbox.create(
    "python3", "-m", "http.server", "8080",
    image=modal.Image.from_name("agent-py-runtime:v1"),
    readiness_probe=modal.Probe.with_tcp(8080, interval_ms=200),
    app=app,
    timeout=300,
)
try:
    sb.wait_until_ready()
    print("服务已就绪，sandbox_id =", sb.object_id)
except modal.exception.TimeoutError:
    # 注意：这是 Modal 专属异常类，不能用 Python 内置 TimeoutError 捕获
    print("Readiness Probe 5 分钟超时，主动清理沙箱")
finally:
    sb.terminate()
```

> 💡 **提示**：Modal 对外部容器镜像标签按不可变缓存处理，不会自动感知 `:latest` 的上游漂移；使用外部镜像时请显式锁定带日期或摘要的不可变标签。另外，如果客户端管理大量沙箱句柄，可调用 `sb.detach()` 提前释放本地连接——注意 `detach()` **不会终止远端沙箱**，真正停止计费必须调用 `sb.terminate()` 或依赖 `timeout` / `idle_timeout`。

## 4. Windows Sandboxes（2026-12 Beta）实战 {#windows-sandboxes}

2026 年 12 月 14 日起，Modal 面向所有用户公测 **Windows Sandboxes**，提供正版授权的 **Windows Server 2025** 独立 Cloud Hypervisor microVM，默认自带 **`1920x1080` 无头桌面**，支持 PowerShell、.NET、Win32 应用测试以及 Computer Use 桌面自动化。

### 最小启动与命令执行 {#windows-quickstart}

生产环境建议固定带日期的基础镜像标签（如 `modal/base/windows-server:2026-12-03`），避免镜像变动影响复现：

```python
import modal


def main() -> None:
    app = modal.App.lookup("windows-sandbox-demo", create_if_missing=True)
    # 生产环境建议锁定日期标签；临时尝鲜也可改为 modal/base/windows-server:latest
    image = modal.Image.from_name("modal/base/windows-server:2026-12-03")

    # Windows 沙箱暂不支持内存突发，需按预期峰值显式申请 memory（最小/默认 2048 MiB）
    sb = modal.Sandbox.create(
        app=app,
        image=image,
        memory=8192,
        timeout=600,
        idle_timeout=120,
    )
    try:
        p1 = sb.exec("cmd", "/c", "ver && whoami")
        print(p1.stdout.read())

        p2 = sb.exec(
            "powershell",
            "-NoProfile",
            "-Command",
            "$PSVersionTable.PSVersion.ToString()",
        )
        print("PowerShell:", p2.stdout.read().strip())
    finally:
        sb.terminate()


if __name__ == "__main__":
    main()
```

### 预装 Windows 软件并保存为持久化镜像 {#windows-custom-image}

桌面 Agent、评测套件与企业软件（如 Office / .NET SDK）安装包较大，每次冷启动重装耗时过长。推荐启动一次基础 Windows 沙箱，安装依赖后通过 **Filesystem Snapshot** 发布为命名镜像（512 GiB 根盘支持块级按需懒加载）：

```python
import modal

app = modal.App.lookup("windows-image-build", create_if_missing=True)
base = modal.Image.from_name("modal/base/windows-server:2026-12-03")

sb = modal.Sandbox.create(app=app, image=base, memory=8192, timeout=1800)
try:
    p = sb.exec(
        "powershell",
        "-NoProfile",
        "-Command",
        "$ErrorActionPreference = 'Stop'; "
        "curl.exe -fsSL https://example.com/tool-installer.msi -o C:\\tool.msi; "
        "$proc = Start-Process msiexec.exe -Wait -PassThru -ArgumentList '/i C:\\tool.msi /qn /norestart'; "
        "if ($proc.ExitCode -ne 0) { exit $proc.ExitCode }",
    )
    if (code := p.wait()) != 0:
        raise RuntimeError(f"安装器失败，退出码: {code}")

    # Filesystem Snapshot 默认 30 天过期；构建长期复用镜像请显式设置 ttl=None
    sb.snapshot_filesystem(ttl=None).publish("my-windows-env:v1")
finally:
    sb.terminate()
```

### 桌面自动化、Memory Snapshot 与 VNC 观察 {#windows-computer-use}

- **Computer Use 开箱可用**：内置 `1920x1080` 桌面，直接在 `exec()` 中使用 `Pillow` / `mss` 截屏，或用 `pyautogui` / `pywinauto` / Windows UI Automation 驱动键鼠与窗口控件。
- **Memory Snapshot 秒级扇出**：评测或 RL rollout 场景可对已启动的 Windows 沙箱拍内存快照并批量恢复。拍摄前须确保所有 `exec()` 已结束；凡希望在恢复后继续保持打开的 GUI 应用或后台服务，必须由沙箱 entrypoint 或 Windows 计划任务拉起（单独 `exec()` 拉起的进程会在该 `exec()` 结束时退出）。
- **实时观看画面**：在沙箱内安装 TightVNC + noVNC，并通过 `encrypted_ports` 搭配 Modal Connect Tokens 暴露受认证的浏览器查看入口（或经 `unencrypted_ports` 转发原始 `5900` 端口）。

### Windows Sandboxes（Beta）已知限制清单 {#windows-limitations}

在正式迁移前，务必对照官方 Beta 限制避坑：

1. **路径必须用正斜杠**：向 `workdir`、`volumes`、`cloud_bucket_mounts` 与 `Sandbox.filesystem` 传参时，必须写 POSIX 风格正斜杠路径（以 `C:\` 为虚拟根目录，例如 `/Users/Administrator/app` 对应 `C:\Users\Administrator\app`），**不能**写盘符反斜杠路径 `C:\Users\Administrator\app`。
2. **禁止使用 `block_network=True`**：Windows 沙箱不支持该快捷布尔参数，阻断所有出网请改用 `outbound_policy`（见下文第 5 节）。
3. **不支持内存突发与部分高级能力**：暂不支持 Memory bursting、Directory Snapshots（`snapshot_directory()` / `mount_image()`），以及基于 HTTPS 解密的 Outbound Policy 代理侧密钥注入（Secret injection）与 HTTPS 内容拦截（常规 `modal.Secret` 环境变量注入以及 IP/CIDR、域名出网白名单均正常支持）。
4. **硬件与服务形态边界**：仅支持 `x86_64` CPU（暂不支持 GPU 与 ARM64）；仅支持 Sandboxes（不支持 Modal Functions、Classes 与 Endpoints）；Sidecars 仅限 Linux 镜像且扣除其预留内存后 Windows 沙箱须保留至少 `2048` MiB。

## 5. 资源计费、网络控制与安全边界 {#security-billing}

### CPU 突发与 Windows 计费口径 {#pricing-resources}

Modal Sandboxes 按秒根据 `max(request, actual)` 计费。对于 Agent / Computer Use 这类「启动应用时 CPU 飙高、等待大模型响应时几乎闲置」的负载，官方建议**不设过高的 CPU `request`**，让平台自动突发并在闲置时回归低成本：

| 资源项 | Linux 沙箱要点 | Windows Sandboxes（Beta）口径 |
|---|---|---|
| **CPU** | 支持突发，按 `max(request, actual)` 按秒计费 | 最小/默认 `0.125` 核，支持突发；含 Windows 授权费（常规 CPU 单价 1.5x），**`$0.00005913 / CPU / s`**（约 `$0.2129 / CPU / hr`） |
| **内存** | 支持突发 | 最小/默认 `2048` MiB，**不支持突发**须按峰值申请；与 Linux 同价，**`$0.00000667 / GiB / s`**（约 `$0.0240 / GiB / hr`） |
| **根磁盘** | 按需配置 | 固定 `512` GiB 根盘，块级按需懒加载 |

### 出网白名单与完全断网 {#network-policies}

运行不可信代码时，仅靠文件系统隔离远远不够——没有出网限制的沙箱仍可能外泄挂载卷或环境变量中的敏感信息。使用 `OutboundPolicy` 可同时适配 Linux 与 Windows 沙箱：

```python
import modal

app = modal.App.lookup("isolated-sandbox", create_if_missing=True)

# 示例 1：完全阻断所有出网流量（Windows 沙箱替代 block_network=True 的官方写法）
offline_policy = modal.OutboundPolicy(
    routes=[modal.OutboundRoute.any().block()]
)

sb = modal.Sandbox.create(
    app=app,
    image=modal.Image.from_name("modal/base/windows-server:2026-12-03"),
    memory=4096,
    outbound_policy=offline_policy,
    timeout=300,
)
try:
    p = sb.exec("cmd", "/c", "echo offline-ok")
    print(p.stdout.read())
finally:
    sb.terminate()
```

安全操作基线：

- **凭据最小化**：按需通过 `modal.Secret.from_dict(...)` 仅注入当前任务必需的短期环境变量凭据（注意：Windows Sandboxes Beta 暂不支持代理侧 Secret injection，因此通过环境变量传入的密钥对沙箱内进程可见），绝不把宿主机全量环境变量或模型主 Key 传入不可信代码沙箱；需要调用外部云服务时优先考虑 `include_oidc_identity_token=True`（签发短期 `MODAL_IDENTITY_TOKEN`）。
- **成本归因与防残留**：通过 `sb.set_tags({"env": "eval", "task": "run-01"})` 打标（最多 10 个标签、总长不超过 512 字节），结合 `modal.Sandbox.list(app_id=..., tags=...)` 定期巡检残留实例。
- **长任务切分**：单次沙箱最长 24 小时；超长任务不要死扛单实例，改用 Filesystem Snapshot 保存中间状态后在新沙箱恢复。

## 6. 与 E2B、Daytona 怎么选 {#comparison}

三者都提供面向 AI Agent 的云端隔离沙箱，核心差异在于目标形态与生态重心：

| 维度 | Modal Sandboxes | [E2B 代码沙箱](e2b.md) | [Daytona 沙箱](daytona.md) |
|---|---|---|---|
| **典型强项** | 极高并发扇出、gVisor/microVM 双运行时、**原生 Windows Server 2025 沙箱（Beta）**、与 Modal Volumes/GPU 生态无缝打通 | 专注轻量级代码解释器与 Agent 短任务执行，SDK 简洁 | 完整开发工作区、Snapshot、文件/Git/端口管理与团队协作 |
| **Windows 桌面能力** | 原生公测（`1920x1080` 无头桌面 + 512 GiB 懒加载根盘） | 以 Linux 沙箱为主 | 以 Linux 工作区为主 |
| **选型建议** | 需要大规模并发评测、RL rollout 或 Windows 桌面/Win32/.NET 自动化时优先验证 | 需要快速接入轻量 Python/JS 代码执行器时优先验证 | 需要持久化代码开发环境与标准化工作区生命周期时优先验证 |

## 7. 常见问题与排错 {#troubleshooting}

| 现象 | 常见原因 | 排查与修复 |
|---|---|---|
| `wait_until_ready()` 超时未被 `except TimeoutError` 捕获 | Modal 抛出的是 `modal.exception.TimeoutError`，并非 Python 内置异常 | 显式捕获 `modal.exception.TimeoutError`，并在异常块或 `finally` 中调用 `sb.terminate()` |
| Windows 沙箱传 `C:\app` 报路径错误 | SDK 的 `workdir`、`volumes`、`Sandbox.filesystem` 要求 POSIX 风格正斜杠路径 | 改为 `/app` 或 `/Users/Administrator/app`（自动映射到 `C:\` 根目录） |
| Windows 沙箱传 `block_network=True` 报错 | Windows Sandboxes Beta 不支持该参数 | 改传 `outbound_policy=modal.OutboundPolicy(routes=[modal.OutboundRoute.any().block()])` |
| Windows 沙箱 OOM 崩溃（退出码异常） | Windows 沙箱暂不支持内存突发，默认 `2048` MiB 不足以启动大型 GUI/构建工具 | 按峰值显式提高 `memory`（如 `8192` 或 `16384`） |
| 外部镜像已更新但沙箱仍跑旧版本 | Modal 缓存不可变标签，不会追踪 `:latest` 漂移 | 在构建或引用脚本中使用带日期/版本号的固定标签重新发布 Named Image |
| 账单持续增长 | 脚本异常中断未进 `finally`，或误以为 `detach()` 会销毁远端实例 | 始终同时设置 `timeout` 与 `idle_timeout`，并用 `Sandbox.list()` 定期巡检与 `terminate()` |

## 8. 上线验收清单 {#checklist}

- [ ] Modal 认证凭据与大模型推理 API Key 隔离存放，均未进入镜像层或 Git 仓库；
- [ ] 已跑通 Linux 沙箱最小创建、命令执行、退出码检查与 `terminate(wait=True)`；
- [ ] 如使用 Windows Sandboxes，已按峰值设置 `memory`、使用正斜杠 SDK 路径并验证 `OutboundPolicy`；
- [ ] 生产依赖已打包为带明确版本号的 Named Image（长期镜像设置 `ttl=None`）；
- [ ] 所有沙箱均配置了 `timeout`、`idle_timeout` 与 `tags`，并验证异常退出不会产生无限期残留；
- [ ] 不可信代码执行场景已配置出网白名单或全阻断策略。

## 9. 官方来源 {#official-sources}

- [Modal 官方文档：Sandboxes 总览](https://modal.com/docs/guide/sandboxes)
- [Modal 官方文档：Windows Sandboxes（Beta）](https://modal.com/docs/guide/sandbox-windows)
- [Modal 官方博客：Windows Sandboxes 公测发布（2026-12-14）](https://modal.com/blog/windows-sandboxes-available-beta)
- [Modal 官方文档：Sandbox 安全与隔离模型](https://modal.com/docs/guide/sandbox-security-and-isolation)
- [Modal 官方文档：Sandbox 快照与持久化](https://modal.com/docs/guide/sandbox-snapshots)
- [Modal 官方文档：Outbound Policies 出网策略](https://modal.com/docs/guide/outbound-policies)
