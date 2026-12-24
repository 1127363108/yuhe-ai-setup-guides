---
title: FreeToken 本地 MoE 推理引擎安装与 OpenAI/Anthropic 兼容 API 配置教程
description: 覆盖 UC Berkeley 开源弹性显存推理系统 FreeToken（FlashML-org/FreeToken）安装、ft serve 默认 1919 端口启动、OpenAI/Anthropic 双兼容 API 验收、ft launch 一键对接编码代理及与 Magnitude 的选型对比。
last_verified: 2026-12-24
last_updated: 2026-12-24
applies_to: FreeToken（FlashML-org/FreeToken，Windows / Linux）
reading_time: 约 9 分钟
rollback_level: 低（停止 ft serve 进程或移除客户端本地 Provider）
---

# FreeToken 本地 MoE 推理引擎安装与兼容 API 配置教程

[← 返回教程目录](../教程总目录.md)

> 📝 **说明**：FreeToken 是开源本地推理服务端，本身不需要云端 API Key；当你希望在本地低显存 GPU 跑开源 MoE 模型，同时与云端旗舰模型搭配使用时，可将本地 `127.0.0.1:1919` 与 [雨禾 AI 控制台](https://www.yuhe.win/keys) 的云端中转分组（国内直连 `https://api.yuhe.win` / 海外加速 `https://cf.yuhe.win`）并存配置在同一编程代理中按需切换。

**直接回答：FreeToken（`FlashML-org/FreeToken`，Apache-2.0 开源）是 UC Berkeley 团队推出的弹性显存 MoE 本地推理引擎，原生面向 Windows / Linux 的 NVIDIA RTX 30/40/50 系显卡，支持 `MXFP4`/`NVFP4`/`FP8`/`BF16`/`GGUF` 及自有 `FTW` 格式；运行 `ft serve --model <模型>` 即可在默认端口 `127.0.0.1:1919` 同时暴露 OpenAI（`/v1/chat/completions`、`/v1/responses`）与 Anthropic（`/v1/messages`）双兼容 API，并支持用 `ft launch` 一键对接 Claude Code、Codex、Pi、OpenCode 等编码代理。**

## 1. FreeToken 与 Magnitude / llama.cpp 怎么选 {#comparison}

同批上线的两款高星开源大模型本地引擎 **FreeToken** 与 **[Magnitude](magnitude.md)** 都主打“显存不足时跑超大开源 MoE”，但硬件路线与侧重点不同：

| 对比维度 | FreeToken（本篇） | [Magnitude](magnitude.md) | [llama.cpp / llama-server](llama-cpp-server.md) |
| :--- | :--- | :--- | :--- |
| **开源协议与仓库** | Apache-2.0 · `FlashML-org/FreeToken` | Apache-2.0 · `magnitudedev/magnitude` | MIT · `ggml-org/llama.cpp` |
| **硬件与卸载路线** | 主打 **NVIDIA RTX 30/40/50**（CPU–GPU 弹性显存协同，另含 AMD 安装文档） | **GPU VRAM + 系统内存 + NVMe SSD 三层流式卸载**；支持 Apple Silicon / NVIDIA / AMD / Intel / 纯 CPU | 跨平台通用（CUDA / Metal / Vulkan / CPU），偏手动调参 |
| **支持平台** | Windows / Linux（含桌面应用与 CLI） | macOS / Windows / Linux / Docker | 全平台 |
| **量化与权重格式** | `MXFP4`、`NVFP4`、`FP8`、`BF16`、`GGUF`、自有 `FTW` | 支持家族的 Hugging Face `GGUF`（按本机芯片自动调优 kernel） | `GGUF` 全生态 |
| **默认端口与 API 路径** | `127.0.0.1:1919`（`/v1/*` + `/v1/messages`） | `127.0.0.1:10100`（`/inference/v1/*` + `/inference/anthropic/v1/messages`） | `127.0.0.1:8080`（`/v1/*`） |
| **适用场景与延迟预期** | NVIDIA 显卡跑 35B–290B+ 级 MoE，兼顾吞吐与 Coding Agent 长输出 | 无大显存/跨平台/macOS 尝鲜超大 MoE（如 SSD 卸载跑 552B，适合短输入、可容忍长首字延迟场景） | 日常稳定本地模型与精细参数控制 |

## 2. 安装 FreeToken {#installation}

可根据偏好选择桌面客户端或纯 CLI 安装：

- **桌面应用（Windows / Linux）**：前往官方站点 [flashml.ai](https://www.flashml.ai/) 下载对应系统安装包；
- **CLI 安装（推荐 `uv`）**：

```bash
uv pip install "freetoken[accel]"
ft --version
```

> 📝 **带宽校准与权重转换**：首次在混合 CPU–GPU 模式下跑超大 MoE 时，可用 `ft bench bw` 测试本机 CPU 与 PCIe 带宽；高频使用的 Hugging Face 模型可用 `ft checkpoint` 转换为 `FTW` 快速加载格式以缩短冷启动时间。

## 3. 启动本地 OpenAI / Anthropic 兼容服务端 {#start-server}

`ft serve` 只需传入 `--model`（支持本地目录、Hugging Face 仓库 ID、`.gguf` 文件或 `FTW` 目录），dtype、注意力后端、MoE 缓存与工具调用解析器均会自动按显卡与权重推断：

```bash
# 最简启动（默认监听 127.0.0.1:1919）
ft serve --model ~/models/Qwen3.6-35B-A3B
```

当终端打印 `API server is ready to serve on 127.0.0.1:1919` 即表示就绪。常用生产/多卡参数如下：

| 参数 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `--host` / `--port` | `127.0.0.1` / `1919` | 监听地址与端口 |
| `--api-key` | `$FREETOKEN_API_KEY`（未设则关闭） | 为除 `/health` 外所有路由启用鉴权，同时接受 `Authorization: Bearer` 与 `x-api-key` |
| `--gpu` | `0` | 指定显卡，可传 `nvidia-smi -L` 索引（如 `1`）或 GPU UUID 前缀 |
| `--max-running-requests` | `4` | 最大并发推理请求数 |
| `--max-output-tokens` | `32768` | 请求未指定上限时的默认输出预算 |
| `--served-model-name` | `--model` 目录/文件名 | 控制 `/v1/models` 对外返回的模型 ID |

> ⚠️ **局域网暴露务必加 Key**：若需修改 `--host 0.0.0.0` 供内网其他机器调用，请务必先导出 `FREETOKEN_API_KEY`（或传 `--api-key`），不要把未鉴权推理端口暴露到公网。

## 4. 最小 API 验收与终端交互 {#verify-api}

### 4.1 查询模型列表并验证 OpenAI 兼容端点 {#verify-openai}

```bash
# 1. 查询当前服务暴露的精确模型 ID
curl http://127.0.0.1:1919/v1/models

# 2. 发起最小流式对话请求
curl http://127.0.0.1:1919/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "Qwen3.6-35B-A3B",
    "messages": [{"role": "user", "content": "用一句话解释 MoE 模型"}],
    "max_tokens": 128,
    "stream": true
  }'
```

### 4.2 终端快速聊天与性能压测 {#shell-and-bench}

```bash
# 连接到已运行的本地或远端 FreeToken 服务端
ft shell
ft shell --server http://127.0.0.1:1919

# 查看运行中服务端状态与实测 prefill / decode 速度
ft ctl --help
ft bench serve
```

## 5. 一键对接 Coding Agent（`ft launch`） {#launch-agents}

FreeToken 同时暴露 OpenAI（`/v1/chat/completions`、`/v1/responses`）与 Anthropic（`/v1/messages`、`/v1/messages/count_tokens`）接口，并内置 `ft launch` 自动写入客户端配置：

```bash
# 先用 --dry-run 预览将要写入的配置文件改动（推荐）
ft launch claude --dry-run

# 确认无误后启动对接（支持 claude / codex / dsh / hermes / openclaw / opencode / pi）
ft launch claude
ft launch pi
```

> ⚠️ **避免覆盖现有云端中转配置**：执行 `ft launch` 会修改对应 Agent 的 Provider 配置文件；若你的 Claude Code、Codex 或 [Pi](../coding-tools/pi.md) 已配置好云端中转站，**务必先加 `--dry-run` 检查目标路径并备份原配置**，或改用手动在客户端新增独立本地 Provider（指向 `http://127.0.0.1:1919`）。

## 6. 常见问题与排错 {#troubleshooting}

| 现象 | 排查要点 |
| :--- | :--- |
| 启动后请求返回 `401` | 检查是否设置了环境变量 `FREETOKEN_API_KEY`；若已启用鉴权，请求头需带 `Authorization: Bearer <key>` 或 `x-api-key: <key>` |
| 客户端报 `Model not found` | 先调用 `GET /v1/models` 核对实际返回的 `id`，或启动时用 `--served-model-name` 固定易记名称 |
| 多卡主机加载到了小显存副卡 | 先运行 `nvidia-smi -L` 确认目标卡编号，再通过 `ft serve --gpu <索引或UUID>` 指定主力显卡 |
| 长 Prompt 首字延迟偏高 | 核查 `--max-prefill-length`（默认 `8192`）并在运行前执行 `ft bench bw` 校准 CPU/PCIe 带宽 |

## 7. 官方来源 {#official-sources}

- [FreeToken 官方 GitHub 仓库（`FlashML-org/FreeToken`）](https://github.com/FlashML-org/FreeToken)
- [FreeToken Quickstart 文档](https://github.com/FlashML-org/FreeToken/blob/main/docs/quickstart.md)
- [FreeToken CLI 完整参考（`docs/cli.md`）](https://github.com/FlashML-org/FreeToken/blob/main/docs/cli.md)
- [FreeToken 官网下载页（flashml.ai）](https://www.flashml.ai/)
