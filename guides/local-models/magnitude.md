---
title: Magnitude 本地三层流式推理引擎安装与双协议 API（10100 端口）配置教程
description: 覆盖开源推理引擎 Magnitude（magnitudedev/magnitude）全平台与 Docker 安装、GPU+RAM+SSD 分层卸载边界、10100 端口 OpenAI/Anthropic 双兼容 API 验收、远程鉴权配置及与 FreeToken 对比。
last_verified: 2026-12-24
last_updated: 2026-12-24
applies_to: Magnitude（magnitudedev/magnitude，macOS / Windows / Linux / Docker）
reading_time: 约 9 分钟
rollback_level: 低（停止 magnitude serve 或关闭 network.enabled）
---

# Magnitude 本地三层流式推理引擎安装与兼容 API 配置教程

[← 返回教程目录](../教程总目录.md)

> 📝 **说明**：Magnitude 是 100% 开源（Apache-2.0）本地推理引擎，离线运行不消耗云端额度；当本机硬件速度不足以支撑长上下文编码任务时，可将本地 `http://127.0.0.1:10100/inference/v1` 与 [雨禾 AI 控制台](https://www.yuhe.win/keys) 的云端中转线路（国内直连 `https://api.yuhe.win` / 海外加速 `https://cf.yuhe.win`）并存配置，按任务复杂度切换。

**直接回答：Magnitude（`magnitudedev/magnitude`，Apache-2.0 开源）是一款将超大模型分散到 GPU 显存、系统内存与 NVMe SSD 三层流式运行的跨平台本地引擎，兼容 Apple Silicon、NVIDIA、AMD、Intel 及纯 CPU；运行 `magnitude serve` 即可在默认端口 `10100` 同时提供 OpenAI 兼容（`/inference/v1`）与 Anthropic 兼容（`/inference/anthropic`）本地接口，并支持一键对接 Pi、OpenCode、Hermes、OpenClaw、Codex、Claude Code 与 Cline。**

## 1. 硬件预期实话实说与选型对比 {#comparison}

> ⚠️ **硬件与延迟真实边界**：社区广泛传播的“**12GB RTX 3060 + 32GB 内存 + PCIe 4.0 SSD 跑 552B DeepSeek 约 6 tok/s**”仅属于**特定极限实测参考案例，并非推荐默认配置**——该实测中约 4,000 token 的输入提示词预处理仍需约 30 秒，因此 SSD 分层流式更适合**短输入、能接受较长首字等待的离线尝鲜任务**；日常高频长上下文编程仍建议使用能放入显存/内存的适中模型或云端 API。

同批高星开源本地引擎对比（与 [FreeToken](freetoken.md)、[llama.cpp](llama-cpp-server.md) 职责边界）：

| 对比维度 | Magnitude（本篇） | [FreeToken](freetoken.md) | [llama.cpp / llama-server](llama-cpp-server.md) |
| :--- | :--- | :--- | :--- |
| **开源协议与仓库** | Apache-2.0 · `magnitudedev/magnitude` | Apache-2.0 · `FlashML-org/FreeToken` | MIT · `ggml-org/llama.cpp` |
| **硬件与卸载路线** | **GPU VRAM + 系统内存 + NVMe SSD 三层流式卸载**；支持 Apple Silicon / NVIDIA / AMD / Intel / 纯 CPU | 主打 **NVIDIA RTX 30/40/50**（CPU–GPU 弹性显存协同，另含 AMD 安装文档） | 跨平台通用（CUDA / Metal / Vulkan / CPU），偏手动调参 |
| **支持平台** | macOS / Windows / Linux / Docker | Windows / Linux（含桌面应用与 CLI） | 全平台 |
| **量化与权重格式** | 支持家族的 Hugging Face `GGUF`（下载模型时自动针对本机芯片调优 kernel） | `MXFP4`、`NVFP4`、`FP8`、`BF16`、`GGUF`、自有 `FTW` | `GGUF` 全生态 |
| **默认端口与 API 路径** | `127.0.0.1:10100`（`/inference/v1/*` + `/inference/anthropic/v1/messages`） | `127.0.0.1:1919`（`/v1/*` + `/v1/messages`） | `127.0.0.1:8080`（`/v1/*`） |
| **适用场景与延迟预期** | 跨平台/Apple Silicon/小显存机器运行超大稀疏 MoE，重兼容性与开箱自动调优 | NVIDIA 显卡跑 35B–290B+ MoE，重显存与 PCIe 协同吞吐 | 日常稳定本地服务与精细参数控制 |

## 2. 安装 Magnitude {#installation}

桌面用户可直接从 [magnitude.dev/download](https://magnitude.dev/download) 获取 macOS（Apple Silicon / Intel）、Windows（x64 / ARM）或 Linux（`.deb` / `.rpm` / Arch）安装包；服务器或无头环境可装纯 CLI 或 Docker：

=== "macOS / Linux（纯 CLI，免 sudo）"

    ```bash
    curl -fsSL https://magnitude.dev/install.sh | sh
    magnitude status
    ```

=== "Windows PowerShell（纯 CLI，免管理员）"

    ```powershell
    irm https://magnitude.dev/install.ps1 | iex
    magnitude status
    ```

=== "Docker（NVIDIA GPU 示例）"

    ```bash
    docker run -d --name magnitude --restart unless-stopped \
      --gpus all -p 10100:10100 -v magnitude:/data \
      magnitudedev/magnitude
    ```

## 3. 启动服务与 API 端点一览 {#endpoints}

命令行前台启动服务端与状态检查：

```bash
magnitude serve
magnitude status
```

服务就绪后默认监听 **`http://127.0.0.1:10100`**，提供以下标准化路由：

| Method | 路径（相对 `http://127.0.0.1:10100`） | 用途 |
| :--- | :--- | :--- |
| `GET` | `/health` | 健康检查，就绪返回 `200` |
| `GET` | `/inference/v1/models` | 列出当前可供推理的模型精确 `id` |
| `POST` | `/inference/v1/chat/completions` | OpenAI Chat Completions（支持 JSON 与流式） |
| `POST` | `/inference/v1/responses` | OpenAI Responses（支持 JSON 与流式） |
| `POST` | `/inference/anthropic/v1/messages` | Anthropic Messages（`max_tokens` 必填） |
| `POST` | `/inference/anthropic/v1/messages/count_tokens` | Anthropic 格式输入 Token 计数 |

> 📝 **本机鉴权说明**：在本机通过 `127.0.0.1:10100` 调用时**默认无需 API Key**；若对接的客户端（如 [Pi](../coding-tools/pi.md)、[OpenCode](../coding-tools/opencode.md)）强制要求填写 Key，填入任意非空占位词（如 `magnitude-local`）即可。

## 4. 最小 API 验收 {#verify-api}

先查询精确模型 ID（请求体必须使用返回 JSON 中的 `id`，不要填网页显示名称）：

```bash
# 1. 获取模型精确 ID
curl http://127.0.0.1:10100/inference/v1/models
```

### 4.1 验证 OpenAI 兼容接口（`/inference/v1/chat/completions`） {#verify-openai}

```bash
curl http://127.0.0.1:10100/inference/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "MODEL_ID",
    "messages": [{"role": "user", "content": "Explain prompt caching in one paragraph."}],
    "max_tokens": 256
  }'
```

### 4.2 验证 Anthropic 兼容接口（`/inference/anthropic/v1/messages`） {#verify-anthropic}

```bash
curl http://127.0.0.1:10100/inference/anthropic/v1/messages \
  -H 'Content-Type: application/json' \
  -H 'anthropic-version: 2023-06-01' \
  -d '{
    "model": "MODEL_ID",
    "max_tokens": 256,
    "messages": [{"role": "user", "content": "Explain prompt caching in one paragraph."}]
  }'
```

> 📝 **Windows 提示**：在 Windows PowerShell 中请显式调用 `curl.exe` 并按 PowerShell 规则转义引号，或通过 Python / 客户端软件发 JSON 请求。

## 5. 开启局域网或 Tailscale 远程访问 {#network-access}

默认情况下 Magnitude 仅绑定本机回环地址。若需在局域网或 Tailscale 私网中由另一台电脑调用，可在桌面端 **Settings → Network** 开启 **Network access**，或手动编辑配置文件 `~/.magnitude/config.json`（Windows 为 `%USERPROFILE%\.magnitude\config.json`）后重启服务：

```json
{
  "network": {
    "enabled": true,
    "apiKey": "YOUR_LONG_RANDOM_KEY"
  }
}
```

开启后，远端客户端将 Base URL 设为 `http://<SERVER_IP>:10100/inference/v1`（Anthropic 协议用 `http://<SERVER_IP>:10100/inference/anthropic`），并在请求头附带 `Authorization: Bearer <KEY>` 或 `x-api-key: <KEY>`。默认网页管理界面仍仅限本机访问（需远程打开 Web UI 时再显式开启 `network.remoteApp` 或改走 SSH 隧道）。

## 6. 常见问题与排错 {#troubleshooting}

| 现象 | 排查要点 |
| :--- | :--- |
| 对接客户端报 `404` | 注意 Magnitude 的路径前缀是 **`/inference/v1`** 与 **`/inference/anthropic`**，而不是根路径 `/v1` |
| 报模型不存在 | 必须填写 `GET /inference/v1/models` 返回的精确 `id`，不能直接填 Hugging Face 展示名 |
| 首次下载并加载模型特别慢 | Magnitude 会在首次拉取模型时针对本机芯片自动调优推理 kernel，属一次性开销 |
| 超大 MoE 响应慢或卡顿 | 确认权重存放在高速 NVMe SSD 而非机械硬盘/外接慢速盘，并缩短单次输入上下文长度 |

## 7. 官方来源 {#official-sources}

- [Magnitude 官方 GitHub 仓库（`magnitudedev/magnitude`）](https://github.com/magnitudedev/magnitude)
- [Magnitude API Endpoints 文档](https://docs.magnitude.dev/api/endpoints.md)
- [Magnitude Network Access 文档](https://docs.magnitude.dev/api/network-access.md)
- [Magnitude 官方文档首页](https://docs.magnitude.dev)
