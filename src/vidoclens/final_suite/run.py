"""Final-suite inference stages: prepare, ocr, students, teacher, seal (ADR-P6-004).

Every stage appends one JSON line per item and skips items already written, so an interrupted
stage resumes without redoing or overwriting work. A ``Budget`` stops a stage between items so
the campaign can run as several 3-4 hour sessions; ``session`` refuses to resume in a changed
environment and logs every session in ``sessions.jsonl``. Nothing here reads test gold or OOD
references. ``seal`` checks completeness, replays the frozen verifier/routing on the sealed
inputs (P3-check, P3-snap, P4) and hashes everything before scoring may open gold.
"""

import hashlib
import json
import time
import unicodedata
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from statistics import median

from vidoclens.common.pilot import environment, sha256
from vidoclens.contracts.dataset import ReceiptQuestion
from vidoclens.contracts.evaluation import AnswerPrediction
from vidoclens.contracts.models import OCRResult
from vidoclens.contracts.silver import SilverSample
from vidoclens.filtering.io import write_model

OOD_NAMESPACE = hashlib.sha256(b"vidoclens:final-suite-ood-namespace:v1").hexdigest()
IMAGES_ARCHIVE = Path("data/raw/receiptvqa/rotated_images.zip")
_MASK = (1 << 48) - 1
SOURCES = (
    "configs/final_suite/runner_v1.json",
    "src/vidoclens/final_suite/__main__.py",
    "src/vidoclens/final_suite/run.py",
    "src/vidoclens/final_suite/access.py",
    "src/vidoclens/final_suite/plan.py",
    "src/vidoclens/data/receiptvqa.py",
    "src/vidoclens/serving/runtime.py",
    "src/vidoclens/serving/ocr_client.py",
    "src/vidoclens/serving/ocr_worker.py",
    "src/vidoclens/ocr/paddle.py",
    "src/vidoclens/student/runtime.py",
    "src/vidoclens/student/collator.py",
    "src/vidoclens/verify/fallback.py",
    "src/vidoclens/verify/verifier.py",
    "src/vidoclens/verify/runtime.py",
    "src/vidoclens/eval/metrics.py",
)


class Budget:
    """Stops a stage between items once ``hours`` have passed; ``None`` means no limit."""

    def __init__(self, hours=None, clock=time.monotonic):
        self.clock = clock
        self.end = None if hours is None else clock() + hours * 3600

    def expired(self):
        return self.end is not None and self.clock() >= self.end


UNLIMITED = Budget()


def fingerprint(env):
    """What must not change between sessions: interpreter, packages and GPU model.

    Driver and kernel versions are recorded per session and reported as drift, not refused.
    """
    lines = env["gpu_inventory"].splitlines()
    gpu = lines[1].split(",")[0].strip() if len(lines) > 1 else env["gpu_inventory"]
    strict = {
        "python": env["python"],
        "executable": env["executable"],
        "packages": env["packages"],
        "gpu": gpu,
    }
    return hashlib.sha256(json.dumps(strict, sort_keys=True).encode()).hexdigest()


def _drift(env):
    lines = env["gpu_inventory"].splitlines()
    driver = lines[1].split(",")[1].strip() if len(lines) > 1 else None
    return {"platform": env["platform"], "gpu_driver": driver}


def session(run_dir, stage, hours, work, *, env=None):
    """Run ``work(budget) -> (complete, written)`` as one logged session."""
    env = env or environment()
    prepared = json.loads((run_dir / "environment.json").read_text(encoding="utf-8"))
    if fingerprint(env) != fingerprint(prepared):
        raise RuntimeError("environment changed since prepare; restore it before resuming")
    started = datetime.now(UTC).isoformat()
    complete, written = work(Budget(hours))
    with (run_dir / "sessions.jsonl").open("a", encoding="utf-8") as stream:
        _append(
            stream,
            {
                "stage": stage,
                "started_utc": started,
                "ended_utc": datetime.now(UTC).isoformat(),
                "hours_budget": hours,
                "complete": complete,
                "rows_written": written,
                "environment_fingerprint": fingerprint(env),
                **_drift(env),
            },
        )
    return {"stage": stage, "complete": complete, "rows_written": written}


