# Phase5 PC — tích hợp và bridge

26/11/2026 · SOT v1.15 §15.4 / ADR-P5-002. Cập nhật 30/11: G5 đạt local (ADR-P5-007).
Tooling remote c2540fd đã tích hợp lên main G4 bằng file-level changes;
không merge nhánh nền Phase2, không sửa trainer/teacher/filter/evaluator cũ.

## Protocol

Dev_select dùng cohort Phase3 666QA/100components. P2 seed42/step191 là representative
định trước P5 metrics, không chọn best seed. Verifier tối đa3 dòng; raw numeric không
fuzzy sửa. Calibration toàn1.303QA/190ảnh chỉ sau freeze. SOT/ADR mới ưu tiên
các defaults4dòng và toàn dev_select trong handoff laptop lịch sử.

## Export thật, không gọi model

Tại repo root, dùng Windows .venv/Scripts/python.exe:

```text
python -m vidoclens.verify.pc export --output artifacts/phase5/NEW_EXPORT
```

Kiểm G4 và12result hashes, chọn checkpoint từ evidence G4, kiểm checkpoint/processor/
training plan và raw predictions. Kết quả pool/binding/student/provenance/manifest
immutable. Latency là lần inference lịch sử cache-miss, không là latency replay mới.
Đã export666 observations vào artifacts/phase5/integration_v1, không model/API call.

## Verifier và freeze

Dùng CLI trong PHASE5_OFFLINE_WORKFLOW nhưng paths thật:
archive=data/raw/receiptvqa/ReceiptVQA_annotations.zip;
frozen=data/splits/receiptvqa_containment_v1;
inventory=data/manifests/receiptvqa_ingestion_v1/images.jsonl.
Mọi prepare/audit/freeze-verifier trên dev_select thêm
`--cohort artifacts/phase3/dev_protocol_v2.json`.
Dùng pool/binding/student đã export và OCR đúng100documents; không cung cấp toàn
OCR corpus. Candidate `profile`, `verify`, `audit`, human error review trước
`freeze-verifier`. Không coi schema hợp lệ là chọn/freeze đã hoàn tất.

### Verifier v2 đã chạy (ADR-P5-003)

v1 (`configs/verifier/selection_v1.json`) answered 8/666, lưu ở `artifacts/phase5/verifier_v1`.
v2 chạy đủ 8 candidate của `configs/verifier/selection_v2.json` ở `artifacts/phase5/verifier_v2`,
`G` là bốn đối số archive/frozen/inventory/cohort ở trên:

```text
python -m vidoclens.verify select-verifier --registration artifacts/phase5/verifier_v2/registration.json --candidate open-tau-010=artifacts/phase5/verifier_v2/open-tau-010.bundle ... (đủ 8) G --output artifacts/phase5/verifier_v2/candidate_selection.json
python -m vidoclens.verify review-packet --bundle artifacts/phase5/verifier_v2/open-tau-010.bundle --registration artifacts/phase5/verifier_v2/registration.json --images-archive data/raw/receiptvqa/rotated_images.zip --key-output artifacts/phase5/verifier_v2/review_sampling_key_PRIVATE.json G --output artifacts/phase5/verifier_v2/human_review
```

**Dựng lại 30/11 (ADR-P5-004):** `verify.pc export --output artifacts/phase5/integration_v2` (chỉ
`fallback_profile_sha256` đổi; pool/666 observations giữ nguyên), `profile` + `verify` cho 8 config
`artifacts/phase5/verifier_v2/candidates/*.json`, `select-verifier` và `review-packet` vào
`artifacts/phase5/verifier_v2_rebind`. Decisions, metrics, ranking và 97 mẫu review trùng bản cũ;
bản `verifier_v2` cũ giữ làm lịch sử, không freeze được.

**Owner làm:** mở `artifacts/phase5/verifier_v2_rebind/human_review/review.html` bằng trình duyệt,
tự xem ảnh, điền đủ 97 mẫu, nhập tên, tick xác nhận rồi lưu JSON (ví dụ
`artifacts/phase5/verifier_v2_rebind/human_review_completed.json`). Không mở file sampling key trước khi
điền xong. Sau đó:

