# Personal AI Assistant

这是个人 AI 助手的 Phase 1 最小可运行版本。

当前支持两个入口：

- Telegram Bot：保留原先版本。
- 飞书自建应用机器人：推荐当前优先使用。

当前只实现三件事：

- Bot 能接收你的消息。
- Bot 使用 DeepSeek 回复。
- 每天早上 8 点向你推送一条占位消息。

Phase 1 不包含 Mem0、主动学习、兴趣画像和搜索。

## 1. 准备环境

建议使用 Python 3.11 或更高版本。

安装依赖：

```bash
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

## 2. 配置密钥

复制配置模板：

```bash
copy .env.example .env
```

然后编辑 `.env`：

```bash
# DeepSeek
DEEPSEEK_API_KEY=你的 DeepSeek API Key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat

# Feishu
FEISHU_APP_ID=你的飞书应用 App ID
FEISHU_APP_SECRET=你的飞书应用 App Secret
FEISHU_VERIFICATION_TOKEN=你在飞书事件订阅里设置的 Verification Token

# Server
HOST=0.0.0.0
PORT=8000
PUSH_TIME=08:00
TIMEZONE=Asia/Shanghai

# Telegram 可暂时不填，除非你还要跑 Telegram 版本
TELEGRAM_BOT_TOKEN=你的 Telegram Bot Token
TELEGRAM_USER_ID=你的 Telegram 数字用户 ID
```

## 3. 飞书接入

推荐先走飞书自建应用机器人。

你需要在飞书开放平台做这些事：

1. 创建企业自建应用。
2. 开启机器人能力。
3. 记录 App ID 和 App Secret，填入 `.env`。
4. 在事件订阅里配置请求网址：

```text
https://你的公网地址/feishu/events
```

5. Verification Token 填一个你自己设定的字符串，并同步填入 `.env` 的 `FEISHU_VERIFICATION_TOKEN`。
6. 订阅接收消息事件：`im.message.receive_v1`。
7. 给应用开通发送消息所需权限，并发布/安装到自己的飞书组织。

本地开发时，你需要用内网穿透工具把本地 `8000` 端口暴露成公网 HTTPS 地址。飞书事件订阅的请求网址必须能被飞书服务器访问。

启动飞书版本：

```bash
.\.venv\Scripts\python main_feishu.py
```

启动后可以先访问：

```text
http://127.0.0.1:8000/health
```

返回 `{"status":"ok"}` 就说明本地服务已启动。

飞书每日推送会发到最近一次和机器人对话的会话里。也就是说，你需要先给飞书机器人发过一条消息，系统才知道之后推送到哪里。

## 4. Telegram 接入

这部分是之前的版本，可以暂时不管。

### 获取 Telegram Bot Token

1. 在 Telegram 搜索 `@BotFather`。
2. 发送 `/newbot`。
3. 按提示设置 bot 名称和用户名。
4. 保存 BotFather 返回的 token，填入 `TELEGRAM_BOT_TOKEN`。

### 获取 Telegram User ID

可以在 Telegram 搜索 `@userinfobot`，发送任意消息，它会返回你的数字 ID。把这个数字填入 `TELEGRAM_USER_ID`。

这个项目会限制只有该用户 ID 能使用 bot。

### 获取 DeepSeek API Key

在 DeepSeek 开放平台创建 API Key，填入 `DEEPSEEK_API_KEY`。

## 5. 启动 Telegram 版本

在项目目录运行：

```bash
.\.venv\Scripts\python main.py
```

启动后，在 Telegram 给你的 bot 发送：

```text
你好
```

如果 bot 使用 DeepSeek 返回中文回复，说明对话链路已跑通。

## 6. 每日推送验证

默认每天 `Asia/Shanghai` 时间 08:00 推送：

```text
早上好。这是来自你的个人 AI 助手的每日推送（占位消息，Phase 2 将替换为实际内容）。
```

如果想快速测试推送，可以临时把 `.env` 里的 `PUSH_TIME` 改成当前时间后几分钟，然后重启程序。

## 7. Smoke Test

运行：

```bash
.\.venv\Scripts\python -m unittest tests.test_smoke
```

测试会检查：

- 必要文件是否存在。
- 依赖包是否可导入。
- `PUSH_TIME` 格式是否正确。
- 配置读取逻辑是否能识别缺失项和正常项。

## 6. 当前目录结构

```text
personal_ai_assistant/
  .env.example
  requirements.txt
  README.md
  config.py
  main.py
  main_feishu.py
  bot/
    __init__.py
    telegram_bot.py
    handlers.py
  llm/
    __init__.py
    deepseek_client.py
  pusher/
    __init__.py
    scheduler.py
  prompts/
    system_prompt.txt
  data/
  tests/
    __init__.py
    test_smoke.py
```

## 8. Phase 1 通过标准

- 你给 Telegram bot 发消息，bot 能用 DeepSeek 回复。
- 到设定推送时间，bot 能主动给你发送占位消息。

这两件事通过后，再进入 Phase 2。
  feishu/
    __init__.py
    client.py
    webhook.py
    scheduler.py
    state.py
