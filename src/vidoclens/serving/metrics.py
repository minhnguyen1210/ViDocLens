"""Internal runtime metrics and request log for the API (SOT §17.1 ``GET /metrics``, ADR-P6-006).

Prometheus text exposition 0.0.4 without a client dependency. Labels carry only route, HTTP
status, mode, outcome status and answer source; never questions, answers, images, client
addresses or access codes. The proxy allowlist does not forward ``/metrics`` (internal only).
"""

import json
import logging
import sys
import threading
import time
from bisect import bisect_left

ROUTES = ("/health/live", "/health/ready", "/metrics", "/v1/vqa", "/v1/extract")
INFERENCE_ROUTES = ("/v1/vqa", "/v1/extract")
BUCKETS = (0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 20.0, 45.0, 90.0, 180.0)
CONTENT_TYPE = "text/plain; version=0.0.4; charset=utf-8"
LOGGER = "vidoclens.serving.requests"


def route_label(path):
    """Unknown paths collapse to one label so scans cannot grow label cardinality."""
    return path if path in ROUTES else "other"


def _labels(pairs):
    return "{" + ",".join(f'{k}="{v}"' for k, v in pairs) + "}"


class Metrics:
    """Thread-safe counters and one latency histogram per inference route."""

    def __init__(self):
        self.lock = threading.Lock()
        self.requests = {}
        self.outcomes = {}
        self.fallback = {}
        self.stages = {}
        self.latency = {
            route: {"buckets": [0] * len(BUCKETS), "count": 0, "sum": 0.0}
            for route in INFERENCE_ROUTES
        }

    def observe_request(self, route, status, seconds):
        with self.lock:
            key = (route, str(status))
            self.requests[key] = self.requests.get(key, 0) + 1
            hist = self.latency.get(route)
            if hist is not None:
                index = bisect_left(BUCKETS, seconds)
                for i in range(index, len(BUCKETS)):
                    hist["buckets"][i] += 1
                hist["count"] += 1
                hist["sum"] += seconds

    def observe_outcome(
        self, route, mode, status, source=None, fallback_attempted=False, timings_ms=None
    ):
        with self.lock:
            key = (route, mode, status, source or "none")
            self.outcomes[key] = self.outcomes.get(key, 0) + 1
            if fallback_attempted:
                self.fallback[(route, mode)] = self.fallback.get((route, mode), 0) + 1
            for name, ms in (timings_ms or {}).items():
                # Track B keys are "<field>.<stage>"; the stage names are a fixed set in code.
                stage = (route, name.rsplit(".", 1)[-1])
                total, count = self.stages.get(stage, (0.0, 0))
                self.stages[stage] = (total + ms / 1000, count + 1)

    def render(self, *, ready, queue_active, queue_capacity):
        with self.lock:
            lines = [
                "# HELP vidoclens_ready 1 when the inference pipeline is loaded.",
                "# TYPE vidoclens_ready gauge",
                f"vidoclens_ready {int(bool(ready))}",
                "# HELP vidoclens_queue_active Inference jobs running or waiting.",
                "# TYPE vidoclens_queue_active gauge",
                f"vidoclens_queue_active {queue_active}",
                "# HELP vidoclens_queue_capacity Jobs accepted before 429 overloaded.",
                "# TYPE vidoclens_queue_capacity gauge",
                f"vidoclens_queue_capacity {queue_capacity}",
                "# HELP vidoclens_requests_total HTTP requests by route and status code.",
                "# TYPE vidoclens_requests_total counter",
            ]
            for (route, status), n in sorted(self.requests.items()):
                lines.append(
                    f"vidoclens_requests_total{_labels((('route', route), ('status', status)))} {n}"
                )
            lines += [
                "# HELP vidoclens_outcomes_total Inference results by mode, status and source.",
                "# TYPE vidoclens_outcomes_total counter",
            ]
            for (route, mode, status, source), n in sorted(self.outcomes.items()):
                pairs = (("route", route), ("mode", mode), ("status", status), ("source", source))
                lines.append(f"vidoclens_outcomes_total{_labels(pairs)} {n}")
            lines += [
                "# HELP vidoclens_fallback_attempted_total Requests that tried the fallback.",
                "# TYPE vidoclens_fallback_attempted_total counter",
            ]
            for (route, mode), n in sorted(self.fallback.items()):
                pairs = (("route", route), ("mode", mode))
                lines.append(f"vidoclens_fallback_attempted_total{_labels(pairs)} {n}")
            lines += [
                "# HELP vidoclens_stage_seconds Pipeline stage time (prepare, ocr, student, ...).",
                "# TYPE vidoclens_stage_seconds summary",
            ]
            for (route, stage), (total, count) in sorted(self.stages.items()):
                pairs = _labels((("route", route), ("stage", stage)))
                lines.append(f"vidoclens_stage_seconds_sum{pairs} {total:.6f}")
                lines.append(f"vidoclens_stage_seconds_count{pairs} {count}")
            lines += [
                "# HELP vidoclens_request_seconds Inference route latency, including queue wait.",
                "# TYPE vidoclens_request_seconds histogram",
            ]
            for route, hist in self.latency.items():
                for bound, n in zip(BUCKETS, hist["buckets"], strict=True):
                    pairs = (("route", route), ("le", f"{bound:g}"))
                    lines.append(f"vidoclens_request_seconds_bucket{_labels(pairs)} {n}")
                inf = _labels((("route", route), ("le", "+Inf")))
                lines.append(f"vidoclens_request_seconds_bucket{inf} {hist['count']}")
                route_only = _labels((("route", route),))
                lines.append(f"vidoclens_request_seconds_sum{route_only} {hist['sum']:.6f}")
                lines.append(f"vidoclens_request_seconds_count{route_only} {hist['count']}")
            return "\n".join(lines) + "\n"


class _JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps(record.msg, ensure_ascii=False, sort_keys=True)


def request_logger():
    """One JSON line per request on stderr; own handler so uvicorn config does not drop it."""
    logger = logging.getLogger(LOGGER)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(_JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


def log_request(logger, route, status, seconds, outcome=None):
    """``outcome``: request ID, mode, result status/source/reason codes and stage timings only."""
    logger.info(
        {
            "event": "http_request",
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "route": route,
            "status": status,
            "duration_ms": round(seconds * 1000, 1),
            **(outcome or {}),
        }
    )
