"""Local open-weight fallback teacher identity (ADR-P5-004). Never an API grant."""

from typing import Literal

from pydantic import Field, model_validator

from vidoclens.contracts.dataset import SHA256, FrozenContract


class LocalFallbackProfile(FrozenContract):
    """Everything that changes fallback outputs; its digest becomes the binding's fallback hash."""

    protocol: Literal["local_fallback_teacher_v1"] = "local_fallback_teacher_v1"
    candidate: str = Field(min_length=1)
    registration_sha256: SHA256
    model_id: str = Field(min_length=1)
    model_revision: str = Field(pattern=r"^[a-f0-9]{40,64}$")
    snapshot_manifest_sha256: SHA256
    input_mode: Literal["image_only", "image_ocr"]
    prompt_sha256: SHA256
    implementation_sha256: SHA256
    max_new_tokens: Literal[128] = 128
    max_input_tokens: Literal[8192] = 8192
    min_image_pixels: Literal[4096] = 4096
    max_image_pixels: Literal[262144] = 262144
    max_ocr_tokens: Literal[4096] = 4096
    seed: Literal[42] = 42
    do_sample: Literal[False] = False
    quantization: Literal["nf4_double_bfloat16"] = "nf4_double_bfloat16"
    attention: Literal["sdpa"] = "sdpa"
    status: Literal["candidate", "frozen_dev_select"] = "candidate"
    selection_evidence_sha256: SHA256 | None = None

    @model_validator(mode="after")
    def freeze(self):
        if (self.status == "frozen_dev_select") != (self.selection_evidence_sha256 is not None):
            raise ValueError("frozen fallback needs dev_select selection evidence")
        return self
