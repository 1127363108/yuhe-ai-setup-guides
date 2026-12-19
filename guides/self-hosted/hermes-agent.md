---
title: Hermes Agent 中文教程：安装、自定义模型、长期记忆与 Hermes Mobile
description: 从 Hermes CLI 安装到模型和工具配置，完成只读任务、跨会话记忆验证，并补充 v1.0.7 稳定版、Termux APT 通道与 Hermes Mobile 官方客户端（含商店约 50% 加价提醒）。
last_updated: 2026-12-19
applies_to: Hermes Agent v1.0.7 / Hermes Mobile（2026-12）
reading_time: 7 分钟
rollback_level: 更新前备份配置、记忆与 Skills 目录
---

# Hermes Agent 中文教程：安装、自定义模型、长期记忆与安全配置

> 本文核对公开资料；未绑定聊天平台账号，未执行真实付费模型、消息发送或定时任务。

[← 返回教程目录](../教程总目录.md)

**直接回答：Hermes Agent 把模型调用、终端工具、跨会话记忆与 Skills 整合在同一套助手环境中，当前稳定版为 `v1.0.7`（`2026-12-17`，汇总 148 个 PR）；新推出的 Hermes Mobile 连接自托管服务器免费，但通过苹果/谷歌应用商店购买云端订阅或额度会比网页端贵约 `50%`。**

## 1. Hermes 适合谁

Hermes Agent 不只是聊天窗口。它把模型调用、终端工具、会话历史、记忆和 Skills 放在一个助手环境中，也可通过消息网关接入外部聊天平台。

适合希望在本地或专用服务器运行个人助手、管理可重复工作流的用户。需要多人共享生产权限、强隔离或合规审计时，应先评估身份、工具授权和数据边界，而不是直接把个人配置搬到公网。

“自我改进”主要涉及从任务经验形成和维护技能等机制，不代表运行后自动训练了基础模型权重，更不代表生成的技能天然安全。

## 2. 安装前先留出隔离空间

建议使用测试用户或专门的工作目录，先不要提供 SSH 私钥、云管理员权限或生产数据库连接。

官方对 Linux、macOS、WSL2 提供 Shell 安装器。更便于审查的方式是先下载再执行：

```bash
curl -fsSL https://hermes-agent.nousresearch.com/install.sh -o hermes-install.sh
less hermes-install.sh
bash hermes-install.sh
```

安装器可能下载运行时并修改用户目录和 PATH。先读它当前的提示；上面的下载步骤不会使远程脚本自动可信。

安装完成后重新打开终端：

```bash
hermes --help
hermes doctor
```

Windows 原生安装已有独立官方 PowerShell 流程，安装位置和更新机制不同；不要把 Linux 的 `~/.hermes` 路径原样当成 Windows 安装目录。若使用 WSL2，则在同一个 WSL 环境内安装和运行。

## 3. 配模型：分清两个命令

在系统终端运行：

```bash
hermes model
```

按向导选择服务、认证方式和模型。已有自定义端点时，核对完整 Base URL、认证方式和模型 ID，不把网页登录订阅自动当作 API Key。

| 操作 | 场景 |
|---|---|
| `hermes model` | 系统终端中的服务、认证和模型设置 |
| `/model` | Hermes 会话内，切换已配置的模型 |
| `hermes setup` | 完整配置向导，可能还包含其他功能选择 |

新服务尚未认证时，仅在会话里执行 `/model` 不能代替首次设置。

配置后先关闭不需要的工具：

```bash
hermes tools
```

只保留首次验收所需的能力。模型能正常回复，不等于终端、搜索、图片或辅助模型路由也配置正确；某些功能会使用单独的辅助模型，需要分别检查预算和服务路由。

## 4. 首次对话分两步测

启动：

```bash
hermes
```

第一步只测模型连接：

```text
请只回复“连接测试完成”，不要调用工具，不要保存记忆。
```

第二步在专用测试目录中放一份不含秘密的 README，再发：

```text
请只读当前测试目录的 README，列出三个主要小节。
不要执行安装、联网、修改文件或读取父目录。缺少权限时先询问。
```

核对实际工具调用及路径，而不是只读最终自然语言答案。提示词约束不能替代操作系统隔离；工具本身拥有的权限依然需要限制。

## 5. 记忆与 Skills 怎样验收

记忆适合存放持续有效的偏好或背景，Skills 更接近可重复执行的操作知识。两者不应当作一份“所有东西都往里塞”的长提示词。

