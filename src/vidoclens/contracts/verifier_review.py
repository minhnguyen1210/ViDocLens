"""Blind human error review of verifier outcomes on dev_select; never replacement gold."""

from typing import Literal

from pydantic import Field, model_validator

from vidoclens.contracts.dataset import SHA256, FrozenContract
from vidoclens.contracts.silver_review import SilverHumanJudgment, SilverReviewItem


class VerifierReviewPacket(FrozenContract):
    protocol: Literal["blind_verifier_review_v1"] = "blind_verifier_review_v1"
    partition: Literal["dev_select"] = "dev_select"
    pool_sha256: SHA256
    student_sha256: SHA256
    profile_sha256: SHA256
    fixture_only: bool = Field(strict=True)
    seed: int
    per_stratum: int = Field(gt=0)
    # The answer shown is the verifier output when answered, otherwise the raw student answer.
    items: tuple[SilverReviewItem, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def unique(self):
        qids = [i.sample.question.qid for i in self.items]
        if len(qids) != len(set(qids)):
            raise ValueError("duplicate review qid")
        return self


class VerifierHumanReview(FrozenContract):
    protocol: Literal["verifier_human_review_v1"] = "verifier_human_review_v1"
    packet_sha256: SHA256
    fixture_only: bool = Field(strict=True)
    annotator_kind: Literal["human"] = "human"
    reviewer: str = Field(min_length=1)
    image_inspection_attested: bool = Field(strict=True)
    judgments: tuple[SilverHumanJudgment, ...]

    @model_validator(mode="after")
    def coverage(self):
        if not self.reviewer.strip() or not self.image_inspection_attested:
            raise ValueError("human review requires reviewer and image inspection attestation")
        if len({r.qid for r in self.judgments}) != len(self.judgments):
            raise ValueError("duplicate human judgment")
        return self
