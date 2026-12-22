"""Release manifest, metadata backup and restore drill (SOT §20.3/§21.3, ADR-P6-005).

``release`` writes ``release.json``: git commit, image id, the serving identity and SHA-256 of
every small file that defines an online answer (freeze manifests, snapshot manifest, student
checkpoint manifest, OCR preprocessing, locks, container config). Weights are not copied; they
are re-fetched by pinned revision and checked against the snapshot manifests named here.
``verify`` re-hashes a release against the working tree (fails closed on any difference).
``backup`` packs the metadata SOT §21.3 requires (SOT/ADR, configs, freezes, G5 plan, split
manifests, ledger via SQLite online backup, experiment manifests, release.json) into one
tar.gz with an inner checksum manifest; ``.env`` and raw data are never included.
``restore-check`` extracts a backup into a scratch directory and verifies every checksum,
and optionally compares it with the live tree. Nothing here reads test gold or OOD references.

python -m vidoclens.serving.release release --output R/release.json [--image-id ID]
python -m vidoclens.serving.release verify --release R/release.json
python -m vidoclens.serving.release backup --release R/release.json --output DIR
python -m vidoclens.serving.release restore-check --archive DIR/<file>.tar.gz [--compare]
"""

import argparse
import hashlib
import io
import json
import sqlite3
import subprocess
import tarfile
import tempfile
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from vidoclens.common.pilot import sha256

RELEASE_FILES = (
    "artifacts/phase5/verifier_freeze_v2/manifest.json",
    "artifacts/phase5/routing_freeze_v1/manifest.json",
    "artifacts/phase5/fallback_freeze_v1/manifest.json",
    "artifacts/phase5/fallback_pilot_v1/snapshots/Qwen3-VL-8B-Instruct.json",
    "artifacts/phase5/g5_v1/final_suite_plan.json",
    "configs/serving/default.yaml",
    "configs/ocr/paddleocr.yaml",
    "infra/requirements/phase0-ml-linux-py311.lock",
    "infra/requirements/phase0-ocr-linux-py311.lock",
    "infra/docker/gpu.Dockerfile",
    "infra/docker/compose.gpu.yml",
    "infra/docker/Caddyfile",
)
BACKUP_TREES = (
    "configs",
    "artifacts/phase5/verifier_freeze_v2",
    "artifacts/phase5/routing_freeze_v1",
    "artifacts/phase5/fallback_freeze_v1",
    "artifacts/phase5/g5_v1",
    "data/splits/receiptvqa_containment_v1",
    "infra",
)
BACKUP_FILES = ("SOURCE_OF_TRUTH.md", "docs/DECISIONS.md", "docs/STATUS.md", "CHANGELOG.md")
LEDGERS = ("cache/teacher/phase2.sqlite",)
NEVER = (".env", ".git", "__pycache__")


def _git(root, *args):
    out = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True)
    # Only trailing newlines: porcelain lines start with a status column that may be a space.
    return out.stdout.rstrip("\n")


def dirty_paths(porcelain: str) -> list[str]:
    """Paths from ``git status --porcelain`` v1 output (two status columns, a space, the path)."""
    return [line[3:] for line in porcelain.splitlines() if line.strip()]


def canonical_sha256(value) -> str:
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_release(root: Path, *, identity: dict, extra_files=(), image_id=None, git=None):
    """``identity``: ServingIdentity as JSON; ``extra_files``: e.g. the student checkpoint.json."""
    files = sorted({*RELEASE_FILES, *extra_files})
    missing = [f for f in files if not (root / f).is_file()]
    if missing:
        raise FileNotFoundError(f"release inputs missing: {missing}")
    git = git or {
        "commit": _git(root, "rev-parse", "HEAD"),
        "dirty_paths": dirty_paths(_git(root, "status", "--porcelain")),
    }
    components = {
        "git": git,
        "image_id": image_id,
        "serving_identity": identity,
        "files": {f: sha256(root / f) for f in files},
    }
    return {
        "protocol": "vidoclens_release_v1",
        "release_id": canonical_sha256(components)[:16],
        "created_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        **components,
        "weights": "not bundled; fetched by pinned revision and checked by the snapshot manifests",
    }


def verify_release(root: Path, release: dict) -> list[str]:
    """Return every file whose bytes differ from the release; empty means identical."""
    components = {k: release[k] for k in ("git", "image_id", "serving_identity", "files")}
    problems = []
    if canonical_sha256(components)[:16] != release["release_id"]:
        problems.append("release_id")
    for path, digest in release["files"].items():
        if not (root / path).is_file() or sha256(root / path) != digest:
            problems.append(path)
    return problems


def _members(root: Path):
    paths = [root / f for f in BACKUP_FILES if (root / f).is_file()]
    for tree in BACKUP_TREES:
        if (root / tree).is_dir():
            paths += [p for p in (root / tree).rglob("*") if p.is_file()]
    paths += [p for p in (root / "artifacts").rglob("manifest.json") if p.is_file()]
    out = {}
    for p in paths:
        rel = p.relative_to(root).as_posix()
        if not any(part in NEVER for part in PurePosixPath(rel).parts):
            out[rel] = p
    return dict(sorted(out.items()))


