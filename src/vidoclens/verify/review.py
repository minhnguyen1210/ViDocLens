"""Seeded blind human error review of verifier outcomes (dev_select only).

Reviewers see the image, question, the answer under review and OCR; never gold, the
verifier status or the sampling stratum. The privileged sampling key stays separate.
"""

import json
import zipfile
from collections import Counter
from pathlib import Path

from vidoclens.common.pilot import sha256
from vidoclens.contracts.silver_review import SilverReviewItem
from vidoclens.contracts.verifier_review import VerifierHumanReview, VerifierReviewPacket
from vidoclens.eval.metrics import score_answer
from vidoclens.eval.verification import references_for
from vidoclens.filtering.io import digest, revalidate, write_text_exclusive
from vidoclens.verify.bundle import decisions

STRATA = (
    "snapped",
    "accepted_correct",
    "accepted_wrong",
    "abstained_raw_correct",
    "abstained_raw_wrong",
)


def outcome_strata(pool, student, ocr, profile, references):
    """Return {qid: (stratum, gold_em_of_shown_answer, shown_answer)} for reviewable QA."""
    references = references_for(pool, references)
    gold = {r.qid: r.answers for r in references}
    raw = {o.prediction.qid: o.prediction for o in student.observations}
    result = {}
    for d in decisions(pool, student, ocr, profile)["P3-snap"]:
        if d.status == "answered":
            shown = d.answer_after
            correct = score_answer(shown, gold[d.qid]).strict_nfc_em == 1
            stratum = (
                "snapped"
                if d.snap_applied
                else ("accepted_correct" if correct else "accepted_wrong")
            )
        else:
            shown = raw[d.qid].answer_raw
            if raw[d.qid].status != "answered" or not shown:
                continue  # Nothing for a human to judge; reported as excluded.
            correct = score_answer(shown, gold[d.qid]).strict_nfc_em == 1
            stratum = "abstained_raw_correct" if correct else "abstained_raw_wrong"
        result[d.qid] = (stratum, int(correct), shown)
    return result


def make_review_packet(pool, student, ocr, profile, references, *, per_stratum=20, seed=42):
    if not isinstance(per_stratum, int) or per_stratum < 1:
        raise ValueError("per_stratum must be positive")
    if pool.partition != "dev_select":
        raise PermissionError("verifier error review belongs to dev_select")
    ocr = [revalidate(r) for r in ocr]
    outcomes = outcome_strata(pool, student, ocr, profile, references)
    samples = {s.question.qid: s for s in pool.samples}
    by_document = {r.document_id: r for r in ocr}
    selected, strata = {}, {}
    for name in STRATA:
        population = sorted(q for q, v in outcomes.items() if v[0] == name)
        chosen = sorted(population, key=lambda q: (digest([seed, name, q]), q))[:per_stratum]
        strata[name] = {
            "population": len(population),
            "sampled": len(chosen),
            "inclusion_probability": len(chosen) / len(population) if population else None,
        }
        selected.update({q: name for q in chosen})
    qids = sorted(selected, key=lambda q: (digest(["blind_order", seed, q]), q))
    if not qids:
        raise ValueError("no verifier outcomes to review")
    packet = VerifierReviewPacket(
        pool_sha256=digest(pool),
        student_sha256=digest(student),
        profile_sha256=digest(profile),
        fixture_only=profile.binding.fixture_only,
        seed=seed,
        per_stratum=per_stratum,
        items=tuple(
            SilverReviewItem(
                sample=samples[q],
                answer_raw=outcomes[q][2],
                ocr=by_document.get(samples[q].question.document_id),
            )
            for q in qids
        ),
    )
    key = {
        "protocol": "verifier_review_sampling_key_v1",
        "packet_sha256": digest(packet),
        "strata": strata,
        "outcomes": selected,
        "gold_em": {q: outcomes[q][1] for q in qids},
        "excluded_without_answer": len(pool.samples) - len(outcomes),
        "sampling_unit": "QA within verifier outcome stratum",
        "population_accuracy_claim": False,
    }
    template = {
        "protocol": "verifier_human_review_v1",
        "packet_sha256": digest(packet),
        "fixture_only": packet.fixture_only,
        "annotator_kind": "human",
        "reviewer": "",
        "image_inspection_attested": False,
        "judgments": [
            {
                "qid": q,
                "correctness": None,
                "semantic_field": None,
                "ocr_quality": None,
                "error_tags": [],
                "note": "",
            }
            for q in qids
        ],
    }
    return packet, key, template


