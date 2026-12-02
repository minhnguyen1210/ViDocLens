"""Bounded load / stability check against a running API (SOT §20.4 step 5, ADR-P6-005).

Sends ``--count`` requests (default 100) with fixed concurrency to ``/v1/vqa`` (and every
``--extract-every``-th request to ``/v1/extract``) using images the operator supplies. Use new
synthetic receipts only, never ReceiptVQA test or OOD images. The report covers transport and
runtime behaviour (status codes, error codes, latency, optional peak GPU memory); answers are
counted by status but never scored, so a run cannot be used to tune anything.

python -m vidoclens.serving.loadtest --base-url http://127.0.0.1:8080 \
    --images DIR --output artifacts/phase6/load_v1/report.json [--sample-gpu]
The access code, if the server needs one, is read from the environment variable named by
``--access-code-env`` (default VIDOCLENS_ACCESS_CODE) so it never appears in shell history.
"""

import argparse
import json
import os
import subprocess
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DEFAULT_QUESTIONS = ("Tổng tiền thanh toán là bao nhiêu?", "Ngày lập hóa đơn là ngày nào?")
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


def plan_requests(images, questions, count, extract_every=0):
    """Deterministic plan: cycle images and questions; every k-th request is Track B."""
    if not images or not questions or count < 1:
        raise ValueError("need at least one image, one question and a positive count")
    plan = []
    for i in range(count):
        kind = "extract" if extract_every and (i + 1) % extract_every == 0 else "vqa"
        plan.append(
            {
                "index": i,
                "kind": kind,
                "image": images[i % len(images)],
                "question": None if kind == "extract" else questions[i % len(questions)],
            }
        )
    return plan


def run_load(send, plan, concurrency, clock=time.perf_counter):
    """Run ``send(request) -> (status_code, body_or_None)`` with bounded concurrency."""
    if concurrency < 1:
        raise ValueError("concurrency must be positive")

    def one(request):
        start = clock()
        try:
            status, body = send(request)
            error = None
        except Exception as exc:  # transport failure is a result, not a crash
            status, body, error = None, None, type(exc).__name__
        row = {
            "index": request["index"],
            "kind": request["kind"],
            "status_code": status,
            "seconds": clock() - start,
            "transport_error": error,
        }
        if isinstance(body, dict):
            detail = body.get("detail")
            row["error_code"] = detail.get("code") if isinstance(detail, dict) else None
            row["response_status"] = body.get("status")
            row["reason"] = body.get("reason")
        return row

    start = clock()
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        rows = list(pool.map(one, plan))
    return rows, clock() - start


def _percentile(values, q):
    if not values:
        return None
    ordered = sorted(values)
    k = max(0, min(len(ordered) - 1, round(q * (len(ordered) - 1))))
    return ordered[k]


def summarize(rows, wall_seconds, *, concurrency, gpu_peak_mib=None):
    ok = [r["seconds"] for r in rows if r["status_code"] == 200]
    codes = Counter(str(r["status_code"]) for r in rows)
    server_errors = sum(1 for r in rows if (r["status_code"] or 0) >= 500)
    transport = sum(1 for r in rows if r["transport_error"])
    return {
        "protocol": "vidoclens_load_report_v1",
        "requests": len(rows),
        "concurrency": concurrency,
        "wall_seconds": wall_seconds,
        "status_codes": dict(sorted(codes.items())),
        "error_codes": dict(Counter(r.get("error_code") for r in rows if r.get("error_code"))),
        "response_status": dict(
            Counter(r.get("response_status") for r in rows if r.get("response_status"))
        ),
        "abstain_reasons": dict(
            Counter(r["reason"] for r in rows if r.get("response_status") == "abstained")
        ),
        "latency_ok_seconds": {
            "p50": _percentile(ok, 0.5),
            "p95": _percentile(ok, 0.95),
            "max": max(ok) if ok else None,
        },
        "server_errors": server_errors,
        "transport_errors": transport,
        "all_ok": len(ok) == len(rows),
        "gpu_peak_mib": gpu_peak_mib,
        "answers_scored": False,
    }


class GpuSampler:
    """Polls ``nvidia-smi`` for used memory; peak only, no per-process data."""

    def __init__(self, interval=2.0):
        self.interval, self.peak, self.stop_event = interval, None, threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self.stop_event.is_set():
            try:
                out = subprocess.run(
                    ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=True,
                ).stdout
                used = max(int(x) for x in out.split())
                self.peak = used if self.peak is None else max(self.peak, used)
            except (OSError, ValueError, subprocess.SubprocessError):
                pass
            self.stop_event.wait(self.interval)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.stop_event.set()
        self.thread.join(timeout=15)


def http_sender(base_url, access_code=None, timeout=300.0, client=None):
    import httpx

    client = client or httpx.Client(base_url=base_url, timeout=timeout)
    headers = {"X-Access-Code": access_code} if access_code else {}

    def send(request):
        path = Path(request["image"])
        files = {"image": (path.name, path.read_bytes(), IMAGE_TYPES[path.suffix.lower()])}
        if request["kind"] == "extract":
            response = client.post("/v1/extract", data={}, files=files, headers=headers)
        else:
            data = {"question": request["question"]}
            response = client.post("/v1/vqa", data=data, files=files, headers=headers)
        try:
            body = response.json()
        except ValueError:
            body = None
        return response.status_code, body

    return send


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--images", type=Path, required=True)
    parser.add_argument("--questions", type=Path, help="UTF-8 file, one question per line")
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=2)
    parser.add_argument("--extract-every", type=int, default=0)
    parser.add_argument("--access-code-env", default="VIDOCLENS_ACCESS_CODE")
    parser.add_argument("--timeout", type=float, default=300.0)
    parser.add_argument("--sample-gpu", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    images = sorted(p for p in args.images.iterdir() if p.suffix.lower() in IMAGE_TYPES)
    questions = (
        [q.strip() for q in args.questions.read_text(encoding="utf-8").splitlines() if q.strip()]
        if args.questions
        else list(DEFAULT_QUESTIONS)
    )
    plan = plan_requests(images, questions, args.count, args.extract_every)
    if args.output.exists():  # fail before sending anything; evidence is never overwritten
        raise FileExistsError(args.output)
    send = http_sender(args.base_url, os.environ.get(args.access_code_env), args.timeout)
    if args.sample_gpu:
        with GpuSampler() as sampler:
            rows, wall = run_load(send, plan, args.concurrency)
        peak = sampler.peak
    else:
        rows, wall = run_load(send, plan, args.concurrency)
        peak = None
    report = summarize(rows, wall, concurrency=args.concurrency, gpu_peak_mib=peak)
    report["base_url"] = args.base_url
    report["images"] = len(images)
    report["rows"] = rows
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({k: v for k, v in report.items() if k != "rows"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
