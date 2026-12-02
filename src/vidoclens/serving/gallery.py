"""Precomputed web gallery on new synthetic receipts (ADR-P6-001 item 5, ADR-P6-005).

Registration ``configs/showcase/gallery_v1.json`` fixes the seed, fonts (DejaVu, free to
redistribute), questions and selection rule before any model output exists.

python -m vidoclens.serving.gallery render --output artifacts/phase6/gallery_v1   (ML venv)
python -m vidoclens.serving.gallery run --render artifacts/phase6/gallery_v1 \
    --base-url http://127.0.0.1:8080 --release R/release.json   (after the final suite)

``render`` draws the documents with the project renderer, deduplicates them against
ReceiptVQA, the reference OOD v2 synthetic slice and the Track B synthetic set, applies the
registered selection rule and copies the chosen images to ``web/gallery/images``. ``run``
asks the live API each registered question once and writes ``web/gallery/gallery.json`` with
the run date and release id. Results are shown as-is; nothing is scored or re-run to pick
nicer answers.
"""

import argparse
import json
import os
from datetime import UTC, datetime
from pathlib import Path

from vidoclens.common.pilot import sha256
from vidoclens.filtering.io import write_model

REGISTRATION = Path("configs/showcase/gallery_v1.json")
KIE_REGISTRATION = Path("configs/kie/synthetic_kie_v1.json")
WEB_IMAGES = Path("web/gallery/images")
WEB_GALLERY = Path("web/gallery/gallery.json")
KIE_IMAGES = Path("data/processed/kie_synthetic_v1/images")
PROTOCOL = "showcase_gallery_render_v1"


def load_registration(path: Path) -> dict:
    registration = json.loads(path.read_text(encoding="utf-8"))
    if (
        registration.get("protocol") != "showcase_gallery_registration_v1"
        or registration.get("registered_before_model_run") is not True
        or registration.get("test_or_ood_tuning_allowed") is not False
    ):
        raise ValueError("invalid gallery registration")
    return registration


def _protected(root: Path):
    """Same protected corpus as the Track B dedup, plus the Track B images themselves."""
    from vidoclens.contracts.ingestion import CorpusImage, FeatureFingerprint
    from vidoclens.data.feature_candidates import image_features
    from vidoclens.data.images import fingerprints
    from vidoclens.kie.synthetic import OOD_SYNTH_TASKS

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
    paths = sorted(
        {
            json.loads(x)["image_path"]
            for x in (root / OOD_SYNTH_TASKS).read_text(encoding="utf-8").splitlines()
            if x
        }
    )
    paths += sorted(p.relative_to(root).as_posix() for p in (root / KIE_IMAGES).glob("*.jpg"))
    for path in paths:
        payload = (root / path).read_bytes()
        protected.append(
            {"document_id": "protected:" + path, **fingerprints(payload), **image_features(payload)}
        )
    counts = {"receiptvqa": len(rows), "ood_synthetic_and_track_b": len(paths)}
    return protected, counts


def render(root: Path, registration_path: Path, output: Path):
    from vidoclens.contracts.kie import KIE_FIELDS
    from vidoclens.data import synth_receipts as sr
    from vidoclens.data.feature_candidates import image_features
    from vidoclens.data.images import fingerprints
    from vidoclens.data.ood_seed import candidate_reasons
    from vidoclens.kie.synthetic import render_document

    registration = load_registration(registration_path)
    kie = json.loads((root / KIE_REGISTRATION).read_text(encoding="utf-8"))
    field_map = {k: v["renderer_field"] for k, v in kie["fields"].items()}
    config = registration["generator_parameters"]
    fonts = sr.Fonts(config)
    output.mkdir(parents=True, exist_ok=False)
    (output / "images").mkdir()
    protected, counts = _protected(root)
    documents = []
    for index in range(registration["documents_rendered"]):
        payload, meta, fields = render_document(
            index, fonts, config, registration["seed"], field_map
        )
        path = output / "images" / f"{index:04d}.jpg"
        path.write_bytes(payload)
        feature = {**fingerprints(payload), **image_features(payload)}
        edges = []
        for other in protected:
            reasons, _ = candidate_reasons(feature, other)
            if reasons:
                edges.append({"right": other["document_id"], "reasons": reasons})
        documents.append(
            {
                "document_id": f"gallery:{index:04d}",
                **meta,
                "all_fields_printed": set(fields) == set(KIE_FIELDS),
                "dedup_edges": edges,
                "image_sha256": sha256(path),
            }
        )
    eligible = [d for d in documents if d["all_fields_printed"] and not d["dedup_edges"]]
    chosen = eligible[: registration["documents_shown"]]
    web = root / WEB_IMAGES
    web.mkdir(parents=True, exist_ok=True)
    for doc in chosen:
        name = doc["document_id"].split(":")[1] + ".jpg"
        target = web / name
        if target.exists() and sha256(target) != doc["image_sha256"]:
            raise FileExistsError(f"{target} holds a different image")
        target.write_bytes((output / "images" / name).read_bytes())
    (output / "documents.jsonl").write_text(
        "".join(json.dumps(d, ensure_ascii=False) + "\n" for d in documents), encoding="utf-8"
    )
    summary = {
        "protocol": PROTOCOL,
        "registration_sha256": sha256(registration_path),
        "generator_source_sha256": sha256(Path(sr.__file__)),
        "rendered": len(documents),
        "eligible": len(eligible),
        "chosen": [d["document_id"] for d in chosen],
        "protected": counts,
        "model_or_ocr_used": False,
    }
    write_model(output / "summary.json", summary)
    write_model(
        output / "manifest.json",
        {
            "protocol": PROTOCOL,
            "complete": True,
            "files": {
                n: sha256(output / n)
                for n in ("documents.jsonl", "summary.json")
                + tuple(f"images/{p.name}" for p in sorted((output / "images").iterdir()))
            },
        },
    )
    return summary


