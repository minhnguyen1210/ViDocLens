# Changelog


Ghi thay đổi đáng chú ý; tiến độ và evidence ở [STATUS](docs/STATUS.md). `Unreleased` là thay đổi local/chưa phát hành, không chứng nhận đã push hoặc deploy. Version package `0.1.0` hiện tại chưa là một GitHub release.

## Unreleased

### Phase 4 complete — local (05/11/2026)

- G4 pass 10/10; 9 matched runs × 191 updates, predictions/evaluations at step96/191, 12-result comparison and actual human review.
- H2 primary P2−P1-size +2.40 EM percentage points on dev; paired group-bootstrap 95% CI [+0.72,+4.17] pp, conditional on three seeds, not final test confirmation.
- Final WSL checks pass: 485 tests, Ruff/format/doctor/repository policy and 71 schemas. Serving remains inference_not_ready.
- [Results](docs/PHASE4_RESULTS.md) · [STATUS](docs/STATUS.md) · [G4 evidence](artifacts/phase4/g4_report_reviewed_v2.json). Local only; no new CI or release; owner reviews and commits/pushes manually.


### Added

- Phase 3 hoàn tất local: contracts/plan G10, assistant-only collator, QLoRA language attention, checkpoint/optimizer/RNG resume, local inference/evaluator và campaign ba seed; G3 audit9/9 đạt; L2 ba seed mean strict EM46,00% trên dev666 QA.

- Phase 2 local: Pydantic teacher contracts/prompt v2, Responses REST adapter, request-scoped permissions, SQLite transactional cache/ledger, bounded retry, Batch sharding/reconciliation và dev evaluator/CLI.
- OCR 100 dev thật, immutable 511-request plan và payload/hash validation; 61 teacher fixtures, 8 credential fixtures, 4 finalization fixtures; CLI `--env-file` và runner PowerShell nhập key local.
- Pilot 50 ảnh và A1/A2/A3/A5 trên cùng 100 dev/666 QA; usage/cost, strict/compatible metrics, component bootstrap CI, cache replay không gọi mới; finalizer và role freeze theo policy khóa trước dev output.

- Foundation: Pydantic contracts, FastAPI validation/health, CLI doctor, cấu hình và docs nghiên cứu; inference API chưa tích hợp model.
- Phase 0: audit ReceiptVQA, gold boundary, pilot OCR/student local và hash locks có số thực.
- Phase 1: ingestion, conservative containment/frozen access plans, OCR/cache, strict/compatible metrics, bootstrap và R1 oracle.
- AI-assisted OCR/OOD review theo ADR-021, có provenance/adjudication; references không là human gold hoặc final OOD benchmark.
- Quy trình task/branch/commit/push thủ công, bảng phase hiện hành, mẫu Issue/PR và kiểm tra file policy/schema trước commit.

- Continuation manifest/schema và audit giữ nguyên failed parent/partial, adopt completed runs, replay raw metrics;20 negative/roundtrip cases,40 schemas; báo cáo/model card và compute estimate có evidence.

### Changed

- Tách nhật ký thực thi cũ sang `docs/STATUS_HISTORY.md`; `docs/STATUS.md` giữ hiện trạng và bàn giao mới nhất.
- CI CPU bổ sung schema drift, file policy và YAML checks; quyền read-only, không có bước publish/deploy.
- SOT v1.10 / ADR-025 đóng G2: benchmark/fallback chọn A3 GPT-5.4 image+OCR; label strategy local có điều kiện trước Phase 4, serving external vẫn disabled.

### Known limitations

- Phase 2 hoàn tất local, 6,080008 USD theo usage trong cap 20 USD; chưa đối soát invoice. Một A5 schema error giữ đủ 6 QA trong denominator. API training export/Batch upload chưa được cấp. Phase 3/G3, Phase 4/G4 và Phase 5/G5 đã đạt local (G5 30/11/2026); Phase 6–7 chưa triển khai; serving inference chưa ready, final suite chưa chạy, OOD là reference set với spot-check AI, chưa deployment.
- CI main0060c32 run41628624494 đã được xác minh success khi audit; chưa có CI cho thay đổi Phase 4 chưa commit, chưa release. Dữ liệu, grants, cache/ledger và artifacts local bị ignore không đi kèm checkout.

