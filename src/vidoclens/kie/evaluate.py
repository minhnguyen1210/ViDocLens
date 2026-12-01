"""Track B evaluation (configs/kie/synthetic_kie_v1.json): one registered run, then scoring.

python -m vidoclens.kie.evaluate run --ocr-python OCR_PY --output artifacts/phase6/kie_eval_v1
python -m vidoclens.kie.evaluate score --run artifacts/phase6/kie_eval_v1

``run`` (WSL ML venv, GPU) sends every evaluation document through ``OnlinePipeline.extract``
in the registered mode; it never reads gold. ``score`` reads gold only to compute the registered
metrics. Strict NFC exact on raw text is primary; normalized values are reported separately.
"""

import argparse
import json
import time
import unicodedata
from pathlib import Path

from vidoclens.common.pilot import environment, percentile, sha256
from vidoclens.contracts.kie import KIE_FIELDS, KieResponse
from vidoclens.filtering.io import write_model
from vidoclens.kie.questions import QUESTIONS
from vidoclens.kie.synthetic import REGISTRATION, evaluation_set, load_registration

RENDER = Path("artifacts/phase6/kie_synthetic_v1")
DEDUP = Path("artifacts/phase6/kie_synthetic_v1_dedup")
PROTOCOL = "synthetic_kie_eval_v1"


def nfc(text):
    return unicodedata.normalize("NFC", text)


def run(root, ocr_python, output, *, pipeline=None, mode="cascade"):
    registration = load_registration(root / REGISTRATION)
    if QUESTIONS != {k: v["question"] for k, v in registration["fields"].items()}:
        raise ValueError("serving questions differ from the registration")
    documents = evaluation_set(root, root / RENDER, root / DEDUP)
    output.mkdir(parents=True, exist_ok=False)
    write_model(output / "environment.json", environment())
    if pipeline is None:
        from vidoclens.serving.runtime import build_pipeline

        pipeline = build_pipeline(root, ocr_python)
    rows = []
    try:
        with (output / "predictions.jsonl").open("x", encoding="utf-8") as stream:
            for index, doc in enumerate(documents, 1):
                payload = (root / doc.image_path).read_bytes()
                if sha256(root / doc.image_path) != doc.image_sha256:
                    raise ValueError("evaluation image changed")
                start = time.perf_counter()
                result = pipeline.extract(payload, mode, f"kie-{doc.document_id}", QUESTIONS)
                row = {
                    "document_id": doc.document_id,
                    "seconds": time.perf_counter() - start,
                    "response": json.loads(result.model_dump_json()),
                }
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
                stream.flush()
                rows.append(row)
                if index % 20 == 0 or index == len(documents):
                    print(json.dumps({"done": index, "total": len(documents)}), flush=True)
    finally:
        close = getattr(getattr(pipeline, "ocr", None), "close", None)
        if close:
            close()
    seconds = [r["seconds"] for r in rows]
    write_model(
        output / "run.json",
        {
            "protocol": PROTOCOL,
            "registration_sha256": sha256(root / REGISTRATION),
            "render_manifest_sha256": sha256(root / RENDER / "manifest.json"),
            "dedup_manifest_sha256": sha256(root / DEDUP / "manifest.json"),
            "identity": rows[0]["response"]["identity"] if rows else None,
            "mode": mode,
            "documents": len(rows),
            "seconds_p50": percentile(seconds, 0.5) if seconds else None,
            "seconds_p95": percentile(seconds, 0.95) if seconds else None,
            "gold_read": False,
            "api_calls": 0,
        },
    )
    write_model(
        output / "manifest.json",
        {
            "protocol": PROTOCOL,
            "complete": True,
            "files": {
                n: sha256(output / n) for n in ("environment.json", "predictions.jsonl", "run.json")
            },
        },
    )
    return len(rows)


def score(root, run_dir):
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("protocol") != PROTOCOL or any(
        sha256(run_dir / n) != c for n, c in manifest["files"].items()
    ):
        raise ValueError("KIE run changed or incomplete")
    gold = {g.document_id: g for g in evaluation_set(root, root / RENDER, root / DEDUP)}
    predictions = {}
    for line in (run_dir / "predictions.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        predictions[row["document_id"]] = KieResponse.model_validate(row["response"])
    if predictions.keys() != gold.keys():
        raise ValueError("prediction population differs from the evaluation set")
    n = len(gold)
    fields, exact_docs = {}, 0
    for name in KIE_FIELDS:
        answered = correct = norm_correct = norm_defined = with_evidence = 0
        sources = {"student": 0, "teacher": 0}
        for doc_id, reference in gold.items():
            field = predictions[doc_id].fields[name]
            truth = reference.fields[name]
            if field.status != "answered":
                continue
            answered += 1
            sources[field.source] += 1
            with_evidence += bool(field.evidence)
            correct += nfc(field.raw) in {nfc(a) for a in truth.answers}
            if truth.normalized is not None:
                norm_defined += field.normalized is not None
                norm_correct += field.normalized == truth.normalized
        fields[name] = {
            "exact": correct / n,
            "coverage": answered / n,
            "selective_exact": correct / answered if answered else None,
            "answered": answered,
            "correct": correct,
            "sources": sources,
            "evidence_on_answered": with_evidence / answered if answered else None,
            **(
                {
                    "normalized_exact": norm_correct / n,
                    "normalized_defined_on_answered": norm_defined / answered if answered else None,
                }
                if name in ("total_amount", "timestamp")
                else {}
            ),
        }
    for doc_id, reference in gold.items():
        response = predictions[doc_id]
        exact_docs += all(
            response.fields[k].status == "answered"
            and nfc(response.fields[k].raw) in {nfc(a) for a in reference.fields[k].answers}
            for k in KIE_FIELDS
        )
    report = {
        "protocol": "synthetic_kie_score_v1",
        "run_manifest_sha256": sha256(run_dir / "manifest.json"),
        "documents": n,
        "fields": fields,
        "document_exact": exact_docs / n,
        "status_counts": {
            s: sum(p.status == s for p in predictions.values())
            for s in ("complete", "partial", "abstained")
        },
        "note": "synthetic Vietnamese receipts (ADR-P6-003); not human-labelled real receipts",
    }
    write_model(run_dir / "score.json", report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "score"))
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--ocr-python", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--run", type=Path)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if args.command == "run":
        if args.ocr_python is None or args.output is None:
            parser.error("run needs --ocr-python and --output")
        run(root, args.ocr_python, root / args.output)
    else:
        print(json.dumps(score(root, root / args.run), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
