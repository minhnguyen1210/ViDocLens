"""Dev_calibrate inputs after the verifier freeze: OCR and frozen-fallback teacher-all.

Neither command reads gold. ``ocr`` runs the Phase 1 PaddleOCR settings/cache (CPU) on every
calibration document; ``teacher`` runs the frozen local fallback (ADR-P5-004) on every
calibration QA, failures kept in the denominator. Outputs are new immutable directories.
"""

import argparse
import hashlib
import json
import os
import time
import unicodedata
import zipfile
from collections import Counter
from pathlib import Path

from vidoclens.common.pilot import environment, sha256
from vidoclens.contracts.ingestion import CorpusImage
from vidoclens.contracts.models import Box, OCRResult, OCRSpan
from vidoclens.contracts.verification import (
    PredictionObservation,
    VerificationBatch,
    VerifierProfile,
)
from vidoclens.filtering.io import digest, read_model, write_model

OCR_PROTOCOL = "calibration_ocr_v1"
TEACHER_PROTOCOL = "calibration_fallback_teacher_v1"
GRID_PROTOCOL = "phase5_routing_grid_v1"
SNAPSHOT = "artifacts/phase5/fallback_pilot_v1/snapshots/Qwen3-VL-8B-Instruct.json"


def frozen_verifier(root, profile_path):
    """Same gate as ``verify.pc infer``: dev_calibrate opens only for the frozen v2 profile."""
    from vidoclens.verify.pc import context, pool_for, read
    from vidoclens.verify.verifier import implementation_hash

    binding = context(root)[3]
    profile = read_model(profile_path, VerifierProfile)
    if (
        profile.binding != binding
        or profile.implementation_sha256 != implementation_hash()
        or profile.status != "frozen_dev_select"
    ):
        raise PermissionError("calibration requires matching frozen verifier")
    if sha256(profile_path.parent / "selection.json") != profile.selection_evidence_sha256:
        raise ValueError("freeze evidence changed")
    report = read(profile_path.parent / "selection.json")["report"]
    if report["pool_sha256"] != digest(pool_for(root, "dev_select")) or report["fixture_only"]:
        raise ValueError("freeze belongs to another cohort")
    pool = pool_for(root, "dev_calibrate", profile)
    return profile, binding, pool


def _manifest(output, protocol, names, extra=None):
    write_model(
        output / "manifest.json",
        {
            "protocol": protocol,
            "complete": True,
            **(extra or {}),
            "files": {n: sha256(output / n) for n in names},
        },
    )


def _documents(root, pool):
    documents = {}
    for sample in pool.samples:
        previous = documents.setdefault(sample.question.document_id, sample.image_sha256)
        if previous != sample.image_sha256:
            raise ValueError("document maps to two images")
    inventory = root / "data/manifests/receiptvqa_ingestion_v1/images.jsonl"
    rows = [
        CorpusImage.model_validate_json(line)
        for line in inventory.read_text(encoding="utf-8").splitlines()
    ]
    selected = sorted(
        (r for r in rows if r.document_id in documents), key=lambda r: r.source_image_id
    )
    if {r.document_id for r in selected} != documents.keys() or len(selected) != len(documents):
        raise ValueError("inventory does not cover calibration documents exactly")
    for row in selected:
        if row.raw_image_sha256 != documents[row.document_id]:
            raise ValueError("inventory image differs from calibration pool")
    return selected


