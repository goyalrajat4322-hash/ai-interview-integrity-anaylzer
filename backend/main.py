"""
AI Interview Integrity Analyzer — FastAPI Application Entry Point
"""

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

import database
from api.routes import router as api_router
from api.auth_routes import router as auth_router
from api.websocket import websocket_endpoint, get_pipeline
from config import CORS_ORIGINS

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup/shutdown lifecycle."""
    # ── Startup ──
    logger.info("=" * 60)
    logger.info("AI Interview Integrity Analyzer — Starting Up")
    logger.info("=" * 60)
    database.init_db()
    # Pre-load AI models (optional — can also lazy-load on first request)
    # get_pipeline()
    logger.info("Server ready. Waiting for connections...")
    yield
    # ── Shutdown ──
    logger.info("Shutting down...")


app = FastAPI(
    title="AI Interview Integrity Analyzer",
    description="Real-time AI-powered interview integrity analysis system",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── REST Routes ──
app.include_router(auth_router)
app.include_router(api_router)

# ── WebSocket Route ──
app.websocket("/ws/analyze")(websocket_endpoint)


@app.get("/")
async def root():
    return {
        "name": "AI Interview Integrity Analyzer",
        "version": "1.0.0",
        "docs": "/docs",
        "websocket": "/ws/analyze",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