```text
python -m vidoclens.verify review-summary --packet-dir artifacts/phase5/verifier_v2_rebind/human_review --key artifacts/phase5/verifier_v2_rebind/review_sampling_key_PRIVATE.json --review artifacts/phase5/verifier_v2_rebind/human_review_completed.json --output artifacts/phase5/verifier_v2_rebind/human_review_summary.json
python -m vidoclens.verify freeze-verifier --bundle artifacts/phase5/verifier_v2_rebind/open-tau-010.bundle --registration artifacts/phase5/verifier_v2_rebind/registration.json --selection artifacts/phase5/verifier_v2_rebind/candidate_selection.json --review-packet artifacts/phase5/verifier_v2_rebind/human_review --review-key artifacts/phase5/verifier_v2_rebind/review_sampling_key_PRIVATE.json --review artifacts/phase5/verifier_v2_rebind/human_review_completed.json G --selected-by "<owner>" --rationale "<đánh đổi đã review>" --output artifacts/phase5/verifier_freeze_v2
```

Nếu review cho thấy lỗi nghiêm trọng (ví dụ nhầm field có hệ thống), không freeze; ghi lý do
và lập version verifier mới thay vì đổi sang candidate khác.

## Fallback teacher local (ADR-P5-004)

Key OpenAI hết hạn ngày 30/11; fallback chọn trong `configs/verifier/fallback_selection_v1.json`
(đăng ký trước metric). Tải 8B: `python scripts/download_phase5_fallback.py`. Sau đó, với
`D=artifacts/phase5/fallback_pilot_v1`:

```text
python -m vidoclens.verify.fallback snapshot --model-id Qwen/Qwen3-VL-8B-Instruct --revision 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b --output D/snapshots/Qwen3-VL-8B-Instruct.json
python -m vidoclens.verify.fallback profile --candidate q8b-image-ocr --snapshot D/snapshots/Qwen3-VL-8B-Instruct.json --registration configs/verifier/fallback_selection_v1.json --output D/profiles/q8b-image-ocr.json
# WSL ML venv, một GPU process; D/run_pilot.sh chạy lần lượt 3 candidate
python -m vidoclens.verify.fallback run --profile D/profiles/q8b-image-ocr.json --registration configs/verifier/fallback_selection_v1.json --ocr artifacts/phase4/dev_ocr_v1.jsonl --output D/q8b-image-ocr
python -m vidoclens.verify.fallback select --registration configs/verifier/fallback_selection_v1.json --run q8b-image=D/q8b-image --run q8b-image-ocr=D/q8b-image-ocr --run q4b-image-ocr=D/q4b-image-ocr --verifier-bundle artifacts/phase5/verifier_v2/open-tau-010.bundle --output D/selection.json
```

Freeze (replay `select`, từ chối nếu không candidate nào qua gate):

```text
python -m vidoclens.verify.fallback_freeze --registration configs/verifier/fallback_selection_v1.json --selection D/selection.json --run q8b-image=D/q8b-image --run q8b-image-ocr=D/q8b-image-ocr --run q4b-image-ocr=D/q4b-image-ocr --verifier-bundle artifacts/phase5/verifier_v2/open-tau-010.bundle --output artifacts/phase5/fallback_freeze_v1
```

Đã chạy 30/11: chọn và freeze `q8b-image-ocr` (61,71% so P2 42,94%). Từ đây `verify.pc export/infer`
bind profile này; thiếu freeze thì từ chối. Bundle/review verifier v2 cũ mang binding A3 nên phải
export và dựng lại trước human review.

`run` không đọc gold, kiểm snapshot hash, cohort, OCR source và binding G4; giữ raw text, failure
nằm trong mẫu số, chi phí ghi 0 USD/0 ảnh gửi ngoài. `select` là bước duy nhất đọc gold (qua
evaluator) và replay rule đã đăng ký; verified-teacher và tập student abstain chỉ là số báo cáo.

## Inference thật khi được chạy

WSL ML-repro Python3.11.14, một GPU process, model local pinned. Không đổi stack:

```text
python -m vidoclens.verify.pc infer --partition dev_select --output artifacts/phase5/NEW_INFERENCE
python -m vidoclens.verify.pc infer --partition dev_calibrate --profile artifacts/phase5/VERIFIER_FREEZE/profile.json --output artifacts/phase5/NEW_CALIBRATION
```

Runner tái dùng runtime/collator cũ, extract ảnh từ archive theo stem duy nhất và
verify SHA bytes; không đọc gold. Calibration kiểm selection hash, cohort report,
real binding và frozen source trước load GPU. Output mới, partial không có complete
manifest; không auto resume/overwrite. Manifest mới chỉ publish sau đủ predictions.
GPU smoke dev_select (`artifacts/phase5/inference_dev_select_v1`) tái tạo 666/666 answers và
output token IDs của G4 P2-42 step191; p50/p95 1,04/2,21 s, cold load 34,7 s, load peak
reserved 3,50 GB. Đây là kiểm runner, không phải metric mới; calibration đã chạy 30/11 (mục dưới).

