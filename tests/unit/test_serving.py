"""ADR-P6-002 online serving around the frozen cascade. Fakes only: no model, GPU or OCR."""

import hashlib
import io
import json
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pydantic import ValidationError
from test_silver import HASH
from test_verifier import profile

from vidoclens.contracts.cascade import FallbackReply
from vidoclens.contracts.evaluation import AnswerPrediction
from vidoclens.contracts.models import Box, OCRResult, OCRSpan
from vidoclens.contracts.serving import ServingEvidence, ServingIdentity, VqaResponse
from vidoclens.contracts.verification import RoutingPolicy
from vidoclens.filtering.io import digest
from vidoclens.ocr import paddle
from vidoclens.serving import ocr_worker
from vidoclens.serving.api import QUEUE_CAPACITY, Policy, create_app
from vidoclens.serving.ocr_client import OcrWorkerClient
from vidoclens.serving.online import ONLINE_ARCHIVE_SHA256, canonical_png, online_sample
from vidoclens.serving.pipeline import OnlinePipeline
from vidoclens.verify.runtime import routing_implementation_hash

ROOT = Path(__file__).resolve().parents[2]
IDENTITY = ServingIdentity(
    student_bundle_sha256=HASH,
    verifier_profile_sha256=HASH,
    routing_policy_sha256=HASH,
    fallback_profile_sha256=HASH,
    ocr_preprocessing_sha256=HASH,
    fixture_only=True,
)


def png(color="white", size=(16, 24)):
    stream = io.BytesIO()
    Image.new("RGB", size, color=color).save(stream, format="PNG")
    return stream.getvalue()


def fake_ocr(lines=("Tổng tiền 125",), *, fail=False):
    calls = []

    def run(document_id, path, image_sha256):
        calls.append(Path(path))
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == image_sha256
        if fail:
            raise RuntimeError("private OCR text")
        return OCRResult(
            document_id=document_id,
            image_sha256=image_sha256,
            engine="synthetic",
            engine_revision="1",
            preprocessing_hash=HASH,
            status="ok",
            spans=[
                OCRSpan(
                    span_id=f"s{i}",
                    line_id=f"l{i}",
                    reading_order=i,
                    text_raw=text,
                    text_nfc=text,
                    box=Box(x0=0.05, x1=0.95, y0=0.05 + i * 0.15, y1=0.10 + i * 0.15),
                )
                for i, text in enumerate(lines)
            ],
        )

    run.calls = calls
    return run


def fake_student(answer="125", *, fail=False):
    def run(sample, path):
        if fail:
            raise RuntimeError("CUDA out of memory")
        return AnswerPrediction(qid=sample.question.qid, status="answered", answer_raw=answer)

    return run


class LocalBackend:
    local = True
    fixture_only = True
    profile_sha256 = HASH

    def __init__(self, answer="125"):
        self.answer, self.images, self.calls = answer, {}, []

    def complete(self, request, *, timeout_seconds):
        path = self.images[request.sample.image_sha256]
        self.calls.append(path)
        assert path.is_file()
        return FallbackReply(
            request_sha256=digest(request),
            fixture_only=True,
            status="completed",
            prediction=AnswerPrediction(
                qid=request.sample.question.qid, status="answered", answer_raw=self.answer
            ),
            raw_response_sha256=HASH,
            actual_cost_micro_usd=0,
        )


def pipeline(*, ocr=None, student=None, backend=None, clock=time.monotonic):
    prof = profile()
    routing = RoutingPolicy(
        verifier_profile_sha256=digest(prof),
        fixture_only=True,
        implementation_sha256=routing_implementation_hash(),
    )
    return OnlinePipeline(
        profile=prof,
        routing=routing,
        identity=IDENTITY,
        ocr=ocr or fake_ocr(),
        student=student or fake_student(),
        backend=backend or LocalBackend(),
        clock=clock,
    )


def test_local_supported_student_answer_has_evidence_and_no_fallback():
    backend = LocalBackend()
    result = pipeline(backend=backend).vqa(png(), "Tổng tiền?", "local", "r1")
    assert (result.status, result.source, result.answer) == ("answered", "student", "125")
    assert result.evidence[0].text == "125" and result.evidence[0].boxes
    assert not backend.calls and not result.fallback_attempted and result.external_used is False
    assert {"ocr", "student", "verify_route", "total"} <= result.timings_ms.keys()


def test_local_mode_abstains_instead_of_calling_fallback():
    backend = LocalBackend()
    result = pipeline(student=fake_student("999"), backend=backend).vqa(
        png(), "Tổng tiền?", "local", "r2"
    )
    assert (result.status, result.reason, result.answer) == ("abstained", "local_only", None)
    assert not backend.calls and not result.evidence