## Phase 4 integration — local (03/11/2026)

- Hợp nhất tooling `phase4-offline` trên nền main G3; giữ nguyên trainer/artifacts Phase3.
- SOT v1.13/ADR-P4-003 khóa cohort, pilot, filter selection và matched-compute sampler trước run thật.

- Thêm cohort bind Phase3, mixed gold–silver trainer/resume/exposure,12-result exporter và G4 audit, human review form local.
- Chặn Transformers override greedy bằng model defaults; strict per-item reparse giữ raw responses và valid siblings, không sửa nhãn.
- Báo cáo Markdown bind evidence G4 và checksum, gồm chi phí sinh nhãn toàn train/holdout và kết luận H2 theo CI; giữ trạng thái incomplete khi thiếu human review, từ chối fixture hoặc file đã đổi.
- Integration check v6 đạt 475 Windows/485 WSL tests và 71 schemas. Tại mốc này pilot raw đã đạt 5/5 và F1 đã freeze; teacher holdout đủ3.454 QA, OCR còn chạy, chưa G4.

## 26/11/2026 — Phase5 PC integration (local, chưa G5)

- Verifier/cascade/routing/OOD offline,93 schemas; cohort666QA/max3lines.
- Verified G4 exporter và GPU inference bridge; không sửa Phase0–4 runtime/artifacts.
- Audit historical newline provenance; freeze/calibration/human OOD còn lại.
- Verifier v1 chạy theo đăng ký: 8/666 answered, không freeze. Verifier v2 (ADR-P5-003):
  biên nhóm số, field unknown điểm thấp, `select-verifier`, human error review blind
  (`review-packet`/`review-summary`), freeze replay cả hai; 95 schemas.
- v2 chọn `open-tau-010`: coverage 33,18%, selective EM 58,37% so P2 42,94% trên dev_select.
  GPU smoke runner tái tạo 666/666 predictions G4. Chờ owner review trước freeze.

## 30/11/2026 — Fallback teacher local (ADR-P5-004, chưa G5)

- Key OpenAI hết hạn (401); owner chọn phương án miễn phí. Fallback A3 thay bằng VLM local.
- Đăng ký trước metric `configs/verifier/fallback_selection_v1.json` (Qwen3-VL-8B image,
  8B image+OCR, 4B image+OCR; gate strict EM > P2). Thêm `scripts/download_phase5_fallback.py`.
- Runner `python -m vidoclens.verify.fallback` (snapshot/profile/run/select), contract
  `LocalFallbackProfile` (96 schemas), unit tests. Pilot dev_select: q8b-image-ocr 61,71%,
  q4b-image-ocr 55,11%, q8b-image 47,75% (P2 42,94%); rule chọn q8b-image-ocr, freeze bằng
  `verify.fallback_freeze`. `verify.pc` bind fallback đã freeze; cascade có nhánh local;
  routing tính `fallback_gpu_ms`, `fallback_eligible_qids`, thresholds bắt buộc.
- Export `integration_v2` và dựng lại 8 bundle/selection/gói review verifier v2 với binding
  fallback local (`verifier_v2_rebind`); decisions/metrics/97 mẫu trùng bản 26/11.
- Đồng bộ repo: xóa `OPENAI_API_KEY` khỏi `.env`; API bỏ mode `openai`, `cascade` = fallback local,
  `allow_external=true` → 403; SOT v1.17 (D06/D07/D11, RQ1/RQ4, §14.3 GPU-giây, §15, §17, §18, §20–22,
  §25), README, runbooks, release checklist, budget, access register, Phase 2 workflow ghi lịch sử.

## 30/11/2026 — Verifier freeze, calibration và routing (ADR-P5-005, chưa G5)

- Owner review blind 97 QA; freeze verifier v2 `open-tau-010` (`verifier_freeze_v2`) kèm hạn chế
  nhầm field ~23% và snap 6/17.
- Thêm `python -m vidoclens.verify.calibration` (ocr/teacher/routing-plan/routing-rule, không đọc
  gold) và đăng ký trước metric `configs/verifier/routing_grid_v1.json`; 5 unit tests.
