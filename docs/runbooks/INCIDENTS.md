# Xử lý sự cố

Runbook cho hệ thống khi chạy demo. Readiness `503` (`model_not_configured`, `model_loading`, `model_load_failed:<Type>`) là trạng thái được công bố, không phải kết quả suy luận.

## Quy trình chung

Ghi thời điểm, request/run ID, release ID, triệu chứng và phạm vi ảnh hưởng; không sao chép chứng từ hoặc secrets vào issue công khai. Chặn tác động đang tiếp diễn, giữ log cần thiết với quyền hạn chế, phục hồi bằng cấu hình đã biết tốt, sau đó xác minh bằng smoke phù hợp. Ghi nguyên nhân, biện pháp ngăn tái diễn và test regression nếu cần.

| Sự cố | Hành động ngay | Kiểm tra trước phục hồi |
|---|---|---|
| GPU OOM / worker chết | Ngừng nhận thêm việc; drain/khởi động worker có kiểm soát; không retry cùng input vô hạn | Pixel/sequence limits, concurrency=1, VRAM rò rỉ; smoke cả ảnh khó |
| OCR lỗi hoặc thiếu evidence | Trả trạng thái phù hợp/abstain; không có external trong v1 | OCR engine/cache version, tọa độ resize, ảnh decode; không coi OCR rỗng là xác nhận không có đáp án |
| Fallback local timeout/OOM | Một lượt, không retry trong request; circuit breaker; abstain, không route sang cloud (ADR-P5-004) | VRAM, deadline 45 s, trạng thái circuit breaker; không đổi luồng routing đã freeze |
| Usage bất thường (lịch sử API) | Không áp dụng cho v1; nếu ADR mới bật external: tắt external routing/silver jobs, giữ local | Reconcile reserved/spent, duplicate request, price version; không reset ledger để chạy tiếp |
| Sai số tiền / sai trường | Tạm dừng release/route có vấn đề; dùng bundle trước hoặc abstain | Raw answer, evidence đúng quyền, semantic field confusion, numeric normalization và snap policy |
| PC tắt / Funnel lỗi (ADR-P6-001) | Web client hiện offline + kết quả lưu sẵn; không chuyển sang host khác hay dịch vụ trả phí | Funnel/tailscaled, compose, readiness; smoke lại qua URL `*.ts.net` trước khi báo online |
| Lạm dụng endpoint công khai | Tắt Funnel; đổi mã truy cập (hash mới trong `.env`), siết rate limit | Log đã redact, số request theo mã; không mở lại khi chưa có giới hạn |
| Readiness fail sau cập nhật | Không chuyển traffic vào bản mới | Base/adapter/processor compatibility, file hash, disk space, GPU driver |
| Nghi lộ key/PII | Dừng đường xuất dữ liệu liên quan; thu hồi/rotate secret và hạn chế log/artifact | Tìm phạm vi truy cập, xử lý cache/backups theo quyền và retention; không đưa dữ liệu lộ vào báo cáo công khai |
| Leakage hoặc metric bug | Đánh dấu run `invalidated`, giữ provenance, dừng claim liên quan | Xác định mọi run bị ảnh hưởng, sửa split/scorer, ADR và rerun nhất quán |

## Thay đổi trong sự cố

Chỉ áp dụng thay đổi tối thiểu để khôi phục. Không âm thầm giảm chất lượng ảnh, đổi model/threshold hoặc bật external để làm readiness xanh. Mọi thay đổi ảnh hưởng prediction phải có config/release version và quay lại acceptance gate.

Sau phục hồi, kiểm tra liveness **và** inference smoke, Track B schema, policy dữ liệu ngoài máy, budget accounting và cleanup upload. Chốt postmortem bằng bằng chứng và chủ sở hữu hành động; không quy lỗi cho “model ngẫu nhiên” khi chưa kiểm tra dữ liệu và pipeline.
