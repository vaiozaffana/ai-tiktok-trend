from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from scalar_fastapi import get_scalar_api_reference
from contextlib import asynccontextmanager

from app.models.engine import create_db_and_tables
from app.api.routes import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create DB tables on startup."""
    create_db_and_tables()
    yield


app = FastAPI(
    title="🎵 TikTok Viral Trend Finder & Content Generator",
    description="""
## Overview
An LLM-powered API that discovers viral TikTok trends and auto-generates content scripts tailored to your niche.

## How It Works
1. **POST `/api/v1/generate`** — Submit your creator profile
2. Workers run in the background:
   - 🔍 **Tavily** searches real-time TikTok trend data
   - 🤖 **Claude (claude-sonnet-4)** analyzes trends relevant to your niche
   - ✍️ **Claude** generates hooks, scripts, shot lists, captions & hashtags
   - 📄 A **Markdown report** is auto-saved to `outputs/markdown/`
3. **GET `/api/v1/status/{request_id}`** — Poll until `status: done`

## Tech Stack
- **FastAPI** — API framework
- **SQLite + SQLModel + Alembic** — Database & ORM
- **Celery + Redis** — Background task queue & worker
- **Tavily** — Real-time web search for trends
- **Anthropic Claude** — LLM for analysis & content generation
- **Scalar** — API documentation
    """,
    version="1.0.0",
    docs_url=None,
    redoc_url=None,
    lifespan=lifespan,
)

# Register API routes
app.include_router(router, prefix="/api/v1")

@app.get("/docs", include_in_schema=False)
async def scalar_html():
    return get_scalar_api_reference(
        openapi_url=app.openapi_url,
        title=app.title,
    )


@app.get("/", tags=["Health"])
async def root():
    return {
        "app": "TikTok Viral Trend Finder & Content Generator",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "api_prefix": "/api/v1",
        "endpoints": {
            "generate": "POST /api/v1/generate",
            "status": "GET /api/v1/status/{request_id}",
            "list": "GET /api/v1/requests",
        },
    }


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}
