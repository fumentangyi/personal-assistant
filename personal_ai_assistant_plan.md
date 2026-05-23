# 个人 AI 助手 - 最小可运行版本（MVP）实施计划书

> 给 Codex / Claude Code 的执行指令：按本文档构建一个可运行的 Python 项目。先实现 Phase 1，跑通后再推进 Phase 2、3。每个 Phase 结束都要可以独立运行验证。不要一次性把所有功能写完再测。

---

## 0. 项目目标（必读，决定所有设计）

构建一个**主动学习型个人 AI 助手**，核心能力分三层：

1. **理解用户**：通过对话持续构建用户画像（在做什么、关心什么、卡在哪里）
2. **主动学习**：每天根据画像自动检索新信息（论文、新闻、行业动态）
3. **主动推送**：把筛选过的相关内容每天定时推送给用户

**关键设计原则**：
- 通讯渠道用 **Telegram Bot**（官方 API，零风险）。不要接入个人微信。
- 模型用 **DeepSeek API**（OpenAI 兼容接口）
- 记忆系统用 **Mem0**（开源版，本地部署，不用云服务）
- 三个循环（对话/学习/推送）**完全解耦**，各自独立运行，不互相阻塞

---

## 1. 技术栈（不要替换）

| 组件 | 选型 | 理由 |
|---|---|---|
| 语言 | Python 3.11+ | 生态最好 |
| LLM | DeepSeek V3 (deepseek-chat) | 中文好，便宜，用户已有账号 |
| 通讯 | python-telegram-bot v21+ | 官方维护，文档全 |
| 记忆 | mem0ai (开源版) | 直接用，不要重新发明 |
| 搜索 | Tavily API (免费 1000 次/月) + arXiv API (免费) | Tavily 专为 AI Agent 设计 |
| 调度 | APScheduler | 纯 Python，不需要 cron |
| 存储 | SQLite + Qdrant (本地) | 零配置 |
| 配置 | python-dotenv | 标准做法 |

---

## 2. 项目结构

```
personal_ai_assistant/
├── .env                      # 密钥配置（不入 git）
├── .env.example              # 配置模板
├── requirements.txt
├── README.md
├── config.py                 # 全局配置加载
├── main.py                   # 启动入口
├── bot/
│   ├── __init__.py
│   ├── telegram_bot.py       # Telegram bot 接口
│   └── handlers.py           # 消息处理逻辑
├── memory/
│   ├── __init__.py
│   ├── mem0_wrapper.py       # Mem0 封装
│   └── interest_profile.py   # 兴趣画像表（核心）
├── learning/
│   ├── __init__.py
│   ├── researcher.py         # 主动学习循环
│   ├── sources/
│   │   ├── __init__.py
│   │   ├── tavily_search.py
│   │   ├── arxiv_search.py
│   │   └── base.py
│   └── filter.py             # LLM 筛选与摘要
├── pusher/
│   ├── __init__.py
│   ├── push_queue.py         # 推送队列
│   └── scheduler.py          # 定时推送
├── llm/
│   ├── __init__.py
│   └── deepseek_client.py    # DeepSeek 客户端
├── data/                     # 本地数据（不入 git）
│   ├── push_queue.db
│   └── interest_profile.json
└── tests/
    └── test_smoke.py         # 冒烟测试
```

---

## 3. 实施阶段（按顺序，不要跳）

### Phase 1：跑通最小骨架（目标：今晚就能跑起来）

**只做这些**：
1. 一个 Telegram Bot，能收消息能回消息
2. 接 DeepSeek，回复用户消息
3. 每天早上 8 点定时给用户推送一条写死的消息（"早上好"）

**验收标准**：
- 用户在 Telegram 给 bot 发任意消息，bot 用 DeepSeek 回复
- 第二天早上 8 点用户能收到 bot 的主动推送
- **不要**实现 Mem0、不要实现主动学习、不要实现兴趣画像

**关键文件**：
- `config.py`：加载 `.env` 里的密钥
- `llm/deepseek_client.py`：用 openai SDK 调用 DeepSeek（base_url 指向 `https://api.deepseek.com`）
- `bot/telegram_bot.py`：使用 python-telegram-bot 的 Application 模式
- `bot/handlers.py`：实现 `/start`、文本消息处理
- `pusher/scheduler.py`：APScheduler 跑一个 cron job，每天 8:00 发死消息
- `main.py`：同时启动 bot 和 scheduler

---

### Phase 2：加入兴趣画像 + 手动主动学习

