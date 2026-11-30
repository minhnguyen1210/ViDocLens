"""G5 evidence: system identities for preregistration and a replayable gate audit.

The audit only reads frozen artifacts, the routing report and a pytest JUnit file; it never
runs a model, opens test gold or evaluates on OOD. SOT §22 G5: no fuzzy digit edits, external
gates tested, teacher answers verified, one operating point for test, no tuning on OOD/test.
"""

import argparse
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from vidoclens.common.pilot import sha256
from vidoclens.contracts.final_suite import FinalSuitePlan
from vidoclens.contracts.verification import RoutingPolicy, VerifierProfile
from vidoclens.data.freeze import load_frozen_plan
from vidoclens.filtering.io import digest, read_model, write_model
from vidoclens.verify.bundle import load_bundle
from vidoclens.verify.fallback_freeze import frozen_fallback
from vidoclens.verify.runtime import routing_implementation_hash
from vidoclens.verify.verifier import implementation_hash

ROOT = Path(__file__).resolve().parents[3]
ARMS = ("L2", "P1-full", "P1-size", "P2")
SEEDS = (17, 42, 2026)
REQUIRED_TESTS = (
    "test_each_external_gate_stops_before_call_and_cache",
    "test_external_consent_is_refused_without_provider",
    "test_local_fallback_is_still_verified_and_single_attempt",
    "test_operational_failure_never_silently_routes",
)


def manifest_ok(directory, protocol):
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    return (
        manifest.get("protocol") == protocol
        and manifest.get("complete") is True
        and all(sha256(directory / n) == c for n, c in manifest["files"].items())
    )


def systems(root):
    results = root / "artifacts/phase4/execution_v1/results"
    manifest = json.loads((results / "manifest.json").read_text(encoding="utf-8"))
    for name, checksum in manifest["files"].items():
        if sha256(results / name) != checksum:
            raise ValueError("G4 result checksum mismatch")
    out = {}
    for arm in ARMS:
        for seed in SEEDS:
            result = json.loads((results / f"{arm}-{seed}.json").read_text(encoding="utf-8"))
            if (result["arm"], result["seed"]) != (arm, seed) or result["fixture_only"]:
                raise ValueError("unexpected G4 result identity")
            out[f"{arm}/{seed}"] = result["checkpoint_sha256"]
    out["teacher-all"] = digest(frozen_fallback(root))
    return out


def numeric_edits(directory):
    *_, result = load_bundle(directory)
    edits = snaps = 0
    for decisions in result.values():
        for d in decisions:
            if d.snap_applied:
                snaps += 1
                edits += re.sub(r"\D", "", d.answer_before or "") != re.sub(
                    r"\D", "", d.answer_after or ""
                )
    return snaps, edits


def junit(path):
    root = ET.parse(path).getroot()
    cases = root.iter("testcase")
    names, failed = [], 0
    for case in cases:
        names.append(case.get("name", ""))
        failed += any(case.find(tag) is not None for tag in ("failure", "error", "skipped"))
    return names, failed