def run_ocr(root, profile_path, output, *, engine=None):
    """Identical settings/identity to ``vidoclens.ocr.quality`` so the cache regime matches."""
    from vidoclens.data.images import canonical_image, pixel_sha256
    from vidoclens.ocr.cache import cache_key, load_cache, store_cache
    from vidoclens.ocr.smoke import verify_model

    _, _, pool = frozen_verifier(root, profile_path)
    selected = _documents(root, pool)
    archive = root / "data/raw/receiptvqa/rotated_images.zip"
    if {r.image_archive_sha256 for r in selected} != {sha256(archive)}:
        raise ValueError("image archive changed")
    models = root / "artifacts/models/paddleocr"
    det = models / "PP-OCRv5_server_det/ca867c897ecbca8873081573a802ad70d499cb94"
    rec = models / "latin_PP-OCRv5_mobile_rec/ab2cd5cc5fa6309be2e5acdfe66eca2c2c127d57"
    lock = root / "infra/requirements/phase0-ocr-linux-py311.lock"
    settings = {
        "text_detection_model_name": "PP-OCRv5_server_det",
        "text_detection_model_dir": str(det),
        "text_recognition_model_name": "latin_PP-OCRv5_mobile_rec",
        "text_recognition_model_dir": str(rec),
        "use_doc_orientation_classify": False,
        "use_doc_unwarping": False,
        "use_textline_orientation": False,
        "device": "cpu",
        "cpu_threads": 4,
        "enable_mkldnn": False,
        "text_det_limit_side_len": 960,
        "text_det_limit_type": "max",
        "text_recognition_batch_size": 6,
    }
    preprocessing = {k: v for k, v in settings.items() if not k.endswith("_dir")}
    preprocessing["transform"] = "canonical EXIF RGB, BGR for Paddle; engine reading order"
    ph = hashlib.sha256(json.dumps(preprocessing, sort_keys=True).encode()).hexdigest()
    if engine is None:
        detector, recognizer = verify_model(det), verify_model(rec)
        detector_identity = {
            "revision": detector["revision"],
            "manifest_sha256": sha256(det / "download_manifest.json"),
        }
        recognizer_identity = {
            "revision": recognizer["revision"],
            "manifest_sha256": sha256(rec / "download_manifest.json"),
        }
        lock_sha = sha256(lock)
    else:  # unit fixtures: fake engine, never the real cache
        detector_identity = recognizer_identity = {"revision": "fixture", "manifest_sha256": None}
        lock_sha = None
    output.mkdir(parents=True, exist_ok=False)
    write_model(output / "environment.json", environment())
    write_model(
        output / "selection.json",
        {
            "policy": "all unique documents of frozen dev_calibrate pool:" + digest(pool),
            "partition": "dev_calibrate",
            "documents": len(selected),
            "images": [r.model_dump(mode="json") for r in selected],
        },
    )
    if engine is None:
        os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
        import paddle
        from paddleocr import PaddleOCR

        paddle.set_device("cpu")
        start = time.perf_counter()
        engine = PaddleOCR(**settings)
        cold = time.perf_counter() - start
        cache_dir = root / "data/ocr_cache/phase1"
    else:
        cold, cache_dir = None, output / "fixture_cache"
    import numpy as np

    records, items = [], []
    revision = f"3.2.0:{detector_identity['revision']}:{recognizer_identity['revision']}"
    with zipfile.ZipFile(archive) as source:
        for index, row in enumerate(selected, 1):
            payload = source.read(row.archive_member)
            if hashlib.sha256(payload).hexdigest() != row.raw_image_sha256:
                raise ValueError("selected image hash mismatch")
            image, _ = canonical_image(payload)
            if pixel_sha256(image) != row.canonical_pixel_sha256:
                raise ValueError("canonical transform drift")
            identity = {
                "document_id": row.document_id,
                "raw_image_sha256": row.raw_image_sha256,
                "canonical_pixel_sha256": row.canonical_pixel_sha256,
                "preprocessing": preprocessing,
                "language": "vi",
                "engine": "paddleocr-3.2.0/paddle-3.2.0",
                "detector": detector_identity,
                "recognizer": recognizer_identity,
                "package_lock_sha256": lock_sha,
            }
            result = load_cache(cache_dir, identity)
            hit, seconds = result is not None, None
            if result is None:
                start = time.perf_counter()
                raw = list(engine.predict(np.asarray(image)[:, :, ::-1].copy()))
                seconds = time.perf_counter() - start
                if len(raw) != 1:
                    raise ValueError("expected one OCR result")
                obj = raw[0].json
                obj = json.loads(obj) if isinstance(obj, str) else obj
                obj = obj.get("res", obj)
                spans = []
                for j, (text, confidence, polygon) in enumerate(
                    zip(obj["rec_texts"], obj["rec_scores"], obj["rec_polys"], strict=True)
                ):
                    xs, ys = zip(*polygon, strict=True)
                    spans.append(
                        OCRSpan(
                            span_id=f"line-{j}",
                            line_id=f"line-{j}",
                            reading_order=j,
                            text_raw=text,
                            text_nfc=unicodedata.normalize("NFC", text),
                            box=Box(
                                x0=max(0, min(xs)) / image.width,
                                y0=max(0, min(ys)) / image.height,
                                x1=min(image.width, max(xs)) / image.width,
                                y1=min(image.height, max(ys)) / image.height,
                            ),
                            engine_score=confidence,
                        )
                    )
                result = OCRResult(
                    document_id=row.document_id,
                    image_sha256=row.raw_image_sha256,
                    engine="paddleocr",
                    engine_revision=revision,
                    preprocessing_hash=ph,
                    status="ok" if spans else "empty",
                    spans=spans,
                )
                store_cache(cache_dir, identity, result)
            records.append(result)
            items.append(
                {
                    "document_id": row.document_id,
                    "status": result.status,
                    "spans": len(result.spans),
                    "cache_key": cache_key(identity),
                    "cache_hit": hit,
                    "inference_seconds": seconds,
                }
            )
            print(f"OCR {index}/{len(selected)} {result.status}", flush=True)
    with (output / "ocr.jsonl").open("x", encoding="utf-8", newline="\n") as stream:
        for record in records:
            stream.write(record.model_dump_json() + "\n")
    write_model(
        output / "summary.json",
        {
            "protocol": OCR_PROTOCOL,
            "pool_sha256": digest(pool),
            "documents": len(records),
            "status_counts": dict(sorted(Counter(r.status for r in records).items())),
            "spans": sum(len(r.spans) for r in records),
            "cache_hits": sum(i["cache_hit"] for i in items),
            "cold_load_seconds": cold,
            "preprocessing_hash": ph,
            "gold_read": False,
            "human_quality_verified": False,
            "samples": items,
        },
    )
    _manifest(
        output, OCR_PROTOCOL, ("environment.json", "selection.json", "ocr.jsonl", "summary.json")
    )
    return records


