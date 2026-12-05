"""
Main FastAPI Application Entry Point
-----------------------------------
Initializes the FastAPI application, configures middleware,
starts background services, and registers all API routers.
"""

from dotenv import load_dotenv

load_dotenv()

import os

from fastapi import FastAPI
from fastapi import HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

import asyncio
import threading

# Database
from app.database import engine
import app.models  # Register SQLAlchemy metadata for migrations and tests.

# Routers
from app.routers import user, meal, meal_approval, grocery, health, mental
from app.routers.mental import router as stt_router
from app.routers import user_profile
from app.routers import exercise
from app.routers import api_exercise, api_grocery, api_health, api_mental_health, api_nutrition


# Logging
from app.core.logging_config import setup_logger

# ---------------------------------------------------------
# Environment Setup
# ---------------------------------------------------------

# Initialize logger
logger = setup_logger(__name__)

# ---------------------------------------------------------
# FastAPI App Initialization
# ---------------------------------------------------------

app = FastAPI(
    title="Wellness Guidance System",
    version="1.0.0"
)

logger.info("Starting Wellness Guidance System API")

  
# ---------------------------------------------------------
# Middleware Configuration
# ---------------------------------------------------------

_frontend_origins = [
    origin.strip().rstrip("/")
    for origin in os.getenv("FRONTEND_ORIGINS", "").split(",")
    if origin.strip()
]
if os.getenv("APP_ENV", "production").lower() == "production":
    _default_frontend_origins = [
        "https://alma-an-ai-powered-multi-agent-life.vercel.app",
        "https://alma-an-ai-powered-multi-age-git-63263c-sophiyaegeorges-projects.vercel.app",
        "https://alma-an-ai-powered-multi-agent-life-guardian-system-rcl0uwz6n.vercel.app",
        "https://alma-an-ai-powered-multi-agent-life-guardian-system-on1lhdmc7.vercel.app",
    ]
else:
    _default_frontend_origins = ["http://localhost:5173", "http://127.0.0.1:5173"]

# Keep the known production origins available even when Render also supplies
# FRONTEND_ORIGINS; this avoids an environment override dropping a live Vercel URL.
_frontend_origins = list(dict.fromkeys([*_frontend_origins, *_default_frontend_origins]))

app.add_middleware(
    CORSMiddleware,
    allow_origins=_frontend_origins,
    allow_credentials=False,  # Alma uses bearer tokens, not cross-site cookies.
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"],
    allow_headers=["Authorization", "Content-Type", "Accept", "X-Requested-With"],
)

logger.info("CORS middleware configured")


@app.get("/healthz", tags=["Health"], include_in_schema=False)
def health_check():
    """Render health check; return no database or credential details."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception as exc:
        logger.exception("Health check failed")
        raise HTTPException(status_code=503, detail="Service unavailable") from exc
    return {"status": "ok"}


# Schema creation is intentionally handled only by Alembic migrations.


# ---------------------------------------------------------
# Router Registration
# ---------------------------------------------------------

logger.info("Registering API routers")

app.include_router(user.router, prefix="/users", tags=["Users"])
app.include_router(meal.router, prefix="/nutrition", tags=["Nutrition"])
app.include_router(meal_approval.router, prefix="/meal-approval", tags=["Meal Approval"])
app.include_router(grocery.router, prefix="/grocery", tags=["Grocery"])
# app.include_router(router, prefix="/api")
app.include_router(health.router, prefix="/health", tags=["Health"])
# app.include_router(realtime_router, prefix="/realtime")
app.include_router(stt_router)
app.include_router(user_profile.router)
app.include_router(exercise.router, prefix="/exercise", tags=["Exercise"])
app.include_router(api_nutrition.router)
app.include_router(api_exercise.router)
app.include_router(api_health.router)
app.include_router(api_mental_health.router)
app.include_router(api_grocery.router)

logger.info("All routers registered successfully")




