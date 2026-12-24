---
title: PydanticAI 自定义 OpenAI 兼容 API 完整教程（含 Pax 1.0、Harness 1.0 与 Gateway 限额）
description: 覆盖 PydanticAI 的 OpenAI Responses / Chat Completions 兼容端点配置、结构化输出校验，以及 2026-12 发布的 Pax 1.0、Pydantic AI Harness 1.0 与 Gateway 团队独立 Key 美元预算控制。
last_verified: 2026-12-24
last_updated: 2026-12-24
applies_to: PydanticAI / pydantic-ai-pax 1.0 / pydantic-ai-harness 1.0
reading_time: 约 8 分钟
rollback_level: 低（仅调整客户端 Model/Provider 与依赖版本）
---

# PydanticAI 自定义 OpenAI 兼容 API 完整教程

[← 返回教程目录](../教程总目录.md)

> 📝 **说明**：本文适用于任何符合对应协议的 API。还没有测试 Key 时，可查看 [雨禾 AI 控制台](https://www.yuhe.win/keys)（国内直连 `https://api.yuhe.win` / 海外加速 `https://cf.yuhe.win`）。

**直接回答：在 PydanticAI 中接入兼容 API 的核心是按上游实际协议选对模型类（`OpenAIChatModel` 对接 `/v1/chat/completions`，`OpenAIResponsesModel` 对接 `/v1/responses`）并保留 Pydantic 类型校验；2026-12 官方已正式发布 `Pax 1.0`（`pydantic-ai-pax`）、`Pydantic AI Harness 1.0`（`pydantic-ai-harness`）以及支持按团队独立发放美元预算 Key 的 Pydantic AI Gateway。**

## 1. 为什么要明确模型类 {#model-classes}

当前 PydanticAI 的 OpenAI Provider 有两条主要路径：

| 模型类 | API | 使用条件 |
|---|---|---|
| `OpenAIResponsesModel` | Responses | 服务完整实现 `/v1/responses` |
| `OpenAIChatModel` | Chat Completions | 服务实现 `/v1/chat/completions` |

`openai:` 前缀默认偏向 Responses。使用第三方兼容接口时，显式创建 Provider 和模型类更容易定位问题。

## 2. 安装与环境变量

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install "pydantic-ai-slim[openai]"
```

Windows PowerShell 激活命令是 `.venv\Scripts\Activate.ps1`。

```bash
export OPENAI_API_KEY="YOUR_API_KEY"
export OPENAI_BASE_URL="https://your-api.example.com/v1"
export OPENAI_MODEL="YOUR_MODEL_ID"
```

## 3. Chat Completions 最小示例

```python
import os

from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

provider = OpenAIProvider(
    base_url=os.environ["OPENAI_BASE_URL"],
    api_key=os.environ["OPENAI_API_KEY"],
)

model = OpenAIChatModel(
    os.environ["OPENAI_MODEL"],
    provider=provider,
)

agent = Agent(model, instructions="回答准确、简洁，不确定时直接说明。")
result = agent.run_sync("只回复 OK")
print(result.output)
```

## 4. Responses API 示例

服务明确支持 Responses 时只需更换模型类：

```python
from pydantic_ai.models.openai import OpenAIResponsesModel

model = OpenAIResponsesModel(
    os.environ["OPENAI_MODEL"],
    provider=provider,
)

agent = Agent(model)
result = agent.run_sync("只回复 OK")
print(result.output)
```

不要因为模型名称属于 GPT 系列就默认端点一定支持 Responses。接口能力由实际服务实现决定。

## 5. 结构化输出

```python
from pydantic import BaseModel, Field
from pydantic_ai import Agent

class Book(BaseModel):
    title: str
    author: str
    score: int = Field(ge=1, le=10)

book_agent = Agent(
    model,
    output_type=Book,
    instructions="根据用户描述整理图书信息，缺失信息不要编造。",
)

result = book_agent.run_sync("《三体》，作者刘慈欣，评分 9")
print(result.output.model_dump())
```

若兼容端点不支持原生 JSON Schema，框架可能通过工具调用或提示词完成结构化输出。上线前要用缺字段、错误类型和长文本案例测试，不要只测一个理想输入。

## 6. 函数工具

```python
from pydantic_ai import Agent, RunContext

tool_agent = Agent(model, instructions="需要换算时调用工具。")

@tool_agent.tool
def celsius_to_fahrenheit(ctx: RunContext[None], celsius: float) -> float:
    return celsius * 9 / 5 + 32

result = tool_agent.run_sync("20 摄氏度是多少华氏度？")
print(result.output)
```

测试时检查工具是否实际执行、参数是否为数值、结果是否正确回传。模型直接心算得出答案不算工具兼容验证。

## 7. 自定义 AsyncOpenAI 客户端

需要统一超时和重试时：

```python
from openai import AsyncOpenAI
from pydantic_ai.providers.openai import OpenAIProvider

client = AsyncOpenAI(
    api_key=os.environ["OPENAI_API_KEY"],
    base_url=os.environ["OPENAI_BASE_URL"],
    timeout=60.0,
    max_retries=2,
)

provider = OpenAIProvider(openai_client=client)
```

不要在 SDK 和业务层同时设置过多重试。多层重试相乘会放大请求数量和延迟。

## 8. 常见错误

| 现象 | 处理 |
|---|---|
| Responses 404 | 改用 `OpenAIChatModel`，或换到真正支持 Responses 的地址 |
| 结构化输出验证失败 | 检查工具调用/JSON Schema 能力，保留 Pydantic 校验，不要直接信任原始文本 |
| 工具调用循环 | 简化工具描述，限制重试和步骤，检查工具结果消息格式 |
| 400 unknown field | 移除服务端不支持的 Responses、推理或结构化字段 |
| 401 / 403 | 检查环境变量、Key 权限与模型 ID |
| 429 | 降低并发，设置有上限的退避重试 |
| 日志泄露输入 | 关闭敏感内容记录，生产环境只保留必要的脱敏元数据 |

## 8.1 2026-12 生态升级：Pax 1.0、Harness 1.0 与 Gateway 团队独立 Key {#updates-2026-12}

- **Pax 1.0 与 Pydantic AI Harness 1.0（2026-12-18）**：官方正式发布面向多 Agent 编排的终端代理 **`pydantic-ai-pax` 1.0**（可直接免安装试用：`uvx pydantic-ai-pax`）以及含 100+ 可组合构建块的 **`pydantic-ai-harness` 1.0**（`uv add pydantic-ai-harness`），并锁定 1.0 版本兼容策略。
- **Pydantic AI Gateway 团队独立 Key 与美元上限（2026-12-22）**：可将底层模型提供商 Key 集中保留在 Pydantic Logfire 项目的 Gateway 内，为不同团队签发独立 Gateway API Key 并按日/周/月/总额设置美元上限；某个团队耗尽预算后 Gateway 直接返回 **`403`**（在途请求放行），不会影响其他团队，也无需共享上游供应商主 Key。

## 9. 官方来源 {#official-sources}

- [PydanticAI OpenAI 模型](https://pydantic.dev/docs/ai/models/openai/)
- [Pax 1.0 与 Pydantic AI Harness 1.0 发布公告（2026-12-18）](https://pydantic.dev/articles/pax-harness-1-0)
- [Pydantic AI Gateway：无需共享 Provider Key 的团队分权与限额（2026-12-22）](https://pydantic.dev/articles/llm-access-without-shared-api-keys)
- [PydanticAI Agent](https://pydantic.dev/docs/ai/core-concepts/agent/)
- [PydanticAI Tools](https://pydantic.dev/docs/ai/tools/)
- [PydanticAI 官方仓库](https://github.com/pydantic/pydantic-ai)