**新增功能**：
1. 实现 `interest_profile.py`：兴趣画像表，存为 JSON
2. 实现 `/topics` 命令：用户可以查看当前画像
3. 实现 `/add_topic <主题>` 命令：手动添加学习主题
4. 实现 `/learn_now` 命令：立刻触发一次主动学习并把结果发到聊天里
5. 实现 `learning/researcher.py`：根据 topic 列表，调 Tavily + arXiv 搜索
6. 实现 `learning/filter.py`：用 DeepSeek 筛选 + 总结
7. 修改定时推送：每天 8 点跑一次学习循环，把结果推送

**兴趣画像 JSON Schema**：
```json
{
  "user_id": "telegram_user_id",
  "topics": [
    {
      "id": "uuid",
      "topic": "神经网络结构化剪枝",
      "priority": 9,
      "context": "毕业论文相关，5月底答辩",
      "search_keywords": ["structured pruning", "channel pruning"],
      "preferred_sources": ["arxiv"],
      "last_pushed_items": ["url1", "url2"],
      "created_at": "ISO timestamp",
      "updated_at": "ISO timestamp"
    }
  ]
}
```

**学习循环逻辑**（researcher.py 的核心）：
```python
async def run_learning_cycle(user_id):
    profile = load_profile(user_id)
    new_items = []
    for topic in profile.topics:
        # 1. 调搜索源
        results = []
        for source in topic.preferred_sources:
            results += await search(source, topic.search_keywords)
        
        # 2. 去重（与 last_pushed_items 比对）
        results = [r for r in results if r.url not in topic.last_pushed_items]
        
        # 3. LLM 筛选：哪些对这个用户真的有用？
        filtered = await llm_filter(results, topic.context)
        
        # 4. 摘要：每条写 100 字内的摘要 + 为什么相关
        for item in filtered[:3]:  # 每个 topic 最多 3 条
            summary = await llm_summarize(item, topic)
            new_items.append({
                "topic": topic.topic,
                "title": item.title,
                "url": item.url,
                "summary": summary,
                "priority": topic.priority
            })
        
        # 5. 更新 last_pushed_items
        topic.last_pushed_items += [r.url for r in filtered[:3]]
    
    save_profile(profile)
    return sorted(new_items, key=lambda x: -x['priority'])
```

**验收标准**：
- 用 `/add_topic` 添加 3 个主题
- 用 `/learn_now` 触发学习，能收到 3-9 条推送
- 第二天早上 8 点自动收到推送
- 推送内容里每条不超过 100 字，带原文链接

---

### Phase 3：接入 Mem0，让画像自动更新

**新增功能**：
1. 接入 Mem0（开源版，本地 Qdrant）
2. 每次用户和 bot 对话后，自动把对话内容存入 Mem0
3. 每天凌晨 2 点跑一次"画像更新任务"：
   - 读取过去 24 小时新增的 Mem0 记忆
   - 用 DeepSeek 分析：是否需要新增/修改/删除某个 topic？
   - 自动更新 `interest_profile.json`
4. 把当前 topic 列表注入对话 system prompt，让 bot 回复时知道你在关心什么

**画像自动更新逻辑**：
```python
async def update_profile_from_memories(user_id):
    recent_memories = mem0.get_recent(user_id, hours=24)
    if not recent_memories:
        return
    
    current_profile = load_profile(user_id)
    
    prompt = f"""
    用户当前兴趣画像：
    {json.dumps(current_profile, ensure_ascii=False)}
    
    过去 24 小时用户提到的内容：
    {recent_memories}
    
    请判断是否需要：
    1. 新增主题（用户提到了新的持续关注的事）
    2. 调整某主题的 priority（提到频率/重要性变化）
    3. 标记某主题为完成/过期
    4. 补充某主题的 search_keywords
    
    输出 JSON 格式的变更列表，如果无需变更输出 []。
    """
    
    changes = await deepseek.complete(prompt, response_format="json")
    apply_changes(current_profile, changes)
    save_profile(current_profile)
```

**关键约束**：
- 自动新增的 topic 标记 `auto_added: true` 和 `confidence: 0.5`
- 用户通过 `/topics` 查看时，未确认的 topic 用 ⚠️ 标记
- 提供 `/confirm_topic <id>` 让用户确认
- 未确认且 7 天没新证据的自动归档

**验收标准**：
- 和 bot 聊一周，画像里能自动出现真实反映你关注点的 topic
- 错误推断的 topic 能被 7 天后自动清理
- `/topics` 命令显示的画像和你实际状态吻合

---

## 4. 配置文件模板

`.env.example`:
```bash
# Telegram
TELEGRAM_BOT_TOKEN=your_token_here
TELEGRAM_USER_ID=your_telegram_user_id  # 限制只有你能用，安全

# DeepSeek
DEEPSEEK_API_KEY=your_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat

# Tavily (https://tavily.com 免费注册)
TAVILY_API_KEY=your_key_here

# Mem0 (Phase 3 才需要)
MEM0_STORAGE_PATH=./data/mem0
QDRANT_PATH=./data/qdrant

# 调度
PUSH_TIME=08:00          # 每天推送时间
LEARN_TIME=02:00         # 每天学习时间
PROFILE_UPDATE_TIME=03:00 # 每天画像更新时间
TIMEZONE=Asia/Shanghai
```

