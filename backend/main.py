# This file provides the main FastAPI application,
# lifecycle management, health checks, and system information.

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from config import settings

from database.postgres import check_postgres
from database.qdrant import check_qdrant
from database.conversations import ensure_conversations_tables
from database.documents import ensure_source_url_column

from api.documents import router as documents_router
from api.chat import router as chat_router

from api.websites import router as websites_router


# Initialize database tables when the application starts.

@asynccontextmanager
async def lifespan(app: FastAPI):

    ensure_conversations_tables()
    ensure_source_url_column()

    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)


# Register API routers.

app.include_router(documents_router)
app.include_router(chat_router)
app.include_router(websites_router)

@app.get("/")
def root():
    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "message": "KubeAI Enterprise API is running",
    }


@app.get("/health/live")
def health_live():
    return {
        "status": "alive",
    }


@app.get("/health/ready")
def health_ready():
    dependencies = {}

    try:
        dependencies["postgres"] = check_postgres()
    except Exception as exc:
        dependencies["postgres"] = {
            "status": "unavailable",
            "error": str(exc),
        }

    try:
        dependencies["qdrant"] = check_qdrant()
    except Exception as exc:
        dependencies["qdrant"] = {
            "status": "unavailable",
            "error": str(exc),
        }

    ready = all(
        dependency["status"] == "connected"
        for dependency in dependencies.values()
    )

    if not ready:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "not_ready",
                "dependencies": dependencies,
            },
        )

    return {
        "status": "ready",
        "dependencies": dependencies,
    }


@app.get("/api/system/info")
def system_info():
    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "llm_model": settings.LLM_MODEL,
        "qdrant_url": settings.QDRANT_URL,
    }
