"""PaddleOCR settings shared with the frozen dev_calibrate OCR (``verify.calibration.run_ocr``).

The preprocessing hash must equal the calibration bundle's, so online evidence uses the same
OCR space the routing policy was frozen on. Paddle is imported lazily (OCR venv only).
"""

import hashlib
import json
import os
import time
import unicodedata
from pathlib import Path

from vidoclens.common.pilot import sha256
from vidoclens.contracts.models import Box, OCRResult, OCRSpan

ENGINE = "paddleocr-3.2.0/paddle-3.2.0"
DET = "artifacts/models/paddleocr/PP-OCRv5_server_det/ca867c897ecbca8873081573a802ad70d499cb94"
REC = (
    "artifacts/models/paddleocr/latin_PP-OCRv5_mobile_rec/ab2cd5cc5fa6309be2e5acdfe66eca2c2c127d57"
)
LOCK = "infra/requirements/phase0-ocr-linux-py311.lock"


def settings(root: Path) -> dict:
    return {
        "text_detection_model_name": "PP-OCRv5_server_det",
        "text_detection_model_dir": str(root / DET),
        "text_recognition_model_name": "latin_PP-OCRv5_mobile_rec",
        "text_recognition_model_dir": str(root / REC),
        "use_doc_orientation_classify": False,
        "use_doc_unwarping": False,
        "use_textline_orientation": False,
        "device": "cpu",
        "cpu_threads": 4,
        "enable_mkldnn": False,
        "text_det_limit_side_len": 960,
        "text_det_limit_type": "max",
        "text_recognition_batch_size": 6,
    }


def preprocessing(root: Path) -> dict:
    result = {k: v for k, v in settings(root).items() if not k.endswith("_dir")}
    result["transform"] = "canonical EXIF RGB, BGR for Paddle; engine reading order"
    return result


def preprocessing_hash(root: Path = Path(".")) -> str:
    return hashlib.sha256(json.dumps(preprocessing(root), sort_keys=True).encode()).hexdigest()


def spans_from_result(obj, width: int, height: int) -> list[OCRSpan]:
    obj = json.loads(obj) if isinstance(obj, str) else obj
    obj = obj.get("res", obj)
    spans = []
    for j, (text, confidence, polygon) in enumerate(
        zip(obj["rec_texts"], obj["rec_scores"], obj["rec_polys"], strict=True)
    ):
        xs, ys = zip(*polygon, strict=True)
        spans.append(
            OCRSpan(
                span_id=f"line-{j}",
                line_id=f"line-{j}",
                reading_order=j,
                text_raw=text,
                text_nfc=unicodedata.normalize("NFC", text),
                box=Box(
                    x0=max(0, min(xs)) / width,
                    y0=max(0, min(ys)) / height,
                    x1=min(width, max(xs)) / width,
                    y1=min(height, max(ys)) / height,
                ),
                engine_score=confidence,
            )
        )
    return spans


class PaddleEngine:
    """Loads PaddleOCR once with the frozen settings; one canonical image per call."""

    def __init__(self, root: Path):
        from vidoclens.ocr.smoke import verify_model

        detector, recognizer = verify_model(root / DET), verify_model(root / REC)
        self.revision = f"3.2.0:{detector['revision']}:{recognizer['revision']}"
        self.lock_sha256 = sha256(root / LOCK)
        self.hash = preprocessing_hash(root)
        os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
        import paddle
        from paddleocr import PaddleOCR

        paddle.set_device("cpu")
        start = time.perf_counter()
        self.engine = PaddleOCR(**settings(root))
        self.cold_load_seconds = time.perf_counter() - start

    def run(self, document_id: str, payload: bytes) -> OCRResult:
        import numpy as np

        from vidoclens.data.images import canonical_image

        image, _ = canonical_image(payload)
        raw = list(self.engine.predict(np.asarray(image)[:, :, ::-1].copy()))
        if len(raw) != 1:
            raise ValueError("expected one OCR result")
        spans = spans_from_result(raw[0].json, image.width, image.height)
        return OCRResult(
            document_id=document_id,
            image_sha256=hashlib.sha256(payload).hexdigest(),
            engine="paddleocr",
            engine_revision=self.revision,
            preprocessing_hash=self.hash,
            status="ok" if spans else "empty",
            spans=spans,
        )
