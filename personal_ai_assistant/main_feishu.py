from __future__ import annotations

import logging

import uvicorn
from fastapi import FastAPI

from config import load_feishu_settings
from feishu.client import FeishuClient
from feishu.scheduler import create_feishu_scheduler
from feishu.state import FeishuState
from feishu.webhook import FeishuWebhook
from llm.deepseek_client import DeepSeekClient


def build_app() -> FastAPI:
    settings = load_feishu_settings()
    feishu = FeishuClient(settings.feishu_app_id, settings.feishu_app_secret)
    llm = DeepSeekClient(
        api_key=settings.deepseek_api_key,
        base_url=settings.deepseek_base_url,
        model=settings.deepseek_model,
    )
    state = FeishuState()
    webhook = FeishuWebhook(
        verification_token=settings.feishu_verification_token,
        feishu=feishu,
        llm=llm,
        state=state,
    )
    scheduler = create_feishu_scheduler(feishu, state, settings.push_time, settings.timezone)

    app = FastAPI(title="Personal AI Assistant - Feishu")
    app.include_router(webhook.router)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.on_event("startup")
    async def startup() -> None:
        scheduler.start()
        logging.info("Feishu assistant started. Daily push at %s %s.", settings.push_time, settings.timezone)

    @app.on_event("shutdown")
    async def shutdown() -> None:
        scheduler.shutdown(wait=False)

    return app


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )
    settings = load_feishu_settings()
    uvicorn.run("main_feishu:build_app", host=settings.host, port=settings.port, factory=True)


if __name__ == "__main__":
    main()
