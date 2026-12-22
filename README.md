# ViDocLens


Hệ thống hiểu biên lai tiếng Việt bằng VLM nhỏ, chưng cất qua nhãn có kiểm chứng OCR và cascade student → fallback VLM local (không gọi API trả phí; ADR-P5-004).

**Tài liệu chuẩn:** [SOURCE_OF_TRUTH.md](SOURCE_OF_TRUTH.md). Tài liệu này chốt phạm vi, kiến trúc, dữ liệu, phương pháp, thí nghiệm, tech stack, API, triển khai và lộ trình 8 phase. [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) được giữ nguyên làm ý tưởng gốc.

## Trạng thái hiện tại

Quy trình làm việc: [CONTRIBUTING](CONTRIBUTING.md) · [bảng phase/việc tiếp theo](docs/STATUS.md) · [CHANGELOG](CHANGELOG.md). Chủ dự án tự kết nối GitHub, commit và push thủ công. Các link data/artifacts trong báo cáo là evidence local, không đi kèm GitHub checkout.

**G0–G5 đã đạt local; Phase 6 đang làm** (serving thật, Track B; final suite đã seal và chấm một lần ngày 06/12/2026: test primary P2−P1-size +1,46 pp [+0,90; +1,90], L2 vẫn cao nhất trong các student ([kết quả](docs/PHASE6_FINAL_SUITE_RESULTS.md)); stack container GPU đã smoke, load 100 request, chạy bộ kết quả lưu sẵn và diễn tập rollback ngày 06/12/2026; chưa bật Funnel, chưa deploy public; [STATUS](docs/STATUS.md)). Phương án deploy đã chốt 01/12/2026 nhưng chưa triển khai: web client tĩnh miễn phí + inference trên PC qua Tailscale Funnel theo khung giờ ([ADR-P6-001](docs/DECISIONS.md), [SOT §20.5](SOURCE_OF_TRUTH.md#205-demo-công-khai-miễn-phí--adr-p6-001-01122026)). [Kết quả Phase 5](docs/PHASE5_RESULTS.md) · [Phase 4](docs/PHASE4_RESULTS.md). Phase3 train đủ ba seed G10, L2 dev mean strict EM46,00% so L134,38%; [kết quả Phase3](docs/PHASE3_RESULTS.md). Phase 2 chạy đủ pilot/baselines API trên 150 ảnh, 511 requests, chi phí theo usage 6,080008/20 USD; replay toàn bộ không thêm calls/spend. Benchmark chọn GPT-5.4 image+OCR (A3), dev strict EM 76,28%; đây là kết quả lịch sử: từ 30/11/2026 key đã hết hạn và bị xóa, fallback chuyển sang VLM local (ADR-P5-004). [Kết quả/gates](docs/STATUS.md), [báo cáo Phase 2](docs/PHASE2_RESULTS.md), [workflow](docs/PHASE2_WORKFLOW.md).

Phase 1 ingest đủ 9.500 ảnh; freeze containment 19.496 candidate pairs, giữ 4.527 ảnh train_fit và cách ly 2.873 ảnh. OCR 100/100, 260 parity fixtures và R1 training diagnostic đã có số. Đã kiểm tra chéo 38 dòng OCR và bắt đầu OOD với 3 ảnh có giấy phép/24 QA; AI reference theo ADR-021 không là human gold hoặc final benchmark. [Báo cáo Phase 1](docs/PHASE1_RESULTS.md), [OOD data card](docs/data/COMMONS_OOD_SEED_V1.md).

| Thành phần | Đã hoạt động |
|---|---|
| `python -m vidoclens doctor` | Chẩn đoán package và trạng thái foundation; không nạp GPU |
| `GET /health/live` | HTTP 200 |
| `GET /health/ready` | 503 `model_not_configured`/`model_loading` khi chưa nạp; 200 kèm hash các freeze khi pipeline thật đã nạp (ADR-P6-002) |
| `POST /v1/vqa` | Pipeline thật trên PC/WSL (OCR worker + student 2B + fallback 8B + `cascade()` đã freeze): 200 answered/abstained có evidence; 503 khi chưa nạp; 429 khi quá tải |
| `POST /v1/extract` | Track B: 4 trường (tên, địa chỉ, ngày, tổng tiền) với raw/normalized/evidence, một lượt OCR + 4 câu hỏi chuẩn (ADR-P6-003) |
| Contracts | Chặn nhãn trong teacher input, phân biệt abstention và answer, hỗ trợ đáp án nhiều phần |
| Audit annotations | `python -m vidoclens.data.audit_receiptvqa`; CRC, SHA-256, CSV/ID checks; không xuất QA |
| CSV loader | `python -m vidoclens.data.receiptvqa`; train/dev question-only; gold cần manifest riêng; test bị khóa |
| Metric CPU | Strict + compatible scorer, 260 parity cases; grouped bootstrap, multipart và bounded R1 |
| Pilot local Phase 0 (lịch sử) | Student GPU NF4 và OCR CPU trên 20 ảnh train, không gold; hash lock môi trường dùng tiếp cho các phase sau |
| Ingestion/dedup | Full decode/raw+pixel hash; rotation/crop/gradient candidates; frozen containment và gold plans |
| OCR Phase 1 | 100/100 ảnh G10 train, cache; R1 686 QA (oracle EM 58,02%, không phải student accuracy) |
| OOD seed / AI review | 3 ảnh/24 QA có rights và cross-source audit; 62 lượt local review/adjudication, human flags false |
| Teacher Phase 2 (lịch sử) | Responses thật, permission gates, cache/ledger/retry, Batch offline, evaluator và role freeze; G2 đạt; replay cache không cần key; không còn live API |
| Fallback local Phase 5 | `python -m vidoclens.verify.fallback`: Qwen3-VL-8B image+OCR NF4 chọn theo rule đăng ký trước (dev_select strict EM 61,71% so P2 42,94%), đã freeze |
| Student Phase 3 | Gold-only G10/QLoRA, checkpoint/resume/reload, L1 + L2 ba seed; G3 audit 9/9 đạt; serving dùng student P2 seed42 step191 của Phase 4 (cùng base/profile) |
| Phase4 | **G4 pass 10/10 local**; 9 matched runs, 12 results, human review thật; [báo cáo](docs/PHASE4_RESULTS.md) |
| Phase5 | **G5 pass 5/5 local**: verifier v2 `open-tau-010`, routing ngưỡng 1.0 (target không đạt), cascade local có kiểm chứng, reference OOD v2 2.014 QA (spot-check AI, ADR-P5-007), final suite preregister ở G5 (đang chạy ở Phase 6); [báo cáo](docs/PHASE5_RESULTS.md) |
| Phase6 serving | API nạp đúng các freeze G5 (ADR-P6-002); smoke GPU dev_calibrate khớp 30/30 OCR/student/fallback/routing, VRAM 9,13 GiB; mặc định `cascade`, mã truy cập/CORS/rate limit (ADR-P6-003); web client `web/` (hỏi đáp + trích xuất) kiểm local; Track B 201 tài liệu tổng hợp (exact: ngày 90%, tổng tiền 54%, tên 29%, địa chỉ 0,5%); final suite `final_suite_v1` trên test/OOD đã seal và chấm (ADR-P6-004, 06/12/2026): test EM P2 44,27%, P1-size 42,81%, L2 46,89%, teacher-all 60,60%, P4 32,92% ở coverage 50,83% ([kết quả](docs/PHASE6_FINAL_SUITE_RESULTS.md)); image GPU + compose + proxy `infra/docker`, công cụ release/backup/load và ảnh bộ lưu sẵn (ADR-P6-005); stack container đã smoke GPU 06/12/2026 (khớp 30/30 với venv WSL, route qua proxy đúng) và load 100 request đạt (100/100 HTTP 200, p95 32,3 s); bộ kết quả lưu sẵn 18 câu đã chạy, diễn tập rollback GPU đạt; log JSON + `/metrics` nội bộ (ADR-P6-006) kiểm trên GPU; chưa bật Funnel |
| Kiểm tra | Phase 5 đã push (`bcbc53b`), GitHub CI pass. Phase 6 (serving, Track B, runner final suite) đã push `1e39233`, GitHub CI `foundation-ci` pass. Phần ADR-P6-005 đã push `d994f7d`, GitHub CI pass; số cụ thể ở STATUS |

Phase 3 dùng config JSON được kiểm bằng Pydantic và đóng băng trong plan; [workflow](docs/PHASE3_WORKFLOW.md) ghi lệnh thực tế. Các YAML trong `configs/` (trừ `filtering/f1.yaml` và teacher Phase 2) là bản tóm tắt thiết kế, code không đọc; các run thật dùng JSON đăng ký trước. Python 3.11.14 Linux/WSL2 đã chạy backward/smoke; G3 đã đạt đủ resume/reload và baselines ba seed; [model card](docs/MODEL_CARD.md). API model backend đã chạy thật trong WSL (ADR-P6-002, smoke ở STATUS). Docker, NVIDIA Container Toolkit và Tailscale đã cài trong WSL; image serving GPU `infra/docker` (ADR-P6-005) đã smoke GPU, load test và diễn tập rollback trong container ngày 06/12/2026; Gradio chưa chạy xác minh.

## Chạy foundation trên Windows

Nếu chưa có môi trường riêng:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[serve,dev]"
```

Kiểm tra và chạy API:

```powershell
.\.venv\Scripts\python.exe -m vidoclens doctor
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m uvicorn vidoclens.serving.api:app --host 127.0.0.1 --port 8000
```

Mở [API docs local](http://127.0.0.1:8000/docs). API chỉ bind loopback. Không cần API key, không tải trọng số và không gọi dịch vụ trả phí khi khởi động. Trên Windows `/health/ready` trả 503 `model_not_configured`; inference thật chạy trong WSL với lệnh ở [STATUS](docs/STATUS.md).

Trên Linux/WSL2 dùng `.venv/bin/python` thay cho `.\.venv\Scripts\python.exe`. Khi được phép thực thi phần GPU của Phase 0, cài PyTorch/OCR trong môi trường ML riêng; core package không kéo toàn bộ GPU stack.

## Demo và container tùy chọn

Cài `.[demo]` vào cùng venv, giữ API chạy ở terminal khác rồi chạy `python app/demo.py`. Gradio chỉ hiển thị readiness. Theo ADR-P6-001, Gradio là client local tùy chọn; demo công khai Phase 6 là web client tĩnh `web/` (đã có, chưa deploy).

Nếu máy đã có Docker:

```shell
docker compose up --build
```

Để chạy thêm demo:

```shell
docker compose --profile demo up --build
```

Đây là container **CPU foundation**. Healthcheck container kiểm tra process sống, không chứng nhận model sẵn sàng. GPU image, mã truy cập, reverse proxy local, Tailscale Funnel (HTTPS) và monitoring thuộc Phase 6 (ADR-P6-001).

## Kế hoạch demo công khai (ADR-P6-001, chưa triển khai)

| Lớp | Lựa chọn |
|---|---|
| Link cố định | Web client tĩnh trên Cloudflare Pages hoặc GitHub Pages, miễn phí, không thẻ |
| Inference | Docker Compose GPU trên PC (WSL2, RTX 3060), `infra/docker`: API + OCR + student + fallback local trong một image, proxy Caddy |
| Đường vào | Tailscale Funnel (HTTPS `*.ts.net`), PC bật theo khung giờ, không 24/7 |
| Bảo vệ | Mã truy cập, CORS, rate limit, giới hạn upload, không lưu ảnh |
| Khi PC tắt | Trang báo offline + kết quả lưu sẵn trên ảnh tổng hợp, ghi rõ không phải inference trực tiếp |

## Các phần của dự án

| Đường dẫn | Vai trò |
|---|---|
| `src/vidoclens/` | Modules data, OCR, teacher, filtering, student, verify, eval, serving |
| `configs/`, `prompts/`, `schemas/` | Cấu hình, prompt có phiên bản, schema sinh từ Pydantic |
| `app/`, `infra/` | Demo Gradio local; locks, script cài runtime và stack GPU `infra/docker`; `web/` là client tĩnh công khai (ảnh bộ lưu sẵn là hóa đơn tổng hợp mới) |
| `tests/`, `.github/workflows/` | Kiểm thử và CI CPU |
| `data/`, `cache/`, `artifacts/` | Dữ liệu, cache, weights và run outputs; payload không commit |
| `reports/`, `notebooks/` | Bảng/biểu đồ và phân tích |
| `docs/` | Tiến độ, ADR, khảo sát, cards, test plan và runbooks |

Các điểm bắt đầu: [tiến độ](docs/STATUS.md), [quyết định](docs/DECISIONS.md), [khảo sát](docs/LITERATURE.md), [access register](docs/DATA_ACCESS_REGISTER.md), [dự toán](docs/PHASE0_BUDGET.md), [test plan](docs/TEST_PLAN.md), [release checklist](docs/RELEASE_CHECKLIST.md), [runbook final suite](docs/runbooks/FINAL_SUITE.md).

## Nguyên tắc triển khai

- Không đưa test/OOD hoặc nhãn ẩn vào training, teacher prompts hay bước chọn threshold.
- OCR support không đồng nghĩa câu trả lời đúng câu hỏi; không fuzzy sửa chữ số.
- Chỉ local: không provider external, ngân sách API bằng 0; fallback là VLM open-weight trên cùng GPU (ADR-P5-004).
- Dataset, model, output teacher và code có quyền sử dụng/phát hành riêng; chưa chọn license code để public.
- Thay đổi thiết kế cập nhật SOT và ADR; kết quả thực nghiệm phải có manifest tái lập.

Phase 2 đã hoàn tất **G2** với predictions/metrics/cost/replay/role freeze thật. CLI teacher giữ để replay/tái lập; không còn key và không chạy live (ADR-P5-004). [Workflow](docs/PHASE2_WORKFLOW.md), [kết quả](docs/PHASE2_RESULTS.md), [STATUS](docs/STATUS.md). Phase 3 student training đã đạt G3; [workflow](docs/PHASE3_WORKFLOW.md) và [báo cáo](docs/PHASE3_RESULTS.md); chủ dự án tự commit/push các thay đổi local.

Phase 4 hoàn tất local theo ADR-P4-003 trên nền G3: [protocol](SOURCE_OF_TRUTH.md#116-tích-hợp-và-thực-thi-phase-4--adr-p4-003), [runbook](docs/PHASE4_EXECUTION.md), [kết quả](docs/PHASE4_RESULTS.md). Phase 5 hoàn tất local (G5 30/11/2026): verifier v2 `open-tau-010`, fallback local Qwen3-VL-8B image+OCR (ADR-P5-004), routing ngưỡng 1.0 (target không đạt, ADR-P5-005), reference OOD v2 với spot-check do AI theo chỉ dẫn owner (ADR-P5-006/007) và final suite đã preregister ở G5. Phase 6 nạp đúng các freeze này vào API (ADR-P6-002); final suite chạy theo phiên từ 01/12/2026 (ADR-P6-004), seal và chấm ngày 06/12/2026 ([kết quả](docs/PHASE6_FINAL_SUITE_RESULTS.md)). Xem [workflow PC](docs/PHASE5_PC_WORKFLOW.md) và [STATUS](docs/STATUS.md).
