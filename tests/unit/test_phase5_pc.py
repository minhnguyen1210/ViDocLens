"""Bridge boundaries, synthetic only; no model or paid calls."""

import hashlib
from types import SimpleNamespace

import pytest
from pydantic import ValidationError
from test_silver_workflow import source as source
from test_verifier import pool, value

from vidoclens.contracts.verification import VerifierConfig
from vidoclens.verify import pc
from vidoclens.verify.integrity import historical_match


def test_line_endings_never_hide_content_edits():
    expected = hashlib.sha256(b"a\r\nb\r\n").hexdigest()
    assert historical_match(b"a\nb\n", expected) == "line_endings_only"
    with pytest.raises(ValueError):
        historical_match(b"a\nc\n", expected)


def test_verifier_cannot_exceed_sot_three_lines():
    assert VerifierConfig().max_lines == 3
    with pytest.raises(ValidationError):
        VerifierConfig(max_lines=4)


def test_export_population_and_raw_answer_boundaries():
    v = value()
    p = pool([v])
    row = dict(
        qid=v.prediction.qid,
        document_id=v.sample.question.document_id,
        status="answered",
        answer_raw="001.000",
        seconds=0.25,
    )
    obs = pc.observations([row], p)
    assert obs[0].prediction.answer_raw == "001.000"
    assert obs[0].latency_ms == 250
    for rows in ([], [row, row], [row | {"qid": "foreign"}], [row | {"document_id": "foreign"}]):
        with pytest.raises(ValueError):
            pc.observations(rows, p)


def test_calibration_stops_before_any_model_or_output(tmp_path, monkeypatch):
    monkeypatch.setattr(pc, "context", lambda root: (None, None, None, SimpleNamespace(), None))
    output = tmp_path / "out"
    with pytest.raises(PermissionError, match="frozen"):
        pc.infer(tmp_path, output, "dev_calibrate")
    assert not output.exists()


def test_inherited_cohort_requires_exact_groups(source, tmp_path):
    import json

    from vidoclens.verify.pool import make_pool

    original = make_pool(*source, "dev_select")
    sample = original.samples[0]
    path = tmp_path / "cohort.json"
    data = dict(
        protocol="phase3_dev_v1",
        test_or_ood_used=False,
        qids=[sample.question.qid],
        groups={sample.question.qid: sample.duplicate_group_id},
    )
    path.write_text(json.dumps(data), encoding="utf-8")
    selected = make_pool(*source, "dev_select", cohort=path)
    assert selected.samples == original.samples and selected.cohort_sha256
    data["groups"][sample.question.qid] = "foreign"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="cohort"):
        make_pool(*source, "dev_select", cohort=path)


@pytest.mark.parametrize("fail", [False, True])
def test_inference_bridge_calls_runtime_and_keeps_partial_incomplete(tmp_path, monkeypatch, fail):
    import io
    import sys
    import zipfile

    from PIL import Image
    from test_verifier import profile

    from vidoclens.contracts.student import StudentConfig
    from vidoclens.filtering.io import write_model
    from vidoclens.student import collator, runtime

    image = io.BytesIO()
    Image.new("RGB", (8, 8), "white").save(image, format="PNG")
    payload = image.getvalue()
    v = value()
    sample = v.sample.model_copy(update={"image_sha256": hashlib.sha256(payload).hexdigest()})
    p = pool([v]).model_copy(update={"samples": (sample,)})
    binding = profile().binding.model_copy(update={"fixture_only": False})
    plan = tmp_path / "plan"
    plan.mkdir()
    write_model(plan / "config.json", StudentConfig())
    (plan / "prompt.txt").write_text("synthetic test", encoding="utf-8")
    checkpoint = tmp_path / "checkpoint"
    monkeypatch.setattr(pc, "context", lambda root: (None, plan, checkpoint, binding, None))
    monkeypatch.setattr(pc, "pool_for", lambda *a: p)
    archive = tmp_path / "data/raw/receiptvqa/rotated_images.zip"
    archive.parent.mkdir(parents=True)
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr(sample.question.filename, payload)
    monkeypatch.setitem(
        sys.modules, "torch", SimpleNamespace(cuda=SimpleNamespace(synchronize=lambda: None))
    )
    called = []

    def load(root, config, **kwargs):
        called.append(kwargs)
        return object(), object(), {"synthetic_test": True}

    def generate(*args):
        if fail:
            raise RuntimeError("synthetic failure")
        return "001.000", [1, 2]

    class Collator:
        def __init__(self, *args):
            pass

        def __call__(self, row):
            assert row.question == sample.question
            assert (tmp_path / row.image_path).read_bytes() == payload
            return object()

    monkeypatch.setattr(runtime, "load_runtime", load)
    monkeypatch.setattr(runtime, "generate", generate)
    monkeypatch.setattr(collator, "StudentCollator", Collator)
    fake_pc = tmp_path / "src/vidoclens/verify/pc.py"
    fake_pc.parent.mkdir(parents=True)
    fake_pc.write_text("# synthetic test source", encoding="utf-8")
    monkeypatch.setattr(pc, "__file__", str(fake_pc))
    for name in ("runtime.py", "collator.py"):
        source_file = tmp_path / "src/vidoclens/student" / name
        source_file.parent.mkdir(parents=True, exist_ok=True)
        source_file.write_text("# synthetic test source", encoding="utf-8")
    output = tmp_path / "out"
    if fail:
        with pytest.raises(RuntimeError, match="synthetic"):
            pc.infer(tmp_path, output, "dev_select")
        assert not (output / "manifest.json").exists()
    else:
        result = pc.infer(tmp_path, output, "dev_select")
        assert result.observations[0].prediction.answer_raw == "001.000"
        assert (output / "manifest.json").exists()
    assert called[0]["adapter"] == checkpoint / "adapter"
    assert called[0]["processor_path"] == checkpoint / "processor"
