"""Synthetic checks for verifier v2 boundaries/field policy and blind error review.

Fixtures are not model quality, calibration or human-review evidence.
"""

import unicodedata

import pytest
from pydantic import ValidationError
from test_verifier import batch, pool, profile, value

from vidoclens.contracts.dataset import GoldReference
from vidoclens.contracts.models import Box, OCRSpan
from vidoclens.contracts.verification import VerificationDecision, VerifierConfig
from vidoclens.verify.occurrence import left_breaks_number, right_breaks_number
from vidoclens.verify.review import STRATA, make_review_packet, summarize_review
from vidoclens.verify.verifier import verify

V2 = dict(protocol="field_lexical_verifier_v2", numeric_boundary="digit_group_v2")


def v2(**extra):
    return VerifierConfig(**(V2 | {"require_field_support": False} | extra))


@pytest.mark.parametrize(
    "left,first,breaks",
    [
        ("15/08/2020", "13:22", False),
        ("Tổng:", "125", False),
        ("1", "250.000", True),
        ("1.250", "000", True),
        ("-", "12", True),
        ("x", "15,000", False),
    ],
)
def test_left_digit_group_boundary(left, first, breaks):
    assert left_breaks_number(left, first) is breaks


@pytest.mark.parametrize(
    "last,right,breaks",
    [
        ("125", "000", True),
        ("125", ".000", True),
        ("12", ",5", True),
        ("10", "%", True),
        ("92,000", "VND", False),
        ("92,000", "đ", False),
        ("13:22", "15/08/2020", False),
    ],
)
def test_right_digit_group_boundary(last, right, breaks):
    assert right_breaks_number(last, right) is breaks


@pytest.mark.parametrize(
    "answer,line,accepted",
    [
        ("13:22", "15/08/2020 13:22", True),
        ("125", "Tổng tiền 125 000", False),
        ("12", "Tổng tiền - 12", False),
        ("10", "VAT 10 %", False),
        ("92,000", "Tổng tiền 92,000 VND", True),
        ("12", "Tổng tiền 125.000", False),
        ("2020", "15/08/2020", False),
    ],
)
def test_v2_numeric_support_never_drops_number_parts(answer, line, accepted):
    decision = verify(value(answer, (line,), "Hóa đơn ghi gì?"), v2(), snap=True)
    assert (decision.status == "answered") is accepted
    if accepted:
        assert decision.answer_after == answer and not decision.snap_applied


def test_v1_keeps_historical_neighbor_rule_and_strict_field_gate():
    v = value("13:22", ("15/08/2020 13:22",), "Hóa đơn ghi gì?")
    assert verify(v, VerifierConfig(), snap=True).status == "abstained"
    assert verify(v, v2(require_field_support=True), snap=True).reason == "field_unknown"
    with pytest.raises(ValidationError, match="v1 verifier"):
        VerifierConfig(require_field_support=False)
    with pytest.raises(ValidationError, match="v1 verifier"):
        VerifierConfig(numeric_boundary="digit_group_v2")


def test_unknown_field_is_accepted_at_lower_rule_score():
    v = value("Cà phê sữa", ("Cà phê sữa",), "Món đầu tiên là gì?")
    unknown = verify(v, v2(), snap=True)
    assert unknown.status == "answered" and unknown.rule_score == 0.5
    assert unknown.parts[0].selected.field_status == "unknown"
    passed = verify(value("125", ("Tổng tiền 125",)), v2(), snap=True)
    assert passed.status == "answered" and passed.rule_score == 1.0


def test_wrong_field_still_abstains_and_unknown_needs_no_conflicting_label():
    wrong = value("200.000", ("Khách đưa 200.000",))
    assert verify(wrong, v2(), snap=True).reason == "wrong_field_risk"
    # A positively labelled occurrence keeps v1 behaviour despite a conflicting label elsewhere.
    both = value("200.000", ("Tổng tiền 200.000", "Khách đưa 200.000"))
    assert verify(both, v2(), snap=True).status == "answered"
    # Unlabelled evidence cannot win while the same text carries a conflicting field label.
    unknown_conflict = value("200.000", ("200.000", "Khách đưa 200.000"))
    assert verify(unknown_conflict, v2(), snap=True).reason == "wrong_field_risk"
    two_unknown = value("Cà phê", ("Cà phê", "Cà phê"), "Món nào?")
    assert verify(two_unknown, v2(), snap=True).reason == "ambiguous_span"


