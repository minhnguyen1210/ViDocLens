# Configuration status

Executable configs are typed JSON or YAML read by a specific consumer:

| Config | Consumer |
|---|---|
| `student/phase3_gold_v*.json` | Phase 3 student plan (`StudentConfig`); copied into each frozen plan |
| `filtering/f1.yaml` | `python -m vidoclens.filtering` (`FilterConfig`) |
| `verifier/*.json` | Phase 5 verifier/fallback/routing selection rules, registered before metrics |
| `ood/*.json` | Reference OOD v1/v2 and the AI spot-check protocol (Phase 5) |
| `kie/synthetic_kie_v1.json` | Track B synthetic gold (ADR-P6-003); hash-bound, keep bytes exact |
| `final_suite/runner_v1.json` | Final-suite registration (ADR-P6-004) |
| `showcase/gallery_v1.json` | `python -m vidoclens.serving.gallery` — web precomputed gallery on new synthetic receipts (ADR-P6-005) |
| `teacher/*` | Historical Phase 2 OpenAI benchmark (ADR-P5-004); cache replay only |

The other YAML files (`base.yaml`, `data/`, `ocr/`, `student/qwen3_vl_2b.yaml`, `eval/`,
`experiments/`, `serving/`) are human-readable summaries; no code reads them. Real
serving settings live in `src/vidoclens/serving/api.py`, the routing freeze and
environment variables (`VIDOCLENS_SERVING_ROOT`, `VIDOCLENS_OCR_PYTHON`,
`VIDOCLENS_ACCESS_CODE_SHA256`, `VIDOCLENS_CORS_ORIGINS`,
`VIDOCLENS_RATE_LIMIT_PER_MINUTE`, `VIDOCLENS_DISABLE_DOCS`); the Gradio demo reads
`VIDOCLENS_API_BASE_URL` and `GRADIO_SERVER_NAME`.

Never invent resolved revisions, rights, prices or successful gate values to make a
config load. A registered config that already produced results is immutable; a change
is a new version.