def ood_sample(task) -> SilverSample:
    """OOD tasks wrapped for the frozen verifier contract in a reserved, non-dataset namespace."""
    image_id = int(task["image_sha256"][:12], 16) & _MASK
    question_id = int(hashlib.sha256(task["qid"].encode()).hexdigest()[:12], 16) & _MASK
    document_id = f"receiptvqa:{OOD_NAMESPACE}:image:{image_id}"
    return SilverSample(
        question=ReceiptQuestion(
            archive_sha256=OOD_NAMESPACE,
            source_split="test",
            source_image_id=image_id,
            source_question_id=question_id,
            source_row_index=0,
            filename=Path(task["image_path"]).name,
            document_id=document_id,
            qid=f"{document_id}:question:{question_id}",
            question_raw=task["question"],
            question_nfc=unicodedata.normalize("NFC", task["question"]),
        ),
        duplicate_group_id="ood:" + task["document_id"],
        image_sha256=task["image_sha256"],
    )


def _jsonl(path):
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def _append(stream, row):
    stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    stream.flush()


def _extract_test_images(root, samples, directory):
    directory.mkdir(parents=True, exist_ok=True)
    paths = {}
    with zipfile.ZipFile(root / IMAGES_ARCHIVE) as source:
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
            path = directory / (sample.image_sha256 + Path(members[0]).suffix.lower())
            if not path.exists():
                path.write_bytes(source.read(members[0]))
            if sha256(path) != sample.image_sha256:
                raise ValueError("image bytes mismatch")
            paths[sample.image_sha256] = path.relative_to(root).as_posix()
    return paths


def prepare(root, run_dir, *, test=(), ood=(), pilot=None):
    """Write items.jsonl (questions, image paths, groups; never answers) and the source manifest."""
    if (run_dir / "items.jsonl").exists():
        raise FileExistsError("run already prepared")
    run_dir.mkdir(parents=True, exist_ok=True)
    paths = _extract_test_images(root, test, run_dir / "images") if test else {}
    items = []
    for s in test:
        items.append(
            {
                "qid": s.question.qid,
                "slice": "dev_pilot" if pilot else "test",
                "group": s.duplicate_group_id,
                "image_path": paths[s.image_sha256],
                "sample": json.loads(s.model_dump_json()),
            }
        )
    for task in ood:
        if sha256(root / task["image_path"]) != task["image_sha256"]:
            raise ValueError("OOD image changed")
        items.append(
            {
                "qid": task["qid"],
                "slice": "ood:" + task["slice"],
                "group": "ood:" + task["document_id"],
                "image_path": task["image_path"],
                "sample": json.loads(ood_sample(task).model_dump_json()),
            }
        )
    if len({i["qid"] for i in items}) != len(items):
        raise ValueError("duplicate item qid")
    (run_dir / "items.jsonl").write_text(
        "".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items), encoding="utf-8"
    )
    write_model(run_dir / "sources.json", {p: sha256(root / p) for p in SOURCES})
    write_model(run_dir / "environment.json", environment())
    write_model(
        run_dir / "prepared.json",
        {
            "protocol": "final_suite_prepared_v1",
            "pilot": pilot,
            "items": len(items),
            "slices": {s: sum(i["slice"] == s for i in items) for s in {i["slice"] for i in items}},
            "items_sha256": sha256(run_dir / "items.jsonl"),
            "gold_read": False,
        },
    )
    return len(items)


def load_items(run_dir):
    prepared = json.loads((run_dir / "prepared.json").read_text(encoding="utf-8"))
    if sha256(run_dir / "items.jsonl") != prepared["items_sha256"]:
        raise ValueError("items changed after prepare")
    items = _jsonl(run_dir / "items.jsonl")
    for item in items:
        item["sample"] = SilverSample.model_validate(item["sample"])
    return items


def _documents(items):
    documents = {}
    for item in items:
        sample = item["sample"]
        documents.setdefault(sample.question.document_id, (item["image_path"], sample.image_sha256))
    return documents


