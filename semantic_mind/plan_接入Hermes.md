# semantic_mind → Hermes Agent 接入计划

## 目标
把 semantic_mind 的分析器+记忆引擎作为前置层接入当前对话，让每次回复都经过三层分析。

## 方案：preprocess.py 桥接脚本
- 接收用户输入 → 调 analyzer + memory → 输出 JSON
- Hermes Agent 在回复前调用此脚本，读取分析结果指导回复

## 新增文件
preprocess.py — 一行命令输出分析结果

## 对话流程变更
```
之前: 用户输入 → 我直接回复
之后: 用户输入 → preprocess.py → 我读取分析 → 回复 → 更新记忆
```

## 执行
1. 新建 preprocess.py
2. 验证与现有模块对接
3. 试跑一轮带分析的回复
