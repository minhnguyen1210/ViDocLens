"""PC bridge: immutable G4 export and explicit local inference, never external API.

ADR-P5-004: the binding's fallback identity is the frozen local fallback teacher
(``verify.fallback_freeze``); the retired A3/OpenAI role is no longer bound.
"""

import argparse
import json
import time
import zipfile
from pathlib import Path
from types import SimpleNamespace

from vidoclens.common.pilot import sha256
from vidoclens.contracts.distillation import Phase4GateReport
from vidoclens.contracts.evaluation import AnswerPrediction
from vidoclens.contracts.silver import FilterConfig
from vidoclens.contracts.student import StudentConfig
from vidoclens.contracts.verification import (
    PipelineBinding,
    PredictionObservation,
    VerificationBatch,
    VerifierProfile,
)
from vidoclens.filtering.io import digest, read_model, write_model
from vidoclens.student.checkpoint import validate_checkpoint
from vidoclens.student.data import safe_path
from vidoclens.verify.fallback_freeze import frozen_fallback
from vidoclens.verify.pool import make_pool
from vidoclens.verify.verifier import implementation_hash


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def evidence_path(root, name):
    prefix = "/mnt/c/Users/Admin/Desktop/ViDocLens/"
    return safe_path(root, name.removeprefix(prefix))


def context(root):
    """Pin representative seed42 before P5 metrics; never choose the best seed."""
    execution = root / "artifacts/phase4/execution_v1"
    gate_path = root / "artifacts/phase4/g4_report_reviewed_v2.json"
    gate = read_model(gate_path, Phase4GateReport)
    if gate.status != "pass":
        raise ValueError("G4 is not complete")
    for name, checksum in gate.evidence.items():
        if sha256(evidence_path(root, name)) != checksum:
            raise ValueError("G4 evidence changed")
    manifest = read(execution / "results/manifest.json")
    if manifest.get("complete") is not True or manifest.get("results") != 12:
        raise ValueError("G4 results incomplete")
    for name, checksum in manifest["files"].items():
        if sha256(safe_path(execution / "results", name)) != checksum:
            raise ValueError("G4 result checksum mismatch")
    selected = read(execution / "results/evidence.json")["P4-P2-42"]["selected"]
    checkpoint = safe_path(root, selected["checkpoint"])
    plan = execution / "training_plans/P2-42"
    meta = validate_checkpoint(checkpoint, plan)
    if (
        meta["kind"] != "train"
        or sha256(checkpoint / "checkpoint.json") != selected["metrics"]["checkpoint_sha256"]
    ):
        raise ValueError("selected checkpoint mismatch")
    for name, checksum in read(plan / "manifest.json")["files"].items():
        if sha256(safe_path(plan, name)) != checksum:
            raise ValueError("training plan changed")
    cohort = root / "artifacts/phase3/dev_protocol_v2.json"
    result = read(execution / "results/P2-42.json")
    if result["evaluation_profile_sha256"] != sha256(cohort) or result[
        "checkpoint_sha256"
    ] != sha256(checkpoint / "checkpoint.json"):
        raise ValueError("cohort/checkpoint differs from G4 result")
    frozen_filter = read_model(execution / "labeling/freeze/config.json", FilterConfig)
    fallback = frozen_fallback(root)
    binding = PipelineBinding(
        student_bundle_sha256=sha256(checkpoint / "checkpoint.json"),
        student_protocol_sha256=sha256(cohort),
        filter_config_sha256=digest(frozen_filter),
        fallback_profile_sha256=digest(fallback),
        g4_evidence_sha256=sha256(gate_path),
        fixture_only=False,
    )
    return execution, plan, checkpoint, binding, selected


def pool_for(root, partition, profile=None):
    return make_pool(
        root / "data/raw/receiptvqa/ReceiptVQA_annotations.zip",
        root / "data/splits/receiptvqa_containment_v1",
        root / "data/manifests/receiptvqa_ingestion_v1/images.jsonl",
        partition,
        profile=profile,
        cohort=root / "artifacts/phase3/dev_protocol_v2.json"
        if partition == "dev_select"
        else None,
    )


def observations(rows, pool):
    samples = {s.question.qid: s for s in pool.samples}
    if len(rows) != len(samples) or {r["qid"] for r in rows} != samples.keys():
        raise ValueError("prediction population mismatch")
    result = []
    for r in rows:
        if r["document_id"] != samples[r["qid"]].question.document_id:
            raise ValueError("prediction document mismatch")
        result.append(
            PredictionObservation(
                prediction=AnswerPrediction(**{k: r[k] for k in ("qid", "status", "answer_raw")}),
                latency_ms=r["seconds"] * 1000,
                cost_micro_usd=0,
                external_requests=0,
                image_transmissions=0,
            )
        )
    return tuple(result)


def publish(output, pool, binding, batch, provenance):
    for name, value in (
        ("pool.json", pool),
        ("binding.json", binding),
        ("student.json", batch),
        ("provenance.json", provenance),
    ):
        write_model(output / name, value)
    write_model(
        output / "manifest.json",
        {
            "protocol": "phase5_pc_bridge_v1",
            "complete": True,
            "files": {
                n: sha256(output / n)
                for n in ("pool.json", "binding.json", "student.json", "provenance.json")
            },
        },
    )