def stage_ocr(root, run_dir, ocr_python, expected_hash, *, client=None, budget=UNLIMITED):
    from vidoclens.serving.ocr_client import OcrWorkerClient

    items = load_items(run_dir)
    path = run_dir / "ocr.jsonl"
    done = {r["document_id"] for r in _jsonl(path)}
    todo = [d for d in sorted(_documents(items).items()) if d[0] not in done]
    if not todo or budget.expired():
        return not todo, 0
    written = 0
    client = client or OcrWorkerClient(
        ocr_python, root, expected_hash=expected_hash, timeout_seconds=300
    )
    try:
        with path.open("a", encoding="utf-8") as stream:
            for document_id, (image, image_sha) in todo:
                if budget.expired():
                    return False, written
                start = time.perf_counter()
                try:
                    result = client(document_id, root / image, image_sha)
                except Exception:  # kept as an explicit OCR failure, never dropped
                    result = OCRResult(
                        document_id=document_id,
                        image_sha256=image_sha,
                        engine="paddleocr",
                        engine_revision="unavailable",
                        preprocessing_hash=expected_hash,
                        status="error",
                        error_code="ocr_runtime_error",
                    )
                row = json.loads(result.model_dump_json())
                row["seconds"] = time.perf_counter() - start
                _append(stream, row)
                written += 1
    finally:
        close = getattr(client, "close", None)
        if close:
            close()
    return True, written


def stage_students(root, run_dir, systems, *, engine_factory=None, budget=UNLIMITED):
    """One system at a time on the GPU; each writes predictions/<arm>-<seed>.jsonl."""
    items = load_items(run_dir)
    (run_dir / "predictions").mkdir(exist_ok=True)
    written = 0
    for name, files in systems.items():
        path = run_dir / "predictions" / (name.replace("/", "-") + ".jsonl")
        done = {r["qid"] for r in _jsonl(path)}
        todo = [i for i in items if i["qid"] not in done]
        if not todo:
            continue
        if budget.expired():
            return False, written
        engine = (engine_factory or _student_engine)(root, files)
        try:
            with path.open("a", encoding="utf-8") as stream:
                for item in todo:
                    if budget.expired():
                        return False, written
                    image = root / item["image_path"]
                    start = time.perf_counter()
                    try:
                        prediction = engine(item["sample"], image)
                    except Exception:
                        prediction = AnswerPrediction(
                            qid=item["sample"].question.qid, status="error"
                        )
                    _append(
                        stream,
                        {
                            "qid": item["qid"],
                            "status": prediction.status,
                            "answer_raw": prediction.answer_raw,
                            "seconds": time.perf_counter() - start,
                        },
                    )
                    written += 1
        finally:
            _release(engine)
    return True, written


def _student_engine(root, files):
    from vidoclens.serving.runtime import StudentEngine, TorchModes

    return StudentEngine(root, files.plan, files.checkpoint, TorchModes())


def _release(engine):
    model = getattr(engine, "model", None)
    if model is None:
        return
    import gc

    import torch

    engine.model = None
    del model
    gc.collect()
    torch.cuda.empty_cache()


def stage_teacher(root, run_dir, teacher, *, generator=None, budget=UNLIMITED):
    """Frozen local fallback with the sealed-to-be OCR; needs the OCR stage complete."""
    from vidoclens.verify import fallback

    items = load_items(run_dir)
    ocr = {
        r["document_id"]: OCRResult.model_validate({k: v for k, v in r.items() if k != "seconds"})
        for r in _jsonl(run_dir / "ocr.jsonl")
    }
    if set(ocr) != set(_documents(items)):
        raise ValueError("OCR stage incomplete")
    path = run_dir / "teacher.jsonl"
    done = {r["qid"] for r in _jsonl(path)}
    todo = [i for i in items if i["qid"] not in done]
    if not todo or budget.expired():
        return not todo, 0
    written = 0
    if generator is None:
        from vidoclens.serving.runtime import FALLBACK_SNAPSHOT
        from vidoclens.teacher.local_qwen import validate_snapshot

        directory = fallback.model_dir(root, teacher.model_id, teacher.model_revision)
        validate_snapshot(directory, root / FALLBACK_SNAPSHOT, teacher)
        generator = fallback.FallbackGenerator(directory, teacher)
    with path.open("a", encoding="utf-8") as stream:
        for item in todo:
            if budget.expired():
                return False, written
            sample = item["sample"]
            row = {"qid": item["qid"]}
            try:
                text = fallback.prompt_text(
                    teacher.input_mode,
                    sample.question.question_raw,
                    ocr[sample.question.document_id],
                    max_ocr_tokens=teacher.max_ocr_tokens,
                )
            except LookupError as error:
                row["outcome"] = str(error)
            else:
                try:
                    row |= generator(root / item["image_path"], text)
                except (RuntimeError, ValueError) as error:
                    row |= {"outcome": "runtime_error", "error_type": type(error).__name__}
            _append(stream, row)
            written += 1
    return True, written


