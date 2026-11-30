"""ADR-P5-004 local fallback: prompt/OCR context, outcome mapping, profile binding, gate.

Synthetic fixtures only; no model, GPU, dataset or gold is used and no metric is claimed.
"""

import json
from pathlib import Path

import pytest

from vidoclens.common.pilot import sha256
from vidoclens.contracts.dataset import GoldReference
from vidoclens.contracts.fallback import LocalFallbackProfile
from vidoclens.contracts.local_teacher import LocalModelSnapshot
from vidoclens.contracts.models import OCRResult
from vidoclens.contracts.verification import (
    PipelineBinding,
    PredictionObservation,
    VerificationBatch,
)
from vidoclens.filtering.io import write_model
from vidoclens.teacher.raw_labels import PROMPT
from vidoclens.verify import fallback

ROOT = Path(__file__).resolve().parents[2]
REGISTRATION = ROOT / "configs/verifier/fallback_selection_v1.json"
H = "a" * 64


def ocr(lines, status="ok"):
    spans = [
        {
            "span_id": f"line-{i}",
            "line_id": f"line-{i}",
            "text_raw": text,
            "text_nfc": text,
            "box": {"x0": 0.1, "y0": 0.1 * i, "x1": 0.5, "y1": 0.1 * i + 0.05},
            "reading_order": order,
            "engine_score": 0.9,
        }
        for i, (order, text) in enumerate(lines)
    ]
    return OCRResult.model_validate(
        {
            "document_id": "doc",
            "engine": "paddleocr",
            "engine_revision": "x",
            "preprocessing_hash": H,
            "image_sha256": H,
            "status": status,
            "spans": spans,
        }
    )


def test_image_only_prompt_is_raw_single_v1_unchanged():
    assert fallback.prompt_text("image_only", "Tổng tiền?") == PROMPT + "Tổng tiền?"


def test_image_ocr_prompt_inserts_ordered_ocr_before_question():
    text = fallback.prompt_text("image_ocr", "Tổng tiền?", ocr([(2, "TỔNG 125.000"), (1, "ABC")]))
    assert text.startswith(PROMPT[: -len(fallback.QUESTION_PREFIX)])
    assert text.endswith("OCR:\nABC\nTỔNG 125.000\nCâu hỏi: Tổng tiền?")
    assert fallback.OCR_NOTE in text


def test_ocr_missing_and_over_cap_are_failures_not_truncation():
    with pytest.raises(LookupError, match="ocr_missing"):
        fallback.prompt_text("image_ocr", "q", None)
    with pytest.raises(LookupError, match="ocr_token_limit"):
        fallback.prompt_text("image_ocr", "q", ocr([(0, "a b c")]), max_ocr_tokens=2)


def test_outcomes_preserve_raw_and_never_answer_failures():
    assert fallback.classify(" 125.000đ\n", False) == ("answered", " 125.000đ\n")
    assert fallback.classify(" <unanswerable> ", False) == ("unanswerable", None)
    assert fallback.classify("  ", False) == ("blank", None)
    assert fallback.classify("long text", True) == ("cap", None)
    assert fallback.prediction("q", "unanswerable", None).status == "abstained"
    assert fallback.prediction("q", "runtime_error", None).status == "error"
    assert fallback.prediction("q", "answered", "x").answer_raw == "x"


def snapshot(tmp_path, model_id, revision):
    path = tmp_path / "snapshot.json"
    write_model(
        path,
        LocalModelSnapshot(model_id=model_id, model_revision=revision, files={"config.json": H}),
    )
    return path


def test_profile_binds_registration_prompt_and_implementation(tmp_path):
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    candidate = registration["candidates"]["q8b-image-ocr"]
    path = snapshot(tmp_path, candidate["model_id"], candidate["model_revision"])
    profile = fallback.make_profile(REGISTRATION, "q8b-image-ocr", path)
    assert profile.input_mode == "image_ocr"
    assert profile.registration_sha256 == sha256(REGISTRATION)
    assert profile.snapshot_manifest_sha256 == sha256(path)
    fallback.check_profile(profile, REGISTRATION)
    with pytest.raises(ValueError, match="differs"):
        fallback.check_profile(
            profile.model_copy(update={"input_mode": "image_only"}), REGISTRATION
        )


def test_profile_rejects_snapshot_of_another_model(tmp_path):
    path = snapshot(tmp_path, "Qwen/Qwen3-VL-4B-Instruct", "e" * 40)
    with pytest.raises(ValueError, match="registered candidate"):
        fallback.make_profile(REGISTRATION, "q8b-image", path)