def export(root, output):
    execution, plan, checkpoint, binding, selected = context(root)
    pool = pool_for(root, "dev_select")
    directory = execution / f"campaign/P2-42-step{selected['step']}"
    run = read(directory / "run.json")
    if (
        run.get("complete") is not True
        or run.get("error") is not None
        or run["checkpoint_sha256"] != binding.student_bundle_sha256
        or run["plan_sha256"] != sha256(plan / "manifest.json")
        or sha256(directory / "run.json") != selected["metrics"]["run_sha256"]
        or sha256(directory / "predictions.jsonl") != run["predictions_sha256"]
    ):
        raise ValueError("historical inference changed or incomplete")
    rows = [
        json.loads(s)
        for s in (directory / "predictions.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    batch = VerificationBatch(
        pool_sha256=digest(pool),
        binding=binding,
        source="student",
        cache_regime="cache_miss",
        observations=observations(rows, pool),
    )
    output.mkdir(parents=True, exist_ok=False)
    publish(
        output,
        pool,
        binding,
        batch,
        {
            "inference_executed": False,
            "historical_cache_regime": "cache_miss",
            "latency_origin": "historical preprocessing+generation, not current replay latency",
            "run_sha256": sha256(directory / "run.json"),
            "seed": 42,
        },
    )
    return batch


def infer(root, output, partition, profile_path=None):
    _, plan, checkpoint, binding, _ = context(root)
    profile = read_model(profile_path, VerifierProfile) if profile_path else None
    if partition == "dev_calibrate" and (
        profile is None
        or profile.binding != binding
        or profile.implementation_sha256 != implementation_hash()
        or profile.status != "frozen_dev_select"
    ):
        raise PermissionError("calibration requires matching frozen verifier")
    if partition == "dev_calibrate":
        selection = profile_path.parent / "selection.json"
        if sha256(selection) != profile.selection_evidence_sha256:
            raise ValueError("freeze evidence changed")
        report = read(selection)["report"]
        if report["pool_sha256"] != digest(pool_for(root, "dev_select")) or report["fixture_only"]:
            raise ValueError("freeze belongs to another cohort")
    pool = pool_for(root, partition, profile)
    config = read_model(plan / "config.json", StudentConfig)
    output.mkdir(parents=True, exist_ok=False)
    source_dir = output / "sources"
    source_dir.mkdir()
    source_paths = list(Path(__file__).parent.glob("*.py")) + [
        root / "src/vidoclens/student/runtime.py",
        root / "src/vidoclens/student/collator.py",
    ]
    sources = {}
    for path in source_paths:
        name = path.relative_to(root).as_posix()
        sources[name] = sha256(path)
        target = source_dir / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(path.read_bytes())
    write_model(output / "source_manifest.json", sources)
    images = output / "images"
    images.mkdir()
    rows, paths = [], {}
    # Read image members only, never annotation answers. Extraction uses generated names.
    with zipfile.ZipFile(root / "data/raw/receiptvqa/rotated_images.zip") as archive:
        by_stem = {}
        for name in archive.namelist():
            if not name.endswith("/"):
                by_stem.setdefault(Path(name).stem, []).append(name)
        for sample in pool.samples:
            if sample.image_sha256 not in paths:
                candidates = by_stem.get(Path(sample.question.filename).stem, [])
                if len(candidates) != 1:
                    raise ValueError("ambiguous image member")
                path = images / (sample.image_sha256 + ".jpg")
                path.write_bytes(archive.read(candidates[0]))
                if sha256(path) != sample.image_sha256:
                    raise ValueError("image bytes mismatch")
                paths[sample.image_sha256] = path.relative_to(root).as_posix()
            rows.append(
                SimpleNamespace(
                    question=sample.question,
                    image_path=paths[sample.image_sha256],
                    image_sha256=sample.image_sha256,
                )
            )
    import torch

    from vidoclens.student.collator import StudentCollator
    from vidoclens.student.runtime import generate, load_runtime

    model, processor, runtime = load_runtime(
        root,
        config,
        adapter=checkpoint / "adapter",
        processor_path=checkpoint / "processor",
        seed=42,
    )
    write_model(output / "runtime.json", runtime)
    collator = StudentCollator(
        root, processor, config, (plan / "prompt.txt").read_text(encoding="utf-8")
    )
    predictions = []
    with (output / "predictions.jsonl").open("x", encoding="utf-8") as stream:
        for row in rows:
            torch.cuda.synchronize()
            start = time.perf_counter()
            raw, ids = generate(model, collator(row), processor, config.max_new_tokens)
            torch.cuda.synchronize()
            value = dict(
                qid=row.question.qid,
                document_id=row.question.document_id,
                status="answered" if raw.strip() else "abstained",
                answer_raw=raw if raw.strip() else None,
                seconds=time.perf_counter() - start,
                output_ids=ids,
            )
            predictions.append(value)
            stream.write(json.dumps(value, ensure_ascii=False) + "\n")
            stream.flush()
    if any(sha256(root / name) != checksum for name, checksum in sources.items()):
        raise ValueError("source changed during inference")
    batch = VerificationBatch(
        pool_sha256=digest(pool),
        binding=binding,
        source="student",
        cache_regime="cache_miss",
        observations=observations(predictions, pool),
    )
    publish(
        output,
        pool,
        binding,
        batch,
        {
            "inference_executed": True,
            "source_manifest_sha256": sha256(output / "source_manifest.json"),
            "seed": 42,
            "runtime_sha256": sha256(output / "runtime.json"),
            "predictions_sha256": sha256(output / "predictions.jsonl"),
        },
    )
    return batch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("export", "infer"))
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--partition", choices=("dev_select", "dev_calibrate"), default="dev_select"
    )
    parser.add_argument("--profile", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    output = (root / args.output).resolve()
    output.relative_to(root)
    if args.command == "export":
        if args.partition != "dev_select" or args.profile:
            parser.error("export only adopts historical dev_select predictions")
        export(root, output)
    else:
        infer(root, output, args.partition, args.profile)


if __name__ == "__main__":
    main()