def test_ocr_confidence_is_a_score_feature_not_probability():
    v = value("125", ("Tổng tiền 125",))
    spans = [
        OCRSpan(
            span_id="s0",
            line_id="l0",
            reading_order=0,
            text_raw="Tổng tiền 125",
            text_nfc=unicodedata.normalize("NFC", "Tổng tiền 125"),
            box=Box(x0=0.05, x1=0.95, y0=0.05, y1=0.10),
            engine_score=0.8,
        )
    ]
    v = v.model_copy(update={"ocr": v.ocr.model_copy(update={"spans": spans})})
    decision = verify(v, v2(score_ocr_confidence=True), snap=True)
    assert decision.rule_score == pytest.approx(0.8)
    assert decision.calibrated_confidence is None
    missing = verify(value("125", ("Tổng tiền 125",)), v2(score_ocr_confidence=True), snap=True)
    assert missing.rule_score == pytest.approx(0.5)


def test_answered_decision_contract_rejects_field_conflict():
    decision = verify(value("125", ("Tổng tiền 125",)), v2(), snap=True)
    data = decision.model_dump()
    data["parts"][0]["selected"]["field_status"] = "fail"
    with pytest.raises(ValidationError, match="field conflict"):
        VerificationDecision.model_validate(data)


def test_blind_review_packet_strata_and_summary(tmp_path):
    values = [
        value("125", ("Tổng tiền 125",), index=1),
        value("999", ("Tổng tiền 999",), index=2),
        value("777", ("Tổng tiền 125",), index=3),
        value("555", ("Tổng tiền 125",), index=4),
    ]
    p = pool(values)
    prof = profile(config=v2())
    refs = [
        GoldReference(
            qid=v.prediction.qid,
            document_id=v.sample.question.document_id,
            answers=("125",) if i != 3 else ("555",),
        )
        for i, v in enumerate(values)
    ]
    packet, key, template = make_review_packet(
        p, batch(p, values, prof), [v.ocr for v in values], prof, refs, per_stratum=5
    )
    assert key["outcomes"] == {
        values[0].prediction.qid: "accepted_correct",
        values[1].prediction.qid: "accepted_wrong",
        values[2].prediction.qid: "abstained_raw_wrong",
        values[3].prediction.qid: "abstained_raw_correct",
    }
    assert set(key["strata"]) == set(STRATA) and key["strata"]["snapped"]["population"] == 0
    dumped = packet.model_dump_json()
    assert "accepted" not in dumped and "abstained" not in dumped and "gold" not in dumped
    review = dict(template, reviewer="Reviewer", image_inspection_attested=True)
    review["judgments"] = [
        dict(j, correctness="correct", semantic_field="correct", ocr_quality="good")
        for j in template["judgments"]
    ]
    summary = summarize_review(packet, key, review)
    assert summary["reviewed"] == 4 and summary["gold_modified"] is False
    assert summary["by_stratum"]["accepted_wrong"]["disagreements_with_automatic_gold_em"] == 1
    with pytest.raises(ValidationError, match="attestation"):
        summarize_review(packet, key, dict(review, image_inspection_attested=False))
    with pytest.raises(ValueError, match="exact packet"):
        summarize_review(packet, key, dict(review, judgments=review["judgments"][:2]))
    with pytest.raises(PermissionError, match="dev_select"):
        cal = pool(values, partition="dev_calibrate")
        make_review_packet(cal, batch(cal, values, prof), [], prof, refs)


def test_review_rejects_fixture_flag_mismatch():
    values = [value("125", ("Tổng tiền 125",))]
    p, prof = pool(values), profile(config=v2())
    refs = [
        GoldReference(
            qid=values[0].prediction.qid,
            document_id=values[0].sample.question.document_id,
            answers=("125",),
        )
    ]
    packet, key, template = make_review_packet(
        p, batch(p, values, prof), [values[0].ocr], prof, refs
    )
    review = dict(template, reviewer="R", image_inspection_attested=True, fixture_only=False)
    review["judgments"] = [
        dict(j, correctness="correct", semantic_field="correct", ocr_quality="good")
        for j in template["judgments"]
    ]
    with pytest.raises(ValueError, match="fixture"):
        summarize_review(packet, key, review)
