from __future__ import annotations

import os

from fastapi import APIRouter, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.database import Base, engine
from app.routers.auth import router as auth_router
from app.routers.events import router as events_router
from app.routers.exports import router as exports_router
from app.routers.groups import router as groups_router
from app.routers.programs import router as programs_router
from app.routers.registrations import router as registrations_router
from app.routers.testsupport import router as test_support_router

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


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request, exc):
    code_map = {
        401: "UNAUTHENTICATED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        422: "VALIDATION_ERROR",
        409: "CONFLICT",
    }
    error_code = code_map.get(exc.status_code, "VALIDATION_ERROR")
    title_map = {
        401: "Neověřeno",
        403: "Zakázáno",
        404: "Nenalezeno",
        422: "Chyba validace",
        409: "Konflikt",
    }
    title = title_map.get(exc.status_code, "Chyba")
    if isinstance(exc.detail, dict):
        content = dict(exc.detail)
        if "type" not in content:
            content["type"] = "about:blank"
        if "status" not in content:
            content["status"] = exc.status_code
        if "code" not in content:
            content["code"] = error_code
        if "title" not in content:
            content["title"] = title
        return JSONResponse(
            status_code=exc.status_code,
            content=content,
            media_type="application/problem+json",
        )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "type": "about:blank",
            "status": exc.status_code,
            "code": error_code,
            "title": title,
            "detail": str(exc.detail),
        },
        media_type="application/problem+json",
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    errors_list = []
    for err in exc.errors():
        field_path = ".".join(str(loc) for loc in err["loc"])
        errors_list.append({
            "field": field_path,
            "code": "INVALID_FORMAT" if err["type"] != "missing" else "REQUIRED",
            "message": err["msg"],
        })
    return JSONResponse(
        status_code=422,
        content={
            "type": "about:blank",
            "status": 422,
            "code": "VALIDATION_ERROR",
            "title": "Neplatný vstup",
            "detail": "Validace vstupních dat selhala",
            "errors": errors_list,
        },
        media_type="application/problem+json",
    )


api_v1_router = APIRouter(prefix="/api/v1")


@api_v1_router.get("/health", tags=["test-support"])
def health_check() -> dict[str, str]:
    """Readiness probe matching openAPI.yaml /health."""
    return {"status": "ok"}


api_v1_router.include_router(auth_router)
api_v1_router.include_router(events_router)
api_v1_router.include_router(registrations_router)
api_v1_router.include_router(groups_router)
api_v1_router.include_router(programs_router)
api_v1_router.include_router(exports_router)
api_v1_router.include_router(test_support_router)

app.include_router(api_v1_router)
