# Chạy final suite theo phiên 3–4 giờ (ADR-P6-004)

Final suite chỉ chạy **một lần**, trên một run duy nhất `artifacts/phase6/final_suite_v1`. Run này được chia
thành nhiều phiên ngắn thay vì chạy liền khoảng 33–40 giờ. Mỗi lệnh `ocr`, `students` và `teacher` nhận
`--hours H`. Hết giờ, lệnh dừng sau câu đang chạy, ghi phiên vào `sessions.jsonl` rồi thoát. Gọi lại đúng
lệnh đó thì chạy tiếp từ câu chưa làm, không làm lại và không ghi đè câu đã xong.

Đã kiểm chứng ngày 01/12/2026 với `artifacts/phase6/final_suite_pilot_v3`, dùng dev_select và không cấp
grant. Phiên giới hạn 0,013 giờ dừng ở câu 4/12. Phiên sau chạy nốt 8 câu. Kết quả trùng predictions lịch
sử 12/12.

## Ước tính thời gian

Các số dưới đây ước tính từ pilot 12 QA, chưa phải số đo trên test. Sau mỗi phiên, xem số thật bằng lệnh
`progress`.

| Phần | Khối lượng | Tốc độ pilot | Ước tính |
|---|---|---|---|
| OCR (CPU) | khoảng 1.396 tài liệu (950 ảnh test + 446 tài liệu OOD) | khoảng 10,6 s/tài liệu | khoảng 4 giờ, chạy song song với GPU |
| 1 hệ thống student | khoảng 8.500 câu (khoảng 6.500 test theo bài báo + 2.014 OOD) | khoảng 1,0–1,1 s/câu | khoảng 2,4–2,6 giờ, cộng khoảng 1 phút nạp model mỗi phiên |
| 12 hệ thống student | 12 × khoảng 8.500 câu | như trên | khoảng 29–31 giờ |
| Teacher (fallback 8B) | khoảng 8.500 câu | khoảng 1 s/câu (pilot ngắn, có thể chậm hơn) | khoảng 2,5–4 giờ |
| `seal` và `score` | — | — | dưới 15 phút |

Số câu test thật chỉ biết sau `prepare`, vì loader khóa test cho tới khi có grant.

## Thiết lập trong mỗi shell WSL

Mở một shell WSL mới cho mỗi phiên và chạy:

```bash
cd /mnt/c/Users/Admin/Desktop/ViDocLens
export PYTHONPATH=src
PY=/home/vidoclens/.venvs/vidoclens-ml-repro/bin/python
OCR=/home/vidoclens/.venvs/vidoclens-ocr-repro/bin/python
R=artifacts/phase6/final_suite_v1
```

## Lịch phiên đề xuất (`--hours 3.5`)

| Phiên | Lệnh | Ghi chú |
|---|---|---|
| 0 (khoảng 10 phút) | `$PY -m vidoclens.final_suite authorize --run $R --instruction "<trích nguyên văn lời cho phép của owner>"`, rồi `$PY -m vidoclens.final_suite prepare --run $R` | Chỉ một grant cho mỗi run. Lệnh `prepare` in ra số câu thật |
| 1 | Shell A: `$PY -m vidoclens.final_suite ocr --run $R --ocr-python $OCR --hours 3.5`. Shell B: `$PY -m vidoclens.final_suite students --run $R --hours 3.5` | OCR chạy trên CPU, student chạy trên GPU, hai shell song song |
| 2 | Như phiên 1 | OCR thường xong trong phiên này. Nếu OCR đã xong, lệnh `ocr` thoát ngay |
| 3–9 | `$PY -m vidoclens.final_suite students --run $R --hours 3.5` | Mỗi phiên khoảng 1,3 hệ thống |
| 10–11 | `$PY -m vidoclens.final_suite teacher --run $R --hours 3.5` | Cần OCR đã xong |
| Cuối (khoảng 15 phút) | `$PY -m vidoclens.final_suite seal --run $R`, rồi `$PY -m vidoclens.final_suite score --run $R` | Gold chỉ được mở sau `seal` |

Tổng cộng khoảng 10–12 phiên. Giữa các phiên có thể nghỉ bao lâu cũng được. Lệnh
`$PY -m vidoclens.final_suite progress --run $R` cho biết số câu đã xong ở từng stage và số giờ GPU còn
lại, tính từ thời gian đo thật. Lệnh này đọc được bất cứ lúc nào và không mở gold.