def test_cascade_routes_once_to_local_fallback_and_verifies_teacher():
    backend = LocalBackend("125")
    result = pipeline(student=fake_student("999"), backend=backend).vqa(
        png(), "Tổng tiền?", "cascade", "r3"
    )
    assert (result.status, result.source, result.answer) == ("answered", "teacher", "125")
    assert result.fallback_attempted and len(backend.calls) == 1
    assert not backend.images and not backend.calls[0].exists()  # temp image removed


def test_unsupported_teacher_answer_still_abstains():
    result = pipeline(student=fake_student("999"), backend=LocalBackend("777")).vqa(
        png(), "Tổng tiền?", "cascade", "r4"
    )
    assert (result.status, result.reason) == ("abstained", "teacher_verification_failed")


@pytest.mark.parametrize(
    "kwargs,reason",
    [
        ({"ocr": fake_ocr(fail=True)}, "ocr_unavailable"),
        ({"student": fake_student(fail=True)}, "student_runtime_error"),
    ],
)
def test_engine_failures_abstain_without_fallback_or_private_text(kwargs, reason):
    backend = LocalBackend()
    result = pipeline(backend=backend, **kwargs).vqa(png(), "Tổng tiền?", "cascade", "r5")
    assert result.status == "abstained" and not backend.calls
    assert result.reason in {reason, "ocr_unavailable"}
    assert "private" not in result.model_dump_json() and "CUDA" not in result.model_dump_json()


def test_deadline_spent_before_fallback_never_calls_it():
    ticks = iter(range(0, 10_000, 30))
    backend = LocalBackend()
    result = pipeline(student=fake_student("999"), backend=backend, clock=lambda: next(ticks)).vqa(
        png(), "Tổng tiền?", "cascade", "r6"
    )
    assert (result.status, result.reason) == ("abstained", "request_deadline_exceeded")
    assert not backend.calls


def test_online_identity_is_reserved_namespace_and_exif_is_applied():
    sample = online_sample("b" * 64, "Tổng tiền?", "r7")
    assert sample.question.archive_sha256 == ONLINE_ARCHIVE_SHA256
    assert sample.question.document_id.startswith(f"receiptvqa:{ONLINE_ARCHIVE_SHA256}:")
    assert online_sample("b" * 64, "x", "r7").question.document_id == sample.question.document_id
    stream = io.BytesIO()
    image = Image.new("RGB", (10, 20))
    exif = image.getexif()
    exif[274] = 6  # rotate 90 degrees on display
    image.save(stream, format="JPEG", exif=exif)
    with Image.open(io.BytesIO(canonical_png(stream.getvalue()))) as canonical:
        assert canonical.size == (20, 10) and canonical.format == "PNG"
        assert not canonical.getexif()


def test_response_contract_refuses_unsupported_answers():
    with pytest.raises(ValidationError):
        VqaResponse(
            request_id="r",
            mode="local",
            status="answered",
            answer="1",
            source="student",
            reason="supported",
            identity=IDENTITY,
        )
    with pytest.raises(ValidationError):
        VqaResponse(
            request_id="r",
            mode="local",
            status="answered",
            answer="1",
            source="teacher",
            reason="x",
            identity=IDENTITY,
            evidence=(ServingEvidence(text="1", boxes=(Box(x0=0, y0=0, x1=1, y1=1),)),),
        )


def wait_ready(client, seconds=5):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        response = client.get("/health/ready")
        if response.status_code == 200 or "failed" in response.json().get("reason", ""):
            return response
        time.sleep(0.01)
    return response


