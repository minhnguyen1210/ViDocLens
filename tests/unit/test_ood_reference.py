"""Reference OOD (ADR-P5-006): contracts, renderer references, converters and curation.

Synthetic stand-ins only; no model, OCR, dataset gold or real reviewer is involved.
"""

import io
import json
import math
from datetime import UTC, datetime
from pathlib import Path

import pytest
from PIL import Image

from vidoclens.contracts.models import Box
from vidoclens.contracts.ood_reference import (
    OODReferenceSet,
    OODReferenceTask,
    OODSpotCheckSubmission,
    OODSpotVerdict,
)
from vidoclens.contracts.ood_review import OODHumanLabel
from vidoclens.data import synth_receipts as sr
from vidoclens.filtering.io import digest
from vidoclens.verify import g5, ood_reference

ROOT = Path(__file__).resolve().parents[2]
REGISTRATION = ROOT / "configs/ood/reference_ood_v1.json"
H = "a" * 64


def make_task(doc, k, slice_="synthetic_vi_receipt", answer="25.000"):
    qid = f"{doc}:question:{k}"
    box = (Box(x0=0.1, y0=0.1, x1=0.2, y1=0.2),) if answer else ()
    return OODReferenceTask(
        qid=qid,
        document_id=doc,
        slice=slice_,
        source="s",
        image_path=f"img/{doc}.jpg",
        image_sha256=H,
        canonical_pixel_sha256=H,
        source_domain="d",
        shift_axes=("x",),
        rights_evidence_sha256=H,
        question="Tổng tiền?",
        question_type="Quantity",
        template_id="t",
        reference=OODHumanLabel(
            qid=qid,
            answerable=bool(answer),
            full_answers=(answer,) if answer else (),
            evidence_boxes=box,
        ),
        reference_origin="programmatic_render"
        if slice_ == "synthetic_vi_receipt"
        else "dataset_annotation",
    )


def make_set(n_a=10, n_b=6):
    tasks = [make_task(f"synthvi:{i:04d}", 0) for i in range(n_a)]
    tasks += [make_task(f"cord:{i:04d}", 0, "public_real_cross_lingual") for i in range(n_b)]
    return OODReferenceSet(
        fixture_only=True,
        registration_sha256=H,
        protected_inventory_sha256=H,
        dedup_evidence_sha256=H,
        local_research_rights_attested=True,
        max_spot_check_error_rate=0.03,
        tasks=tuple(tasks),
    )


def submission(packet, verdicts=None):
    verdicts = verdicts or {}
    return OODSpotCheckSubmission(
        packet_sha256=digest(packet),
        fixture_only=True,
        reviewer="r",
        reviewed_at=datetime.now(UTC),
        image_review_attested=True,
        answer_before_reveal_attested=True,
        verdicts=tuple(
            OODSpotVerdict(
                qid=t["qid"],
                verdict=verdicts.get(t["qid"], "correct"),
                note="" if t["qid"] not in verdicts else "sai",
            )
            for t in packet["tasks"]
        ),
    )


def test_task_rejects_receiptvqa_identity_origin_and_escaping_paths():
    with pytest.raises(ValueError):
        make_task("receiptvqa:1", 0)
    good = make_task("synthvi:0001", 0).model_dump()
    for change in ({"reference_origin": "dataset_annotation"}, {"image_path": "../x.jpg"}):
        with pytest.raises(ValueError):
            OODReferenceTask.model_validate(good | change)


def test_set_rejects_duplicates_and_inconsistent_documents():
    task = make_task("synthvi:0001", 0)
    with pytest.raises(ValueError, match="duplicate"):
        OODReferenceSet.model_validate(
            make_set().model_dump() | {"tasks": [task.model_dump(), task.model_dump()]}
        )
    other = make_task("synthvi:0001", 1).model_dump() | {"source_domain": "other"}
    with pytest.raises(ValueError, match="provenance"):
        OODReferenceSet.model_validate(
            make_set().model_dump() | {"tasks": [task.model_dump(), other]}
        )


def test_verdict_and_submission_need_reason_attestation_and_timezone():
    with pytest.raises(ValueError):
        OODSpotVerdict(qid="q", verdict="incorrect")
    packet = ood_reference.spot_packet(make_set())
    base = submission(packet).model_dump()
    for change in (
        {"answer_before_reveal_attested": False},
        {"reviewed_at": "2026-11-30T10:00:00"},
    ):
        with pytest.raises(ValueError):
            OODSpotCheckSubmission.model_validate(base | change)


