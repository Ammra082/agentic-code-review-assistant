"""
FastAPI application entrypoint.

Configures:
- CORS middleware
- API router
- Database initialization on startup
- Workspace directory creation
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.api.websockets import router as ws_router
from app.db.init_db import init_db
from app.utils.config import settings
from app.utils.logging import configure_logging, get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — runs setup on startup and cleanup on shutdown."""
    configure_logging()
    logger.info("Starting Agentic Code Review Assistant backend...")

    # Ensure workspace directories exist
    Path(settings.temp_repos_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.jobs_dir).mkdir(parents=True, exist_ok=True)
    Path("./data").mkdir(parents=True, exist_ok=True)

    # Initialize DB
    init_db()

    logger.info("Backend ready", host=settings.backend_host, port=settings.backend_port)
    yield
    logger.info("Backend shutting down.")


app = FastAPI(
    title="Agentic Code Review Assistant",
    description="Automated code review, docstring generation, bug detection, and PR creation.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — allow frontend origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(router, prefix="")
app.include_router(ws_router, prefix="")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.backend_host,
        port=settings.backend_port,
        reload=True,
        log_level=settings.log_level.lower(),
    )
