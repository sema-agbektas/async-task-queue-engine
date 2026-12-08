import logging
import time
import uuid
from contextlib import asynccontextmanager

import redis.asyncio as aioredis
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from prometheus_client import make_asgi_app

from src.api.v1.routes.auth import router as auth_router
from src.api.v1.routes.task import router
from src.core.config import settings
from src.domain.exceptions.domain_exceptions import TaskNotFoundError
from src.infrastructure.logging_config import request_id_var, setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis = await aioredis.from_url(settings.REDIS_URL)
    yield
    await app.state.redis.aclose()


app = FastAPI(title="Async Task Queue Engine", version="1.1.0", lifespan=lifespan)
app.include_router(router)
app.include_router(auth_router)
app.mount("/metrics", make_asgi_app())
@app.exception_handler(TaskNotFoundError)
async def task_not_found_handler(request:Request,exc:TaskNotFoundError):
    return JSONResponse(status_code=404,content={"detail":str(exc)})
@app.exception_handler(PermissionError)
async def permission_error_handler(request:Request,exc:PermissionError):
    return JSONResponse(status_code=403,content={"detail":str(exc)})
setup_logging()
logger = logging.getLogger(__name__)


@app.middleware("http")
async def request_id_middleware(request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request_id_var.set(request_id)
    start = time.monotonic()
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    logger.info(
        "İstek tamamlandı",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": int((time.monotonic() - start) * 1000),
        },
    )
    return response