def test_api_serves_real_pipeline_shape_after_background_load():
    with TestClient(create_app(loader=pipeline, policy=Policy())) as client:
        ready = wait_ready(client)
        assert ready.status_code == 200 and ready.json()["identity"]["fixture_only"] is True
        response = client.post(
            "/v1/vqa",
            data={"question": "Tổng tiền?", "mode": "local"},
            files={"image": ("r.png", png(), "image/png")},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["answer"] == "125" and body["source"] == "student"
        assert body["external_used"] is False and body["request_id"]


def test_api_load_failure_stays_not_ready_with_code_only():
    def broken():
        raise FileNotFoundError("/secret/path/weights")

    with TestClient(create_app(loader=broken, policy=Policy())) as client:
        ready = wait_ready(client)
        assert ready.status_code == 503
        assert ready.json()["reason"] == "model_load_failed:FileNotFoundError"
        assert "secret" not in ready.text
        response = client.post(
            "/v1/vqa",
            data={"question": "Tổng tiền?"},
            files={"image": ("r.png", png(), "image/png")},
        )
        assert response.status_code == 503


def test_api_overload_returns_429_before_inference():
    app = create_app(loader=pipeline, policy=Policy())
    with TestClient(app) as client:
        wait_ready(client)
        app.state.serving.active = 1 + QUEUE_CAPACITY
        response = client.post(
            "/v1/vqa",
            data={"question": "Tổng tiền?"},
            files={"image": ("r.png", png(), "image/png")},
        )
        assert response.status_code == 429 and response.json()["detail"]["code"] == "overloaded"


class FakeEngine:
    hash, revision = HASH, "fixture"

    def run(self, document_id, payload):
        if payload == b"boom":
            raise RuntimeError("private engine detail")
        return OCRResult(
            document_id=document_id,
            image_sha256=hashlib.sha256(payload).hexdigest(),
            engine="paddleocr",
            engine_revision="fixture",
            preprocessing_hash=HASH,
            status="empty",
        )


def test_ocr_worker_protocol_hash_check_and_redacted_errors(tmp_path):
    good, bad = tmp_path / "a.png", tmp_path / "b.png"
    good.write_bytes(b"img")
    bad.write_bytes(b"boom")
    requests = [
        {
            "document_id": "d",
            "image_path": str(good),
            "image_sha256": hashlib.sha256(b"img").hexdigest(),
        },
        {"document_id": "d", "image_path": str(good), "image_sha256": "0" * 64},
        {
            "document_id": "d",
            "image_path": str(bad),
            "image_sha256": hashlib.sha256(b"boom").hexdigest(),
        },
    ]
    out = io.StringIO()
    stdin = io.StringIO("".join(json.dumps(r) + "\n" for r in requests))
    ocr_worker.serve(tmp_path, stdin, out, engine=FakeEngine())
    lines = [json.loads(x) for x in out.getvalue().splitlines()]
    assert lines[0] == {"ready": True, "preprocessing_hash": HASH, "engine_revision": "fixture"}
    assert lines[1]["status"] == "empty"
    assert lines[2] == {"error": "image_hash_mismatch"}
    assert lines[3] == {"error": "ocr_runtime_error"}


WORKER = """
import hashlib, json, sys
ready = {"ready": True, "preprocessing_hash": sys.argv[1], "engine_revision": "x"}
print(json.dumps(ready), flush=True)
for line in sys.stdin:
    r = json.loads(line)
    if r["document_id"] == "hang":
        continue
    print(json.dumps({"document_id": r["document_id"], "image_sha256": r["image_sha256"],
        "engine": "paddleocr", "engine_revision": "x", "preprocessing_hash": sys.argv[1],
        "status": "empty"}), flush=True)
"""


def test_ocr_client_checks_identity_and_replaces_stuck_worker(tmp_path):
    client = OcrWorkerClient(sys.executable, tmp_path, expected_hash=HASH, timeout_seconds=2)
    client.command = [sys.executable, "-c", WORKER, HASH]
    try:
        assert client.start()["ready"] is True
        assert client("doc", tmp_path / "x.png", "c" * 64).status == "empty"
        with pytest.raises(TimeoutError):
            client("hang", tmp_path / "x.png", "c" * 64)
        assert not client.alive()
        assert client("doc", tmp_path / "x.png", "c" * 64).status == "empty"  # restarted
    finally:
        client.close()
    wrong = OcrWorkerClient(sys.executable, tmp_path, expected_hash=HASH, timeout_seconds=2)
    wrong.command = [sys.executable, "-c", WORKER, "f" * 64]
    with pytest.raises(RuntimeError, match="ocr_worker_identity_mismatch"):
        wrong.start()


def test_paddle_spans_and_frozen_calibration_preprocessing_hash():
    spans = paddle.spans_from_result(
        {
            "res": {
                "rec_texts": ["Tổng"],
                "rec_scores": [0.9],
                "rec_polys": [[[0, 0], [5, 0], [5, 2], [0, 2]]],
            }
        },
        10,
        4,
    )
    assert spans[0].box == Box(x0=0, y0=0, x1=0.5, y1=0.5) and spans[0].text_nfc == "Tổng"
    summary = ROOT / "artifacts/phase5/calibration_ocr_v1/summary.json"
    if not summary.is_file():
        pytest.skip("frozen calibration OCR artifact is local-only")
    frozen = json.loads(summary.read_text(encoding="utf-8"))["preprocessing_hash"]
    assert paddle.preprocessing_hash(ROOT) == frozen


def post(client, headers=None, **data):
    return client.post(
        "/v1/vqa",
        data={"question": "Tổng tiền?", **data},
        files={"image": ("r.png", png(), "image/png")},
        headers=headers or {},
    )


def test_default_mode_is_cascade_and_access_code_is_required_when_configured():
    code = "demo-code-123"
    policy = Policy(access_sha256=hashlib.sha256(code.encode()).hexdigest(), rate_per_minute=100)
    backend = LocalBackend("125")
    app = create_app(
        loader=lambda: pipeline(student=fake_student("999"), backend=backend), policy=policy
    )
    with TestClient(app) as client:
        wait_ready(client)
        assert post(client).status_code == 401
        denied = post(client, {"X-Access-Code": "wrong"})
        assert denied.status_code == 401 and denied.json()["detail"]["code"] == "access_denied"
        assert not backend.calls
        ok = post(client, {"X-Access-Code": code})
        assert ok.status_code == 200 and ok.json()["mode"] == "cascade"
        assert ok.json()["source"] == "teacher" and len(backend.calls) == 1
        assert code not in ok.text


def test_rate_limit_window_and_bad_hash_config():
    now = [0.0]
    app = create_app(loader=pipeline, policy=Policy(rate_per_minute=2), clock=lambda: now[0])
    with TestClient(app) as client:
        wait_ready(client)
        assert post(client, mode="local").status_code == 200
        assert post(client, mode="local").status_code == 200
        limited = post(client, mode="local")
        assert limited.status_code == 429 and limited.json()["detail"]["code"] == "rate_limited"
        now[0] = 61.0
        assert post(client, mode="local").status_code == 200
    with pytest.raises(ValueError):
        Policy(access_sha256="NOT-A-HASH")


def test_cors_allowlist_and_docs_switch():
    origin = "https://vidoclens.pages.dev"
    app = create_app(loader=None, policy=Policy(cors_origins=[origin], docs=False))
    with TestClient(app) as client:
        allowed = client.options(
            "/v1/vqa",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "x-access-code",
            },
        )
        assert allowed.headers.get("access-control-allow-origin") == origin
        other = client.options(
            "/v1/vqa",
            headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"},
        )
        assert "access-control-allow-origin" not in other.headers
        assert client.get("/docs").status_code == 404
        assert client.get("/openapi.json").status_code == 404


