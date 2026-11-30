"""Reference OOD set (ADR-P5-006): build, dedup, human spot-check packet and curation.

Commands write new directories with a manifest published last. No model, OCR, teacher or
ReceiptVQA gold is read. `dedup` needs NumPy (data extra / OCR venv); the rest is core.
"""

import argparse
import hashlib
import json
import math
import random
import re
import shutil
from collections import Counter
from pathlib import Path

from vidoclens.common.pilot import sha256
from vidoclens.contracts.models import Box
from vidoclens.contracts.ood_reference import (
    ORIGIN,
    OODReferenceSet,
    OODReferenceTask,
    OODSpotCheckSubmission,
)
from vidoclens.contracts.ood_review import OODHumanLabel
from vidoclens.data import synth_receipts
from vidoclens.data.images import canonical_image, pixel_sha256
from vidoclens.filtering.io import digest, read_model, revalidate, write_model, write_text_exclusive

ROOT = Path(__file__).resolve().parents[3]
SYNTH_IMAGES = Path("data/processed/ood_reference_v1/synthetic/images")
PUBLIC = Path("data/processed/ood_reference_v1/public")


# --- artifact helpers ---------------------------------------------------------------------
def publish(directory, protocol, names):
    write_model(
        directory / "manifest.json",
        {
            "protocol": protocol,
            "complete": True,
            "files": {n: sha256(directory / n) for n in names},
        },
    )


def check(directory, protocol):
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("protocol") != protocol or manifest.get("complete") is not True:
        raise ValueError(f"invalid {protocol} manifest")
    for name, checksum in manifest["files"].items():
        if sha256(directory / name) != checksum:
            raise ValueError(f"{protocol}: checksum mismatch for {name}")
    return manifest


def write_jsonl(path, rows):
    write_text_exclusive(
        path, "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows)
    )


def read_tasks(path):
    return [
        OODReferenceTask.model_validate_json(line)
        for line in path.read_text(encoding="utf-8").splitlines()
    ]


def registration_hash(path):
    synth_receipts.load_registration(path)
    return sha256(path)


def box(x0, y0, x1, y1, width, height):
    values = (
        max(0.0, x0 / width),
        max(0.0, y0 / height),
        min(1.0, x1 / width),
        min(1.0, y1 / height),
    )
    return Box(x0=values[0], y0=values[1], x1=values[2], y1=values[3])


def task(
    doc,
    k,
    *,
    slice_,
    source,
    image_path,
    payload,
    domain,
    axes,
    rights,
    question,
    qtype,
    template,
    answers,
    boxes,
):
    canonical, _ = canonical_image(payload)
    qid = f"{doc}:question:{k}"
    return OODReferenceTask(
        qid=qid,
        document_id=doc,
        slice=slice_,
        source=source,
        image_path=image_path,
        image_sha256=hashlib.sha256(payload).hexdigest(),
        canonical_pixel_sha256=pixel_sha256(canonical),
        source_domain=domain,
        shift_axes=tuple(axes),
        rights_evidence_sha256=rights,
        question=question,
        question_type=qtype,
        template_id=template,
        reference=OODHumanLabel(
            qid=qid,
            answerable=bool(answers),
            full_answers=tuple(answers),
            evidence_boxes=tuple(boxes),
        ),
        reference_origin=ORIGIN[slice_],
    )


