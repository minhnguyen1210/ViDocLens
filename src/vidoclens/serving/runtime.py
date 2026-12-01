"""Real serving engines on the PC (ADR-P6-002). ML venv only; CUDA BF16, no CPU fallback.

Loads exactly the Phase 5 freezes: verifier v2 ``open-tau-010``, routing 1.0, local fallback
Qwen3-VL-8B image+OCR and the G4 student (P2 seed42 step191). Identity checks fail closed.
Student and fallback set different global torch kernels at freeze time; each call restores
the mode its engine was frozen under (checked by the dev_select parity smoke).
"""

import contextlib
import hashlib
import json
import threading
from pathlib import Path
from types import SimpleNamespace

from vidoclens.common.pilot import sha256
from vidoclens.contracts.cascade import FallbackReply
from vidoclens.contracts.evaluation import AnswerPrediction
from vidoclens.contracts.serving import ServingIdentity
from vidoclens.contracts.verification import RoutingPolicy, VerifierProfile
from vidoclens.filtering.io import digest, read_model

VERIFIER_FREEZE = "artifacts/phase5/verifier_freeze_v2"
ROUTING_FREEZE = "artifacts/phase5/routing_freeze_v1"
FALLBACK_SNAPSHOT = "artifacts/phase5/fallback_pilot_v1/snapshots/Qwen3-VL-8B-Instruct.json"


def _manifest(directory, protocol, files):
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if (
        manifest.get("protocol") != protocol
        or manifest.get("complete") is not True
        or set(manifest.get("files", {})) != set(files)
        or any(sha256(directory / n) != manifest["files"][n] for n in files)
    ):
        raise ValueError(f"{directory.name} manifest/checksum mismatch")


def frozen_policy(root: Path):
    """Verifier/routing/fallback/student identities exactly as frozen at G5."""
    from vidoclens.ocr.paddle import preprocessing_hash
    from vidoclens.verify.calibration import frozen_teacher
    from vidoclens.verify.pc import context
    from vidoclens.verify.runtime import routing_implementation_hash
    from vidoclens.verify.verifier import implementation_hash

    verifier_dir, routing_dir = root / VERIFIER_FREEZE, root / ROUTING_FREEZE
    _manifest(verifier_dir, "verifier_freeze_v1", ("profile.json", "selection.json"))
    _manifest(routing_dir, "routing_freeze_v1", ("routing.json", "profile.json", "selection.json"))
    profile = read_model(verifier_dir / "profile.json", VerifierProfile)
    routing = read_model(routing_dir / "routing.json", RoutingPolicy)
    if read_model(routing_dir / "profile.json", VerifierProfile) != profile:
        raise ValueError("routing freeze names another verifier profile")
    if (
        profile.status != "frozen_dev_select"
        or routing.status != "frozen_dev_calibrate"
        or profile.binding.fixture_only
        or routing.fixture_only
        or profile.selection_evidence_sha256 != sha256(verifier_dir / "selection.json")
        or routing.selection_evidence_sha256 != sha256(routing_dir / "selection.json")
        or routing.verifier_profile_sha256 != digest(profile)
        or profile.implementation_sha256 != implementation_hash()
        or routing.implementation_sha256 != routing_implementation_hash()
    ):
        raise ValueError("verifier/routing freeze identity mismatch")
    teacher = frozen_teacher(root)
    _, plan, checkpoint, binding, _ = context(root)
    if binding != profile.binding or binding.fallback_profile_sha256 != digest(teacher):
        raise ValueError("student/fallback binding differs from the frozen verifier")
    identity = ServingIdentity(
        student_bundle_sha256=binding.student_bundle_sha256,
        verifier_profile_sha256=digest(profile),
        routing_policy_sha256=digest(routing),
        fallback_profile_sha256=digest(teacher),
        ocr_preprocessing_sha256=preprocessing_hash(root),
        fixture_only=False,
    )
    return SimpleNamespace(
        profile=profile,
        routing=routing,
        teacher=teacher,
        plan=plan,
        checkpoint=checkpoint,
        identity=identity,
    )


