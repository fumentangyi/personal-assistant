# Semantic Mind — 个人语义理解助手原型

## 项目目标
基于 DeepSeek API 的个人语义理解助手。核心不是回答问题，而是通过持续对话建立用户模型。

## 架构
```
main.py (主循环 + DeepSeek 集成)
  ├── analyzer.py (语义分析 — 3层判断)
  └── memory_engine.py (记忆引擎 — JSON 持久化)
```

## 技术栈
- Python 3.10+
- DeepSeek API (openai-compatible)
- JSON 文件做记忆存储
- 零外部依赖（除 openai SDK）

## 代码规范
- Type hints on all public functions
- 中文注释和文档字符串
- 类名 PascalCase，函数 snake_case
- 单文件不超过 200 行

## 测试
- 不需要测试（原型阶段）
- 直接在 main.py 交互验证