def load_calibration_ocr(directory, pool):
    """Complete OCR bundle covering exactly the calibration documents."""
    from vidoclens.verify.fallback import load_ocr

    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("protocol") != OCR_PROTOCOL or manifest.get("complete") is not True:
        raise ValueError("incomplete calibration OCR")
    if any(sha256(directory / n) != c for n, c in manifest["files"].items()):
        raise ValueError("calibration OCR checksum mismatch")
    summary = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
    if summary["pool_sha256"] != digest(pool):
        raise ValueError("calibration OCR belongs to another pool")
    ocr = load_ocr(directory / "ocr.jsonl", pool)
    if ocr.keys() != {s.question.document_id for s in pool.samples}:
        raise ValueError("calibration OCR does not cover every document")
    return ocr


def frozen_teacher(root):
    from vidoclens.verify import fallback
    from vidoclens.verify.fallback_freeze import frozen_fallback

    profile = frozen_fallback(root)
    if (
        profile.implementation_sha256 != fallback.implementation_hash()
        or profile.prompt_sha256 != digest(fallback.prompt_templates()[profile.input_mode])
    ):
        raise ValueError("fallback implementation changed after freeze")
    return profile


def run_teacher(root, profile_path, ocr_dir, output, *, generator=None):
    import torch

    from vidoclens.verify import fallback

    _, binding, pool = frozen_verifier(root, profile_path)
    teacher = frozen_teacher(root)
    if binding.fallback_profile_sha256 != digest(teacher):
        raise ValueError("binding does not name the frozen fallback")
    ocr = load_calibration_ocr(ocr_dir, pool)
    output.mkdir(parents=True, exist_ok=False)
    if generator is None:
        from vidoclens.teacher.local_qwen import runtime_environment, validate_snapshot

        directory = fallback.model_dir(root, teacher.model_id, teacher.model_revision)
        snapshot = root / SNAPSHOT
        if sha256(snapshot) != teacher.snapshot_manifest_sha256:
            raise ValueError("snapshot manifest differs from frozen fallback")
        validate_snapshot(directory, snapshot, teacher)
        generator = fallback.FallbackGenerator(directory, teacher)
        write_model(output / "runtime.json", runtime_environment())
        executed = True
    else:
        write_model(output / "runtime.json", {"fixture_generator": True})
        executed = False
    write_model(output / "profile.json", teacher)
    write_model(output / "pool.json", pool)
    images = fallback.extract_images(
        root / "data/raw/receiptvqa/rotated_images.zip", pool, output / "images"
    )
    sources = {
        p.relative_to(root).as_posix(): sha256(p)
        for p in (
            Path(__file__),
            Path(fallback.__file__),
            Path(fallback.fallback_contracts.__file__),
            root / "src/vidoclens/teacher/local_qwen.py",
            root / "src/vidoclens/teacher/raw_labels.py",
        )
    }
    write_model(output / "source_manifest.json", sources)
    cuda = torch.cuda.is_available()
    if cuda:
        torch.cuda.reset_peak_memory_stats()
    rows = []
    samples = sorted(pool.samples, key=lambda s: s.question.qid)
    with (output / "predictions.jsonl").open("x", encoding="utf-8") as stream:
        for index, sample in enumerate(samples, 1):
            question = sample.question
            row = {"qid": question.qid, "document_id": question.document_id}
            try:
                text = fallback.prompt_text(
                    teacher.input_mode,
                    question.question_raw,
                    ocr.get(question.document_id),
                    max_ocr_tokens=teacher.max_ocr_tokens,
                )
            except LookupError as error:
                row |= {"outcome": str(error)}
            else:
                try:
                    row |= generator(images[sample.image_sha256], text)
                except (RuntimeError, ValueError) as error:
                    row |= {"outcome": "runtime_error", "error_type": type(error).__name__}
                    if cuda:
                        torch.cuda.empty_cache()
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            stream.flush()
            rows.append(row)
            if index % 50 == 0 or index == len(samples):
                done = Counter(r["outcome"] for r in rows)
                print(json.dumps({"done": index, "total": len(samples), **done}), flush=True)
    peak = torch.cuda.max_memory_reserved() if cuda else 0
    if any(sha256(root / name) != checksum for name, checksum in sources.items()):
        raise ValueError("source changed during fallback inference")
    observations = []
    for row in rows:
        _, answer = fallback.classify(row.get("raw_text", ""), row["outcome"] == "cap")
        observations.append(
            PredictionObservation(
                prediction=fallback.prediction(row["qid"], row["outcome"], answer),
                latency_ms=row["seconds"] * 1000 if "seconds" in row else None,
                cost_micro_usd=0,
                external_requests=0,
                image_transmissions=0,
            )
        )
    batch = VerificationBatch(
        pool_sha256=digest(pool),
        binding=binding,
        source="fallback_teacher",
        cache_regime="cache_miss",
        observations=tuple(observations),
    )
    write_model(output / "teacher.json", batch)
    write_model(
        output / "summary.json",
        {
            "protocol": TEACHER_PROTOCOL,
            "fallback_profile_sha256": digest(teacher),
            "pool_sha256": digest(pool),
            "ocr_manifest_sha256": sha256(ocr_dir / "manifest.json"),
            "outcomes": dict(sorted(Counter(r["outcome"] for r in rows).items())),
            "generation_seconds_total": sum(r.get("seconds", 0.0) for r in rows),
            "peak_reserved_bytes": peak,
            "inference_executed": executed,
            "api_calls": 0,
            "gold_read": False,
        },
    )
    _manifest(
        output,
        TEACHER_PROTOCOL,
        (
            "profile.json",
            "pool.json",
            "runtime.json",
            "source_manifest.json",
            "predictions.jsonl",
            "teacher.json",
            "summary.json",
        ),
    )
    return batch


