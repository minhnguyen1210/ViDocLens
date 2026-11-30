"""Audit historical source bytes without rewriting signed evidence or old checks."""

import hashlib
import json
import subprocess
from pathlib import Path


def historical_match(content, expected):
    raw = hashlib.sha256(content).hexdigest()
    if raw == expected:
        return "exact"
    # Only UTF-8 text line endings may differ; never normalize payloads/JSON semantics.
    content.decode("utf-8")
    lf = content.replace(b"\r\n", b"\n")
    if expected in {
        hashlib.sha256(lf).hexdigest(),
        hashlib.sha256(lf.replace(b"\n", b"\r\n")).hexdigest(),
    }:
        return "line_endings_only"
    raise ValueError("historical source content changed")


def audit(root):
    from vidoclens.eval.phase4 import preservation

    preserved = preservation(root)
    checks = json.loads(
        (root / "artifacts/phase4/checks_final_wsl_v1/checks.json").read_text(encoding="utf-8")
    )
    baseline = "f91c2df5b40738e393eb18314ddf360ad6d8b688"
    matches = {}
    for name, expected in checks["source_hashes"].items():
        content = subprocess.check_output(["git", "-C", str(root), "show", f"{baseline}:{name}"])
        matches[name] = historical_match(content, expected)
    return {
        "baseline_commit": baseline,
        "historical_source_files": len(matches),
        "line_ending_exceptions": [k for k, v in matches.items() if v != "exact"],
        "preservation": preserved,
        "current_source_certified": False,
    }


if __name__ == "__main__":
    print(json.dumps(audit(Path.cwd()), indent=2))
