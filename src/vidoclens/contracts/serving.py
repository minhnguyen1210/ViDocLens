"""Online VQA response (ADR-P6-002). Wraps the frozen cascade; never a calibrated probability."""

from typing import Literal

from pydantic import Field, model_validator

from vidoclens.contracts.dataset import SHA256, FrozenContract
from vidoclens.contracts.models import Box


class ServingIdentity(FrozenContract):
    """Every frozen input that changes an online answer; reported with each response."""

    student_bundle_sha256: SHA256
    verifier_profile_sha256: SHA256
    routing_policy_sha256: SHA256
    fallback_profile_sha256: SHA256
    ocr_preprocessing_sha256: SHA256
    fixture_only: bool = Field(strict=True)


class ServingEvidence(FrozenContract):
    """OCR evidence for one answer part; boxes are normalized in the EXIF-corrected RGB image."""

    text: str = Field(min_length=1)
    boxes: tuple[Box, ...] = Field(min_length=1)


class VqaResponse(FrozenContract):
    protocol: Literal["vidoclens_vqa_response_v1"] = "vidoclens_vqa_response_v1"
    request_id: str = Field(min_length=1)
    mode: Literal["local", "cascade"]
    status: Literal["answered", "abstained"]
    answer: str | None = None
    source: Literal["student", "teacher", "none"]
    reason: str = Field(min_length=1)
    evidence: tuple[ServingEvidence, ...] = ()
    coordinate_space: Literal["exif_rgb_normalized"] = "exif_rgb_normalized"
    fallback_attempted: bool = False
    external_used: Literal[False] = False
    calibrated_confidence: None = None
    identity: ServingIdentity
    timings_ms: dict[str, float] = Field(default_factory=dict)

    @model_validator(mode="after")
    def state(self):
        if self.status == "answered" and (
            not self.answer or self.source == "none" or not self.evidence
        ):
            raise ValueError("answered response needs answer, source and OCR evidence")
        if self.status == "abstained" and (
            self.answer is not None or self.source != "none" or self.evidence
        ):
            raise ValueError("abstention carries no answer, source or evidence")
        if self.mode == "local" and (self.source == "teacher" or self.fallback_attempted):
            raise ValueError("local mode never uses the fallback teacher")
        if any(v < 0 for v in self.timings_ms.values()):
            raise ValueError("negative stage timing")
        return self
