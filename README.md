# Personal Assistant

个人 AI 助手项目集合，包含多个独立子项目，目标是构建一个能主动学习、长期记忆、定时推送的个人 AI 助手系统。

## 项目结构

```
.
├── personal_ai_assistant/   # 主项目：Telegram/飞书 AI 助手
├── semantic_mind/           # 语义理解与长期记忆原型
└── file_index/              # 项目规划文档
```

## 子项目

### personal_ai_assistant

基于 DeepSeek 的多渠道 AI 助手，支持 Telegram Bot 和飞书机器人。

- 接收用户消息并通过 DeepSeek 生成回复
- 每日定时推送
- 飞书自建应用机器人接入（推荐）
- Telegram Bot 接入

详见 [personal_ai_assistant/README.md](personal_ai_assistant/README.md)

### semantic_mind

面向个人长期陪伴的语义理解助手原型，核心能力：

- 三层语义分析（意图/情绪/信息充分度）
- 长期记忆引擎（事实/偏好/目标/行为模式）
- 用户反馈闭环（确认/否认/待确认）
- 基于 DeepSeek API 的对话

详见 [semantic_mind/Semantic_Mind_项目计划书.md](semantic_mind/Semantic_Mind_项目计划书.md)

## 技术栈

| 组件 | 选型 |
|---|---|
| 语言 | Python 3.11+ |
| LLM | DeepSeek V3 (deepseek-chat) |
| 通讯 | python-telegram-bot / 飞书开放平台 |
| 记忆 | JSON + ChromaDB (semantic_mind) |
| 调度 | APScheduler |
| 配置 | python-dotenv |

## 快速开始

```bash
# 克隆仓库
git clone https://github.com/fumentangyi/personal-assistant.git
cd personal-assistant

# 进入主项目
cd personal_ai_assistant

# 创建虚拟环境并安装依赖
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt

# 配置密钥
copy .env.example .env
# 编辑 .env 填入你的 API Key

# 启动飞书版本
.\.venv\Scripts\python main_feishu.py
```

## License

MIT
