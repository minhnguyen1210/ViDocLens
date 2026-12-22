# Changelog


Ghi thay đổi đáng chú ý; tiến độ và evidence ở [STATUS](docs/STATUS.md). `Unreleased` là thay đổi local/chưa phát hành, không chứng nhận đã push hoặc deploy. Version package `0.1.0` hiện tại chưa là một GitHub release.

## Unreleased

### Phase 6 rà soát trước commit (06/12/2026)

- Runbook mới `docs/runbooks/PHASE6_CLOSE.md`: các bước owner/assistant để mở demo qua Cloudflare Pages + Tailscale Funnel,
  backup release mới, kiểm trên trình duyệt thật và audit G6; kèm lệnh mở/đóng demo theo khung giờ.

- Đồng bộ trạng thái GPU 06/12 ở README, SOT, runbook DEPLOYMENT, `infra/README.md`, TEST_PLAN; DATA_ACCESS_REGISTER ghi
  lần đọc gold test/reference OOD duy nhất sau `seal`. Phase 6 còn mở: Funnel + web client thật (cần owner), backup
  release mới, audit G6.

### Phase 6 diễn tập rollback GPU (06/12/2026)

- Bản hiện tại → code commit `d994f7d` (export `git archive`, không checkout) → bản hiện tại trên stack container GPU: mỗi
  bước VQA 200, identity serving không đổi, `/metrics` 404 ở bản cũ và 200 ở bản hiện tại, gián đoạn 305/314 s (nạp
  model). Runbook DEPLOYMENT, SOT §21.3/§26.1, STATUS đồng bộ.

### Phase 6 gallery lưu sẵn (06/12/2026)

- `web/gallery/gallery.json` có 18 kết quả thật trên 6 hóa đơn tổng hợp (release `4f4709c5826eac42`, 13 answered, 5
  abstained), chạy một lần theo đăng ký `configs/showcase/gallery_v1.json`. `web/app.js`: thẻ gallery hiện lý do tiếng Việt.
- Sửa `serving/release.py`: `dirty_paths` không còn cắt ký tự đầu của file bẩn đầu tiên (thêm `dirty_paths()` và test).

### Phase 6 load test GPU (06/12/2026)

- `serving.loadtest` qua proxy local: 100 request (concurrency 2, 10 extract) đều HTTP 200, p50/p95 20,7/32,3 s, không
  lỗi 5xx; lượt concurrency 8 trả 429 `overloaded`/`rate_limited` đúng thiết kế, server vẫn ready. Runbook DEPLOYMENT,
  STATUS, README, SOT đồng bộ.

### Phase 6 smoke stack container GPU (06/12/2026)

- `infra/docker` chạy trên GPU lần đầu: parity 30 câu dev_calibrate trong container trùng venv WSL (OCR/student/fallback/
  cascade 30/30, cùng identity, VRAM đỉnh 9,13 GiB); stack `api` + proxy Caddy qua `127.0.0.1:8080` đúng mã truy cập, CORS,
  route ẩn, giới hạn body, external bị từ chối; `/metrics` và log JSON kiểm trên GPU. Runbook DEPLOYMENT ghi kết quả và
  yêu cầu giữ một phiên WSL mở khi stack bật (distro tự tắt làm dừng container). README, SOT, STATUS đồng bộ.

### Phase 6 final suite đã seal và chấm (06/12/2026)

- `seal` (8.514 câu, 13 phiên, một cấu hình môi trường, `gold_read: false`) rồi `score` một lần trên
  `final_suite_v1`. Test 6.500 QA: primary P2−P1-size **+1,46 pp [+0,90; +1,90]**, dương ở cả ba seed; EM trung bình
  L2 46,89%, P2 44,27%, P1-size 42,81%, P1-full 41,78%; teacher-all 60,60%; P4 32,92% (coverage 50,83%, routing 1.0 đưa
  mọi câu sang fallback). OOD: P2−P1-size CI chứa 0. Báo cáo mới `docs/PHASE6_FINAL_SUITE_RESULTS.md`; STATUS, SOT,
  README, MODEL_CARD, PHASE5_RESULTS, runbook FINAL_SUITE và DEPLOYMENT đồng bộ. Sửa lỗi lặp chữ ở dòng P6-007 của STATUS.

### Phase 6 log JSON và `/metrics` — local (04/12/2026)

