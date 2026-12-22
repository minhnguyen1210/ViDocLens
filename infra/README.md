# Deployment boundary

The root Dockerfile and Compose file provide a CPU foundation service bound to
localhost. They are not a GPU deployment and load no model. Keep one inference worker
per RTX 3060; multiple web workers must not independently load copies of the models.

Target chosen by ADR-P6-001 (SOT §20.5) and packaged by ADR-P6-005: a GPU Compose stack on
the owner's PC (WSL2, RTX 3060) exposed on a schedule through Tailscale Funnel; the public
client is the static page under `web/` on Cloudflare Pages or GitHub Pages. No always-on
service, paid host or credit card is assumed.

`docker/` (ADR-P6-005):

- `gpu.Dockerfile` — image `vidoclens-serving`: Python 3.11.14 plus the ML and OCR virtual
  environments built from the Phase 0 hash locks in `requirements/`. Code, freezes and
  weights are not copied; the repository is mounted read-only at `/srv/vidoclens`. PaddleOCR
  runs as the stdio worker child of the API inside the same container (the code path the
  ADR-P6-002 smoke verified), so there is no separate `ocr` container.
- `compose.gpu.yml` — `api` (GPU, uid 1000, read-only root, tmpfs `/tmp`, no capabilities,
  no published port) and `proxy` (Caddy, only `127.0.0.1:8080`).
- `Caddyfile` — health and inference routes only, 11 MB body limit, 180 s upstream wait,
  no access log; `/docs` and `/openapi.json` never pass.

`compose.gpu.yml` mounts tracked code from `VIDOCLENS_CODE_DIR` (default: this checkout; for a
rollback, a `git archive` export of the older commit with empty `artifacts/` and `data/` mount
points) and always mounts `artifacts/` and `data/` read-only from the main checkout.

Status 02/12/2026: image built and checked on CPU (package parity with the locks, OCR parity
with the WSL venv, proxy/auth/CORS behaviour without a model, serving identity identical for
this checkout and an exported `1e39233` in the rollback layout). Status 06/12/2026: **run on the
GPU** after the final suite was sealed: in-container parity smoke (30/30 with the WSL venv), proxy
route checks, 100-request load, the precomputed gallery and a rollback drill to `d994f7d` and
back all passed. Keep a WSL session open while the stack runs: WSL stops the distro, and Docker
with it, when no session is left. Funnel is not enabled yet. Commands and results are in
`docs/runbooks/DEPLOYMENT.md`.

`scripts/install_wsl_runtime.sh` installed Docker Engine, the NVIDIA Container Toolkit and
Tailscale in WSL on 01/12/2026 (GPU visible inside containers; Tailscale logged in with HTTPS
and Funnel permission).
