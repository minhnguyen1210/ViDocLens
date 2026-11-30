"""Local fallback teacher pilot/teacher-all runner (ADR-P5-004). No API, download or gold input.

python -m vidoclens.verify.fallback snapshot|profile|run|select --help

``run`` generates one answer per QA with a pinned Qwen3-VL snapshot on the local GPU and
publishes a ``VerificationBatch`` with ``source="fallback_teacher"``. ``select`` is the only
step that reads gold, through the evaluator, and replays the rule registered in
``configs/verifier/fallback_selection_v1.json``. Raw text is preserved; nothing is rewritten.
"""

import argparse
import json
import time
import zipfile
from collections import Counter
from pathlib import Path

from vidoclens.common.pilot import percentile, sha256
from vidoclens.contracts import fallback as fallback_contracts
from vidoclens.contracts.evaluation import AnswerPrediction
from vidoclens.contracts.fallback import LocalFallbackProfile
from vidoclens.contracts.local_teacher import LocalModelSnapshot
from vidoclens.contracts.models import OCRResult
from vidoclens.contracts.verification import (
    PredictionObservation,
    VerificationBatch,
    VerifierInput,
)
from vidoclens.filtering.io import digest, read_model, write_model

REGISTRATION_PROTOCOL = "phase5_fallback_selection_v1"
SENTINEL = "<unanswerable>"
QUESTION_PREFIX = "Câu hỏi: "
OCR_NOTE = (
    "Văn bản OCR bên dưới có thể sai; chỉ dùng để hỗ trợ đọc ảnh, "
    "ưu tiên những gì nhìn thấy trong ảnh.\n"
)
# Outcomes where the model produced a complete output (registration: "non-error outputs").
COMPLETE = frozenset({"answered", "unanswerable", "blank"})
FAILURES = frozenset({"cap", "input_cap", "ocr_token_limit", "ocr_missing", "runtime_error"})
GIB = 2**30


def base_prompt():
    from vidoclens.teacher.raw_labels import PROMPT

    if not PROMPT.endswith(QUESTION_PREFIX):
        raise ValueError("raw_single_v1 prompt layout changed")
    return PROMPT


def prompt_templates():
    prompt = base_prompt()
    return {
        "image_only": prompt + "{question}",
        "image_ocr": prompt[: -len(QUESTION_PREFIX)]
        + OCR_NOTE
        + "OCR:\n{ocr}\n"
        + QUESTION_PREFIX
        + "{question}",
    }


def ocr_lines(ocr, max_tokens):
    """Reading-order text only; over the cap is an explicit failure, never truncation."""
    if ocr is None or ocr.status != "ok" or not ocr.spans:
        raise LookupError("ocr_missing")
    rows = sorted(ocr.spans, key=lambda s: (s.reading_order, s.span_id))
    text = "\n".join(s.text_raw for s in rows)
    if len(text.split()) > max_tokens:
        raise LookupError("ocr_token_limit")
    return text


def prompt_text(mode, question, ocr=None, *, max_ocr_tokens=4096):
    templates = prompt_templates()
    if mode == "image_only":
        return templates[mode].format(question=question)
    if mode == "image_ocr":
        return (
            templates[mode]
            .replace("{ocr}", ocr_lines(ocr, max_ocr_tokens))
            .replace("{question}", question)
        )
    raise ValueError("unknown fallback input mode")


def classify(raw, truncated):
    """Map raw output to (outcome, prediction answer). Raw text is kept byte-for-byte."""
    if truncated:
        return "cap", None
    if not raw.strip():
        return "blank", None
    if raw.strip() == SENTINEL:
        return "unanswerable", None
    return "answered", raw


def prediction(qid, outcome, answer):
    if outcome == "answered":
        return AnswerPrediction(qid=qid, status="answered", answer_raw=answer)
    return AnswerPrediction(qid=qid, status="abstained" if outcome in COMPLETE else "error")


def implementation_hash():
    root = Path(__file__).resolve().parents[1]
    return digest(
        [
            p.read_text(encoding="utf-8")
            for p in (
                Path(__file__),
                Path(fallback_contracts.__file__),
                root / "teacher/local_qwen.py",
                root / "teacher/raw_labels.py",
            )
        ]
    )


def model_dir(root, model_id, revision):
    return root / "artifacts/models" / model_id.split("/", 1)[1] / revision


