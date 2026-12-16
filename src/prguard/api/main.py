from fastapi import FastAPI

from prguard.core.config import get_settings

settings = get_settings()


app = FastAPI(
    title=settings.app_name,
    description="AI-powered GitHub Pull Request Review System",
    version=settings.app_version,
    debug=settings.debug,
)

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": settings.app_name
    }

@app.get("/")
async def root():
    return {"message": "Welcome PRGuard Projects"}