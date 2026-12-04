"""Track B (ADR-P6-003): normalization, contracts, extraction over fakes, registration parity."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from test_serving import IDENTITY, LocalBackend, fake_ocr, fake_student, pipeline, png, wait_ready

from vidoclens.contracts.kie import KieField, KieResponse
from vidoclens.kie import normalize
from vidoclens.kie.questions import QUESTIONS
from vidoclens.serving.api import Policy, create_app
from vidoclens.verify.fields import question_field

ROOT = Path(__file__).resolve().parents[2]
REGISTRATION = json.loads((ROOT / "configs/kie/synthetic_kie_v1.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("125.000đ", "125000"),
        ("125.000 VND", "125000"),
        ("1.234.567", "1234567"),
        ("1,234,567₫", "1234567"),
        ("125000", "125000"),
        ("125.000", None),  # one group, no currency: thousands vs decimal undecidable
        ("1.234,5", None),
        ("12.5", None),
        ("abc", None),
        (None, None),
    ],
)
def test_total_normalization_never_guesses(raw, expected):
    assert normalize.total_amount(raw) == expected


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("05/03/2026", "2026-03-05"),
        ("5-3-2026", "2026-03-05"),
        ("2026-03-05", "2026-03-05"),
        ("05/03/26", None),  # two-digit year: century is not filled in
        ("31/02/2026", None),
        ("05/03/2026 14:05", None),
    ],
)
def test_date_normalization_is_partial_and_strict(raw, expected):
    assert normalize.timestamp(raw) == expected


def test_currency_only_from_explicit_symbol():
    assert normalize.currency("125.000đ") == "VND"
    assert normalize.currency("125.000") is None


def test_canonical_questions_equal_registration_and_map_to_one_field():
    assert QUESTIONS == {k: v["question"] for k, v in REGISTRATION["fields"].items()}
    expected = {
        "seller_name": "merchant",
        "seller_address": "address",
        "timestamp": "date",
        "total_amount": "total",
    }
    assert {k: question_field(q) for k, q in QUESTIONS.items()} == expected
    assert REGISTRATION["registered_before_model_evaluation"] is True


def ocr_receipt():
    return fake_ocr(
        (
            "Tên cửa hàng ABC",
            "Địa chỉ 12 Lê Lợi",
            "Ngày 05/03/2026",
            "Tổng tiền 125.000đ",
        )
    )


class FieldStudent:
    answers = {"cửa hàng": "ABC", "địa chỉ": "12 Lê Lợi", "ngày": "05/03/2026"}

    def __call__(self, sample, path):
        from vidoclens.contracts.evaluation import AnswerPrediction

        question = sample.question.question_raw.casefold()
        for cue, answer in self.answers.items():
            if cue in question:
                return AnswerPrediction(
                    qid=sample.question.qid, status="answered", answer_raw=answer
                )
        return AnswerPrediction(qid=sample.question.qid, status="answered", answer_raw="999")


def test_extract_runs_one_ocr_pass_and_keeps_raw_and_normalized_separate():
    ocr = ocr_receipt()
    backend = LocalBackend("125.000đ")
    result = pipeline(ocr=ocr, student=FieldStudent(), backend=backend).extract(
        png(), "cascade", "r1", QUESTIONS
    )
    assert len(ocr.calls) == 1
    total = result.fields["total_amount"]
    assert (total.raw, total.normalized, total.source) == ("125.000đ", "125000", "teacher")
    assert result.fields["timestamp"].normalized == "2026-03-05"
    assert result.fields["seller_name"].normalized is None
    assert result.currency.value == "VND" and result.timezone is None
    statuses = {k: f.status for k, f in result.fields.items()}
    assert result.status == ("complete" if set(statuses.values()) == {"answered"} else "partial")
    assert all(f.evidence for f in result.fields.values() if f.status == "answered")


def test_local_extract_abstains_without_fallback_and_reports_partial_status():
    backend = LocalBackend("125.000đ")
    result = pipeline(ocr=ocr_receipt(), student=fake_student("999"), backend=backend).extract(
        png(), "local", "r2", QUESTIONS
    )
    assert result.status == "abstained" and not backend.calls
    assert all(f.raw is None and f.normalized is None for f in result.fields.values())
    assert result.currency.value is None


def test_kie_contracts_refuse_inconsistent_states():
    with pytest.raises(ValidationError):
        KieField(status="answered", raw="1", source="student", reason="x")
    with pytest.raises(ValidationError):
        KieField(status="abstained", raw=None, normalized="1", reason="x")
    empty = KieField(status="abstained", reason="local_only")
    with pytest.raises(ValidationError):
        KieResponse(
            request_id="r",
            mode="local",
            status="partial",
            fields=dict.fromkeys(QUESTIONS, empty),
            identity=IDENTITY,
        )


def test_extract_endpoint_returns_json_fields():
    app = create_app(
        loader=lambda: pipeline(
            ocr=ocr_receipt(), student=FieldStudent(), backend=LocalBackend("125.000đ")
        ),
        policy=Policy(),
    )
    with TestClient(app) as client:
        wait_ready(client)
        response = client.post("/v1/extract", files={"image": ("r.png", png(), "image/png")})
        assert response.status_code == 200
        body = response.json()
        assert set(body["fields"]) == set(QUESTIONS) and body["mode"] == "cascade"
        assert body["fields"]["total_amount"]["normalized"] == "125000"
        metrics = client.get("/metrics").text
    assert 'vidoclens_requests_total{route="/v1/extract",status="200"} 1' in metrics
    assert 'vidoclens_stage_seconds_count{route="/v1/extract",stage="student"} 4' in metrics
    assert "đ" not in metrics and "normalized" not in metrics


def test_synthetic_render_is_deterministic_when_fonts_exist(tmp_path):
    from vidoclens.data import synth_receipts as sr
    from vidoclens.kie.synthetic import render_document

    config = REGISTRATION["generator_parameters"]
    try:
        fonts = sr.Fonts(config)
    except (OSError, ValueError):
        pytest.skip("registered fonts are only on the Windows generation host")
    fields = {k: v["renderer_field"] for k, v in REGISTRATION["fields"].items()}
    first = render_document(0, fonts, config, REGISTRATION["seed"], fields)
    second = render_document(0, fonts, config, REGISTRATION["seed"], fields)
    assert first[0] == second[0] and first[2] == second[2]


def test_run_and_score_use_registered_set_and_raw_exact(tmp_path):
    import hashlib
    import shutil

    from vidoclens.common.pilot import sha256
    from vidoclens.contracts.kie import KieGoldDocument, KieGoldField
    from vidoclens.contracts.models import Box
    from vidoclens.contracts.serving import ServingEvidence
    from vidoclens.filtering.io import write_model
    from vidoclens.kie import evaluate

    (tmp_path / "configs/kie").mkdir(parents=True)
    shutil.copy(ROOT / "configs/kie/synthetic_kie_v1.json", tmp_path / "configs/kie")
    box = Box(x0=0.1, y0=0.1, x1=0.5, y1=0.2)
    render, dedup = tmp_path / evaluate.RENDER, tmp_path / evaluate.DEDUP
    (tmp_path / "img").mkdir()
    gold = []
    for i in range(3):
        image = tmp_path / f"img/{i}.png"
        image.write_bytes(png(size=(10 + i, 10)))
        values = {
            "seller_name": ("ABC",),
            "seller_address": ("12 Lê Lợi",),
            "timestamp": ("05/03/2026",),
            "total_amount": ("125.000đ", "125.000"),
        }
        normalized = {"timestamp": "2026-03-05", "total_amount": "125000"}
        gold.append(
            KieGoldDocument(
                document_id=f"synthkie:{i:04d}",
                image_path=f"img/{i}.png",
                image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
                fields={
                    k: KieGoldField(answers=v, normalized=normalized.get(k), boxes=(box,))
                    for k, v in values.items()
                },
            )
        )
    render.mkdir(parents=True)
    (render / "gold.jsonl").write_text(
        "".join(g.model_dump_json() + "\n" for g in gold), encoding="utf-8"
    )
    write_model(
        render / "manifest.json",
        {
            "protocol": "synthetic_kie_render_v1",
            "complete": True,
            "files": {"gold.jsonl": sha256(render / "gold.jsonl")},
        },
    )
    dedup.mkdir(parents=True)
    write_model(
        dedup / "report.json",
        {
            "render_manifest_sha256": sha256(render / "manifest.json"),
            "quarantined": ["synthkie:0002"],
        },
    )
    write_model(dedup / "manifest.json", {"files": {"report.json": sha256(dedup / "report.json")}})

    class Fake:
        identity = IDENTITY

        def extract(self, payload, mode, request_id, questions):
            assert set(questions) == set(QUESTIONS) and mode == "cascade"
            ev = (ServingEvidence(text="x", boxes=(box,)),)
            fields = {
                "seller_name": KieField(
                    status="answered", raw="ABC", source="student", reason="supported", evidence=ev
                ),
                "seller_address": KieField(status="abstained", reason="local_only"),
                "timestamp": KieField(
                    status="answered",
                    raw="05/03/2026",
                    normalized="2026-03-05",
                    source="teacher",
                    reason="teacher_verified",
                    evidence=ev,
                ),
                "total_amount": KieField(
                    status="answered",
                    raw="125.000",
                    normalized=None,
                    source="teacher",
                    reason="teacher_verified",
                    evidence=ev,
                ),
            }
            return KieResponse(
                request_id=request_id,
                mode=mode,
                status="partial",
                fields=fields,
                identity=IDENTITY,
            )

    out = tmp_path / "artifacts/phase6/kie_eval_test"
    assert evaluate.run(tmp_path, None, out, pipeline=Fake()) == 2  # quarantined doc excluded
    report = evaluate.score(tmp_path, out)
    fields = report["fields"]
    assert report["documents"] == 2 and report["document_exact"] == 0
    assert fields["seller_name"]["exact"] == 1 and fields["seller_address"]["coverage"] == 0
    assert fields["total_amount"]["exact"] == 1  # bare value is a registered alternative
    assert fields["total_amount"]["normalized_exact"] == 0  # ambiguous "125.000" stays null
    assert fields["timestamp"]["normalized_exact"] == 1
    assert report["status_counts"]["partial"] == 2
