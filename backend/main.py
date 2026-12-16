import logging
import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from backend.database.database import engine
from backend.ml.nlp_pipeline import get_model_status
from backend.models.models import init_db
from backend.routes.api import router, UPLOAD_DIR

# Configure structured application logging
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("resume_screening.main")

# Ensure database tables and safe schema migrations are ready
init_db()

# Ensure upload directory exists
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = FastAPI(
    title="AI-Powered Resume Screening & Job Description Matching API",
    description="Asynchronous REST API for semantic resume screening, ATS completeness scoring, and Explainable AI (XAI) insights.",
    version="1.0.0"
)

# Configure CORS from CORS_ORIGINS env var (comma-separated) or open wildcard for local/initial dev
raw_cors_origins = os.environ.get("CORS_ORIGINS", "*").strip()
if not raw_cors_origins or raw_cors_origins == "*":
    cors_origins = ["*"]
    cors_allow_credentials = False
else:
    cors_origins = [origin.strip().rstrip("/") for origin in raw_cors_origins.split(",") if origin.strip()]
    cors_allow_credentials = True

logger.info("Configured CORS origins: %s (allow_credentials=%s)", cors_origins, cors_allow_credentials)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")

FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
SERVE_FRONTEND = os.environ.get("SERVE_FRONTEND", "").lower() in {"1", "true", "yes"}


@app.get("/health")
def health_check():
    db_ok = False
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception as exc:
        logger.error("Health check database failure: %s", exc)

    models = get_model_status()
    payload = {
        "status": "healthy" if db_ok else "degraded",
        "database": "connected" if db_ok else "error",
        **models,
    }
    if not db_ok:
        return JSONResponse(status_code=503, content=payload)
    return payload


if SERVE_FRONTEND and (FRONTEND_DIST / "index.html").is_file():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_frontend(full_path: str):
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = (FRONTEND_DIST / full_path).resolve()
        if full_path and candidate.is_file() and candidate.is_relative_to(FRONTEND_DIST.resolve()):
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
else:
    @app.get("/")
    def read_root():
        return {
            "status": "online",
            "service": "AI Resume Screening Backend",
            "docs_url": "/docs",
            "api_prefix": "/api"
        }