def test_spot_packet_samples_twenty_percent_per_slice_deterministically():
    reference = make_set(10, 6)
    packet = ood_reference.spot_packet(reference)
    by_slice = {
        s: sum(t["slice"] == s for t in packet["tasks"])
        for s in ("synthetic_vi_receipt", "public_real_cross_lingual")
    }
    assert by_slice == {
        "synthetic_vi_receipt": math.ceil(10 * 0.2),
        "public_real_cross_lingual": math.ceil(6 * 0.2),
    }
    assert packet == ood_reference.spot_packet(reference)


def test_curation_accepts_excludes_flagged_and_rejects_over_threshold():
    reference = make_set(10, 6)
    packet = ood_reference.spot_packet(reference)
    report = ood_reference.curate(reference, submission(packet))
    assert report["human_review_requirement_met"] and report["qa_count"] == 16
    flagged = packet["tasks"][0]["qid"]
    report = ood_reference.curate(reference, submission(packet, {flagged: "incorrect"}))
    assert flagged in report["excluded_qids"] and not report["human_review_requirement_met"]
    assert report["qa_count"] == 15
    with pytest.raises(ValueError, match="exact packet"):
        bad = submission(packet).model_copy(update={"packet_sha256": H})
        ood_reference.curate(reference, bad)


def test_ai_spot_check_needs_evidence_and_is_never_reported_as_human():
    reference = make_set(10, 6)
    packet = ood_reference.spot_packet(reference)
    human = submission(packet).model_dump()
    with pytest.raises(ValueError, match="AI review requires"):
        OODSpotCheckSubmission.model_validate(human | {"reviewer_type": "ai"})
    with pytest.raises(ValueError, match="human submission"):
        OODSpotCheckSubmission.model_validate(human | {"ai_protocol_sha256": H})
    ai = OODSpotCheckSubmission.model_validate(
        human | {"reviewer_type": "ai", "ai_protocol_sha256": H, "blind_readings_sha256": H}
    )
    report = ood_reference.curate(reference, ai)
    assert report["spot_check_requirement_met"] and not report["human_review_requirement_met"]
    assert report["reviewer_type"] == "ai" and report["review_mode"].startswith("ai_")
    assert report["blind_readings_sha256"] == H
    assert any("not a human" in x for x in report["limitations"])
    human_report = ood_reference.curate(reference, submission(packet))
    assert (
        human_report["human_review_requirement_met"] and human_report["ai_protocol_sha256"] is None
    )


def test_ai_curation_requires_matching_frozen_readings(tmp_path, monkeypatch):
    reference = make_set(10, 6)
    packet = ood_reference.spot_packet(reference)
    readings = tmp_path / "blind_readings.jsonl"
    readings.write_text("{}\n", encoding="utf-8")
    ai = submission(packet).model_copy(
        update={"reviewer_type": "ai", "ai_protocol_sha256": H, "blind_readings_sha256": H}
    )
    path = tmp_path / "submission.json"
    path.write_text(ai.model_dump_json(), encoding="utf-8")
    monkeypatch.setattr(ood_reference, "check", lambda *a: None)
    monkeypatch.setattr(
        ood_reference, "read_model", lambda p, model: reference if p.name == "set.json" else ai
    )
    with pytest.raises(ValueError, match="blind readings"):
        ood_reference.write_curation(tmp_path, tmp_path, path, tmp_path / "out", readings)
    with pytest.raises(ValueError, match="blind readings"):
        ood_reference.write_curation(tmp_path, tmp_path, path, tmp_path / "out")


def _cord_row(lines):
    quad = {f"{a}{i}": 10 * i for a in "xy" for i in range(1, 5)}
    valid = [
        {
            "category": category,
            "group_id": group,
            "words": [{"text": t, "quad": quad, "is_key": 0} for t in words],
        }
        for category, group, words in lines
    ]
    meta = {"image_size": {"width": 100, "height": 100}}
    return {"ground_truth": json.dumps({"meta": meta, "valid_line": valid})}


def test_public_reference_rules_v2_drop_unverifiable_values():
    row = _cord_row(
        [
            ("total.total_price", 0, ["Rp", "35.000"]),
            ("total.cashprice", 1, ["50.000"]),
            ("menu.nm", 2, ["Fish", "n", "Chips"]),
            ("menu.cnt", 2, ["1", "x"]),
            ("menu.price", 2, ["65.000"]),
        ]
    )
    v1 = {kind.split(":")[0] for kind, *_ in ood_reference.cord_candidates(row)[0]}
    v2 = {kind.split(":")[0] for kind, *_ in ood_reference.cord_candidates(row, "v2")[0]}
    assert {"total.total_price", "menu.cnt"} <= v1
    assert v2 == {"total.cashprice", "menu.price"}
    sroie = {
        "words": ["Super Terminal Sdn Bhd", "01/APR/2017", "20/03/2018 10:00", "TOTAL 9.60"],
        "bboxes": [[0, 0, 1, 1]] * 4,
        "entities": {"company": "Super Terminal Sdn Bhd", "date": "01/APR/2017", "total": "9.60"},
        "image_size": {"width": 10, "height": 10},
    }
    assert [c[0] for c in ood_reference.sroie_candidates(sroie)[0]] == ["company", "date", "total"]
    assert [c[0] for c in ood_reference.sroie_candidates(sroie, "v2")[0]] == ["total"]