def _sqlite_snapshot(path: Path) -> bytes:
    """Consistent copy of a live SQLite database through the online backup API."""
    with tempfile.TemporaryDirectory() as scratch:
        target = Path(scratch) / "copy.sqlite"
        source = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
        destination = sqlite3.connect(target)
        try:
            source.backup(destination)
        finally:
            destination.close()
            source.close()
        return target.read_bytes()


def backup(root: Path, release_path: Path, output_dir: Path) -> Path:
    release = json.loads(release_path.read_text(encoding="utf-8"))
    output_dir.mkdir(parents=True, exist_ok=True)
    archive = output_dir / f"vidoclens-backup-{release['release_id']}.tar.gz"
    payloads = {rel: path.read_bytes() for rel, path in _members(root).items()}
    for ledger in LEDGERS:
        if (root / ledger).is_file():
            payloads[ledger] = _sqlite_snapshot(root / ledger)
    payloads["release.json"] = release_path.read_bytes()
    manifest = {
        "protocol": "vidoclens_backup_v1",
        "release_id": release["release_id"],
        "created_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "files": {rel: hashlib.sha256(data).hexdigest() for rel, data in payloads.items()},
        "excluded": "raw data, images, weights, caches except the ledger snapshot, .env",
    }
    with archive.open("xb") as raw, tarfile.open(fileobj=raw, mode="w:gz") as tar:
        for rel, data in [("BACKUP_MANIFEST.json", _dump(manifest)), *payloads.items()]:
            info = tarfile.TarInfo(rel)
            info.size, info.mtime, info.mode = len(data), 0, 0o644
            tar.addfile(info, io.BytesIO(data))
    (output_dir / (archive.name + ".sha256")).write_text(
        f"{sha256(archive)}  {archive.name}\n", encoding="utf-8"
    )
    return archive


def _dump(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def restore_check(archive: Path, *, compare_root: Path | None = None) -> dict:
    """Extract into a scratch directory, verify checksums; optionally diff against a tree."""
    sidecar = archive.with_name(archive.name + ".sha256")
    outer_ok = sidecar.is_file() and sidecar.read_text(encoding="utf-8").split()[0] == sha256(
        archive
    )
    try:
        return _restore(archive, outer_ok, compare_root)
    except (tarfile.TarError, OSError, EOFError, KeyError, ValueError) as error:
        return {"archive_checksum_ok": outer_ok, "unreadable": type(error).__name__, "ok": False}


def _restore(archive, outer_ok, compare_root):
    with tempfile.TemporaryDirectory() as scratch, tarfile.open(archive, "r:gz") as tar:
        target = Path(scratch)
        tar.extractall(target, filter="data")
        manifest = json.loads((target / "BACKUP_MANIFEST.json").read_text(encoding="utf-8"))
        bad = [
            rel
            for rel, digest in manifest["files"].items()
            if not (target / rel).is_file() or sha256(target / rel) != digest
        ]
        extra = sorted(
            p.relative_to(target).as_posix()
            for p in target.rglob("*")
            if p.is_file() and p.relative_to(target).as_posix() not in manifest["files"]
        )
        extra = [e for e in extra if e != "BACKUP_MANIFEST.json"]
        changed = None
        if compare_root is not None:
            changed = [
                rel
                for rel, digest in manifest["files"].items()
                if rel not in LEDGERS
                and rel != "release.json"
                and (not (compare_root / rel).is_file() or sha256(compare_root / rel) != digest)
            ]
    return {
        "archive_checksum_ok": outer_ok,
        "files": len(manifest["files"]),
        "corrupt_or_missing": bad,
        "unexpected": extra,
        "changed_since_backup": changed,
        "ok": outer_ok and not bad and not extra,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("command", choices=("release", "verify", "backup", "restore-check"))
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--release", type=Path)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--image-id")
    parser.add_argument("--compare", action="store_true")
    parser.add_argument("--allow-dirty", action="store_true")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if args.command == "release":
        from vidoclens.serving.runtime import frozen_policy

        policy = frozen_policy(root)
        checkpoint = (policy.checkpoint / "checkpoint.json").resolve().relative_to(root)
        value = build_release(
            root,
            identity=policy.identity.model_dump(mode="json"),
            extra_files=(checkpoint.as_posix(),),
            image_id=args.image_id,
        )
        if value["git"]["dirty_paths"] and not args.allow_dirty:
            raise SystemExit("working tree is dirty; commit first or pass --allow-dirty")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("xb") as stream:
            stream.write(_dump(value))
        print(json.dumps({"release_id": value["release_id"], "files": len(value["files"])}))
    elif args.command == "verify":
        problems = verify_release(root, json.loads(args.release.read_text(encoding="utf-8")))
        print(json.dumps({"ok": not problems, "problems": problems}))
        if problems:
            raise SystemExit(1)
    elif args.command == "backup":
        print(json.dumps({"archive": str(backup(root, args.release, args.output))}))
    else:
        report = restore_check(args.archive, compare_root=root if args.compare else None)
        print(json.dumps(report, indent=2))
        if not report["ok"]:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