# --- slice A: synthetic Vietnamese receipts -----------------------------------------------
def synthetic(root, registration_path, output):
    registration = synth_receipts.load_registration(registration_path)
    config = registration["slices"]["synthetic_vi_receipt"]
    fonts = synth_receipts.Fonts(config)
    images = root / SYNTH_IMAGES
    images.mkdir(parents=True, exist_ok=False)
    output.mkdir(parents=True, exist_ok=False)
    rights = {
        "source": synth_receipts.GENERATOR,
        "kind": "project_generated_synthetic",
        "registration_sha256": sha256(registration_path),
        "content": "fictitious merchants, streets, people and goods; phone digits partly masked",
        "fonts": config["fonts"],
        "font_license_note": config["font_license_note"],
        "local_research": True,
        "external_or_release": False,
    }
    write_model(output / "rights.json", rights)
    rights_sha = sha256(output / "rights.json")
    documents, tasks = [], []
    for index in range(config["documents"]):
        payload, meta, questions = synth_receipts.generate_document(
            index, fonts, config, registration["seed"]
        )
        doc = f"synthvi:{index:04d}"
        path = images / f"{index:04d}.jpg"
        path.write_bytes(payload)
        axes = [
            "synthetic_render",
            f"layout:{meta['template']}",
            f"capture:{meta['capture']}",
            f"paper:{meta['paper']}",
            f"font:{meta['font_family']}",
            f"category:{meta['category']}",
        ]
        for q in questions:
            boxes = [Box(**b) for b in q["boxes"]]
            tasks.append(
                task(
                    doc,
                    q["index"],
                    slice_="synthetic_vi_receipt",
                    source=synth_receipts.GENERATOR,
                    image_path=(SYNTH_IMAGES / path.name).as_posix(),
                    payload=payload,
                    domain=f"synthetic_{meta['category']}",
                    axes=axes,
                    rights=rights_sha,
                    question=q["question"],
                    qtype=q["question_type"],
                    template=q["template_id"],
                    answers=q["answers"],
                    boxes=boxes,
                )
            )
        documents.append(
            {"document_id": doc, **meta, "image_sha256": sha256(path), "questions": len(questions)}
        )
    write_jsonl(output / "documents.jsonl", documents)
    write_jsonl(output / "tasks.jsonl", [t.model_dump(mode="json") for t in tasks])
    summary = {
        "protocol": "reference_ood_slice_v1",
        "slice": "synthetic_vi_receipt",
        "registration_sha256": sha256(registration_path),
        "documents": len(documents),
        "qa": len(tasks),
        "answerable": sum(t.reference.answerable for t in tasks),
        "question_types": dict(Counter(t.question_type for t in tasks)),
        "capture": dict(Counter(d["capture"] for d in documents)),
        "paper": dict(Counter(d["paper"] for d in documents)),
        "legibility_dropped": sum(len(d["legibility_dropped"]) for d in documents),
        "generator_source_sha256": sha256(Path(synth_receipts.__file__)),
        "model_or_ocr_used": False,
    }
    write_model(output / "summary.json", summary)
    publish(
        output,
        "reference_ood_slice_v1",
        ("rights.json", "documents.jsonl", "tasks.jsonl", "summary.json"),
    )
    return summary


# --- slice B: public real receipts, Vietnamese questions over dataset annotations ---------
CORD_SINGLE = {
    "total.total_price": ("Quantity", "Tổng số tiền phải thanh toán là bao nhiêu?"),
    "sub_total.subtotal_price": ("Quantity", "Số tiền tạm tính trước thuế và phí là bao nhiêu?"),
    "sub_total.tax_price": ("Quantity", "Tiền thuế trên hóa đơn là bao nhiêu?"),
    "sub_total.service_price": ("Quantity", "Phí dịch vụ trên hóa đơn là bao nhiêu?"),
    "sub_total.discount_price": ("Quantity", "Số tiền được giảm giá là bao nhiêu?"),
    "total.cashprice": ("Quantity", "Khách hàng đã đưa bao nhiêu tiền mặt?"),
    "total.changeprice": ("Quantity", "Tiền thối lại cho khách là bao nhiêu?"),
    "total.creditcardprice": ("Quantity", "Số tiền thanh toán bằng thẻ là bao nhiêu?"),
    "total.menuqty_cnt": ("Quantity", "Tổng số lượng món trên hóa đơn là bao nhiêu?"),
}
CORD_ITEM = {
    "menu.price": ("Quantity", "Khách phải trả bao nhiêu tiền cho món {item}?"),
    "menu.unitprice": ("Quantity", "Đơn giá của món {item} là bao nhiêu?"),
    "menu.cnt": ("Quantity", "Khách đã gọi bao nhiêu phần {item}?"),
}
SROIE = {
    "company": ("Object", "Tên công ty bán hàng in trên hóa đơn là gì?"),
    "date": ("Time", "Hóa đơn được lập vào ngày nào?"),
    "total": ("Quantity", "Tổng số tiền phải thanh toán là bao nhiêu?"),
}


