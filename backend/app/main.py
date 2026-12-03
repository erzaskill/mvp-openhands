from __future__ import annotations

import os

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routers.auth import router as auth_router
from app.routers.events import router as events_router
from app.routers.test_support import router as test_support_router

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Registrační systém akcí pro skauty",
    version="1.0.0",
)

allowed_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in allowed_origins if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api_v1_router = APIRouter(prefix="/api/v1")


@api_v1_router.get("/health", tags=["test-support"])
def health_check() -> dict[str, str]:
    """Readiness probe matching openAPI.yaml /health."""
    return {"status": "ok"}


api_v1_router.include_router(auth_router)
api_v1_router.include_router(events_router)
api_v1_router.include_router(test_support_router)

app.include_router(api_v1_router)
