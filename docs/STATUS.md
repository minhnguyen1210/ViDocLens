# Trạng thái ViDocLens

Cập nhật 06/12/2026. **G0–G5 đạt local**; Phase 6 đang làm, Phase 7 chưa làm. SOT v1.24 / ADR-P6-006. [Kết quả Phase 5](PHASE5_RESULTS.md).
Chưa phát hành release, chưa deploy public (stack GPU đã smoke/load/gallery/rollback local 06/12). Final suite `artifacts/phase6/final_suite_v1` **đã seal và chấm 06/12/2026** (grant 01/12; 13 phiên;
OCR 1.396/1.396, student 12/12 hệ thống 102.168/102.168, teacher 8.514/8.514). Test 6.500 QA, primary **P2−P1-size
+1,46 pp [+0,90; +1,90]**; EM trung bình L2 46,89%, P2 44,27%, P1-size 42,81%, P1-full 41,78%; teacher-all 60,60%;
P4 32,92% (coverage 50,83%). [Kết quả final suite](PHASE6_FINAL_SUITE_RESULTS.md). API đã chạy inference thật trên
PC/WSL khi được cấu hình.
Thay đổi Phase 6 đã commit `1e39233` trên `main` (owner tự commit/push, GitHub CI
`foundation-ci` run 46620784373 success). Phần ADR-P6-005 và nhật ký phiên 3–5 (02/12) đã commit/push `d994f7d`, GitHub CI `foundation-ci` run 46916655307
success. Nhật ký phiên 6–8 đã commit/push `5303190`, GitHub CI `foundation-ci` run 47140134157 success. Nhật ký phiên 9
cùng log JSON và `/metrics` (ADR-P6-006) đã commit/push `2035b30`, GitHub CI `foundation-ci` run 47255808197 success. Nhật ký
phiên 10 đã commit/push `e9eabc0`, GitHub CI `foundation-ci` run 47279450568 success. Nhật ký phiên 11–12 đã commit/push
`c04a82e`, GitHub CI `foundation-ci` run 47626113611 success. Nhật ký phiên 13 (teacher) đã commit/push `a25af2b`, GitHub CI
`foundation-ci` run 47640439638 success. Kết quả seal/score: owner tự commit/push sau bàn giao.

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
| P6-004 web client `web/` | done local | HTML/JS tĩnh: readiness, upload, overlay evidence, offline + bộ lưu sẵn; kiểm trên trình duyệt với API FIXTURE. Ảnh bộ lưu sẵn đã render (`web/gallery/images`, P6-008); `gallery.json` đã có 18 kết quả thật (06/12, release `4f4709c5826eac42`), kiểm hiển thị offline trên trình duyệt; thẻ gallery dùng câu giải thích lý do tiếng Việt như kết quả trực tiếp |
| P6-005 Docker GPU + Funnel | in_progress | ADR-P6-005: image `vidoclens-serving` (`infra/docker/gpu.Dockerfile`, 12,3 GB, base pin digest) + `compose.gpu.yml` + proxy Caddy; **kiểm trên CPU 02/12**: package khớp lock 71/71 (ML) và 91/91 (OCR), OCR trong container trùng venv WSL (42/42 span, cùng digest), proxy đúng 200/401/404/413/CORS, chỉ publish `127.0.0.1:8080`. **Smoke GPU đạt 06/12** (`artifacts/phase6/container_smoke/`): parity 30 câu dev_calibrate trong container trùng venv WSL (OCR 6/6, student 30/30, fallback 30/30, cascade 30/30, cùng identity; nạp 278 s; VRAM đỉnh 9,13 GiB; p50/p95 11,6/16,1 s); stack `api`+proxy ready ~300 s, route/mã truy cập/CORS/giới hạn body đúng. Phát hiện: WSL tự tắt khi không còn phiên mở làm dừng stack (runbook ghi cách giữ). Load 100 request đạt 06/12 (P6-008). Chưa bật Funnel |
| P6-006 Track B | done local | 201 tài liệu tổng hợp; exact tên 28,9%, địa chỉ 0,5%, ngày 90,0%, tổng tiền 53,7%; selective 84/13/92/92%; document exact 0% (chi tiết [data card](data/KIE_SYNTHETIC_V1.md)) |
| P6-007 runner + chạy final suite | **done local** | Runner ADR-P6-004 đã commit `1e39233`; pilot dev_select 12 hệ thống × 12 QA trùng lịch sử 12/12 (`final_suite_pilot_v5`). **Run thật `final_suite_v1`:** phiên 0 xong 01/12 (grant nguyên văn owner; 8.514 câu = test 6.500 + OOD 2.014; 1.396 tài liệu); phiên 1 xong (OCR **1.396/1.396**; L2/17 xong); phiên 2 dừng sớm theo owner (L2/42 xong, L2/2026 2.121/8.514); phiên 3 (02/12) xong L2/2026, P1-full/17 3.392/8.514; phiên 4 (02/12) xong P1-full/17, P1-full/42 4.918/8.514; phiên 5 (02/12) xong P1-full/42, P1-full/2026 6.343/8.514; phiên 6 (02/12, `--hours 1` theo owner) xong P1-full/2026, P1-size/17 699/8.514; phiên 7 (02/12, `--hours 0.5` theo owner) P1-size/17 2.081/8.514; phiên 8 (03/12, `--hours 4` theo owner) xong P1-size/17, P1-size/42 4.783/8.514; phiên 9 (03/12, `--hours 0.65` theo owner) P1-size/42 6.788/8.514; phiên 10 (04/12, `--hours 4.25` theo owner) xong P1-size/42 và P1-size/2026, P2/17 1.825/8.514; phiên 11 (04/12, `--hours 4.65` theo owner) xong P2/17, P2/42 6.485/8.514; phiên 12 (04/12, `--hours 4.5` làm mức trần, owner yêu cầu hoàn tất student) xong P2/42 và P2/2026, `complete: true`. Student **102.168/102.168 xong** (12 hệ thống × 8.514). Phiên 13 (06/12, `teacher --hours 4` theo owner) teacher **8.514/8.514 xong**, `complete: true`. `seal` 06/12 (8.514 câu, 13 phiên, không drift môi trường, `gold_read: false`) rồi `score` một lần: test primary P2−P1-size **+1,46 pp [+0,90; +1,90]**; chi tiết [kết quả final suite](PHASE6_FINAL_SUITE_RESULTS.md) ([runbook](runbooks/FINAL_SUITE.md)) |
| P6-008 release/backup/load/gallery | done local (GPU 06/12) | ADR-P6-005: `serving.release` (release.json, verify, backup, restore-check), `serving.loadtest`, `serving.gallery` + 12 test. Diễn tập backup/restore trên repo thật: release drill `6aee0d15ce7cdf7e` verify ok, backup 153 file → restore-check ok, 0 khác biệt. Bố cục rollback (code từ `git archive` commit cũ, artifacts/data từ checkout chính) kiểm trên CPU: identity serving trùng. Gallery: 10 ảnh tổng hợp mới (DejaVu Sans), chọn 6 trước khi có output model. **Load 100 request đạt 06/12** (`artifacts/phase6/load_v1`): 100/100 HTTP 200, 0 lỗi 5xx/transport, p50/p95 20,7/32,3 s ở concurrency 2; lượt concurrency 8 cho 429 (`overloaded` 5, `rate_limited` 6), không 5xx. **Gallery chạy 06/12**: release `4f4709c5826eac42` (`artifacts/phase6/releases/gallery_v1`, verify ok), 6 ảnh × 3 câu = 18 kết quả (13 answered, 5 abstained), bằng chứng `artifacts/phase6/gallery_v1/gallery_run_4f4709c5826eac42.json` trùng `web/gallery/gallery.json`. Sửa lỗi `release.py` cắt ký tự đầu của file bẩn đầu tiên. **Diễn tập rollback GPU đạt 06/12** (`artifacts/phase6/rollback_v1`): bản hiện tại → code `d994f7d` (export `git archive`) → bản hiện tại; mỗi bước ready ~5 phút (gián đoạn 305 s và 314 s), VQA 200, identity không đổi, `/metrics` 404 ở bản cũ và 200 ở bản hiện tại, `release verify` ok. Còn: backup/restore cho release mới ra ổ tách riêng (owner chọn nơi lưu) |
| P6-009 log JSON + `/metrics` | done local (kiểm GPU 06/12) | ADR-P6-006: `serving/metrics.py`; `/metrics` text Prometheus (ready, hàng chờ, request theo route/mã, kết quả theo mode/trạng thái/nguồn, fallback, thời gian stage, histogram độ trễ), không qua proxy, cần mã khi bật; một dòng JSON mỗi request không chứa nội dung. 3 test mới + mở rộng test Track B. Còn: release ID trong log, GPU memory, đĩa, circuit, alert |
| 6 (còn lại) | in_progress | Final suite đã seal/score 06/12; smoke stack container GPU, load 100 request, gallery và diễn tập rollback đạt 06/12; còn: mở Funnel (cần GPU), backup release mới; owner: tài khoản Pages, mã truy cập, khung giờ, nơi lưu backup; audit G6. Các bước ở [runbook đóng Phase 6](runbooks/PHASE6_CLOSE.md) |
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
3. ~~Commit Phase 6 trước phiên 0~~ — xong `1e39233`. **Từ phiên 0 (01/12) tới khi seal:** không `git pull`/
   `checkout`/`stash`/đổi branch, không sửa file trong `run.SOURCES`, không cập nhật venv/driver
   ([runbook](runbooks/FINAL_SUITE.md)). Đã seal 06/12/2026 nên ràng buộc này hết hiệu lực; run không được chạy lại.