# ADR-P5-007 public_reference_rules_v2, registered after the v1 spot-check rejected slice B:
# CORD money/count values must be one annotated word (joining words inserts spaces that the
# receipt may not print, e.g. 'Rp 35.000'), counts must be digits only (no 'x1' / '1 x'); SROIE
# transcriptions are upper-cased, so values containing letters (company, 'Apr' dates) are
# dropped instead of re-typed.
COUNT_CATEGORIES = {"menu.cnt", "total.menuqty_cnt"}
LETTER = re.compile(r"[^\W\d_]")


def _v2_cord_ok(category, words):
    if category == "menu.nm":
        return True
    text = words[0]["text"].strip() if len(words) == 1 else ""
    return bool(text) and (category not in COUNT_CATEGORIES or text.isdigit())


def _quad_box(words):
    xs = [w["quad"][k] for w in words for k in ("x1", "x2", "x3", "x4")]
    ys = [w["quad"][k] for w in words for k in ("y1", "y2", "y3", "y4")]
    return min(xs), min(ys), max(xs), max(ys)


def cord_candidates(row, rules="v1"):
    gt = json.loads(row["ground_truth"])
    size = gt["meta"]["image_size"]
    lines = []
    for entry in gt["valid_line"]:
        # value words only: CORD marks printed labels ("Total", "Kembali") with is_key=1
        words = [w for w in entry["words"] if w["text"].strip() and not w.get("is_key")]
        if words and (rules == "v1" or _v2_cord_ok(entry["category"], words)):
            lines.append(
                (
                    entry["category"],
                    entry["group_id"],
                    " ".join(w["text"] for w in words),
                    _quad_box(words),
                )
            )
    by_cat = Counter(c for c, *_ in lines)
    out = []
    for category, (qtype, question) in CORD_SINGLE.items():
        if by_cat[category] == 1:
            _, _, text, b = next(x for x in lines if x[0] == category)
            out.append((category, qtype, question, [text], [b]))
    names = Counter(t for c, _, t, _ in lines if c == "menu.nm")
    groups = {}
    for c, g, t, b in lines:
        groups.setdefault(g, []).append((c, t, b))
    menu = []
    for g, entries in groups.items():
        cats = Counter(c for c, _, _ in entries)
        if cats["menu.nm"] != 1:
            continue
        name, name_box = next((t, b) for c, t, b in entries if c == "menu.nm")
        if names[name] != 1:
            continue
        menu.append((name_box[1], name, name_box, entries, cats))
        for category, (qtype, question) in CORD_ITEM.items():
            if cats[category] == 1:
                text, b = next((t, b) for c, t, b in entries if c == category)
                out.append((f"{category}:{g}", qtype, question.format(item=name), [text], [b]))
    prices = Counter(t for c, _, t, _ in lines if c == "menu.price")
    for _, name, name_box, entries, cats in menu:
        if cats["menu.price"] == 1:
            price = next(t for c, t, _ in entries if c == "menu.price")
            if prices[price] == 1 and len(menu) > 1:
                out.append(
                    (
                        "item_by_price",
                        "Object",
                        f"Món nào trên hóa đơn có giá {price}?",
                        [name],
                        [name_box],
                    )
                )
    if len(menu) > 1 and len(names) == by_cat["menu.nm"]:
        first = min(menu)
        out.append(
            (
                "first_item",
                "Object",
                "Món đầu tiên được liệt kê trên hóa đơn là gì?",
                [first[1]],
                [first[2]],
            )
        )
    return out, (size["width"], size["height"])


def sroie_candidates(row, rules="v1"):
    lines = list(zip(row["words"], row["bboxes"], strict=True))
    out = []

    def allowed(value):
        return rules == "v1" or not LETTER.search(value)

    company = (row["entities"].get("company") or "").strip()
    match = [b for t, b in lines if t.strip() == company]
    if company and match and allowed(company):
        out.append(("company", *SROIE["company"], [company], match))
    date = (row["entities"].get("date") or "").strip()
    match = [b for t, b in lines if date and date in t.split()]
    if date and match and allowed(date):
        out.append(("date", *SROIE["date"], [date], match))
    total = (row["entities"].get("total") or "").strip()
    match = [b for t, b in lines if total and (t.strip() == total or total in t.split())]
    if total and match and allowed(total):
        out.append(("total", *SROIE["total"], [total], match))
    return out, (row["image_size"]["width"], row["image_size"]["height"])