class TorchModes:
    """Snapshot global kernel flags per engine; switch around each generate call."""

    NAMES = (
        "flash",
        "mem_efficient",
        "cudnn_sdp",
        "math",
        "deterministic",
        "cudnn_deterministic",
        "cudnn_benchmark",
        "matmul_tf32",
    )

    def __init__(self):
        self.modes = {}
        self.lock = threading.Lock()

    @staticmethod
    def current():
        import torch

        b = torch.backends
        return (
            b.cuda.flash_sdp_enabled(),
            b.cuda.mem_efficient_sdp_enabled(),
            b.cuda.cudnn_sdp_enabled(),
            b.cuda.math_sdp_enabled(),
            torch.are_deterministic_algorithms_enabled(),
            b.cudnn.deterministic,
            b.cudnn.benchmark,
            b.cuda.matmul.allow_tf32,
        )

    @staticmethod
    def apply(state):
        import torch

        b = torch.backends
        flash, mem, cudnn_sdp, math, det, cudnn_det, bench, tf32 = state
        b.cuda.enable_flash_sdp(flash)
        b.cuda.enable_mem_efficient_sdp(mem)
        b.cuda.enable_cudnn_sdp(cudnn_sdp)
        b.cuda.enable_math_sdp(math)
        torch.use_deterministic_algorithms(det)
        b.cudnn.deterministic = cudnn_det
        b.cudnn.benchmark = bench
        b.cuda.matmul.allow_tf32 = tf32

    def record(self, name):
        self.modes[name] = self.current()

    @contextlib.contextmanager
    def use(self, name):
        with self.lock:
            previous = self.current()
            self.apply(self.modes[name])
            try:
                yield
            finally:
                self.apply(previous)


class StudentEngine:
    """Same loader/collator/greedy decode as ``verify.pc infer``; one QA per call."""

    def __init__(self, root, plan, checkpoint, modes):
        from vidoclens.contracts.student import StudentConfig
        from vidoclens.student.runtime import load_runtime

        self.config = read_model(plan / "config.json", StudentConfig)
        self.prompt = (plan / "prompt.txt").read_text(encoding="utf-8")
        self.model, self.processor, self.runtime = load_runtime(
            root,
            self.config,
            adapter=checkpoint / "adapter",
            processor_path=checkpoint / "processor",
            seed=42,
        )
        self.modes = modes
        modes.record("student")

    def __call__(self, sample, path):
        from vidoclens.student.collator import StudentCollator
        from vidoclens.student.runtime import generate

        collator = StudentCollator(path.parent, self.processor, self.config, self.prompt)
        row = SimpleNamespace(
            question=sample.question, image_path=path.name, image_sha256=sample.image_sha256
        )
        with self.modes.use("student"):
            raw, _ = generate(self.model, collator(row), self.processor, self.config.max_new_tokens)
        answered = bool(raw.strip())
        return AnswerPrediction(
            qid=sample.question.qid,
            status="answered" if answered else "abstained",
            answer_raw=raw if answered else None,
        )


class LocalFallbackBackend:
    """``FallbackBackend`` for the frozen local teacher; one attempt, nothing leaves the host."""

    local = True
    fixture_only = False

    def __init__(self, root, teacher, modes):
        from vidoclens.teacher.local_qwen import validate_snapshot
        from vidoclens.verify import fallback

        directory = fallback.model_dir(root, teacher.model_id, teacher.model_revision)
        snapshot = root / FALLBACK_SNAPSHOT
        if sha256(snapshot) != teacher.snapshot_manifest_sha256:
            raise ValueError("snapshot manifest differs from frozen fallback")
        validate_snapshot(directory, snapshot, teacher)
        self.teacher, self.profile_sha256 = teacher, digest(teacher)
        self.generator = fallback.FallbackGenerator(directory, teacher)
        self.generator.backend._load()
        self.images, self.modes = {}, modes
        modes.record("fallback")

    def complete(self, request, *, timeout_seconds):
        from vidoclens.verify import fallback

        key = digest(request)
        question = request.sample.question
        try:
            text = fallback.prompt_text(
                self.teacher.input_mode,
                question.question_raw,
                request.ocr,
                max_ocr_tokens=self.teacher.max_ocr_tokens,
            )
        except LookupError:
            return FallbackReply(request_sha256=key, fixture_only=False, status="provider_error")
        with self.modes.use("fallback"):
            row = self.generator(self.images[request.sample.image_sha256], text)
        raw = row.get("raw_text", "")
        _, answer = fallback.classify(raw, row["outcome"] == "cap")
        return FallbackReply(
            request_sha256=key,
            fixture_only=False,
            status="completed",
            prediction=fallback.prediction(question.qid, row["outcome"], answer),
            raw_response_sha256=hashlib.sha256(raw.encode("utf-8")).hexdigest(),
            actual_cost_micro_usd=0,
        )


def build_pipeline(root: Path, ocr_python: Path, *, workdir=None):
    """Load order: OCR worker, fallback (default kernels), then student (frozen kernels)."""
    from vidoclens.serving.ocr_client import OcrWorkerClient
    from vidoclens.serving.pipeline import OnlinePipeline

    policy = frozen_policy(root)
    ocr = OcrWorkerClient(ocr_python, root, expected_hash=policy.identity.ocr_preprocessing_sha256)
    ocr.start()
    modes = TorchModes()
    backend = LocalFallbackBackend(root, policy.teacher, modes)
    student = StudentEngine(root, policy.plan, policy.checkpoint, modes)
    return OnlinePipeline(
        profile=policy.profile,
        routing=policy.routing,
        identity=policy.identity,
        ocr=ocr,
        student=student,
        backend=backend,
        workdir=workdir,
    )
