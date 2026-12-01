"""Final-suite CLI (ADR-P6-004). Run stages in order; each is resumable.

python -m vidoclens.final_suite check
python -m vidoclens.final_suite authorize --run R --instruction "<owner instruction>"
python -m vidoclens.final_suite prepare --run R
python -m vidoclens.final_suite ocr --run R --ocr-python OCR_PY        (CPU, can overlap students)
python -m vidoclens.final_suite students --run R                       (GPU, ML venv)
python -m vidoclens.final_suite teacher --run R                        (GPU, after ocr)
python -m vidoclens.final_suite seal --run R
python -m vidoclens.final_suite score --run R
python -m vidoclens.final_suite progress --run R                       (anytime; no gold)
ocr/students/teacher accept --hours H: stop cleanly between items after H hours and resume on the
next call, so the campaign runs as several 3-4 hour sessions (docs/runbooks/FINAL_SUITE.md).
Pilot on dev_select (no grant, never test/OOD): pilot-prepare --run R --count N, then the same
stages with --system to limit students; pilots cannot be scored.
"""

import argparse
import json
from pathlib import Path

from vidoclens.filtering.io import write_model
from vidoclens.final_suite import access, run
from vidoclens.final_suite.plan import ARMS, SEEDS, load_plan

ALL = [f"{a}/{s}" for a in ARMS for s in SEEDS]


def _pilot(run_dir):
    prepared = json.loads((run_dir / "prepared.json").read_text(encoding="utf-8"))
    return prepared.get("pilot")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=(
            "check",
            "authorize",
            "prepare",
            "pilot-prepare",
            "ocr",
            "students",
            "teacher",
            "seal",
            "score",
            "progress",
        ),
    )
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--run", type=Path)
    parser.add_argument("--instruction")
    parser.add_argument("--ocr-python", type=Path)
    parser.add_argument("--system", action="append", choices=ALL)
    parser.add_argument("--count", type=int, default=12)
    parser.add_argument("--hours", type=float, help="session budget for ocr/students/teacher")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if args.command != "check" and args.run is None:
        parser.error("--run is required")
    run_dir = (root / args.run).resolve() if args.run else None
    if run_dir is not None:
        run_dir.relative_to(root / "artifacts")
    if args.hours is not None and args.hours <= 0:
        parser.error("--hours must be positive")
    if args.command == "progress":
        names = ALL if not _pilot(run_dir) else (args.system or ["P2/42"])
        print(json.dumps(run.progress(run_dir, names), indent=2))
        return
    loaded = load_plan(root, check_systems=args.command in {"check", "students", "prepare"})

    def logged(stage, work):
        print(json.dumps(run.session(run_dir, stage, args.hours, work)))

    if args.command == "check":
        print(
            json.dumps(
                {
                    "plan_sha256": loaded.plan_sha256,
                    "systems": sorted(loaded.systems),
                    "test_images": len(loaded.plan.test_image_ids),
                },
                indent=2,
            )
        )
    elif args.command == "authorize":
        if not args.instruction:
            parser.error("--instruction must quote the owner's go-ahead")
        print(access.authorize(run_dir, loaded.plan_sha256, args.instruction))
    elif args.command == "prepare":
        grant = access.check_grant(run_dir, loaded.plan_sha256)
        n = run.prepare(
            root, run_dir, test=access.test_samples(root, loaded, grant), ood=access.ood_tasks(root)
        )
        print(json.dumps({"items": n}))
    elif args.command == "pilot-prepare":
        from vidoclens.verify.pc import pool_for

        samples = list(pool_for(root, "dev_select").samples)[: args.count]
        print(json.dumps({"items": run.prepare(root, run_dir, test=samples, pilot="dev_select")}))
    elif args.command == "ocr":
        if args.ocr_python is None:
            parser.error("--ocr-python is required")
        expected = loaded.policy.identity.ocr_preprocessing_sha256
        logged(
            "ocr",
            lambda budget: run.stage_ocr(root, run_dir, args.ocr_python, expected, budget=budget),
        )
    elif args.command == "students":
        names = args.system or ALL
        if not _pilot(run_dir):
            access.check_grant(run_dir, loaded.plan_sha256)
            if args.system:
                parser.error("the registered campaign runs every system; --system is for pilots")
        systems = {n: loaded.systems[n] for n in names}
        logged(
            "students",
            lambda budget: run.stage_students(root, run_dir, systems, budget=budget),
        )
    elif args.command == "teacher":
        if not _pilot(run_dir):
            access.check_grant(run_dir, loaded.plan_sha256)
        teacher = loaded.policy.teacher
        logged("teacher", lambda budget: run.stage_teacher(root, run_dir, teacher, budget=budget))
    elif args.command == "seal":
        names = ALL if not _pilot(run_dir) else (args.system or ["P2/42"])
        print(
            json.dumps(
                {
                    "sealed_items": run.seal(
                        root, run_dir, loaded.policy.profile, loaded.policy.routing, names
                    )
                }
            )
        )
    elif args.command == "score":
        if _pilot(run_dir):
            parser.error("pilot runs are engineering checks and are never scored")
        from vidoclens.final_suite.score import references_for, score

        grant = access.check_grant(run_dir, loaded.plan_sha256)
        report = score(run_dir, references_for(root, run_dir, loaded, grant), systems=ALL)
        write_model(run_dir / "score.json", report)
        print(json.dumps({"written": str(run_dir / "score.json")}))


if __name__ == "__main__":
    main()
