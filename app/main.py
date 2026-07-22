import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api import dialogs, meetings, summary
from app.core.config import get_settings
from app.core.exceptions import NotFoundError, UpstreamServiceError
from app.db.database import SessionLocal
from app.db.seed import import_if_empty

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("app.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up Meeting Transcript Backend...")
    settings = get_settings()
    db = SessionLocal()
    try:
        import_if_empty(db, settings)
    finally:
        db.close()
    logger.info("Startup complete.")
    yield
    logger.info("Shutting down.")


app = FastAPI(title="Meeting Transcript Backend", lifespan=lifespan)

app.include_router(meetings.router)
app.include_router(dialogs.router)
app.include_router(summary.router)


@app.exception_handler(NotFoundError)
async def not_found_handler(request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(UpstreamServiceError)
async def upstream_error_handler(request: Request, exc: UpstreamServiceError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": str(exc)})


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": exc.errors()})
