---
title: Codex reasoning effort 怎么选：档位边界、29 分评测跨度与成本控制
description: 结合 Artificial Analysis 评测中同模型不同 reasoning effort 高达 29 分的跨度，详解 low/medium/high/xhigh/max 的任务边界、Codex CLI 配置与 A/B 验证方法。
last_verified: 2026-12-15
last_updated: 2026-12-15
---

# Codex reasoning effort 怎么选：`low` 到 `max` 的任务边界与成本权衡

[← 返回教程目录](../教程总目录.md)

> 📝 **说明**：本文适用于官方 OpenAI Responses API 与兼容接口；在 Codex CLI 中调整推理档位前，请先完成 [Codex CLI 基础接入](codex-cli.md)。还没有测试 Key 时，可查看 [雨禾 AI 控制台](https://www.yuhe.win/keys)（国内直连 `https://api.yuhe.win` / 海外加速 `https://cf.yuhe.win`）。

**直接回答：`reasoning effort` 控制的是模型在回答前投入的思考预算，而不是模型名称，更不是“全局拉满就好”。** Artificial Analysis 基准实测表明，同一个模型在最低与最高推理档位之间可拉开 **20～29 分** 的能力差距，但拉满档位往往会让单任务成本上升 **50%～100%+** 且明显增加等待时间；正确做法是按任务复杂度分层设档，先用能稳定通关的最低档起步。

## 1. 为什么档位不能拍脑袋：Artificial Analysis 评测的 29 分跨度 {#benchmark-gap}

很多开发者误以为“只要选对模型 ID，推理档位只是微调”。但第三方独立评测机构 **Artificial Analysis**（Intelligence Index v5 等评测）的对比数据揭示了两个反直觉事实：

1. **同一模型在不同档位下几乎像“两个不同代际的产品”**：把推理档位从最低推到最高（如 `low` → `high` / `xhigh` / `max`），同一模型的综合得分可以产生 **20～29 分** 的巨大跨度（例如 Claude Sonnet 5.5 在最低与最高推理档位间即出现约 **29 分** 分差）；在复杂多步 Agent 与跨文件调试中，低档位可能反复绕弯，高档位则能一次抓住根因。
2. **高档位的代价是成倍的 Token 与延迟**：高推理档位会显著增加隐藏/显式思考 Token，单任务 API 成本往往比中低档高出 **50%～100% 以上**，首字输出时间（TTFT）与整轮耗时也同步拉长；如果在批量改注释、格式化或简单单文件修改上全局锁死最高档，预算会被迅速烧空。

## 2. 按任务复杂度分层选档建议 {#tier-selection}

不同模型支持的档位集合略有差异（常见为 `low`、`medium`、`high`，部分前沿模型扩展支持 `none` / `minimal` / `xhigh` / `max`，以模型当前能力声明为准）：

| 建议档位 | 典型编程任务 | 延迟与成本特征 | 适用原则 |
|---|---|---|---|
| `low` | 单文件小改动、补注释、改文案、快速问答、简单正则/脚本 | 首字最快、成本最低 | 上下文小、验收标准单一时优先用 |
| `medium`（日常默认） | 常规跨文件功能开发、常规单测补全、中等规模重构 | 质量与速度最均衡 | 80% 日常编码任务的稳妥起点 |
| `high` | 复杂并发/状态机排错、多模块架构设计、安全审计、疑难回归 | 思考显著变深、成本明显上升 | 当 `medium` 返工率升高或涉及核心架构时切换 |
| `xhigh` / `max`（模型支持时） | 极高难度算法、深度根因定位、关键发布前终审 | 耗时最长、单任务成本可翻倍 | 仅针对高价值关键任务按需单次开启，切勿设成全局常驻 |

## 3. 在 Codex CLI 中配置与按任务覆盖 {#codex-cli-config}

建议在 `~/.codex/config.toml`（Windows 为 `%USERPROFILE%\.codex\config.toml`）把日常默认档位设为 `medium`，遇到疑难任务再通过命令行 `-c` 单次抬高档位，避免“上次调到 `high`/`xhigh` 忘记切回”导致后续小任务持续烧钱：

```toml
# ~/.codex/config.toml
model_reasoning_effort = "medium"
```

单次按任务覆盖（不改动全局配置）：

=== "macOS / Linux（Bash / zsh）"

    ```bash
    # 日常单文件微调：临时降到 low
    codex exec -c model_reasoning_effort='"low"' "为 src/utils.ts 补充 JSDoc 注释并跑单测"

    # 复杂跨模块排错：临时升到 high
    codex exec -c model_reasoning_effort='"high"' "定位订单重试并发竞态并补回归测试"
    ```

=== "Windows（PowerShell 5.1 / 7+）"

    ```powershell
    # 使用 TOML 单引号字面量，避免 PowerShell 原生参数传递剥离内嵌双引号
    # 日常单文件微调：临时降到 low
    codex exec -c "model_reasoning_effort='low'" "为 src/utils.ts 补充 JSDoc 注释并跑单测"

    # 复杂跨模块排错：临时升到 high
    codex exec -c "model_reasoning_effort='high'" "定位订单重试并发竞态并补回归测试"
    ```

    > 📝 **说明**：如果 Windows 上的 `codex` 通过 npm `.cmd` shim 启动且遇到参数转义差异，最稳妥的做法是直接修改 `%USERPROFILE%\.codex\config.toml` 或在 WSL / Git Bash 中执行左侧命令。

> 💡 **提示｜中途切换 effort 与 Prompt Cache 成本**：在同一个长会话中途频繁切换 `reasoning effort` 可能击穿服务端 Prompt Cache。例如在 GPT 与 Gemini 系列模型上，改变 effort 通常会导致历史上下文缓存失效、首轮全价重算；因此尽量在**任务开始前**选好档位，或先执行压缩/新开任务再切档。

## 4. 用固定对照任务验证你自己的最优档位 {#ab-verification}

不要凭一次偶发体验给档位下结论。挑选 3～5 个你仓库里的真实代表任务，固定**同一模型、同一仓库提交、同一工具权限与验收测试命令**，仅改变 `model_reasoning_effort`，记录以下五项指标：

1. 首字响应时间（TTFT）与任务总耗时；
2. 消耗的总输入/输出/推理 Token 与预估费用；
3. 自动化测试一次通过率；
4. 人工返工次数与额外沟通轮次；
5. 是否出现因过度思考导致的过度设计（改动超出预期范围）。

当 `medium` 的一次通过率明显低于 `high` 且返工成本高于额外 Token 费时，才把该类任务划入 `high`；反之若 `low` / `medium` 已能一次通过，就不要为“心理安慰”多花一倍预算。

## 5. 常见误区 {#common-myths}

- **把 `reasoning effort` 当成所有模型都支持的通用字段**：非推理模型或未声明支持特定档位（如 `xhigh` / `max`）的模型会直接返回 `400` / `422`；
- **看到响应变慢就误判成网络或中转站卡顿**：高档位下模型在首字输出前会进行长时间内部思考，应先看是否为 `high`/`xhigh` 思考耗时，再排查网络延迟；
- **全局锁死最高档位忘记回切**：建议把 `config.toml` 默认留在 `medium`，高档位统一通过单次命令 `-c` 显式传入；
- **把客户端 UI 标签和 API 原始字段混为一谈**：不同客户端的下拉菜单名称可能经过映射，排查报错时应核对实际发出的 `reasoning.effort` 字段值。

## 6. 相关教程与参考 {#references}

- [Codex CLI 安装与 `config.toml` 配置](codex-cli.md) · [Windows 配置 Codex CLI](codex-windows-setup.md)
- [Token、上下文与 Agent 成本计算](../basics/token-context-agent-cost.md)
- [Tokedex 自托管模型路由与成本监控网关](../self-hosted/tokedex.md)
- [Artificial Analysis 模型与推理效率评测](https://artificialanalysis.ai/)
