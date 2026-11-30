"""Apply a registered verifier selection rule to dev_select candidate reports.

The rule and candidate grid are fixed in ``configs/verifier/selection_v2.json`` before
candidate metrics exist. This module only replays that rule; it never edits thresholds.
"""

from vidoclens.contracts.verification import VerifierConfig
from vidoclens.filtering.io import digest

PROTOCOL = "phase5_verifier_selection_v2"


def _metrics(report, variant):
    m = report["metrics"][variant]
    correct = round(m["strict_nfc_em"] * m["n_questions"])
    return {
        "n_questions": m["n_questions"],
        "answered": m["n_answered"],
        "correct_answered": correct,
        "coverage": m["coverage"],
        "selective_em": m["selective_em"],
        "strict_nfc_em": m["strict_nfc_em"],
    }


def select_candidate(registration, candidates):
    """candidates: {name: (profile, report)} for every registered candidate."""
    if registration.get("protocol") != PROTOCOL:
        raise ValueError("unsupported verifier selection protocol")
    if set(candidates) != set(registration["candidates"]):
        raise ValueError("every registered candidate needs exactly one report")
    pools = {r["pool_sha256"] for _, r in candidates.values()}
    students = {r["student_sha256"] for _, r in candidates.values()}
    fixtures = {r["fixture_only"] for _, r in candidates.values()}
    if len(pools) != 1 or len(students) != 1 or len(fixtures) != 1:
        raise ValueError("candidates must share pool, student and provenance")
    rows = {}
    for name, (profile, report) in candidates.items():
        expected = VerifierConfig.model_validate(
            registration["base_config"] | registration["candidates"][name]
        )
        if (
            digest(profile.config) != digest(expected)
            or report["profile_sha256"] != digest(profile)
            or report["partition"] != registration["partition"]
        ):
            raise ValueError(f"candidate {name} differs from registration")
        raw, snap = _metrics(report, "P2"), _metrics(report, "P3-snap")
        stats = report["snap"]
        constraints = {
            "numeric_edits_zero": stats["numeric_edits"] == 0,
            "harm_not_above_corrections": stats["harmed"] <= stats["corrected"],
            "selective_em_above_raw": snap["selective_em"] is not None
            and raw["selective_em"] is not None
            and snap["selective_em"] > raw["selective_em"],
        }
        rows[name] = {
            "config": registration["candidates"][name],
            "profile_sha256": digest(profile),
            "report_sha256": digest(report),
            "P2": raw,
            "P3-check": _metrics(report, "P3-check"),
            "P3-snap": snap,
            "snap": stats,
            "constraints": constraints,
            "eligible": all(constraints.values()),
        }

    def rank(name):
        row = rows[name]
        snap, config = row["P3-snap"], row["config"]
        return (
            -snap["correct_answered"],
            -(snap["selective_em"] or 0.0),
            -snap["coverage"],
            0 if config["require_field_support"] else 1,
            config["text_threshold"],
            name,
        )

    eligible = sorted((n for n in rows if rows[n]["eligible"]), key=rank)
    return {
        "protocol": "verifier_candidate_selection_v2",
        "registration_sha256": digest(registration),
        "pool_sha256": pools.pop(),
        "student_sha256": students.pop(),
        "fixture_only": fixtures.pop(),
        "candidates": rows,
        "ranking": eligible,
        "selected": eligible[0] if eligible else None,
        "human_error_review_required": registration["human_error_review"]["required_before_freeze"],
    }
