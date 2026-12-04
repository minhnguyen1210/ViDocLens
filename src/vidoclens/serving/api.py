"""HTTP boundary: real input validation and truthful readiness; inference via ``OnlinePipeline``.

ADR-P5-004: v1 is local-only. ``cascade`` means student + local fallback teacher on the same
host; no mode sends data to an external provider, and requests asking for it are refused.
ADR-P6-002: the pipeline loads in the background only when ``VIDOCLENS_SERVING_ROOT`` and
``VIDOCLENS_OCR_PYTHON`` are set; until it is ready, inference returns 503, never a fake answer.
ADR-P6-003: default mode ``cascade``; ``/v1/extract`` runs Track B; optional access code
(SHA-256 in env), global rate limit, CORS allowlist and docs switch for the public demo. Codes
are compared in constant time, never logged.
ADR-P6-006: internal ``GET /metrics`` (Prometheus text) and one JSON log line per non-health
request; neither carries request content.
"""

import asyncio
import hashlib
import hmac
import io
import os
import threading
import time
import uuid
import warnings
from collections import deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from PIL import Image, UnidentifiedImageError

from vidoclens import __version__
from vidoclens.serving.metrics import (
    CONTENT_TYPE,
    Metrics,
    log_request,
    request_logger,
    route_label,
)

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
QUEUE_CAPACITY = 4
ALLOWED_TYPES = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}
Mode = Literal["local", "cascade"]


def fail(status: int, code: str, message: str) -> None:
    raise HTTPException(status_code=status, detail={"code": code, "message": message})


async def validate_image(image: UploadFile) -> bytes:
    """Bound file bytes, verify actual format, reject animation and oversized images."""
    try:
        if image.content_type not in ALLOWED_TYPES:
            fail(415, "unsupported_media_type", "Use JPEG, PNG or WEBP.")
        data = bytearray()
        while chunk := await image.read(64 * 1024):
            data.extend(chunk)
            if len(data) > MAX_UPLOAD_BYTES:
                fail(413, "image_too_large", "Image must not exceed 10 MiB.")
        if not data:
            fail(422, "empty_image", "Image is empty.")
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as decoded:
                if decoded.format != ALLOWED_TYPES[image.content_type]:
                    fail(415, "image_type_mismatch", "Image bytes do not match the content type.")
                if decoded.width * decoded.height > MAX_IMAGE_PIXELS:
                    fail(413, "image_dimensions_too_large", "Image exceeds 20 million pixels.")
                if getattr(decoded, "n_frames", 1) > 1:
                    fail(415, "animated_image", "Use a single still image.")
                decoded.verify()
        return bytes(data)
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        fail(413, "image_dimensions_too_large", "Image dimensions are unsafe to decode.")
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        fail(422, "invalid_image", "Image cannot be decoded.")
    finally:
        await image.close()


def validate_external(allow_external: bool) -> None:
    """No external provider exists in v1 (ADR-P5-004); consent cannot enable one."""
    if allow_external:
        fail(403, "external_processing_disabled", "This server has no external provider.")


class Policy:
    """Public-exposure settings (ADR-P6-003). Defaults keep local development open."""

    def __init__(self, access_sha256=None, rate_per_minute=12, cors_origins=(), docs=True):
        if access_sha256 is not None and (
            len(access_sha256) != 64 or any(c not in "0123456789abcdef" for c in access_sha256)
        ):
            raise ValueError("access code hash must be lowercase SHA-256 hex")
        if rate_per_minute < 1:
            raise ValueError("rate limit must be positive")
        self.access_sha256 = access_sha256
        self.rate_per_minute = rate_per_minute
        self.cors_origins = tuple(cors_origins)
        self.docs = docs

    @classmethod
    def from_env(cls):
        origins = os.environ.get("VIDOCLENS_CORS_ORIGINS", "")
        return cls(
            access_sha256=os.environ.get("VIDOCLENS_ACCESS_CODE_SHA256") or None,
            rate_per_minute=int(os.environ.get("VIDOCLENS_RATE_LIMIT_PER_MINUTE", "12")),
            cors_origins=[o.strip() for o in origins.split(",") if o.strip()],
            docs=os.environ.get("VIDOCLENS_DISABLE_DOCS", "") != "1",
        )

    def allowed(self, code):
        if self.access_sha256 is None:
            return True
        if not code:
            return False
        digest = hashlib.sha256(code.encode("utf-8")).hexdigest()
        return hmac.compare_digest(digest, self.access_sha256)


