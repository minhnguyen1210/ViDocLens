# GPU serving image (ADR-P6-005). It holds only interpreters and the two hash-locked
# environments verified in Phase 0 (ML: torch cu126/transformers/bitsandbytes; OCR: Paddle CPU).
# Code, freezes and weights are NOT copied: compose mounts the repository read-only at
# /srv/vidoclens, so the container runs exactly the commit and artifacts named in release.json.
# Build from the repository root:
#   docker build -f infra/docker/gpu.Dockerfile -t vidoclens-serving:<tag> .
# Base images pinned by digest (resolved 02/12/2026).
FROM ghcr.io/astral-sh/uv:0.9.6@sha256:4b96ee9429583983fd172c33a02ecac5242d63fb46bc27804748e38c1cc9ad0d AS uv

FROM ubuntu:24.04@sha256:562111b88caa79c71391c0c4d3c2114a7d5c35915c20561fd893cb1e07929e6b
ENV DEBIAN_FRONTEND=noninteractive
# libgomp1: Paddle/torch OpenMP; libgl1 + libglib2.0-0: opencv-contrib-python in the OCR lock.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates libgomp1 libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=uv /uv /usr/local/bin/uv
# Large CUDA wheels (cuDNN ~674 MiB) time out at uv's default 30 s on a home link.
ENV UV_PYTHON_INSTALL_DIR=/opt/python UV_NO_CACHE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=automatic \
    UV_HTTP_TIMEOUT=600 UV_CONCURRENT_DOWNLOADS=4
# Same interpreter as the WSL venvs used for G5 freezes and the final suite.
RUN uv python install 3.11.14
COPY infra/requirements/phase0-ml-linux-py311.lock infra/requirements/phase0-ocr-linux-py311.lock /opt/locks/
RUN uv venv --python 3.11.14 /opt/venvs/ml \
    && uv pip sync --python /opt/venvs/ml/bin/python --index-strategy unsafe-best-match \
       --require-hashes /opt/locks/phase0-ml-linux-py311.lock
RUN uv venv --python 3.11.14 /opt/venvs/ocr \
    && uv pip sync --python /opt/venvs/ocr/bin/python --require-hashes \
       /opt/locks/phase0-ocr-linux-py311.lock
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HOME=/tmp \
    PYTHONPATH=/srv/vidoclens/src \
    VIDOCLENS_SERVING_ROOT=/srv/vidoclens \
    VIDOCLENS_OCR_PYTHON=/opt/venvs/ocr/bin/python \
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
WORKDIR /srv/vidoclens
USER 1000:1000
EXPOSE 8000
CMD ["/opt/venvs/ml/bin/python", "-m", "uvicorn", "vidoclens.serving.api:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