def public(root, registration_path, output):
    registration = synth_receipts.load_registration(registration_path)
    config = registration["slices"]["public_real_cross_lingual"]
    seed = registration["seed"]
    rules = config.get("reference_rules", "v1")
    if rules not in {"v1", "v2"}:
        raise ValueError("unknown public reference rules")
    output.mkdir(parents=True, exist_ok=False)
    tasks, documents, names = [], [], []
    for source, spec in config["sources"].items():
        extracted = root / PUBLIC / source
        manifest = check(extracted, "public_ood_extract_v1")
        if manifest["parquet_sha256"] != spec["sha256"] or manifest["revision"] != spec["revision"]:
            raise ValueError(f"{source}: extraction differs from registration")
        rights = {
            "source": source,
            **spec,
            "modifications": "Vietnamese questions generated from the "
            "dataset's own annotations; image bytes unchanged",
            "local_research": True,
            "external_or_release": False,
        }
        write_model(output / f"rights_{source}.json", rights)
        names.append(f"rights_{source}.json")
        rights_sha = sha256(output / f"rights_{source}.json")
        rows = [
            json.loads(line)
            for line in (extracted / "annotations.jsonl").read_text(encoding="utf-8").splitlines()
        ]
        eligible = []
        for row in rows:
            candidates, size = (cord_candidates if source == "cord_v2" else sroie_candidates)(
                row, rules
            )
            if len(candidates) >= 2:
                eligible.append((digest([seed, source, row["row"]]), row, candidates, size))
        eligible.sort(key=lambda x: x[0])
        for _, row, candidates, (width, height) in eligible[: config["documents"][source]]:
            payload = (extracted / row["image"]).read_bytes()
            doc = f"{'cord' if source == 'cord_v2' else 'sroie'}:{row['row']:04d}"
            rng = random.Random(digest([seed, doc]))
            rng.shuffle(candidates)
            chosen, kinds = [], set()
            for kind, qtype, question, answers, boxes in candidates:
                family = kind.split(":")[0]
                if family in kinds:
                    continue
                kinds.add(family)
                chosen.append((kind, qtype, question, answers, boxes))
                if len(chosen) == config["questions_per_document"][source]:
                    break
            axes = [
                "real_capture",
                f"source:{source}",
                f"language:{spec['language']}",
                "non_vietnamese_text",
            ]
            image_path = (PUBLIC / source / row["image"]).as_posix()
            for k, (kind, qtype, question, answers, raw_boxes) in enumerate(chosen):
                boxes = [box(*b, width, height) for b in raw_boxes]
                tasks.append(
                    task(
                        doc,
                        k,
                        slice_="public_real_cross_lingual",
                        source=source,
                        image_path=image_path,
                        payload=payload,
                        domain=f"public_{source}",
                        axes=axes,
                        rights=rights_sha,
                        question=question,
                        qtype=qtype,
                        template=f"{source}:{kind.split(':')[0]}",
                        answers=answers,
                        boxes=boxes,
                    )
                )
            documents.append(
                {
                    "document_id": doc,
                    "source": source,
                    "row": row["row"],
                    "image": image_path,
                    "questions": len(chosen),
                }
            )
    write_jsonl(output / "documents.jsonl", documents)
    write_jsonl(output / "tasks.jsonl", [t.model_dump(mode="json") for t in tasks])
    summary = {
        "protocol": "reference_ood_slice_v1",
        "slice": "public_real_cross_lingual",
        "registration_sha256": sha256(registration_path),
        "reference_rules": rules,
        "documents": dict(Counter(d["source"] for d in documents)),
        "qa": len(tasks),
        "question_types": dict(Counter(t.question_type for t in tasks)),
        "templates": dict(Counter(t.template_id for t in tasks)),
        "converter_source_sha256": sha256(Path(__file__)),
        "model_or_ocr_used": False,
    }
    write_model(output / "summary.json", summary)
    publish(
        output, "reference_ood_slice_v1", (*names, "documents.jsonl", "tasks.jsonl", "summary.json")
    )
    return summary