def load_grid_registration(path):
    registration = json.loads(path.read_text(encoding="utf-8"))
    thresholds = registration.get("thresholds") or []
    if (
        registration.get("protocol") != GRID_PROTOCOL
        or registration.get("partition") != "dev_calibrate"
        or registration.get("registered_before_calibration_metrics") is not True
        or registration.get("fallback_eligibility") != "all_qids"
        or list(thresholds) != sorted(set(thresholds))
    ):
        raise ValueError("invalid routing grid registration")
    return registration


def routing_plan(root, profile_path, registration_path):
    """All-QA eligibility for the local fallback; thresholds come only from the registration."""
    from vidoclens.contracts.calibration import RoutingGridPlan

    registration = load_grid_registration(registration_path)
    if profile_path.parent.resolve() != (root / registration["verifier_freeze"]).resolve():
        raise ValueError("profile is not the registered verifier freeze")
    profile, _, pool = frozen_verifier(root, profile_path)
    return RoutingGridPlan(
        pool_sha256=digest(pool),
        verifier_profile_sha256=digest(profile),
        fixture_only=False,
        thresholds=tuple(registration["thresholds"]),
        fallback_eligible_qids=tuple(sorted(s.question.qid for s in pool.samples)),
        cost_metric=registration["cost_metric"],
        target_local_coverage=registration["target_local_coverage"],
        target_cost_ratio=registration["target_cost_ratio"],
        max_em_gap_to_teacher=registration["max_em_gap_to_teacher"],
    )


