# Trạng thái ViDocLens

Cập nhật 01/12/2026. **G0–G5 đạt local**; Phase 6 đang làm, Phase 7 chưa làm. SOT v1.22 / ADR-P6-004. [Kết quả Phase 5](PHASE5_RESULTS.md).
Không có release, final suite chưa chạy, chưa deploy. API đã chạy inference thật trên PC/WSL khi được cấu hình.

**01/12 — serving thật (ADR-P6-002):** `/v1/vqa` gọi pipeline thật (OCR worker venv OCR + student 2B +
fallback 8B + `cascade()` đã freeze, không sửa file trong implementation hash). Smoke GPU
`artifacts/phase6/serving_smoke_v1` trên 30 QA dev_calibrate (không đọc gold): OCR 6/6 tài liệu, student 30/30,
fallback 30/30 trùng run đã freeze; cascade end-to-end 30/30 trùng replay routing (18 answered/12 abstained);
VRAM đỉnh 9,13 GiB khi nạp cả hai model; nạp 273 s; p50/p95 11,5/14,8 s (OCR CPU chiếm phần lớn).
API smoke `artifacts/phase6/api_smoke_v1`: readiness 503 `model_loading` → 200; cascade/local 200; external 403.
Đây là kiểm chứng kỹ thuật trên partition đã dùng để chọn, không phải số chính xác.

**01/12 — ADR-P6-003 (owner ủy quyền chọn):** mặc định `cascade`; API có mã truy cập/CORS/rate limit/tắt docs; web client
tĩnh `web/` đã kiểm trên trình duyệt với API FIXTURE (sai mã → 401, CORS, overlay, offline, mobile 375 px không tràn).
Track B dùng bộ hóa đơn tổng hợp mới làm gold. Docker 29.10.1, NVIDIA Container Toolkit 1.20.2 và Tailscale
1.104.7 đã cài trong WSL ngày 01/12, chạy với quyền root vì tài khoản `vidoclens` bị khóa mật khẩu và không
thuộc nhóm sudo. `docker run --gpus all` thấy RTX 3060 mà không cần sudo. Tailscale đã đăng nhập, online với tên `vidoclens.tailc14637.ts.net`; đã có chứng chỉ HTTPS và quyền Funnel (Funnel chưa bật).

**Cách chạy (WSL, repo root):** `PYTHONPATH=src VIDOCLENS_SERVING_ROOT=$PWD
VIDOCLENS_OCR_PYTHON=/home/vidoclens/.venvs/vidoclens-ocr-repro/bin/python
/home/vidoclens/.venvs/vidoclens-ml-repro/bin/python -m uvicorn vidoclens.serving.api:app --host 127.0.0.1
--port 8000 --workers 1`; chờ `GET /health/ready` = 200 (~4–5 phút). Smoke lặp lại: `python -m
vidoclens.serving.smoke --ocr-python … --output artifacts/phase6/<run mới>`.

**01/12 — chốt phương án deploy (ADR-P6-001, SOT §20.5):** theo chỉ dẫn owner (miễn phí, không thêm thẻ,
không bắt buộc bật PC 24/7): web client tĩnh `web/` trên Cloudflare Pages hoặc GitHub Pages làm link cố
định; inference thật bằng Docker Compose GPU trên PC (WSL2, RTX 3060), đưa ra ngoài qua Tailscale Funnel
(HTTPS `*.ts.net`) theo khung giờ; mã truy cập + CORS + rate limit; PC tắt thì trang hiện offline và kết
quả lưu sẵn trên ảnh tổng hợp mới (ghi rõ không phải inference trực tiếp). Tại ngày chốt đây chỉ là quyết
định tài liệu; tiến độ triển khai ở các dòng P6 trong bảng.