class RateLimiter:
    """Server-wide sliding window; one GPU, so per-client fairness is out of scope."""

    def __init__(self, per_minute, clock=time.monotonic):
        self.limit, self.clock, self.calls = per_minute, clock, deque()
        self.lock = threading.Lock()

    def allow(self):
        with self.lock:
            now = self.clock()
            while self.calls and now - self.calls[0] >= 60:
                self.calls.popleft()
            if len(self.calls) >= self.limit:
                return False
            self.calls.append(now)
            return True


class ServingState:
    """Readiness reflects the real pipeline; load errors expose a code, never a traceback."""

    def __init__(self):
        self.pipeline = None
        self.reason = "model_not_configured"
        self.active = 0
        self.counter = threading.Lock()
        self.gpu = asyncio.Lock()

    def load(self, loader):
        self.reason = "model_loading"
        try:
            self.pipeline = loader()
            self.reason = None
        except Exception as error:
            self.reason = "model_load_failed:" + type(error).__name__


def env_loader():
    root = os.environ.get("VIDOCLENS_SERVING_ROOT")
    ocr_python = os.environ.get("VIDOCLENS_OCR_PYTHON")
    if not root or not ocr_python:
        return None

    def load():
        from vidoclens.serving.runtime import build_pipeline

        return build_pipeline(Path(root).resolve(), Path(ocr_python))

    return load


