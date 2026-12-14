# 参与贡献与文档规范

欢迎向 `yuhe-ai-setup-guides` 提交教程纠错、工具版本更新或新工具指南。

## 提交前自查

1. **禁止出现真实密钥**：所有示例均使用明显占位符（如 `sk-your-yuhe-api-key`）。
2. **统一接口示例**：默认使用雨禾国内直连地址 `https://api.yuhe.win`（OpenAI 兼容接口加 `/v1`），必要时补充海外加速地址 `https://cf.yuhe.win`。
3. **运行本地校验**：

```bash
.venv/Scripts/pytest -q
.venv/Scripts/mkdocs build --strict
```
