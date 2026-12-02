"""ADR-P6-005 precomputed web gallery: run/format logic with a fake API (no render, no model)."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from vidoclens.common.pilot import sha256
from vidoclens.kie.questions import QUESTIONS
from vidoclens.serving import gallery

ROOT = Path(__file__).resolve().parents[2]


def setup(tmp_path):
    registration = tmp_path / "reg.json"
    registration.write_text(
        json.dumps(
            {
                "protocol": "showcase_gallery_registration_v1",
                "registered_before_model_run": True,
                "test_or_ood_tuning_allowed": False,
                "questions": ["total_amount", "timestamp"],
            }
        ),
        encoding="utf-8",
    )
    render = tmp_path / "render"
    (render / "images").mkdir(parents=True)
    (render / "images/0001.jpg").write_bytes(b"jpeg-bytes")
    web = tmp_path / gallery.WEB_IMAGES
    web.mkdir(parents=True)
    (web / "0001.jpg").write_bytes(b"jpeg-bytes")
    summary = {
        "protocol": gallery.PROTOCOL,
        "registration_sha256": sha256(registration),
        "chosen": ["gallery:0001"],
    }
    (render / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    files = {n: sha256(render / n) for n in ("summary.json", "images/0001.jpg")}
    (render / "manifest.json").write_text(
        json.dumps({"protocol": gallery.PROTOCOL, "complete": True, "files": files}),
        encoding="utf-8",
    )
    return registration, render


def answer(image, question):
    if question == QUESTIONS["total_amount"]:
        return 200, {
            "status": "answered",
            "answer": "474,100₫",
            "reason": "teacher_supported",
            "source": "teacher",
            "evidence": [{"text": "474,100₫", "boxes": [{"x0": 0, "y0": 0, "x1": 1, "y1": 1}]}],
        }
    return 200, {"status": "abstained", "answer": None, "reason": "teacher_verification_failed"}


def test_run_records_every_registered_question_once_with_release_and_date(tmp_path):
    registration, render = setup(tmp_path)
    clock = lambda: datetime(2026, 12, 3, tzinfo=UTC)  # noqa: E731
    result = gallery.run(tmp_path, registration, render, answer, "abc123", clock=clock)
    items = result["items"]
    assert [i["question"] for i in items] == [QUESTIONS["total_amount"], QUESTIONS["timestamp"]]
    assert items[0]["status"] == "answered" and items[0]["evidence"]
    assert items[1]["status"] == "abstained" and items[1]["reason"] == "teacher_verification_failed"
    assert {i["release"] for i in items} == {"abc123"}
    assert {i["run_date"] for i in items} == {"2026-12-03"}
    assert items[0]["image"] == "gallery/images/0001.jpg"


def test_run_refuses_non_200_and_changed_images(tmp_path):
    registration, render = setup(tmp_path)
    with pytest.raises(RuntimeError):
        gallery.run(tmp_path, registration, render, lambda i, q: (503, {}), "r")
    (tmp_path / gallery.WEB_IMAGES / "0001.jpg").write_bytes(b"other")
    with pytest.raises(ValueError):
        gallery.run(tmp_path, registration, render, answer, "r")


def test_repo_registration_is_valid_and_uses_canonical_questions():
    registration = gallery.load_registration(ROOT / gallery.REGISTRATION)
    assert set(registration["questions"]) <= set(QUESTIONS)
    assert registration["documents_shown"] <= registration["documents_rendered"]
    fonts = registration["generator_parameters"]["fonts"]
    assert set(fonts) == {"dejavu_sans"}  # Mono/Serif rejected for Vietnamese rendering