# --- dedup against the protected ReceiptVQA corpus ----------------------------------------
def dedup(root, registration_path, slices, output):
    from vidoclens.contracts.ingestion import CorpusImage, FeatureFingerprint
    from vidoclens.data.feature_candidates import image_features
    from vidoclens.data.images import fingerprints
    from vidoclens.data.ood_seed import candidate_reasons

    registration = synth_receipts.load_registration(registration_path)
    inventory, features = (
        root / registration["protected_inventory"],
        root / registration["protected_features"],
    )
    if (
        sha256(inventory) != registration["protected_inventory_sha256"]
        or sha256(features) != registration["protected_features_sha256"]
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
    corpus = [{**r.model_dump(), **extra[r.source_image_id].model_dump()} for r in rows]
    output.mkdir(parents=True, exist_ok=False)
    documents = {}
    for directory in slices:
        check(directory, "reference_ood_slice_v1")
        for t in read_tasks(directory / "tasks.jsonl"):
            documents.setdefault(t.document_id, t.image_path)
    edges, closest = [], {}
    for doc, path in sorted(documents.items()):
        payload = (root / path).read_bytes()
        feature = {**fingerprints(payload), **image_features(payload)}
        best = dict.fromkeys(("full", "crop80", "rotation", "crop60", "gradient"), 129)
        for other in corpus:
            reasons, distances = candidate_reasons(feature, other)
            best = {k: min(v, distances[k]) for k, v in best.items()}
            if reasons:
                edges.append(
                    {
                        "left": doc,
                        "right": other["document_id"],
                        "reasons": reasons,
                        "distances": distances,
                        "status": "quarantine",
                    }
                )
        closest[doc] = best
    report = {
        "protocol": "reference_ood_dedup_v1",
        "registration_sha256": sha256(registration_path),
        "protected_inventory_sha256": sha256(inventory),
        "protected_features_sha256": sha256(features),
        "documents": len(documents),
        "protected_images": len(corpus),
        "edges": edges,
        "quarantined": sorted({e["left"] for e in edges}),
        "minimum_distances": {
            k: min(v[k] for v in closest.values())
            for k in ("full", "crop80", "rotation", "crop60", "gradient")
        },
        "semantic_duplicate_decision": False,
    }
    write_model(output / "report.json", report)
    publish(output, "reference_ood_dedup_v1", ("report.json",))
    return {
        k: report[k] for k in ("documents", "protected_images", "quarantined", "minimum_distances")
    }


# --- set, spot-check packet and curation --------------------------------------------------
def build(root, registration_path, slices, dedup_dir, output):
    registration = synth_receipts.load_registration(registration_path)
    check(dedup_dir, "reference_ood_dedup_v1")
    report = json.loads((dedup_dir / "report.json").read_text(encoding="utf-8"))
    if report["registration_sha256"] != sha256(registration_path):
        raise ValueError("dedup belongs to another registration")
    quarantined = set(report["quarantined"])
    tasks = []
    for directory in slices:
        check(directory, "reference_ood_slice_v1")
        tasks += [
            t for t in read_tasks(directory / "tasks.jsonl") if t.document_id not in quarantined
        ]
    for t in tasks:
        if sha256(root / t.image_path) != t.image_sha256:
            raise ValueError(f"OOD image changed: {t.image_path}")
    output.mkdir(parents=True, exist_ok=False)
    reference = OODReferenceSet(
        fixture_only=False,
        registration_sha256=sha256(registration_path),
        protected_inventory_sha256=registration["protected_inventory_sha256"],
        dedup_evidence_sha256=sha256(dedup_dir / "report.json"),
        local_research_rights_attested=True,
        seed=registration["seed"],
        spot_check_fraction=registration["spot_check_fraction"],
        max_spot_check_error_rate=registration["max_spot_check_error_rate"],
        tasks=tuple(sorted(tasks, key=lambda t: t.qid)),
    )
    write_model(output / "set.json", reference)
    summary = {
        "protocol": "reference_ood_set_summary_v1",
        "set_sha256": digest(reference),
        "quarantined_documents": sorted(quarantined),
        "slices": {
            s: {
                "documents": len({t.document_id for t in tasks if t.slice == s}),
                "qa": sum(t.slice == s for t in tasks),
                "answerable": sum(t.slice == s and t.reference.answerable for t in tasks),
                "question_types": dict(Counter(t.question_type for t in tasks if t.slice == s)),
            }
            for s in sorted({t.slice for t in tasks})
        },
        "rights_attestation": "owner approved plan and downloads in chat 30/11/2026 (ADR-P5-006)",
    }
    write_model(output / "summary.json", summary)
    publish(output, "reference_ood_set_v1", ("set.json", "summary.json"))
    return summary


def spot_selection(reference):
    reference = revalidate(reference)
    chosen = []
    for s in sorted({t.slice for t in reference.tasks}):
        ranked = sorted(
            (t for t in reference.tasks if t.slice == s),
            key=lambda t: (digest([reference.seed, t.qid]), t.qid),
        )
        chosen += ranked[: math.ceil(len(ranked) * reference.spot_check_fraction)]
    return sorted(chosen, key=lambda t: (digest([reference.seed, "order", t.qid]), t.qid))


def spot_packet(reference):
    return {
        "protocol": "reference_spot_packet_v1",
        "set_sha256": digest(reference),
        "fixture_only": reference.fixture_only,
        "tasks": [
            {
                "qid": t.qid,
                "slice": t.slice,
                "image_sha256": t.image_sha256,
                "question": t.question,
                "answerable": t.reference.answerable,
                "answers": list(t.reference.full_answers),
                "boxes": [b.model_dump(mode="json") for b in t.reference.evidence_boxes],
            }
            for t in spot_selection(reference)
        ],
    }


def write_packet(root, set_dir, output):
    check(set_dir, "reference_ood_set_v1")
    reference = read_model(set_dir / "set.json", OODReferenceSet)
    packet = spot_packet(reference)
    output.mkdir(parents=True, exist_ok=False)
    (output / "images").mkdir()
    paths = {t.image_sha256: t.image_path for t in reference.tasks}
    records = []
    for item in packet["tasks"]:
        source = root / paths[item["image_sha256"]]
        name = f"images/{item['image_sha256'][:20]}{source.suffix}"
        if not (output / name).exists():
            shutil.copyfile(source, output / name)
        records.append({**item, "image": name})
    write_model(output / "packet.json", packet)
    data = json.dumps(
        {
            "packet_sha256": digest(packet),
            "fixture_only": packet["fixture_only"],
            "records": records,
        },
        ensure_ascii=False,
    ).replace("<", "\\u003c")
    page = Path(__file__).with_name("ood_spot_template.html").read_text(encoding="utf-8")
    write_text_exclusive(output / "review.html", page.replace("__DATA__", data))
    publish(output, "reference_spot_packet_v1", ("packet.json", "review.html"))
    return {
        "packet_sha256": digest(packet),
        "tasks": len(records),
        "by_slice": dict(Counter(r["slice"] for r in records)),
    }


def wilson_upper(errors, n, z=1.959964):
    if n == 0:
        return 1.0
    p = errors / n
    centre = p + z * z / (2 * n)
    spread = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre + spread) / (1 + z * z / n)