def create_app(loader=None, policy=None, clock=time.monotonic) -> FastAPI:
    state = ServingState()
    loader = loader if loader is not None else env_loader()
    policy = policy if policy is not None else Policy.from_env()
    limiter = RateLimiter(policy.rate_per_minute, clock)
    metrics = Metrics()
    logger = request_logger()

    @asynccontextmanager
    async def lifespan(app):
        if loader is not None:
            state.reason = "model_loading"
            threading.Thread(target=state.load, args=(loader,), daemon=True).start()
        yield
        ocr = getattr(state.pipeline, "ocr", None)
        if hasattr(ocr, "close"):
            ocr.close()

    docs = {} if policy.docs else {"docs_url": None, "redoc_url": None, "openapi_url": None}
    app = FastAPI(
        title="ViDocLens",
        version=__version__,
        description="Phase 6 serving",
        lifespan=lifespan,
        **docs,
    )
    if policy.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(policy.cors_origins),
            allow_methods=["GET", "POST"],
            allow_headers=["X-Access-Code"],
            allow_credentials=False,
            max_age=600,
        )
    app.state.serving = state
    app.state.policy = policy
    app.state.metrics = metrics

    @app.middleware("http")
    async def observe(request: Request, call_next):
        route = route_label(request.url.path)
        start = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            seconds = time.perf_counter() - start
            metrics.observe_request(route, status, seconds)
            if not route.startswith("/health/") and route != "/metrics":
                outcome = request.scope.get("vidoclens_outcome")
                log_request(logger, route, status, seconds, outcome)

    def gate(code):
        if not policy.allowed(code):
            fail(401, "access_denied", "A valid access code is required.")
        if not limiter.allow():
            fail(429, "rate_limited", "Too many requests; retry later.")

    async def run_on_gpu(work):
        """Readiness, bounded queue, one GPU job at a time; failures expose a code only."""
        if state.pipeline is None:
            fail(503, "model_not_ready", "Model is not loaded; no answer is produced.")
        with state.counter:
            if state.active >= 1 + QUEUE_CAPACITY:
                fail(429, "overloaded", "Server is busy; retry later.")
            state.active += 1
        try:
            async with state.gpu:
                return await run_in_threadpool(work)
        except HTTPException:
            raise
        except Exception:
            fail(500, "inference_failed", "Inference failed; no answer is produced.")
        finally:
            with state.counter:
                state.active -= 1

    @app.get("/health/live")
    def liveness() -> dict[str, str]:
        return {"status": "alive", "version": __version__}

    @app.get("/health/ready")
    def readiness() -> JSONResponse:
        if state.pipeline is None:
            return JSONResponse(
                status_code=503, content={"status": "not_ready", "reason": state.reason}
            )
        identity = state.pipeline.identity.model_dump(mode="json")
        return JSONResponse(status_code=200, content={"status": "ready", "identity": identity})

    @app.get("/metrics", include_in_schema=False)
    def metrics_text(x_access_code: Annotated[str | None, Header(max_length=256)] = None):
        """Internal only: the proxy does not forward it; still gated by the access code."""
        if not policy.allowed(x_access_code):
            fail(401, "access_denied", "A valid access code is required.")
        body = metrics.render(
            ready=state.pipeline is not None,
            queue_active=state.active,
            queue_capacity=1 + QUEUE_CAPACITY,
        )
        return Response(content=body, media_type=CONTENT_TYPE)

    def record(request, route, result, **extra):
        """Codes and timings only; the answer, question and evidence text never leave here."""
        metrics.observe_outcome(
            route,
            result.mode,
            result.status,
            extra.get("source"),
            extra.get("fallback_attempted", False),
            result.timings_ms,
        )
        request.scope["vidoclens_outcome"] = {
            "request_id": result.request_id,
            "mode": result.mode,
            "result": result.status,
            **extra,
            "timings_ms": result.timings_ms,
        }

    @app.post("/v1/vqa")
    async def vqa(
        request: Request,
        image: Annotated[UploadFile, File()],
        question: Annotated[str, Form(min_length=1, max_length=1000)],
        mode: Annotated[Mode, Form()] = "cascade",
        allow_external: Annotated[bool, Form()] = False,
        x_access_code: Annotated[str | None, Header(max_length=256)] = None,
    ):
        try:
            gate(x_access_code)
            if not question.strip():
                fail(422, "empty_question", "Question must contain text.")
            validate_external(allow_external)
        except HTTPException:
            await image.close()
            raise
        payload = await validate_image(image)
        result = await run_on_gpu(
            lambda: state.pipeline.vqa(payload, question, mode, uuid.uuid4().hex)
        )
        record(
            request,
            "/v1/vqa",
            result,
            source=result.source,
            reason=result.reason,
            fallback_attempted=result.fallback_attempted,
        )
        return JSONResponse(content=result.model_dump(mode="json"))

    @app.post("/v1/extract")
    async def extract(
        request: Request,
        image: Annotated[UploadFile, File()],
        mode: Annotated[Mode, Form()] = "cascade",
        allow_external: Annotated[bool, Form()] = False,
        x_access_code: Annotated[str | None, Header(max_length=256)] = None,
    ):
        """Track B (ADR-P6-003): four canonical questions over one OCR pass, same cascade."""
        from vidoclens.kie.questions import QUESTIONS

        try:
            gate(x_access_code)
            validate_external(allow_external)
        except HTTPException:
            await image.close()
            raise
        payload = await validate_image(image)
        result = await run_on_gpu(
            lambda: state.pipeline.extract(payload, mode, uuid.uuid4().hex, QUESTIONS)
        )
        record(
            request,
            "/v1/extract",
            result,
            fields={name: [f.status, f.source] for name, f in result.fields.items()},
        )
        return JSONResponse(content=result.model_dump(mode="json"))

    return app


app = create_app()