- ADR-P6-006, SOT v1.24: `vidoclens.serving.metrics`; API có `GET /metrics` (text Prometheus, ngoài OpenAPI, cần mã
  truy cập khi bật, proxy không chuyển tiếp) và một dòng JSON ra stderr cho mỗi request ngoài health/metrics (request
  ID, mode, trạng thái/nguồn/reason, thời gian stage; không có nội dung request). Runbook DEPLOYMENT ghi cách đọc.
  Kiểm bằng unit test trên CPU; chưa chạy GPU/container.

### Phase 6 đóng gói serving, release/backup, load, gallery — local (02/12/2026)

- ADR-P6-005, SOT v1.23: `infra/docker/gpu.Dockerfile` (Python 3.11.14 + hai venv từ hash lock, base pin digest),
  `compose.gpu.yml` (`api` GPU chỉ đọc, uid 1000; `proxy` Caddy chỉ `127.0.0.1:8080`), `Caddyfile`. OCR chạy worker
  con trong cùng image (không tách container `ocr`). Kiểm trên CPU; **chưa chạy GPU**.
- `vidoclens.serving.release` (release.json, verify, backup metadata + ledger, restore-check),
  `vidoclens.serving.loadtest` (100 request, không chấm), `vidoclens.serving.gallery` + `configs/showcase/gallery_v1.json`
  (6 hóa đơn tổng hợp mới, font DejaVu Sans, ảnh ở `web/gallery/images`); 12 unit test mới.
- Runbook DEPLOYMENT có trình tự stack GPU, load, gallery, backup/restore, rollback; `infra/README.md` cập nhật.
- Rà soát sau phiên 3: compose mount `artifacts/`, `data/` riêng + `VIDOCLENS_CODE_DIR` cho rollback (kiểm CPU:
  identity trùng); `loadtest` không tạo file báo cáo trước khi chạy xong; sửa bảng STATUS; đồng bộ README,
  MODEL_CARD, TEST_PLAN, DATA_CARD, DATA_ACCESS_REGISTER, configs; runbook final suite ghi đồng hồ monotonic WSL
  chậm ~2,1% (giải thích phiên kéo dài ~3,6 giờ thực).
- Rà soát sau phiên 4: README ghi `1e39233` đã push và CI pass; runbook DEPLOYMENT bổ sung mã truy cập cho bước
  gallery; runbook FINAL_SUITE ghi số phiên students thực tế (~10–11).
- Trước khi commit (sau phiên 5): mô phỏng CI trên bản sao sạch các file sẽ commit — pytest 681 passed/3 skipped,
  Ruff, repo policy, schemas, compose đạt.

### Phase 6 final suite `final_suite_v1` — đang chạy (01/12/2026)

- Phiên 0 trên commit `1e39233` (cây sạch): `check` khớp plan `1e0e8758…`, 12 hệ thống, 950 ảnh test; grant ghi
  nguyên văn lời cho phép của owner (10:07:16 UTC); `prepare` 8.514 câu = test 6.500 (950 tài liệu, 949 ảnh
  khác nhau, 673 nhóm trùng lặp) + OOD 2.014 (lát A 1.172, lát B 842), 1.396 tài liệu; `items.jsonl` không có
  trường đáp án; `sources.json` 16 file khớp đĩa. Chưa chấm, chưa mở gold.
- Phiên 1 (10:08–13:45 UTC, students GPU + OCR CPU song song, `--hours 3.5`): OCR **xong 1.396/1.396** tài
  liệu (status ok 1.396, 3,24 giờ); students 10.069 câu: L2/17 xong 8.514/8.514, L2/42 1.555/8.514 (status
  answered 100%, thứ tự và qid đúng). Hai phiên ghi `sessions.jsonl`, fingerprint trùng `prepare`; nguồn
  không đổi; chưa seal, chưa chấm. Còn 92.099 câu student (~33 giờ theo tốc độ thực) + teacher.
- Phiên 2 (15:09–18:19 UTC, `students --hours 3.5`): owner yêu cầu dừng sớm, dừng bằng SIGINT sau 3,17 giờ
  (exit 130, không có dòng trong `sessions.jsonl` — đúng quy tắc runbook). Ghi 9.080 câu: L2/42 xong 8.514/8.514,
  L2/2026 2.121/8.514; mọi dòng nguyên vẹn, answered 100%, đúng thứ tự; nguồn không đổi. Lần gọi `students`
  tiếp theo chạy tiếp từ câu 2.122 của L2/2026. Tổng student 19.149/102.168.
- Phiên 3 (02/12, 01:48–05:26 UTC, chạy tiếp phiên 2): 9.785 câu, L2/2026 xong, P1-full/17 3.392/8.514; dữ liệu
  nguyên vẹn, nguồn không đổi. Tổng student 28.934/102.168.
