from __future__ import annotations

import logging

from bot.handlers import BotHandlers
from bot.telegram_bot import build_application
from config import load_settings
from llm.deepseek_client import DeepSeekClient
from pusher.scheduler import create_scheduler


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )
    settings = load_settings()

    llm = DeepSeekClient(
        api_key=settings.deepseek_api_key,
        base_url=settings.deepseek_base_url,
        model=settings.deepseek_model,
    )
    handlers = BotHandlers(llm=llm, allowed_user_id=settings.telegram_user_id)
    app = build_application(settings.telegram_bot_token, handlers)
    scheduler = create_scheduler(
        app=app,
        user_id=settings.telegram_user_id,
        push_time=settings.push_time,
        timezone=settings.timezone,
    )

    scheduler.start()
    logging.info("Personal AI assistant Phase 1 started.")
    logging.info("Daily placeholder push scheduled at %s %s.", settings.push_time, settings.timezone)
    app.run_polling(allowed_updates=["message"])


if __name__ == "__main__":
    main()
