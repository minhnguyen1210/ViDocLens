"""Client for ``vidoclens.serving.ocr_worker`` running in the OCR venv (ADR-P6-002)."""

import json
import os
import queue
import subprocess
import threading
from pathlib import Path

from vidoclens.contracts.models import OCRResult


class OcrWorkerClient:
    """One persistent worker, one request at a time, bounded wait; restarts after failure."""

    def __init__(self, python, root, *, expected_hash, timeout_seconds=60, ready_seconds=600):
        self.command = [str(python), "-m", "vidoclens.serving.ocr_worker", "--root", str(root)]
        self.env = {**os.environ, "PYTHONPATH": str(Path(root) / "src")}
        self.expected_hash, self.timeout, self.ready_seconds = (
            expected_hash,
            timeout_seconds,
            ready_seconds,
        )
        self.process = None
        self.lines = None
        self.lock = threading.Lock()
        self.ready_info = None

    def _pump(self, stream, sink):
        for line in stream:
            sink.put(line)
        sink.put(None)

    def start(self):
        self.process = subprocess.Popen(
            self.command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            env=self.env,
        )
        self.lines = queue.Queue()
        threading.Thread(
            target=self._pump, args=(self.process.stdout, self.lines), daemon=True
        ).start()
        info = self._read(self.ready_seconds)
        if not info.get("ready") or info.get("preprocessing_hash") != self.expected_hash:
            self.close()
            raise RuntimeError("ocr_worker_identity_mismatch")
        self.ready_info = info
        return info

    def _read(self, timeout):
        try:
            line = self.lines.get(timeout=timeout)
        except queue.Empty as error:
            raise TimeoutError("ocr_timeout") from error
        if line is None:
            raise RuntimeError("ocr_worker_exited")
        return json.loads(line)

    def alive(self):
        return self.process is not None and self.process.poll() is None

    def __call__(self, document_id, path, image_sha256):
        with self.lock:
            if not self.alive():
                self.start()
            request = {
                "document_id": document_id,
                "image_path": str(path),
                "image_sha256": image_sha256,
            }
            try:
                self.process.stdin.write(json.dumps(request) + "\n")
                self.process.stdin.flush()
                reply = self._read(self.timeout)
            except Exception:
                self.close()  # a stuck or dead worker is replaced on the next request
                raise
        if "error" in reply:
            raise RuntimeError(reply["error"])
        result = OCRResult.model_validate(reply)
        if (
            result.document_id != document_id
            or result.image_sha256 != image_sha256
            or result.preprocessing_hash != self.expected_hash
        ):
            raise RuntimeError("ocr_identity_mismatch")
        return result

    def close(self):
        if self.process is not None:
            try:
                self.process.kill()
                self.process.wait(timeout=10)
            except Exception:
                pass
        self.process = None