**30/11 — G5 đạt local (ADR-P5-007):** theo chỉ dẫn owner, assistant tự chấm spot-check OOD theo quy
trình đăng ký trước `configs/ood/ai_spot_check_v1.json` (đọc blind, hash bài đọc trước khi hiện tham
chiếu, phân xử trên pixel). Bài chấm ghi `reviewer_type=ai`, **không phải human review**, không đứng
tên owner; owner duyệt gửi ảnh CORD/SROIE trong gói kiểm tới Anthropic chỉ cho việc này. v1: lát A đạt,
lát B bị loại (7,94%) do luật dựng tham chiếu → owner chọn v2 (`configs/ood/reference_ood_v2.json`, chỉ
sửa luật lát B). v2: cả hai lát đạt; curate → preregister → audit G5 **5/5**.

**30/11 — trước đó:** verifier v2 `open-tau-010` (owner review 97 QA), fallback local Qwen3-VL-8B
image+OCR (ADR-P5-004, key OpenAI hết hạn, owner chọn miễn phí), routing ngưỡng 1.0 (không điểm nào đạt
target, owner freeze kèm hạn chế, ADR-P5-005). Chi tiết snapshot trước ở [STATUS_HISTORY](STATUS_HISTORY.md).

| Phase/task | State | Evidence / bước tiếp |
|---|---|---|
| 0–2 | done | Environment, split, evaluator, API baseline; reports lịch sử |
| 3 | done | G3 9/9; ba seed G10; không retrain |
| 4 | done | G4 10/10; artifacts/report giữ nguyên |
| P5-001 tích hợp tooling | done local | c2540fd nhập chọn lọc lên main f91c2df |
| P5-002 cohort/export/inference | done local | Export 666 observations; GPU smoke tái tạo 666/666 answers + token IDs |
| P5-003 verifier/freeze | done local | Owner review 97 QA; freeze `open-tau-010` ở `verifier_freeze_v2` (profile `a6c7b854…0d08`) |
| P5-004a fallback local | done local | `q8b-image-ocr` (61,71% > P2 42,94%), freeze `fallback_freeze_v1` |
| P5-004 calibration/cascade | done local (target **không đạt**) | Ngưỡng 1.0, freeze `routing_freeze_v1`; serving nạp ở P6-001 |
| P5-005 OOD/final manifest/G5 | **done local** | OOD v2 2.014 QA/446 tài liệu; spot-check AI 404 mẫu; `final_suite_plan.json` (`1e0e8758…`); `g5_audit.json` (`b21470bb…`) 5/5 |
| P6-000 quyết định deploy | done (tài liệu) | ADR-P6-001 + SOT §20.5; chưa deploy công khai |
| P6-001 serving thật bọc freeze | done local | ADR-P6-002; smoke GPU 30/30 khớp OCR/student/fallback/routing, VRAM 9,13 GiB; API smoke uvicorn 200/503/403 |
| P6-002 quyết định còn mở | done (tài liệu) | ADR-P6-003: mặc định `cascade`; mã truy cập/CORS/rate limit; Track B gold = hóa đơn tổng hợp mới; final suite chạy một lần trước demo công khai |
| P6-003 bảo vệ API | done local | `X-Access-Code` (hash trong env), rate limit 12/phút, CORS allowlist, tắt `/docs`; test 30/30 |
| P6-004 web client `web/` | done local | HTML/JS tĩnh: readiness, upload, overlay evidence, offline + bộ lưu sẵn (đang rỗng); kiểm trên trình duyệt với API FIXTURE |
| P6-005 Docker GPU + Funnel | in_progress | Runtime đã cài (Docker 29.10.1, toolkit 1.20.2, Tailscale 1.104.7); GPU trong container OK; Tailscale online `vidoclens.tailc14637.ts.net`, đã có HTTPS và quyền Funnel (chưa bật Funnel); chưa viết image/compose |
| P6-006 Track B | done local | 201 tài liệu tổng hợp; exact tên 28,9%, địa chỉ 0,5%, ngày 90,0%, tổng tiền 53,7%; selective 84/13/92/92%; document exact 0% (chi tiết [data card](data/KIE_SYNTHETIC_V1.md)) |
| P6-007 runner final suite | done local (chưa chạy thật) | ADR-P6-004, `configs/final_suite/runner_v1.json`; `check` khớp mọi hash + 12 checkpoint; pilot dev_select cả 12 hệ thống × 12 QA trùng lịch sử 12/12 (`final_suite_pilot_v5`, step 96/191 đúng G4), teacher 12/12; chia phiên `--hours` (pilot v3 dừng 4/12 rồi chạy tiếp, 12/12; pilot v4 chạy trọn tới seal, 6 phiên niêm phong, dẫn xuất 12/12); [runbook](runbooks/FINAL_SUITE.md) khoảng 10–12 phiên × 3,5 giờ; chờ grant |
| 6 (còn lại) | in_progress | Chạy final suite một lần (grant + khoảng 10–12 phiên 3,5 giờ), bộ kết quả lưu sẵn, load 100 request, backup/rollback, deploy Pages + Funnel |
| 7 | planned | Báo cáo, data/model card hoàn chỉnh, gói tái lập |

