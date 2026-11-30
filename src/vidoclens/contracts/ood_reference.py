"""Reference OOD (ADR-P5-006): programmatic or dataset references, human spot-checked.

References come from the renderer that drew the text or from a public dataset's own human
annotations; no model output, OCR or teacher answer is a reference. A human verifies a seeded
sample per slice; this is not blind human annotation and is reported as such.
"""

from datetime import datetime
from typing import Literal

from pydantic import Field, model_validator

from vidoclens.contracts.dataset import SHA256, FrozenContract
from vidoclens.contracts.ood_review import OODHumanLabel

OODSlice = Literal["synthetic_vi_receipt", "public_real_cross_lingual"]
ReferenceOrigin = Literal["programmatic_render", "dataset_annotation"]
ORIGIN = {
    "synthetic_vi_receipt": "programmatic_render",
    "public_real_cross_lingual": "dataset_annotation",
}


class OODReferenceTask(FrozenContract):
    qid: str
    document_id: str
    slice: OODSlice
    source: str = Field(min_length=1)
    image_path: str = Field(min_length=1)
    image_sha256: SHA256
    canonical_pixel_sha256: SHA256
    source_domain: str = Field(min_length=1)
    shift_axes: tuple[str, ...] = Field(min_length=1)
    rights_evidence_sha256: SHA256
    question: str = Field(min_length=1, repr=False)
    question_type: str = Field(min_length=1)
    template_id: str = Field(min_length=1)
    reference: OODHumanLabel = Field(repr=False)
    reference_origin: ReferenceOrigin
    previously_model_reviewed: Literal[False] = False

    @model_validator(mode="after")
    def identity(self):
        if self.document_id.startswith("receiptvqa:") or not self.qid.startswith(
            self.document_id + ":question:"
        ):
            raise ValueError("OOD requires an external source identity")
        if self.reference.qid != self.qid or ORIGIN[self.slice] != self.reference_origin:
            raise ValueError("reference identity/origin mismatch")
        if self.image_path.startswith(("/", "\\")) or ".." in self.image_path.split("/"):
            raise ValueError("image path must be repository-relative")
        return self


class OODReferenceSet(FrozenContract):
    protocol: Literal["reference_ood_set_v1"] = "reference_ood_set_v1"
    fixture_only: bool = Field(strict=True)
    registration_sha256: SHA256
    protected_inventory_sha256: SHA256
    dedup_evidence_sha256: SHA256
    unresolved_near_duplicates: Literal[0] = 0
    local_research_rights_attested: bool = Field(default=False, strict=True)
    seed: int = 42
    spot_check_fraction: float = Field(default=0.20, ge=0.20, le=1, allow_inf_nan=False)
    max_spot_check_error_rate: float = Field(ge=0, le=0.10, allow_inf_nan=False)
    tasks: tuple[OODReferenceTask, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def identity(self):
        if len({t.qid for t in self.tasks}) != len(self.tasks):
            raise ValueError("duplicate OOD qid")
        documents = {}
        for t in self.tasks:
            value = (
                t.slice,
                t.source,
                t.image_path,
                t.image_sha256,
                t.canonical_pixel_sha256,
                t.source_domain,
                t.shift_axes,
                t.rights_evidence_sha256,
            )
            if documents.setdefault(t.document_id, value) != value:
                raise ValueError("inconsistent OOD document provenance")
        return self


class OODSpotVerdict(FrozenContract):
    qid: str
    verdict: Literal["correct", "incorrect", "uncertain"]
    note: str = ""

    @model_validator(mode="after")
    def reason(self):
        if self.verdict != "correct" and not self.note.strip():
            raise ValueError("incorrect/uncertain verdict needs a note")
        return self


class OODSpotCheckSubmission(FrozenContract):
    packet_sha256: SHA256
    fixture_only: bool = Field(strict=True)
    reviewer: str = Field(min_length=1)
    # ADR-P5-007: an AI assistant may perform the spot-check when the owner instructs it; the
    # submission then binds the registered protocol and the frozen blind readings and is never
    # reported as human review.
    reviewer_type: Literal["human", "ai"] = "human"
    reviewed_at: datetime
    image_review_attested: bool = Field(strict=True)
    answer_before_reveal_attested: bool = Field(strict=True)
    ai_protocol_sha256: SHA256 | None = None
    blind_readings_sha256: SHA256 | None = None
    verdicts: tuple[OODSpotVerdict, ...]

    @model_validator(mode="after")
    def state(self):
        if (
            not self.reviewer.strip()
            or not self.image_review_attested
            or not self.answer_before_reveal_attested
            or self.reviewed_at.utcoffset() is None
        ):
            raise ValueError("reviewer identity, timezone timestamp and image review required")
        ai_evidence = (self.ai_protocol_sha256, self.blind_readings_sha256)
        if self.reviewer_type == "ai" and None in ai_evidence:
            raise ValueError("AI review requires the registered protocol and blind readings")
        if self.reviewer_type == "human" and ai_evidence != (None, None):
            raise ValueError("AI review evidence on a human submission")
        if len({v.qid for v in self.verdicts}) != len(self.verdicts):
            raise ValueError("duplicate spot-check verdicts")
        return self