def progress(run_dir, systems):
    """Rows done per stage and a remaining-time estimate from measured medians (no gold read)."""
    items = _jsonl(run_dir / "items.jsonl")
    documents = {i["sample"]["question"]["document_id"] for i in items}

    def block(rows, total, pooled=None):
        seconds = [r["seconds"] for r in rows if r.get("seconds") is not None] or pooled or []
        typical = median(seconds) if seconds else None
        left = total - len(rows)
        return {
            "done": len(rows),
            "total": total,
            "median_seconds": typical,
            "remaining_hours": None if typical is None else left * typical / 3600,
        }

    student_rows = {
        n: _jsonl(run_dir / "predictions" / (n.replace("/", "-") + ".jsonl")) for n in systems
    }
    pooled = [r["seconds"] for rows in student_rows.values() for r in rows if "seconds" in r]
    report = {
        "items": len(items),
        "documents": len(documents),
        "ocr": block(_jsonl(run_dir / "ocr.jsonl"), len(documents)),
        "students": {n: block(r, len(items), pooled) for n, r in student_rows.items()},
        "teacher": block(_jsonl(run_dir / "teacher.jsonl"), len(items)),
        "sessions": len(_jsonl(run_dir / "sessions.jsonl")),
        "sealed": (run_dir / "seal.json").exists(),
    }
    gpu = [b["remaining_hours"] for b in report["students"].values()]
    gpu.append(report["teacher"]["remaining_hours"])
    known = [h for h in gpu if h is not None]
    report["gpu_remaining_hours"] = sum(known) if len(known) == len(gpu) else None
    return report


class ReplayBackend:
    """Serves sealed teacher rows to the frozen cascade; latency is not part of the replay."""

    local = True

    def __init__(self, profile_sha256, rows, qids, fixture_only=False):
        self.profile_sha256, self.rows, self.qids = profile_sha256, rows, qids
        self.fixture_only = fixture_only

    def complete(self, request, *, timeout_seconds):
        from vidoclens.contracts.cascade import FallbackReply
        from vidoclens.filtering.io import digest
        from vidoclens.verify import fallback

        row = self.rows[self.qids[request.sample.question.qid]]
        raw = row.get("raw_text", "")
        _, answer = fallback.classify(raw, row["outcome"] == "cap")
        return FallbackReply(
            request_sha256=digest(request),
            fixture_only=self.fixture_only,
            status="completed",
            prediction=fallback.prediction(request.sample.question.qid, row["outcome"], answer),
            raw_response_sha256=hashlib.sha256(raw.encode("utf-8")).hexdigest(),
            actual_cost_micro_usd=0,
        )


def teacher_prediction(item, row):
    from vidoclens.verify import fallback

    _, answer = fallback.classify(row.get("raw_text", ""), row["outcome"] == "cap")
    return fallback.prediction(item["qid"], row["outcome"], answer)