def summarize_review(packet, key, review):
    packet = revalidate(packet)
    review = VerifierHumanReview.model_validate(
        review if isinstance(review, dict) else review.model_dump()
    )
    qids = {i.sample.question.qid for i in packet.items}
    if (
        key.get("protocol") != "verifier_review_sampling_key_v1"
        or key.get("packet_sha256") != digest(packet)
        or review.packet_sha256 != digest(packet)
        or review.fixture_only != packet.fixture_only
        or set(key.get("outcomes", {})) != qids
        or set(key.get("gold_em", {})) != qids
        or {r.qid for r in review.judgments} != qids
        or set(key.get("strata", {})) != set(STRATA)
        or any(v not in STRATA for v in key["outcomes"].values())
    ):
        raise ValueError("human review must cover the exact packet and fixture provenance")
    judgments = {r.qid: r for r in review.judgments}
    summaries = {}
    for name in STRATA:
        rows = [q for q, group in key["outcomes"].items() if group == name]
        declared = key["strata"][name]
        if declared["sampled"] != len(rows) or declared["population"] < len(rows):
            raise ValueError("sampling key counts mismatch")
        summaries[name] = declared | {
            "human_correctness_counts": dict(Counter(judgments[q].correctness for q in rows)),
            "disagreements_with_automatic_gold_em": sum(
                judgments[q].correctness
                not in {"correct" if key["gold_em"][q] else "wrong", "uncertain"}
                for q in rows
            ),
            "semantic_field_counts": dict(Counter(judgments[q].semantic_field for q in rows)),
            "ocr_quality_counts": dict(Counter(judgments[q].ocr_quality for q in rows)),
            "error_tags": dict(Counter(t for q in rows for t in set(judgments[q].error_tags))),
        }
    return {
        "protocol": "verifier_human_review_summary_v1",
        "packet_sha256": digest(packet),
        "review_sha256": digest(review),
        "profile_sha256": packet.profile_sha256,
        "fixture_only": packet.fixture_only,
        "reviewer": review.reviewer,
        "reviewed": len(qids),
        "by_stratum": summaries,
        "human_attestation_received": True,
        "gold_modified": False,
        "limitations": [
            "reviewer identity and image inspection are attestations, not authentication",
            "stratified sample counts are not whole-pool accuracy; no independent-QA CI",
            "human disagreement with gold is reported, never written back to gold",
            "dev_select findings cannot be re-tuned on dev_calibrate, test or OOD",
        ],
    }


def extract_images(archive, samples, directory):
    """Copy only image members (never annotations) by unique stem and verify bytes."""
    directory.mkdir(parents=True, exist_ok=False)
    paths = {}
    with zipfile.ZipFile(archive) as source:
        by_stem = {}
        for name in source.namelist():
            if not name.endswith("/"):
                by_stem.setdefault(Path(name).stem, []).append(name)
        for sample in samples:
            if sample.image_sha256 in paths:
                continue
            members = by_stem.get(Path(sample.question.filename).stem, [])
            if len(members) != 1:
                raise ValueError("ambiguous image member")
            path = directory / (sample.image_sha256 + ".jpg")
            path.write_bytes(source.read(members[0]))
            if sha256(path) != sample.image_sha256:
                raise ValueError("image bytes mismatch")
            paths[sample.image_sha256] = path
    return paths


def render_page(packet, template, images, output):
    if template["packet_sha256"] != digest(packet):
        raise ValueError("review template belongs to another packet")
    records = [
        {
            "question": item.sample.question.question_raw,
            "answer": item.answer_raw,
            "image": images[item.sample.image_sha256].relative_to(output.parent).as_posix(),
            "ocr": "\n".join(s.text_raw for s in item.ocr.spans) if item.ocr else "OCR unavailable",
        }
        for item in packet.items
    ]
    data = json.dumps({"records": records, "review": template}, ensure_ascii=False).replace(
        "<", "\\u003c"
    )
    page = Path(__file__).with_name("review_template.html").read_text(encoding="utf-8")
    write_text_exclusive(output, page.replace("__DATA__", data))
    return len(records)
