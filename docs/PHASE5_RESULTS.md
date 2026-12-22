# Kết quả Phase 5 — ViDocLens

Đóng ngày 30/11/2026. **G5: pass local 5/5** (`artifacts/phase5/g5_v1/g5_audit.json`,
protocol `phase5_g5_audit_v1`). SOT v1.20 §15.4–§15.9, ADR-P5-002…007. Đây là kết quả trên dev
và bộ OOD đã đăng ký; **chưa chạy final suite trên test/OOD** (preregister, `execution_enabled=false`); final suite đã chạy ở Phase 6
và được chấm ngày 06/12/2026 ([kết quả](PHASE6_FINAL_SUITE_RESULTS.md)).
Số liệu chi tiết từng bước ở [STATUS](STATUS.md); lệnh tái lập ở [workflow PC](PHASE5_PC_WORKFLOW.md).

## Hệ thống đã khóa

| Thành phần | Lựa chọn | Partition chọn | Bằng chứng |
|---|---|---|---|
| Student đại diện | P2 seed42, checkpoint step191 (G4) | định trước, không chọn seed tốt nhất | `verify.pc export`, GPU smoke 666/666 token IDs khớp |
| Verifier | `field_lexical_verifier_v2`, candidate `open-tau-010` | dev_select (666 QA) | `verifier_freeze_v2`, owner review blind 97 QA |
| Fallback teacher | Qwen3-VL-8B-Instruct `0c351dd`, image+OCR, NF4, local | dev_select | `fallback_freeze_v1` (ADR-P5-004) |
| Routing | `min_local_score=1.0` | dev_calibrate (1.303 QA/190 ảnh) | `routing_freeze_v1` (ADR-P5-005) |
| OOD | reference OOD v2: 2 lát, 2.014 QA/446 tài liệu | đăng ký trước mọi lượt model | `ood_curated_v2` (ADR-P5-006/007) |
| Final suite | 12 checkpoint G4 + teacher-all, 950 ảnh test, OOD v2 | — | `g5_v1/final_suite_plan.json` |

## Kết quả chính (dev, in-sample cho bước chọn)

| Hệ thống | Partition | Strict EM | Coverage | Selective EM |
|---|---|---:|---:|---:|
| P2 thô (student) | dev_select | 42,94% | 100% | 42,94% |
| P3-check/snap v2 `open-tau-010` | dev_select | 19,37% | 33,18% | 58,37% |
| Fallback 8B image+OCR thô | dev_select | 61,71% | — | — |
| Teacher-all thô | dev_calibrate | 61,63% | 99,69% | 61,82% |
| P4 cascade, ngưỡng 1.0 (= teacher-all qua verifier) | dev_calibrate | 35,61% | 52,42% | 67,94% |

- **RQ3:** verifier đổi coverage lấy precision (selective EM tăng, strict EM giảm); snap 17 lần trên
  dev_select (3 sửa đúng, 3 làm hỏng), **0 chữ số bị sửa** ở cả dev_select và dev_calibrate (22 snap).
  Review người: ~67% câu answered đúng, ~23% nhầm field — giới hạn đã ghi khi freeze.
- **RQ4:** **không được hỗ trợ** trên dev_calibrate. Không điểm lưới nào đạt target (local ≥70%,
  GPU-giây ≤40% teacher-all, EM gap ≤2 pp); student local không cải thiện EM ở mọi ngưỡng, nên luật
  đăng ký trước chọn 1.0: mọi câu qua fallback rồi verifier. Paired EM so teacher thô −26,0 pp
  [−28,7; −23,5]. Chi phí đo bằng GPU-giây; 0 ảnh gửi ra ngoài, 0 USD.

## OOD reference v2

| Lát | Tài liệu | QA | Mẫu kiểm | Gắn cờ | Kết luận |
|---|---:|---:|---:|---:|---|
| A hóa đơn tiếng Việt tổng hợp | 199 | 1.174 | 235 | 2 (0,85%) | đạt |
| B ảnh thật CORD/SROIE, câu hỏi tiếng Việt | 247 | 844 | 169 | 2 (1,18%) | đạt |

Spot-check do assistant thực hiện theo chỉ dẫn owner (`reviewer_type=ai`, quy trình
`configs/ood/ai_spot_check_v1.json`), **không phải human review**. v1 lát B bị loại (7,94%) vì luật dựng
tham chiếu; v2 chỉ sửa luật đó. Không model/OCR/teacher nào của dự án đã chạy trên OOD.

## G5

| Tiêu chí | Kết quả |
|---|---|
| Không sửa digit bằng fuzzy | pass (0/39 snap) |
| External gates được kiểm thử | pass (JUnit 53/53) |
| Teacher cũng được verify | pass (1.299 → 683 answered) |
| Cùng operating point cho test | pass (hash verifier/routing khớp freeze) |
| Không tune trên OOD/test | pass |

## Hạn chế và việc chuyển sang Phase 6

- Routing target không đạt; sản phẩm cascade trả lời ~52% câu với selective EM ~68% trên dev_calibrate.
- OOD không phải hóa đơn tiếng Việt thật do người gán; spot-check bằng AI; lát B là chữ không phải
  tiếng Việt và có thể nằm trong dữ liệu pretrain. Human OOD (§7.5) vẫn là mục tiêu trước release.
- Số dev_select/dev_calibrate dùng để chọn nên lạc quan; ước lượng cuối chỉ đến từ final suite.
- Phase 6 phải nạp đúng các freeze trên (không sửa file nằm trong implementation hash của verifier,
  fallback, routing), chạy final suite một lần, rồi mới báo số test/OOD.