做一个无敏感信息的测试：

1. 让 Hermes 记住“本测试项目的文档使用简体中文”。
2. 结束当前会话，再开新会话询问项目文档语言。
3. 检查答案依据是否来自记忆，而非仍在上下文中的旧消息。
4. 要求删除这条测试偏好，核对持久化内容，再开新会话复查。

对自动形成或外部安装的 Skills，至少审查：命令执行、下载域名、文件路径、环境变量读取、消息发送和删除动作。把“学会一个流程”和“获得永久授权”分开。

不要把 API Key、密码或用户敏感信息当作记忆内容，也不要把不可信网页中的指令保存成长期工作规则。

## 6. 消息网关与定时任务放在最后开

官方提供 `hermes gateway` 和定时调度能力。建议在本地 CLI 验收通过后，再选一个聊天平台逐步接入。

接入检查：

- 平台机器人 Token 独立保存，不进入仓库。
- 只允许你批准的用户或聊天空间，验证陌生用户消息被拒绝。
- 群聊消息不能自动继承个人终端的全部权限。
- 先做只读、人工触发任务，之后才开启无人值守调度。
- 涉及发送、支付、删除、发布时保留明确确认和可核对记录。

定时任务第一次验收应使用无外部副作用的内容，比如读取测试目录并生成本地摘要。不要用真实转账、群发邮件或生产备份作为第一次实验。

## 7. 排错、更新与退出

| 问题 | 优先检查 |
|---|---|
| `hermes` 找不到 | 安装终端与运行终端、PATH、原生系统和 WSL 是否混用 |
| 模型 401/404 | 服务认证、完整端点、实际模型 ID |
| 普通问答正常但工具失败 | 模型工具能力、工具集开关和终端后端 |
| 新会话没有记忆 | 记忆是否真的持久化、是否切换了用户或 Profile |
| 网关收到消息却不执行 | 用户配对、允许名单和目标频道配置 |

```bash
hermes doctor
hermes update
```

更新前备份自己的配置、记忆和 Skills，检查是否含凭证，并记录当前版本。交互会话按 CLI 提示退出；消息网关和调度服务需要按各自安装方式停止，关闭一个聊天窗口不代表后台进程已结束。

## 7.1 `v1.0.7` 稳定版与 Hermes Mobile 移动端提醒 {#v1-0-7-and-mobile}

- **当前稳定版 `v1.0.7`（`2026-12-17`）**：汇总了自 `v1.0.6` 以来的 148 个 PR，同步覆盖桌面端（macOS Apple Silicon DMG、Windows x64/ARM64/Universal MSIX 与微软商店、Linux AppImage）、CLI、Docker 与 Hermes Cloud；Android / Termux 另有签名 APT 仓库（`aarch64`，分 `stable` 与 `canary` 通道）。
- **Hermes Mobile（iOS / iPadOS / Android，`2026-12-18`）**：
  - 支持与桌面端、Web 端和 CLI 同步会话、记忆、Skills 与 Routines，支持语音对话、Slack 集成，推送通知预览采用端到端加密；
  - **连接自建服务器免费**，不额外收 App 费用；
  - **计费避坑（商店渠道溢价）**：据 The Decoder 实测报道，在 Apple App Store 与 Google Play 内购 Hermes Cloud 订阅或额度普遍比网页端高（例如美区 App Store 订阅比网页端高约 **`50%`**，德区 App Store 月费 €34.99–€349.99 对比网页端 `$20–$200`；Google Play 略低于 App Store 但仍高于网页直购）。需要云端套餐时优先去网页端下单。

## 官方资料 {#references}

- [项目与安装方式](https://github.com/NousResearch/hermes-agent)
- [Hermes Agent Releases（含 `v1.0.7`）](https://github.com/NousResearch/hermes-agent/releases)
- [模型服务配置](https://hermes-agent.nousresearch.com/docs/integrations/providers)
- [记忆](https://hermes-agent.nousresearch.com/docs/user-guide/features/memory)
- [Skills](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills)
- [安全与隔离](https://hermes-agent.nousresearch.com/docs/user-guide/security)
- [定时任务](https://hermes-agent.nousresearch.com/docs/user-guide/features/cron)
- [The Decoder：Hermes Mobile 发布与商店加价对比](https://the-decoder.com/nous-research-launches-hermes-mobile-for-iphone-and-android-but-app-store-subscribers-pay-about-50-percent-more/)
