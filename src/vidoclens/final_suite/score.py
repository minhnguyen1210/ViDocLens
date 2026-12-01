"""Score a sealed final-suite run with the registered protocol (configs/final_suite/runner_v1.json).

Opens test gold and OOD references only after the seal is verified. Answerable QA use
``strict_nfc_v1`` with abstain/error counted wrong; OOD unanswerable QA are reported as
correct-abstention rates. Bootstrap: 2,000 resamples, seed 42, groups = duplicate group (test)
or document (OOD). One primary comparison; the rest are descriptive.
"""

import json
from pathlib import Path
from statistics import mean, stdev

from vidoclens.common.pilot import sha256
from vidoclens.contracts.dataset import GoldReference
from vidoclens.contracts.evaluation import AnswerPrediction
from vidoclens.eval.bootstrap import group_bootstrap
from vidoclens.eval.metrics import evaluate_answers, score_answer
from vidoclens.final_suite.plan import ARMS, SEEDS
from vidoclens.final_suite.run import _jsonl

RESAMPLES, SEED = 2000, 42


def check_seal(run_dir):
    seal = json.loads((run_dir / "seal.json").read_text(encoding="utf-8"))
    if seal.get("protocol") != "final_suite_seal_v1" or any(
        sha256(run_dir / f) != c for f, c in seal["files"].items()
    ):
        raise ValueError("sealed files changed")
    return seal


def _bootstrap(scores, groups, paired=None):
    if len(set(groups.values())) < 2:
        return {
            "point_estimate": mean(scores[q] - (paired[q] if paired else 0) for q in scores),
            "reason": "fewer_than_two_groups",
        }
    return group_bootstrap(scores, groups, paired_scores=paired, resamples=RESAMPLES, seed=SEED)


def _system_predictions(run_dir, items, systems):
    out = {}
    for name in systems:
        rows = _jsonl(run_dir / "predictions" / (name.replace("/", "-") + ".jsonl"))
        out[name] = {
            r["qid"]: AnswerPrediction(qid=r["qid"], status=r["status"], answer_raw=r["answer_raw"])
            for r in rows
        }
    from vidoclens.final_suite.run import teacher_prediction

    by_qid = {i["qid"]: i for i in items}
    out["teacher-all"] = {
        r["qid"]: teacher_prediction(by_qid[r["qid"]], r) for r in _jsonl(run_dir / "teacher.jsonl")
    }
    for variant in ("P3-check", "P3-snap", "P4"):
        out[variant] = {}
    for row in _jsonl(run_dir / "derived.jsonl"):
        for variant in ("P3-check", "P3-snap", "P4"):
            d = row[variant]
            out[variant][row["qid"]] = (
                AnswerPrediction(qid=row["qid"], status="answered", answer_raw=d["answer"])
                if d["status"] == "answered"
                else AnswerPrediction(qid=row["qid"], status="abstained")
            )
    return out


