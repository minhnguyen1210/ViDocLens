"""Dev_calibrate input tooling: grid registration, rule replay and OCR bundle gate.

Synthetic report/pool stand-ins only; no model, OCR engine, dataset or gold is used.
"""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from vidoclens.common.pilot import sha256
from vidoclens.verify import calibration

ROOT = Path(__file__).resolve().parents[2]
REGISTRATION = ROOT / "configs/verifier/routing_grid_v1.json"


def point(threshold, em, coverage, gpu, dominated=False):
    return {
        "threshold": threshold,
        "metrics": {"strict_nfc_em": em},
        "local_coverage": coverage,
        "fallback_gpu_ms": gpu,
        "pareto_dominated": dominated,
    }


def test_registered_grid_is_sorted_unique_and_all_qids():
    registration = calibration.load_grid_registration(REGISTRATION)
    assert registration["thresholds"] == sorted(set(registration["thresholds"]))
    assert registration["fallback_eligibility"] == "all_qids"
    assert registration["cost_metric"] == "fallback_gpu_ms"


def test_grid_registration_rejects_unsorted_or_late(tmp_path):
    base = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    for change in (
        {"thresholds": [0.5, 0.4]},
        {"registered_before_calibration_metrics": False},
        {"partition": "test"},
        {"fallback_eligibility": "some"},
    ):
        path = tmp_path / "r.json"
        path.write_text(json.dumps(base | change), encoding="utf-8")
        with pytest.raises(ValueError, match="registration"):
            calibration.load_grid_registration(path)


def test_rule_picks_cheapest_point_within_em_gap():
    report = {
        "teacher_all_raw": {"strict_nfc_em": 0.60},
        "points": [
            point(0.0, 0.50, 0.4, 100),
            point(0.4, 0.59, 0.2, 400),
            point(0.5, 0.585, 0.25, 300),
            point(1.0, 0.61, 0.0, 1000),
        ],
    }
    assert calibration.rule_threshold(report, {"max_em_gap_to_teacher": 0.02}) == (
        0.5,
        "meets_em_gap",
    )


def test_rule_falls_back_to_highest_em_and_skips_dominated():
    report = {
        "teacher_all_raw": {"strict_nfc_em": 0.90},
        "points": [
            point(0.0, 0.50, 0.4, 100),
            point(0.4, 0.70, 0.2, 400),
            point(0.9, 0.80, 0.1, 500, dominated=True),
        ],
    }
    assert calibration.rule_threshold(report, {"max_em_gap_to_teacher": 0.02}) == (
        0.4,
        "highest_em_no_point_meets_gap",
    )
    with pytest.raises(ValueError, match="non-dominated"):
        calibration.rule_threshold(
            {"teacher_all_raw": {"strict_nfc_em": 0.5}, "points": [point(0, 0.5, 0, 1, True)]},
            {"max_em_gap_to_teacher": 0.02},
        )


def ocr_bundle(directory, *, complete=True):
    directory.mkdir()
    (directory / "ocr.jsonl").write_text("", encoding="utf-8")
    (directory / "summary.json").write_text(json.dumps({"pool_sha256": "p"}), encoding="utf-8")
    manifest = {
        "protocol": calibration.OCR_PROTOCOL,
        "complete": complete,
        "files": {n: sha256(directory / n) for n in ("ocr.jsonl", "summary.json")},
    }
    (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


def test_ocr_bundle_must_be_complete_unchanged_and_cover_pool(tmp_path, monkeypatch):
    sample = SimpleNamespace(question=SimpleNamespace(document_id="doc"), image_sha256="a" * 64)
    pool = SimpleNamespace(samples=[sample])
    monkeypatch.setattr(calibration, "digest", lambda _: "p")
    ocr_bundle(tmp_path / "partial", complete=False)
    with pytest.raises(ValueError, match="incomplete"):
        calibration.load_calibration_ocr(tmp_path / "partial", pool)
    ocr_bundle(tmp_path / "edited")
    (tmp_path / "edited" / "ocr.jsonl").write_text("x", encoding="utf-8")
    with pytest.raises(ValueError, match="checksum"):
        calibration.load_calibration_ocr(tmp_path / "edited", pool)
    ocr_bundle(tmp_path / "empty")
    with pytest.raises(ValueError, match="every document"):
        calibration.load_calibration_ocr(tmp_path / "empty", pool)
