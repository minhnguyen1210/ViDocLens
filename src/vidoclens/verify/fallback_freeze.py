"""Freeze the rule-selected local fallback teacher (ADR-P5-004).

python -m vidoclens.verify.fallback_freeze --registration R --selection S --run NAME=DIR ...
    --verifier-bundle B --output artifacts/phase5/fallback_freeze_v1

Replays ``verify.fallback.select`` byte-for-byte and refuses when no candidate passed the
registered gate. The frozen profile's digest becomes ``PipelineBinding.fallback_profile_sha256``.
No model is loaded and no API is called.
"""

import argparse
import json
import tempfile
from pathlib import Path

from vidoclens.common.pilot import sha256
from vidoclens.contracts.fallback import LocalFallbackProfile
from vidoclens.filtering.io import digest, read_model, write_model

FREEZE_DIR = "artifacts/phase5/fallback_freeze_v1"
PROTOCOL = "local_fallback_freeze_v1"
FILES = ("selection.json", "profile.json")


def freeze(root, registration, selection, runs, verifier_bundle, output):
    from vidoclens.verify import fallback

    stored = json.loads(selection.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as scratch:
        replay = fallback.select(
            root, registration, runs, verifier_bundle, Path(scratch) / "selection.json"
        )
    if json.loads(json.dumps(replay)) != stored:
        raise ValueError("fallback selection replay differs")
    name = stored["selected"]
    if name is None:
        raise PermissionError("no registered fallback candidate passed the gate; nothing to freeze")
    profile, _, _, _ = fallback.load_run(Path(runs[name]))
    if digest(profile) != stored["candidates"][name]["profile_sha256"]:
        raise ValueError("selected run profile differs from the selection report")
    fallback.check_profile(profile, registration)
    output.mkdir(parents=True, exist_ok=False)
    (output / "selection.json").write_bytes(selection.read_bytes())
    frozen = LocalFallbackProfile.model_validate(
        profile.model_dump()
        | {
            "status": "frozen_dev_select",
            "selection_evidence_sha256": sha256(output / "selection.json"),
        }
    )
    write_model(output / "profile.json", frozen)
    write_model(
        output / "manifest.json",
        {
            "protocol": PROTOCOL,
            "complete": True,
            "selected": name,
            "candidate_profile_sha256": digest(profile),
            "frozen_profile_sha256": digest(frozen),
            "files": {n: sha256(output / n) for n in FILES},
        },
    )
    return frozen


def frozen_fallback(root):
    """Load and check the frozen fallback; missing means Phase 5 cannot bind a fallback yet."""
    directory = root / FREEZE_DIR
    manifest_path = directory / "manifest.json"
    if not manifest_path.is_file():
        raise PermissionError("local fallback teacher is not frozen yet (ADR-P5-004)")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (
        manifest.get("protocol") != PROTOCOL
        or manifest.get("complete") is not True
        or set(manifest.get("files", {})) != set(FILES)
        or any(sha256(directory / n) != manifest["files"][n] for n in FILES)
    ):
        raise ValueError("fallback freeze manifest/checksum mismatch")
    profile = read_model(directory / "profile.json", LocalFallbackProfile)
    if (
        profile.status != "frozen_dev_select"
        or profile.selection_evidence_sha256 != sha256(directory / "selection.json")
        or digest(profile) != manifest["frozen_profile_sha256"]
    ):
        raise ValueError("fallback freeze evidence mismatch")
    return profile


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--registration", type=Path, required=True)
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--run", action="append", required=True, metavar="NAME=RUN_DIR")
    parser.add_argument("--verifier-bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    runs = dict(item.split("=", 1) for item in args.run)
    if len(runs) != len(args.run):
        raise ValueError("duplicate candidate name")
    frozen = freeze(
        args.root.resolve(),
        args.registration,
        args.selection,
        runs,
        args.verifier_bundle,
        args.output,
    )
    print(json.dumps({"frozen": frozen.candidate, "profile_sha256": digest(frozen)}))


if __name__ == "__main__":
    main()