4. ~~Cấp grant final suite~~ — đã cấp 01/12 (`final_suite_v1/grant.json`). Đã seal và score 06/12/2026; GPU đã rảnh cho các việc deploy.
5. Khi tới bước deploy: tạo tài khoản Cloudflare Pages hoặc GitHub Pages, chọn khung giờ bật PC, chọn mã truy
   cập; tự push. Tailscale đã đăng nhập, có HTTPS và quyền Funnel. Assistant không tạo tài khoản, không publish.
6. Nếu muốn claim xác nhận/release mạnh hơn: thêm human spot-check thật cho OOD (§7.5), không bắt buộc cho G5.

## Kết quả kiểm tra (mới nhất trước)

- **Rà soát toàn bộ Phase 6 trước commit (06/12, theo yêu cầu owner):** đối chiếu SOT Phase 6/G6, §17, §20–§21 và
  `RELEASE_CHECKLIST` với bằng chứng; đọc lại từng dòng diff chưa commit. Sửa câu cũ: README (đầu trang và dòng
  Phase 6 còn ghi "mới kiểm trên CPU"), phần đầu SOT, runbook DEPLOYMENT (hiện trạng "chưa load test", hai câu "mới kiểm
  trên CPU"), `infra/README.md` ("Not yet run on the GPU"), TEST_PLAN (`test_release.py` 5 cases, phần GPU đã chạy),
  DATA_ACCESS_REGISTER (ghi lần đọc gold test/reference OOD duy nhất bởi `score` sau `seal`). Đánh giá G6: đạt các ý
  không còn 501 trên happy-path, ready phản ánh dependency, chạy không cần key, cascade không vượt policy, inference qua
  container thật, rollback chứng minh được; **chưa đạt** smoke HTTPS/auth qua URL Funnel và web client tĩnh thật (cần owner
  tạo Pages, chọn mã truy cập và khung giờ), và backup release mới ra nơi lưu tách riêng. Vì vậy Phase 6 chưa done, G6 chưa
  audit. Kiểm tra: pytest Windows **678 passed/10 skipped**, WSL venv ML (ẩn GPU) **686 passed/2 skipped**, Ruff
  check/format 263 file, 105 schemas, repo policy PASS 472 file, `doctor` ok, `docker compose config` hợp lệ, 62 file
  Markdown không có link hỏng.

- **Diễn tập rollback GPU (06/12, theo lệnh owner "Chạy rollback"):** bản cũ là commit `d994f7d` (Phase 6 trước
  ADR-P6-006; khác bản hiện tại ở `serving/api.py` và `serving/metrics.py`, nên `/metrics` là dấu hiệu nhận biết). Code cũ
  lấy bằng `git archive d994f7d` vào `/home/vidoclens/rollback/d994f7d` (không checkout cây chính; `api.py` trùng blob git,
  không có `metrics.py`), thêm thư mục rỗng `artifacts/`, `data/` làm điểm mount. Image `dcac2271330c…` gắn tag
  `vidoclens-serving:4f4709c5826eac42` và `vidoclens-serving:d994f7d` (cùng một image vì code mount từ ngoài; diễn tập này
  kiểm rollback code, chưa có image cũ khác để thử). Giữ một phiên WSL nền. (1) Bản hiện tại: ready 301 s, VQA 200
  (answered, teacher), `/metrics` trong container 200. (2) Rollback (`down` → `up` với `VIDOCLENS_CODE_DIR` cũ): gián đoạn
  305 s; code mount `/home/vidoclens/rollback/d994f7d`; VQA 200 (answered, teacher); `/metrics` 404 (đúng bản cũ); identity
  serving trùng. (3) Roll forward: gián đoạn 314 s; code mount là checkout chính; VQA 200; `/metrics` 200; identity trùng;
  `release verify` release `4f4709c5826eac42` ok. Stack đã `down`, 0 container. Gián đoạn mỗi lần chuyển bản khoảng 5
  phút, gần như toàn bộ là thời gian nạp model. Bằng chứng: `artifacts/phase6/rollback_v1/drill.log` và JSON ready/VQA.

- **Gallery (06/12, theo lệnh owner "Chạy gallery"):** phát hiện và sửa lỗi `serving/release.py`: `_git()` gọi `.strip()`
  làm mất dấu cách đầu của dòng porcelain đầu tiên nên `dirty_paths` cắt ký tự đầu (release drill `6aee0d15…` ngày 02/12
  ghi `HANGELOG.md` thay vì `CHANGELOG.md`; chỉ ảnh hưởng danh sách file bẩn, không ảnh hưởng hash file hay serving).
  Nay chỉ bỏ newline cuối, tách `dirty_paths()` và thêm test. Release `4f4709c5826eac42`
  (`artifacts/phase6/releases/gallery_v1/release.json`, commit `a25af2b` + 11 file chưa commit là tài liệu, `release.py`,
  test, image `sha256:dcac2271330c…`, `--allow-dirty`), `release verify` ok. Dựng stack (ready 331 s, giữ một phiên WSL
  nền), `serving.gallery run` theo đăng ký `configs/showcase/gallery_v1.json`: 6 ảnh × 3 câu (tổng tiền, ngày, tên cửa
  hàng), mỗi câu hỏi một lần, 3,2 phút; 18/18 HTTP 200; 13 answered (đều từ teacher, có evidence), 5 abstained
  (`teacher_verification_failed`). Kết quả hiển thị nguyên trạng, không chấm, không chạy lại để chọn. `web/gallery/gallery.json`
  trùng bản bằng chứng `gallery_run_4f4709c5826eac42.json`. Web client phục vụ tĩnh trên `127.0.0.1:5500` (API tắt):
  trang báo offline, hiện 18 thẻ, ảnh tải 200, không lỗi JS; sửa `web/app.js` để thẻ gallery hiện câu giải thích lý do
  tiếng Việt thay cho mã thô. Stack đã `down`. Kiểm tra: pytest Windows **678 passed/10 skipped**, Ruff check/format.

- **Load test qua stack container GPU (06/12, theo lệnh owner "Chạy load test"):** dựng lại `api` + proxy (mã truy cập thử
  chỉ dùng local, rate limit mặc định 12/phút, giữ một phiên WSL nền để distro không tự tắt), ready sau 297 s.
  `serving.loadtest` trên 6 ảnh hóa đơn tổng hợp `web/gallery/images` (câu hỏi mặc định, không chấm đáp án):
  **100 request, concurrency 2, cứ 10 request có 1 `/v1/extract`**: 100/100 HTTP 200, 0 lỗi 5xx, 0 lỗi transport; 19,1
  phút (~5,2 request/phút); độ trễ p50/p95/max 20,7/32,3/37,4 s (gồm thời gian chờ hàng đợi); VQA 73 answered / 17
  abstained (`teacher_verification_failed`), extract 4 complete / 6 partial; đỉnh bộ nhớ GPU cả máy 11.529 MiB (gồm
  ~1,4 GiB Windows). **Quá tải, 16 request, concurrency 8:** 5 HTTP 200, 11 HTTP 429 (`overloaded` 5, `rate_limited` 6),
  0 lỗi 5xx; sau đó `/health/ready` vẫn 200. `/metrics` cuối khớp báo cáo client (VQA 200 95, 429 11, extract 200 10;
  answered 77 đều từ teacher, `fallback_attempted` 95/95 do routing 1.0). Log API không có traceback. Stack đã `down`.

- **Smoke stack container GPU (06/12, theo lệnh owner "bắt đầu smoke stack container GPU đi"):** image
  `vidoclens-serving:local` (`dcac2271330c`, 12,3 GB), code mount chỉ đọc từ cây `a25af2b` + tài liệu chưa commit (không
  file code nào đổi). (1) Parity: `serving.smoke` chạy trong container một lần (`docker compose run`, GPU), 30 câu
  dev_calibrate, không đọc gold: OCR 6/6 tài liệu, student 30/30, fallback 30/30, kết quả cascade (status/source/reason)
  30/30 trùng `serving_smoke_v1` (venv WSL); identity trùng; nạp 278 s (WSL 273 s); VRAM đỉnh 9,13 GiB như WSL; p50/p95
  11,6/16,1 s (WSL 11,5/14,8 s). (2) Stack `api` + proxy với mã truy cập thử chỉ dùng local (chỉ hash vào container, không
  ghi vào repo hay `.env`), CORS `http://127.0.0.1:5500`: ready sau ~300 s; GPU dùng ~10,6 GiB cả máy (gồm ~1,4 GiB của Windows). Qua proxy
  `127.0.0.1:8080`: live/ready 200 kèm identity; `/v1/vqa` cascade 200 (answered, teacher, 14,2 s, OCR 9,6 s); local 200
  (abstained `local_only`); sai mã/thiếu mã 401; `allow_external=true` 403; `mode=external` 422; `/v1/extract` 200
  (partial, 2/4 trường trả lời, 22,2 s); `/docs`, `/openapi.json`, `/redoc`, `/metrics` 404; body 12 MB 413 (proxy);
  ảnh 10,2 MiB 413 `image_too_large` (API); CORS origin cho phép được echo, origin lạ 400. `/metrics` trong container:
  thiếu mã 401, đúng mã 200, đếm outcome/fallback/stage đúng sau một request cascade. Log JSON 12 dòng: không có câu hỏi,
  câu trả lời, evidence, origin hay mã truy cập. Stack đã `down`. Phát hiện: lần dựng đầu, `api` và `proxy` thoát mã 0
  lúc 11:36:02 UTC (không OOM) vì distro WSL tự tắt khi không còn phiên mở; Docker khởi động lại lúc 11:36:50 khi mở WSL
  lại. Dựng lại với một phiên WSL giữ nền thì chạy ổn; runbook DEPLOYMENT ghi yêu cầu này.

- **Final suite `seal` và `score` (06/12, theo lệnh owner "Chạy seal và score"):** trước seal: commit `a25af2b` (cây
  sạch, GitHub CI `foundation-ci` run 47640439638 success), 16 file `SOURCES` khớp hash, không tiến trình final suite,
  chưa seal. `seal` 10:48–11:03 UTC: dựng `derived.jsonl` 8.514 dòng (P3/P4 từ `P2/42` + teacher), `seal.json`
  (`75950a56…c8428b5`) băm 19 file, 13 phiên, `environment_drift` một cấu hình (WSL 6.18.58.1, driver 617.42),
  `gold_read: false`, plan `1e0e8758…` khớp G5. `score` 11:03 UTC, 17 giây: `score.json` (`11a617a4…3b6195`), scorer
  `152090585c2c…` trùng SHA-256 của `final_suite/score.py` trên đĩa. Test 6.500 QA: primary P2−P1-size **+1,46 pp CI
  [+0,90; +1,90]**, dương ở cả ba seed; EM trung bình L2 46,89%, P2 44,27%, P1-size 42,81%, P1-full 41,78%;
  teacher-all 60,60% (1 lỗi `cap`, đã đối chiếu thuộc lát test); P3-check 20,65% (coverage 35,48%); P4 32,92% (coverage
  50,83%, `local_answers` 0). OOD: P2−P1-size CI chứa 0 ở cả hai lát. Bảng đủ ở
  [PHASE6_FINAL_SUITE_RESULTS](PHASE6_FINAL_SUITE_RESULTS.md); số lấy trực tiếp từ `score.json`. Sửa lỗi lặp chữ
  "`seal`, `score`, `seal`, `score`" ở dòng P6-007 (có từ `a25af2b`). Đồng bộ README, SOT, MODEL_CARD, PHASE5_RESULTS,
  runbook FINAL_SUITE/DEPLOYMENT. Kiểm tra: pytest Windows **677 passed/10 skipped**, Ruff check/format 263 file, 105
  schemas, repo policy PASS 472 file, `doctor` ok, 62 file Markdown không có link hỏng.

- **Final suite phiên 13 — teacher hoàn tất (06/12, 07:44–10:39 UTC, `teacher --hours 4` theo yêu cầu owner):** trước
  phiên: rà lại diff tài liệu phiên 11–12, pytest Windows **677 passed/10 skipped**, Ruff check/format 262 file, 105
  schemas, repo policy PASS 471 file, `doctor` ok; GPU không có tiến trình tính toán, không container, 16 file
  `SOURCES` khớp hash, chưa seal, chưa có `teacher.jsonl`; kernel WSL và driver 617.42 không đổi so với các phiên
  trước. Fallback 8B nạp ~1,5 phút, VRAM ~7,2 GB. Thoát mã 0 sau 2,92 giờ thực, trước mức trần, với
  `complete: true`; ghi 8.514 câu (~2.920 câu/giờ thực, trung vị 1,00 s/câu). Kiểm tra: `teacher.jsonl` 8.514 dòng,
  thứ tự qid trùng hoàn toàn `items.jsonl`, qid duy nhất, `raw_text` không rỗng ở mọi dòng, kết thúc bằng dòng trọn;
  outcome: answered 8.414, unanswerable 99, cap 1 (không có lỗi runtime; đây là đầu ra model, chưa chấm). Lệnh
  `progress`: OCR, 12 hệ thống student và teacher còn 0 giờ (`gpu_remaining_hours` 0). `sessions.jsonl` 13 dòng,
  cùng fingerprint `bd2eed77…`, driver 617.42; `SOURCES` 16 file không đổi; chưa seal; không còn tiến trình final
  suite; Windows không ghi sự kiện sleep/resume hay khởi động trong phiên. Không chấm, không mở gold/reference. Commit
  `c04a82e` (nhật ký phiên 11–12) đẩy trong lúc phiên chạy: GitHub CI `foundation-ci` run 47626113611 success.

- **Final suite phiên 12 — student hoàn tất (04/12, 11:08–15:29 UTC, `--hours 4.5` làm mức trần, owner yêu cầu hoàn tất
  phần student):** trước phiên: GPU không có tiến trình tính toán, không container, không tiến trình final suite cũ,
  16 file `SOURCES` khớp hash, chưa seal. Thoát mã 0 sau 4,36 giờ thực, trước mức trần, với `complete: true`; ghi
  10.543 câu (~2.420 câu/giờ thực; P2/2026 trung vị 1,22 s/câu, chậm nhất trong 12 hệ thống): P2/42 và P2/2026 xong.
  Kiểm tra toàn run: 12 file predictions, mỗi file 8.514 dòng, thứ tự qid trùng hoàn toàn `items.jsonl` (8.514 qid
  duy nhất), status answered 100%, `answer_raw` không rỗng ở cả 102.168 dòng, mọi file kết thúc bằng dòng trọn; OCR
  1.396/1.396 ok. Lệnh `progress`: OCR và 12 hệ thống student còn 0 giờ; teacher 0/8.514. `sessions.jsonl` 12 dòng,
  cùng fingerprint `bd2eed77…`, driver 617.42; `SOURCES` 16 file không đổi; chưa seal; không còn tiến trình final
  suite; Windows không ghi sự kiện sleep/resume hay khởi động trong phiên. Không chấm, không mở gold/reference.
  Rà soát sau phiên: đồng bộ SOT §26.1 và runbook FINAL_SUITE; pytest Windows **677 passed/10 skipped**, Ruff
  check/format 262 file, 105 schemas, repo policy PASS 471 file, `doctor` ok.

- **Rà soát sau phiên 11 (04/12, chưa chạy phiên 12):** đọc lại diff STATUS/CHANGELOG/runbook từng dòng, đối chiếu
  `sessions.jsonl` (13.174 câu, 4,65 giờ thực) và số câu từng file; dàn lại đoạn lưu ý đồng hồ trong runbook
  FINAL_SUITE; không còn số tiến độ cũ ngoài các mục lịch sử. Kiểm tra: pytest Windows **677 passed/10 skipped**, Ruff
  check/format 262 file, 105 schemas, repo policy PASS 471 file, `doctor` ok.

- **Final suite phiên 11 (04/12, 06:07–10:46 UTC, `--hours 4.65` theo yêu cầu owner chạy khoảng 5 giờ):** trước phiên:
  GPU không có tiến trình tính toán, không container, không tiến trình final suite cũ, 16 file `SOURCES` khớp hash,
  chưa seal. Thoát mã 0 sau 4,65 giờ thực (lần này đồng hồ gần như không lệch; Windows không ghi sự kiện sleep/resume
  hay khởi động trong phiên); ghi 13.174 câu (~2.830 câu/giờ thực): P2/17 xong 8.514/8.514, P2/42 6.485/8.514;
  answered 100%, qid duy nhất, đúng thứ tự, mọi file kết thúc bằng dòng trọn; OCR 1.396/1.396. `sessions.jsonl`
  11 dòng, cùng fingerprint `bd2eed77…`, driver 617.42; `SOURCES` 16 file không đổi; chưa seal; không còn tiến trình
  final suite. Không chấm, không mở gold/reference. Commit `e9eabc0` (nhật ký phiên 10) đẩy trong lúc phiên chạy:
  GitHub CI `foundation-ci` run 47279450568 success.

- **Rà soát sau phiên 10 (04/12, chưa chạy phiên 11):** đọc lại diff STATUS/CHANGELOG/runbook từng dòng, đối chiếu
  `sessions.jsonl` (12.065 câu, 4,55 giờ thực) và số câu từng file; sửa câu "phiên 3,5 giờ" cũ trong mục việc owner,
  dàn lại đoạn lưu ý đồng hồ trong runbook FINAL_SUITE. README, SOT, MODEL_CARD chỉ ghi "đang chạy, chưa seal" nên
  vẫn đúng. Kiểm tra: pytest Windows **677 passed/10 skipped**, Ruff check/format 262 file, 105 schemas, repo policy
  PASS 471 file, `doctor` ok.

- **Final suite phiên 10 (04/12, 01:10–05:43 UTC, `--hours 4.25` theo yêu cầu owner):** trước phiên: GPU không có
  tiến trình tính toán, không container, không tiến trình final suite cũ, 16 file `SOURCES` khớp hash, chưa seal.
  Thoát mã 0 sau 4,55 giờ thực (~7% dài hơn budget, cùng hiện tượng phiên 8; Windows không ghi sự kiện sleep/resume
  trong phiên); ghi 12.065 câu (~2.650 câu/giờ thực):
  P1-size/42 xong, P1-size/2026 xong 8.514/8.514, P2/17 1.825/8.514; answered 100%, qid duy nhất, đúng thứ tự, mọi file
  kết thúc bằng dòng trọn; OCR 1.396/1.396 phủ đủ tài liệu. `sessions.jsonl` 10 dòng, cùng fingerprint `bd2eed77…`,
  driver 617.42; `SOURCES` 16 file không đổi; chưa seal; không còn tiến trình final suite, GPU 0%. Không chấm, không
  mở gold/reference. Commit `2035b30` (log JSON + `/metrics`, nhật ký phiên 9) đẩy trong lúc phiên chạy, không đụng
  file `SOURCES`: GitHub CI `foundation-ci` run 47255808197 success.

- **Rà soát task và ADR-P6-006 (04/12, trong lúc phiên 10 chạy; không dùng GPU, không sửa file `SOURCES`):** rà các
  task còn lại theo SOT §26.1/G6/G7 và `RELEASE_CHECKLIST`. Việc làm được ngay: log JSON + `/metrics` nội bộ (SOT §17.1
  ghi "chưa có"). Việc còn chờ: hết final suite (students ~4 phiên tính cả phiên 10, teacher, `seal`, `score`); sau đó
  cần GPU: smoke container, load 100, gallery, diễn tập rollback, Funnel; cần owner: tài khoản Pages, mã truy cập,
  khung giờ, license code; Phase 7 (báo cáo, card, gói tái lập) cần số final suite. Đọc lại `final_suite/score.py`
  (không thuộc `SOURCES`, không sửa): không thấy lỗi; pilot không được chấm theo thiết kế. Kiểm tra: pytest Windows
  **677 passed/10 skipped**, WSL venv ML (ẩn GPU) **685 passed/2 skipped**, Ruff check/format 262 file, 105 schemas,
  repo policy PASS 471 file, `doctor` ok.

- **Final suite phiên 9 (03/12, 15:35–16:15 UTC, `--hours 0.65` theo yêu cầu owner, sau commit `5303190`):** trước
  phiên: GPU không có tiến trình tính toán, không container, không tiến trình final suite cũ, 16 file `SOURCES` khớp
  hash, chưa seal. Thoát mã 0 sau 0,67 giờ thực; ghi 2.005 câu (~2.980 câu/giờ thực): P1-size/42 6.788/8.514;
  answered 100%, qid duy nhất, đúng thứ tự, mọi file kết thúc bằng dòng trọn. `sessions.jsonl` 9 dòng (phiên này
  `hours_budget` 0.65), cùng fingerprint `bd2eed77…`, driver 617.42; `SOURCES` không đổi; chưa seal; không còn tiến
  trình final suite. Không chấm, không mở gold/reference. Commit `5303190` (nhật ký phiên 6–8): GitHub CI
  `foundation-ci` run 47140134157 success.

- **Rà soát sau phiên 8 (03/12, chưa chạy phiên 9):** đọc lại diff README/STATUS/CHANGELOG từng dòng; sửa câu cũ
  `origin/main` trỏ `1e39233`, câu trạng thái commit nhật ký phiên 6–8, mục Phase 5 README (final suite nay đang chạy),
  ghi chú đồng hồ/thông lượng trong runbook FINAL_SUITE; số câu khớp `progress` (64.381 = 7 × 8.514 + 4.783). Kiểm tra
  local Windows: Ruff check/format pass 261 file, 105 schemas match, repo policy PASS 470 file, `doctor` ok,
  61 file Markdown 0 liên kết hỏng, `git diff --check` sạch, pytest **674 passed/10 skipped**. Chỉ sửa docs.

- **Final suite phiên 8 (03/12, 11:09–15:30 UTC, `--hours 4` theo yêu cầu owner):** trước phiên: GPU trống, không
  container, không tiến trình cũ, 16 file `SOURCES` khớp hash, chưa seal. Thoát mã 0 sau 4,34 giờ thực; ghi 11.216
  câu (~2.590 câu/giờ thực): P1-size/17 xong 8.514/8.514, P1-size/42 4.783/8.514; answered 100%, qid duy nhất, đúng thứ tự, mọi file kết thúc
  bằng dòng trọn. `sessions.jsonl` 8 dòng (phiên này `hours_budget` 4.0), cùng fingerprint `bd2eed77…`, driver 617.42;
  `SOURCES` không đổi; chưa seal; không còn tiến trình final suite. Không chấm, không mở gold/reference. Tổng `seconds` các câu của phiên là 3,98 giờ
  (đồng hồ monotonic WSL) so với 4,34 giờ thực, tức chênh ~8% thay vì ~2,1% như phiên 3–5; System log Windows không
  có sự kiện sleep/resume trong phiên; chưa xác định nguyên nhân, không ảnh hưởng kết quả (chỉ ảnh hưởng độ dài phiên).

- **Final suite phiên 7 (02/12, 16:55–17:27 UTC, `--hours 0.5` theo yêu cầu owner):** trước phiên: GPU trống, không
  container, không tiến trình cũ, 16 file `SOURCES` khớp hash, chưa seal. Thoát mã 0 sau 31 phút thực; ghi 1.382 câu:
  P1-size/17 2.081/8.514; answered 100%, qid duy nhất, đúng thứ tự, mọi file kết thúc bằng dòng trọn.
  `sessions.jsonl` 7 dòng (phiên này `hours_budget` 0.5), cùng fingerprint `bd2eed77…`, driver 617.42; `SOURCES`
  không đổi; chưa seal; không còn tiến trình final suite. Không chấm, không mở gold/reference.

- **Final suite phiên 6 (02/12, 15:39–16:41 UTC, `--hours 1` theo yêu cầu owner):** trước phiên: owner đã commit/push
  `d994f7d` (cây sạch, `main` = `origin/main`), GPU trống, không container, 16 file `SOURCES` khớp hash, chưa seal.
  Thoát mã 0 sau 1,03 giờ thực; ghi 2.870 câu (~2.770 câu/giờ thực): P1-full/2026 xong 8.514/8.514, P1-size/17
  699/8.514; answered 100%, qid duy nhất, đúng thứ tự, mọi file kết thúc bằng dòng trọn. `sessions.jsonl` 6 dòng
  (phiên này `hours_budget` 1.0), cùng fingerprint `bd2eed77…`, driver 617.42; `SOURCES` không đổi; chưa seal;
  không còn tiến trình final suite. Không chấm, không mở gold/reference.

- **Rà soát trước khi owner commit (02/12, sau phiên 5, chưa chạy phiên 6):** đọc lại diff STATUS/CHANGELOG/README;
  danh sách file sẽ commit gồm 15 file sửa và 16 file mới (code/test/config ADR-P6-005, `infra/docker`, 6 ảnh tổng
  hợp `web/gallery/images`); không có `.env`, dữ liệu, artifact hay weights. Mô phỏng CI trên bản sao sạch chỉ gồm
  file sẽ commit (WSL 3.11, không có artifacts/data local): Ruff check/format pass 261 file, repo policy PASS 470
  file, 105 schemas match, pytest **681 passed/3 skipped** (3 test cần font/artifact chỉ có trên máy được skip),
  `doctor` và `docker compose config` ok. CI GitHub thật (3.11 và 3.12) chưa chạy cho thay đổi này.

- **Final suite phiên 5 (02/12, 11:49–15:27 UTC):** trước phiên: GPU trống, không container, không tiến trình cũ,
  driver 617.42, chưa seal. Thoát mã 0 sau 3,63 giờ thực; ghi 9.939 câu (~2.740 câu/giờ thực): P1-full/42 xong
  8.514/8.514, P1-full/2026 6.343/8.514; answered 100%, qid duy nhất, đúng thứ tự, mọi file kết thúc bằng dòng
  trọn. `sessions.jsonl` 5 dòng, cùng fingerprint `bd2eed77…`; 16 file `SOURCES` khớp hash; chưa seal; không còn
  tiến trình final suite trên GPU sau phiên. Không chấm, không mở gold/reference.

- **Rà soát sau phiên 4 (02/12):** đọc lại toàn bộ diff chưa commit. Sửa README (dòng "Kiểm tra" còn ghi Phase 6
  chưa commit/CI; câu Phase 5 "final suite chưa chạy"), ghi CI `1e39233` success, runbook DEPLOYMENT (bước gallery
  cần `VIDOCLENS_ACCESS_CODE`; ngày hiện trạng), runbook FINAL_SUITE (số phiên students thực tế ~10–11). Run: 4 dòng
  `sessions.jsonl` cùng fingerprint `bd2eed77…` và driver 617.42; 16 file `SOURCES` khớp hash. Kiểm tra: Windows
  pytest **674 passed/10 skipped**; WSL 3.11 **682 passed/2 skipped**; Ruff check/format pass 261 file; 105 schemas
  match; repo policy PASS 470 file; 61 file Markdown, 0 link nội bộ hỏng; compose CPU/GPU hợp lệ; `git diff
  --check` sạch. Chưa commit.

- **Final suite phiên 4 (02/12, 06:05–09:44 UTC):** trước phiên: GPU trống (chỉ tiến trình desktop), không
  container, driver 617.42, items/nguồn nguyên vẹn, chưa seal. Thoát mã 0 sau 3,64 giờ thực; ghi 10.040 câu
  (~2.760 câu/giờ thực): P1-full/17 xong 8.514/8.514, P1-full/42 4.918/8.514; answered 100%, qid duy nhất, đúng
  thứ tự, mọi file kết thúc bằng dòng trọn. `sessions.jsonl` 4 dòng; `SOURCES` không đổi; chưa seal; GPU trống sau
  phiên. Không chấm, không mở gold/reference.

- **Rà soát và đồng bộ sau phiên 3 (02/12):** sửa bảng STATUS (dòng P6-007 bị xuống dòng làm vỡ bảng; thứ tự
  P6-008), `loadtest` chỉ ghi báo cáo sau khi chạy xong và từ chối sớm nếu file đã có, compose mount `artifacts/`,
  `data/` riêng và nhận `VIDOCLENS_CODE_DIR` để rollback (code cũ từ `git archive`, không checkout cây chính) —
  kiểm trên CPU: identity serving trong container (cây hiện tại và bản export `1e39233`) trùng venv WSL. Runbook
  DEPLOYMENT: load test chỉ dùng 6 ảnh đã qua dedup, thời gian nạp trong container chưa đo, `.env` không chứa bí
  mật, trình tự rollback. Đồng bộ README, MODEL_CARD, TEST_PLAN, DATA_CARD, DATA_ACCESS_REGISTER, configs/README,
  `configs/serving/default.yaml`, `docker-compose.yml`, SOT §21.3. **Phiên chạy lố budget được giải thích:**
  đo trong WSL 180 s monotonic = 183,78 s đồng hồ thực (chậm 2,1%); `--hours` và thời gian/câu (`perf_counter`)
  dùng đồng hồ monotonic nên phiên 3,5 giờ kéo dài ~3,6 giờ thực và thời gian/câu thấp hơn thực ~2%; tỷ lệ chi phí
  P4/teacher-all đo cùng đồng hồ nên không đổi. Kiểm tra: Windows pytest **674 passed/10 skipped**; WSL 3.11 **682
  passed/2 skipped**; Ruff check/format pass 261 file; 105 schemas match; repo policy PASS 470 file; 61 file
  Markdown, 0 link nội bộ hỏng; `docker compose config` (CPU và GPU) hợp lệ; `git diff --check` sạch; không file
  nào trong `run.SOURCES` bị sửa. Chưa commit.

- **Final suite phiên 3 (02/12, 01:48–05:26 UTC, chạy tiếp phiên 2 đã dừng):** trước phiên: GPU trống, nguồn/items/
  predictions nguyên vẹn, driver 617.42. Thoát mã 0 sau 3,62 giờ; ghi 9.785 câu (~2.700 câu/giờ, chậm hơn phiên 1–2
  một chút, có thể do build image/test chạy song song trên CPU): L2/2026 xong 8.514/8.514, P1-full/17 3.392/8.514;
  answered 100%, qid duy nhất, đúng thứ tự, mọi dòng ghi trọn. `sessions.jsonl` 3 dòng; `SOURCES` không đổi; chưa
  seal; GPU trống sau phiên. Không chấm, không mở gold/reference.

- **ADR-P6-005 (02/12, làm trong lúc phiên students chạy, không dùng GPU):** image build trên WSL bằng `nice`
  (lần 1 lỗi timeout tải cuDNN 674 MiB → đặt `UV_HTTP_TIMEOUT=600`). Kiểm CPU: Python 3.11.14, torch 2.8.0+cu126,
  transformers 4.57.1, Paddle/PaddleOCR 3.2.0; package trong image khớp lock không thừa/thiếu/lệch; OCR một ảnh
  gallery trong container `--network none` trùng digest với venv WSL; compose không GPU/không model: live 200,
  ready 503 `model_not_configured`, `/docs` `/openapi.json` `/` 404, thiếu/sai mã 401, đúng mã khi chưa có model
  503, body 12 MiB 413, CORS origin cho phép 200 / origin lạ 400; `api` uid 1000, root FS chỉ đọc, bỏ mọi
  capability. Proxy Caddy ban đầu không khởi động với `cap_drop: ALL` (binary mang file capability) → thêm đúng
  `NET_BIND_SERVICE`. Release drill (cây chưa commit, `--allow-dirty`) verify ok; backup 153 file vào ext4 WSL,
  restore-check ok, 0 khác biệt. Windows pytest **674 passed/10 skipped**; WSL 3.11 test serving/mới 30 passed;
  Ruff pass; 105 schemas match; repo policy PASS 470 file; `git diff --check` sạch. Không file nào trong
  `run.SOURCES` bị sửa. Chưa commit.

- **Final suite phiên 2 (01/12, 15:09–18:19 UTC, dừng sớm theo yêu cầu owner):** trước phiên: chỉ docs đổi so với
  `1e39233`, GPU trống, nguồn/items/OCR/predictions nguyên vẹn. Phiên chạy `students --hours 3.5`, dừng bằng SIGINT
  sau 3,17 giờ (exit 130; tiến trình thoát sau 5 s). Ghi 9.080 câu (~2.860 câu/giờ): L2/42 xong 8.514/8.514, L2/2026
  2.121/8.514. Sau dừng: mọi file predictions kết thúc bằng dòng đầy đủ, qid duy nhất, đúng thứ tự, answered 100%;
  `SOURCES` không đổi; chưa seal; GPU trống. Phiên bị ngắt không có dòng trong `sessions.jsonl` (vẫn 2 dòng), đúng
  quy tắc runbook; lần gọi tiếp theo chạy tiếp từ câu chưa làm. Không chấm, không mở gold/reference.

- **Final suite phiên 1 (01/12, 10:08–13:45 UTC):** students (GPU) và OCR (CPU) chạy song song, mỗi bên
  `--hours 3.5`, thoát mã 0. OCR xong cả 1.396 tài liệu trong 3,24 giờ (median 7,9 s/tài liệu; status ok 1.396,
  0 lỗi). Students ghi 10.069 câu trong 3,61 giờ: L2/17 xong 8.514/8.514, L2/42 1.555/8.514; status answered
  100%, qid duy nhất, đúng thứ tự `items.jsonl`; median 1,05–1,14 s/câu, tốc độ thực ~1,29 s/câu kể cả nạp model.
  `sessions.jsonl` 2 dòng, fingerprint `bd2eed77…` trùng `prepare`, driver 617.42 không đổi. Sau phiên: hash
  `items.jsonl` khớp, 16 file `SOURCES` không đổi, chưa có `seal.json`, GPU trống. Phiên students vượt budget
  ~6 phút (3,61 so với 3,5 giờ; giải thích ở mục rà soát 02/12: đồng hồ monotonic WSL chậm ~2,1%; không ảnh hưởng kết quả). `progress`: còn ~28,7 giờ
  theo median (~33 giờ theo tốc độ thực); `gpu_remaining_hours` = null vì teacher chưa có số đo.
  Không chấm, không mở gold/reference.

- **Final suite phiên 0 (01/12, WSL, commit `1e39233`, cây sạch):** trước phiên: run chưa tồn tại, GPU không có
  tiến trình compute, không serving/container, Funnel tắt; 11 file inference trùng byte với pilot v5 (khác duy
  nhất ở `run.py` là 4 dòng thêm vào `SOURCES`, đã dựng lại hash để xác nhận); fingerprint môi trường trùng pilot
  v5; hash plan/split/annotation/inventory/OOD và 12 checkpoint khớp; pytest WSL final suite 7 passed, loader
  29 passed. `check` → plan `1e0e8758…`, 12 hệ thống, 950 ảnh. `authorize` ghi nguyên văn lời owner.
  `prepare` → 8.514 câu (test 6.500/950 tài liệu/673 nhóm; OOD lát A 1.172, lát B 842; tổng 1.396 tài liệu).
  Sau phiên: hash `items.jsonl` khớp `prepared.json`; qid duy nhất; không có trường đáp án; 949 ảnh test được
  giải nén (2 tài liệu test trùng byte ảnh); `sources.json` 16 file khớp đĩa. Không chấm, không mở gold/reference.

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
