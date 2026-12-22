# Kết quả final suite `final_suite_v1` (Phase 6, ADR-P6-004)

Final suite chạy **một lần** trên test và OOD theo plan đã preregister ở G5. Không có lần chạy lại, không chỉnh
prompt, checkpoint, ngưỡng hay code sau khi thấy kết quả. Số dưới đây là số cuối cùng, kể cả khi bất lợi.

## Định danh run

| Mục | Giá trị |
|---|---|
| Plan G5 | `1e0e8758c52730c93da76dda937c6ae698f76153181ce6d3ad947d4c4e0a599f` (primary `P2_vs_P1-size`) |
| Grant | 01/12/2026, ghi nguyên văn lời cho phép của owner |
| Phiên | 13 phiên (01/12–06/12/2026), một cấu hình môi trường (`environment_drift` chỉ có WSL kernel 6.18.58.1, driver 617.42) |
| Seal | 06/12/2026 11:03 UTC; `seal.json` SHA-256 `75950a56…c8428b5`; 8.514 câu; `gold_read: false` lúc seal |
| Score | 06/12/2026 11:03 UTC; `score.json` SHA-256 `11a617a4…3b6195`; scorer `152090585c2c…25b74475` (trùng `final_suite/score.py` trên đĩa) |
| Verifier / routing | `a6c7b854…0d08` / `054ac577…a7c6c`; hệ thống đại diện cho P3/P4: `P2/42` |

Khối lượng: test 6.500 QA (950 tài liệu, 673 nhóm trùng lặp) và OOD 2.014 QA (lát cross-lingual 842 QA, lát hóa
đơn tiếng Việt tổng hợp 1.172 QA, trong đó 96 câu không trả lời được). Mỗi câu có đủ 12 hệ thống student, teacher và
P3/P4 dẫn xuất. Metric là `strict_nfc_v1` (không tương thích metric chính thức của bài báo). CI 95% là bootstrap theo
nhóm (receipt hoặc thành phần rò rỉ bảo thủ), 2.000 resample, cố định ba seed, **không** gồm phương sai huấn luyện.

## Test (6.500 QA)

| Arm | EM trung bình ± SD (3 seed) | EM seed 17 / 42 / 2026 | Token F1 TB | ANLS TB |
|---|---:|---|---:|---:|
| L2 | 46,89% ± 0,38 pp | 47,03% / 46,46% / 47,18% | 55,94% | 65,71% |
| P1-full | 41,78% ± 1,02 pp | 42,29% / 40,62% / 42,45% | 50,49% | 62,27% |
| P1-size | 42,81% ± 0,48 pp | 42,82% / 42,32% / 43,29% | 51,32% | 62,39% |
| P2 | 44,27% ± 0,49 pp | 44,45% / 43,72% / 44,65% | 52,88% | 63,06% |

| Hệ thống | EM | Coverage | Selective EM | Trả lời / abstain / lỗi |
|---|---:|---:|---:|---|
| teacher-all (fallback 8B) | 60,60% | 99,40% | 60,97% | 6.461 / 38 / 1 |
| P3-check | 20,65% | 35,48% | 58,20% | 2.306 / 4.194 / 0 |
| P3-snap | 20,66% | 35,48% | 58,24% | 2.306 / 4.194 / 0 |
| P4 (cascade) | 32,92% | 50,83% | 64,77% | 3.304 / 3.196 / 0 |

| So sánh đăng ký trước | Ước lượng (pp) | CI 95% |
|---|---:|---|
| **P2−P1-size, trung bình 3 seed (primary)** | **+1,46** | **[+0,90; +1,90]** |
| P2−P1-size seed 17 / 42 / 2026 | +1,63 / +1,40 / +1,35 | [+0,74; +2,31] / [+0,80; +2,15] / [+0,58; +1,93] |
| P3-check − P2 | −23,08 | [−24,46; −21,75] |
| P3-snap − P3-check | +0,02 | [−0,32; +0,38] |
| P4 − teacher-all | −27,68 | [−29,10; −26,26] |

## OOD (tham chiếu, không phải test chính)

| Lát | L2 | P1-full | P1-size | P2 | teacher-all | P4 EM / coverage / selective |
|---|---:|---:|---:|---:|---:|---|
| Cross-lingual công khai (842 QA) | 76,96% | 77,63% | 77,83% | 77,00% | 87,29% | 47,98% / 55,46% / 86,51% |
| Hóa đơn tiếng Việt tổng hợp (1.172 QA) | 57,78% | 58,15% | 57,16% | 57,50% | 79,65% | 43,87% / 52,88% / 82,95% |

Arm là EM trung bình ba seed. P2−P1-size trên OOD: cross-lingual −0,83 pp [−1,93; +0,24], hóa đơn tổng hợp
+0,34 pp [−0,67; +1,36]; cả hai CI chứa 0. Trên 96 câu không trả lời được của lát hóa đơn: student abstain đúng 0%
(student luôn trả lời), teacher-all 62,5%, P3 64,6%, P4 78,1%. P3-snap kém P3-check 2,04 pp [−3,08; −1,11] trên lát
này (44 lần snap).

## Đọc kết quả

- **Primary đạt hướng đăng ký:** P2 hơn P1-size trên test +1,46 pp, CI nằm trên 0, dương ở cả ba seed. Mức tăng nhỏ
  hơn dev (+2,40 pp ở G4). Không có hiệu ứng rõ trên OOD.
- **L2 vẫn cao nhất trong các student:** L2 (chỉ gold, 3.053 lượt gold) hơn P2 khoảng 2,6 pp trên test, cùng chiều
  với dev (P2−L2 −2,65 pp ở G4). Đây không phải so sánh primary nên không có CI đăng ký; silver chưa thay được thêm
  lượt gold.
- **Cascade đúng như hạn chế đã freeze (ADR-P5-005):** routing ngưỡng 1.0 đưa mọi câu sang fallback
  (`local_answers` 0 ở cả ba lát), nên P4 tốn đúng bằng teacher-all (test 7.047 giây generation) mà EM thấp hơn
  27,68 pp vì verifier abstain gần một nửa số câu. Selective EM của P4 (64,77%) cao hơn teacher-all (60,97%) nhưng
  coverage chỉ 50,83%.
- **Verifier cắt coverage mạnh:** P3-check chỉ giữ 35,48% câu trả lời của P2/42, selective EM 58,20%. Snap gần như
  không đổi gì trên test (145 lần, +0,02 pp).
- Teacher-all có 1 lỗi trên test, là câu chạm giới hạn độ dài (`cap`) khi sinh.

## Hạn chế (ghi trong `score.json`)

- Một campaign duy nhất; bootstrap theo nhóm cố định seed, không gồm phương sai huấn luyện.
- P3/P4 dùng P2 seed 42 do verifier freeze ràng buộc; seed khác chưa kiểm.
- P4 là replay phản thực tế, không có hàng chờ hay độ trễ; chi phí tính bằng giây GPU generation.
- OOD là bộ tham chiếu (tổng hợp + công khai không phải tiếng Việt), spot-check do AI, không phải human review.
- Verifier/routing chọn trên dev không đạt target routing đã đăng ký (ADR-P5-005).

`artifacts/` không được commit; bằng chứng nằm ở `artifacts/phase6/final_suite_v1/` trên PC owner (`seal.json`,
`score.json`, predictions, `derived.jsonl`, `sessions.jsonl`).