def make_snapshot(root, model_id, revision, output):
    from vidoclens.teacher.local_qwen import snapshot_files

    directory = model_dir(root, model_id, revision)
    if output.resolve().is_relative_to(directory.resolve()):
        raise ValueError("snapshot manifest must live outside the model directory")
    write_model(
        output,
        LocalModelSnapshot(
            model_id=model_id, model_revision=revision, files=snapshot_files(directory)
        ),
    )


def load_registration(path):
    registration = json.loads(path.read_text(encoding="utf-8"))
    if registration.get("protocol") != REGISTRATION_PROTOCOL:
        raise ValueError("unsupported fallback registration")
    return registration


def make_profile(registration_path, name, snapshot_path):
    registration = load_registration(registration_path)
    candidate = registration["candidates"][name]
    snapshot = read_model(snapshot_path, LocalModelSnapshot)
    if (snapshot.model_id, snapshot.model_revision) != (
        candidate["model_id"],
        candidate["model_revision"],
    ):
        raise ValueError("snapshot is not the registered candidate model")
    runtime = registration["shared_runtime"]
    if (runtime["max_new_tokens"], runtime["max_image_pixels"], runtime["seed"]) != (
        128,
        262144,
        42,
    ):
        raise ValueError("registration runtime differs from the profile contract")
    return LocalFallbackProfile(
        candidate=name,
        registration_sha256=sha256(registration_path),
        model_id=candidate["model_id"],
        model_revision=candidate["model_revision"],
        snapshot_manifest_sha256=sha256(snapshot_path),
        input_mode=candidate["input"],
        prompt_sha256=digest(prompt_templates()[candidate["input"]]),
        implementation_sha256=implementation_hash(),
    )


def check_profile(profile, registration_path):
    registration = load_registration(registration_path)
    if (
        profile.registration_sha256 != sha256(registration_path)
        or profile.implementation_sha256 != implementation_hash()
        or profile.prompt_sha256 != digest(prompt_templates()[profile.input_mode])
        or registration["candidates"][profile.candidate]["input"] != profile.input_mode
    ):
        raise ValueError("fallback profile differs from registration/implementation")
    return registration


def binding_for(root, profile):
    from vidoclens.verify.pc import context

    binding = context(root)[3]
    return binding.model_copy(update={"fallback_profile_sha256": digest(profile)})


def load_ocr(path, pool):
    documents = {s.question.document_id: s.image_sha256 for s in pool.samples}
    result = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        record = OCRResult.model_validate_json(line)
        if record.document_id in result:
            raise ValueError("duplicate OCR document")
        if record.document_id in documents:
            if record.image_sha256 != documents[record.document_id]:
                raise ValueError("OCR image mismatch")
            result[record.document_id] = record
    return result


def extract_images(archive, pool, directory):
    directory.mkdir()
    paths = {}
    with zipfile.ZipFile(archive) as source:
        by_stem = {}
        for name in source.namelist():
            if not name.endswith("/"):
                by_stem.setdefault(Path(name).stem, []).append(name)
        for sample in pool.samples:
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


class FallbackGenerator:
    """Same verified NF4 loader as the Phase 4 teacher; greedy, one QA per call."""

    def __init__(self, directory, profile):
        from vidoclens.teacher.local_qwen import QwenLocalBackend

        self.backend = QwenLocalBackend(directory, profile)

    def __call__(self, image_path, text):
        import torch
        from PIL import Image, ImageOps
        from transformers import GenerationConfig

        from vidoclens.teacher.local_qwen import greedy_generate

        backend, config = self.backend, self.backend.config
        if backend.model is None:
            backend._load()
        model, processor = backend.model, backend.processor
        torch.manual_seed(config.seed)
        with Image.open(image_path) as source:
            rgb = ImageOps.exif_transpose(source).convert("RGB")
        messages = [
            {"role": "user", "content": [{"type": "image"}, {"type": "text", "text": text}]}
        ]
        chat = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = processor(text=[chat], images=[rgb], return_tensors="pt").to("cuda:0")
        inputs.pop("token_type_ids", None)
        tokens = inputs.input_ids.shape[1]
        pixels = int(inputs.image_grid_thw[0].prod()) * processor.image_processor.patch_size**2
        if tokens > config.max_input_tokens or pixels > config.max_image_pixels:
            return {"outcome": "input_cap", "input_tokens": tokens}
        decoding = GenerationConfig(
            max_new_tokens=config.max_new_tokens,
            do_sample=False,
            num_beams=1,
            eos_token_id=model.generation_config.eos_token_id,
            pad_token_id=model.generation_config.pad_token_id,
            bos_token_id=model.generation_config.bos_token_id,
            use_cache=True,
        )
        torch.cuda.synchronize()
        started = time.perf_counter()
        with torch.inference_mode():
            output = greedy_generate(model, inputs, decoding)
        torch.cuda.synchronize()
        seconds = time.perf_counter() - started
        ids = output[0, tokens:]
        raw = processor.decode(ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)
        eos = decoding.eos_token_id
        eos = eos if isinstance(eos, list) else [eos]
        truncated = len(ids) >= config.max_new_tokens and (
            not len(ids) or ids[-1].item() not in eos
        )
        outcome, _ = classify(raw, truncated)
        return {
            "outcome": outcome,
            "raw_text": raw,
            "input_tokens": tokens,
            "output_tokens": len(ids),
            "seconds": seconds,
        }


