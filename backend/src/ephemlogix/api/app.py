"""Main FastAPI application factory for EphemLogixAI."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ephemlogix.api.routes import router, session_store
from ephemlogix.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Lifespan context manager ensuring clean startup and teardown memory purge."""
    # Startup
    yield
    # Shutdown: zero out all memory
    session_store.purge()


def create_app() -> FastAPI:
    """Instantiate and configure the FastAPI application."""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.VERSION,
        description="Privacy-First Zero-Persistence Document Intelligence & Research Studio",
        lifespan=lifespan,
    )

    # CORS configuration for Vite frontend
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(router)
    return app


app = create_app()
