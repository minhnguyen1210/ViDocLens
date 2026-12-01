# Test boundaries

Run `python -m pytest -q` with the `serve,dev` extras installed. Fixtures are synthetic;
no test reads ReceiptVQA test gold, OOD references, real images or model weights, and
none calls a paid API.

Coverage by phase:

- Foundation/API: liveness/readiness, upload validation, external-processing policy,
  contract invariants, 503 `model_not_ready` when no model is configured.
- Phase 1: strict/compatible metrics, multipart/ANLS edge cases, split/duplicate
  containment, OCR cache integrity, grouped bootstrap, gold visibility, AI provenance.
- Phase 2 (historical): budget/retry accounting and provider/Batch fixtures.
- Phase 3: loss masking, checkpoint/resume, selection policy, continuation provenance.
- Phase 4: F0/F1 evidence rules, fail-closed scope, replay integrity, local teacher
  parsing, blind review, fairness-checked 12-run comparison.
- Phase 5: verifier v2, local fallback, cascade/routing, OOD reference and AI spot-check.
- Phase 6: serving pipeline/API protection/OCR worker (`test_serving.py`), Track B
  (`test_kie.py`), final-suite access locks, seal and sessions (`test_final_suite.py`).

GPU, human and real-data evidence is separate and tracked in
[STATUS](../docs/STATUS.md); CPU tests do not certify accuracy or GPU compatibility.
Repository workflow tests use an isolated temporary Git repository and never stage or
commit in the project repo.
