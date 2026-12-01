"""Load the G5 final-suite plan and resolve every registered system to its frozen files."""

import json
from pathlib import Path
from types import SimpleNamespace

from vidoclens.common.pilot import sha256
from vidoclens.contracts.final_suite import FinalSuitePlan
from vidoclens.filtering.io import digest, read_model

REGISTRATION = Path("configs/final_suite/runner_v1.json")
ARMS = ("L2", "P1-full", "P1-size", "P2")
SEEDS = (17, 42, 2026)


def load_registration(root: Path) -> dict:
    registration = json.loads((root / REGISTRATION).read_text(encoding="utf-8"))
    if (
        registration.get("protocol") != "final_suite_runner_registration_v1"
        or registration.get("registered_before_model_evaluation") is not True
        or registration.get("test_or_ood_tuning_allowed") is not False
    ):
        raise ValueError("invalid final-suite runner registration")
    return registration


def system_paths(root: Path, arm: str, seed: int):
    """Checkpoint at the step G4 selected for this run (96 or 191), never a re-choice."""
    execution = root / "artifacts/phase4/execution_v1"
    result = json.loads((execution / f"results/{arm}-{seed}.json").read_text(encoding="utf-8"))
    step = f"checkpoint-{int(result['selected_checkpoint_step']):04d}"
    if arm == "L2":
        return (
            root / f"artifacts/phase3/campaign_v1/L2_seed{seed}/{step}",
            root / "artifacts/phase3/data_v2",
        )
    return (
        execution / f"campaign/{arm}-{seed}/{step}",
        execution / f"training_plans/{arm}-{seed}",
    )


def load_plan(root: Path, *, check_systems=True):
    """Every identity in the preregistered plan must still match the files on disk."""
    from vidoclens.data.freeze import load_frozen_plan
    from vidoclens.eval import metrics
    from vidoclens.serving.runtime import frozen_policy

    registration = load_registration(root)
    plan_path = root / registration["final_suite_plan"]
    if sha256(plan_path) != registration["final_suite_plan_sha256"]:
        raise ValueError("final-suite plan differs from the runner registration")
    plan = read_model(plan_path, FinalSuitePlan)
    if plan.fixture_only:
        raise ValueError("fixture plans cannot run the final suite")
    policy = frozen_policy(root)
    if (
        plan.verifier != policy.profile
        or plan.routing != policy.routing
        or plan.systems.get("teacher-all") != digest(policy.teacher)
    ):
        raise ValueError("plan verifier/routing/fallback differ from the serving freezes")
    if sha256(Path(metrics.__file__)) != plan.evaluator_source_sha256:
        raise ValueError("evaluator source changed after preregistration")
    if sha256(root / "artifacts/phase5/ood_curated_v2/report.json") != plan.ood_curation_sha256:
        raise ValueError("OOD curation changed after preregistration")
    access = load_frozen_plan(root / "data/splits/receiptvqa_containment_v1", 10)
    if digest(access) != plan.frozen_access_plan_sha256:
        raise ValueError("frozen access plan changed")
    systems = {}
    if check_systems:
        from vidoclens.student.checkpoint import validate_checkpoint

        for arm in ARMS:
            for seed in SEEDS:
                name = f"{arm}/{seed}"
                checkpoint, training_plan = system_paths(root, arm, seed)
                if sha256(checkpoint / "checkpoint.json") != plan.systems[name]:
                    raise ValueError(f"checkpoint for {name} differs from the plan")
                validate_checkpoint(checkpoint, training_plan)
                systems[name] = SimpleNamespace(checkpoint=checkpoint, plan=training_plan)
    return SimpleNamespace(
        registration=registration,
        plan=plan,
        plan_sha256=sha256(plan_path),
        policy=policy,
        access=access,
        systems=systems,
    )