## G5 audit (`artifacts/phase5/g5_v1/g5_audit.json`, `phase5_g5_audit_v1`)

| Tiêu chí SOT §22 | Kết quả | Bằng chứng |
|---|---|---|
| Không sửa digit bằng fuzzy | pass | snap dev_select 17 / dev_calibrate 22, digit edit 0 / 0 |
| External gates được kiểm thử | pass | JUnit `failure_tests_v2.xml` 53/53 (`test_cascade`, `test_api`, `test_fallback_local`), `8170b983…` |
| Teacher cũng được verify | pass | teacher-all thô 1.299 answered → qua verifier 683; điểm chọn = teacher-verified |
| Cùng operating point cho test | pass | verifier/routing hash khớp freeze; `min_local_score=1.0`; 950 ảnh test; `execution_enabled=false` |
| Không tune trên OOD/test | pass | routing chọn trên dev_calibrate; OOD v2 đăng ký trước, 0 lượt model trên OOD |

Hạn chế ghi trong audit: routing không đạt target (ADR-P5-005); OOD là reference set với spot-check AI,
không phải human review hay hóa đơn tiếng Việt thật do người gán (ADR-P5-006/007); audit replay artifacts,
không phải CI, không chứng nhận kết quả test.

## OOD reference v2 (ADR-P5-006/007, chưa có model nào chạy trên OOD)

| Lát | Tài liệu | QA | Trả lời được | Mẫu kiểm | Đúng / sai / không chắc | Tỷ lệ gắn cờ (Wilson 95% trên) |
|---|---:|---:|---:|---:|---|---|
| A `synthetic_vi_receipt` (dùng lại nguyên byte v1) | 199 | 1.174 | 1.076 | 235 | 233 / 0 / 2 | 0,85% (3,05%) → đạt |
| B `public_real_cross_lingual` (luật v2) | 247 (CORD 97, SROIE 150) | 844 | 844 | 169 | 167 / 0 / 2 | 1,18% (4,21%) → đạt |

- Curation `artifacts/phase5/ood_curated_v2`: loại 4 QA gắn cờ → **2.014 QA**. Set `ood_reference_v2/set`
  (`44d722c3…`), packet `ood_spotcheck_v2` (`7c2407e0…`), bài chấm `ood_spotcheck_ai_v2/phase5-ood-spotcheck.json`
  (`742823c0…`) kèm `blind_readings.jsonl`, `reveal_log.jsonl`, verdicts/adjudication từng lô.
- Gắn cờ v2: lát A #112/#413 (tham chiếu "không trả lời được" nhưng hóa đơn GTGT in đơn vị bán + ô "Người bán
  hàng"); lát B: `@11000` dính ký hiệu đơn giá, `2,091` dấu phân cách không xác định trên ảnh mờ.
