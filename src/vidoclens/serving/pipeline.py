"""Online orchestration around the frozen Phase 5 cascade (ADR-P6-002).

Pure orchestration: OCR, student and fallback are injected, so this module never imports
torch or Paddle. Frozen verifier/routing code is called, never modified. One request at a
time per pipeline (the API holds the GPU semaphore).
"""

import hashlib
import tempfile
import time
from pathlib import Path

from vidoclens.contracts.cascade import ExternalGate
from vidoclens.contracts.evaluation import AnswerPrediction
from vidoclens.contracts.models import OCRResult
from vidoclens.contracts.serving import ServingEvidence, ServingIdentity, VqaResponse
from vidoclens.contracts.verification import VerifierInput
from vidoclens.serving.online import canonical_png, online_sample
from vidoclens.verify.runtime import CircuitBreaker, cascade


def evidence(decision):
    if decision is None or decision.status != "answered":
        return ()
    return tuple(
        ServingEvidence(text=p.selected.text, boxes=p.selected.boxes)
        for p in decision.parts
        if p.selected is not None
    )


def respond(outcome, *, request_id, mode, identity, timings, deadline_exceeded=False):
    decision = {"student": outcome.student, "teacher": outcome.teacher}.get(outcome.source)
    reason = outcome.reason
    if deadline_exceeded and outcome.status == "abstained":
        reason = "request_deadline_exceeded"
    return VqaResponse(
        request_id=request_id,
        mode=mode,
        status=outcome.status,
        answer=outcome.answer,
        source=outcome.source,
        reason=reason,
        evidence=evidence(decision),
        fallback_attempted=outcome.fallback_attempted,
        identity=identity,
        timings_ms={k: round(v * 1000, 1) for k, v in timings.items()},
    )


class OnlinePipeline:
    """Holds frozen policy + injected engines. ``backend.images`` maps sha256 → image path."""

    def __init__(
        self,
        *,
        profile,
        routing,
        identity: ServingIdentity,
        ocr,
        student,
        backend,
        breaker=None,
        clock=time.monotonic,
        workdir=None,
    ):
        self.profile, self.routing, self.identity = profile, routing, identity
        self.ocr, self.student, self.backend = ocr, student, backend
        self.breaker = breaker or CircuitBreaker()
        self.clock, self.workdir = clock, workdir

    def _ocr(self, document_id, path, image_sha):
        try:
            return self.ocr(document_id, path, image_sha)
        except Exception:  # never surface OCR/engine text; abstain via ocr_unavailable
            return OCRResult(
                document_id=document_id,
                image_sha256=image_sha,
                engine="paddleocr",
                engine_revision="unavailable",
                preprocessing_hash=self.identity.ocr_preprocessing_sha256,
                status="error",
                error_code="ocr_runtime_error",
            )

    def _answer(self, sample, path, ocr, mode, timings, prefix=""):
        """Student + frozen cascade for one question; its own routing deadline starts here."""
        clock = self.clock
        start = mark = clock()
        try:
            prediction = self.student(sample, path)
        except Exception:  # OOM/runtime: cascade abstains, never a silent substitute
            prediction = AnswerPrediction(qid=sample.question.qid, status="error")
        timings[prefix + "student"] = clock() - mark
        late = clock() - start >= self.routing.request_timeout_seconds
        value = VerifierInput(sample=sample, prediction=prediction, ocr=ocr)
        mark = clock()
        images = getattr(self.backend, "images", None)
        if images is not None:
            images[sample.image_sha256] = path
        try:
            outcome = cascade(
                value,
                self.profile,
                self.routing,
                ExternalGate(),
                mode="local" if late else mode,
                backend=self.backend,
                breaker=self.breaker,
                clock=clock,
            )
        finally:
            if images is not None:
                images.pop(sample.image_sha256, None)
        timings[prefix + "verify_route"] = clock() - mark
        return outcome, late and mode == "cascade"

    def vqa(self, payload: bytes, question: str, mode: str, request_id: str) -> VqaResponse:
        clock, timings = self.clock, {}
        start = clock()
        png = canonical_png(payload)
        image_sha = hashlib.sha256(png).hexdigest()
        sample = online_sample(image_sha, question, request_id)
        with tempfile.TemporaryDirectory(dir=self.workdir) as scratch:
            path = Path(scratch) / f"{image_sha}.png"
            path.write_bytes(png)
            timings["prepare"] = clock() - start
            mark = clock()
            ocr = self._ocr(sample.question.document_id, path, image_sha)
            timings["ocr"] = clock() - mark
            if clock() - start >= self.routing.request_timeout_seconds and mode == "cascade":
                outcome, late = self._answer(sample, path, ocr, "local", timings)
                late = True
            else:
                outcome, late = self._answer(sample, path, ocr, mode, timings)
        timings["total"] = clock() - start
        return respond(
            outcome,
            request_id=request_id,
            mode=mode,
            identity=self.identity,
            timings=timings,
            deadline_exceeded=late,
        )

    def extract(self, payload: bytes, mode: str, request_id: str, questions: dict):
        """Track B: one OCR pass, then each registered field question through the same cascade."""
        from vidoclens.contracts.kie import KieCurrency, KieField, KieResponse
        from vidoclens.kie.normalize import currency, normalize

        clock, timings = self.clock, {}
        start = clock()
        png = canonical_png(payload)
        image_sha = hashlib.sha256(png).hexdigest()
        fields = {}
        with tempfile.TemporaryDirectory(dir=self.workdir) as scratch:
            path = Path(scratch) / f"{image_sha}.png"
            path.write_bytes(png)
            timings["prepare"] = clock() - start
            document_id = online_sample(image_sha, "x", request_id).question.document_id
            mark = clock()
            ocr = self._ocr(document_id, path, image_sha)
            timings["ocr"] = clock() - mark
            for name, question in questions.items():
                sample = online_sample(image_sha, question, f"{request_id}:{name}")
                outcome, late = self._answer(sample, path, ocr, mode, timings, f"{name}.")
                decision = {"student": outcome.student, "teacher": outcome.teacher}.get(
                    outcome.source
                )
                answered = outcome.status == "answered"
                fields[name] = KieField(
                    status=outcome.status,
                    raw=outcome.answer,
                    normalized=normalize(name, outcome.answer) if answered else None,
                    source=outcome.source,
                    reason="request_deadline_exceeded" if late and not answered else outcome.reason,
                    evidence=evidence(decision),
                )
        timings["total"] = clock() - start
        total = fields["total_amount"]
        symbol = currency(total.raw) if total.status == "answered" else None
        answered = sum(f.status == "answered" for f in fields.values())
        return KieResponse(
            request_id=request_id,
            mode=mode,
            status="complete" if answered == 4 else "abstained" if answered == 0 else "partial",
            fields=fields,
            currency=KieCurrency(value=symbol, source="explicit_symbol" if symbol else None),
            identity=self.identity,
            timings_ms={k: round(v * 1000, 1) for k, v in timings.items()},
        )