def curate(reference, submission):
    reference, submission = revalidate(reference), revalidate(submission)
    packet = spot_packet(reference)
    expected = {t["qid"]: t["slice"] for t in packet["tasks"]}
    if (
        submission.packet_sha256 != digest(packet)
        or submission.fixture_only != reference.fixture_only
        or {v.qid for v in submission.verdicts} != set(expected)
    ):
        raise ValueError("spot-check submission does not cover the exact packet")
    verdicts = {v.qid: v for v in submission.verdicts}
    slices, excluded = {}, set()
    for s in sorted({t.slice for t in reference.tasks}):
        checked = [q for q, sl in expected.items() if sl == s]
        flagged = [q for q in checked if verdicts[q].verdict != "correct"]
        excluded |= set(flagged)
        rate = len(flagged) / len(checked)
        slices[s] = {
            "qa": sum(t.slice == s for t in reference.tasks),
            "documents": len({t.document_id for t in reference.tasks if t.slice == s}),
            "checked": len(checked),
            "correct": len(checked) - len(flagged),
            "incorrect": sum(verdicts[q].verdict == "incorrect" for q in checked),
            "uncertain": sum(verdicts[q].verdict == "uncertain" for q in checked),
            "error_rate": rate,
            "error_rate_wilson_upper95": wilson_upper(len(flagged), len(checked)),
            "accepted": rate <= reference.max_spot_check_error_rate,
        }
    labels = [t.reference.model_dump(mode="json") for t in reference.tasks if t.qid not in excluded]
    ai = submission.reviewer_type == "ai"
    spot_check_met = all(v["accepted"] for v in slices.values())
    return {
        "protocol": "reference_ood_curation_v1",
        "set_sha256": digest(reference),
        "packet_sha256": digest(packet),
        "submission_sha256": digest(submission),
        "fixture_only": reference.fixture_only,
        "reviewer_type": submission.reviewer_type,
        "review_mode": (
            "ai_spot_check_blind_reading_before_reference_reveal"
            if ai
            else "human_spot_check_own_reading_before_reference_reveal"
        ),
        "ai_protocol_sha256": submission.ai_protocol_sha256,
        "blind_readings_sha256": submission.blind_readings_sha256,
        "slices": slices,
        "excluded_qids": sorted(excluded),
        "labels": labels,
        "qa_count": len(labels),
        "document_count": len({t.document_id for t in reference.tasks if t.qid not in excluded}),
        "spot_check_requirement_met": spot_check_met,
        "human_review_requirement_met": spot_check_met and not ai,
        "final_test_execution_enabled": False,
        "g5_certified": False,
        "limitations": [
            "synthetic slice measures layout/capture/content shift of rendered receipts, "
            "not the real-world receipt distribution",
            "public slice is real but non-Vietnamese text and may be in VLM pretraining data",
            "references are programmatic or dataset annotations; "
            + (
                "an AI assistant (ADR-P5-007), not a human, verified a 20% sample"
                if ai
                else "a human verified a 20% sample"
            )
            + ", not every QA",
            "the reviewer saw the reference after recording an own reading; not blind "
            "annotation or inter-annotator agreement",
        ],
    }