- v1 (bằng chứng, không preregister): lát B 15/189 gắn cờ — 8 SROIE viết hoa khác ảnh (`Gerbang Alaf…`,
  `01/APR/2017`), 3 CORD chèn khoảng trắng (`Rp 35.000`), 3 đếm kèm `x`, 1 dấu phân cách mờ, 1 công ty mơ hồ.
  v2 bỏ các giá trị có chữ cái của SROIE (chỉ còn date số/total) và yêu cầu giá trị CORD là đúng một từ.
- Dedup v2 với 9.500 ảnh ReceiptVQA: vẫn cách ly `cord:0039`, `cord:0099`, `synthvi:0110`; khoảng cách nhỏ
  nhất full 6/rotation 6/crop60 6/gradient 7.

## Human review verifier v2 (97 QA blind, reviewer Minh)

| Stratum (quần thể) | Mẫu | Đúng / sai / chưa chắc | Nhầm field | Bất đồng gold |
|---|---:|---|---:|---:|
| snapped (17) | 17 | 6 / 10 / 1 | 5 | 3 |
| accepted, gold đúng (126) | 20 | 20 / 0 / 0 | 0 | 0 |
| accepted, gold sai (78) | 20 | 4 / 15 / 1 | 12 | 4 |
| abstained, raw gold đúng (157) | 20 | 20 / 0 / 0 | 0 | 0 |
| abstained, raw gold sai (288) | 20 | 5 / 15 / 0 | 11 | 0 |

Ước lượng theo trọng số quần thể: ~67% trong 221 câu answered đúng theo người (gold EM 58,4%),
~23% nhầm field; ~51% trong 445 câu abstain có raw đúng. Summary `human_review_summary.json`
(SHA `92987187…`); hạn chế nhầm field/snap 6/17 ghi trong rationale freeze.

## Calibration và routing dev_calibrate (1.303 QA/190 ảnh, cache_miss, 0 API)

Đầu vào: student P2 seed42/step191 (`calibration_student_v1`), PaddleOCR cùng cấu hình dev
(`calibration_ocr_v1`, 190/190 ok, 8.532 span), fallback 8B freeze cho mọi QA
(`calibration_teacher_v1`: 1.299 answered/4 unanswerable, 0 lỗi, generation 1.448 s, peak reserved
7,34 GB). Verify student: 510 answered/793 abstain (missing_evidence 600, ambiguous 172).

| Điểm | Strict EM | Local cov | Coverage | Selective EM | GPU fallback / all |
|---|---:|---:|---:|---:|---:|
| Teacher-all thô (không verify) | 61,63% | — | 99,69% | 61,82% | 1,00 |
| Teacher-all qua P3-check | 35,61% | 0% | 52,42% | 67,94% | 1,00 |
| Ngưỡng 0.0 | 33,23% | 39,14% | 58,56% | 56,75% | 0,64 |
| Ngưỡng 0.5 | 35,53% | 1,53% | 52,57% | 67,59% | 0,98 |
| **Ngưỡng 1.0 (rule, freeze)** | **35,61%** | 0% | 52,42% | 67,94% | 1,00 |

Không điểm nào `targets_met` (local ≥70%, cost ≤0,40, EM gap ≤2 pp). Paired EM ngưỡng 1.0 so
teacher thô −26,0 pp, group bootstrap 95% [−28,7; −23,5] (189 nhóm). Kết luận: student local không
cải thiện EM ở mọi ngưỡng; verifier đổi coverage lấy precision. Đây là counterfactual replay, không
đo hàng đợi/latency end-to-end; số dev_calibrate dùng để chọn nên không là ước lượng cuối.

## Fallback local dev_select (ADR-P5-004, 666 QA/100 ảnh, một QA/request)