## Hash và bảo toàn

`python -m vidoclens.verify.integrity` kiểm257source files của commit G4 f91c2df
so manifest checks lịch sử; chỉ cho phép khác newline UTF-8 và báo exceptions.
Đồng thời kiểm1.523files preservation. Đây là lịch sử, không certify source Phase5.
HTML mới dùng LF; không rewrite G4 manifests/checks. Historical eval.phase4 giữ
byte-exact checks, không chạy nó trên source mới rồi đổi checksum để pass.

## Calibration và routing dev_calibrate (ADR-P5-005, đã chạy 30/11)

Verifier đã freeze ở `artifacts/phase5/verifier_freeze_v2` (`F=.../profile.json`), `G` = archive/
frozen/inventory (không `--cohort`). Lưới/luật đăng ký trước: `configs/verifier/routing_grid_v1.json`.

```text
# WSL ML-repro, GPU: student
python -m vidoclens.verify.pc infer --partition dev_calibrate --profile F --output artifacts/phase5/calibration_student_v1
# WSL OCR-repro, CPU: OCR cùng cấu hình dev
python -m vidoclens.verify.calibration ocr --profile F --output artifacts/phase5/calibration_ocr_v1
# WSL ML, GPU: teacher-all bằng fallback local đã freeze
python -m vidoclens.verify.calibration teacher --profile F --ocr-dir artifacts/phase5/calibration_ocr_v1 --output artifacts/phase5/calibration_teacher_v1
python -m vidoclens.verify.calibration routing-plan --profile F --registration configs/verifier/routing_grid_v1.json --output artifacts/phase5/routing_plan_v1.json
python -m vidoclens.verify prepare --partition dev_calibrate --profile F G --output artifacts/phase5/calibration_v1/pool.json
python -m vidoclens.verify verify --pool artifacts/phase5/calibration_v1/pool.json --student artifacts/phase5/calibration_student_v1/student.json --ocr artifacts/phase5/calibration_ocr_v1/ocr.jsonl --profile F --output artifacts/phase5/calibration_v1/verification
python -m vidoclens.verify routing-grid --bundle artifacts/phase5/calibration_v1/verification --teacher artifacts/phase5/calibration_teacher_v1/teacher.json --plan artifacts/phase5/routing_plan_v1.json G --output artifacts/phase5/calibration_v1/routing_grid
python -m vidoclens.verify.calibration routing-rule --grid artifacts/phase5/calibration_v1/routing_grid --registration configs/verifier/routing_grid_v1.json
python -m vidoclens.verify routing-select --grid artifacts/phase5/calibration_v1/routing_grid --threshold 1.0 G --selected-by "Minh" --rationale "<hạn chế>" --output artifacts/phase5/routing_freeze_v1
```

Kết quả: không điểm nào đạt target; rule → 1.0; owner freeze kèm hạn chế (số ở STATUS).

## OOD reference, preregistration và G5 (ADR-P5-006)

Đăng ký trước: `configs/ood/reference_ood_v1.json`. `O=artifacts/phase5/ood_reference_v1`,
`R=--registration configs/ood/reference_ood_v1.json`.

```text
# Một lần, interpreter có pyarrow (venv tạm, không là dependency dự án)
python -I scripts/extract_public_ood.py --root . --registration configs/ood/reference_ood_v1.json
python -m vidoclens.verify.ood_reference public R --output O/public
python -m vidoclens.verify.ood_reference synthetic R --output O/synthetic   # Windows, font đã ghim
# WSL OCR-repro (cần NumPy): dedup với toàn inventory ReceiptVQA
python -m vidoclens.verify.ood_reference dedup R --slice O/synthetic --slice O/public --output O/dedup
python -m vidoclens.verify.ood_reference build R --slice O/synthetic --slice O/public --dedup O/dedup --output O/set
python -m vidoclens.verify.ood_reference spot-packet --set O/set --output artifacts/phase5/ood_spotcheck_v1
```

**Owner làm:** mở `artifacts/phase5/ood_spotcheck_v1/review.html`, với mỗi mẫu tự đọc trên ảnh,
bấm hiện tham chiếu, chấm Đúng/Sai/Không chắc (Sai/Không chắc cần lý do), nhập tên, tick hai xác
nhận rồi lưu JSON (`phase5-ood-spotcheck.json`). Sau đó:

```text
python -m vidoclens.verify.ood_reference curate --set O/set --packet artifacts/phase5/ood_spotcheck_v1 --submission <file JSON> --output artifacts/phase5/ood_curated_v1
python -m vidoclens.verify preregister --routing-freeze artifacts/phase5/routing_freeze_v1 --ood-curation artifacts/phase5/ood_curated_v1 --systems artifacts/phase5/g5_v1/final_systems.json --frozen data/splits/receiptvqa_containment_v1 --inventory data/manifests/receiptvqa_ingestion_v1/images.jsonl --output artifacts/phase5/g5_v1/final_suite_plan.json
python -m vidoclens.verify.g5 audit --verifier-freeze artifacts/phase5/verifier_freeze_v2 --routing-freeze artifacts/phase5/routing_freeze_v1 --calibration-grid artifacts/phase5/calibration_v1/routing_grid --dev-bundle artifacts/phase5/verifier_v2_rebind/open-tau-010.bundle --failure-tests artifacts/phase5/g5_v1/failure_tests.xml --final-suite artifacts/phase5/g5_v1/final_suite_plan.json --ood-registration configs/ood/reference_ood_v1.json --ood-curation artifacts/phase5/ood_curated_v1 --frozen data/splits/receiptvqa_containment_v1 --output artifacts/phase5/g5_v1/g5_audit.json
```

### Spot-check bằng AI và reference OOD v2 (ADR-P5-007, đã chạy 30/11)

Owner giao assistant chấm theo `configs/ood/ai_spot_check_v1.json`. Công cụ tạo tờ chấm blind/reveal
lưu cùng bằng chứng ở `artifacts/phase5/ood_spotcheck_ai_v1/tools/sheets.py` (ignored). v1: bài chấm
`artifacts/phase5/ood_spotcheck_ai_v1/phase5-ood-spotcheck.json`, curate với
`--blind-readings artifacts/phase5/ood_spotcheck_ai_v1/blind_readings.jsonl` → lát B bị loại. v2 dùng lại
lát A v1 và dựng lại lát B:

```text
python -m vidoclens.verify.ood_reference public --registration configs/ood/reference_ood_v2.json --output artifacts/phase5/ood_reference_v2/public
# WSL ml-repro (NumPy)
python -m vidoclens.verify.ood_reference dedup --registration configs/ood/reference_ood_v2.json --slice artifacts/phase5/ood_reference_v1/synthetic --slice artifacts/phase5/ood_reference_v2/public --output artifacts/phase5/ood_reference_v2/dedup
python -m vidoclens.verify.ood_reference build --registration configs/ood/reference_ood_v2.json --slice artifacts/phase5/ood_reference_v1/synthetic --slice artifacts/phase5/ood_reference_v2/public --dedup artifacts/phase5/ood_reference_v2/dedup --output artifacts/phase5/ood_reference_v2/set
python -m vidoclens.verify.ood_reference spot-packet --set artifacts/phase5/ood_reference_v2/set --output artifacts/phase5/ood_spotcheck_v2
```

Sau khi chấm lát B v2 (lát A chuyển phán quyết v1 khi trùng khớp tuyệt đối), curate vào
`artifacts/phase5/ood_curated_v2` rồi preregister/G5 như trên với `--ood-curation` v2,
`--ood-registration configs/ood/reference_ood_v2.json` và `--failure-tests artifacts/phase5/g5_v1/failure_tests_v2.xml`.
Đã chạy 30/11: cả hai lát đạt, G5 5/5 đạt local (số ở STATUS).

`systems.json`: `python -m vidoclens.verify.g5 systems --output artifacts/phase5/g5_v1/final_systems.json`
(12 checkpoint G4 + fallback đã freeze). `failure_tests.xml`: pytest JUnit của `test_cascade`,
`test_api`, `test_fallback_local`. Lát không đạt spot-check → không preregister; tạo version mới.

## Chuyển sang Phase 6 (Phase 5 đã đóng 30/11/2026)

- Serving nạp routing freeze, live timeout/circuit tests; API/KIE/final evaluation ở Phase 6.
- Deploy theo ADR-P6-001 (SOT §20.5): web client tĩnh + Docker GPU trên PC qua Tailscale Funnel, theo khung giờ.
- Human OOD trên hóa đơn tiếng Việt thật (§7.5) khi có nguồn hợp lệ; đường `ood-packets`/`ood-curate`
  vẫn dùng được.
