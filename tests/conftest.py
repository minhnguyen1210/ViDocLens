"""Fixtures use synthetic images only; no licensed receipt or external calls."""

import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from vidoclens.serving.api import Policy, create_app


@pytest.fixture
def client():
    # Fresh app per test: no shared rate-limit window, no env-configured model or access code.
    with TestClient(create_app(loader=None, policy=Policy(rate_per_minute=1000))) as test_client:
        yield test_client


@pytest.fixture
def png_bytes():
    stream = io.BytesIO()
    Image.new("RGB", (8, 8), color="white").save(stream, format="PNG")
    return stream.getvalue()
