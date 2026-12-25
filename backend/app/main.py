import asyncio
import json
import logging
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path
from time import monotonic
from urllib.parse import urlsplit
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as HTTPError

from backend.app.uploads import decode, receive_image
from ml.common import MODELS, read
from ml.inference.fabric import FabricDetector
from ml.inference.stitch import StitchClassifier

logger = logging.getLogger("uvicorn.error")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", env_ignore_empty=True
    )
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_upload_mb: int = Field(default=10, gt=0)
    max_image_pixels: int = Field(default=25_000_000, gt=0)
    max_side: int = Field(default=4096, ge=640)
    conf_floor: float | None = None
    model_dir: Path = MODELS
    rate_limit: int = Field(default=60, gt=0)


FORM = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "required": ["file"],
                    "properties": {"file": {"type": "string", "format": "binary"}},
                }
            }
        },
    }
}


def error(status, message):
    codes = {
        400: "invalid_image",
        413: "too_large",
        415: "unsupported_type",
        422: "validation",
        429: "rate_limit",
        500: "internal",
        503: "not_ready",
    }
    return JSONResponse(
        {"error": {"code": codes.get(status, "http_error"), "message": message}},
        status_code=status,
    )


def create_app(settings=None):
    cfg = settings or Settings()
    origins = [o.strip() for o in cfg.allowed_origins.split(",") if o.strip()]
    for origin in origins:
        parsed = urlsplit(origin)
        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
            or parsed.username is not None
            or "*" in origin
            or any(c.isspace() for c in origin)
            or origin != f"{parsed.scheme}://{parsed.netloc}"
        ):
            raise ValueError("List exact HTTP(S) origins without credentials or paths")
        # Accessing .port also rejects non-numeric or out-of-range values.
        if parsed.port == 0:
            raise ValueError("Invalid origin port")
    clients = defaultdict(deque)
    models, metadata = {}, {}
    gate = asyncio.Semaphore(2)

    @asynccontextmanager
    async def lifespan(app):
        app.state.started = monotonic()
        models["fabric"] = FabricDetector(
            cfg.model_dir, max_side=cfg.max_side, conf_floor=cfg.conf_floor
        )
        if (cfg.model_dir / "stitch.onnx").is_file():
            models["stitch"] = StitchClassifier(cfg.model_dir, max_side=cfg.max_side)
        for name, model in models.items():
            report = read(cfg.model_dir / f"{name}_test_report.json")
            if (
                model.info["sha256"] != report["onnx_sha256"]
                or model.info["version"] != report["run_id"]
                or model.info["threshold"] != report["threshold"]
                or model.info["classes"] != list(report["per_class"])
            ):
                raise ValueError("Report, class order, threshold or graph do not match")
            metadata[name] = {**model.info, "evaluation": report}
        metadata["fabric"]["conf_floor"] = models["fabric"].floor
        try:
            yield
        finally:
            models.clear()
            metadata.clear()

    api = FastAPI(title="TexScan AI", lifespan=lifespan)

    # Inside CORS, outside routing. Starlette's generic exception handler
    # re-raises to the ASGI host, which otherwise logs exception details.
    @api.middleware("http")
    async def private_failures(request, call_next):
        try:
            return await call_next(request)
        except Exception:  # noqa: BLE001 - last HTTP boundary; never log upload details
            logger.error('{"event":"request_failed"}')
            return error(500, "Inspection failed. Please retry.")

    api.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    @api.exception_handler(HTTPError)
    async def http_error(request, exc):
        return error(exc.status_code, str(exc.detail))

    @api.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        return error(422, "Check request parameters.")

    @api.get("/api/health")
    async def health():
        return {
            "status": "ok" if len(models) == 2 else "partial",
            "uptime_s": monotonic() - api.state.started,
            "models": {
                k: {
                    "loaded": k in models,
                    "version": models[k].info["version"] if k in models else None,
                    "backend": "onnx" if k in models else None,
                }
                for k in ("fabric", "stitch")
            },
        }

    @api.get("/api/models")
    async def info():
        return metadata

    async def inspect(request: Request, name: str, **kwargs):
        if name not in models:
            raise HTTPException(503, "This inspection model is unavailable.")
        now = monotonic()
        key = request.client.host if request.client else "unknown"
        for client in list(clients):
            if clients[client][-1] <= now - 60:
                del clients[client]
        hits = clients[key]
        while hits and hits[0] <= now - 60:
            hits.popleft()
        if len(hits) >= cfg.rate_limit:
            raise HTTPException(429, "Too many inspections. Retry in a minute.")
        hits.append(now)
        async with gate:
            data = await receive_image(request, cfg.max_upload_mb * 1024 * 1024)

            def run():
                with decode(data, cfg.max_image_pixels) as image:
                    return models[name].predict(image, **kwargs)

            result = await run_in_threadpool(run)
        request_id = str(uuid4())
        logger.info(
            json.dumps(
                {
                    "event": "inference",
                    "request_id": request_id,
                    "module": name,
                    "inference_ms": result["inference_ms"],
                }
            )
        )
        return {"request_id": request_id, **result}

    @api.post("/api/v1/fabric/detect", openapi_extra=FORM)
    async def detect(request: Request, conf: float | None = Query(None, ge=0, le=1)):
        if conf is not None and conf < models["fabric"].floor:
            raise HTTPException(
                422, f"Confidence must be at least {models['fabric'].floor}."
            )
        return await inspect(request, "fabric", conf=conf)

    @api.post("/api/v1/stitch/classify", openapi_extra=FORM)
    async def classify(request: Request):
        return await inspect(request, "stitch")

    return api


app = create_app()
