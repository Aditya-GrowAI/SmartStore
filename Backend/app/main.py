import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import (
    admin,
    ai,
    analytics,
    auth,
    authorities,
    dispatch,
    external,
    incidents,
    notifications,
    operations,
    predictions,
)
from app.core.config import get_settings
from app.core.database import Base, engine
from app.services.sla_scheduler import sla_background_loop

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    sla_task = asyncio.create_task(sla_background_loop())
    try:
        yield
    finally:
        sla_task.cancel()


app = FastAPI(
    title="SmartStore AI API",
    description="Enterprise AI-Powered Retail Incident Management & Predictive Store Operations Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

upload_path = Path(settings.UPLOAD_DIR)
upload_path.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(upload_path)), name="uploads")

app.include_router(auth.router)
app.include_router(incidents.router)
app.include_router(operations.router)
app.include_router(ai.router)
app.include_router(authorities.router)
app.include_router(dispatch.router)
app.include_router(notifications.router)
app.include_router(analytics.router)
app.include_router(predictions.router)
app.include_router(external.router)
app.include_router(admin.router)


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "notification_mode": settings.NOTIFICATION_MODE,
        "gemini_configured": bool(settings.GEMINI_API_KEY),
    }