- Phiên 4 (02/12, 06:05–09:44 UTC): 10.040 câu, P1-full/17 xong, P1-full/42 4.918/8.514; dữ liệu nguyên vẹn,
  nguồn không đổi, chưa seal. Tổng student 38.974/102.168.
- Phiên 5 (02/12, 11:49–15:27 UTC): 9.939 câu, P1-full/42 xong, P1-full/2026 6.343/8.514; dữ liệu nguyên vẹn,
  nguồn không đổi, chưa seal. Tổng student 48.913/102.168.
- Phiên 6 (02/12, 15:39–16:41 UTC, `--hours 1` theo owner, sau commit `d994f7d`): 2.870 câu, P1-full/2026 xong,
  P1-size/17 699/8.514; dữ liệu nguyên vẹn, nguồn không đổi, chưa seal. Tổng student 51.783/102.168.
- Phiên 7 (02/12, 16:55–17:27 UTC, `--hours 0.5` theo owner): 1.382 câu, P1-size/17 2.081/8.514; dữ liệu nguyên
  vẹn, nguồn không đổi, chưa seal. Tổng student 53.165/102.168.
- Phiên 8 (03/12, 11:09–15:30 UTC, `--hours 4` theo owner): 11.216 câu, P1-size/17 xong, P1-size/42 4.783/8.514;
  dữ liệu nguyên vẹn, nguồn không đổi, chưa seal. Tổng student 64.381/102.168.
- Rà soát sau phiên 8: sửa câu cũ về `origin/main` trong STATUS và mục Phase 5 README; runbook FINAL_SUITE ghi độ
  lệch đồng hồ phiên 8 (~8%) và thông lượng 2.600–2.900 câu/giờ thực.
- Phiên 9 (03/12, 15:35–16:15 UTC, `--hours 0.65` theo owner, sau commit `5303190`): 2.005 câu, P1-size/42
  6.788/8.514; dữ liệu nguyên vẹn, nguồn không đổi, chưa seal. Tổng student 66.386/102.168.
- Phiên 10 (04/12, 01:10–05:43 UTC, `--hours 4.25` theo owner): 12.065 câu, P1-size/42 và P1-size/2026 xong, P2/17
  1.825/8.514; dữ liệu nguyên vẹn, nguồn không đổi, chưa seal. Tổng student 78.451/102.168.
- Rà soát sau phiên 10: sửa câu "phiên 3,5 giờ" cũ trong STATUS; runbook FINAL_SUITE ghi độ lệch đồng hồ phiên 10
  (~7%).
- Phiên 11 (04/12, 06:07–10:46 UTC, `--hours 4.65` theo owner): 13.174 câu, P2/17 xong, P2/42 6.485/8.514; dữ liệu
  nguyên vẹn, nguồn không đổi, chưa seal. Tổng student 91.625/102.168.
- Rà soát sau phiên 11: runbook FINAL_SUITE ghi độ lệch đồng hồ phiên 11 (gần như không lệch).
- Phiên 12 (04/12, 11:08–15:29 UTC, `--hours 4.5` làm mức trần): 10.543 câu, P2/42 và P2/2026 xong, `complete: true`.
  **Student hoàn tất 102.168/102.168** (12 hệ thống × 8.514, thứ tự qid trùng `items.jsonl`, answered 100%); nguồn
  không đổi, chưa teacher, chưa seal. SOT §26.1 và runbook FINAL_SUITE ghi student đã xong (thông lượng thực
  2.400–3.000 câu/giờ).
- Phiên 13 (06/12, 07:44–10:39 UTC, `teacher --hours 4` theo owner): **teacher hoàn tất 8.514/8.514** (`complete:
  true`, thứ tự qid trùng `items.jsonl`; outcome answered 8.414, unanswerable 99, cap 1), 2,92 giờ thực; nguồn không
  đổi, chưa seal, chưa chấm. Mọi stage GPU của `final_suite_v1` đã xong; còn `seal`, `score`. README, SOT (đầu
  văn bản, §26.1), MODEL_CARD và runbook FINAL_SUITE đồng bộ trạng thái này.

### Phase 6 final-suite runner — local (01/12/2026)

- ADR-P6-004: `vidoclens.final_suite` (check/authorize/prepare/ocr/students/teacher/seal/score), đăng ký
  `configs/final_suite/runner_v1.json`; test vẫn khóa ở loader, chỉ mở bằng grant đã xác minh; gold sau seal.