def write_curation(set_dir, packet_dir, submission_path, output, blind_readings=None):
    check(set_dir, "reference_ood_set_v1")
    check(packet_dir, "reference_spot_packet_v1")
    reference = read_model(set_dir / "set.json", OODReferenceSet)
    submission = read_model(submission_path, OODSpotCheckSubmission)
    if submission.reviewer_type == "ai" and (
        blind_readings is None or sha256(blind_readings) != submission.blind_readings_sha256
    ):
        raise ValueError("AI spot-check needs its frozen blind readings (ADR-P5-007)")
    report = curate(reference, submission)
    if report["packet_sha256"] != digest(
        json.loads((packet_dir / "packet.json").read_text(encoding="utf-8"))
    ):
        raise ValueError("packet differs from the set")
    output.mkdir(parents=True, exist_ok=False)
    write_model(output / "set.json", reference)
    write_model(output / "submission.json", submission)
    write_model(output / "report.json", report)
    publish(output, "reference_ood_curation_v1", ("set.json", "submission.json", "report.json"))
    return {
        k: report[k]
        for k in (
            "slices",
            "qa_count",
            "reviewer_type",
            "spot_check_requirement_met",
            "human_review_requirement_met",
        )
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("synthetic", "public", "dedup", "build"):
        child = sub.add_parser(name)
        child.add_argument("--registration", type=Path, required=True)
        child.add_argument("--output", type=Path, required=True)
        if name in {"dedup", "build"}:
            child.add_argument("--slice", type=Path, action="append", required=True)
        if name == "build":
            child.add_argument("--dedup", type=Path, required=True)
    packet = sub.add_parser("spot-packet")
    packet.add_argument("--set", type=Path, required=True)
    packet.add_argument("--output", type=Path, required=True)
    curation = sub.add_parser("curate")
    curation.add_argument("--set", type=Path, required=True)
    curation.add_argument("--packet", type=Path, required=True)
    curation.add_argument("--submission", type=Path, required=True)
    curation.add_argument("--output", type=Path, required=True)
    curation.add_argument("--blind-readings", type=Path)
    args = parser.parse_args(argv)
    if args.command == "synthetic":
        result = synthetic(ROOT, args.registration, args.output)
    elif args.command == "public":
        result = public(ROOT, args.registration, args.output)
    elif args.command == "dedup":
        result = dedup(ROOT, args.registration, args.slice, args.output)
    elif args.command == "build":
        result = build(ROOT, args.registration, args.slice, args.dedup, args.output)
    elif args.command == "spot-packet":
        result = write_packet(ROOT, args.set, args.output)
    else:
        result = write_curation(
            args.set, args.packet, args.submission, args.output, args.blind_readings
        )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
