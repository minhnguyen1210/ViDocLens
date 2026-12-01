"""OCR worker process for the separate OCR venv (D04, ADR-P6-002).

python -m vidoclens.serving.ocr_worker --root REPO

Protocol: JSON lines on stdin/stdout. First line out is ``{"ready": true, ...identity}``.
Each request ``{"document_id", "image_path", "image_sha256"}`` gets one line: an OCRResult
JSON or ``{"error": "<code>"}``. Error text from the engine is never echoed.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path


def serve(root: Path, stdin=sys.stdin, stdout=sys.stdout, engine=None) -> None:
    if engine is None:
        from vidoclens.ocr.paddle import PaddleEngine

        engine = PaddleEngine(root)
    stdout.write(
        json.dumps(
            {
                "ready": True,
                "preprocessing_hash": engine.hash,
                "engine_revision": engine.revision,
            }
        )
        + "\n"
    )
    stdout.flush()
    for line in stdin:
        if not line.strip():
            continue
        try:
            request = json.loads(line)
            payload = Path(request["image_path"]).read_bytes()
            if hashlib.sha256(payload).hexdigest() != request["image_sha256"]:
                reply = {"error": "image_hash_mismatch"}
            else:
                reply = json.loads(engine.run(request["document_id"], payload).model_dump_json())
        except Exception:
            reply = {"error": "ocr_runtime_error"}
        stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
        stdout.flush()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args(argv)
    # Keep stdout for protocol lines only; Paddle logs go to stderr.
    protocol, sys.stdout = sys.stdout, sys.stderr
    serve(args.root.resolve(), sys.stdin, protocol)


if __name__ == "__main__":
    main()
