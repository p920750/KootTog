"""FastAPI Application for KootTog.

Provides REST APIs for feature flag synchronization with Flagsmith, local overrides,
audit trails, environment export preview, and static frontend hosting.
"""

from contextlib import asynccontextmanager
import json
import logging
import os
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
# Load environment configuration from .env if present
load_dotenv(PROJECT_ROOT / ".env")

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.database import (
    init_db,
    get_all_flags,
    get_flag_by_name,
    upsert_flag,
    delete_flag,
    get_audit_logs,
    add_audit_log,
    clear_audit_logs,
    DEFAULT_DB_PATH,
)
from backend.sync import sync_from_flagsmith, export_env_file, DEFAULT_ENV_FILEPATH
from demo_app import app as store_app

logger = logging.getLogger("koottog.api")
logging.basicConfig(level=logging.INFO)

DEFAULT_FLAGSMITH_URL = os.getenv("FLAGSMITH_API_URL", "http://localhost:8000/api/v1")
DEFAULT_FLAGSMITH_KEY = os.getenv("FLAGSMITH_ENVIRONMENT_KEY", "ser.demo-environment-key-koottog")


def seed_initial_demo_flags() -> None:
    """Auto-seed initial baseline flags on startup if the database is empty."""
    existing = get_all_flags()
    if existing:
        return
    logger.info("Fresh database detected. Auto-seeding initial baseline flags...")
    upsert_flag(
        name="checkout_theme",
        value="blue",
        enabled=True,
        is_multivariate=True,
        variants_json=json.dumps([
            {"value": "blue", "percentage_allocation": 25},
            {"value": "emerald", "percentage_allocation": 25},
            {"value": "purple", "percentage_allocation": 25},
            {"value": "amber", "percentage_allocation": 25},
        ]),
    )
    upsert_flag(
        name="search_v2",
        value="instant_search",
        enabled=True,
        is_multivariate=True,
        variants_json=json.dumps([
            {"value": "instant_search", "percentage_allocation": 50},
            {"value": "semantic_vector", "percentage_allocation": 50},
        ]),
    )
    upsert_flag(
        name="free_shipping_banner",
        value="orders_over_50",
        enabled=True,
        is_multivariate=True,
        variants_json=json.dumps([
            {"value": "orders_over_50", "percentage_allocation": 50},
            {"value": "orders_over_25", "percentage_allocation": 50},
        ]),
    )
    upsert_flag(
        name="product_base_price",
        value="50.00",
        enabled=True,
        is_multivariate=True,
        variants_json=json.dumps([
            {"value": "50.00", "percentage_allocation": 50},
            {"value": "75.00", "percentage_allocation": 50},
        ]),
    )
    add_audit_log(
        action="SYNC",
        flag_name="checkout_theme",
        details="Auto-seeded baseline flag for zero-configuration local experimentation",
    )
    add_audit_log(
        action="SYNC",
        flag_name="search_v2",
        details="Auto-seeded baseline flag for zero-configuration local experimentation",
    )
    export_env_file()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan context manager for startup and shutdown routines."""
    logger.info("Initializing KootTog database at %s", DEFAULT_DB_PATH)
    init_db()
    # Auto-seed initial flags if running in production/local dev (not in test isolation)
    if "test" not in str(DEFAULT_DB_PATH).lower() and os.getenv("TESTING") != "1":
        try:
            seed_initial_demo_flags()
        except Exception as seed_exc:
            logger.warning("Auto-seeding initial flags skipped: %s", seed_exc)
    # Ensure default .env.koottog is generated
    try:
        export_env_file()
    except Exception as exc:
        logger.warning("Initial env export skipped: %s", exc)
    yield
    logger.info("KootTog backend shutting down.")


app = FastAPI(
    title="KootTog Feature Flag Platform",
    description="Sync engine and local override management for Flagsmith (Toggle Wars Track 3)",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS configuration allowing cross-origin requests from frontend (e.g. Vercel)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static file serving
FRONTEND_DIR = PROJECT_ROOT / "frontend"
FRONTEND_DIR.mkdir(parents=True, exist_ok=True)


# Pydantic Request Models
class SyncRequest(BaseModel):
    api_url: Optional[str] = Field(None, description="Flagsmith API URL (e.g., http://localhost:8000/api/v1)")
    api_key: Optional[str] = Field(None, description="Flagsmith Environment Api-Key")
    fallback: bool = Field(False, description="Whether to fall back to offline snapshot if Flagsmith is unreachable")


class FlagRequest(BaseModel):
    name: str = Field(..., min_length=1, description="Unique flag identifier")
    value: Optional[str] = Field(None, description="Optional string/JSON flag value")
    enabled: bool = Field(False, description="Whether flag is active")
    is_multivariate: bool = Field(False, description="Whether flag has multivariate variants")
    variants_json: Optional[str] = Field("[]", description="JSON string of multivariate variants")


# ─── Page-Serving Routes ─────────────────────────────────────────────────────

@app.get("/", include_in_schema=False)
async def serve_root():
    """Serve the Dashboard page."""
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.get("/index.html", include_in_schema=False)
async def serve_index():
    """Serve the Dashboard page (explicit .html)."""
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.get("/simulator", include_in_schema=False)
async def serve_simulator():
    """Serve the A/B Simulator page."""
    return FileResponse(str(FRONTEND_DIR / "simulator.html"))


@app.get("/simulator.html", include_in_schema=False)
async def serve_simulator_html():
    """Serve the A/B Simulator page (explicit .html)."""
    return FileResponse(str(FRONTEND_DIR / "simulator.html"))


@app.get("/audit", include_in_schema=False)
async def serve_audit():
    """Serve the Audit Trail & .env Preview page."""
    return FileResponse(str(FRONTEND_DIR / "audit.html"))


@app.get("/audit.html", include_in_schema=False)
async def serve_audit_html():
    """Serve the Audit Trail & .env Preview page (explicit .html)."""
    return FileResponse(str(FRONTEND_DIR / "audit.html"))


@app.get("/config.js", include_in_schema=False)
async def serve_config_js():
    """Serve frontend runtime configuration script."""
    return FileResponse(str(FRONTEND_DIR / "config.js"), media_type="application/javascript")


@app.get("/health", summary="Health check endpoint for keep-alive monitoring")
async def health_check():
    """Return healthy status for Render and external uptime monitoring."""
    return {"status": "ok", "service": "koottog-backend"}


# Mount live consumer demo store
app.mount("/store", store_app)


# ─── API Routes ───────────────────────────────────────────────────────────────

@app.get("/api/config", summary="Get environment & Flagsmith target config")
async def get_config():
    """Return backend configuration with masked API key for UI display."""
    key = DEFAULT_FLAGSMITH_KEY
    if len(key) > 8:
        masked_key = f"{key[:4]}••••••••••••{key[-4:]}"
    else:
        masked_key = "••••••••••••"
    return {
        "status": "success",
        "api_url": DEFAULT_FLAGSMITH_URL,
        "api_key_masked": masked_key,
        "environment": "self-hosted",
        "description": "Flagsmith Local Engine",
    }


@app.post("/api/sync", summary="Synchronize flags from Flagsmith")
async def sync_flags(payload: SyncRequest):
    """Fetch flags from self-hosted Flagsmith instance, sync to SQLite, and export .env."""
    url = (payload.api_url or "").strip() or DEFAULT_FLAGSMITH_URL
    key = (payload.api_key or "").strip() or DEFAULT_FLAGSMITH_KEY
    try:
        synced = sync_from_flagsmith(
            api_url=url,
            api_key=key,
            fallback_on_unreachable=payload.fallback,
        )
        return {
            "status": "success",
            "message": f"Successfully synchronized {len(synced)} flag(s) from Flagsmith.",
            "count": len(synced),
            "flags": synced,
        }
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(val_err),
        ) from val_err
    except RuntimeError as run_err:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Flagsmith connection/sync error: {str(run_err)}",
        ) from run_err
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected synchronization failure: {str(exc)}",
        ) from exc


@app.get("/api/flags", summary="Get all flags")
async def list_flags():
    """Retrieve all flags stored in local SQLite."""
    flags = get_all_flags()
    return {
        "status": "success",
        "count": len(flags),
        "flags": flags,
    }


@app.post("/api/flags", summary="Create or update a flag override")
async def save_flag(payload: FlagRequest):
    """Create a new flag or override an existing flag locally, logging audit entry and updating .env."""
    flag_name = payload.name.strip()
    if not flag_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Flag name must not be empty.",
        )

    existing = get_flag_by_name(flag_name)
    action = "OVERRIDE" if existing else "CREATE"

    # Save to SQLite
    flag = upsert_flag(
        name=flag_name,
        value=payload.value,
        enabled=payload.enabled,
        is_multivariate=payload.is_multivariate,
        variants_json=payload.variants_json or "[]",
    )

    # Record Audit Log
    details = (
        f"{action} local flag: enabled={payload.enabled}, value={payload.value}, "
        f"is_multivariate={payload.is_multivariate}"
    )
    add_audit_log(action=action, flag_name=flag_name, details=details)

    # Refresh .env.koottog
    export_env_file()

    return {
        "status": "success",
        "action": action,
        "flag": flag,
    }


@app.delete("/api/flags/{flag_name}", summary="Delete a flag")
async def remove_flag(flag_name: str):
    """Delete a flag from SQLite, record audit log, and update .env."""
    clean_name = flag_name.strip()
    existing = get_flag_by_name(clean_name)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Flag '{clean_name}' not found.",
        )

    deleted = delete_flag(clean_name)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Flag '{clean_name}' could not be deleted.",
        )

    # Record Audit Log
    add_audit_log(
        action="DELETE",
        flag_name=clean_name,
        details=f"Deleted flag '{clean_name}' locally.",
    )

    # Refresh .env.koottog
    export_env_file()

    return {
        "status": "success",
        "message": f"Flag '{clean_name}' deleted successfully.",
    }


@app.get("/api/audit", summary="Get audit logs")
async def list_audit_logs(
    limit: int = Query(100, ge=1, le=1000, description="Max logs to return"),
    flag_name: Optional[str] = Query(None, description="Optional flag name filter"),
):
    """Retrieve audit logs, ordered newest first."""
    logs = get_audit_logs(limit=limit, flag_name=flag_name)
    return {
        "status": "success",
        "count": len(logs),
        "logs": logs,
    }


@app.delete("/api/audit", summary="Clear audit logs")
async def purge_audit_logs():
    """Clear all records from the audit trail."""
    count = clear_audit_logs()
    return {
        "status": "success",
        "message": f"Cleared {count} audit log records.",
        "deleted_count": count,
    }


@app.get("/api/env-preview", summary="Preview exported .env file")
async def preview_env_file():
    """Return raw text content of the generated .env.koottog file."""
    env_file = Path(DEFAULT_ENV_FILEPATH)
    if not env_file.exists():
        content = export_env_file()
    else:
        with open(env_file, "r", encoding="utf-8") as f:
            content = f.read()

    return {
        "status": "success",
        "filepath": str(env_file),
        "content": content,
    }


# Mount static files last so explicit routes take priority
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