def test_metrics_count_routes_and_outcomes_without_request_content():
    app = create_app(loader=pipeline, policy=Policy(rate_per_minute=100))
    with TestClient(app) as client:
        wait_ready(client)
        assert post(client, mode="local").status_code == 200
        assert client.get("/admin-scan-xyz").status_code == 404
        response = client.get("/metrics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain; version=0.0.4")
    body = response.text
    assert "vidoclens_ready 1" in body
    assert 'vidoclens_requests_total{route="/v1/vqa",status="200"} 1' in body
    assert 'vidoclens_requests_total{route="other",status="404"} 1' in body
    assert (
        'vidoclens_outcomes_total{route="/v1/vqa",mode="local",status="answered",'
        'source="student"} 1' in body
    )
    assert 'vidoclens_request_seconds_bucket{route="/v1/vqa",le="+Inf"} 1' in body
    assert 'vidoclens_request_seconds_count{route="/v1/extract"} 0' in body
    assert "Tổng" not in body and "admin-scan" not in body


def test_metrics_histogram_is_cumulative_and_gated_by_access_code():
    from vidoclens.serving.metrics import Metrics

    metrics = Metrics()
    metrics.observe_request("/v1/vqa", 200, 3.0)
    metrics.observe_request("/v1/vqa", 200, 400.0)
    text = metrics.render(ready=False, queue_active=0, queue_capacity=5)
    assert 'le="2.5"} 0' in text and 'le="5"} 1' in text and 'le="180"} 1' in text
    assert 'vidoclens_request_seconds_bucket{route="/v1/vqa",le="+Inf"} 2' in text
    assert "vidoclens_ready 0" in text
    code = "metrics-code-1"
    policy = Policy(access_sha256=hashlib.sha256(code.encode()).hexdigest())
    with TestClient(create_app(loader=None, policy=policy)) as client:
        assert client.get("/metrics").status_code == 401
        assert client.get("/metrics", headers={"X-Access-Code": code}).status_code == 200


def test_request_log_is_one_json_line_without_content():
    import logging

    from vidoclens.serving.metrics import LOGGER

    records = []

    class Collect(logging.Handler):
        def emit(self, record):
            records.append(record.msg)

    handler = Collect()
    logging.getLogger(LOGGER).addHandler(handler)
    try:
        app = create_app(loader=pipeline, policy=Policy(rate_per_minute=100))
        with TestClient(app) as client:
            wait_ready(client)
            assert post(client, mode="local").status_code == 200
            client.get("/metrics")
    finally:
        logging.getLogger(LOGGER).removeHandler(handler)
    assert [r["route"] for r in records] == ["/v1/vqa"]
    record = records[0]
    assert set(record) == {
        "event",
        "ts",
        "route",
        "status",
        "duration_ms",
        "request_id",
        "mode",
        "result",
        "source",
        "reason",
        "fallback_attempted",
        "timings_ms",
    }
    assert record["status"] == 200 and record["result"] == "answered"
    assert {"ocr", "student", "total"} <= set(record["timings_ms"])
    text = json.dumps(record, ensure_ascii=False)
    assert "Tổng" not in text and "answer" not in record and "evidence" not in record
