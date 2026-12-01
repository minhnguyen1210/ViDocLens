"""Track B four-field extraction (SOT §16, ADR-P6-003). Raw and normalized values stay separate."""

from typing import Literal

from pydantic import Field, model_validator

from vidoclens.contracts.dataset import SHA256, FrozenContract
from vidoclens.contracts.models import Box
from vidoclens.contracts.serving import ServingEvidence, ServingIdentity

KIE_FIELDS = ("seller_name", "seller_address", "timestamp", "total_amount")
FieldName = Literal["seller_name", "seller_address", "timestamp", "total_amount"]


class KieGoldField(FrozenContract):
    answers: tuple[str, ...] = Field(min_length=1)
    normalized: str | None = None
    boxes: tuple[Box, ...] = Field(min_length=1)


class KieGoldDocument(FrozenContract):
    protocol: Literal["synthetic_kie_gold_v1"] = "synthetic_kie_gold_v1"
    document_id: str = Field(min_length=1)
    image_path: str = Field(min_length=1)
    image_sha256: SHA256
    fields: dict[FieldName, KieGoldField]

    @model_validator(mode="after")
    def complete(self):
        if set(self.fields) != set(KIE_FIELDS):
            raise ValueError("synthetic KIE gold keeps only documents with all four fields")
        return self


class KieField(FrozenContract):
    status: Literal["answered", "abstained"]
    raw: str | None = None
    normalized: str | None = None
    source: Literal["student", "teacher", "none"] = "none"
    reason: str = Field(min_length=1)
    evidence: tuple[ServingEvidence, ...] = ()

    @model_validator(mode="after")
    def state(self):
        if self.status == "answered" and (
            not self.raw or self.source == "none" or not self.evidence
        ):
            raise ValueError("answered field needs raw text, source and OCR evidence")
        if self.status == "abstained" and (
            self.raw is not None or self.normalized is not None or self.evidence
        ):
            raise ValueError("abstained field carries no value or evidence")
        return self


class KieCurrency(FrozenContract):
    value: Literal["VND"] | None = None
    source: Literal["explicit_symbol"] | None = None


class KieResponse(FrozenContract):
    protocol: Literal["vidoclens_kie_response_v1"] = "vidoclens_kie_response_v1"
    request_id: str = Field(min_length=1)
    mode: Literal["local", "cascade"]
    status: Literal["complete", "partial", "abstained"]
    fields: dict[FieldName, KieField]
    currency: KieCurrency = KieCurrency()
    timezone: None = None
    coordinate_space: Literal["exif_rgb_normalized"] = "exif_rgb_normalized"
    external_used: Literal[False] = False
    identity: ServingIdentity
    timings_ms: dict[str, float] = Field(default_factory=dict)

    @model_validator(mode="after")
    def state(self):
        if set(self.fields) != set(KIE_FIELDS):
            raise ValueError("response covers exactly the four v1 fields")
        answered = sum(f.status == "answered" for f in self.fields.values())
        expected = "complete" if answered == 4 else "abstained" if answered == 0 else "partial"
        if self.status != expected:
            raise ValueError("document status must follow field statuses")
        if self.currency.value is not None and self.fields["total_amount"].status != "answered":
            raise ValueError("currency comes only from an answered total")
        return self