def test_frozen_profile_requires_selection_evidence():
    fields = dict(
        candidate="q8b-image",
        registration_sha256=H,
        model_id="m/m",
        model_revision="b" * 40,
        snapshot_manifest_sha256=H,
        input_mode="image_only",
        prompt_sha256=H,
        implementation_sha256=H,
    )
    with pytest.raises(ValueError, match="selection evidence"):
        LocalFallbackProfile(**fields, status="frozen_dev_select")


def report_for(answers, outcomes, peak, n_correct_reference):
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    registration["reference_system"] = {"correct": n_correct_reference}
    references = [
        GoldReference(qid=f"q{i}", document_id="doc", answers=("gold",)) for i in range(10)
    ]
    rows, observations = [], []
    for i, (answer, outcome) in enumerate(zip(answers, outcomes, strict=True)):
        rows.append({"qid": f"q{i}", "outcome": outcome, "seconds": 1.0})
        observations.append(
            PredictionObservation(
                prediction=fallback.prediction(f"q{i}", outcome, answer),
                cost_micro_usd=0,
                external_requests=0,
                image_transmissions=0,
            )
        )
    binding = PipelineBinding(
        student_bundle_sha256=H,
        student_protocol_sha256=H,
        filter_config_sha256=H,
        fallback_profile_sha256=H,
        g4_evidence_sha256=H,
        fixture_only=True,
    )
    batch = VerificationBatch(
        pool_sha256=H,
        binding=binding,
        source="fallback_teacher",
        cache_regime="synthetic",
        observations=tuple(observations),
    )
    profile = LocalFallbackProfile(
        candidate="q8b-image",
        registration_sha256=H,
        model_id="m/m",
        model_revision="b" * 40,
        snapshot_manifest_sha256=H,
        input_mode="image_only",
        prompt_sha256=H,
        implementation_sha256=H,
    )
    summary = {"generation_seconds_total": 10.0, "peak_reserved_bytes": peak}
    return fallback.candidate_report(registration, profile, batch, rows, summary, references, {})


def test_gate_requires_strictly_more_correct_than_reference():
    answers = ["gold"] * 6 + [None] * 4
    outcomes = ["answered"] * 6 + ["unanswerable"] * 4
    passing = report_for(answers, outcomes, 6 * fallback.GIB, 5)
    assert passing["correct"] == 6 and passing["eligible"]
    tied = report_for(answers, outcomes, 6 * fallback.GIB, 6)
    assert not tied["constraints"]["strict_em_above_reference"] and not tied["eligible"]


def test_gate_rejects_runtime_errors_low_completion_and_memory():
    answers = ["gold"] * 8 + [None] * 2
    errors = report_for(answers, ["answered"] * 8 + ["runtime_error", "cap"], fallback.GIB, 0)
    assert not errors["constraints"]["runtime_errors_zero"]
    assert not errors["constraints"]["complete_outputs_at_least_90pct"]
    memory = report_for(answers, ["answered"] * 8 + ["blank"] * 2, 12 * fallback.GIB, 0)
    assert not memory["constraints"]["peak_reserved_at_most_11_gib"]
    assert memory["constraints"]["complete_outputs_at_least_90pct"]


def write_freeze(root, *, tamper=False):
    from vidoclens.filtering.io import digest
    from vidoclens.verify import fallback_freeze

    directory = root / fallback_freeze.FREEZE_DIR
    directory.mkdir(parents=True)
    (directory / "selection.json").write_text('{"selected": "q8b-image"}\n', encoding="utf-8")
    profile = LocalFallbackProfile(
        candidate="q8b-image",
        registration_sha256=H,
        model_id="m/m",
        model_revision="b" * 40,
        snapshot_manifest_sha256=H,
        input_mode="image_only",
        prompt_sha256=H,
        implementation_sha256=H,
        status="frozen_dev_select",
        selection_evidence_sha256=sha256(directory / "selection.json"),
    )
    write_model(directory / "profile.json", profile)
    write_model(
        directory / "manifest.json",
        {
            "protocol": fallback_freeze.PROTOCOL,
            "complete": True,
            "frozen_profile_sha256": digest(profile),
            "files": {n: sha256(directory / n) for n in fallback_freeze.FILES},
        },
    )
    if tamper:
        (directory / "selection.json").write_text('{"selected": null}\n', encoding="utf-8")
    return profile


def test_frozen_fallback_is_required_and_checksum_bound(tmp_path):
    from vidoclens.verify.fallback_freeze import frozen_fallback

    with pytest.raises(PermissionError, match="not frozen"):
        frozen_fallback(tmp_path)
    profile = write_freeze(tmp_path / "ok")
    assert frozen_fallback(tmp_path / "ok") == profile
    write_freeze(tmp_path / "bad", tamper=True)
    with pytest.raises(ValueError, match="checksum"):
        frozen_fallback(tmp_path / "bad")
