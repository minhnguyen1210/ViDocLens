"""Synthetic Track B gold (configs/kie/synthetic_kie_v1.json, ADR-P6-003).

python -m vidoclens.kie.synthetic render --output artifacts/phase6/kie_synthetic_v1
python -m vidoclens.kie.synthetic dedup --render artifacts/phase6/kie_synthetic_v1 \
    --output artifacts/phase6/kie_synthetic_v1_dedup          (NumPy: OCR/ML venv)

Renders with the registered seed; the reference for each field is exactly the text the renderer
drew and its warped glyph boxes. No model, OCR or teacher is used. Images go to data/processed
(ignored); gold and reports to new artifact directories with a manifest written last.
"""

import argparse
import hashlib
import io
import json
import random
from collections import Counter
from pathlib import Path

from vidoclens.common.pilot import sha256
from vidoclens.contracts.kie import KIE_FIELDS, KieGoldDocument, KieGoldField
from vidoclens.contracts.models import Box
from vidoclens.data import synth_receipts as sr
from vidoclens.data.images import canonical_image, pixel_sha256
from vidoclens.filtering.io import write_model

REGISTRATION = Path("configs/kie/synthetic_kie_v1.json")
IMAGES = Path("data/processed/kie_synthetic_v1/images")
PROTOCOL = "synthetic_kie_render_v1"
OOD_SYNTH_TASKS = Path("artifacts/phase5/ood_reference_v1/synthetic/tasks.jsonl")


def load_registration(path: Path) -> dict:
    registration = json.loads(path.read_text(encoding="utf-8"))
    if (
        registration.get("protocol") != "synthetic_kie_registration_v1"
        or registration.get("registered_before_model_evaluation") is not True
        or registration.get("test_or_ood_tuning_allowed") is not False
        or set(registration["fields"]) != set(KIE_FIELDS)
    ):
        raise ValueError("invalid synthetic KIE registration")
    return registration


def _manifest(directory, protocol, names, extra=None):
    write_model(
        directory / "manifest.json",
        {
            "protocol": protocol,
            "complete": True,
            **(extra or {}),
            "files": {n: sha256(directory / n) for n in names},
        },
    )


def render_document(index, fonts, config, seed, field_map):
    """Same pipeline as ``synth_receipts.generate_document`` minus question sampling."""
    rng = random.Random(
        int(hashlib.sha256(f"{sr.GENERATOR}:kie:{seed}:{index}".encode()).hexdigest(), 16)
    )
    paper_kind = sr._pick(rng, config["paper_mix"])
    a4 = paper_kind == "A4"
    category = config["a4_category"] if a4 else rng.choice(config["categories"])
    mode = sr._pick(rng, config["capture_mix"])
    content = sr.make_content(rng, category, a4)
    paper, fields, template, family, overflow = sr.build_receipt(content, fonts, rng, paper_kind)
    image, forward, quality = sr.capture(paper, rng, mode, config)
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=quality, optimize=False)
    payload = buffer.getvalue()
    final, _ = canonical_image(payload)
    gray = final.convert("L")
    rules = config["legibility"]
    gold, reasons = {}, []
    for name, source in field_map.items():
        if source not in fields or source in overflow:
            reasons.append(f"{name}:not_printed")
            continue
        spans, boxes = fields[source], []
        for _, box in spans:
            mapped, clipped = sr.map_box(box, forward, final.size)
            height, contrast = sr.legibility(gray, mapped)
            if (
                clipped > rules["max_clipped_fraction"]
                or height < rules["min_box_height_px"]
                or contrast < rules["min_contrast"]
            ):
                reasons.append(f"{name}:illegible")
                break
            w, h = final.size
            boxes.append(
                Box(x0=mapped[0] / w, y0=mapped[1] / h, x1=mapped[2] / w, y1=mapped[3] / h)
            )
        else:
            text = " ".join(t for t, _ in spans)
            answers = [text]
            normalized = None
            if name == "total_amount":
                bare = sr._bare(text, content["style"])
                if bare != text:
                    answers.append(bare)
                normalized = str(content["total"])
            elif name == "timestamp":
                normalized = content["when"].date().isoformat()
            gold[name] = KieGoldField(
                answers=tuple(answers), normalized=normalized, boxes=tuple(boxes)
            )
    meta = {
        "index": index,
        "category": category,
        "paper": paper_kind,
        "capture": mode,
        "template": template,
        "font_family": family,
        "jpeg_quality": quality,
        "width": final.width,
        "height": final.height,
        "canonical_pixel_sha256": pixel_sha256(final),
        "excluded_reasons": reasons,
    }
    return payload, meta, gold