def score(run_dir, references, *, systems):
    """``references``: qid -> GoldReference (answerable) or None (unanswerable OOD)."""
    seal = check_seal(run_dir)
    items = _jsonl(run_dir / "items.jsonl")
    if {i["qid"] for i in items} != set(references):
        raise ValueError("references must cover exactly the sealed items")
    predictions = _system_predictions(run_dir, items, systems)
    report = {
        "protocol": "final_suite_score_v1",
        "scorer_sha256": sha256(Path(__file__)),
        "seal_sha256": sha256(run_dir / "seal.json"),
        "plan_sha256": seal["plan_sha256"],
        "slices": {},
        "comparisons": {},
    }
    teacher_seconds = {r["qid"]: r.get("seconds", 0.0) for r in _jsonl(run_dir / "teacher.jsonl")}
    derived = {r["qid"]: r for r in _jsonl(run_dir / "derived.jsonl")}
    for slice_name in sorted({i["slice"] for i in items}):
        members = [i for i in items if i["slice"] == slice_name]
        answerable = [i for i in members if references[i["qid"]] is not None]
        unanswerable = [i["qid"] for i in members if references[i["qid"]] is None]
        gold = [references[i["qid"]] for i in answerable]
        groups = {i["qid"]: i["group"] for i in answerable}
        block = {
            "qa": len(members),
            "answerable": len(answerable),
            "unanswerable": len(unanswerable),
            "systems": {},
        }
        em = {}
        for name, by_qid in predictions.items():
            subset = [by_qid[i["qid"]] for i in answerable]
            summary = evaluate_answers(gold, subset).model_dump(mode="json") if gold else None
            em[name] = {
                r.qid: score_answer(by_qid[r.qid].answer_raw, r.answers).strict_nfc_em for r in gold
            }
            block["systems"][name] = {
                "metrics": summary,
                "correct_abstention_unanswerable": (
                    sum(by_qid[q].status != "answered" for q in unanswerable) / len(unanswerable)
                    if unanswerable
                    else None
                ),
            }
        if gold:
            block["arms"] = {
                arm: {
                    "strict_nfc_em_mean": mean(
                        block["systems"][f"{arm}/{s}"]["metrics"]["strict_nfc_em"] for s in SEEDS
                    ),
                    "strict_nfc_em_sample_std": stdev(
                        block["systems"][f"{arm}/{s}"]["metrics"]["strict_nfc_em"] for s in SEEDS
                    ),
                }
                for arm in ARMS
            }
            comparisons = {
                "P2_vs_P1-size": {
                    "primary": slice_name == "test",
                    "per_seed": {
                        str(s): _bootstrap(em[f"P2/{s}"], groups, em[f"P1-size/{s}"]) for s in SEEDS
                    },
                    "fixed_three_seed_mean_group_bootstrap": _bootstrap(
                        {q: mean(em[f"P2/{s}"][q] for s in SEEDS) for q in groups},
                        groups,
                        {q: mean(em[f"P1-size/{s}"][q] for s in SEEDS) for q in groups},
                    ),
                },
                "P3-check_vs_P2": _bootstrap(em["P3-check"], groups, em["P2/42"]),
                "P3-snap_vs_P3-check": _bootstrap(em["P3-snap"], groups, em["P3-check"]),
                "P4_vs_teacher-all": _bootstrap(em["P4"], groups, em["teacher-all"]),
            }
            qids = [i["qid"] for i in members]
            comparisons["P4_cost"] = {
                "fallback_calls": sum(derived[q]["P4"]["fallback"] for q in qids),
                "teacher_all_calls": len(qids),
                "fallback_generation_seconds": sum(
                    teacher_seconds[q] for q in qids if derived[q]["P4"]["fallback"]
                ),
                "teacher_all_generation_seconds": sum(teacher_seconds[q] for q in qids),
                "local_answers": sum(derived[q]["P4"]["source"] == "student" for q in qids),
            }
            comparisons["P3-snap_edits"] = sum(derived[q]["P3-snap"]["snap_applied"] for q in qids)
            report["comparisons"][slice_name] = comparisons
        report["slices"][slice_name] = block
    report["limitations"] = [
        "one campaign; group bootstrap conditions on fixed seeds, no training variance",
        "P3/P4 use P2 seed 42 bound by the verifier freeze; other seeds are unverified",
        "P4 is a counterfactual replay without queue/latency; cost is GPU generation seconds",
        "OOD is a reference set (synthetic + non-Vietnamese public) with AI spot-check",
        "dev-selected verifier/routing did not meet registered routing targets (ADR-P5-005)",
    ]
    return report


def references_for(root, run_dir, loaded, grant):
    """Test gold (privileged, after seal) and OOD references keyed by item qid."""
    from vidoclens.final_suite.access import ood_tasks, test_gold

    gold = {g.qid: g for g in test_gold(root, loaded, grant, run_dir / "seal.json")}
    out = {}
    for item in _jsonl(run_dir / "items.jsonl"):
        if item["slice"] == "test":
            out[item["qid"]] = gold[item["qid"]]
    for task in ood_tasks(root, with_references=True):
        ref = task["reference"]
        out[task["qid"]] = (
            GoldReference(
                qid=task["qid"], document_id=task["document_id"], answers=tuple(ref["full_answers"])
            )
            if ref["answerable"]
            else None
        )
    return out