- Pilot GPU dev_select 12 QA trùng lịch sử 12/12 (P2/42, P1-full/42 step 96, teacher). Chưa chạy trên test/OOD.
- Đồng bộ toàn repo với trạng thái Phase 6 (SOT v1.22): sửa các câu "chưa tích hợp serving", "scaffold",
  "candidate" đã lỗi thời trong README, STATUS, SOT (§6, D05, §7.4, §8, §10, §13, §16, §17, §22–§26), DECISIONS
  (trạng thái ADR cũ), MODEL_CARD, TEST_PLAN, runbook, README con, YAML tóm tắt, `app/demo.py`, `docker-compose.yml`.
  Pilot dev_select cả 12 hệ thống × 12 QA khớp lịch sử 12/12.
- Rà soát trước final suite: registration ghi đúng step G4 (96 hoặc 191) và luật phiên; `seal` niêm phong thêm
  CLI/registration/loader/OCR client; `score` ghi hash scorer. SOT/README/DATA_ACCESS_REGISTER/TEST_PLAN đồng bộ ADR-P6-003/004.
- Rà soát OpenAI (ADR-P5-004): không còn key trong `.env`, biến môi trường hay venv; gắn nhãn HISTORICAL cho các module
  teacher OpenAI Phase 2; SOT bảng stack, §10, §21.2 và PHASE2_RESULTS ghi rõ OpenAI chỉ là lịch sử.
- Chạy theo phiên: `--hours` cho ocr/students/teacher, `sessions.jsonl`, chặn phiên lệch môi trường, lệnh
  `progress`; runbook `docs/runbooks/FINAL_SUITE.md`.
- Runtime WSL đã cài: Docker, NVIDIA Container Toolkit, Tailscale. Script cài chạy được bằng root, đặt người
  dùng đích qua `VIDOCLENS_USER`, không cần sudo.

### Phase 6 Track B — local (01/12/2026)

- Đăng ký trước `configs/kie/synthetic_kie_v1.json`; `kie.synthetic` render/dedup (201 tài liệu), `kie.normalize`,
  `kie.evaluate` run/score; `/v1/extract` trả `KieResponse` (+2 schemas, 105); web client thêm nút trích xuất.
- Track B một lượt `cascade` trên 201 tài liệu: exact tên 28,9%, địa chỉ 0,5%, ngày 90,0%, tổng tiền 53,7%; document exact 0%.
- Script cài Docker/NVIDIA Container Toolkit/Tailscale cho WSL (`infra/scripts/install_wsl_runtime.sh`), owner chạy với sudo.

### Phase 6 API protection and web client — local (01/12/2026)

- ADR-P6-003: mặc định `cascade`; `X-Access-Code` (SHA-256 trong env), rate limit, CORS allowlist, tắt docs;
  Track B gold = hóa đơn tổng hợp mới; final suite chạy một lần trước demo công khai.
- Web client tĩnh `web/` (readiness, upload, overlay evidence, offline + bộ lưu sẵn rỗng), kiểm trên trình duyệt
  với API FIXTURE. Docker GPU/Funnel chờ owner cài phần mềm hệ thống.

### Phase 6 real serving — local (01/12/2026)

- ADR-P6-002: `serving.pipeline`/`serving.runtime` bọc `cascade()` và các freeze G5; OCR worker riêng
  (`serving.ocr_worker`/`ocr_client`, settings chung `ocr.paddle`); `VqaResponse` contract (+3 schemas,
  103 tổng); API nạp nền, readiness thật, 503 thay 501 cho `/v1/vqa`, 429 khi quá tải; `serving.smoke`.
- Smoke GPU 30 QA dev_calibrate khớp 30/30 OCR/student/fallback/routing, VRAM 9,13 GiB; API smoke uvicorn
  200/503/403. Chưa Docker/Funnel/web client/Track B/final suite.

### Phase 6 deployment decision — docs only (01/12/2026)

- ADR-P6-001 / SOT v1.21 §20.5: demo công khai miễn phí, không thẻ — web client tĩnh (Cloudflare Pages
  hoặc GitHub Pages) gọi inference thật trên PC qua Tailscale Funnel theo khung giờ; mã truy cập, CORS,
  rate limit; trạng thái offline + kết quả lưu sẵn trên ảnh tổng hợp mới. Gradio thành client local tùy chọn.
- Đồng bộ STATUS, README, runbooks, release checklist, test plan, data governance/access register, infra và
  `configs/serving/default.yaml` (chú thích). Chưa có code `web/`, container GPU, tài khoản, URL hay deploy.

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