def run(root, profile_path, registration_path, ocr_path, output, *, generator=None):
    import torch

    from vidoclens.teacher.local_qwen import runtime_environment, validate_snapshot
    from vidoclens.verify.pc import pool_for

    profile = read_model(profile_path, LocalFallbackProfile)
    registration = check_profile(profile, registration_path)
    if profile.status != "candidate":
        raise PermissionError("teacher-all on other partitions needs the frozen-fallback workflow")
    if sha256(root / registration["cohort"]) != registration["cohort_sha256"]:
        raise ValueError("cohort checksum mismatch")
    pool = pool_for(root, registration["partition"])
    if pool.partition != "dev_select" or pool.cohort_sha256 != registration["cohort_sha256"]:
        raise PermissionError(
            "fallback selection pilot belongs to the registered dev_select cohort"
        )
    if ocr_path.resolve() != (root / registration["ocr"]).resolve():
        raise ValueError("OCR source differs from registration")
    ocr = load_ocr(ocr_path, pool)
    binding = binding_for(root, profile)
    directory = model_dir(root, profile.model_id, profile.model_revision)
    snapshot = output.parent / "snapshots" / f"{profile.model_id.split('/', 1)[1]}.json"
    output.mkdir(parents=True, exist_ok=False)
    if generator is None:
        validate_snapshot(directory, snapshot, profile)
        generator = FallbackGenerator(directory, profile)
        write_model(output / "runtime.json", runtime_environment())
    else:
        write_model(output / "runtime.json", {"fixture_generator": True})
    write_model(output / "profile.json", profile)
    write_model(output / "pool.json", pool)
    images = extract_images(
        root / "data/raw/receiptvqa/rotated_images.zip", pool, output / "images"
    )
    sources = {
        p.relative_to(root).as_posix(): sha256(p)
        for p in (
            Path(__file__),
            Path(fallback_contracts.__file__),
            root / "src/vidoclens/teacher/local_qwen.py",
            root / "src/vidoclens/teacher/raw_labels.py",
        )
    }
    write_model(output / "source_manifest.json", sources)
    rows, peak = [], 0
    cuda = torch.cuda.is_available()
    if cuda:
        torch.cuda.reset_peak_memory_stats()
    samples = sorted(pool.samples, key=lambda s: s.question.qid)
    with (output / "predictions.jsonl").open("x", encoding="utf-8") as stream:
        for index, sample in enumerate(samples, 1):
            question = sample.question
            row = {"qid": question.qid, "document_id": question.document_id}
            try:
                text = prompt_text(
                    profile.input_mode,
                    question.question_raw,
                    ocr.get(question.document_id),
                    max_ocr_tokens=profile.max_ocr_tokens,
                )
            except LookupError as error:
                row |= {"outcome": str(error)}
            else:
                try:
                    row |= generator(images[sample.image_sha256], text)
                except (RuntimeError, ValueError) as error:
                    # OOM/runtime failures stay in the denominator; message text is not logged.
                    row |= {"outcome": "runtime_error", "error_type": type(error).__name__}
                    if cuda:
                        torch.cuda.empty_cache()
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            stream.flush()
            rows.append(row)
            if index % 25 == 0 or index == len(samples):
                done = Counter(r["outcome"] for r in rows)
                print(json.dumps({"done": index, "total": len(samples), **done}), flush=True)
    if cuda:
        peak = torch.cuda.max_memory_reserved()
    if any(sha256(root / name) != checksum for name, checksum in sources.items()):
        raise ValueError("source changed during fallback inference")
    observations = []
    for row in rows:
        _, answer = classify(row.get("raw_text", ""), row["outcome"] == "cap")
        observations.append(
            PredictionObservation(
                prediction=prediction(row["qid"], row["outcome"], answer),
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
    write_model(output / "fallback.json", batch)
    summary = {
        "protocol": "local_fallback_run_v1",
        "candidate": profile.candidate,
        "profile_sha256": digest(profile),
        "pool_sha256": digest(pool),
        "ocr_sha256": sha256(ocr_path),
        "outcomes": dict(sorted(Counter(r["outcome"] for r in rows).items())),
        "generation_seconds_total": sum(r.get("seconds", 0.0) for r in rows),
        "peak_reserved_bytes": peak,
        "inference_executed": isinstance(generator, FallbackGenerator),
        "api_calls": 0,
        "gold_read": False,
    }
    write_model(output / "summary.json", summary)
    names = (
        "profile.json",
        "pool.json",
        "runtime.json",
        "source_manifest.json",
        "predictions.jsonl",
        "fallback.json",
        "summary.json",
    )
    write_model(
        output / "manifest.json",
        {
            "protocol": "local_fallback_run_bundle_v1",
            "complete": True,
            "files": {n: sha256(output / n) for n in names},
        },
    )
    return batch


def load_run(directory):
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("protocol") != "local_fallback_run_bundle_v1" or not manifest.get("complete"):
        raise ValueError("incomplete fallback run")
    if any(sha256(directory / n) != c for n, c in manifest["files"].items()):
        raise ValueError("fallback run checksum mismatch")
    rows = [
        json.loads(line)
        for line in (directory / "predictions.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    return (
        read_model(directory / "profile.json", LocalFallbackProfile),
        read_model(directory / "fallback.json", VerificationBatch),
        rows,
        json.loads((directory / "summary.json").read_text(encoding="utf-8")),
    )


def candidate_report(registration, profile, batch, rows, summary, references, extras):
    from vidoclens.eval.metrics import evaluate_answers

    predictions = [o.prediction for o in batch.observations]
    metrics = evaluate_answers(references, predictions).model_dump(mode="json")
    outcomes = Counter(r["outcome"] for r in rows)
    n = len(references)
    correct = round(metrics["strict_nfc_em"] * n)
    reference = registration["reference_system"]
    constraints = {
        "all_qa_recorded": len(rows) == n
        and {r["qid"] for r in rows} == {x.qid for x in references},
        "runtime_errors_zero": outcomes["runtime_error"] == 0,
        "complete_outputs_at_least_90pct": sum(outcomes[k] for k in COMPLETE) >= 0.9 * n,
        "peak_reserved_at_most_11_gib": 0 < summary["peak_reserved_bytes"] <= 11 * GIB,
        "strict_em_above_reference": correct > reference["correct"],
    }
    seconds = [r["seconds"] for r in rows if "seconds" in r]
    return {
        "profile_sha256": digest(profile),
        "batch_sha256": digest(batch),
        "model": f"{profile.model_id}@{profile.model_revision}",
        "input_mode": profile.input_mode,
        "metrics": metrics,
        "correct": correct,
        "outcomes": dict(sorted(outcomes.items())),
        "generation_seconds_total": summary["generation_seconds_total"],
        "generation_seconds_p50": percentile(seconds, 0.5) if seconds else None,
        "generation_seconds_p95": percentile(seconds, 0.95) if seconds else None,
        "peak_reserved_gib": summary["peak_reserved_bytes"] / GIB,
        "constraints": constraints,
        "eligible": all(constraints.values()),
        **extras,
    }


def reported_extras(pool, batch, ocr, references, student_snap, verifier_config):
    """Reported, never used for selection: verified teacher and student-abstained subset."""
    from vidoclens.eval.metrics import evaluate_answers
    from vidoclens.verify.verifier import verify

    samples = {s.question.qid: s for s in pool.samples}
    teacher = {o.prediction.qid: o.prediction for o in batch.observations}
    checked = []
    for qid in sorted(samples):
        value = VerifierInput(
            sample=samples[qid],
            prediction=teacher[qid],
            ocr=ocr.get(samples[qid].question.document_id),
        )
        decision = verify(value, verifier_config, snap=False)
        checked.append(
            AnswerPrediction(qid=qid, status=decision.status, answer_raw=decision.answer_after)
        )
    verified = evaluate_answers(references, checked).model_dump(mode="json")
    abstained = {d.qid for d in student_snap if d.status != "answered"}
    subset = [r for r in references if r.qid in abstained]
    on_subset = (
        evaluate_answers(subset, [teacher[r.qid] for r in subset]).model_dump(mode="json")
        if subset
        else None
    )
    return {
        "verified_P3_check": {
            k: verified[k] for k in ("coverage", "selective_em", "strict_nfc_em", "n_answered")
        },
        "student_P3_snap_abstained": {
            "n_questions": len(subset),
            "teacher_strict_nfc_em": on_subset["strict_nfc_em"] if on_subset else None,
        },
    }


def select(root, registration_path, runs, verifier_bundle, output):
    from vidoclens.data.freeze import load_frozen_plan
    from vidoclens.eval.receiptvqa_gold import load_evaluation_gold
    from vidoclens.verify.bundle import load_bundle

    registration = load_registration(registration_path)
    if set(runs) != set(registration["candidates"]):
        raise ValueError("every registered candidate needs exactly one complete run")
    loaded = {name: load_run(Path(path)) for name, path in runs.items()}
    pools = {r[1].pool_sha256 for r in loaded.values()}
    if len(pools) != 1:
        raise ValueError("candidates must share one pool")
    pool, _, verifier_ocr, verifier_profile, decisions = load_bundle(verifier_bundle)
    if digest(pool) != pools.pop() or pool.cohort_sha256 != registration["cohort_sha256"]:
        raise ValueError("verifier bundle belongs to another pool")
    qids = {s.question.qid for s in pool.samples}
    references = tuple(
        r
        for r in load_evaluation_gold(
            root / "data/raw/receiptvqa/ReceiptVQA_annotations.zip",
            load_frozen_plan(root / "data/splits/receiptvqa_containment_v1", 10),
            partition="dev_select",
        )
        if r.qid in qids
    )
    ocr = {r.document_id: r for r in verifier_ocr}
    rows = {}
    for name, (profile, batch, predictions, summary) in sorted(loaded.items()):
        check_profile(profile, registration_path)
        if profile.candidate != name:
            raise ValueError("run/candidate name mismatch")
        extras = reported_extras(
            pool, batch, ocr, references, decisions["P3-snap"], verifier_profile.config
        )
        rows[name] = candidate_report(
            registration, profile, batch, predictions, summary, references, extras
        )

    def rank(name):
        row = rows[name]
        return (
            -row["metrics"]["strict_nfc_em"],
            -row["metrics"]["strict_nfc_anls"],
            row["generation_seconds_total"],
            name,
        )

    eligible = sorted((n for n in rows if rows[n]["eligible"]), key=rank)
    report = {
        "protocol": "local_fallback_selection_report_v1",
        "registration_sha256": sha256(registration_path),
        "partition": "dev_select",
        "n_questions": len(references),
        "reference_system": registration["reference_system"],
        "verifier_for_reported_extras": {
            "bundle": verifier_bundle.as_posix(),
            "config_sha256": digest(verifier_profile.config),
        },
        "candidates": rows,
        "ranking": eligible,
        "selected": eligible[0] if eligible else None,
        "if_none_selected": registration["no_eligible_candidate"],
        "in_sample_note": "dev_select choice; dev_calibrate/test/OOD give the unselected estimates",
    }
    write_model(output, report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    snap = sub.add_parser("snapshot")
    snap.add_argument("--model-id", required=True)
    snap.add_argument("--revision", required=True)
    prof = sub.add_parser("profile")
    prof.add_argument("--candidate", required=True)
    prof.add_argument("--snapshot", type=Path, required=True)
    runner = sub.add_parser("run")
    runner.add_argument("--profile", type=Path, required=True)
    runner.add_argument("--ocr", type=Path, required=True)
    choose = sub.add_parser("select")
    choose.add_argument("--run", action="append", required=True, metavar="NAME=RUN_DIR")
    choose.add_argument("--verifier-bundle", type=Path, required=True)
    for child in (prof, runner, choose):
        child.add_argument("--registration", type=Path, required=True)
    for child in (snap, prof, runner, choose):
        child.add_argument("--root", type=Path, default=Path("."))
        child.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if args.command == "snapshot":
        make_snapshot(root, args.model_id, args.revision, args.output)
    elif args.command == "profile":
        write_model(args.output, make_profile(args.registration, args.candidate, args.snapshot))
    elif args.command == "run":
        run(root, args.profile, args.registration, args.ocr, args.output)
    else:
        runs = dict(item.split("=", 1) for item in args.run)
        if len(runs) != len(args.run):
            raise ValueError("duplicate candidate name")
        report = select(root, args.registration, runs, args.verifier_bundle, args.output)
        print(json.dumps({"selected": report["selected"], "ranking": report["ranking"]}))
        return
    print(json.dumps({"command": args.command, "output": str(args.output), "api_calls": 0}))


if __name__ == "__main__":
    main()