- Calibration dev_calibrate 1.303 QA/190 ảnh: teacher thô EM 61,63%; fallback + P3-check EM 35,61%,
  coverage 52,42%, selective EM 67,94%; không điểm nào đạt target. Rule → ngưỡng 1.0; owner freeze
  `routing_freeze_v1` kèm hạn chế (student local không cải thiện EM). SOT v1.18. Serving chưa nạp.

## 30/11/2026 — OOD reference và chuẩn bị G5 (ADR-P5-006, chưa G5)

- Research nguồn OOD: bộ hóa đơn tiếng Việt công khai đều dùng ảnh MC-OCR (có trong ReceiptVQA).
  Đăng ký trước `configs/ood/reference_ood_v1.json`; tải CORD-v2/SROIE test (CC BY 4.0, owner duyệt).
- Thêm `vidoclens.data.synth_receipts` (hóa đơn tiếng Việt tổng hợp, đáp án/khung từ renderer),
  `vidoclens.verify.ood_reference` (synthetic/public/dedup/build/spot-packet/curate), trang kiểm
  `ood_spot_template.html`, `vidoclens.verify.g5` (systems/audit), `scripts/extract_public_ood.py`;
  contract `ood_reference` (100 schemas), `FinalSuitePlan.ood_protocol`, preregister nhận reference OOD.
- Dựng 446 tài liệu/2.118 QA (199 tổng hợp, 247 ảnh thật), cách ly 3 tài liệu gần trùng, gói kiểm 424 QA.
  SOT v1.19 §15.8. Chờ owner spot-check trước preregister/G5.

## 30/11/2026 — Spot-check OOD bằng AI, reference OOD v2 và G5 (ADR-P5-007, G5 đạt local)

- Theo chỉ dẫn owner, assistant chấm spot-check theo quy trình đăng ký trước
  `configs/ood/ai_spot_check_v1.json` (đọc blind, hash bài đọc trước khi hiện tham chiếu, phân xử trên
  pixel). Bài chấm ghi `reviewer_type=ai`, không đứng tên owner; owner duyệt gửi ảnh CORD/SROIE trong
  gói kiểm tới Anthropic chỉ cho việc này (DATA_ACCESS_REGISTER).
- `OODSpotCheckSubmission` nhận reviewer AI kèm `ai_protocol_sha256`/`blind_readings_sha256`; curate
  kiểm hash bài đọc (`--blind-readings`), báo `spot_check_requirement_met` và giữ
  `human_review_requirement_met=false` cho AI; preregister/G5 dùng cờ spot-check, ghi reviewer type.
- v1 (424 mẫu): lát A 2/235 gắn cờ → đạt; lát B 15/189 (7,94%) → loại do luật dựng tham chiếu
  (SROIE viết hoa, CORD ghép khoảng trắng/`x`). Đăng ký `configs/ood/reference_ood_v2.json`
  (`reference_rules=v2` chỉ cho lát B), dựng lại lát B 247 tài liệu/844 QA, dedup lại (vẫn cách ly 3).
- v2 (404 mẫu, lát A chuyển phán quyết khi trùng tuyệt đối): lát A 0,85%, lát B 1,18% → cả hai đạt;
  curation 2.014 QA/446 tài liệu. Preregister `final_suite_plan.json` (950 ảnh test,
  `execution_enabled=false`); audit G5 5/5 đạt local. SOT v1.20 §15.9. Final suite chưa chạy (Phase 6).

## 30/11/2026 — Đóng Phase 5 (rà soát đồng bộ)

- `Prediction` (contract API v1) bỏ backend `openai`, `external_used` chỉ còn `false` (ADR-P5-004);
  schema tái xuất; test mới. Chưa có dữ liệu nào dùng contract này nên không cần migration.
- Thêm [PHASE5_RESULTS](docs/PHASE5_RESULTS.md); cập nhật README, SOT (G5 đạt, mốc lịch sử §15.4),
  MODEL_CARD (thành phần Phase 4–5), TEST_PLAN (OOD/spot-check/G5), runbook, access register, ADR-P5-003.
- `.gitattributes`: `configs/ood/reference_ood_v2.json -text` để giữ bytes đã băm (CRLF) qua commit/clone.
- Gắn nhãn lịch sử cho `scripts/run_phase2_live.ps1`. Kiểm tra: Windows 613 passed/10 skipped,
  WSL 3.11 622 passed/1 skipped, Ruff/format/100 schemas/policy pass, G5 re-audit 5/5.
