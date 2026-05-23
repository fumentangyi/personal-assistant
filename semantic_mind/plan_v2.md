# semantic_mind v2 升级计划

## 目标
把原型从"纯规则+JSON"升级为"开源库驱动+语义检索+反馈闭环"

## 依赖安装（清华镜像加速）
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple text2vec chromadb cnsenti

## 改动清单

### 1. memory_engine.py → 升级 ChromaDB
- 底层 JSON → ChromaDB 嵌入式向量库
- 保留五类记忆结构（facts/preferences/goals/patterns/pending）
- 检索从关键词匹配 → 语义相似度
- 外部接口不变（add_fact/get_context_for_prompt/search 等签名不变）

### 2. analyzer.py → 升级 text2vec + cnsenti
- classify_intent: 关键词 → text2vec 语义嵌入匹配
- detect_emotion: 关键词 → cnsenti 词典驱动
- 其他保留规则版（extract_valuable_info 规则版够用）

### 3. 新增 feedback.py
- detect_feedback() 函数
- 关键词+句式规则判断 approve/disapprove/neutral
- 对接 pending 自动 confirm/deny

### 4. main.py → 集成反馈闭环
- 每轮回复后调用 detect_feedback()
- approve → 自动 promote 最近 pending
- disapprove → 自动 discard 最近 pending
- 保持原有接口

## 执行策略
- 依赖安装：后台并行
- 代码改动：3 路 Claude Code 并行（memory / analyzer+feedback / main）