def test_wilson_upper_bound():
    assert ood_reference.wilson_upper(0, 0) == 1.0
    assert 0 < ood_reference.wilson_upper(0, 100) < 0.04


def test_cord_and_sroie_references_are_verbatim_visible_spans():
    def word(text, x):
        return {
            "text": text,
            "quad": {
                "x1": x,
                "x2": x + 10,
                "x3": x + 10,
                "x4": x,
                "y1": 5,
                "y2": 5,
                "y3": 15,
                "y4": 15,
            },
        }

    lines = [
        {"category": "menu.nm", "group_id": 1, "words": [word("NASI", 0), word("GORENG", 12)]},
        {"category": "menu.price", "group_id": 1, "words": [word("25.000", 40)]},
        {"category": "menu.nm", "group_id": 2, "words": [word("TEH", 0)]},
        {"category": "menu.price", "group_id": 2, "words": [word("5.000", 40)]},
        {"category": "total.total_price", "group_id": 3, "words": [word("30.000", 40)]},
    ]
    row = {
        "ground_truth": json.dumps(
            {"meta": {"image_size": {"width": 100, "height": 50}}, "valid_line": lines}
        )
    }
    candidates, size = ood_reference.cord_candidates(row)
    found = {c[0].split(":")[0]: c[3] for c in candidates}
    assert size == (100, 50)
    assert found["total.total_price"] == ["30.000"] and found["menu.price"] in (
        ["25.000"],
        ["5.000"],
    )
    assert found["first_item"] == ["NASI GORENG"] or found["first_item"] == ["TEH"]
    sroie = {
        "words": ["ABC SDN BHD", "DATE: 01/02/2019 10:00", "TOTAL:", "12.50"],
        "bboxes": [[0, 0, 10, 5], [0, 6, 10, 10], [0, 11, 5, 15], [6, 11, 10, 15]],
        "entities": {
            "company": "ABC SDN BHD",
            "date": "01/02/2019",
            "total": "12.50",
            "address": "x",
        },
        "image_size": {"width": 20, "height": 20},
    }
    out, _ = ood_reference.sroie_candidates(sroie)
    assert {c[0]: c[3] for c in out} == {
        "company": ["ABC SDN BHD"],
        "date": ["01/02/2019"],
        "total": ["12.50"],
    }


def test_vietnamese_amount_reading_and_homography_roundtrip():
    assert sr.read_vnd(1185800) == "Một triệu một trăm tám mươi lăm nghìn tám trăm đồng"
    assert sr.read_vnd(21000) == "Hai mươi mốt nghìn đồng"
    assert sr.read_vnd(105) == "Một trăm linh năm đồng"
    src = [(0, 0), (100, 0), (100, 200), (0, 200)]
    dst = [(10, 5), (115, 12), (108, 220), (2, 210)]
    h, inv = sr.homography(src, dst), sr.homography(dst, src)
    x, y = sr.apply_h(h, 30, 70)
    assert sr.apply_h(inv, x, y) == pytest.approx((30, 70), abs=1e-6)


def fonts_or_skip():
    config = sr.load_registration(REGISTRATION)["slices"]["synthetic_vi_receipt"]
    if not Path(config["font_dir"]).exists():
        pytest.skip("registered system fonts are only on the generation host")
    return sr.Fonts(config), config


def test_generator_is_deterministic_and_references_sit_inside_the_image():
    fonts, config = fonts_or_skip()
    first = sr.generate_document(3, fonts, config, 7)
    second = sr.generate_document(3, fonts, config, 7)
    assert first[0] == second[0] and first[2] == second[2]
    payload, meta, tasks = first
    assert Image.open(io.BytesIO(payload)).size == (meta["width"], meta["height"])
    assert tasks and all(
        0 <= b["x0"] < b["x1"] <= 1 and 0 <= b["y0"] < b["y1"] <= 1
        for t in tasks
        for b in t["boxes"]
    )
    for t in tasks:
        assert bool(t["answers"]) == bool(t["boxes"])


def test_g5_junit_parser_counts_failures(tmp_path):
    path = tmp_path / "j.xml"
    path.write_text(
        '<testsuite><testcase name="a"/><testcase name="b"><failure/></testcase></testsuite>',
        encoding="utf-8",
    )
    assert g5.junit(path) == (["a", "b"], 1)