| Candidate | Strict EM | Đúng | ANLS | Token F1 | p50/p95 s | Peak GiB | Verified P3-check cov / sel EM | EM trên 445 QA student abstain |
|---|---:|---:|---:|---:|---|---:|---|---:|
| **q8b-image-ocr (chọn)** | **61,71%** | **411** | 82,18% | 72,88% | 1,05 / 1,68 | 6,42 | 45,35% / 69,54% | 58,20% |
| q4b-image-ocr | 55,11% | 367 | 75,94% | 65,16% | 0,80 / 1,42 | 4,21 | 51,80% / 54,49% | 51,91% |
| q8b-image | 47,75% | 318 | 72,90% | 57,70% | 0,85 / 1,48 | 6,26 | 28,08% / 74,33% | 46,52% |
| P2 student (tham chiếu) | 42,94% | 286 | | | | | | |
| 4B image-only Phase 4 (lịch sử) | 36,49% | | 61,34% | | | 4,28 | | |

Cả ba qua gate; rule chọn theo strict EM. 0 runtime error, 0 cap; unanswerable 5/7/17. Không API,
0 ảnh gửi ngoài. Số là in-sample dev_select (dùng để chọn); A3 API lịch sử 76,28% vẫn cao hơn.
Generation phút: 12,6 / 9,6 / 10,2. Freeze: `artifacts/phase5/fallback_freeze_v1`
(profile `a1c42dfd…f5ac`); `verify.pc.context` bind fallback này.

## Verifier dev_select (P2 seed42/step191, 666 QA/100 ảnh, OCR v5 dev)

| Hệ thống | Answered | Đúng | Coverage | Selective EM | Strict EM |
|---|---:|---:|---:|---:|---:|
| P2 thô | 666 | 286 | 100% | 42,94% | 42,94% |
| v1 (cả 4 tau, đăng ký trước) | 8 | 4 | 1,20% | 50,00% | 0,60% |
| v2 strict (4 tau) | 8 | 4 | 1,20% | 50,00% | 0,60% |
| v2 open-tau-000 | 204 | 126 | 30,63% | 61,76% | 18,92% |
| **v2 open-tau-010 (rule chọn)** | **221** | **129** | **33,18%** | **58,37%** | **19,37%** |

Snap của candidate chọn: 17 lần, 3 sửa đúng, 3 làm hỏng câu vốn đúng, 0 chữ số. Lý do abstain:
318 không có evidence OCR, 114 chuỗi lặp mơ hồ, 13 field unknown/conflict. Rule score của 213/221
câu < 0,5 (field unknown) nên routing threshold cần lưới quanh 0,5. Số v2 là in-sample trên
dev_select (rule phát triển từ chính lỗi v1); target local coverage ≥70% gần như không đạt.

## Việc owner cần làm (blocker và điều kiện gỡ)

1. ~~Commit/push Phase 5~~ — xong `bcbc53b`, CI success.
2. ~~Host/domain và các lựa chọn Phase 6~~ — chốt 01/12/2026 (ADR-P6-001, ADR-P6-003).
3. **Commit toàn bộ thay đổi Phase 6 hiện tại trước phiên 0 của final suite.** Từ phiên 0 tới khi seal, không
   `git pull`/`checkout`/`stash`/đổi branch ([runbook](runbooks/FINAL_SUITE.md)).
4. Cấp grant final suite bằng lời cho phép rõ ràng, rồi chạy khoảng 10–12 phiên 3,5 giờ.
5. Khi tới bước deploy: tạo tài khoản Cloudflare Pages hoặc GitHub Pages, chọn khung giờ bật PC, chọn mã truy
   cập; tự push. Tailscale đã đăng nhập, có HTTPS và quyền Funnel. Assistant không tạo tài khoản, không publish.
6. Nếu muốn claim xác nhận/release mạnh hơn: thêm human spot-check thật cho OOD (§7.5), không bắt buộc cho G5.

## Kết quả kiểm tra (mới nhất trước)