def rule_threshold(report, registration):
    """Replay the registered selection rule on a routing grid report; the owner still signs."""
    points = [p for p in report["points"] if not p["pareto_dominated"]]
    if not points:
        raise ValueError("no non-dominated routing point")
    floor = report["teacher_all_raw"]["strict_nfc_em"] - registration["max_em_gap_to_teacher"]
    close = [p for p in points if p["metrics"]["strict_nfc_em"] >= floor]
    if close and all(p["fallback_gpu_ms"] is not None for p in close):
        key = lambda p: (p["fallback_gpu_ms"], -p["local_coverage"], -p["threshold"])  # noqa: E731
        return min(close, key=key)["threshold"], "meets_em_gap"
    key = lambda p: (-p["metrics"]["strict_nfc_em"], -p["local_coverage"], -p["threshold"])  # noqa: E731
    return min(points, key=key)["threshold"], "highest_em_no_point_meets_gap"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    ocr = sub.add_parser("ocr")
    teacher = sub.add_parser("teacher")
    teacher.add_argument("--ocr-dir", type=Path, required=True)
    plan = sub.add_parser("routing-plan")
    rule = sub.add_parser("routing-rule")
    rule.add_argument("--grid", type=Path, required=True)
    for child in (plan, rule):
        child.add_argument("--registration", type=Path, required=True)
    for child in (ocr, teacher, plan):
        child.add_argument("--root", type=Path, default=Path("."))
        child.add_argument("--profile", type=Path, required=True)
        child.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "routing-rule":
        report = json.loads((args.grid / "report.json").read_text(encoding="utf-8"))
        threshold, reason = rule_threshold(report, load_grid_registration(args.registration))
        print(json.dumps({"rule_threshold": threshold, "reason": reason}))
        return
    root = args.root.resolve()
    if args.command == "ocr":
        records = run_ocr(root, args.profile, args.output)
        print(json.dumps({"documents": len(records), "output": str(args.output)}))
    elif args.command == "teacher":
        batch = run_teacher(root, args.profile, args.ocr_dir, args.output)
        print(json.dumps({"observations": len(batch.observations), "output": str(args.output)}))
    else:
        if args.output.exists():
            raise FileExistsError(args.output)
        write_model(args.output, routing_plan(root, args.profile, args.registration))
        print(json.dumps({"plan": str(args.output)}))


if __name__ == "__main__":
    main()
