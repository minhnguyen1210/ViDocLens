"""ADR-P6-004 final-suite runner on synthetic fixtures: access locks, resume, seal, scoring.

No model, GPU, ReceiptVQA test row or OOD reference is read here.
"""

import hashlib
import io
import json
from pathlib import Path

import pytest
from PIL import Image
from test_silver import HASH
from test_verifier import profile

from vidoclens.contracts.dataset import GoldReference
from vidoclens.contracts.evaluation import AnswerPrediction
from vidoclens.contracts.models import Box, OCRResult, OCRSpan
from vidoclens.contracts.verification import RoutingPolicy
from vidoclens.data.receiptvqa import _read_final_test, load_questions
from vidoclens.filtering.io import digest
from vidoclens.final_suite import access, run
from vidoclens.final_suite.access import FinalSuiteGrant
from vidoclens.final_suite.plan import ARMS, SEEDS
from vidoclens.final_suite.score import check_seal, score
from vidoclens.verify.runtime import routing_implementation_hash

ALL = [f"{a}/{s}" for a in ARMS for s in SEEDS]


def test_test_split_stays_locked_without_verified_grant(tmp_path):
    with pytest.raises(PermissionError):
        load_questions(tmp_path / "missing.zip", split="test")
    with pytest.raises(PermissionError):
        _read_final_test(tmp_path / "missing.zip", HASH, FinalSuiteGrant(HASH, verified=False))
    with pytest.raises(PermissionError):
        _read_final_test(tmp_path / "missing.zip", HASH, object())


def test_grant_is_single_and_bound_to_plan(tmp_path):
    access.authorize(tmp_path, HASH, "owner: run once")
    with pytest.raises(FileExistsError):
        access.authorize(tmp_path, HASH, "again")
    assert access.check_grant(tmp_path, HASH).verified
    with pytest.raises(PermissionError):
        access.check_grant(tmp_path, "b" * 64)


def test_gold_needs_seal(tmp_path):
    seal = tmp_path / "seal.json"
    seal.write_text(json.dumps({"protocol": "other"}), encoding="utf-8")
    loaded = type("L", (), {"plan_sha256": HASH})()
    with pytest.raises(PermissionError):
        access.test_gold(tmp_path, loaded, FinalSuiteGrant(HASH, True), seal)


def tasks(root):
    out = []
    for d, (slice_, color) in enumerate(
        [("synthetic_vi_receipt", "white"), ("public_real_cross_lingual", "gray")]
    ):
        stream = io.BytesIO()
        Image.new("RGB", (20 + d, 20), color).save(stream, format="PNG")
        path = root / f"data/ood/{d}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(stream.getvalue())
        sha = hashlib.sha256(stream.getvalue()).hexdigest()
        for q in range(3):
            out.append(
                {
                    "qid": f"doc{d}:question:{q}",
                    "document_id": f"doc{d}",
                    "slice": slice_,
                    "image_path": f"data/ood/{d}.png",
                    "image_sha256": sha,
                    "question": "Tổng tiền?",
                }
            )
    return out


class FakeOcr:
    def __init__(self):
        self.calls = 0

    def __call__(self, document_id, path, image_sha256):
        self.calls += 1
        return OCRResult(
            document_id=document_id,
            image_sha256=image_sha256,
            engine="synthetic",
            engine_revision="1",
            preprocessing_hash=HASH,
            status="ok",
            spans=[
                OCRSpan(
                    span_id="s0",
                    line_id="l0",
                    reading_order=0,
                    text_raw="Tổng tiền 125",
                    text_nfc="Tổng tiền 125",
                    box=Box(x0=0.05, x1=0.95, y0=0.05, y1=0.1),
                )
            ],
        )


def test_campaign_resumes_seals_and_scores(tmp_path):
    root = tmp_path
    run_dir = root / "artifacts/run"
    run_dir.mkdir(parents=True)
    for p in run.SOURCES:  # sources manifest needs files; use fixture copies
        target = root / p
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("fixture " + p, encoding="utf-8")
    items = tasks(root)
    assert run.prepare(root, run_dir, ood=items) == 6
    ocr = FakeOcr()
    run.stage_ocr(root, run_dir, None, HASH, client=ocr)
    assert ocr.calls == 2  # one OCR per document
    run.stage_ocr(root, run_dir, None, HASH, client=ocr)
    assert ocr.calls == 2  # resume does not redo

    calls = []

    def factory(root_, files):
        def engine(sample, image):
            calls.append(files)
            answer = "125" if files == "P2/42" else "999"
            return AnswerPrediction(qid=sample.question.qid, status="answered", answer_raw=answer)

        return engine

    systems = {name: name for name in ALL}
    run.stage_students(root, run_dir, {"P2/42": "P2/42"}, engine_factory=factory)
    run.stage_students(root, run_dir, systems, engine_factory=factory)
    assert len(calls) == 12 * 6  # P2/42 was not redone on resume

    def generator(image, text):
        assert "Tổng tiền 125" in text
        return {"outcome": "answered", "raw_text": "125", "seconds": 0.5}

    run.stage_teacher(
        root,
        run_dir,
        type("T", (), {"input_mode": "image_ocr", "max_ocr_tokens": 4096})(),
        generator=generator,
    )
    prof = profile()
    routing = RoutingPolicy(
        verifier_profile_sha256=digest(prof),
        fixture_only=True,
        implementation_sha256=routing_implementation_hash(),
    )
    access.authorize(run_dir, HASH, "fixture")
    assert run.seal(root, run_dir, prof, routing, ALL) == 6
    with pytest.raises(FileExistsError):
        run.seal(root, run_dir, prof, routing, ALL)

    references = {}
    for t in items:
        unanswerable = t["qid"].endswith(":2")
        references[t["qid"]] = (
            None
            if unanswerable
            else GoldReference(qid=t["qid"], document_id=t["document_id"], answers=("125",))
        )
    report = score(run_dir, references, systems=ALL)
    synthetic = report["slices"]["ood:synthetic_vi_receipt"]
    assert synthetic["answerable"] == 2 and synthetic["unanswerable"] == 1
    assert synthetic["systems"]["P2/42"]["metrics"]["strict_nfc_em"] == 1
    assert synthetic["systems"]["L2/17"]["metrics"]["strict_nfc_em"] == 0
    assert synthetic["systems"]["P4"]["correct_abstention_unanswerable"] == 0
    comparisons = report["comparisons"]["ood:synthetic_vi_receipt"]
    assert comparisons["P4_cost"]["local_answers"] == 3  # supported student answers stay local
    assert comparisons["P2_vs_P1-size"]["primary"] is False  # only test is primary

    (run_dir / "teacher.jsonl").write_text("tampered\n", encoding="utf-8")
    with pytest.raises(ValueError, match="sealed files changed"):
        check_seal(run_dir)