Lưu ý đồng hồ (đo 02/12/2026): `--hours` và thời gian mỗi câu dùng đồng hồ monotonic trong WSL, chạy chậm khoảng
2,1% so với đồng hồ thực. Vì vậy một phiên `--hours 3.5` thường kết thúc sau khoảng 3,6 giờ thực, và thời gian/câu
trong `progress` thấp hơn thực khoảng 2%. Phiên 8 (03/12, `--hours 4`) chênh khoảng 8% (4,34 giờ thực) và phiên 10
(04/12, `--hours 4.25`) khoảng 7% (4,55 giờ thực), còn phiên 11 (04/12, `--hours 4.65`) gần như không lệch (4,65 giờ
thực), nên độ lệch không cố định; khi lên lịch nên dự phòng thêm khoảng 10% thời gian thực. Run `final_suite_v1` thực
tế đạt khoảng 2.400–3.000 câu student mỗi giờ thực (khoảng 10.000 câu mỗi phiên 3,5 giờ), nên 12 hệ thống student cần
khoảng 37–40 giờ thực, tức khoảng 10–11 phiên 3,5 giờ thay vì 7–9 như bảng trên. Thực tế phần student của
`final_suite_v1` xong ở phiên 12 (04/12/2026, gồm các phiên ngắn theo owner), lệnh `students` tự thoát với
`complete: true` trước mức `--hours`. Teacher (phiên 13, 06/12/2026) chạy một phiên `--hours 4`: 8.514 câu trong
2,92 giờ thực (trung vị 1,00 s/câu), nạp model ~1,5 phút. `seal` mất ~14 phút (dựng `derived.jsonl` 8.514 dòng trên
CPU), `score` 17 giây; kết quả ở [PHASE6_FINAL_SUITE_RESULTS](../PHASE6_FINAL_SUITE_RESULTS.md).

## Luật giữa các phiên

- **Không chấm điểm và không mở gold** trước khi chạy `seal`. Không tạo run mới để chạy lại. Predictions
  xem giữa các phiên không được dùng để sửa prompt, checkpoint, ngưỡng hay code.
- **Không sửa runner hoặc các file nguồn** liệt kê trong `run.SOURCES`. Nếu các file này đổi, `seal` sẽ
  từ chối. Chỉ đổi kiểu xuống dòng (CRLF/LF) cũng tính là đổi: pilot v3 bị từ chối niêm phong vì lý do
  này. Vì vậy hãy commit trước phiên 0. Từ phiên 0 tới khi seal, không `git pull`, `checkout`, `stash` hay
  đổi branch. `git commit` và `git push` thì không đụng file đang làm việc nên vẫn được.
- **Không cập nhật Python hoặc package của venv ML.** Một phiên chạy trong môi trường khác với lúc
  `prepare` sẽ bị từ chối ngay khi bắt đầu.
- **Driver NVIDIA và kernel WSL không bị từ chối khi thay đổi,** nhưng mọi thay đổi được ghi vào
  `environment_drift` trong `seal.json` và phải công bố. Nên hoãn cập nhật driver cho tới khi seal xong.
- **Trong lúc phiên đang chạy, không dùng GPU cho việc khác:** không serving, không mở demo, không chạy
  game. Ngoài giờ phiên, dùng PC bình thường.
- **Phiên bị ngắt giữa chừng vẫn an toàn,** dù do Ctrl+C, tắt máy hay mất điện. Chỉ câu đang chạy bị mất;
  gọi lại cùng lệnh để chạy tiếp. Lần ngắt đó không có dòng trong `sessions.jsonl`, chỉ các phiên kết thúc
  bình thường mới được ghi.
- **Giữ máy thức trong phiên.** Đặt Windows không sleep khi cắm điện. Muốn đóng cửa sổ terminal mà phiên
  vẫn chạy thì dùng `nohup $PY -m vidoclens.final_suite students --run $R --hours 3.5 >> $R/students.log 2>&1 &`.
  Lưu ý `wsl --shutdown` hoặc khởi động lại Windows sẽ dừng phiên; trường hợp này vẫn an toàn như ngắt giữa
  chừng.

Kiểm chứng trọn quy trình ngày 01/12/2026 trên `artifacts/phase6/final_suite_pilot_v4` (dev_select, không
grant): prepare → students (2 phiên) → ocr (phiên dừng ở 1/2 tài liệu rồi chạy tiếp) → teacher → seal.
Kết quả: 6 phiên được niêm phong; OCR 2/2, teacher 12/12 và P3/P4 dẫn xuất 12/12 trùng pilot v1; `score`
từ chối chấm pilot.