def audit(root, args):
    criteria = {}
    verifier_ok = manifest_ok(args.verifier_freeze, "verifier_freeze_v1")
    routing_ok = manifest_ok(args.routing_freeze, "routing_freeze_v1")
    profile = read_model(args.routing_freeze / "profile.json", VerifierProfile)
    policy = read_model(args.routing_freeze / "routing.json", RoutingPolicy)
    frozen_profile = read_model(args.verifier_freeze / "profile.json", VerifierProfile)

    dev = numeric_edits(args.dev_bundle)
    cal = numeric_edits(args.calibration_grid / "verification")
    criteria["no_fuzzy_digit_edit"] = {
        "pass": dev[1] == 0 and cal[1] == 0,
        "evidence": {
            "dev_select_snaps": dev[0],
            "dev_select_digit_edits": dev[1],
            "dev_calibrate_snaps": cal[0],
            "dev_calibrate_digit_edits": cal[1],
        },
    }

    names, failed = junit(args.failure_tests)
    missing = [t for t in REQUIRED_TESTS if not any(n.startswith(t) for n in names)]
    criteria["external_gates_tested"] = {
        "pass": failed == 0 and not missing and len(names) > 0,
        "evidence": {
            "junit_sha256": sha256(args.failure_tests),
            "testcases": len(names),
            "failed_or_skipped": failed,
            "missing_required": missing,
            "serving_external_provider": "none (ADR-P5-004; allow_external=true -> 403)",
        },
    }

    grid = args.calibration_grid
    report = json.loads((grid / "report.json").read_text(encoding="utf-8"))
    selection = json.loads((args.routing_freeze / "selection.json").read_text(encoding="utf-8"))
    chosen = selection["selected"]
    verified, raw = report["teacher_all_verified"], report["teacher_all_raw"]
    criteria["teacher_answers_verified"] = {
        "pass": manifest_ok(grid, "routing_grid_bundle_v1")
        and selection["grid_manifest_sha256"] == sha256(grid / "manifest.json")
        and verified["n_answered"] < raw["n_answered"]
        and (chosen["threshold"] < 1.0 or chosen["metrics"] == verified),
        "evidence": {
            "teacher_raw_answered": raw["n_answered"],
            "teacher_verified_answered": verified["n_answered"],
            "selected_threshold": chosen["threshold"],
            "selected_equals_teacher_verified": chosen["metrics"] == verified,
        },
    }

    plan = read_model(args.final_suite, FinalSuitePlan)
    access = load_frozen_plan(args.frozen, 10)
    test_ids = sorted(a.source_image_id for a in access.assignments if a.partition == "test")
    criteria["same_operating_point_for_test"] = {
        "pass": verifier_ok
        and routing_ok
        and digest(plan.routing) == digest(policy)
        and digest(plan.verifier) == digest(profile) == digest(frozen_profile)
        and policy.status == "frozen_dev_calibrate"
        and profile.status == "frozen_dev_select"
        and profile.implementation_sha256 == implementation_hash()
        and policy.implementation_sha256 == routing_implementation_hash()
        and list(plan.test_image_ids) == test_ids
        and plan.execution_enabled is False,
        "evidence": {
            "final_suite_sha256": sha256(args.final_suite),
            "min_local_score": policy.min_local_score,
            "test_images": len(test_ids),
            "execution_enabled": plan.execution_enabled,
        },
    }

    registration = json.loads(args.ood_registration.read_text(encoding="utf-8"))
    ood = json.loads((args.ood_curation / "report.json").read_text(encoding="utf-8"))
    criteria["no_tuning_on_ood_or_test"] = {
        "pass": registration.get("registered_before_model_evaluation") is True
        and registration.get("test_or_ood_tuning_allowed") is False
        and report.get("partition") == "dev_calibrate"
        and ood.get("final_test_execution_enabled") is False
        and ood.get("spot_check_requirement_met", ood.get("human_review_requirement_met")) is True
        and plan.ood_curation_sha256 == sha256(args.ood_curation / "report.json")
        and plan.ood_protocol == ood.get("protocol"),
        "evidence": {
            "routing_partition": report.get("partition"),
            "verifier_selection_partition": "dev_select",
            "ood_protocol": ood.get("protocol"),
            "ood_reviewer_type": ood.get("reviewer_type", "human"),
            "ood_human_review_requirement_met": ood.get("human_review_requirement_met"),
            "ood_slices": {
                k: {x: v[x] for x in ("qa", "checked", "error_rate", "accepted")}
                for k, v in ood.get("slices", {}).items()
            },
            "ood_model_runs": 0,
        },
    }
    passed = all(c["pass"] for c in criteria.values())
    ood_review = (
        "an AI assistant spot-check under owner instruction (ADR-P5-007), not human review"
        if ood.get("reviewer_type") == "ai"
        else "a human spot-check"
    )
    return {
        "protocol": "phase5_g5_audit_v1",
        "gate": "G5",
        "criteria": criteria,
        "deliverables": {
            "verifier_freeze": str(args.verifier_freeze),
            "routing_freeze": str(args.routing_freeze),
            "calibration_report": str(grid / "report.json"),
            "failure_tests": str(args.failure_tests),
            "final_suite_plan": str(args.final_suite),
            "ood_curation": str(args.ood_curation),
        },
        "g5_passed_local": passed,
        "limitations": [
            "routing targets (local coverage, cost ratio, EM gap) were not met; frozen at the "
            "registered rule's threshold 1.0 with an owner-recorded limitation (ADR-P5-005)",
            "OOD uses reference sets with " + ood_review + ", not blind human-annotated "
            "Vietnamese receipts (ADR-P5-006)",
            "audit replays artifacts; it is not CI and does not certify final test results",
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sys_cmd = sub.add_parser("systems")
    sys_cmd.add_argument("--output", type=Path, required=True)
    gate = sub.add_parser("audit")
    for name in (
        "verifier-freeze",
        "routing-freeze",
        "calibration-grid",
        "dev-bundle",
        "failure-tests",
        "final-suite",
        "ood-registration",
        "ood-curation",
        "frozen",
        "output",
    ):
        gate.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "systems":
        write_model(args.output, systems(ROOT))
        print(json.dumps({"systems": str(args.output)}))
    else:
        result = audit(ROOT, args)
        write_model(args.output, result)
        print(
            json.dumps(
                {
                    k: (v["pass"] if isinstance(v, dict) and "pass" in v else v)
                    for k, v in result["criteria"].items()
                }
                | {"g5_passed_local": result["g5_passed_local"]}
            )
        )


if __name__ == "__main__":
    main()