def render(root, registration_path, output):
    registration = load_registration(registration_path)
    config = registration["generator_parameters"]
    field_map = {k: v["renderer_field"] for k, v in registration["fields"].items()}
    fonts = sr.Fonts(config)
    images = root / IMAGES
    images.mkdir(parents=True, exist_ok=False)
    output.mkdir(parents=True, exist_ok=False)
    documents, gold = [], []
    for index in range(registration["documents_rendered"]):
        payload, meta, fields = render_document(
            index, fonts, config, registration["seed"], field_map
        )
        doc = f"synthkie:{index:04d}"
        path = images / f"{index:04d}.jpg"
        path.write_bytes(payload)
        kept = set(fields) == set(KIE_FIELDS)
        documents.append({"document_id": doc, "kept": kept, **meta, "image_sha256": sha256(path)})
        if kept:
            gold.append(
                KieGoldDocument(
                    document_id=doc,
                    image_path=(IMAGES / path.name).as_posix(),
                    image_sha256=sha256(path),
                    fields=fields,
                )
            )
    (output / "documents.jsonl").write_text(
        "".join(json.dumps(d, ensure_ascii=False) + "\n" for d in documents), encoding="utf-8"
    )
    (output / "gold.jsonl").write_text(
        "".join(g.model_dump_json() + "\n" for g in gold), encoding="utf-8"
    )
    summary = {
        "protocol": PROTOCOL,
        "registration_sha256": sha256(registration_path),
        "rendered": len(documents),
        "kept": len(gold),
        "excluded_reasons": dict(
            Counter(r.split(":")[1] for d in documents for r in d["excluded_reasons"])
        ),
        "paper": dict(Counter(d["paper"] for d in documents if d["kept"])),
        "capture": dict(Counter(d["capture"] for d in documents if d["kept"])),
        "generator_source_sha256": sha256(Path(sr.__file__)),
        "model_or_ocr_used": False,
    }
    write_model(output / "summary.json", summary)
    _manifest(output, PROTOCOL, ("documents.jsonl", "gold.jsonl", "summary.json"))
    return summary


def load_gold(directory):
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("protocol") != PROTOCOL or any(
        sha256(directory / n) != c for n, c in manifest["files"].items()
    ):
        raise ValueError("KIE render bundle changed or incomplete")
    return [
        KieGoldDocument.model_validate_json(x)
        for x in (directory / "gold.jsonl").read_text(encoding="utf-8").splitlines()
        if x
    ]


def dedup(root, registration_path, render_dir, output):
    """Same thresholds as the reference OOD dedup; protected = ReceiptVQA + OOD v2 synthetic."""
    from vidoclens.contracts.ingestion import CorpusImage, FeatureFingerprint
    from vidoclens.data.feature_candidates import image_features
    from vidoclens.data.images import fingerprints
    from vidoclens.data.ood_seed import candidate_reasons

    load_registration(registration_path)
    ood = json.loads((root / "configs/ood/reference_ood_v2.json").read_text(encoding="utf-8"))
    inventory, features = root / ood["protected_inventory"], root / ood["protected_features"]
    if (
        sha256(inventory) != ood["protected_inventory_sha256"]
        or sha256(features) != ood["protected_features_sha256"]
    ):
        raise ValueError("protected corpus evidence changed")
    rows = [
        CorpusImage.model_validate_json(x)
        for x in inventory.read_text(encoding="utf-8").splitlines()
    ]
    extra = {
        f.source_image_id: f
        for f in (
            FeatureFingerprint.model_validate_json(x)
            for x in features.read_text(encoding="utf-8").splitlines()
        )
    }
    protected = [{**r.model_dump(), **extra[r.source_image_id].model_dump()} for r in rows]
    ood_paths = sorted(
        {
            json.loads(x)["image_path"]
            for x in (root / OOD_SYNTH_TASKS).read_text(encoding="utf-8").splitlines()
            if x
        }
    )
    for path in ood_paths:
        payload = (root / path).read_bytes()
        protected.append(
            {"document_id": "ood:" + path, **fingerprints(payload), **image_features(payload)}
        )
    gold = load_gold(render_dir)
    output.mkdir(parents=True, exist_ok=False)
    edges, closest = [], {}
    for doc in gold:
        payload = (root / doc.image_path).read_bytes()
        feature = {**fingerprints(payload), **image_features(payload)}
        best = dict.fromkeys(("full", "crop80", "rotation", "crop60", "gradient"), 129)
        for other in protected:
            reasons, distances = candidate_reasons(feature, other)
            best = {k: min(v, distances[k]) for k, v in best.items()}
            if reasons:
                edges.append(
                    {"left": doc.document_id, "right": other["document_id"], "reasons": reasons}
                )
        closest[doc.document_id] = best
    report = {
        "protocol": "synthetic_kie_dedup_v1",
        "registration_sha256": sha256(registration_path),
        "render_manifest_sha256": sha256(render_dir / "manifest.json"),
        "documents": len(gold),
        "protected_receiptvqa": len(rows),
        "protected_ood_synthetic": len(ood_paths),
        "edges": edges,
        "quarantined": sorted({e["left"] for e in edges}),
        "minimum_distances": {
            k: min(v[k] for v in closest.values())
            for k in ("full", "crop80", "rotation", "crop60", "gradient")
        },
    }
    write_model(output / "report.json", report)
    _manifest(output, "synthetic_kie_dedup_v1", ("report.json",))
    return {k: report[k] for k in ("documents", "quarantined", "minimum_distances")}


def evaluation_set(root, render_dir, dedup_dir):
    """Gold minus quarantined documents; both bundles must be intact and linked."""
    report = json.loads((dedup_dir / "report.json").read_text(encoding="utf-8"))
    manifest = json.loads((dedup_dir / "manifest.json").read_text(encoding="utf-8"))
    if manifest["files"]["report.json"] != sha256(dedup_dir / "report.json") or report[
        "render_manifest_sha256"
    ] != sha256(render_dir / "manifest.json"):
        raise ValueError("dedup report does not belong to this render")
    quarantined = set(report["quarantined"])
    return [g for g in load_gold(render_dir) if g.document_id not in quarantined]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("render", "dedup"))
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--registration", type=Path, default=REGISTRATION)
    parser.add_argument("--render", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if args.command == "render":
        print(json.dumps(render(root, root / args.registration, root / args.output), indent=2))
    else:
        print(
            json.dumps(
                dedup(root, root / args.registration, root / args.render, root / args.output),
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
