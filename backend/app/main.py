"""Point d'entrée FastAPI durci — AGROSMART AI Monolithe Modulaire (Sections 27, 28, 33, 35)."""
from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.logging_utils import configure_logging
from app.models import entities, v2_entities  # noqa: F401
from app.routers import auth, farms, governance, notebook, sync, system, v2_modules, weather

logger = configure_logging()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    settings.assert_production_safety()
    if settings.app_env != "production":
        Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        system.ensure_default_country(db)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="AGROSMART AI API",
        version="2.1.0",
        description=(
            "API Monolithe Modulaire AGROSMART AI (Tchad d'abord). "
            "Carnet de parcelle hors ligne, pluviométrie réelle, sols/irrigation, "
            "observations structurées, télé-conseil, revue agronomique humaine et météo sourcée."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Client-Operation-Id"],
    )

    @app.middleware("http")
    async def request_logging_and_security_headers(request: Request, call_next):
        req_id = f"req_{uuid.uuid4().hex[:12]}"
        request.state.request_id = req_id
        start = time.perf_counter()
        response = await call_next(request)
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)

        response.headers["X-Request-Id"] = req_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(self), camera=(self), microphone=(self)"
        if request.url.path.startswith(f"{settings.api_prefix}/auth"):
            response.headers["Cache-Control"] = "no-store"

        logger.info(
            "http_request",
            extra={
                "extra_fields": {
                    "request_id": req_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "latency_ms": latency_ms,
                }
            },
        )
        return response

    @app.exception_handler(HTTPException)
    async def uniform_http_exception_handler(request: Request, exc: HTTPException):
        req_id = getattr(request.state, "request_id", None)
        if isinstance(exc.detail, dict):
            code = exc.detail.get("code", f"HTTP_{exc.status_code}")
            message = exc.detail.get("message", "Erreur de requête.")
            details = {k: v for k, v in exc.detail.items() if k not in ("code", "message")}
        else:
            code = f"HTTP_{exc.status_code}"
            message = str(exc.detail)
            details = {}
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": code, "message": message, "details": details, "request_id": req_id}},
        )

    @app.exception_handler(RequestValidationError)
    async def uniform_validation_exception_handler(request: Request, exc: RequestValidationError):
        req_id = getattr(request.state, "request_id", None)
        fields = [
            {
                "field": ".".join(str(loc) for loc in err.get("loc", [])),
                "message": err.get("msg", "Champ invalide."),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Certains champs sont invalides ou manquants.",
                    "details": {"fields": fields},
                    "request_id": req_id,
                }
            },
        )

    @app.exception_handler(IntegrityError)
    async def uniform_integrity_exception_handler(request: Request, _exc: IntegrityError):
        req_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={
                "error": {
                    "code": "DATA_CONFLICT",
                    "message": "Conflit d'intégrité des données (doublon ou référence invalide).",
                    "details": {},
                    "request_id": req_id,
                }
            },
        )

    @app.exception_handler(Exception)
    async def uniform_unhandled_exception_handler(request: Request, exc: Exception):
        req_id = getattr(request.state, "request_id", None)
        logger.error(
            "unhandled_exception",
            extra={"extra_fields": {"request_id": req_id, "error_type": type(exc).__name__, "path": request.url.path}},
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Une erreur interne est survenue. Réessayez ou signalez l'incident avec l'identifiant de requête.",
                    "details": {},
                    "request_id": req_id,
                }
            },
        )

    prefix = settings.api_prefix
    app.include_router(system.router, prefix=prefix)
    app.include_router(auth.router, prefix=prefix)
    app.include_router(farms.router, prefix=prefix)
    app.include_router(notebook.router, prefix=prefix)
    app.include_router(sync.router, prefix=prefix)
    app.include_router(weather.router, prefix=prefix)
    app.include_router(governance.router, prefix=prefix)
    app.include_router(v2_modules.router, prefix=prefix)

    return app


app = create_app()