def test_ood_wrapper_is_reserved_namespace_and_stable():
    task = {
        "qid": "cord:0000:question:0",
        "document_id": "cord:0000",
        "image_path": "data/x.png",
        "image_sha256": "c" * 64,
        "question": "Tổng tiền?",
    }
    a, b = run.ood_sample(task), run.ood_sample(task)
    assert a == b and a.question.archive_sha256 == run.OOD_NAMESPACE
    assert a.duplicate_group_id == "ood:cord:0000"
    assert Path(a.question.filename).name == "x.png"


class Ticks:
    """Each call advances one second, so ``Budget(hours=n / 3600)`` allows a few items."""

    def __init__(self):
        self.now = 0

    def __call__(self):
        self.now += 1
        return self.now


def env(packages="1", driver="617.42", gpu="NVIDIA GeForce RTX 3060"):
    return {
        "python": "3.11",
        "executable": "/venv/bin/python",
        "platform": "linux",
        "packages": {"torch": packages},
        "gpu_inventory": f"name, driver_version\n{gpu}, {driver}, 12288 MiB, 1 MiB",
    }


def prepared_run(root):
    run_dir = root / "artifacts/run"
    run_dir.mkdir(parents=True)
    for p in run.SOURCES:
        target = root / p
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("fixture " + p, encoding="utf-8")
    items = tasks(root)
    run.prepare(root, run_dir, ood=items)
    (run_dir / "environment.json").write_text(json.dumps(env()), encoding="utf-8")
    return run_dir, items


def test_budget_splits_stages_into_sessions_without_changing_rows(tmp_path):
    run_dir, _ = prepared_run(tmp_path)
    ocr = FakeOcr()
    budget = run.Budget(hours=3 / 3600, clock=Ticks())
    assert run.stage_ocr(tmp_path, run_dir, None, HASH, client=ocr, budget=budget) == (False, 1)
    assert run.stage_ocr(tmp_path, run_dir, None, HASH, client=ocr) == (True, 1)
    assert ocr.calls == 2

    def factory(root_, files):
        return lambda sample, image: AnswerPrediction(
            qid=sample.question.qid, status="answered", answer_raw=sample.question.qid[-1]
        )

    systems = {"P2/42": "a", "P1-size/42": "b"}
    first = run.stage_students(
        tmp_path,
        run_dir,
        systems,
        engine_factory=factory,
        budget=run.Budget(hours=8 / 3600, clock=Ticks()),
    )
    assert first[0] is False and 0 < first[1] < 12
    assert run.stage_students(tmp_path, run_dir, systems, engine_factory=factory)[0]
    rows = run._jsonl(run_dir / "predictions/P1-size-42.jsonl")
    assert [r["qid"] for r in rows] == [t["qid"] for t in run._jsonl(run_dir / "items.jsonl")]
    report = run.progress(run_dir, ["P2/42", "P1-size/42"])
    assert report["ocr"]["done"] == 2 and report["students"]["P2/42"]["done"] == 6
    assert report["teacher"]["remaining_hours"] is None  # not measured yet

    teacher = type("T", (), {"input_mode": "image_ocr", "max_ocr_tokens": 4096})()

    def generator(image, text):
        return {"outcome": "answered", "raw_text": "125", "seconds": 1.0}

    stopped = run.stage_teacher(
        tmp_path,
        run_dir,
        teacher,
        generator=generator,
        budget=run.Budget(hours=4 / 3600, clock=Ticks()),
    )
    assert stopped == (False, 2)
    assert run.stage_teacher(tmp_path, run_dir, teacher, generator=generator) == (True, 4)
    assert run.progress(run_dir, ["P2/42"])["teacher"]["remaining_hours"] == 0


def test_session_log_refuses_changed_environment_and_reports_drift(tmp_path):
    run_dir, _ = prepared_run(tmp_path)
    ocr = FakeOcr()

    def work(budget):
        return run.stage_ocr(tmp_path, run_dir, None, HASH, client=ocr, budget=budget)

    assert run.session(run_dir, "ocr", 3.5, work, env=env(driver="620.00"))["complete"]
    with pytest.raises(RuntimeError, match="environment changed"):
        run.session(run_dir, "ocr", 3.5, work, env=env(packages="2"))
    logged = run._jsonl(run_dir / "sessions.jsonl")
    assert len(logged) == 1 and logged[0]["gpu_driver"] == "620.00"
    assert logged[0]["hours_budget"] == 3.5

    tampered = dict(logged[0], environment_fingerprint="0" * 64)
    (run_dir / "sessions.jsonl").write_text(json.dumps(tampered) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="different environment"):
        run.seal(tmp_path, run_dir, profile(), None, [])
