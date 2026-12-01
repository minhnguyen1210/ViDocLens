"""GPU smoke for the real serving pipeline (ADR-P6-002). PC/WSL ML venv only.

python -m vidoclens.serving.smoke --ocr-python OCR_VENV_PY --output artifacts/phase6/NEW --count 30

Replays the first ``count`` dev_calibrate QAs (sorted by qid) through the loaded serving
engines and compares raw outputs with the frozen calibration runs: OCR (calibration_ocr_v1),
student (calibration_student_v1) and fallback (calibration_teacher_v1). It then times the full
``pipeline.vqa`` path. No gold is read; dev_calibrate was already used for routing selection,
so this is an engineering parity check, not an accuracy estimate.
"""

import argparse
import hashlib
import json
import time
from pathlib import Path

from vidoclens.common.pilot import environment, percentile, sha256
from vidoclens.contracts.cascade import FallbackRequest
from vidoclens.contracts.verification import VerificationPool
from vidoclens.filtering.io import read_model, write_model
from vidoclens.serving.online import canonical_png, online_sample

CAL = "artifacts/phase5"


def _rows(path):
    return {
        r["qid"]: r
        for r in (json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x)
    }


def _check(directory):
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("complete") is not True or any(
        sha256(directory / n) != c for n, c in manifest["files"].items()
    ):
        raise ValueError(f"{directory.name} changed")


def _ocr_view(result):
    return [(s.text_raw, s.box.model_dump(), s.engine_score) for s in result.spans]


def run(root, ocr_python, output, count):
    import torch

    from vidoclens.contracts.models import OCRResult
    from vidoclens.serving.runtime import build_pipeline

    teacher_dir, student_dir = (
        root / CAL / "calibration_teacher_v1",
        root / CAL / "calibration_student_v1",
    )
    ocr_dir = root / CAL / "calibration_ocr_v1"
    for d in (teacher_dir, student_dir, ocr_dir):
        _check(d)
    pool = read_model(teacher_dir / "pool.json", VerificationPool)
    samples = sorted(pool.samples, key=lambda s: s.question.qid)[:count]
    frozen_ocr = {}
    for line in (ocr_dir / "ocr.jsonl").read_text(encoding="utf-8").splitlines():
        record = OCRResult.model_validate_json(line)
        frozen_ocr[record.document_id] = record
    students, teachers = (
        _rows(student_dir / "predictions.jsonl"),
        _rows(teacher_dir / "predictions.jsonl"),
    )
    output.mkdir(parents=True, exist_ok=False)
    write_model(output / "environment.json", environment())
    torch.cuda.reset_peak_memory_stats()
    start = time.perf_counter()
    pipeline = build_pipeline(root, ocr_python, workdir=None)
    load_seconds = time.perf_counter() - start
    load_peak = torch.cuda.max_memory_reserved()
    rows, ocr_cache = [], {}
    scratch = output / "scratch"
    scratch.mkdir()
    try:
        for index, sample in enumerate(samples, 1):
            q = sample.question
            png = canonical_png(
                (teacher_dir / "images" / f"{sample.image_sha256}.jpg").read_bytes()
            )
            png_sha = hashlib.sha256(png).hexdigest()
            online = online_sample(png_sha, q.question_raw, f"smoke-{index}")
            path = scratch / f"{png_sha}.png"
            path.write_bytes(png)
            row = {"index": index, "qid": q.qid}
            if q.document_id not in ocr_cache:
                mark = time.perf_counter()
                ocr = pipeline.ocr(online.question.document_id, path, png_sha)
                row["ocr_seconds"] = time.perf_counter() - mark
                ocr_cache[q.document_id] = ocr
                row["ocr_match"] = _ocr_view(ocr) == _ocr_view(frozen_ocr[q.document_id])
            ocr = ocr_cache[q.document_id]
            mark = time.perf_counter()
            prediction = pipeline.student(online, path)
            row["student_seconds"] = time.perf_counter() - mark
            row["student_match"] = prediction.answer_raw == students[q.qid]["answer_raw"]
            pipeline.backend.images[png_sha] = path
            request = FallbackRequest(
                sample=online,
                ocr=ocr,
                binding=pipeline.profile.binding,
            )
            mark = time.perf_counter()
            reply = pipeline.backend.complete(request, timeout_seconds=120)
            row["fallback_seconds"] = time.perf_counter() - mark
            frozen = teachers[q.qid]
            expected = frozen.get("raw_text") if frozen["outcome"] == "answered" else None
            got = reply.prediction.answer_raw if reply.prediction else None
            row["fallback_match"] = got == expected
            pipeline.backend.images.pop(png_sha, None)
            result = pipeline.vqa(png, q.question_raw, "cascade", f"smoke-e2e-{index}")
            row["e2e"] = {
                "status": result.status,
                "source": result.source,
                "reason": result.reason,
                "timings_ms": result.timings_ms,
            }
            rows.append(row)
            print(json.dumps({k: row[k] for k in row if k.endswith("match")} | {"i": index}))
    finally:
        pipeline.ocr.close()
        for p in scratch.iterdir():
            p.unlink()
        scratch.rmdir()
    totals = [r["e2e"]["timings_ms"]["total"] / 1000 for r in rows]
    summary = {
        "protocol": "phase6_serving_smoke_v1",
        "identity": pipeline.identity.model_dump(mode="json"),
        "qas": len(rows),
        "documents": len(ocr_cache),
        "ocr_match": sum(r.get("ocr_match", False) for r in rows if "ocr_match" in r),
        "student_match": sum(r["student_match"] for r in rows),
        "fallback_match": sum(r["fallback_match"] for r in rows),
        "e2e_status": {
            s: sum(r["e2e"]["status"] == s for r in rows) for s in ("answered", "abstained")
        },
        "load_seconds": load_seconds,
        "load_peak_reserved_bytes": load_peak,
        "run_peak_reserved_bytes": torch.cuda.max_memory_reserved(),
        "e2e_seconds_p50": percentile(totals, 0.5),
        "e2e_seconds_p95": percentile(totals, 0.95),
        "gold_read": False,
        "api_calls": 0,
        "partition": "dev_calibrate (already used for routing; parity, not accuracy)",
    }
    (output / "rows.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8"
    )
    write_model(output / "summary.json", summary)
    write_model(
        output / "manifest.json",
        {
            "protocol": "phase6_serving_smoke_v1",
            "complete": True,
            "files": {
                n: sha256(output / n) for n in ("environment.json", "rows.jsonl", "summary.json")
            },
        },
    )
    print(json.dumps(summary, indent=2))
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--ocr-python", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--count", type=int, default=30)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    output = (root / args.output).resolve()
    output.relative_to(root / "artifacts")
    run(root, args.ocr_python, output, args.count)


if __name__ == "__main__":
    main()
