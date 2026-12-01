# Deployment boundary

The root Dockerfile and Compose file provide a CPU foundation service bound to
localhost. They are not a GPU deployment and load no model. Keep one inference worker
per RTX 3060; multiple web workers must not independently load copies of the models.

Target chosen by ADR-P6-001 (SOT §20.5): a GPU Compose stack on the owner's PC (WSL2,
RTX 3060) with `api`, `ocr` and a local reverse proxy, exposed on a schedule through
Tailscale Funnel; the public client is the static page under `web/` on Cloudflare Pages
or GitHub Pages. No always-on service, paid host or credit card is assumed.

Status 01/12/2026: `scripts/install_wsl_runtime.sh` installed Docker Engine, the NVIDIA
Container Toolkit and Tailscale in WSL (GPU visible inside containers; Tailscale logged
in with HTTPS and Funnel permission). The GPU images, compose file and proxy config are
not written yet; they are added here only after they run on the PC. Until then the real
API runs directly in the WSL ML venv (command in docs/STATUS.md).

`requirements/` holds the hash locks verified in Phase 0 (ADR-018) for the ML and OCR
environments.
