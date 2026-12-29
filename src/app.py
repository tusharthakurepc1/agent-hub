"""HTTP API for the agents. Routes live in src/routers/, one file per area.

Run from the repo root (uvicorn imports this file and serves `app`):
    uvicorn src.app:app --reload
    uvicorn src.app:app --reload --port 9000          # another port
    uvicorn src.app:app --host 0.0.0.0 --port 8000    # reachable from other machines

Endpoints (all under the /agent-hub prefix):
    GET  /agent-hub/health
    GET  /agent-hub/api/v1/platform/agent             list the agents and their ids
    POST /agent-hub/api/v1/platform/agent/{agent_id}  run one agent

    curl -X POST localhost:8000/agent-hub/api/v1/platform/agent/assistant \
         -H 'Content-Type: application/json' -d '{"message": "what is 37 * 41"}'

Errors always have the same shape: {"status": 404, "errors": [...], "detail": "..."}

Docs and a form to try it: http://localhost:8000/docs
"""
import logging
import os
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

import shared.config  # noqa: F401  loads .env
from src.routers.agent import router as agent_router
from src.routers.health import router as health_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting agent-hub (model: %s)", os.getenv("MODEL", "not set"))

    # Open the knowledge base now, so the first request doesn't wait for it (non-fatal)
    try:
        from agents.knowledge_agent.knowledge import COLLECTION_NAME
        from shared.db.chroma import get_chroma_client
        collection = get_chroma_client().get_or_create_collection(COLLECTION_NAME)
        logger.info("Knowledge base ready: %d chunks", collection.count())
    except Exception as e:
        logger.warning("Knowledge base warm-up failed (non-fatal): %s", e)

    # Check the model settings in .env (non-fatal: only chat agents need the model)
    try:
        from shared.llm import get_llm
        get_llm()
    except Exception as e:
        logger.warning("Model setup failed (non-fatal), chat agents will return 502: %s", e)

    yield

    # Shutdown
    logger.info("Shutting down agent-hub")


app = FastAPI(title="agent-hub", version="1.0.0", lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Return request-validation failures in the common error shape."""
    return JSONResponse(
        status_code=422,
        content={
            "status": 422,
            "errors": jsonable_encoder(exc.errors()),
            "detail": "Request validation failed",
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Return HTTPExceptions (e.g. 404 on unknown routes or agents) in the common error shape."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "status": exc.status_code,
            "errors": [],
            "detail": str(exc.detail),
        },
    )


api_router = APIRouter(prefix="/agent-hub")
api_router.include_router(health_router)

platform_router = APIRouter(prefix="/api/v1/platform")
platform_router.include_router(agent_router)

api_router.include_router(platform_router)
app.include_router(api_router)