---

## 5. requirements.txt

```txt
# Phase 1 必需
python-telegram-bot>=21.0
openai>=1.30.0
python-dotenv>=1.0.0
apscheduler>=3.10.0
pytz>=2024.1

# Phase 2 新增
tavily-python>=0.5.0
arxiv>=2.1.0
httpx>=0.27.0

# Phase 3 新增
mem0ai>=0.1.0
qdrant-client>=1.9.0
```

---

## 6. 给 Codex 的具体执行指令

请按以下顺序执行：

1. **先创建项目结构**：按第 2 节的目录结构创建所有空文件
2. **写 `.env.example` 和 `requirements.txt`**
3. **完成 Phase 1**：实现 Telegram bot + DeepSeek 回复 + 定时推送死消息
4. **写一个 `README.md`**：包含获取 Telegram Bot Token、DeepSeek API Key 的步骤
5. **写 `tests/test_smoke.py`**：测试 DeepSeek 连接、Telegram bot 启动
6. **停下来，让用户先跑 Phase 1**
7. 用户验证 Phase 1 通过后，继续 Phase 2
8. Phase 2 通过后，继续 Phase 3

**编码风格要求**：
- 所有异步函数用 `async/await`
- 所有外部 API 调用必须有 try/except 和重试（用 tenacity）
- 所有 LLM prompt 单独放在 `prompts/` 目录的 `.txt` 文件里，不要硬编码在代码里
- 日志用 `logging` 模块，不要用 `print`
- 类型注解尽量加上
- **不要过度工程化**：不需要 FastAPI、不需要 Docker、不需要单元测试覆盖率，先跑起来

**禁止事项**：
- ❌ 不要接入个人微信（封号风险）
- ❌ 不要用 LangChain（过重，对这个项目是负担）
- ❌ 不要自己实现向量检索（用 Mem0）
- ❌ 不要一次性写完所有 Phase 再让用户测
- ❌ 不要替换技术栈选型（除非有明确技术理由并先问用户）

---

## 7. 用户的实际背景（影响 prompt 设计）

> Codex 注意：实现 `prompts/system_prompt.txt` 时参考这里。

用户是：
- 杭州电子科技大学自动化（机器人方向）本科四年级，2026 年 6 月毕业
- 正在申请西湖大学 RA / 访问学生岗位
- 毕业论文方向：神经网络轻量化（知识蒸馏、结构化剪枝）
- 副业：视频号直播带货（电陶炉）
- 兴趣：中医、丹道、紫微斗数、六爻
- 沟通风格：简洁直接，不喜欢情绪化安慰，要求诚实的分析

**System Prompt 应该包含**：
- 用户偏好直接、不带客套的回复
- 用户喜欢先讨论思路再进入细节
- 当用户思路有问题时直接指出，不要为了讨好而回避

---

## 8. 验证 Phase 1 成功的最小测试

用户在 Telegram 给 bot 发：
```
你好
```

Bot 应该用 DeepSeek 回复（不是写死的 "你好"），且回复内容用中文。

第二天早上 8:00，用户在 Telegram 收到自动消息：
```
早上好。这是来自你的个人 AI 助手的每日推送（占位消息，Phase 2 将替换为实际内容）。
```

如果这两件事都成立，Phase 1 通过。

---

## 9. 已知坑（提前规避）

1. **DeepSeek API 兼容性**：用 `openai` SDK 调用时，必须设置 `base_url="https://api.deepseek.com"` 而不是 `/v1`。
2. **python-telegram-bot v21 是异步的**：所有 handler 必须 `async def`，否则不工作。
3. **APScheduler 时区**：在中国务必显式设置 `timezone=pytz.timezone('Asia/Shanghai')`，否则会按 UTC 跑。
4. **Tavily 免费额度**：1000 次/月，每个 topic 一次搜索就够，不要在一个 cycle 里对同一个 topic 多次调用。
5. **Mem0 开源版**：需要本地起 Qdrant，最简单的方式是用 `Qdrant(path="./data/qdrant")` 本地文件模式，不要部署 Qdrant Server。

---

## 10. 项目命名

项目目录名：`personal_ai_assistant`
Telegram Bot 命名建议：`{your_name}_assistant_bot`

---

**最后一句话给 Codex**：

宁可少做，不要多做。Phase 1 是 100 行能搞定的事，不要写成 500 行。把"主动学习"这种高级功能留给 Phase 2，Phase 1 只要把通讯链路打通就行。每次只做一件事，做完让用户验证，再继续。