def seal(root, run_dir, profile, routing, systems, representative="P2/42"):
    """Completeness, derived P3/P4 decisions, then one hash manifest. No gold is read."""
    from vidoclens.contracts.cascade import ExternalGate
    from vidoclens.contracts.verification import VerifierInput
    from vidoclens.filtering.io import digest
    from vidoclens.verify.runtime import CircuitBreaker, cascade
    from vidoclens.verify.verifier import verify

    if (run_dir / "seal.json").exists():
        raise FileExistsError("run already sealed")
    sessions = _jsonl(run_dir / "sessions.jsonl")
    if sessions:
        prepared_env = json.loads((run_dir / "environment.json").read_text(encoding="utf-8"))
        if any(s["environment_fingerprint"] != fingerprint(prepared_env) for s in sessions):
            raise ValueError("a session ran in a different environment")
    recorded = json.loads((run_dir / "sources.json").read_text(encoding="utf-8"))
    if any(sha256(root / p) != c for p, c in recorded.items()):
        raise ValueError("runner or frozen source changed during the campaign")
    items = load_items(run_dir)
    qids = [i["qid"] for i in items]
    ocr = {}
    for r in _jsonl(run_dir / "ocr.jsonl"):
        ocr[r["document_id"]] = OCRResult.model_validate(
            {k: v for k, v in r.items() if k != "seconds"}
        )
    if set(ocr) != set(_documents(items)):
        raise ValueError("OCR incomplete")
    predictions = {}
    for name in systems:
        rows = _jsonl(run_dir / "predictions" / (name.replace("/", "-") + ".jsonl"))
        if [r["qid"] for r in rows] != qids:
            raise ValueError(f"{name} predictions incomplete or out of order")
        predictions[name] = rows
    teacher = _jsonl(run_dir / "teacher.jsonl")
    if [r["qid"] for r in teacher] != qids:
        raise ValueError("teacher stage incomplete")
    student = predictions[representative]
    wrapped = {i["sample"].question.qid: k for k, i in enumerate(items)}
    backend = ReplayBackend(
        profile.binding.fallback_profile_sha256, teacher, wrapped, profile.binding.fixture_only
    )
    breaker = CircuitBreaker(failures=10**9, cooldown_seconds=1)
    with (run_dir / "derived.jsonl").open("x", encoding="utf-8") as stream:
        for item, row in zip(items, student, strict=True):
            sample = item["sample"]
            prediction = AnswerPrediction(
                qid=sample.question.qid, status=row["status"], answer_raw=row["answer_raw"]
            )
            value = VerifierInput(
                sample=sample, prediction=prediction, ocr=ocr[sample.question.document_id]
            )
            check = verify(value, profile.config, snap=False)
            snap = verify(value, profile.config, snap=True)
            outcome = cascade(
                value,
                profile,
                routing,
                ExternalGate(),
                mode="cascade",
                backend=backend,
                breaker=breaker,
                clock=lambda: 0.0,
            )
            _append(
                stream,
                {
                    "qid": item["qid"],
                    "P3-check": {
                        "status": check.status,
                        "answer": check.answer_after,
                        "rule_score": check.rule_score,
                        "reason": check.reason,
                    },
                    "P3-snap": {
                        "status": snap.status,
                        "answer": snap.answer_after,
                        "snap_applied": snap.snap_applied,
                        "reason": snap.reason,
                    },
                    "P4": {
                        "status": outcome.status,
                        "answer": outcome.answer,
                        "source": outcome.source,
                        "reason": outcome.reason,
                        "fallback": outcome.fallback_attempted,
                    },
                },
            )
    files = [
        "items.jsonl",
        "ocr.jsonl",
        "teacher.jsonl",
        "derived.jsonl",
        "sources.json",
        "prepared.json",
    ]
    files += [f"predictions/{n.replace('/', '-')}.jsonl" for n in systems]
    if sessions:
        files.append("sessions.jsonl")
    plan_sha = (
        json.loads((run_dir / "grant.json").read_text(encoding="utf-8"))["plan_sha256"]
        if (run_dir / "grant.json").exists()
        else None
    )
    write_model(
        run_dir / "seal.json",
        {
            "protocol": "final_suite_seal_v1",
            "plan_sha256": plan_sha,
            "verifier_profile_sha256": digest(profile),
            "routing_policy_sha256": digest(routing),
            "representative": representative,
            "files": {f: sha256(run_dir / f) for f in files},
            "sessions": len(sessions),
            "environment_drift": sorted(
                {json.dumps({k: s[k] for k in ("platform", "gpu_driver")}) for s in sessions}
            ),
            "gold_read": False,
        },
    )
    return len(items)