def _check_render(render_dir: Path) -> dict:
    manifest = json.loads((render_dir / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("protocol") != PROTOCOL or any(
        sha256(render_dir / n) != c for n, c in manifest["files"].items()
    ):
        raise ValueError("gallery render bundle changed or incomplete")
    return json.loads((render_dir / "summary.json").read_text(encoding="utf-8"))


def gallery_items(results, run_date, release_id):
    """``results``: (image_name, question, VqaResponse JSON) in registered order."""
    items = []
    for name, question, body in results:
        items.append(
            {
                "image": f"gallery/images/{name}",
                "question": question,
                "status": body["status"],
                "answer": body.get("answer"),
                "reason": body["reason"],
                "evidence": body.get("evidence", []),
                "source": body.get("source"),
                "run_date": run_date,
                "release": release_id,
            }
        )
    return items


def run(root, registration_path, render_dir, send, release_id, *, clock=None):
    """Ask every registered question once per chosen image; any non-200 aborts the run."""
    from vidoclens.kie.questions import QUESTIONS

    registration = load_registration(registration_path)
    summary = _check_render(render_dir)
    if summary["registration_sha256"] != sha256(registration_path):
        raise ValueError("render belongs to another registration")
    results = []
    for document_id in summary["chosen"]:
        name = document_id.split(":")[1] + ".jpg"
        image = root / WEB_IMAGES / name
        if sha256(image) != sha256(render_dir / "images" / name):
            raise ValueError(f"web image {name} differs from the render")
        for field in registration["questions"]:
            status, body = send(image, QUESTIONS[field])
            if status != 200:
                raise RuntimeError(f"API returned {status} for {name}; gallery not written")
            results.append((name, QUESTIONS[field], body))
    now = (clock or (lambda: datetime.now(UTC)))()
    return {
        "protocol": "vidoclens_web_gallery_v1",
        "note": (
            "Kết quả lưu sẵn trên hóa đơn tổng hợp mới; không phải inference trực tiếp, "
            "không dùng để chấm hay chọn cấu hình."
        ),
        "registration_sha256": sha256(registration_path),
        "items": gallery_items(results, now.date().isoformat(), release_id),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("command", choices=("render", "run"))
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--registration", type=Path, default=REGISTRATION)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--render", type=Path)
    parser.add_argument("--base-url")
    parser.add_argument("--release", type=Path)
    parser.add_argument("--access-code-env", default="VIDOCLENS_ACCESS_CODE")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if args.command == "render":
        summary = render(root, root / args.registration, root / args.output)
        print(json.dumps(summary, indent=2))
        return
    import httpx

    release = json.loads((root / args.release).read_text(encoding="utf-8"))
    code = os.environ.get(args.access_code_env)
    client = httpx.Client(base_url=args.base_url, timeout=300)

    def send(image, question):
        response = client.post(
            "/v1/vqa",
            data={"question": question, "mode": "cascade"},
            files={"image": (image.name, image.read_bytes(), "image/jpeg")},
            headers={"X-Access-Code": code} if code else {},
        )
        return response.status_code, response.json()

    gallery = run(root, root / args.registration, root / args.render, send, release["release_id"])
    evidence = root / args.render / f"gallery_run_{release['release_id']}.json"
    write_model(evidence, gallery)  # exclusive: one run per release is kept as evidence
    (root / WEB_GALLERY).write_bytes(evidence.read_bytes())  # the published copy is replaced
    print(json.dumps({"items": len(gallery["items"]), "release": release["release_id"]}))


if __name__ == "__main__":
    main()
