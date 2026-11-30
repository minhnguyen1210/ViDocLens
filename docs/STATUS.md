# Trạng thái ViDocLens

Cập nhật 30/11/2026. **G0–G5 đạt local**; Phase 6–7 chưa làm. SOT v1.20 / ADR-P5-007. [Kết quả Phase 5](PHASE5_RESULTS.md).
Không có release, final suite chưa chạy, inference API chưa ready.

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
| P5-004 calibration/cascade | done local (target **không đạt**) | Ngưỡng 1.0, freeze `routing_freeze_v1`; serving chưa nạp |
| P5-005 OOD/final manifest/G5 | **done local** | OOD v2 2.014 QA/446 tài liệu; spot-check AI 404 mẫu; `final_suite_plan.json` (`1e0e8758…`); `g5_audit.json` (`b21470bb…`) 5/5 |
| 6 | planned | Serving nạp freeze, Gradio overlay, KIE 4 field, chạy final suite test/OOD, GPU container, E2E/load, backup/rollback |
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
2. Quyết định cho Phase 6: host/domain triển khai (local private demo trước), và có chạy final suite trên
   test/OOD ngay khi serving xong hay không (chạy một lần, không thích nghi theo kết quả).
3. Nếu muốn claim xác nhận/release mạnh hơn: thêm human spot-check thật cho OOD (§7.5), không bắt buộc cho G5.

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
