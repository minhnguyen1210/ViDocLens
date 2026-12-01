"""Test access for the preregistered final suite only (ADR-P6-004).

Questions open after a written execution grant for this exact plan; test gold opens only after
every prediction and derived decision is sealed. OOD references are read only by scoring.
"""

import datetime as dt
import json
from dataclasses import dataclass
from pathlib import Path

from vidoclens.common.pilot import sha256
from vidoclens.contracts.ingestion import CorpusImage
from vidoclens.contracts.silver import SilverSample
from vidoclens.filtering.io import write_model

ARCHIVE = Path("data/raw/receiptvqa/ReceiptVQA_annotations.zip")
INVENTORY = Path("data/manifests/receiptvqa_ingestion_v1/images.jsonl")
OOD_SET = Path("artifacts/phase5/ood_curated_v2")


@dataclass(frozen=True)
class FinalSuiteGrant:
    plan_sha256: str
    verified: bool


def authorize(run_dir: Path, plan_sha256: str, instruction: str) -> Path:
    """One grant per run directory; recorded before any test question is read."""
    run_dir.mkdir(parents=True, exist_ok=True)
    path = run_dir / "grant.json"
    if path.exists():
        raise FileExistsError("this run already has an execution grant")
    write_model(
        path,
        {
            "protocol": "final_suite_execution_grant_v1",
            "plan_sha256": plan_sha256,
            "instruction": instruction,
            "granted_utc": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
            "one_campaign": True,
        },
    )
    return path


def check_grant(run_dir: Path, plan_sha256: str) -> FinalSuiteGrant:
    grant = json.loads((run_dir / "grant.json").read_text(encoding="utf-8"))
    if (
        grant.get("protocol") != "final_suite_execution_grant_v1"
        or grant.get("plan_sha256") != plan_sha256
    ):
        raise PermissionError("no execution grant for this final-suite plan")
    return FinalSuiteGrant(plan_sha256=plan_sha256, verified=True)


def test_samples(root: Path, loaded, grant: FinalSuiteGrant) -> list[SilverSample]:
    """Label-free test questions for exactly the preregistered test images."""
    from vidoclens.data.receiptvqa import _read_final_test

    plan, access = loaded.plan, loaded.access
    if grant.plan_sha256 != loaded.plan_sha256:
        raise PermissionError("grant names another plan")
    archive, inventory = root / ARCHIVE, root / INVENTORY
    if (
        sha256(archive) != access.archive_sha256
        or sha256(inventory) != access.image_inventory_sha256
    ):
        raise ValueError("source hashes differ from frozen plan")
    assignments = {a.source_image_id: a for a in access.assignments if a.partition == "test"}
    if set(assignments) != set(plan.test_image_ids):
        raise ValueError("test membership differs from the preregistered plan")
    images = {
        r.source_image_id: r
        for r in (
            CorpusImage.model_validate_json(x)
            for x in inventory.read_text(encoding="utf-8").splitlines()
        )
    }
    samples = []
    for row in _read_final_test(archive, access.archive_sha256, grant):
        q = row.question
        entry, image = assignments.get(q.source_image_id), images[q.source_image_id]
        if entry is None or image.document_id != q.document_id or image.source_split != "test":
            raise ValueError("test question/image identity mismatch")
        samples.append(
            SilverSample(
                question=q,
                duplicate_group_id=entry.duplicate_group_id,
                image_sha256=image.raw_image_sha256,
            )
        )
    return sorted(samples, key=lambda s: s.question.qid)


def test_gold(root: Path, loaded, grant: FinalSuiteGrant, seal_path: Path):
    """Gold only after the seal exists and binds this plan; never used by inference code."""
    from vidoclens.contracts.dataset import GoldReference
    from vidoclens.data.receiptvqa import _read_final_test

    seal = json.loads(seal_path.read_text(encoding="utf-8"))
    if (
        seal.get("protocol") != "final_suite_seal_v1"
        or seal.get("plan_sha256") != loaded.plan_sha256
    ):
        raise PermissionError("test gold opens only after a complete seal for this plan")
    wanted = set(loaded.plan.test_image_ids)
    return [
        GoldReference(
            qid=r.question.qid, document_id=r.question.document_id, answers=(r.answer_raw,)
        )
        for r in _read_final_test(root / ARCHIVE, loaded.access.archive_sha256, grant)
        if r.question.source_image_id in wanted
    ]


def ood_tasks(root: Path, *, with_references=False):
    """OOD v2 curated tasks minus flagged QA. References are stripped unless scoring asks."""
    report = json.loads((root / OOD_SET / "report.json").read_text(encoding="utf-8"))
    manifest = json.loads((root / OOD_SET / "manifest.json").read_text(encoding="utf-8"))
    if any(sha256(root / OOD_SET / n) != c for n, c in manifest["files"].items()):
        raise ValueError("OOD curation bundle changed")
    excluded = set(report["excluded_qids"])
    tasks = json.loads((root / OOD_SET / "set.json").read_text(encoding="utf-8"))["tasks"]
    kept = [t for t in tasks if t["qid"] not in excluded]
    if len(kept) != report["qa_count"]:
        raise ValueError("OOD QA count differs from curation report")
    if with_references:
        labels = {label["qid"]: label for label in report["labels"]}
        return [dict(t, reference=labels[t["qid"]]) for t in kept]
    return [{k: v for k, v in t.items() if k != "reference"} for t in kept]
