"""Online request identity and canonical image (ADR-P6-002).

The frozen verifier/cascade contracts accept a ``SilverSample``. An upload is wrapped in a
reserved, non-dataset namespace: ``ONLINE_ARCHIVE_SHA256`` names no real archive, and
``source_split="test"`` only means "held out, never used for selection". These records are
transient: never written to data/, cache/ or any training/evaluation pool.
"""

import hashlib
import io
import unicodedata

from PIL import Image, ImageOps

from vidoclens.contracts.dataset import ReceiptQuestion
from vidoclens.contracts.silver import SilverSample

ONLINE_ARCHIVE_SHA256 = hashlib.sha256(b"vidoclens:online-request-namespace:v1").hexdigest()
_ID_MASK = (1 << 48) - 1


def canonical_png(payload: bytes) -> bytes:
    """EXIF-transposed RGB, metadata dropped, PNG bytes. All models read this exact file."""
    with Image.open(io.BytesIO(payload)) as source:
        source.load()
        rgb = ImageOps.exif_transpose(source).convert("RGB")
    canonical = Image.new("RGB", rgb.size)
    canonical.paste(rgb)
    stream = io.BytesIO()
    canonical.save(stream, format="PNG", optimize=False)
    return stream.getvalue()


def online_sample(image_sha256: str, question: str, request_id: str) -> SilverSample:
    image_id = int(image_sha256[:12], 16) & _ID_MASK
    question_id = int(hashlib.sha256(request_id.encode()).hexdigest()[:12], 16) & _ID_MASK
    document_id = f"receiptvqa:{ONLINE_ARCHIVE_SHA256}:image:{image_id}"
    return SilverSample(
        question=ReceiptQuestion(
            archive_sha256=ONLINE_ARCHIVE_SHA256,
            source_split="test",
            source_image_id=image_id,
            source_question_id=question_id,
            source_row_index=0,
            filename=f"{image_sha256}.png",
            document_id=document_id,
            qid=f"{document_id}:question:{question_id}",
            question_raw=question,
            question_nfc=unicodedata.normalize("NFC", question),
        ),
        duplicate_group_id=f"online:{image_sha256}",
        image_sha256=image_sha256,
    )
