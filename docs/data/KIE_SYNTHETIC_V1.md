# Data card — synthetic KIE v1 (Track B gold)

Đăng ký: [configs/kie/synthetic_kie_v1.json](../../configs/kie/synthetic_kie_v1.json) (ADR-P6-003), ghi trước mọi lượt
model. Đây là **hóa đơn tiếng Việt tổng hợp** do renderer dự án vẽ, không phải hóa đơn thật hay nhãn do người gán.

| Mục | Giá trị |
|---|---|
| Nguồn | `data/synth_receipts.py` (`synth_receipt_v1`), seed 20261201, tham số sinh như lát A OOD v2 |
| Render | 240 tài liệu; giữ 233 có đủ 4 trường in ra và đọc được (7 trường mờ, 1 trường không in) |
| Dedup | Cùng ngưỡng với OOD dedup, so với 9.500 ảnh ReceiptVQA và 200 ảnh lát A OOD v2; 32 tài liệu bị loại, mọi cạnh đều với lát A OOD (29 là mẫu A4 GTGT cùng bố cục), 0 cạnh với ReceiptVQA |
| Bộ đánh giá | **201 tài liệu** (233 − 32); A4 ít hơn phân phối render |
| Trường | `seller_name` (merchant), `seller_address`, `timestamp` (chỉ ngày ở v1), `total_amount` |
| Nhãn | Chữ renderer đã vẽ, nối các dòng bằng một khoảng trắng; tổng tiền chấp nhận thêm giá trị bỏ hậu tố tiền tệ; box glyph sau biến dạng chụp |
| Chuẩn hóa gold | Tổng tiền: số nguyên renderer; ngày: ISO từ datetime renderer |
| Vị trí | Ảnh `data/processed/kie_synthetic_v1/images` (không commit); gold `artifacts/phase6/kie_synthetic_v1`, dedup `artifacts/phase6/kie_synthetic_v1_dedup` (local) |
| Quyền | Nội dung hư cấu; font hệ thống Microsoft chỉ dùng để render pixel, không phát hành ảnh khi chưa rà license font |

**Kết quả v1 (01/12/2026):** Kết quả một lượt `cascade` (`artifacts/phase6/kie_eval_v1/score.json`, 201 tài liệu tổng hợp, không đọc gold khi chạy): exact raw / coverage / selective exact — tên 28,9% / 34,3% / 84,1%; địa chỉ 0,5% / 4,0% / 12,5%; ngày 90,0% / 97,5% / 92,3%; tổng tiền 53,7% / 58,2% / 92,3%; chuẩn hóa đúng: ngày 64,2%, tổng tiền 30,8% (luật null khi mơ hồ); document exact 0% (2 complete/198 partial/1 abstained). Mọi trường answered đều đến từ fallback 8B qua verifier (ngưỡng 1.0), có evidence 100%. Phần lớn abstain là `teacher_verification_failed` (địa chỉ 193/201, tên 132/201): verifier từ chối câu trả lời của fallback; nguyên nhân (nghi do địa chỉ/tên nhiều dòng, thiếu nhãn trường) chưa phân tích từng mẫu. p50/p95 22,6/26,6 s mỗi tài liệu. Kết quả âm trên địa chỉ được báo nguyên trạng; không chỉnh câu hỏi/verifier sau khi xem (đăng ký cấm).

**Hạn chế:** bố cục/font tổng hợp có thể dễ hoặc khó hơn ảnh thật; không có KIE gold người gán; câu hỏi chuẩn cố định,
không tinh chỉnh trên bộ này; một lượt chạy duy nhất ở chế độ `cascade` với pipeline đã freeze.
