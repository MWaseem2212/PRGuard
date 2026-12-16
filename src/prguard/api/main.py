from contextlib import asynccontextmanager

from fastapi import FastAPI
from redis.asyncio import Redis

from prguard.api.routes.webhooks import router as webhook_router
from prguard.core.config import get_settings

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    redis_client = Redis.from_url(
        settings.redis_url,
        decode_responses=True,
    )

    app.state.redis = redis_client

    try:
        yield
    finally:
        await redis_client.aclose()


app = FastAPI(
    title=settings.app_name,
    description="AI-powered GitHub Pull Request Review System",
    version=settings.app_version,
    debug=settings.debug,
    lifespan=lifespan,
)


app.include_router(webhook_router)


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": settings.app_name,
    }
