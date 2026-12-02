"""ADR-P6-005 load/stability tool. Fakes only: no model, GPU or network."""

import json

import pytest
from fastapi.testclient import TestClient
from test_serving import pipeline as fake_pipeline
from test_serving import png, wait_ready

from vidoclens.serving import loadtest
from vidoclens.serving.api import Policy, create_app


def test_plan_cycles_images_and_questions_and_marks_track_b():
    plan = loadtest.plan_requests(["a.png", "b.png"], ["q1"], 6, extract_every=3)
    assert [p["image"] for p in plan] == ["a.png", "b.png"] * 3
    assert [p["kind"] for p in plan] == ["vqa", "vqa", "extract"] * 2
    assert plan[2]["question"] is None and plan[0]["question"] == "q1"
    with pytest.raises(ValueError):
        loadtest.plan_requests([], ["q"], 1)


def test_run_and_summary_count_codes_errors_and_latency():
    plan = loadtest.plan_requests(["a.png"], ["q"], 5)
    replies = {
        0: (200, {"status": "answered", "reason": "supported"}),
        1: (200, {"status": "abstained", "reason": "teacher_verification_failed"}),
        2: (429, {"detail": {"code": "overloaded"}}),
        3: (500, {"detail": {"code": "inference_failed"}}),
    }

    def send(request):
        if request["index"] == 4:
            raise ConnectionError("down")
        return replies[request["index"]]

    rows, wall = loadtest.run_load(send, plan, concurrency=2)
    report = loadtest.summarize(rows, wall, concurrency=2)
    assert report["status_codes"] == {"200": 2, "429": 1, "500": 1, "None": 1}
    assert report["error_codes"] == {"overloaded": 1, "inference_failed": 1}
    assert report["response_status"] == {"answered": 1, "abstained": 1}
    assert report["abstain_reasons"] == {"teacher_verification_failed": 1}
    assert report["server_errors"] == 1 and report["transport_errors"] == 1
    assert report["all_ok"] is False and report["answers_scored"] is False
    assert report["latency_ok_seconds"]["p50"] is not None


def test_sender_against_fake_api_all_ok(tmp_path):
    image = tmp_path / "r.png"
    image.write_bytes(png())
    app = create_app(loader=fake_pipeline, policy=Policy(rate_per_minute=100))
    with TestClient(app) as client:
        wait_ready(client)
        send = loadtest.http_sender("http://testserver", client=client)
        plan = loadtest.plan_requests([image], ["Tổng tiền?"], 4, extract_every=4)
        rows, wall = loadtest.run_load(send, plan, concurrency=1)
    report = loadtest.summarize(rows, wall, concurrency=1)
    assert report["status_codes"] == {"200": 4} and report["all_ok"] is True


def test_access_code_is_sent_and_wrong_code_is_401(tmp_path):
    import hashlib

    image = tmp_path / "r.png"
    image.write_bytes(png())
    policy = Policy(access_sha256=hashlib.sha256(b"secret").hexdigest(), rate_per_minute=100)
    with TestClient(create_app(loader=fake_pipeline, policy=policy)) as client:
        wait_ready(client)
        plan = loadtest.plan_requests([image], ["q"], 1)
        good = loadtest.http_sender("http://testserver", "secret", client=client)
        bad = loadtest.http_sender("http://testserver", "nope", client=client)
        assert loadtest.run_load(good, plan, 1)[0][0]["status_code"] == 200
        assert loadtest.run_load(bad, plan, 1)[0][0]["status_code"] == 401


def test_cli_refuses_to_overwrite_report(tmp_path, monkeypatch):
    images = tmp_path / "images"
    images.mkdir()
    (images / "r.png").write_bytes(png())
    output = tmp_path / "report.json"
    monkeypatch.setattr(loadtest, "http_sender", lambda *a, **k: lambda r: (200, {"status": "x"}))
    argv = ["--base-url", "http://x", "--images", str(images), "--count", "3"]
    loadtest.main(argv + ["--output", str(output)])
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["requests"] == 3 and report["all_ok"] is True and len(report["rows"]) == 3
    assert "r.png" not in output.read_text(encoding="utf-8")  # no image names or bytes logged
    with pytest.raises(FileExistsError):
        loadtest.main(argv + ["--output", str(output)])