- Sau rà soát đồng bộ toàn repo (01/12, SOT v1.22): Windows pytest **662 passed/10 skipped**; WSL 3.11 **670 passed/2
  skipped**; Ruff check/format pass 255 files; 105 schemas match; repo policy PASS 454 files; `docker compose config`
  hợp lệ; link Markdown nội bộ 0 lỗi; `final_suite check` khớp plan `1e0e8758…` và 12 checkpoint; file thuộc
  implementation hash, evaluator và config đã bind hash không đổi. Pilot `final_suite_pilot_v5`: 12 hệ thống × 12 QA
  dev_select khớp predictions lịch sử 12/12. Chưa commit/push.
- Sau khi chia phiên final suite (01/12): Windows pytest **662 passed/10 skipped**; Ruff check/format pass
  255 files; 105 schemas match; repo policy PASS 454 files; pilot GPU `final_suite_pilot_v3` dừng/tiếp 12/12.
- Sau ADR-P6-003: Windows pytest **631 passed/10 skipped**; repo policy PASS 433 files. Trước đó (serving):
  Windows **628 passed/10 skipped**; WSL `vidoclens-ml-repro` (3.11): **637 passed/1 skipped**;
  Ruff check/format pass 240 files; **103 schemas match**; repo policy PASS 428 files; `git diff --check` sạch.
  Smoke GPU/API như trên. Chưa commit/push (owner tự làm); chưa có GitHub CI cho thay đổi này.

## Kiểm tra cập nhật tài liệu deploy (01/12/2026)

- Thay đổi chỉ ở tài liệu và chú thích `configs/serving/default.yaml`; không đổi code, contract, schema hay artifact.
- Windows (Python 3.14): pytest **613 passed/10 skipped**; Ruff check/format pass 231 files; **100 schemas match**;
  repo policy PASS 416 files + YAML; `git diff --check` sạch; UTF-8 đọc được. Chưa commit/push (owner tự làm).

## Kiểm tra đóng Phase 5 (30/11/2026)

- Windows (Python 3.14): pytest **613 passed/10 skipped**; WSL `vidoclens-ml-repro` (Python 3.11.14, đích CI):
  **622 passed/1 skipped**; 1 cảnh báo Starlette/httpx. Ruff check/format pass 231 files; **100 schemas
  match**; repo policy PASS 416 files; doctor inference_ready=false/model_not_configured.
- Audit G5 chạy lại vào scratchpad: 5/5 pass, khớp `g5_audit.json`; verifier/routing hash khớp freeze.
  `verify.integrity`: 257 source G4 (9 chỉ khác newline), preservation 1.523/1.523 pass.
- Rà soát đồng bộ: không còn đường gọi API ngoài trong luồng v1 (`Prediction.backend` chỉ `local|cascade`,
  `external_used=false`); code/config/script OpenAI Phase 2 giữ làm lịch sử, đã gắn nhãn, không key.
  Đường dẫn dữ liệu cố định trong `verify.*` là input canonical có kiểm hash; không refactor file thuộc
  implementation hash. Không 0 API trả phí; không model nào chạy trên OOD/test.
- `configs/ood/reference_ood_v2.json` được đánh dấu `-text` trong `.gitattributes`: SHA `df415380…` (bytes CRLF)
  đã bind vào artifacts OOD v2, nên git phải giữ nguyên bytes để clone mới replay đúng hash. Các config
  Phase 5 khác là LF, không đổi khi commit.
- Owner push thẳng `main` commit `bcbc53b` (30/11/2026); GitHub CI `foundation-ci` run 46429409250 **success**
  (3.11/3.12). Nhánh remote `phase4-offline`/`phase5-offline` đã xóa, lưu bằng tag `archive/phase4-offline`
  (`2fa55cd`) và `archive/phase5-offline` (`c2540fd`).

G4 artifacts, Phase3 checkpoints, frozen split và PROJECT_OVERVIEW bất biến. AI OOD spot-check không là
human gold. Lịch sử trước: [STATUS_HISTORY](STATUS_HISTORY.md).
