from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from services.api.app.config import CORS_ORIGINS, SEED_DEMO_USERS
from services.api.app.database import SessionLocal
from services.api.app.routes.auth import router as auth_router
from services.api.app.routes.chat import router as chat_router
from services.api.app.routes.knowledge import router as knowledge_router
from services.api.app.seed import seed_demo_users
from sqlalchemy.exc import SQLAlchemyError


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    if SEED_DEMO_USERS:
        with SessionLocal() as db:
            seed_demo_users(db)
    yield


app = FastAPI(title="ResolveOps API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in CORS_ORIGINS],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(auth_router)
app.include_router(knowledge_router)
app.include_router(chat_router)


@app.exception_handler(SQLAlchemyError)
async def database_error_handler(_: Request, __: SQLAlchemyError) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={"detail": "Database temporarily unavailable"},
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "resolveops-api",
        "slice": "slice-1-fr001-fr005",
    }
