# Trạng thái ViDocLens

> **Bản lưu lịch sử đến 22:56 ngày 02/11/2026.** Các trạng thái “chưa đạt”, counts kiểm thử và chỉ dẫn bước tiếp theo bên dưới phản ánh từng thời điểm cũ. Hiện trạng có thẩm quyền ở [STATUS.md](STATUS.md); không cập nhật lại các mốc này cho giống hiện tại.

Ngày cập nhật: **02/11/2026, 22:56 (Asia/Saigon, UTC+07:00)** · Chủ dự án: Nguyễn Hữu Gia Minh · **G0 và G1 đạt; Phase 1 hoàn tất 100% theo phương án dùng AI được chủ dự án yêu cầu, SOT v1.7/ADR-021**. Mục **Đóng G1 bằng AI** là hiện trạng mới nhất; các mốc trước giữ lịch sử. Nhãn AI không là human gold hoặc full OOD benchmark.

**Chỉ dẫn hiện hành:** chủ dự án đã cho phép cài WSL2/Ubuntu, môi trường ML/OCR riêng và tải ảnh/trọng số cần thiết. Quyền này thay chỉ dẫn giữ nguyên hệ thống trước đó và tiếp tục có hiệu lực sau reboot. Giữ driver NVIDIA hiện tại; không tự khởi động lại máy, không gọi API trả phí hoặc bật public hosting.

Chỉ dẫn mới “sử dụng AI để hoàn thành toàn bộ phase 1” cho phép thay human review tại G1 bằng quy trình AI có provenance, kiểm tra chéo local và adjudication. Không đổi reviewer AI thành người; human validation phục vụ nghiên cứu/release vẫn chưa thực hiện.

[SOURCE_OF_TRUTH.md](../SOURCE_OF_TRUTH.md) quy định phạm vi và kiến trúc. Tài liệu này chỉ ghi tiến độ có bằng chứng; kế hoạch không được đánh dấu thành kết quả.

## Hiện trạng

| Hạng mục | Trạng thái | Bằng chứng / việc còn thiếu |
|---|---|---|
| Ý tưởng gốc | Đã tiếp nhận | `PROJECT_OVERVIEW.md` được giữ làm lịch sử |
| Thiết kế và cấu trúc repo | SOT v1.7, ADR-021 | G1 dùng AI theo chỉ dẫn mới; containment không nhận semantic duplicates, AI không là human gold |
| Kiểm thử local mới nhất | **Linux 205 passed; Windows 198 passed/7 skipped**, Ruff pass | NumPy cases chạy đủ Linux; warning Starlette/httpx; GitHub CI chưa chạy |
| Kiểm kê môi trường | Đã kiểm tra trước và sau reboot | Ubuntu 24.04.5/WSL2 nhận RTX 3060; Python ML/OCR 3.11.14, driver 617.42 giữ nguyên; không có Docker |
| ReceiptVQA: annotations và ảnh | Đã full decode/CRC toàn 9.500 ảnh và xuất inventory | Raw/pixel hashes, EXIF/RGB, 7 aliases; 9.465 exact groups, 15 nhóm xuyên split |
| ReceiptVQA: quyền sử dụng | Đã xác minh tuyên bố nguồn; chưa hoàn tất kiểm tra từng mục đích | README tác giả ghi research-only, CC BY-NC-SA 4.0; ZIP annotations không có README/LICENSE; external processing/PII còn mở |
| Môi trường WSL | Đã hoạt động, không cần reboot tiếp | WSL 3.0.3, kernel 6.18.54.1-1; 12 GB RAM/8 CPUs/4 GB swap; hai venv chính và hai venv dựng lại |
| Khảo sát Phase 0 | Hoàn tất scoping review 12 công trình | Search log/matrix trong LITERATURE.md; đã cập nhật định vị trước prior art DocVAL; chưa tái lập các paper |
| Access register / dự toán | Đã lập | DATA_ACCESS_REGISTER.md phân biệt quyền theo mục đích; PHASE0_BUDGET.md ghi công thức/kịch bản và API cap = 0 |
| Audit có thể chạy lại | Đã triển khai và chạy trên ZIP thật | Module `vidoclens.data.audit_receiptvqa`; report `data/manifests/receiptvqa_annotations_recheck.json` pass, khớp số/hash lần trước |
| CSV loader và gold boundary | Đã triển khai | `ReceiptQuestion` không có trường gold; manifest cấp gold theo receipt/group; đã load train/dev thật; test bị khóa |
| Metric CPU | Strict + compatible, bootstrap và R1 | 260 parity fixtures; 686 QA train diagnostic, không phải student/test accuracy |
| Contracts/schema | 27 schemas hiện hành | OOD source/QA, input không reference, output và adjudication; AI không được thành human gold |
| Phase 1 split/dedup | Frozen containment v1 | 19.496 constraints, 4.527 train_fit/2.873 quarantine; semantic review chưa đầy đủ |
| Git local | Đã khởi tạo nhánh `main` | Chưa có commit/remote; dữ liệu/cache/venv được kiểm tra Git ignore |
| OCR và mô hình local | OCR Phase 1 100/100; 38 dòng có AI reference và local second pass | CER AI 11,9565% trên selected lines, human CER chưa có; baseline có lỗi dấu/merge/missed lines/ảnh xoay |
| OOD khởi đầu | **3 ảnh nguồn Commons / 24 QA**, có rights và cross-source audit | 18 answerable + 6 unanswerable; 24/24 second AI review, adjudication; không dùng train/final benchmark |
| Phase 1 gate | **Đạt — `g1_ai_review_v1`** | `artifacts/phase1/g1_ai_gate_v2.json`; scope SOT §7.5/ADR-021 |
| Teacher và chi phí API | Chưa chạy | Có candidate local 4B dự phòng; chưa chọn API snapshot, chưa có usage pilot hoặc budget trả phí được duyệt |
| Huấn luyện / benchmark | Chưa model training/final benchmark | Có R1 training diagnostic; chưa student accuracy hoặc kết quả H1–H4 |
| API inference thực | Chưa triển khai | Scaffold không được trả đáp án giả hoặc báo model sẵn sàng |
| Deployment GPU | Chưa thực hiện | Có offline GPU smoke; chưa có release bundle/container/API model backend |

## Bằng chứng bàn giao foundation

Đây là kết quả lịch sử khi dựng foundation; sau đó đạt 35 tests khi bổ sung audit và 114 tests khi bổ sung loader/metrics.

- `python -m pytest -q`: **24 passed**.
- `python -m ruff check .` và `python -m ruff format --check .`: **pass**.
- `python -m vidoclens doctor`: chạy được; `inference_ready=false`; chưa cài Torch/Transformers/PaddleOCR/Gradio vào venv kiểm tra.
- 9 cấu hình YAML và 6 JSON Schema đã đọc hợp lệ; JSON Schema được tái xuất sau khi sửa contracts.
- API health/input validation được kiểm tra bằng TestClient; Docker CLI không có trên máy nên chưa chạy container. Workflow CI đã tạo, chưa chạy trên GitHub.
- Lượt dựng foundation trước đó không tải dữ liệu/trọng số, không gọi API trả phí, không train, không gửi email hoặc public dịch vụ. Lượt hiện tại đã tải riêng annotations theo yêu cầu; chưa tải ảnh/weights.

## Audit Phase 0 — môi trường máy

Đo trực tiếp trong khoảng **16:22–16:25, ngày 02/11/2026 (UTC+07:00)**. RAM/VRAM trống và GPU utilization chỉ là snapshot, thay đổi theo ứng dụng đang chạy. Chưa thực hiện inference hoặc training để đo tài nguyên của ViDocLens.

| Hạng mục | Kết quả thực tế | Bằng chứng / ý nghĩa |
|---|---|---|
| Hệ điều hành | Windows 11 Pro, 64-bit, `10.0.26300` | `Get-CimInstance Win32_OperatingSystem` |
| CPU | Intel Core i5-14400F; 10 cores, 16 logical processors | `Get-CimInstance Win32_Processor` |
| RAM | 31,76 GiB tổng; khoảng 16,82 GiB còn trống lúc đo | CIM ComputerSystem/OperatingSystem; không phải RAM đã dành riêng cho ML |
| Ổ đĩa | C: NTFS; 464,65 GiB tổng; 284,19 GiB trống | `Win32_LogicalDisk`, ổ local được phát hiện trong lượt kiểm tra |
| GPU | NVIDIA GeForce RTX 3060, 12.288 MiB VRAM, compute capability 8.6 | `nvidia-smi --query-gpu=... --format=csv`; khớp cấu hình đầu vào |
| VRAM khả dụng | 1.548 MiB đang dùng; 10.566 MiB free tại snapshot | GPU đang phục vụ desktop/WDDM; không coi toàn bộ 12 GB là trống |
| Driver | NVIDIA 617.42; NVIDIA-SMI báo CUDA UMD 13.4 | Đây là thông tin driver, không chứng minh toolkit/PyTorch CUDA đã cài hoặc tương thích |
| CUDA toolkit | Không có `nvcc` trên PATH; không thấy thư mục CUDA ở đường dẫn cài đặt thông dụng | Chưa kiểm kê mọi vị trí tùy chỉnh; không cần đổi driver cho audit này |
| Virtualization | `HypervisorPresent=true` | Có hypervisor; chưa chứng minh WSL GPU passthrough hoạt động |
| WSL/Linux | `wsl --status` trả exit code 50: WSL chưa được cài | Có `wsl.exe` nhưng `--version`, `--status`, `--list --verbose` đều báo chưa cài; chưa có môi trường Linux được xác minh |
| Docker | Không có CLI trên PATH; không thấy Docker Desktop tại đường dẫn thông dụng hoặc các service Docker đã kiểm tra | Chưa có Docker runtime khả dụng được xác minh; chưa chạy container |
| Python mặc định và `.venv` | Python 3.14.9; Python mặc định thuộc Miniconda | `python --version`, interpreter của `.venv` |
| Python bổ sung | Python 3.12.10 qua Windows launcher | `py -0p`, `py -3.12 --version`; chưa kiểm kê mọi Conda env, chưa có Python 3.11 cho ML được xác minh |
| Công cụ | Conda 26.9.4; Git 2.56.0.windows.2; không có `uv` trên PATH | Chỉ kiểm kê, không cài hay nâng cấp |
| Git của dự án tại lúc inventory | Chưa được khởi tạo thành Git repository | Lúc 16:22–16:25 `git rev-parse` trả exit 128; lượt bổ sung sau đó đã `git init --initial-branch=main`, chưa commit |

**Các package trong `.venv` dự án:** Pydantic 2.14.2, FastAPI 0.162.0, Pillow 12.3.0, pytest 9.2.0, Ruff 0.17.3. Không tìm thấy distributions Torch, Transformers, PEFT, Accelerate, bitsandbytes, PaddleOCR, PaddlePaddle và Gradio trong venv này. Kết luận này không áp dụng cho mọi môi trường Python khác trên máy.

Trong lượt kiểm kê 16:22–16:25 đã chạy lại `python -m vidoclens doctor`: `inference_ready=false`, `reason=model_not_configured`, `docker_cli_found=false`, `nvidia_smi_found=true`. Khi đó chỉ thay tài liệu nên không chạy lại bộ 24 tests foundation. Lượt bổ sung công cụ audit sau đó đã chạy 35 tests, ghi ở mục bên dưới.

**Kết luận môi trường:** phần cứng dự kiến đã được xác nhận. Môi trường ML Linux/WSL2, Python 3.11 theo SOT và GPU framework vẫn chưa được thiết lập/kiểm chứng. Chưa thể kết luận student QLoRA vừa VRAM hoặc OCR hoạt động.

## Audit Phase 0 — truy cập ReceiptVQA lúc 16:22–16:25

### Nguồn và điều kiện công bố

Đã mở [repository tác giả](https://github.com/phong-lt/LiGT_VQA), đối chiếu [README tại commit cố định](https://github.com/phong-lt/LiGT_VQA/blob/5b4376b455ed82e16b2285fca5d8b4b25ee3a3af/README.md) và kiểm tra HTTP trực tiếp từ máy local, không đăng nhập Google và không dùng cookie/credential cá nhân.

- Commit `main` quan sát được: `5b4376b455ed82e16b2285fca5d8b4b25ee3a3af`, ngày commit `2025-04-05T15:06:26Z`.
- README cố định trả HTTP 200, 2.810 bytes; SHA-256: `8d2150531e24c6d797d52cb39bb59c5c41e566fa7144ddfc9370119e6b6b7fc6`.
- Tác giả công bố mục đích nghiên cứu và giấy phép **CC BY-NC-SA 4.0**. Đây là tuyên bố nguồn đã kiểm tra, không phải kết quả đọc license bên trong archive.
- Đã đọc [license deed](https://creativecommons.org/licenses/by-nc-sa/4.0/) và [legal code](https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.en): có điều kiện ghi công, phi thương mại và ShareAlike khi chia sẻ bản phái sinh; giấy phép không tự cấp mọi quyền về privacy/publicity.

Chưa xác nhận quyền xử lý ảnh qua API bên thứ ba cho workflow cụ thể, tình trạng PII, điều khoản riêng trong archive hoặc điều kiện phát hành adapter. Chưa chuyển các cờ quyền dữ liệu thành `approved` trong pipeline. Việc nghiên cứu local, truyền ảnh ra ngoài, công bố dữ liệu và sử dụng thương mại phải được phân biệt; chưa đưa ra kết luận rằng mọi mục đích đều được phép hoặc đều bị cấm.

### Truy cập và file quan sát được

[Thư mục Google Drive chính thức](https://drive.google.com/drive/folders/1mWTKRWm0FDmw1I200ixIjFzg3ij7wcy-) trả HTTP 200 và hiển thị danh sách khi truy cập ẩn danh từ máy này. Web reader chỉ hiển thị trang Drive tối giản, vì vậy đã kiểm tra thêm HTML công khai bằng HTTP local. Kích thước trong bảng là **giá trị giao diện Drive hiển thị**, không phải số byte đã tải/kiểm kê.

| Mục | Kích thước hiển thị | Kiểm tra tải trực tiếp | Kết luận |
|---|---|---|---|
| [ReceiptVQA_annotations.zip](https://drive.google.com/file/d/1-LJyQ27HNmfCCuE1AAnwF2WYm84VlWPS/view) | 1,4 MB | HEAD HTTP 200, `application/octet-stream`, `Content-Length: 1516419`, attachment đúng tên file | Download endpoint khả dụng tại lúc kiểm tra; chưa đọc body ZIP |
| [raw_images.zip](https://drive.google.com/file/d/1-29bUveglWuLCeh_sETwtU5bDXOfCGQ8/view) | 15,59 GB | HEAD HTTP 200 nhưng là HTML; GET giới hạn chỉ đọc trang xác nhận file lớn | Google Drive báo không quét virus được vì file lớn; chưa xác nhận/tải archive |
| [rotated_images.zip](https://drive.google.com/file/d/1neyVdo9Lp1yTvLjqm1dG8oiszy-eE27M/view) | 3,79 GB | HEAD HTTP 200 nhưng là HTML; GET giới hạn chỉ đọc trang xác nhận file lớn | Cùng trạng thái như raw_images; chưa xác nhận/tải archive |
| [features/](https://drive.google.com/drive/folders/1uw7v_tVAaszkDSvt5MdtpgWAImoy4Tq1) | Không hiển thị kích thước | Thấy trong listing gốc; chưa mở nội dung | Không kết luận về số file hoặc quyền tải bên trong |

GET của hai archive ảnh chỉ đọc HTML xác nhận tương ứng 2.461 và 2.466 bytes; không đọc bytes ảnh/ZIP. Các HTTP 200 này **không chứng minh tải toàn bộ archive thành công**. Chưa gặp trang yêu cầu đăng nhập/cấp quyền ở các bước đã kiểm tra; chưa kiểm tra quota hoặc tính toàn vẹn tải xuống.

**Kết luận tại thời điểm 16:25:** link tải được xác minh đến listing và bước download/confirmation; chưa cần mặc định gửi email xin quyền truy cập kỹ thuật. Khi đó `data/raw/` chỉ có `.gitkeep`. Lượt tải/audit annotations được thực hiện sau đó và ghi ở mục kế tiếp; chưa tải ảnh hoặc thực hiện dedup ảnh.

### Phạm vi thực hiện

Lượt kiểm kê 16:22–16:25 chỉ chạy chẩn đoán local và HTTP đọc metadata/trang công khai. Không thay cấu hình hệ thống, cài WSL/Docker/CUDA, tải dataset/weights, gọi API trả phí, gửi email hoặc khởi tạo Git trong lượt đó.

## Audit Phase 0 — archive annotations đã tải

Được người dùng yêu cầu tải/kiểm tra riêng annotations. Tải xong lúc **16:37:58**, hoàn tất thống kê lúc **16:38:44 ngày 02/11/2026, UTC+07:00**. Archive và manifests chỉ nằm local trong các thư mục payload đã được `.gitignore` loại trừ.

| Kiểm tra | Kết quả |
|---|---|
| Archive | [ReceiptVQA_annotations.zip](../data/raw/receiptvqa/ReceiptVQA_annotations.zip), tải ẩn danh từ link chính thức |
| Kích thước | 1.516.419 bytes nén; 6.891.879 bytes nội dung chưa nén |
| SHA-256 | `226f7dcc6421115da254b2809dc9ebfd138be0c2f175a9c1c12f7a46ae6127ea` |
| ZIP integrity | `ZipFile.testzip()` pass cho toàn bộ members; không phát hiện đường dẫn thoát thư mục/symlink |
| Thành phần | Một entry thư mục và ba CSV train/dev/test; không có ảnh hoặc file thực thi |
| Điều khoản kèm ZIP | Không có README/LICENSE hoặc tài liệu ngoài ba CSV; quyền vẫn tham chiếu nguồn tác giả đã kiểm tra |
| Định dạng | CSV UTF-8 không BOM, phân tách dấu phẩy; parser CSV xử lý quoted newlines |
| Giải nén | Đọc CSV trực tiếp trong bộ nhớ; không extract ra filesystem, không sửa archive |
| Provenance | [Download manifest](../data/manifests/receiptvqa_annotations_download.json), [audit manifest](../data/manifests/receiptvqa_annotations_audit.json); có hash từng CSV |

CRC và SHA-256 ghi nhận tính toàn vẹn/provenance của bản tải; tác giả chưa cung cấp checksum đối chiếu trong các nguồn đã đọc, nên đây không phải xác thực bằng checksum độc lập từ tác giả.

### Số lượng thực trong archive

| Split | QA rows | Unique image_id | Unique filename | Unique question_id |
|---|---:|---:|---:|---:|
| Train | 51.886 | 7.600 | 7.600 | 23 |
| Dev | 6.426 | 950 | 950 | 26 |
| Test | 6.500 | 950 | 950 | 21 |
| Tổng QA / hợp ID ảnh và tên file | **64.812** | **9.500** | **9.500** | Không cộng vì question_id được tái sử dụng |

Đây là **số ảnh được annotation tham chiếu**, không phải số ảnh đã tải hoặc giải mã. Tổng QA khớp mô tả chính của bài gốc; không dùng con số 68.412 ở bảng bất nhất của bài để sửa dữ liệu.

### Kết quả kiểm tra schema và IDs

- Header chính xác: cột đầu **không tên**, `image_id`, `question_id`, `filename`, `question`, `answer`.
- Cột không tên là số thứ tự `0..N-1`, khởi động lại ở từng split; không dùng làm qid toàn cục.
- `question_id` được lặp giữa các ảnh. Cặp `(image_id, question_id)` duy nhất trong từng split; `image_id` không giao nhau giữa split. Loader tương lai dùng ID có namespace dataset/version + cặp này, giữ IDs nguồn để truy vết.
- Không có ô rỗng/chỉ whitespace trong sáu cột, không có dòng thừa field; các ID số parse được. Mapping `image_id ↔ filename` là 1–1 ở mức annotation đã kiểm tra.
- Không có giao nhau `image_id` hoặc `filename` giữa train/dev/test. Chưa có bytes ảnh nên **chưa thể kết luận hết rò rỉ/ảnh trùng**, đặc biệt crop/resize và trùng MC-OCR.
- CSV không cung cấp bbox/evidence, question type hoặc answer type. Các trường này chưa được coi là có gold sẵn.
- Chỉ kiểm tra cấu trúc văn bản trên **train**: 879 đáp án chứa newline; không có literal `¡sep¿`; question/answer train đều NFC theo kiểm tra. Không suy ra mọi newline là một đáp án nhiều phần hoặc tự thay newline bằng separator.
- Dev/test chỉ được xử lý tự động để kiểm tra schema, số lượng, ID và sự hiện diện nhãn; không in nội dung QA, không phân tích lỗi model hoặc dùng để chọn prompt/ngưỡng. Archive chứa test answers phải tiếp tục tách khỏi teacher/student inputs.

Đã kiểm tra code nguồn tác giả ở commit đã ghi: loader dùng answer string; tìm literal `¡sep¿`/thao tác thay newline trong 47 file Python không thấy kết quả. Đây chưa phải xác nhận evaluator parity hay chứng minh không có preprocessing ngoài repository. SOT/ADR được bổ sung lưu ý định dạng thực để giữ raw CSV và để gate normalization/evaluator mở.

### Phần đã hoàn thành và phần còn thiếu

**Hoàn thành:** truy cập và tải annotations, provenance, CRC, thống kê split/ID/schema, xác định archive không kèm tài liệu điều khoản.

**Còn thiếu:** tải ảnh và kiểm tra khớp filename, decode/chất lượng/redaction, khử trùng theo nội dung xuyên nguồn, xác minh normalization với scorer, kiểm tra từng quyền sử dụng ngoài local research. Vì vậy Phase 0 chưa đạt toàn bộ G0; chưa đánh dấu gold image–QA corpus đã sẵn sàng.

## Phương án môi trường đã chuẩn bị — chưa cài

Xem [ENVIRONMENT_SETUP_PLAN.md](ENVIRONMENT_SETUP_PLAN.md). Phương án gồm WSL2 + Ubuntu 24.04 LTS, Python 3.11, venv VLM và OCR CPU riêng, tài nguyên WSL đề xuất 12 GB RAM/8 logical CPUs/4 GB swap, bộ package ứng viên có version, các bước smoke và phục hồi. Mức tài nguyên là đề xuất, chưa áp dụng.

Đã kiểm tra metadata package và tài liệu chính thức để lập kế hoạch; **chưa cài package, chưa resolve lock, chưa thử GPU compatibility**. Có gate riêng xác minh tiếng Việt ở phiên bản OCR dự kiến. Driver Windows, WSL, Python hiện tại, PATH, registry, firewall và cấu hình hệ thống không bị sửa. Không tạo `.wslconfig`, không chạy apt/pip install/WSL install hoặc reboot.

## Bổ sung Phase 0 — hoàn tất phần không cần cài/tải ảnh

1. **Khảo sát:** [LITERATURE](LITERATURE.md) có 12 công trình, query log, tiêu chí nhận/loại, phần đã đọc và giới hạn. DocVAL đã có validated distillation; SOT v1.1/ADR-013 điều chỉnh định vị đóng góp, giữ RQ1–RQ4 và hidden-gold boundary.
2. **Quyền và nhánh thay thế:** [DATA_ACCESS_REGISTER](DATA_ACCESS_REGISTER.md) tách benchmark/train-label/external/release; có phương án gold dự phòng và candidate teacher local Qwen3-VL-4B-Instruct (ADR-014), chưa tải hoặc thử. Model cards 2B/4B đã lưu theo revision vào cache local cùng hashes; không có model weights. MIT là đề xuất code license, chưa áp dụng/public.
3. **Dự toán:** [PHASE0_BUDGET](PHASE0_BUDGET.md) có công thức API/compute, scenario giả định và khoản chưa đo; không dùng giá giả định như giá dịch vụ. API vẫn disabled, budget 0.
4. **Protocol:** [PHASE0_PILOT_PROTOCOL](PHASE0_PILOT_PROTOCOL.md) quy định mẫu train, quarantine pilot khỏi audit holdout, GPU/OCR measurements và điều kiện đạt; chưa thực thi. Full OCR 100 ảnh/evaluator ở G1, full train ở các phase sau.
5. **Công cụ audit:** [audit_receiptvqa.py](../src/vidoclens/data/audit_receiptvqa.py) chỉ đọc ZIP, CRC/hash, schema/counts/ID/mapping/cross-split checks; kiểm tra newline/NFC riêng train. Output không có question/answer hoặc IDs từng receipt; không extract/download/normalize và không ghi đè archive/report cũ. Lệnh trong [scripts README](../scripts/README.md).
6. **Tái kiểm tra thật:** [recheck manifest](../data/manifests/receiptvqa_annotations_recheck.json) có `status=pass`, tổng 64.812 QA, 9.500 ID ảnh; SHA-256 archive và ba CSV khớp bản audit trước. Không phát hiện overlap image_id/filename; đây vẫn chưa phải image dedup.
7. **Môi trường core và Git:** lưu inventory 34 distributions/Python 3.14.9 tại [core inventory](../artifacts/phase0/core_environment_inventory.json), không gọi là lock. Khởi tạo Git local `main`; chưa commit, chưa remote. `git check-ignore` xác nhận annotation ZIP, manifests, cache metadata, artifacts và venv bị ignore; marker/README thư mục vẫn có thể version-control.

**Kiểm tra lịch sử sau bổ sung Phase 0, trước lượt loader/metrics:**

| Lệnh trong `.venv` Windows | Kết quả |
|---|---|
| `python -m pytest -q` | **35 passed**, một warning Starlette/httpx; 11 tests audit gồm gold không bị xuất, giữ nguyên ZIP, reused qid hợp lệ, duplicate/overlap/missing/malformed/mapping lỗi, member path lạ và chống ghi đè report |
| `python -m ruff check .` | Pass |
| `python -m ruff format --check .` | Pass, 53 files đã đúng format |
| `python -m pip check` | Không có broken requirements trong core venv |
| `python -m vidoclens doctor` | `inference_ready=false`, `model_not_configured`; Torch/Transformers/PaddleOCR/Gradio chưa có |

Đã kiểm tra 30 file Markdown: UTF-8 hợp lệ, code fences cân bằng, không có liên kết local bị thiếu. So sánh hai manifests xác nhận hash/split counts khớp; checksum `PROJECT_OVERVIEW.md` không đổi. Danh sách Git candidates không có payload data/cache/artifacts hoặc `.env`/venv; chưa có file tracked/commit/remote.

Không cài package/hệ điều hành, đổi driver/PATH/registry/firewall, tải ảnh/weights, gọi API trả phí, gửi email, push/public hosting hoặc chạy GPU trong lượt bổ sung này. Chỉ đọc nguồn công khai, sửa repo, chạy CPU tests/audit và khởi tạo `.git` local. `PROJECT_OVERVIEW.md` giữ nguyên.

## Triển khai CSV loader và EM/F1/ANLS — 17:20 ngày 02/11/2026

Thực hiện theo yêu cầu mới: xây loader/metric trên Windows, giữ nguyên hệ thống và chưa tải ảnh/weights. Tài liệu sử dụng và định nghĩa protocol: [ANNOTATION_LOADER_AND_METRICS](ANNOTATION_LOADER_AND_METRICS.md). SOT v1.2 và ADR-015/016 đã cập nhật cùng contracts.

### Thành phần đã triển khai

- [CSV loader](../src/vidoclens/data/receiptvqa.py): đọc CSV từ ZIP hiện có, không extract; kiểm tra schema/IDs/CRC, namespace theo archive hash; giữ raw và NFC question riêng, raw answer không đổi newline/delimiter.
- `load_questions` chỉ trả `ReceiptQuestion` không có trường gold. `load_silver_questions` chỉ lấy `train_fit` ngoài gold groups; `load_training_examples` chỉ lấy gold groups trong `train_fit` được chọn bằng `ReceiptAccessPlan`.
- Manifest phải khớp archive hash, phủ đúng toàn bộ selected split, không chia một receipt/duplicate group sang nhiều policy. Plan được revalidate ở boundary; test/dev/audit không thể gán gold training.
- [Gold evaluator access](../src/vidoclens/eval/receiptvqa_gold.py) tách khỏi loader câu hỏi; chỉ mở `audit_holdout`/`dev_select`/`dev_calibrate`. Test/OOD bị chặn trước khi đọc archive, chưa có override mở test.
- [Metric implementation](../src/vidoclens/eval/metrics.py): NFC EM, Counter token F1, Levenshtein ANLS với `d < 0.5`, max trên full alternatives; giữ multipart raw. Aggregate join theo qid, reject unknown/duplicate, missing/abstain/error vẫn trong mẫu số; zero coverage → selective EM null.
- Bảy schema mới (question/access plan/gold/supervised example/prediction/scores/summary), tổng **13 schema**. `EvaluationSummary` kiểm tra count/coverage/denominator nhất quán và luôn ghi `official_compatible=false`.

### Kiểm chứng trên archive thật và tests

Lúc **17:20:14 (UTC+07:00)** đã chạy loader train/dev, kiểm tra output fields của mọi record và IDs duy nhất. [Loader verification](../artifacts/phase1_annotations/loader_verification.json) chứa metadata tổng hợp; không có QA text, gold dump hoặc prediction giả.

| Split | QA đọc thành công | Receipt IDs | Qid duy nhất | Gold fields trong question output |
|---|---:|---:|---:|---|
| Train | 51.886 | 7.600 | 51.886 | Không |
| Dev | 6.426 | 950 | 6.426 | Không |
| Test | Không đọc qua loader | Không áp dụng | Không áp dụng | API bị chặn |

Hash archive giữ nguyên `226f7dcc6421115da254b2809dc9ebfd138be0c2f175a9c1c12f7a46ae6127ea`; checksum overview không đổi. Các gold training/evaluation views được kiểm tra bằng **fixtures synthetic**, chưa sinh partition manifest trên dataset thật hoặc chọn gold budget khi chưa image dedup.

| Kiểm tra local mới nhất | Kết quả |
|---|---|
| `python -m pytest -q` | **114 passed**, 1 warning Starlette/httpx; không gọi API/model |
| `python -m ruff check .` | Pass |
| `python -m ruff format --check .` | Pass, 61 files |
| `python -m pip check` | Không có broken requirements trong core venv |
| Export và so sánh JSON schema với Pydantic | **13/13 khớp** |
| `python -m vidoclens doctor` | `inference_ready=false`; Torch/Transformers/PaddleOCR/Gradio chưa có |

Đã đọc bốn file scorer upstream tại commit cố định: Accuracy/F1 mean references; F1 dùng set-token overlap; ANLS gọi package ngoài. Các khác biệt với multiset/max-reference `strict_nfc_v1` đã ghi trong protocol/ADR. **Chưa chạy scorer tác giả hoặc xác nhận official parity**, chưa cài dependency của scorer, chưa chấm prediction thật.

Gold protection là boundary API/serialization, không phải ACL: raw ZIP vẫn chứa answers; người có quyền filesystem có thể đọc nó. Không coi manifest `receipt_only` là chứng nhận image dedup. Tại mốc kiểm tra CPU 17:20, chưa chạy train/OCR/GPU, tải ảnh/weights, cài package/WSL, sửa hệ thống, gửi dữ liệu ra API hay triển khai public. Kết quả cài/tải sau đó được ghi ở mục tiếp theo.

## Triển khai WSL và artifacts Phase 0 — 21:00–21:07 ngày 02/11/2026

Đã thực thi sau khi chủ dự án cho phép cài/tải. Token shell ban đầu không elevated; gọi WSL installer qua Windows RunAs, installer kết thúc exit 0. Không thay driver hoặc tự reboot.

### Môi trường cần khởi động lại

- WSL hiện báo **3.0.3.0**, kernel **6.18.54.1-1**, default version 2.
- CIM: `VirtualMachinePlatform.InstallState=1`, `HypervisorPresent=true`; Windows xuất hiện `RebootPending` sau cài (trước cài false).
- Lệnh `wsl --install -d Ubuntu-24.04 --no-launch` trả exit 0 với thông báo thay đổi chỉ có hiệu lực sau reboot. `wsl --list --verbose` vẫn chưa có distribution; không gọi Ubuntu đã cài xong.
- Đã tạo mới `C:\Users\Admin\.wslconfig` (trước đó chưa có), giới hạn WSL2 memory 12 GB, processors 8, swap 4 GB theo phương án. Chưa chạy VM để đo hiệu lực.
- Driver vẫn NVIDIA 617.42. Chưa cài framework/Linux Python hoặc OCR; không có environment lock đã smoke.
- Bằng chứng: [WSL inventory](../artifacts/phase0/wsl_pre_reboot_state.json), [Ubuntu install attempt](../artifacts/phase0/wsl_ubuntu_install_attempt.json).

### Ảnh và pilot local

Đã tải [rotated_images.zip](../data/raw/receiptvqa/rotated_images.zip) từ Drive tác giả, **4.071.333.203 bytes**, SHA-256 `731bc35c3525c6a067363aa77ccf49189932773976148adea9994ad8e2861a5e`. Không tải raw_images.zip. Dùng rotated archive cho pilot kỹ thuật; chưa xác nhận parity với preprocessing benchmark gốc (ADR-017).

- 9.500 ảnh đã đọc, CRC và `Pillow.verify()` pass. 9.493 filenames khớp trực tiếp; 7 annotations `.png/.jpeg` khớp stem duy nhất với `.jpg` trong archive. Mapping được ghi, không sửa CSV hoặc đoán theo thứ tự.
- **9.465 SHA-256 ảnh duy nhất; 15 nhóm trùng bytes xuyên split.** Theo policy SOT, có **19 ảnh train cần quarantine** trước lập train/silver manifest. Không có ảnh dev trùng test theo byte-hash lần này. Chưa kiểm tra pixel/near duplicate hoặc nguồn ngoài, chưa tuyên bố G1 đạt.
- Chọn **20 nhóm chỉ thuộc official train**, seed 42 trên danh sách hash đã sắp xếp, loại nhóm chạm dev/test. Lưu 20 ảnh vào `data/processed/receiptvqa/phase0_pilot/`, đã decode đầy đủ; input pilot có image/question, không có gold answers. Quarantine các nhóm này khỏi audit holdout tương lai. Mẫu chưa được phân tầng độ khó/kiểm tra OCR trực quan.
- Manifests local: [download](../data/manifests/receiptvqa_rotated_download.json), [image audit](../data/manifests/receiptvqa_rotated_image_audit.json), [image mapping/hash](../data/manifests/receiptvqa_rotated_image_manifest.json), [duplicate groups](../data/manifests/receiptvqa_exact_duplicate_groups.json), [pilot](../data/manifests/receiptvqa_phase0_pilot.json). Không commit ảnh/QA payload.

### Student weights

Đã tải **11 files, 4.266.647.442 bytes** cho `Qwen/Qwen3-VL-2B-Instruct` tại revision `89644892e4d85e24eaac8bacfd4f463576704203`, gồm weights/processor/tokenizer/config/README. File `model.safetensors` 4.255.140.312 bytes có SHA-256 **khớp LFS upstream**: `7de1838c87a5349b016c26a1c3f7d2bc400a3d485f95ef39a7059ffd734977a0`.

[Model download manifest](../artifacts/models/Qwen3-VL-2B-Instruct/89644892e4d85e24eaac8bacfd4f463576704203/download_manifest.json) lưu size/hash từng file. Chưa nạp model, chưa có VRAM/latency hoặc đáp án model; chưa tải teacher 4B/OCR weights. Các kết quả 114 tests/13 schemas ở trên là lượt CPU trước đó; lượt này kiểm tra artifacts thật và tài liệu, không tuyên bố đã chạy GPU/CI.

## Hoàn tất Phase 0 sau reboot — 02/11/2026, kiểm chứng lúc 21:33

### Nền Linux và môi trường thật

Chủ dự án đã reboot Windows. `wsl --install -d Ubuntu-24.04 --no-launch` hoàn tất; Ubuntu 24.04.5 chạy dưới WSL2 và nhận GPU. Đã tạo user thường `vidoclens` (UID 1000, password login locked, không sudo group), đặt làm default WSL user. Distro administration dùng `-u root`; inference dùng user thường. Không đổi driver, PATH Windows, Python Windows hoặc cài Linux NVIDIA driver.

Python 3.11.14 managed build 20251028 qua uv 0.9.6; hai venv `/home/vidoclens/.venvs/vidoclens-ml` và `vidoclens-ocr`. Cài `python3-venv`, `ca-certificates` trong distro. Paddle import ban đầu thiếu `libgomp.so.1`; cài đúng `libgomp1` rồi import/inference pass. Warning thiếu ccache không chặn inference. Không cần CUDA toolkit/Docker. Ổ C còn **275.114.172.416 bytes (~256,21 GiB)** ở lượt kiểm tra 21:33.

Nguồn version, hashes, cấu hình và lệnh thực tế trong [runbook](PHASE0_ENVIRONMENT.md), [inventory sau reboot](../artifacts/phase0/environment_post_reboot.json). Student dùng lại weights đã tải; OCR mới tải 10 files tổng **96.570.324 bytes**, hai revision cố định, weights hash khớp LFS upstream; model cards khai báo Apache-2.0. Không tải teacher 4B.

### Kết quả pilot và giới hạn

Hai lượt đầu: `student_nf4_01` và `ocr_cpu_01`. Sau dựng lại, chạy **tuần tự** `student_nf4_repro_02` rồi `ocr_cpu_repro_02`. Bảng dưới lấy lượt dựng lại, mỗi engine một warm-up riêng bị loại khỏi latency; mỗi mẫu một ảnh/câu hỏi, concurrency 1.

| Bằng chứng | Student GPU | OCR CPU |
|---|---|---|
| Kết quả thực | **20/20 generation có nội dung, không OOM** | **20/20 có text/box/confidence; 1.004 spans** |
| Runtime | 300 Linear4bit NF4 + double quant, BF16, SDPA; toàn bộ 625 parameter tensors ở CUDA | Paddle/PaddleOCR/PaddleX 3.2.0; CPU 4 threads; MKLDNN off |
| Profile | Pixel area ≤262.144; output cap 128; seed 42, greedy | Detector PP-OCRv5_server_det, recognizer latin_PP-OCRv5_mobile_rec; `vi` mapping kiểm chứng; max side 960 |
| Latency warm p50 / p95 | Generation **4,407 / 6,319 s**; tổng **4,478 / 6,366 s** | Tổng **7,283 / 8,529 s** |
| Model load | 26,720 s, không gồm import/hash và CUDA probe trước load | 0,720 s, không gồm import/hash trước load |
| Memory | Peak allocated **1.668.071.936 bytes (~1,55 GiB)**; peak reserved **2.311.061.504 (~2,15 GiB)** | Peak RSS quan sát tại các mốc mẫu **1.162.506.240 bytes (~1,08 GiB)** |
| Lỗi/giới hạn | **7/20 outputs chạm 128 tokens**; không coi đầu ra cắt là đáp án đầy đủ | Mất dấu/ký tự tiếng Việt, tách một dòng thành nhiều spans; chưa đánh giá CER |

Đây là số đo feasibility trên host dùng GPU chung với Windows; CUDA peak là của PyTorch, không phải peak VRAM toàn máy. OCR RSS là snapshot sau từng mẫu, không phải bộ đo peak liên tục. Model load được đo trong process mới, không xóa OS filesystem cache. Không có EM/F1/ANLS/CER, quality threshold, train backward/loss-mask/save-resume hoặc kết quả teacher.

Đã xem contact sheet 20 ảnh: có hóa đơn dài, chữ nhỏ/mờ, nghiêng/phối cảnh, giấy nhăn và dấu tiếng Việt. Không thay danh sách theo model output. Review chi tiết text/box trên hai ảnh train ghi ở [visual review](../artifacts/phase0/ocr_visual_review.json): tiêu đề mất dấu/ký tự, số tiền trong các box được xem có trường hợp giữ đúng. Đây là review định tính, không phải OCR gold hoặc certification toàn corpus. Raw OCR/predictions không sửa; summary OCR tự động vẫn ghi `visual_review_complete=false`, bằng chứng review được lưu riêng có phạm vi cụ thể.

Artifact chính: [student summary](../artifacts/phase0/student_nf4_repro_02/student_smoke.json), [student profile](../artifacts/phase0/student_nf4_repro_02/profile.json), [OCR summary](../artifacts/phase0/ocr_cpu_repro_02/ocr_smoke.json), [OCR profile](../artifacts/phase0/ocr_cpu_repro_02/profile.json). Per-sample files giữ raw output, dimensions/tokens, latency, memory/error/truncation; các payload chỉ nằm local, bị Git ignore.

### Khóa và dựng lại môi trường

- [ML hash lock](../infra/requirements/phase0-ml-linux-py311.lock): 71 third-party packages; [OCR hash lock](../infra/requirements/phase0-ocr-linux-py311.lock): 91 packages. Local project được cài editable riêng `--no-deps`, không bịa package wheel hash.
- Hai venv mới hậu tố `-repro` được tạo bằng Python 3.11.14, `uv pip sync --require-hashes --only-binary :all:` từ locks; pip check pass và freeze **khớp** môi trường ban đầu.
- Đã chạy lại cả hai pilot 20 ảnh trong venv mới. **20/20 student raw answers/output tokens và 20/20 canonical OCR results khớp chính xác** giữa hai lượt. Lưu source snapshots/hash của runner ở lượt tái lập, không chỉ một path trỏ code có thể đổi.
- [Reproducibility verification](../artifacts/phase0/reproducibility_verification.json) ghi đối chiếu thật. Đây là dựng lại venv trên cùng host/driver/distro, không tuyên bố đã kiểm tra một máy hoặc OS khác.

### Kiểm tra code và giới hạn phạm vi

**130 tests pass** trên Windows Python 3.14.9 và Linux Python 3.11.14. Thêm 16 tests kiểm tra pilot reject gold fields, duplicate IDs/hash, train/dev/test overlap, file tampering, path traversal và ghi đè evidence. Ruff lint/format, pip check và shell syntax pass; **14 schemas** tái xuất từ Pydantic. Còn một warning Starlette/httpx trong suite; chưa chạy GitHub CI.

Đã loại `artifacts/cache/data/reports` khỏi Ruff để không format model cards hoặc evidence đã hash. `.gitignore` chặn cả README upstream trong `artifacts/models/`; code, locks và docs được giữ trong source. `PROJECT_OVERVIEW.md` không đổi. [Kiểm tra cuối](../artifacts/phase0/final_verification.json) xác nhận 14 schemas, YAML, UTF-8/liên kết local và payload ignore. Doctor/API readiness vẫn false vì chưa tích hợp offline model runner vào server; không giả readiness thành công.

## Chuyển tiếp từ Phase 0 sang Phase 1

G0 đã đóng, không cần reboot/cài lại môi trường. Chủ dự án yêu cầu tái kiểm tra rồi bắt đầu Phase 1 ngay; kết quả ingestion/mapping, exact graph/quarantine và draft được ghi ở mục mới bên dưới. Bước còn lại là near review, final split, pilot OCR 100 ảnh, evaluator parity và R1; không coi draft hoặc smoke là G1 hoàn tất.

Teacher local 4B vẫn là nhánh dự phòng có điều kiện theo ADR-014, phải pilot trước sinh silver. API budget vẫn 0, external disabled; không phát sinh API trả phí/hosting. QLoRA train smoke thuộc G3, Docker/API/demo/deploy thuộc các phase sau. Mốc kế hoạch G0 08/11/2026 đã hoàn thành sớm; lịch phase sau chưa tự điều chỉnh hoặc đặt automation.

## Gate Phase 0 — đã đóng

- [x] Đã kiểm kê CPU/GPU/driver/RAM/đĩa và runtime hiện có, ghi giới hạn của kết quả.
- [x] Đã xác minh nguồn ReceiptVQA, điều kiện công bố, listing công khai và bước tải từng archive chính.
- [x] Đã tải/audit annotations và rotated images, lưu SHA-256, mapping và exact duplicates.
- [x] WSL2/Ubuntu/GPU hoạt động; hai môi trường ML/OCR tách biệt, driver giữ nguyên.
- [x] Literature matrix/search log 12 công trình đủ định vị thận trọng Phase 0; không chứng minh novelty hay thay review cuối.
- [x] Phân biệt quyền benchmark, train-label, external, release; ghi nhánh teacher local có điều kiện trong ADR-014.
- [x] Có dự toán và protocol pilot cụ thể; API cap 0, model/price không được chốt bằng suy đoán.
- [x] Audit annotations chạy lại được và có tests; Git local đã init, payload được ignore.
- [x] Có ảnh pilot train khớp QA, nguồn research và mapping/CRC/decode đã kiểm tra; không cấp quyền external/public.
- [x] Student weights/processor/tokenizer và OCR models tải theo revision/hash; 11 student files được đối chiếu lại.
- [x] Candidate student suy luận được trên GPU 12GB; có latency/VRAM/truncation và không CPU fallback.
- [x] OCR tiếng Việt smoke trên ảnh thật, có qualitative review dấu/số/box và ghi lỗi; quality pilot thuộc G1.
- [x] Môi trường ML/OCR smoke, hash locks, dựng lại hai venv mới và chạy lại pilot thành công.

**Kết luận: Phase 0 hoàn tất 100% theo gate G0 của SOT, ngày 02/11/2026.** Kết luận giới hạn ở nền móng/feasibility và môi trường tái lập trên host này; không biến lỗi OCR/truncation thành accuracy đạt, không bỏ near-dedup/quarantine G1 hoặc training/deploy gates về sau.

## Tái kiểm tra G0 và bắt đầu Phase 1 — 02/11/2026

### Audit G0 độc lập

Đã đối chiếu SOT §22/G0, literature/search log, access register, budget, protocol và artifacts; không chỉ đọc checkbox. [Re-audit artifacts](../artifacts/phase0/gate_reaudit_20261102.json) kiểm tra lại SHA-256 **2 archives, 21 model files, 20 ảnh pilot**, manifest train-only, source snapshots, per-sample results và lock hashes. OCR review nằm ở artifact riêng với phạm vi hai ảnh chi tiết/contact sheet 20 ảnh, không coi cờ tự động false là đã có gold OCR.

[Live/runtime và metric audit](../artifacts/phase0/gate_reaudit_live_and_metrics.json) xác nhận Python 3.11.14/Torch 2.8.0+cu126/CUDA 12.6 vẫn chạy finite matmul trên RTX 3060, driver 617.42; **71 ML và 91 OCR third-party packages hiện cài khớp freeze**. Pip check cả hai venv dựng lại pass. Tính lại latency percentiles và memory maxima từ từng sample, khớp summaries. Bộ 130 tests trước thay đổi vẫn pass. Không chạy lại toàn bộ inference chỉ để lặp bằng chứng vừa có.

**Kết luận re-audit: G0 đạt, không có gate Phase 0 còn thiếu.** Training feasibility, chất lượng OCR/student, final evaluator/deploy là gate về sau; 7 outputs bị cắt và lỗi OCR đã được ghi, không suy thành accuracy đạt. Không cần tải thêm hoặc sửa hệ thống để bắt đầu Phase 1.

### Ingestion và dedup đã thực thi

- Chạy `vidoclens.data.ingest_receiptvqa` trên toàn rotated archive trong venv Linux đã khóa, 4 workers/bounded batches; **9.500 ảnh/64.812 QA**, CRC và full decode pass. Tất cả JPEG/RGB, không có EXIF cần xoay; dimensions/aliases trong [data card](data/RECEIPTVQA_ROTATED_V1.md).
- Tính raw SHA-256 và canonical pixel SHA-256 sau EXIF/RGB/bỏ metadata; **9.465 unique hashes cho cả hai**, 7 filename aliases giữ mapping tường minh. Canonical pixels chỉ ở RAM, không giả có processed image files hoặc re-encode raw.
- `vidoclens.data.split_draft` nối **9.465 exact groups**, trong đó 29 nhóm nhiều ảnh và **15 nhóm xuyên official split**. Quarantine trong draft **19 ảnh train/126 QA**; không xóa ảnh/đổi CSV hoặc sửa official test.
- pHash toàn ảnh threshold 6 và crop giữa 80% threshold 4 đã định trước chạy, tạo **19.391 candidate pairs**, **6.959 xuyên official split**. Tất cả pending review, không auto-merge; cùng template có thể tạo false positives. Chưa OCR/feature matching đầy đủ cho crop/rotation hoặc dedup các nguồn chưa nhập.

Artifacts local: [ingestion summary](../data/manifests/receiptvqa_ingestion_v1/summary.json), [inventory](../data/manifests/receiptvqa_ingestion_v1/images.jsonl), [dedup summary](../data/manifests/receiptvqa_dedup_v1/summary.json), [review queue](../data/manifests/receiptvqa_dedup_v1/near_duplicate_candidates.jsonl), [split draft](../data/manifests/receiptvqa_dedup_v1/split_draft.json). Giữ source/runtime/hashes cùng run; không commit dataset/payload.

### Split nháp — không là final training grant

| Partition | Ảnh | QA |
|---|---:|---:|
| train_fit | 6.822 | 46.619 |
| audit_holdout | 759 | 5.141 |
| dev_select | 665 | 4.481 |
| dev_calibrate | 285 | 1.945 |
| test | 950 | 6.500 |
| quarantine (train) | 19 | 126 |

20 pilot-exposed groups không vào audit. Nested draft gold group IDs: G5 **340**, G10 **681**, G25 **1.702**, G100 **6.811**; tỷ lệ theo group, không phải QA. Chưa stratify question type và chưa mở gold. `SplitDraft` có schema riêng, `training_allowed=false`; đã kiểm tra **training loader từ chối actual draft**. [Independent verification](../artifacts/phase1/ingestion_dedup_verification.json) xác nhận đầy đủ/duy nhất 9.500 thành viên, exact group không vượt partition sau quarantine, pilot exclusion và validity toàn review queue.

### Kiểm thử và việc còn lại G1

25 tests mới cho image decode/EXIF/pixel hashes, ZIP safety/bijection, transitive dedup, perceptual candidates, quarantine, nested budgets, draft tampering và label-free ingestion. Linux **155 passed**; Windows **149 passed, 6 skipped** do NumPy optional (6 cases đã chạy ở Linux). Ruff lint/format pass; **18 schemas** tái xuất/đối chiếu. Có một warning Starlette/httpx. CI YAML thêm extra `data` để các tests dữ liệu không bị skip trên CI; **chưa chạy GitHub CI**.

Kiểm thử Windows phát hiện `ZipInfo.filename` có thể chuẩn hóa dấu gạch chéo trước validation; đã sửa để kiểm tra cả `orig_filename`, và kiểm tra lại mọi member thật với validator hiện hành. Data pipeline vẫn chạy CPU; driver, Windows core venv, ML/OCR hash locks và `PROJECT_OVERVIEW.md` giữ nguyên.

- [x] G0 re-audit và chuyển Phase 1 theo yêu cầu chủ dự án.
- [x] Ingestion toàn ReceiptVQA, metadata mapping/decode/CRC/raw+pixel hashes và data card v1.
- [x] Exact graph/quarantine, candidate review queue, split/gold-budget draft với tests.
- [ ] Review near duplicates, bổ sung OCR/feature candidates, xử lý crop/rotation và nguồn mới khi có quyền.
- [ ] Chốt stratification, freeze graph/split và final access plan có quarantine; chưa được dùng draft để train/silver.
- [ ] OCR quality pilot 100 ảnh/cache, transcription subset có review và span recall/CER.
- [ ] Official metric/multipart parity, group bootstrap, R1 oracle và bắt đầu OOD annotation có quyền.

**G1 chưa đạt.** Bước tiếp theo là review ứng viên trùng, ưu tiên xuyên split, rồi freeze split trước các lựa chọn OCR/evaluator có dùng gold. [Workflow và lệnh chạy](PHASE1_WORKFLOW.md) ghi trình tự đầy đủ. Phase 1 bắt đầu sớm theo yêu cầu; chưa tự đổi lịch các phase sau.

## Hoàn thiện pipeline Phase 1 — mốc lịch sử trước ADR-021, 02/11/2026

[Báo cáo thực thi đầy đủ](PHASE1_RESULTS.md), [data card mới](data/RECEIPTVQA_CONTAINMENT_V1.md), [workflow](PHASE1_WORKFLOW.md). Mục này thay hiện trạng split nháp của lượt trước; artifact lịch sử giữ nguyên.

- Full feature pass trên 9.500 ảnh; union **19.496 pairs**, **5.802 containment components**. SOT v1.6/ADR-020 giữ mọi candidate chưa phân xử trong cùng constraint group, không nhận là duplicate đã chứng minh.
- Freeze thành công: **4.527 train_fit / 504 audit / 456 dev_select / 190 dev_calibrate / 950 test / 2.873 quarantine**. Quarantine gồm 2.569 train và 304 dev. G10 **454 ảnh/3.053 QA**; silver **27.774 câu hỏi không nhãn**. Kiểm độc lập toàn corpus: zero uncontained edge, zero component vượt partition sau quarantine; test reader khóa. Split này giảm dữ liệu đáng kể do template false positives.
- OCR **100/100 ảnh G10 train_fit**, **4.587 spans**, zero empty, cache có provenance/checksum. CPU p50 **6,706 s**, p95 **9,832 s**; có inference đầu tiên, không nhận benchmark deployment. Không đổi driver/hệ thống hoặc tải thêm weights.
- Tự review 100 thumbnails/3 ảnh đầy đủ, ghi nguồn AI. CER **11,9565%** trên **38 dòng/460 ký tự**, 55 edits; 1 dòng không chắc bị loại, 1 missed detection tính deletion. **Chưa human-verified**, không gọi CER này đại diện corpus. Có lỗi dấu/merge và ảnh 2017 xoay 90 độ.
- Parity upstream **260 cases pass**; strict và compatible tách tên. R1 **686 QA/100 ảnh train**: EM/span recall **58,0175%**, F1 **69,9707%**, ANLS **64,4129%**, EM CI95 **53,1850–62,5382%**. Đây là oracle có gold, **không phải student accuracy hoặc test benchmark**. Span tối đa 4 dòng/24 tokens; multipart raw được giữ, không fuzzy sửa digit.
- Kiểm thử: **Linux 190 pass; Windows 183 pass/7 skips** (NumPy cases chạy Linux), Ruff pass, **22 schemas**. GitHub CI chưa chạy. Doctor/API inference vẫn chưa ready, đúng phạm vi hiện tại.

**Phase 1 chưa hoàn tất 100%; chưa đóng G1 tổng thể.** Còn hai mục có bằng chứng bên ngoài code: **human OCR transcription review (0 records)** và **nguồn OOD có quyền để bắt đầu annotation thật (0 ảnh/QA)**. User yêu cầu assistant tự làm; đã thực hiện AI review nhưng không giả reviewer là người hoặc gọi ReceiptVQA subset là OOD. [Review/OOD package](OOD_ANNOTATION_PROTOCOL.md) đã chuẩn bị; không tự bỏ yêu cầu SOT để ghi done. Chủ dự án/reviewer được chỉ định cần hoàn tất trước khi đóng toàn bộ phase; chưa đặt ngày giả định có dữ liệu. Các mục kỹ thuật còn lại đã có artifact thực trong báo cáo.

## Đóng G1 bằng AI — 02/11/2026

Thực hiện chỉ dẫn tường minh mới của chủ dự án, đã cập nhật **SOT v1.7/ADR-021 trước triển khai phần phụ thuộc**. [Gate G1](../artifacts/phase1/g1_ai_gate_v2.json) kiểm bằng artifacts thật; không đóng bằng thay checkbox. [Báo cáo](PHASE1_RESULTS.md), [OOD data card](data/COMMONS_OOD_SEED_V1.md), [protocol](OOD_ANNOTATION_PROTOCOL.md) và [workflow](PHASE1_WORKFLOW.md) được đồng bộ.

| Yêu cầu G1 hiện hành | Kết quả và bằng chứng |
|---|---|
| Import/validate/dedup/freeze/gold boundary | 9.500 ảnh, 64.812 QA; frozen containment 19.496 edges, zero uncontained/cross-partition component sau quarantine; bốn access plans nguyên hash; test gold vẫn khóa |
| OCR pilot/cache/profile | 100/100 G10 train receipts, 4.587 spans; p50 6,706 s/p95 9,832 s; profile v5 CPU giữ với giới hạn đã đo |
| OCR reference theo ADR-021 | 3 ảnh, 38 dòng đọc được và 1 dòng không chắc bị loại; 38/38 local reference-free review, có quyết định từ ảnh; reference cũ giữ nguyên; CER 55/460 = 11,9565%, không là human/corpus CER |
| Strict/compatible/multipart/bootstrap/R1 | 260 parity fixtures; R1 686 QA train với span max 4 dòng/24 tokens; EM 58,0175%, F1 69,9707%, ANLS 64,4129%; không là student accuracy |
| Nguồn OOD có quyền và chống trùng | 3 ảnh Commons, CC0/CC BY-SA 4.0/CC BY 2.0; metadata page revision và checksum; 28.500 cặp xuyên nguồn + 3 cặp nội bộ, zero candidates theo protocol; graph extension riêng |
| Bắt đầu OOD annotation | 24 QA tiếng Việt từ ảnh thật/blank/sample; 18 có đáp án/bbox, 6 thiếu/che/cắt có answer/bbox rỗng; tất cả local second AI review và adjudication; không dùng metadata suy đáp án |
| Provenance và gold boundary | 62 input tasks không OCR/reference; Qwen3-VL-2B NF4 chạy offline, 62 outputs không chạm cap, 62 adjudications hash-bound; `human_verified=false`, `ai_reference`, training/final evaluation=false |
| Kiểm thử/contract | Linux 205 passed; Windows 198 passed/7 skipped; Ruff lint/format pass; 27 schemas tái xuất; doctor giữ `inference_ready=false` vì chưa tích hợp backend API |

Code mới: `contracts/ai_review.py`, `data/ood_seed.py`, `data/local_ai_review.py`, `data/phase1_gate.py`; 15 tests mới kiểm label-free input, provenance, quarantine, digits/answerability, path/hash và điều kiện không tự accept output model. Artifacts cũ có `phase1_complete=false` vẫn giữ như lịch sử; report G1 mới là hiện trạng.

[Kiểm tra bàn giao](../artifacts/phase1/final_checks_ai_v1.json): tái nhập OOD tạo cùng bytes manifest/overlap/graph extension; 108 evidence files hash khớp; 27 schemas tái xuất giống hệt; kiểm 25 Markdown UTF-8/liên kết, parse 10 YAML; 95 payload files mẫu được Git ignore. `PROJECT_OVERVIEW.md` và frozen split summary giữ nguyên hash. Local reviewer dùng tối đa 1.678.092.288 bytes CUDA allocated theo counters PyTorch; 36,493 s tổng thời gian task, không gồm load model và không phải serving benchmark.

Model local có lỗi chọn sai trường, chữ số/dấu và bịa nội dung bị che. Assistant đã đối chiếu toàn bộ reference với ảnh, không lấy đồng thuận model làm chứng nhận đúng. Model review dùng cùng base student; **không độc lập model family, không human gold**. OOD này là convenience seed gồm 2 mẫu biểu tiếng Việt và 1 hóa đơn in tiếng Anh; không đại diện đầy đủ domain. Full OOD/human validation và final benchmark thuộc các phase sau, không được nhận đã xong.

Lượt này chỉ tải thêm 3 ảnh nhỏ tổng 8.000.054 bytes và metadata nguồn; **không weights/package mới, không đổi driver, không reboot, không API trả phí/public hosting**. API cap vẫn 0. Phase 2 có thể bắt đầu chuẩn bị teacher/client/ledger và kiểm quyền; chạy API thật cần vượt các gate riêng về dữ liệu/điều khoản/budget. Chưa thực hiện Phase 2, training hoặc deployment.

## Quy tắc cập nhật

Mỗi lần hoàn thành ghi ngày, artifact hoặc lệnh kiểm tra, và kết quả thực tế. Không ghi `done` nếu chỉ có skeleton. Vướng mắc phải nêu tác động, người xử lý và hạn xử lý; thay đổi kiến trúc/scope phải cập nhật SOT và [DECISIONS.md](DECISIONS.md).


## Trạng thái trước Phase 2 — base commit 0226b94

Bản snapshot dưới đây là lịch sử trước lượt triển khai Phase 2, không phải hiện trạng.

# Trạng thái ViDocLens

Cập nhật: **02/11/2026 (Asia/Saigon)** · Owner: **Nguyễn Hữu Gia Minh**.

**G0 và G1 đã đạt; Phase 2 chưa bắt đầu.** G1 hoàn tất theo phương án dùng AI được chủ dự án yêu cầu (ADR-021), không chứng nhận human gold hoặc final OOD benchmark. Lượt hiện tại chuẩn hóa quản lý repo và bàn giao cho commit đầu tiên.

[SOT](../SOURCE_OF_TRUTH.md) quy định gate; [CONTRIBUTING](../CONTRIBUTING.md) quy định task/commit/push; [nhật ký cũ](STATUS_HISTORY.md) giữ các mốc thực thi; [ADR](DECISIONS.md) ghi quyết định. Đây là nơi duy nhất ghi trạng thái phase hiện hành; không suy phần trăm dự án từ số phase đã xong.

## Bảng phase hiện hành

| Phase | Mục tiêu | State | Gate / bằng chứng / bước mở tiếp |
|---|---|---|---|
| 0 | Nền móng, dữ liệu và môi trường khả thi | **done** | G0: GPU/OCR pilot thật, locks dựng lại; [runbook](PHASE0_ENVIRONMENT.md), ADR-018 |
| 1 | Data pipeline, OCR, evaluator, OOD khởi đầu | **done** | G1 theo ADR-021; [báo cáo](PHASE1_RESULTS.md), [gate local](../artifacts/phase1/g1_ai_gate_v2.json) |
| 2 | Teacher, ledger/cache và baseline API | planned | G1 đã đạt; phần code offline có thể làm, chạy API thật còn gate quyền/budget |
| 3 | Student training và gold-only baseline | planned | G1 + GPU lock đã có; training smoke/reload/resume và dev metrics chưa chạy |
| 4 | Silver và chưng cất có kiểm chứng | planned | Cần G2, G3 và quyền dùng training labels |
| 5 | Verifier/cascade, calibration, full OOD | planned | Cần student/teacher bundle; full OOD human validation chưa có |
| 6 | API/demo thật, đánh giá cuối và deploy | planned | Cần G5, runtime/host và release gates |
| 7 | Báo cáo, release và bàn giao tái lập | planned | Cần final suite và reproducibility/release evidence |

Owner của các phase: chủ dự án. Thời gian dự kiến ở SOT §22 là kế hoạch, không phải ngày đã hoàn thành. `planned`, `in_progress`, `in_review`, `blocked`, `done` theo CONTRIBUTING; chỉ đổi `done` khi đủ gate, không chỉ vì đã viết code.

## Hàng đợi công việc

| ID | Việc | State | Owner / phụ thuộc | Tiêu chí nghiệm thu |
|---|---|---|---|---|
| REPO-001 | Chuẩn hóa workflow và tiến độ | done | Assistant chuẩn bị local theo yêu cầu | STATUS/history, commit guide, templates, kiểm tra repo/schema và tests có kết quả |
| REPO-002 | Review và commit/push đầu tiên | done | **Chủ dự án đã tự push** | Local/remote main cùng 03ac245; CI Python 3.11/3.12 đạt |
| P2-001 | Chốt contract/role/policy teacher | planned | G1; không cần gọi API | Thiết kế input không gold, output/error states, role/budget; ADR nếu đổi SOT |
| P2-002 | Provider adapter, cache và ledger | planned | P2-001 | Tests offline: cache key, budget reservation, retry, missing/refusal/truncate |
| P2-003 | Pilot teacher và baseline dev | planned | P2-002 + quyền external/budget/model snapshot | Evidence pilot 50 ảnh/dev metrics/cost theo SOT, không dùng test/OOD tuning |

REPO-002 đã hoàn tất; P2-* chưa triển khai. Khi task lớn cần chi tiết, dùng [mẫu task](templates/TASK.md) hoặc GitHub Issue; STATUS chỉ giữ dòng tổng quan và link.

## Ràng buộc và blocker cụ thể

| Mục | Trạng thái / tác động | Owner / điều kiện gỡ |
|---|---|---|
| API budget | Cap = 0; chưa được gọi API trả phí | Chủ dự án chốt budget, quyền external và điều khoản provider trước P2-003 |
| Quyền teacher output | Chưa chốt quyền distillation qua API; local 4B mới là candidate | Kiểm [access register](DATA_ACCESS_REGISTER.md), pilot nhánh có quyền trước sinh silver |
| AI references | Không human gold; OOD seed không dùng confirmatory evaluation | Full OOD/human validation ở Phase 5; không sửa flag để đóng gate |
| API runtime/deploy | `inference_ready=false`, model backend chưa tích hợp | Phase 6; không coi health/live hoặc CI CPU là inference/deploy thành công |
| GitHub | Repo private, local/remote main khớp; CI đã đạt | Chủ dự án tiếp tục tự commit/push; assistant không publish/sync code |

Các ràng buộc trên không chặn viết code/tests offline của Phase 2. Giữ driver hiện tại; không tự reboot, public hosting hoặc mở test gold.

## Bằng chứng G0/G1 đã đóng

| Hạng mục | Kết quả đã đo | Bằng chứng |
|---|---|---|
| Môi trường | WSL2 Ubuntu 24.04.5, Python ML/OCR 3.11.14, RTX 3060 12 GB; driver 617.42 | [Môi trường](PHASE0_ENVIRONMENT.md), [history](STATUS_HISTORY.md) |
| ReceiptVQA | 9.500 ảnh/64.812 QA; 19.496 containment constraints | [Data card](data/RECEIPTVQA_CONTAINMENT_V1.md) |
| Split | 4.527 train_fit, 504 audit, 456 dev_select, 190 dev_calibrate, 950 test, 2.873 quarantine | [Frozen summary local](../data/splits/receiptvqa_containment_v1/summary.json); không sửa trong lượt này |
| OCR | 100/100 ảnh G10 train, 4.587 spans; p50 6,706 s/p95 9,832 s | [Phase 1](PHASE1_RESULTS.md) |
| OCR AI reference | 38 dòng/3 ảnh; CER 55/460 = 11,9565%; 1 uncertain excluded, 1 missed line là deletion | [G1 gate local](../artifacts/phase1/g1_ai_gate_v2.json); không là corpus/human CER |
| Evaluator/R1 | 260 parity cases; R1 686 train QA, EM 58,0175%, F1 69,9707%, ANLS 64,4129% | [Báo cáo](PHASE1_RESULTS.md); oracle có gold, không là student accuracy |
| OOD seed | 3 ảnh Commons/24 QA, 18 answerable + 6 unanswerable; zero candidates trong 28.503 cặp theo protocol | [OOD data card](data/COMMONS_OOD_SEED_V1.md); có nguồn/license, không là final benchmark |
| AI review | 62 local reference-free outputs + adjudications; same student base, không independent human/model family | [Provenance local](../artifacts/phase1/ai_review_final_v1/provenance.json) |

Các link artifacts/data là evidence **local, Git ignored**; người clone repo đọc báo cáo tổng hợp và làm theo workflow để có evidence được phép. GitHub checkout không kèm dataset/weights/private outputs.

## Kiểm tra local mới nhất — nâng cấp workflow

| Kiểm tra | Kết quả thực tế |
|---|---|
| Windows Python 3.14.9 — pytest | **216 passed, 7 skipped**; NumPy cases chạy đủ Linux |
| WSL ML-repro Python 3.11.14 — pytest | **223 passed** |
| Ruff check / format | Đạt cả hai; format kiểm 87 files |
| Schema drift | **27 schemas match**, chế độ `--check` không ghi file |
| File policy / YAML | Đạt với 179 candidates tại lúc kiểm; không phải secret/content/license scan |
| Staged diff | Đã chạy checker, báo chưa có staged files; chưa đủ điều kiện kiểm nội dung commit, người dùng chạy lại sau khi tự stage |
| GitHub CI | **Đạt** trên Python 3.11 và 3.12 tại commit 03ac245; [run 41479278954](https://github.com/minhnguyen1210/ViDocLens/actions/runs/41479278954) |
| Docker/GPU | Không chạy thêm trong lượt workflow; GPU evidence trước đó thuộc G0/G1 |

18 tests mới kiểm file policy, index khác worktree và schema drift thiếu/sai/dư mà không sửa file. Có warning Starlette/httpx đã biết; chưa đổi dependency để xử lý warning này.

## Bàn giao nâng cấp workflow — trước push

- Đã làm: tách hiện trạng khỏi history, quy ước task/branch/commit, mẫu Issue/PR, CHANGELOG; thêm read-only checks và CI permissions read-only.
- Tài liệu điều hành: SOT v1.8/ADR-022; không thay scientific gates hoặc sửa kết quả Phase 0–1.
- Git local tại lúc kiểm: `main`, chưa có commit/staged files; đã thấy `origin` là `https://github.com/minhnguyen1210/ViDocLens.git`. Assistant chỉ đọc cấu hình này, không tạo/sửa remote, stage/commit hoặc push.
- Commit đầu tiên đề xuất: `feat: add ViDocLens foundation and phase 1 pipeline`.
- Việc tiếp theo của chủ dự án: [review/stage/commit/push thủ công](../CONTRIBUTING.md). Việc kỹ thuật sau đó: P2-001; Phase 2 chưa bắt đầu.

## Bàn giao mới nhất — xác minh push ngày 02/11/2026

- Chủ dự án đã push `03ac245e6d31ef05af5fdc174dfbbbf5bca565b3`, tiêu đề `feat: add ViDocLens foundation and phase 1 pipeline`; `git ls-remote` xác nhận remote main khớp HEAD local.
- Repo `minhnguyen1210/ViDocLens` là private, default branch main. CI run 41479278954 completed/success, cả Python 3.11/3.12 đạt. Docker Compose config đạt không đồng nghĩa container/GPU deployment đã chạy.
- Git sạch trước kiểm tra. Tracked data/artifacts/cache/reports chỉ có README/.gitkeep; env chỉ có `.env.example`; file policy đạt. Không coi đây là secret/content scan.
- Assistant chỉ đọc Git/GitHub và cập nhật STATUS local; không stage/commit/push hoặc thay remote. Bản cập nhật tài liệu này chưa thuộc commit/CI vừa xác minh.
- Bước tiếp theo: P2-001; Phase 2 chưa bắt đầu, API cap vẫn 0.

Mỗi lần bàn giao cập nhật bảng kiểm tra và mục này với kết quả thật. Khi nhật ký dài, chuyển các mốc cũ vào STATUS_HISTORY, giữ link evidence và mốc thời gian. Không sửa artifact cũ để khớp hiện trạng mới.

## Phase 2 trước khi có credential — 02/11/2026

Mốc lịch sử trước lượt API thành công, không phải hiện trạng mới nhất:

- Đã triển khai contracts, Responses adapter, permission gates, cache/ledger/retry, Batch reconciliation, evaluator và CLI theo ADR-023. Windows 277 passed/7 skipped; WSL 284 passed; 36 schemas match.
- OCR dev thật 100/100; plan bất biến gồm 50 ảnh G10 train/344 QA và 100 ảnh dev_select/666 QA, tổng 511 request groups. Payload/hash validation và tái tạo plan đạt.
- Chủ dự án duyệt cap 20 USD, quyền benchmark trên đúng 150 ảnh/511 keys và xác nhận data/terms/retention; Batch upload và training export vẫn false.
- [Lần thử pilot đầu](../artifacts/phase2/live_pilot_v1/run.json) dừng vì thiếu key: 0 requests hoàn tất, ledger attempts/spend/reserved/uncertain đều 0. [Readiness tại mốc đó](../artifacts/phase2/readiness_v2.json) ghi blocked. Không có metric API hoặc role winner tại thời điểm này.
- Chủ dự án sau đó tạo `.env`, điền key và yêu cầu tiếp tục. ADR-024 bổ sung nạp credential runtime và khóa selection policy trước dev output. Lượt tiếp theo dùng thư mục `live_pilot_v2`, giữ nguyên evidence của lần thiếu key và ledger cap.
- Không stage/commit/push hoặc sửa remote. Kết quả hiện hành ở [STATUS](STATUS.md), [báo cáo Phase 2](PHASE2_RESULTS.md).

## Đóng G2 sau khi chủ dự án cấp `.env` — 03/11/2026

- Runtime nạp credential theo ADR-024; cả hai model snapshots trả Responses thật. Pilot 59/59 ok, A1/A2/A3 mỗi arm 113/113 ok; A5 112 ok + 1 schema error chứa 6 QA, giữ error denominator.
- Cùng 100 dev components/666 QA: strict EM A1/A2/A3/A5 = 57,66 / 73,72 / 76,28 / 70,27%. Benchmark và fallback chọn A3 theo policy khóa trước dev; local label teacher còn gate trước Phase 4, serving disabled.
- Tổng 511 live attempts, 6,080008 USD theo usage trong cap 20 USD; reserved/uncertain=0. Replay 511/511 cache hits, không thêm calls/spend, result hashes trùng. [Report G2](../artifacts/phase2/final_v1/report.json) đạt 9/9 criteria; SHA `7c0462bce5ffc7b888b4293376b06573c1e1926f72f080438217ef2116347e21`.
- Windows 289 passed/7 skipped, WSL 296 passed; lint/format/36 schemas/file policy đạt. SOT v1.10/ADR-025 và config/docs cập nhật. Phase 2 done local, Phase 3 planned; không stage/commit/push hoặc thay remote, chưa CI mới/deploy.

## Bàn giao Phase 2 trước Phase 3 — 03/11/2026

# Trạng thái ViDocLens

Cập nhật: **03/11/2026 (Asia/Saigon)** · Owner: **Nguyễn Hữu Gia Minh**.

**G0, G1 và G2 đã đạt. Phase 2 hoàn tất local theo SOT v1.10.** Key trong `.env` đã dùng thành công; pilot và A1/A2/A3/A5 chạy đủ **511 requests / 150 ảnh duy nhất**, tổng chi phí usage × price card **6,080008 USD trong cap 20 USD**. Replay 511/511 cache hits không thêm API calls/spend. [Báo cáo đầy đủ](PHASE2_RESULTS.md) · [gate local](../artifacts/phase2/final_v1/report.json).

[SOT](../SOURCE_OF_TRUTH.md) quy định gate; [CONTRIBUTING](../CONTRIBUTING.md) quy định Git/task; [history](STATUS_HISTORY.md) giữ các mốc trước; [ADR](DECISIONS.md) ghi quyết định. Không suy phần trăm toàn dự án từ số phase/tests. Hoàn tất Phase 2 không đồng nghĩa đã train student hoặc deploy sản phẩm.

## Bảng phase hiện hành

| Phase | Mục tiêu | State | Gate / bằng chứng / bước tiếp |
|---|---|---|---|
| 0 | Nền móng, dữ liệu/môi trường | **done** | G0: GPU/OCR pilot thật, locks dựng lại; [runbook](PHASE0_ENVIRONMENT.md), ADR-018 |
| 1 | Data, OCR, evaluator, OOD khởi đầu | **done** | G1 theo AI protocol ADR-021; [báo cáo](PHASE1_RESULTS.md), [gate local](../artifacts/phase1/g1_ai_gate_v2.json) |
| 2 | Teacher, ledger/cache và API baselines | **done** | G2: live pilot/baselines, metric/cost, cache replay, role freeze; ADR-025 |
| 3 | Student training / gold-only | planned | **Bước kế tiếp:** training smoke/save/reload/resume trên 12 GB, L1/L2 dev baselines |
| 4 | Silver và chưng cất | planned | Cần G3 và gate local label teacher; output API hiện không được dùng train |
| 5 | Verifier/cascade, calibration, full OOD | planned | Cần model bundles, routing calibration và full OOD validation |
| 6 | API/demo thật, final eval/deploy | planned | Cần G5, runtime/host và release gates |
| 7 | Báo cáo, release/tái lập | planned | Cần final suite, reproducibility và release evidence |

G1 bằng AI không là human gold/final OOD. Serving vẫn `inference_ready=false`; teacher CLI không đồng nghĩa backend sản phẩm đã triển khai.

## Hàng đợi

| ID | Công việc | State | Kết quả / điều kiện |
|---|---|---|---|
| REPO-001/002 | Workflow và push đầu tiên | done | Chủ dự án tự push; history giữ evidence/CI trước Phase 2 |
| P2-001 | Contract, permissions, prompt, model/price candidates | **done (local)** | Pydantic/schema; no-gold input; scope theo exact request keys; ADR-023 |
| P2-002 | Provider, cache, budget, retry, Batch, evaluator/CLI | **done (local)** | Offline cases đạt; Responses thật đã chạy; Batch upload chưa thuộc quyền được cấp |
| P2-004 | OCR dev và manifest pilot/baselines | **done** | OCR 100/100; 50 train + 100 dev, 511 groups; plan tái tạo trùng hashes |
| P2-003 | Live pilot/baselines, replay, metric và role freeze | **done** | 9/9 criteria của [G2 report](../artifacts/phase2/final_v1/report.json) đạt; cấu hình A3 khóa theo policy định trước |
| P3-001 | Student training feasibility | planned | Dùng stack ML đã khóa; loss mask/gradient, train smoke, save/reload/resume và số đo VRAM trước full L2 |

## Kết quả Phase 2

Pilot **50 ảnh / 344 QA / 59 groups** đều hợp lệ. Mỗi baseline dùng đúng **100 dev components / 666 QA / 113 groups**; không mở test/OOD/dev_calibrate/audit để chọn teacher. Gold dev chỉ evaluator đọc sau khi đủ predictions.

| Arm | Input/model | Strict EM | Token F1 | ANLS | USD |
|---|---|---:|---:|---:|---:|
| A1 | GPT-5.4, OCR text | 57,66% | 68,87% | 80,69% | 1,214753 |
| A2 | GPT-5.4, ảnh | 73,72% | 85,54% | 89,10% | 1,677962 |
| A3 | GPT-5.4, ảnh + OCR | **76,28%** | **87,53%** | **90,01%** | 1,750404 |
| A5 | GPT-5.4 mini, ảnh + OCR | 70,27% | 81,26% | 86,65% | 0,520879 |

Pilot tốn thêm 0,916010 USD. Đây là chi phí theo usage và price cards, chưa đối soát invoice tài khoản. Một A5 schema error chứa **6 QA** được tính lỗi trong toàn bộ 666 QA, không bỏ mẫu hoặc retry để tăng điểm. Null/error/missing đều giữ denominator. Các metric là dev subset, không phải final test.

**Benchmark/fallback chọn A3**: `gpt-5.4-2026-03-05`, image+OCR, prompt `teacher_vqa_v2`, detail high, reasoning none, output cap 4096, store false. A3−A2 = +2,55pp EM, paired 95% CI [+0,43; +4,75]pp. A5 rẻ hơn nhưng giảm 6,01pp, vượt ngưỡng fallback 2pp đã khóa. Fallback serving vẫn disabled. [Role freeze](../artifacts/phase2/final_v1/role_freeze.json), ADR-025.

## Quyền và điều kiện cho phase sau

| Mục | Hiện trạng | Điều kiện tiếp theo |
|---|---|---|
| API budget | 6,080008/20 USD; 511 attempts; reserved/uncertain=0 | Giữ ledger; số dư không mở thêm phạm vi benchmark |
| External processing | Grant owner đã xác nhận data/terms/retention, bind đúng archive/split/511 keys | Không tự mở sang test/OOD, dữ liệu mới hoặc online serving |
| Credential | `.env` đã dùng thành công, ignored; runtime không log key | `--env-file .env` sau permission gates; file không đi vào Git |
| Batch / API training export | **Chưa cấp**, flags false | Không upload Batch hoặc dùng evaluation cache train student |
| Label teacher | Strategy local open-weight ADR-014; Qwen3-VL-4B còn candidate | License/revision/VRAM/quality pilot phải đạt trước Phase 4; nếu fail giữ gold-only |
| GitHub/deploy | Thay đổi Phase 2 ở local; CI mới chưa chạy; serving chưa ready | Chủ dự án tự commit/push; deployment thuộc Phase 6 |

Template permission trong Git vẫn deny/cap0; approval thật nằm trong `artifacts/phase2/approval.json` bị ignore. Không có blocker G2 còn mở; điều kiện label/serving thuộc các phase sau theo SOT, không bị coi đã đạt.

## Kiểm tra local mới nhất

| Kiểm tra | Kết quả thực tế |
|---|---|
| Windows Python 3.14.9 pytest | **289 passed, 7 skipped**; NumPy cases chạy đủ WSL |
| WSL ML-repro Python 3.11.14 pytest | **296 passed** |
| Teacher / credential / finalization fixtures | 61 / 8 / 4 cases trong suite, không thay thế live evidence |
| Ruff check / format | Đạt; **105 Python files** |
| Schema drift | **36 schemas match** |
| File policy / YAML | Đạt **212 candidates** tại lượt kiểm; không là secret/content/license scan |
| Docs / diff | UTF-8, liên kết local và `git diff --check` đạt; role config khớp report, plan tái tạo sau freeze vẫn trùng hash |
| Live cache replay | **511/511 hits**, result hashes trùng; 0 calls/spend mới; không cần credential |
| Doctor | `inference_ready=false`, `model_not_configured` đúng hiện trạng |
| GitHub CI | CI cũ tại 03ac245 đã đạt ([run](https://github.com/minhnguyen1210/ViDocLens/actions/runs/41479278954)); **chưa có CI cho Phase 2** |
| GPU/Docker | Không chạy thêm GPU/student/Docker tests; OCR CPU dùng stack đã khóa |

[Evidence checks](../artifacts/phase2/checks_live_v2/summary.json). Warning Starlette/httpx đã biết còn tồn tại. PowerShell runner đã kiểm AST syntax nhưng chưa chạy interactive; campaign này dùng CLI với `.env`. Không cài dependency, đổi driver, tải thêm model/dataset, reboot hoặc mở hosting.

## Bàn giao

- Local branch `codex/phase2-teacher-pipeline`, base `0226b94`; **không stage/commit/push, không thay remote**. GitHub CI/release là trạng thái riêng.
- SOT v1.10, ADR-025, role config, README/CHANGELOG, access register, workflow/results và budget notes khớp kết quả thực. G0/G1 evidence, frozen split, prompt/plan/policy và `PROJECT_OVERVIEW.md` giữ nguyên.
- Artifacts local bị ignore: [plan](../artifacts/phase2/api_plan_v1/manifest.json), [G2 report](../artifacts/phase2/final_v1/report.json), [role freeze](../artifacts/phase2/final_v1/role_freeze.json), [checks](../artifacts/phase2/checks_live_v2/summary.json). Report có hashes live/replay manifests; usage/raw/parsed giữ trong cache/ledger.
- Việc kế tiếp là **Phase 3 / P3-001**, sau đó L1 và L2-k10 trên dev theo SOT. G2 hoàn tất không mở quyền API training export và không tự bắt đầu sinh silver.

## 03/11/2026 — Phase 3, nhật ký trước khi chủ dự án yêu cầu pause

Các câu “đang chạy” dưới đây là lịch sử, không phải hiện trạng. Campaign đã dừng theo yêu cầu chủ dự án; xem STATUS và PHASE3_HANDOFF.

- Branch `codex/phase3-student-training`, base `d13360e`; local main và origin/main cùng commit Phase 2 khi bắt đầu. Không kiểm CI mới trong lượt này. Không stage/commit/push.
- [Workflow](PHASE3_WORKFLOW.md), config `phase3_gold_v2.json`; 454 ảnh/405 nhóm/3.053 QA train gold, cùng 100 dev/666 QA. Không dùng API output, test/OOD/audit/dev_calibrate.
- Stack torch2.8/cu126, transformers4.57.1, peft0.17.1, bnb0.48.1 đã xác minh; BF16 hỗ trợ. Không cài dependency/driver hoặc tải weights mới.
- Probe3 backward steps có loss/gradient hữu hạn, reserved tối đa 3.544.186.880 bytes; đây không là completed smoke hay quality baseline.
- Preflight v2 toàn bộ train/dev đạt, không truncate; còn phải hoàn tất smoke52, checkpoint/reload/resume, L1 và L2-k10 đủ ba seed, evaluator và report trước G3.

- Cập nhật kiểm tra Phase 3: Windows 310 passed/9 skipped, WSL 319 passed; 120 Python files format, 39 schemas, 233 file-policy candidates đạt. [Checks](../artifacts/phase3/checks_v1.json). [Environment](../artifacts/phase3/environment_v1.json): 71/71 pinned packages đúng version; [preflight](../artifacts/phase3/processor_preflight_v1.json): max train sequence462/target105, dev sequence398, 0 truncate.
- Smoke `smoke_v1` dừng sau update1 do writer immutable dùng sai cho progress; đã giữ failure note, thêm regression test và chạy mới `smoke_v2`. Không gọi lượt lỗi là completed training.

- Protocol v1: smoke v2 đã hoàn tất52 updates, nhưng resume chưa đạt greedy equality dù adapter đạt tolerance. [Failure report](../artifacts/phase3/resume_failure_v1.json). Protocol v2 chuyển deterministic SDPA math trước mọi L1/L2 dev predictions, giữ nguyên budget/tiêu chí; smoke v3 đang chạy. Tập numeric dev đã freeze379/666 QA.

- [Preflight v2](../artifacts/phase3/processor_preflight_v2.json) đã đạt cho plan SHA `2cc060be5c31ff5a6216909039751c2a0f39756db7e5067796fdd8217d62b8a2`; train max sequence462/target105/image256 tokens, dev max sequence398/image252 tokens.

- Smoke `smoke_v3` / protocol v2 hoàn tất52 updates, error=null, training629,22s, peak reserved3,3008GiB. Resume từcheckpoint50 đang kiểm; chưa đóng gate hoặc chạy L1/L2.

- [Resume proof v2](../artifacts/phase3/resume_verification_v2.json) **pass**: adapter max abs diff0, loss/gradient hai updates cuối và greedy token IDs khớp; fresh-process reload khớp. Campaign `campaign_v1` bắt đầu L1 rồi ba seed17/42/2026. Chưa có final G3 report.

- L1 hoàn tất666/666 QA: strict EM34,3844%, F141,9598%, ANLS54,4708%, Numeric EM47,4934% (N379), p50/p950,7917/1,6523s; 0 error/missing, 3 output-limit hits. [Metrics local](../artifacts/phase3/campaign_v1/L1/metrics.json). L2 seed17 bắt đầu191 updates, các seed42/2026 theo sau. Đây là dev subset, chưa final G3.

- L2 seed17 train **complete**:191 updates,3.053 unique QA, error=null,2.176,76s train (36,28 phút). Đã lưu checkpoint96/191; đang đánh giá cả hai trên dev. Seed42/2026 chưa chạy, G3 vẫn in_progress.

- L2 seed17 checkpoint96 đã chấm đủ666 QA: strict EM44,2943%, F151,8784%, ANLS63,1368%, Numeric EM59,6306%;0 error/missing/cap-hit. [Metrics](../artifacts/phase3/campaign_v1/L2_seed17_step96/metrics.json). Chưa chọn checkpoint cho seed17 vì step191 đang inference; chưa có tổng hợp ba seed.

- Seed17 hoàn tất train và cả hai dev evaluations. Rule chọn **step191**: EM45,6456%, F153,1814%, ANLS64,0212%, Numeric EM61,2137%;666/666 answered,0 error/missing/cap-hit. [Metrics](../artifacts/phase3/campaign_v1/L2_seed17_step191/metrics.json). Seed42 bắt đầu191 updates; seed2026 còn chờ. Chưa đủ G3.

- Seed42 train **complete**:191 updates/3.053 QA, error=null,2.149,10s (35,82 phút). Đã lưu checkpoint96/191; đang đánh giá dev step96, sau đó191. G3 vẫn chờ đủ seed42/2026 và final audit.

- Seed42 checkpoint96 đã chấm đủ666 QA: EM43,8438%, F151,3722%, ANLS62,5706%, Numeric EM59,3668%;0 error/missing/cap-hit. [Metrics](../artifacts/phase3/campaign_v1/L2_seed42_step96/metrics.json). Step191 đang inference, chưa chọn checkpoint seed42.

- Seed42 hoàn tất cả hai dev evaluations; rule chọn **step191**: EM45,7958%, F153,1652%, ANLS63,6667%, Numeric EM61,7414%;666/666 answered,0 error/missing,1 cap-hit giữ denominator. [Metrics](../artifacts/phase3/campaign_v1/L2_seed42_step191/metrics.json). Seed2026 đang train; chưa đủ final G3.

- **Cả ba seed train complete**:17/42/2026 lần lượt2.176,76/2.149,10/2.160,07s, tổng6.485,93s (108,10 phút), mỗi seed191 updates/3.053 unique QA, không lỗi/OOM. Seed2026 đang chấm step96 rồi191. Chưa đóng G3 khi thiếu hai evaluations này.

## 03/11/2026 — Phase 3: reprise sau pause và hoàn tất G3

Ảnh chụp trạng thái trước khi đóng G3; các câu “đang chạy” dưới đây là lịch sử. Lượt continuation sau đó hoàn tất, audit9/9 đạt, xem STATUS hiện hành và PHASE3_RESULTS.

# Trạng thái ViDocLens

Cập nhật: **03/11/2026 (Asia/Saigon)** · Owner: **Nguyễn Hữu Gia Minh**.

**G0, G1 và G2 đã đạt; Phase 3 đã TIẾP TỤC theo yêu cầu chủ dự án; G3 chưa đạt. Training protocol giữ nguyên ADR-026; SOT v1.12 / ADR-027 bổ sung continuation audit.** Key trong `.env` đã dùng thành công; pilot và A1/A2/A3/A5 chạy đủ **511 requests / 150 ảnh duy nhất**, tổng chi phí usage × price card **6,080008 USD trong cap 20 USD**. Replay 511/511 cache hits không thêm API calls/spend. [Báo cáo đầy đủ](PHASE2_RESULTS.md) · [gate local](../artifacts/phase2/final_v1/report.json).

[SOT](../SOURCE_OF_TRUTH.md) quy định gate; [CONTRIBUTING](../CONTRIBUTING.md) quy định Git/task; [history](STATUS_HISTORY.md) giữ các mốc trước; [ADR](DECISIONS.md) ghi quyết định. Không suy phần trăm toàn dự án từ số phase/tests. Hoàn tất Phase 2 không đồng nghĩa đã train student hoặc deploy sản phẩm.

## Bảng phase hiện hành

| Phase | Mục tiêu | State | Gate / bằng chứng / bước tiếp |
|---|---|---|---|
| 0 | Nền móng, dữ liệu/môi trường | **done** | G0: GPU/OCR pilot thật, locks dựng lại; [runbook](PHASE0_ENVIRONMENT.md), ADR-018 |
| 1 | Data, OCR, evaluator, OOD khởi đầu | **done** | G1 theo AI protocol ADR-021; [báo cáo](PHASE1_RESULTS.md), [gate local](../artifacts/phase1/g1_ai_gate_v2.json) |
| 2 | Teacher, ledger/cache và API baselines | **done** | G2: live pilot/baselines, metric/cost, cache replay, role freeze; ADR-025 |
| 3 | Student training / gold-only | **in_progress** | Preflight/smoke/resume đạt; L1 và seed17/42 đủ kết quả; cả ba seed đã train, còn dev seed2026 và final audit |
| 4 | Silver và chưng cất | planned | Cần G3 và gate local label teacher; output API hiện không được dùng train |
| 5 | Verifier/cascade, calibration, full OOD | planned | Cần model bundles, routing calibration và full OOD validation |
| 6 | API/demo thật, final eval/deploy | planned | Cần G5, runtime/host và release gates |
| 7 | Báo cáo, release/tái lập | planned | Cần final suite, reproducibility và release evidence |

G1 bằng AI không là human gold/final OOD. Serving vẫn `inference_ready=false`; teacher CLI không đồng nghĩa backend sản phẩm đã triển khai.

## Hàng đợi

| ID | Công việc | State | Kết quả / điều kiện |
|---|---|---|---|
| REPO-001/002 | Workflow và push đầu tiên | done | Chủ dự án tự push; history giữ evidence/CI trước Phase 2 |
| P2-001 | Contract, permissions, prompt, model/price candidates | **done (local)** | Pydantic/schema; no-gold input; scope theo exact request keys; ADR-023 |
| P2-002 | Provider, cache, budget, retry, Batch, evaluator/CLI | **done (local)** | Offline cases đạt; Responses thật đã chạy; Batch upload chưa thuộc quyền được cấp |
| P2-004 | OCR dev và manifest pilot/baselines | **done** | OCR 100/100; 50 train + 100 dev, 511 groups; plan tái tạo trùng hashes |
| P2-003 | Live pilot/baselines, replay, metric và role freeze | **done** | 9/9 criteria của [G2 report](../artifacts/phase2/final_v1/report.json) đạt; cấu hình A3 khóa theo policy định trước |
| P3-001 | Student training feasibility | **done (local)** | Preflight toàn train/dev đạt; smoke52 và resume50→52 đạt trên GPU; adapter diff0, greedy/reload process mới khớp |
| P3-002 | L1/L2-k10 ba seed và G3 report | **in_progress** | Seed17/42 chọn step191; cả ba seed train đủ191 updates/3.053 QA; còn hai dev evaluations seed2026 và final audit |

## Kết quả Phase 2

Pilot **50 ảnh / 344 QA / 59 groups** đều hợp lệ. Mỗi baseline dùng đúng **100 dev components / 666 QA / 113 groups**; không mở test/OOD/dev_calibrate/audit để chọn teacher. Gold dev chỉ evaluator đọc sau khi đủ predictions.

| Arm | Input/model | Strict EM | Token F1 | ANLS | USD |
|---|---|---:|---:|---:|---:|
| A1 | GPT-5.4, OCR text | 57,66% | 68,87% | 80,69% | 1,214753 |
| A2 | GPT-5.4, ảnh | 73,72% | 85,54% | 89,10% | 1,677962 |
| A3 | GPT-5.4, ảnh + OCR | **76,28%** | **87,53%** | **90,01%** | 1,750404 |
| A5 | GPT-5.4 mini, ảnh + OCR | 70,27% | 81,26% | 86,65% | 0,520879 |

Pilot tốn thêm 0,916010 USD. Đây là chi phí theo usage và price cards, chưa đối soát invoice tài khoản. Một A5 schema error chứa **6 QA** được tính lỗi trong toàn bộ 666 QA, không bỏ mẫu hoặc retry để tăng điểm. Null/error/missing đều giữ denominator. Các metric là dev subset, không phải final test.

**Benchmark/fallback chọn A3**: `gpt-5.4-2026-03-05`, image+OCR, prompt `teacher_vqa_v2`, detail high, reasoning none, output cap 4096, store false. A3−A2 = +2,55pp EM, paired 95% CI [+0,43; +4,75]pp. A5 rẻ hơn nhưng giảm 6,01pp, vượt ngưỡng fallback 2pp đã khóa. Fallback serving vẫn disabled. [Role freeze](../artifacts/phase2/final_v1/role_freeze.json), ADR-025.

## Quyền và điều kiện cho phase sau

| Mục | Hiện trạng | Điều kiện tiếp theo |
|---|---|---|
| API budget | 6,080008/20 USD; 511 attempts; reserved/uncertain=0 | Giữ ledger; số dư không mở thêm phạm vi benchmark |
| External processing | Grant owner đã xác nhận data/terms/retention, bind đúng archive/split/511 keys | Không tự mở sang test/OOD, dữ liệu mới hoặc online serving |
| Credential | `.env` đã dùng thành công, ignored; runtime không log key | `--env-file .env` sau permission gates; file không đi vào Git |
| Batch / API training export | **Chưa cấp**, flags false | Không upload Batch hoặc dùng evaluation cache train student |
| Label teacher | Strategy local open-weight ADR-014; Qwen3-VL-4B còn candidate | License/revision/VRAM/quality pilot phải đạt trước Phase 4; nếu fail giữ gold-only |
| GitHub/deploy | Phase 2 đã tích hợp main; thay đổi Phase 3 còn local, CI mới chưa xác minh; serving chưa ready | Chủ dự án tự commit/push; deployment thuộc Phase 6 |

Template permission trong Git vẫn deny/cap0; approval thật nằm trong `artifacts/phase2/approval.json` bị ignore. Không có blocker G2 còn mở; điều kiện label/serving thuộc các phase sau theo SOT, không bị coi đã đạt.

## Kiểm tra local mới nhất

| Kiểm tra | Kết quả thực tế |
|---|---|
| Windows Python 3.14.9 pytest | **331 passed, 9 skipped** |
| WSL ML-repro Python 3.11.14 pytest | **340 passed**, CPU unit suite (`CUDA_VISIBLE_DEVICES` rỗng) |
| Student unit cases | 24, gồm loss/gradient equivalence, mask, RNG, checkpoint integrity và v2 determinism config |
| Ruff check / format | Đạt; **125 Python files** |
| Schema drift | **40 schemas match** |
| File policy / YAML | Đạt **239 candidates** tại lượt kiểm; không là secret/content/license scan |
| Doctor | `inference_ready=false`, `model_not_configured`; API backend thuộc Phase 6 |
| GitHub CI / Docker | Không xác minh CI mới hoặc Docker trong lượt Phase 3 |
| GPU thực tế | Smoke52/resume/reload v2 đạt trên RTX3060, adapter diff0; parent campaign giữ điểm dừng; continuation đang chạy |

[Checks v3](../artifacts/phase3/checks_v3.json) gắn code SHA; 20 continuation cases đạt, gồm config LF/CRLF không đổi giá trị. Warning Starlette/httpx đã biết còn tồn tại. Không cài dependency, đổi driver, tải thêm model/dataset, reboot hoặc mở hosting.

## Bàn giao / lượt tiếp tục

- Local branch `codex/phase3-student-training`, base `d13360e`; chủ dự án đã tích hợp Phase 2 vào main. Không stage/commit/push, không đổi remote; chưa có bằng chứng CI cho thay đổi Phase 3.
- ADR-026 khóa protocol trước dev predictions. G3 chỉ được đóng sau smoke/resume, L1 và L2 đủ ba seed cùng báo cáo kiểm chứng.
- G0/G1/G2 evidence, frozen split và `PROJECT_OVERVIEW.md` giữ nguyên. Artifacts riêng tư bị ignore; số tổng hợp bàn giao nằm trong docs.


## Điểm dừng trước khi tiếp tục — 03/11/2026 (lịch sử)

- **Đã dừng campaign; không tự tiếp tục.** Cả ba seed 17/42/2026 train đủ 191 updates × 3.053 QA, checkpoint 96/191 đã lưu; không cần train lại.
- L1 và cả hai checkpoint của seed17/42 đã chấm đủ 666 QA mỗi lượt. Seed17/42 đều chọn step191 theo protocol.
- Seed2026/step96 dừng tại **238/666 QA**; giữ nguyên partial predictions, không tính là evaluation hoàn tất. Step191 seed2026 chưa chạy.
- Campaign ghi `complete=false`, child exit `-2` (SIGINT do yêu cầu pause), parent `RuntimeError` theo fail-fast; không coi đây là lỗi training hoặc G3 pass.
- Còn hai dev evaluations seed2026, hỗ trợ tổng hợp continuation có provenance, audit G3, báo cáo ba seed/CI/compute và cập nhật model card cuối cùng.
- **Đọc [PHASE3_HANDOFF](PHASE3_HANDOFF.md) để tiếp tục đúng điểm dừng.** Predictor/campaign hiện chưa có resume; không rerun campaign cũ, không ghi đè artifact, không sửa cờ complete để vượt gate.
- Bằng chứng riêng tư: [pause event](../artifacts/phase3/pause_event_v1.json). Chỉ tiếp tục GPU khi chủ dự án yêu cầu. Không stage/commit/push; CI mới và release chưa xác minh.

Kiểm tra lúc bàn giao pause: không còn process training/predict/campaign Phase 3 trong WSL; 16/16 source hashes khớp checks_v2; UTF-8 và git diff --check đạt; file policy/YAML đạt235 candidates. Không chạy lại GPU hoặc full tests cho cập nhật tài liệu.

## Lượt tiếp tục hiện tại

Chủ dự án yêu cầu đọc handoff và tiếp tục Phase 3. Đã kiểm16 source hashes, plan/protocol và cả6 checkpoint: khớp. Dùng `artifacts/phase3/continuation_v1`, chạy đủ666 dev QA cho seed2026 step96/191; giữ nguyên partial238 và campaign cũ. Không train lại; audit continuation đang triển khai, chưa đóng G3.

Cập nhật continuation: seed2026/step96 hoàn tất666/666 QA, strict EM44,1441%, F151,0423%, ANLS61,9251%, Numeric EM59,3668%,0 error/missing,1 cap hit. Step191 đang inference; chưa chọn checkpoint seed2026 hoặc đóng G3. [Metrics mới](../artifacts/phase3/continuation_v1/L2_seed2026_step96/metrics.json).

Môi trường sau resume: Python3.11.14,71/71 pinned packages khớp ML lock, không mismatch. [Environment v2](../artifacts/phase3/environment_v2.json). Không cài hoặc nâng package.

## Snapshot nhánh Phase 4 offline trước tích hợp — lịch sử, không là hiện trạng

# Trạng thái ViDocLens

Cập nhật: **03/11/2026 (Asia/Saigon)** · Owner: **Nguyễn Hữu Gia Minh**.

**G0–G2 đạt theo hồ sơ; G3/G4 chưa được xác nhận trong checkout laptop.** Chủ dự án đang làm Phase 3 trên PC, source chưa có ở đây. `phase4-offline` có bản đầu tại **`3ae2c4f`** do owner commit/push; phần bổ sung ADR-P4-002 đang **local, chưa stage/commit/push**. Đã hoàn thiện bốn nhóm tooling còn thiếu có thể kiểm CPU: local teacher orchestration, dev threshold grid, human audit workflow và core result comparison. Chưa chạy Qwen GPU, sinh silver thật, chọn ngưỡng thật, human review ảnh thật hoặc train P1/P2.

[SOT v1.12](../SOURCE_OF_TRUTH.md) · [ADR-P4-001/002](DECISIONS.md) · [workflow F0/F1](PHASE4_OFFLINE_WORKFLOW.md) · [công cụ bổ sung](PHASE4_LOCAL_TOOLS.md) · [bàn giao PC](PHASE4_OFFLINE_HANDOFF.md). Nhật ký cũ giữ trong [STATUS_HISTORY](STATUS_HISTORY.md), gồm snapshot offline v1 trước bổ sung. Code done, CPU checks, commit, push, CI và release là các trạng thái riêng.

## Bảng phase hiện hành

| Phase | Mục tiêu | State | Bằng chứng / bước tiếp |
|---|---|---|---|
| 0 | Foundation/feasibility | done | G0/ADR-018; GPU/OCR pilot và locks trong hồ sơ trước |
| 1 | Data/OCR/evaluator/OOD seed | done | G1 theo AI protocol ADR-021; [kết quả](PHASE1_RESULTS.md), không là human gold/final OOD |
| 2 | Teacher/API baselines | done | G2/ADR-025; [kết quả](PHASE2_RESULTS.md), code d13360e |
| 3 | Student/gold-only | in_progress (PC, owner-reported) | Chưa có source/checkpoint/G3 mới trên laptop; owner hoàn tất và tích hợp |
| 4 | Silver/chưng cất | in_progress | Tooling CPU đã có; Qwen adapter chưa smoke; còn real pilot/data/audit/training/G4 |
| 5 | Verifier/cascade/full OOD | planned | Chờ student bundles/calibration/validation |
| 6 | API/demo/final evaluation/deploy | planned | Inference chưa ready, chưa deploy |
| 7 | Báo cáo/release/tái lập | planned | Chờ final suite và release evidence |

## Task và bàn giao local

| ID | Công việc | State | Kết quả / điều kiện gỡ |
|---|---|---|---|
| P4-OFF-001 | Contracts/pool/local result exchange | done (code) | Bản đầu đã owner commit/push; frozen G10 boundaries không đổi |
| P4-OFF-002 | F0/F1/bundles/replay | done (code) | Numeric/raw/occurrence guards; semantic_check unknown; bổ sung atomic publish |
| P4-OFF-003 | Audit/nine experiment selections | done (code) | Exact-batch approval, P1-full/P1-size/P2 × 3 seeds; chưa training |
| P4-OFF-004 | Tests/docs/handoff | done (local) | SOT/ADR/status/history/runbooks/schema cập nhật; bổ sung chưa commit |
| P4-OFF-005 | Local teacher orchestration + adapter code | done (local CPU scope) | Snapshot/config/plan, grouped question-only requests, parser, raw transactional attempts, retry/resume; lazy Qwen GPU adapter **chưa smoke** |
| P4-OFF-006 | Dev threshold grid/selection | done (local code) | Đủ 4 thresholds trên cùng inputs; replay/hash checks, rationale/freeze; không tự chọn ngưỡng thật |
| P4-OFF-007 | Human audit workflow | done (local code) | Seeded four-stratum blind JSON packet/template/import; chưa người review ảnh thật, chưa có annotation UI |
| P4-OFF-008 | Results/fair comparison | done (local code) | 12-result contract, same data/profile/updates/exposure checks, missing denominator, seed mean/std, paired group bootstrap/CSV/slices |
| P4-PC-001 | Local teacher smoke/pilot/silver thật | blocked (execution) | Owner/PC khôi phục model/data, xác minh revision/license/quyền/VRAM/quality, exact-plan grant; mở quality gate trước silver generation |
| P4-PC-002 | Training integration/core matrix | blocked (execution) | Owner hoàn tất G3/source PC; nối selections/raw targets + per-qid exposure/result exporter; dev freeze/holdout audit rồi train/evaluate cùng budget/3 seeds |

F2/F3, label correction và semantic-constrained filter vẫn là extension/phase sau trong SOT; không đưa vào core bằng việc viết code laptop. Không thể hoàn tất G4 chỉ với mock backend hoặc fabricated training results.

## Kiểm tra đã chạy

Windows Python **3.14.0**, `.venv` CPU cục bộ; pytest9.2.0, pydantic2.14.2, Ruff0.17.3, NumPy2.5.4. Không cài torch/Transformers/Paddle, không sửa CUDA/ML/OCR locks. Không coi đây là compatibility lock GPU.

| Kiểm tra | Kết quả |
|---|---|
| Full pytest `-q -p no:cacheprovider --tb=short` | **400 passed**, 1 Starlette/httpx deprecation warning; 46 cases bổ sung trên 354 cũ |
| CLI sau khi bổ sung command `config` | **4 passed**; config/plan không import ML và workflow grid→freeze→review→comparison |
| Ruff check / format --check | Đạt; **132 Python files** formatted |
| Schema drift | **59 schemas match** (13 mới) |
| File policy/YAML | Đạt **262 candidate files**; không là secret/license review |
| Diff whitespace | `git diff --check` đạt |
| UTF-8 / links | **234 text files**, không BOM/replacement character hoặc missing repo-doc target; ignored data/artifact paths loại khỏi link existence check |
| Historical overview | Giữ nguyên SHA256 `d7d16d8d5400540c4e529cd07de92e1abf41c688584dbbf599ab5c67a6d3cf63` |
| Doctor | `inference_ready=false`, `model_not_configured`; không torch/Transformers/Paddle/NVIDIA runtime được phát hiện |
| GPU/model/data/training/Docker | Không chạy trong lượt laptop; Docker CLI có mặt không chứng minh runtime/deploy |

Evidence local tại mốc đó được ghi ở `artifacts/phase4/checks_offline_v2/summary.json` (artifact ignored, hiện không có trong workspace). Full pytest log lưu output tail của session đã hoàn tất; CLI recheck riêng sau thay đổi nhỏ. Tests dùng synthetic fixtures/MockTransport; không gọi paid provider hoặc đọc `.env`. Chạy ngoài sandbox Windows cho temp/hard-link và API TestClient sockets. Test Git workflow chỉ dùng temporary fixture repo, không stage project.

## Quyền và hạn chế

- Phase 2 giữ kết quả lịch sử: 511 requests/150 ảnh, cost theo usage **6,080008/20 USD**, replay không calls/spend mới; không tái thực thi trong lượt này. API training export/Batch upload/serving external vẫn disabled.
- Runner local chỉ dùng snapshot có sẵn, không download/public hosting. Snapshot và owner grants là attestation/hash, không tự chứng minh license/nguồn revision/quality. Grant generation và approval training tách biệt; holdout cần freeze. Model 4B/GPU adapter chưa được xác minh trên host thật.
- Grid/human/comparison đã có code, chưa có metrics nghiên cứu mới. Blind review cần người xem ảnh; fixture flag không được đổi thành evidence thật. Fairness checks kiểm manifest, không chứng minh trainer đã làm đúng. Missing/error/abstain vẫn ở denominator, bootstrap không tự bao gồm training variance.
- Test/OOD/dev_calibrate không mở trong Phase 4 workflow; gold chỉ trong evaluator. F1 không sửa raw label hoặc chứng nhận semantic truth. Data/cache/grants/weights/artifacts không đi cùng Git checkout.

## Git và bước tiếp theo

- Branch hiện tại **`phase4-offline`**, base Phase2 **`d13360e`**, HEAD **`3ae2c4f90965e6c4fb9c4cc42880a7a19a3bfff2`**. Bản đầu đã owner push; [CI của đúng commit này](https://github.com/minhnguyen1210/ViDocLens/actions/runs/41601272656) từng được xác minh success (Python3.11/3.12). Đây **không** là CI của phần bổ sung chưa commit.
- Lượt này assistant chỉ sửa worktree/kiểm tra: **không stage, commit, push, publish, đổi identity hoặc thêm author/co-author**. Không có release mới. Owner tự review/stage/commit/push bổ sung rồi kiểm CI của commit mới.
- Không sửa student/student configs, ML/OCR locks, core CLI, serving, Phase 2 provider/ledger hoặc PROJECT_OVERVIEW. Shared docs/exporter/schema cần hợp nhất nội dung khi về PC; không copy nguyên STATUS/SOT laptop đè tiến độ PC.
- Trên PC: bảo toàn Phase3 code/checkpoints → merge toàn bộ commits Phase4 → chạy CPU/schema checks → nối trainer/result exporter và smoke GPU → local teacher quality pilot/quyền → silver thật, dev grid/freeze, holdout human audit → L2/P1/P2 ba seed và comparison → xét G4 bằng evidence. Chi tiết file ownership/commands ở [handoff](PHASE4_OFFLINE_HANDOFF.md).

## Bàn giao Phase3 tại commit0060c32 — giữ làm lịch sử

# Trạng thái ViDocLens

Cập nhật: **03/11/2026 (Asia/Saigon)** · Owner: **Nguyễn Hữu Gia Minh**.

**G0, G1, G2 và G3 đã đạt local. Phase 3 hoàn tất theo SOT v1.12 / ADR-026–027.** [Báo cáo Phase 3](PHASE3_RESULTS.md) · [G3 evidence local](../artifacts/phase3/g3_report_v1.json) · [workflow](PHASE3_WORKFLOW.md). Phase 4–7 chưa triển khai; serving vẫn `inference_ready=false`.

[SOT](../SOURCE_OF_TRUTH.md) quy định gate; [CONTRIBUTING](../CONTRIBUTING.md) quy định workflow/Git; [history](STATUS_HISTORY.md) giữ lịch sử; [ADR](DECISIONS.md) ghi quyết định. Không suy phần trăm toàn dự án từ số phase/tests. Local done khác commit, push, CI và release.

## Bảng phase hiện hành

| Phase | Mục tiêu | State | Gate / bằng chứng / bước tiếp |
|---|---|---|---|
| 0 | Nền móng, dữ liệu/môi trường | **done** | G0: GPU/OCR thật, hash locks và dựng lại; ADR-018 |
| 1 | Data, OCR, evaluator, OOD khởi đầu | **done** | G1 theo AI protocol ADR-021; [báo cáo](PHASE1_RESULTS.md), không là human gold/final OOD |
| 2 | Teacher, ledger/cache và API baselines | **done** | G2 live evidence; [báo cáo](PHASE2_RESULTS.md), ADR-025 |
| 3 | Student training / gold-only | **done (local)** | G3 **9/9** tiêu chí đạt; smoke/resume/reload, L1 + hai checkpoint × ba seed, raw metric replay và continuation provenance |
| 4 | Silver và chưng cất | planned | G3 đã gỡ; còn gate local label teacher/quyền labels/quality/VRAM |
| 5 | Verifier/cascade, calibration, full OOD | planned | Cần G4 model bundles và calibration/full OOD |
| 6 | API/demo thật, final eval/deploy | planned | Cần G5, runtime/host và release gates |
| 7 | Báo cáo, release/tái lập | planned | Cần final suite/reproducibility/release evidence |

## Công việc Phase 3 đã hoàn thành

| ID | Công việc | State | Evidence |
|---|---|---|---|
| P3-001 | Training feasibility, loss mask, save/load/resume | **done** | Preflight toàn G10/dev; smoke52 và resume50→52; adapter diff0, greedy/fresh-process reload khớp |
| P3-002 | L1/L2-k10 ba seed và selection | **done** | Ba seed17/42/2026 train đủ191 updates/3.053 unique QA; L1 + 6 dev runs đủ666 QA mỗi run; chọn step191 cho cả ba seed |
| P3-003 | Continuation, final audit và bàn giao | **done** | Contract/schema,20 continuation cases; parent/partial giữ nguyên; metric replay; mean/std/paired CI/compute, model card và docs |

Không train lại sau pause. Seed2026/step96 cũ có238/666 predictions được giữ riêng; chạy mới đủ666 ở `continuation_v1`, rồi step191. Parent `campaign_v1` vẫn `complete=false`/SIGINT exit-2; [manifest continuation](../artifacts/phase3/continuation_manifest_v1.json) bind10 completed runs và1 partial cũ. G3 đạt trên evidence hoàn chỉnh, không sửa lịch sử thành công giả.

## Kết quả dev Phase 3

Tập dev cố định100 components/666 QA, numeric379 QA. Chỉ dùng dev_select, không test/OOD/audit/dev_calibrate; training chỉ G10 gold, không API output.

| Arm được chọn | Step | Strict EM | Token F1 | ANLS | Numeric EM |
|---|---:|---:|---:|---:|---:|
| L1 zero-shot | — | 34,38% | 41,96% | 54,47% | 47,49% |
| L2 seed17 | 191 | 45.65% | 53.18% | 64.02% | 61.21% |
| L2 seed42 | 191 | 45.80% | 53.17% | 63.67% | 61.74% |
| L2 seed2026 | 191 | 46.55% | 54.21% | 64.24% | 62.01% |
| **L2 mean (3 seeds)** | — | **46.00%** | **53.52%** | **63.98%** | **61.65%** |

EM sample SD **0.483 điểm %**. Mean L2−L1 **+11.612 điểm %**, paired95% CI **[8.736; 14.467]** (2.000 group resamples, seed42). Bootstrap không bao gồm training variance; đây là dev selection, không phải final test hoặc ensemble.

Training peak reserved3,3008GiB trên RTX3060 12GB; max train sequence462/target105,0 truncate. Ba lượt train tổng108,10 phút cho updates; 12 matched runs ước tính7,21 training GPU-hours, chưa gồm label/OCR/eval/load/save/retry. [Chi tiết compute](PHASE0_BUDGET.md). Context2048 là ceiling, chưa stress-test worst-case mọi chuỗi2048.

## Kiểm tra local mới nhất

| Kiểm tra | Kết quả thực tế |
|---|---|
| Windows Python3.14.9 pytest | **331 passed,9 skipped** |
| WSL ML-repro Python3.11.14 pytest | **340 passed**, CPU suite, CUDA_VISIBLE_DEVICES rỗng |
| Student / continuation cases | 24 / 20; mask/causal loss/RNG/checkpoints và provenance/path/partial/config LF-CRLF |
| Ruff check / format | Đạt;125 Python files |
| Schema drift | **40 schemas match** |
| File policy / YAML | Đạt239 candidates tại lượt kiểm; không là secret/license scanner |
| Runtime lock sau resume | **71/71 packages match**, [environment v2](../artifacts/phase3/environment_v2.json) |
| GPU / raw metric replay | Smoke/resume/reload,3 full training runs,7 complete dev runs và G3 audit đạt |
| Doctor / serving | `inference_ready=false`, `model_not_configured`; backend sản phẩm thuộc Phase6 |
| GitHub CI / Docker | Chưa xác minh CI mới hoặc Docker trong lượt Phase3 |

[Checks v3](../artifacts/phase3/checks_v3.json) bind source SHA; Starlette/httpx warning đã biết còn tồn tại. Không cài dependency, thay driver, tải model/dataset mới, reboot hoặc mở hosting trong Phase3. Lượt cuối chỉ chỉnh docs sau khi code checks/G3 pass; không chạy thêm inference.

## Quyền và ranh giới còn hiệu lực

- Phase2:511 requests/150 ảnh,6,080008 USD theo usage trong cap20 USD; replay511/511 cache hits không thêm calls/spend. [G2 report](../artifacts/phase2/final_v1/report.json). Không phát sinh API spend ở Phase3; số dư không mở thêm phạm vi benchmark.
- Grant external bind đúng data/split/request keys Phase2; không tự mở test/OOD, dữ liệu mới hoặc serving. API output training export và Batch upload vẫn chưa cấp.
- Label strategy Phase4 là local open-weight có gate riêng; Qwen3-VL-4B còn candidate. Không dùng evaluation cache API để train.
- G1 AI references giữ provenance; không coi là human gold/final OOD. Base model pretraining contamination chưa audit độc lập.

## Bàn giao và việc kế tiếp

- **Local done:** Phase3/G3 đủ evidence. Nhánh `codex/phase3-student-training`, base`d13360e`; source/docs mới còn local.
- **Git:** assistant không stage/commit/push, không đổi remote. Chủ dự án tự review, commit và push theo CONTRIBUTING. CI mới/release chưa được xác minh.
- **Artifacts:** checkpoint/optimizer/processor, raw predictions, data và private reports bị ignore, không nằm trong GitHub checkout. `PROJECT_OVERVIEW.md`, frozen split và G0–G2 evidence giữ nguyên. [Model card](MODEL_CARD.md) chứa checkpoint hashes; [handoff](PHASE3_HANDOFF.md) giữ lịch sử pause, không phải việc còn dang dở.
- **Tiếp theo:** khi chủ dự án yêu cầu Phase4, mở gate local label teacher: xác minh license/revision/quyền training labels, profile VRAM và quality pilot; rồi triển khai silver/filter/matched P1/P2 theo SOT. Không chạy Phase4 trong lượt này. Không còn blocker G3.

Kiểm tra bàn giao cuối:20/20 source hashes khớp checks_v3;12 tài liệu UTF-8/liên kết local đạt; git diff --check đạt; Git index rỗng; không còn process Phase3 train/predict/campaign/audit trong WSL. Parent campaign checksum vẫn khớp pause event.
## 03/11/2026 — các mốc kiểm tra tích hợp Phase 4

- Integration v1: Windows 453 passed/10 skipped; WSL 463 passed; 69 schemas.
- Integration v2: Windows 466 passed/10 skipped; WSL 476 passed; 71 schemas, thêm raw single-QA/replay/selection và OCR shard.
- Integration v3: Windows 470 passed/10 skipped; WSL 480 passed; 71 schemas, thêm kiểm chứng smoke evidence từ file thật. Logs/check manifests ở `artifacts/phase4/checks_integration_{windows,wsl}_v{1,2,3}`.
- Các mốc này là local CPU checks, không là GPU training Phase 4, human review, G4 hoặc CI mới. Phase 3 giữ nguyên; index rỗng, chưa stage/commit/push Phase 4.
## 03/11/2026 — teacher Phase 4 và freeze F1

Structured v2 chạy đủ 113 requests/666 QA: strict-item giữ 597 answered (89,64%), EM 35,14%; không đạt gate coverage 90%. Raw single-QA chạy đủ 666 requests: 641 answered, 23 unanswerable, 2 incomplete, không runtime error; EM 36,49%, ANLS 61,34%, generation 650,00 giây, peak reserved 4.599.054.336 bytes. Raw đạt 5/5 tiêu chí và được chọn theo rule đã ghi trước metrics; không nhận teacher đã vượt L2.

Grid dev chọn tau=0: precision 70,27%, recall 32,10%, retention 17,32%; 78 đúng/111 kept/641 eligible, 33 false accept và 165 false reject. Rule đã freeze trước audit; bắt đầu teacher/OCR toàn audit 504 ảnh/3.454 QA. Chưa full train silver, core training, human review hoặc G4. Hai OCR train processes giảm priority nice=10 để ưu tiên audit; recipe giữ nguyên, logs tại `artifacts/phase4/cpu_priority_v1.json`.

## 03/11/2026 — kiểm tra báo cáo và bàn giao Phase 4

- Integration v4: Windows 474 passed/10 skipped; WSL CPU 484 passed; 71 schemas.
- Integration v5: Windows 475 passed/10 skipped (15,42 giây); WSL CPU 485 passed (18,39 giây); Ruff/format 188 Python files, 71 schemas và file policy/YAML 334 candidates đạt. Logs/check manifests tại `artifacts/phase4/checks_integration_{windows,wsl}_v{4,5}`; không có bằng chứng GitHub CI mới.
- Thêm formatter Markdown dùng evidence G4 đã bind, từ chối fixture/checksum đổi/thiếu machine gate, không công nhận human review từ kết quả máy. Thay đổi reporter không sửa sáu teacher source files đã freeze; training plans chưa được tạo tại mốc này. Sau campaign sẽ chạy final checks trên toàn source hiện hành trước G4.
- Teacher/OCR audit và OCR train tiếp tục chạy; chưa có human packet hoặc kết quả core training ở mốc kiểm tra này. Chưa nhận Phase 4 hoàn tất.

## 03/11/2026 — cache worker OCR bị OOM và recovery

Worker phụ `train_ocr_cache_shard1_v1` dừng sau444/2037 ảnh, không có summary complete; kernel ghi global OOM kill, task list gắn với relay1375. Wrapper trả exit1. Giữ nguyên các JSON/ảnh/cache và log; không coi partial là full coverage. Run chính và audit tiếp tục.

Recovery v2 chờ audit OCR hoàn tất và teacher train đã bắt đầu trả lời, tránh chồng thêm tải lúc load model. Sau đó chạy tuần tự shard16–31/32 (khoảng127ảnh/process), cùng pool/model/4threads/recipe/cache identity; mỗi process ở user scope có MemoryMax5GiB và MemorySwapMax1GiB. Đã kiểm khả dụng user scope bằng lệnh `true`; chưa nhận các shard mới đã hoàn tất. Scope chỉ áp cho worker mới, không đổi WSL RAM/driver/MLlock hoặc process khác. Full exporter vẫn phải kiểm đủ4.073 ảnh của run chính.

## 03/11/2026 — teacher holdout xong, bổ sung báo cáo chi phí

Teacher audit hoàn tất3.454 requests/QA:3.315 answered,120 unanswerable,19 incomplete; mỗi request1attempt. Batch Pydantic/digest khớp manifest. Tổng generation3.474,536263 giây, peak reserved4.603.248.640 bytes; chưa là quality metric hoặc tổng wall time. OCR holdout còn chạy ở mốc này.

G4 bind thêm hai manifest sinh nhãn full train/holdout để reporter ghi chi phí từ từng request, phân biệt số đo thiếu và phần load/OCR/retry ngoài run. Báo cáo diễn giải H2 theo CI đã tính, giữ giới hạn dev/seed variance. Không sửa source teacher đã freeze; training plans chưa tạo. Handoff watcher v1 được chủ động dừng khi còn chờ máy, giữ state KeyboardInterrupt; watcher v2 thay thế với report hash mới, chưa cập nhật docs thành done.

Checks v6: Windows475 passed/10 skipped(9,43giây), WSL CPU485 passed(16,46giây); Ruff/format188files,71schemas,334candidate files/YAML đạt. Logs/source hashes ở `artifacts/phase4/checks_integration_{windows,wsl}_v6`; chưa CI hoặc G4.

Holdout thực chạy xong: Qwen raw3.454/3.454 requests,3.315 answered,120 unanswerable,19 incomplete,1 attempt/request; generation3.474,54 giây,peak reserved4.603.248.640 bytes. PaddleOCR504/504 ảnh,22.387 spans,0 empty, cache hits0, p50 9,10s/p95 12,95s.

Audit F1 tau=0: eligible3.315, kept588, correct eligible1.214/correct kept395, precision67,18%, recall32,54%, retention17,74%, false accept193/false reject819. Theo answer type precision/recall: numeric71,26%/26,74%, text61,90%/54,42%, hybrid61,54%/36,70%. Low OCR-confidence bin 83 eligible/2 kept; tỷ lệ cần thận trọng vì mẫu nhỏ. Không chỉnh filter theo kết quả audit. Export100 human-review mẫu,25 mỗi bốn strata; các judgment còn trống. HUMAN gate chưa đạt.

## 05/11/2026 — Phase 4 hoàn tất local (G4 pass)

- G4 report artifacts/phase4/g4_report_reviewed_v2.json: pass,10/10 criteria; human review 100/100 đã attested và replay.
- Core matrix đủ 9 arms (P1-full/P1-size/P2 × seeds17/42/2026),191 updates/arm, predictions và metrics step96/191; result exporter/comparison replay đủ12 results.
- H2 primary P2−P1-size: +2.40 pp EM, paired group-bootstrap 95% CI [+0.72,+4.17] pp; CI conditional trên3 seeds, không bao gồm training variance; dev_select, không final test.
- Final checks: WSL pytest485 passed (một deprecation warning), Ruff/format/doctor/repository pass,71 schemas match; serving vẫn model_not_configured/inference_not_ready.
- Run7 cũ dừng tại75/191 theo yêu cầu nghỉ máy và được preserve cùng SHA manifest; run7 mới chạy lại từ step0; run8–9 hoàn tất. Parent campaign JSON vẫn complete=false để giữ lịch sử attempt cũ. Continuation: artifacts/phase4/recovery_after_run6_v1/continuation.json.
- [Báo cáo Phase4](PHASE4_RESULTS.md). Local completion không đồng nghĩa staged/committed/pushed, GitHub CI hay release. Git index không thay đổi; chủ dự án tự commit/push.

## Snapshot trước tích hợp Phase5 — 26/11/2026

# Trạng thái ViDocLens

Cập nhật: **05/11/2026 (Asia/Saigon)** · Owner: **Nguyễn Hữu Gia Minh**.

**G0–G4 đã đạt local; Phase 4 hoàn tất theo SOT v1.14 / ADR-P4-003.** [Báo cáo Phase 4](PHASE4_RESULTS.md) · [G4 evidence](../artifacts/phase4/g4_report_reviewed_v2.json). Phase 5–7 chưa triển khai; API serving vẫn inference_not_ready.

[SOT](../SOURCE_OF_TRUTH.md) quy định gate; [CONTRIBUTING](../CONTRIBUTING.md) quy định workflow/Git; [history](STATUS_HISTORY.md) giữ lịch sử; [ADR](DECISIONS.md) ghi quyết định. Không suy phần trăm toàn dự án từ số phase/tests. Local done khác commit, push, CI và release.

## Bảng phase hiện hành

| Phase | Mục tiêu | State | Gate / bằng chứng / bước tiếp |
|---|---|---|---|
| 0 | Nền móng, dữ liệu/môi trường | **done** | G0: GPU/OCR thật, hash locks và dựng lại; ADR-018 |
| 1 | Data, OCR, evaluator, OOD khởi đầu | **done** | G1 theo AI protocol ADR-021; [báo cáo](PHASE1_RESULTS.md), không là human gold/final OOD |
| 2 | Teacher, ledger/cache và API baselines | **done** | G2 live evidence; [báo cáo](PHASE2_RESULTS.md), ADR-025 |
| 3 | Student training / gold-only | **done (local)** | G3 **9/9** tiêu chí đạt; smoke/resume/reload, L1 + hai checkpoint × ba seed, raw metric replay và continuation provenance |
| 4 | Silver và chưng cất | **done (local)** | G4 **10/10 tiêu chí** pass; 9 matched runs, 12 results, human review thật và final replay; [báo cáo](PHASE4_RESULTS.md) · [gate](../artifacts/phase4/g4_report_reviewed_v2.json) |
| 5 | Verifier/cascade, calibration, full OOD | planned | Cần G4 model bundles và calibration/full OOD |
| 6 | API/demo thật, final eval/deploy | planned | Cần G5, runtime/host và release gates |
| 7 | Báo cáo, release/tái lập | planned | Cần final suite/reproducibility/release evidence |

## Công việc Phase 3 đã hoàn thành

| ID | Công việc | State | Evidence |
|---|---|---|---|
| P3-001 | Training feasibility, loss mask, save/load/resume | **done** | Preflight toàn G10/dev; smoke52 và resume50→52; adapter diff0, greedy/fresh-process reload khớp |
| P3-002 | L1/L2-k10 ba seed và selection | **done** | Ba seed17/42/2026 train đủ191 updates/3.053 unique QA; L1 + 6 dev runs đủ666 QA mỗi run; chọn step191 cho cả ba seed |
| P3-003 | Continuation, final audit và bàn giao | **done** | Contract/schema,20 continuation cases; parent/partial giữ nguyên; metric replay; mean/std/paired CI/compute, model card và docs |

Không train lại sau pause. Seed2026/step96 cũ có238/666 predictions được giữ riêng; chạy mới đủ666 ở `continuation_v1`, rồi step191. Parent `campaign_v1` vẫn `complete=false`/SIGINT exit-2; [manifest continuation](../artifacts/phase3/continuation_manifest_v1.json) bind10 completed runs và1 partial cũ. G3 đạt trên evidence hoàn chỉnh, không sửa lịch sử thành công giả.

## Kết quả dev Phase 3

Tập dev cố định100 components/666 QA, numeric379 QA. Chỉ dùng dev_select, không test/OOD/audit/dev_calibrate; training chỉ G10 gold, không API output.

| Arm được chọn | Step | Strict EM | Token F1 | ANLS | Numeric EM |
|---|---:|---:|---:|---:|---:|
| L1 zero-shot | — | 34,38% | 41,96% | 54,47% | 47,49% |
| L2 seed17 | 191 | 45.65% | 53.18% | 64.02% | 61.21% |
| L2 seed42 | 191 | 45.80% | 53.17% | 63.67% | 61.74% |
| L2 seed2026 | 191 | 46.55% | 54.21% | 64.24% | 62.01% |
| **L2 mean (3 seeds)** | — | **46.00%** | **53.52%** | **63.98%** | **61.65%** |

EM sample SD **0.483 điểm %**. Mean L2−L1 **+11.612 điểm %**, paired95% CI **[8.736; 14.467]** (2.000 group resamples, seed42). Bootstrap không bao gồm training variance; đây là dev selection, không phải final test hoặc ensemble.

Training peak reserved3,3008GiB trên RTX3060 12GB; max train sequence462/target105,0 truncate. Ba lượt train tổng108,10 phút cho updates; 12 matched runs ước tính7,21 training GPU-hours, chưa gồm label/OCR/eval/load/save/retry. [Chi tiết compute](PHASE0_BUDGET.md). Context2048 là ceiling, chưa stress-test worst-case mọi chuỗi2048.

## Kiểm tra local mới nhất — tích hợp Phase4

| Kiểm tra | Kết quả thực tế |
|---|---|
| Windows Python3.14.9 pytest | **475 passed, 10 skipped** tại integration v6 (trước final WSL run) |
| WSL ML-repro Python3.11.14 pytest | **485 passed**, CPU suite, CUDA_VISIBLE_DEVICES rỗng; final run v1 |
| Ruff check / format | Final WSL: đạt; 188 Python files |
| Schema drift | Final WSL: **71 schemas match** |
| File policy / YAML | Final WSL: đạt 334 candidates; không là secret/license scanner |
| Preservation | **1.523/1.523 files** khớp SHA/size: toàn artifacts Phase3, frozen split, PROJECT_OVERVIEW |
| Doctor / serving | `inference_ready=false`, `model_not_configured`; G4 không tự tích hợp API |
| Git index | Rỗng; không stage/commit/push |
| GitHub CI | main0060c32 run41628624494 đã success tại lần audit; chưa có CI cho working tree hiện tại |

[Windows integration v6](../artifacts/phase4/checks_integration_windows_v6/checks.json) ·
[final WSL v1](../artifacts/phase4/checks_final_wsl_v1/checks.json) bind source/config/schema hashes.
Final WSL pytest có một Starlette/httpx deprecation warning. CPU checks tách biệt với bằng chứng
GPU/training; kết quả execution và G4 được báo riêng bên dưới.

## Quyền và ranh giới còn hiệu lực

- Phase2:511 requests/150 ảnh,6,080008 USD theo usage trong cap20 USD; replay511/511 cache hits không thêm calls/spend. [G2 report](../artifacts/phase2/final_v1/report.json). Không phát sinh API spend ở Phase3; số dư không mở thêm phạm vi benchmark.
- Grant external bind đúng data/split/request keys Phase2; không tự mở test/OOD, dữ liệu mới hoặc serving. API output training export và Batch upload vẫn chưa cấp.
- Phase 4 local open-weight hoàn tất theo grants/pools đã bind; không dùng evaluation cache API để train. G4 không mở API training export, serving hoặc public hosting.
- G1 AI references giữ provenance; không coi là human gold/final OOD. Base model pretraining contamination chưa audit độc lập.

## Phase 4 — hoàn tất local

| ID | Công việc | State | Bằng chứng / điều kiện hoàn tất |
|---|---|---|---|
| P4-001 | Tích hợp offline trên main G3 | **done local** | Preservation 1.523/1.523 files; Phase 3 giữ nguyên |
| P4-002 | Teacher local license/snapshot/pilot | **done local** | Raw single-QA đạt pilot gate; 666 QA, EM36,49%, coverage96,25%; snapshot/replay đã bind |
| P4-003 | Full OCR / silver / filter freeze | **done local** | Train_fit 27.774 QA, OCR 4.073 ảnh, audit 3.454 QA; frozen filter và human review 100/100 replay pass |
| P4-004 | Mixed sampler/trainer/comparison | **done local** | 9 runs × 191 updates; step96/191 predictions; 12-result exporter/comparison replay pass |
| P4-005 | Holdout/human review/G4 | **done local** | G4 pass 10/10; [report](PHASE4_RESULTS.md), [checks](../artifacts/phase4/checks_final_wsl_v1/checks.json) |

Hai lỗi được giữ lịch sử: pilot_v1 bị dừng khi Transformers ghi đè greedy bằng sampling;
pilot_v2 khóa kwargs trực tiếp và có regression CPU trên stack thật. Parser legacy có thể
loại cả nhóm vì1item sai schema; `strict_item_reparse_v1` là view có provenance riêng,
không sửa raw/model output/cache, giữ valid siblings và fail đúng qid. Áp cùng policy cho
pilot/grid/audit/train trước quality metrics; không đọc gold để chọn parser.

## Pilot teacher và filter dev đã đo

Cùng cohort Phase 3: 666 QA/100 ảnh; cả hai cache được replay không gọi model thêm.
Raw giữ 641 answered, 23 unanswerable và 2 incomplete; không có runtime inference error.

| Candidate | Answered coverage | Strict EM | ANLS | Generation time | Gate |
|---|---:|---:|---:|---:|---|
| Structured + strict-item | 89,64% | 35,14% | 55,12% | 57,99 phút | Fail coverage 90% |
| **Raw single-QA** | **96,25%** | **36,49%** | **61,34%** | **10,83 phút** | **Pass 5/5** |

Raw EM = 243/666 so với L1 = 229/666. Đây là gate khả thi để chạy thí nghiệm;
teacher chưa vượt L2 mean 46,00%. GPU peak reserved raw 4.599.054.336 bytes;
time chỉ generation trên host dùng chung, không là latency serving hoặc end-to-end.
[Selection](../artifacts/phase4/teacher_selection_v1/selection.json) giữ cả candidate
thất bại; [raw report](../artifacts/phase4/teacher_selection_v1/raw_report.json) bind
plan/source/cohort/cache/G3. Không hạ ngưỡng sau khi thấy kết quả.

F1 chọn `tau-000` theo rule đã đăng ký: precision cao nhất, recall không thấp hơn
exact-only. Trên dev: 111/641 nhãn hợp lệ được giữ (**17,32%**), 78 nhãn đúng;
precision **70,27%**, recall **32,10%**, false accept 33 và false reject 165.
[Grid đầy đủ](../artifacts/phase4/execution_v1/grid/grid.json) và
[config đã freeze](../artifacts/phase4/execution_v1/labeling/freeze/config.json).
Các số dev này không đại diện chất lượng holdout; xem outcome holdout đo riêng bên dưới. Không chỉnh rule theo audit.

## Holdout, human review và G4 đã hoàn tất

Trên 3.454 QA audit, teacher có **3.315 answered, 120 unanswerable, 19 incomplete**;
OCR hoàn tất 504/504 ảnh với 22.387 spans. F1 freeze giữ 588/3.315 eligible:
precision **67,18%**, recall **32,54%**, retention **17,74%**, false accept **193**,
false reject **819** (1.214 correct eligible/395 correct kept). Đây là outcome audit;
không dùng để tune lại filter. OCR confidence bins chỉ là proxy của engine, không là
human quality hoặc chứng nhận đáp án đúng nghĩa trường.

Reviewer thật đã xem ảnh và điền đủ **100/100 judgments** (25 mỗi stratum) cùng
attestation; replay qua [human review summary](../artifacts/phase4/g4_report_reviewed_v2_human_review.json)
đạt. G4 report pass **10/10**. [Báo cáo kết quả](PHASE4_RESULTS.md) chứa metrics,
hạn chế và evidence chi tiết.

Worker Phase 4 đã dừng sau khi sinh nhãn, OCR, comparison và G4 hoàn tất. Worker cache
phụ v1 bị OOM sau 444/2.037 ảnh; partial/cache/logs được giữ nguyên. OCR recovery v2
và run chính đã hoàn tất pool đúng identity; các attempt dở không được tính thành full
run. [Recovery v2](../artifacts/phase4/ocr_cache_recovery_v2.json) và
[execution runbook](PHASE4_EXECUTION.md) lưu provenance.

## Bàn giao và bước tiếp theo

- **Phase 4:** complete local; G4 pass 10/10. [Báo cáo](PHASE4_RESULTS.md) · [gate](../artifacts/phase4/g4_report_reviewed_v2.json) · [comparison](../artifacts/phase4/execution_v1/comparison/comparison.json) · [final checks](../artifacts/phase4/checks_final_wsl_v1/checks.json).
- **Campaign recovery:** 9 matched runs, 12-result export và comparison complete. Parent campaign.json vẫn complete=false vì SIGINT có chủ đích sau lượt6; không sửa lịch sử. Run7 cũ tại75/191 được giữ với SHA manifest; run7 mới chạy từ step0 rồi hoàn tất cùng run8–9. [Continuation state](../artifacts/phase4/recovery_after_run6_v1/continuation.json).
- **Checks:** WSL CPU suite 485 passed; Ruff, format, doctor,71 schemas và repository policy pass. Serving vẫn model_not_configured/inference_ready=false; không có CI GitHub mới, Docker/release chưa xác minh.
- **Git:** working tree chứa thay đổi Phase4 để review; Git index trống. Không stage, commit hoặc push. Chủ dự án review rồi tự commit/push thủ công.
- **Bước tiếp:** không còn bước kỹ thuật Phase4. Phase5 là task riêng theo SOT, chưa tự bắt đầu.

Phase3 artifacts/source và PROJECT_OVERVIEW giữ nguyên. Parent campaign partial, interrupted run7, logs/cache/checkpoints được giữ như evidence; local completion không đồng nghĩa commit, push, CI hoặc release.

## Snapshot STATUS 26/11/2026 — sau tích hợp PC, trước verifier v1/v2


Cập nhật 26/11/2026. G0–G4 đạt local; Phase5 **in_progress**, G5 chưa đạt.
SOT v1.15 / ADR-P5-002. Không có release hoặc inference API ready.

| Phase/task | State | Evidence / bước tiếp |
|---|---|---|
| 0–2 | done | Environment, split, evaluator, API baseline; reports lịch sử |
| 3 | done | G3 9/9; ba seed G10; không retrain |
| 4 | done | G4 10/10; artifacts/report giữ nguyên |
| P5-001 tích hợp tooling | done local | c2540fd được nhập chọn lọc lên main f91c2df; không stage/commit |
| P5-002 cohort/export/inference | done local (code/export) | Cohort666QA, seed42/step191, max3lines; bridge thật đã export; GPU mới chưa chạy |
| P5-003 verifier/freeze | planned | Cần evaluation/human error review trên dev thật |
| P5-004 calibration/cascade | planned | Cần freeze + backend provider, grant/budget/price mới, teacher-all cùng protocol |
| P5-005 OOD/final manifest/G5 | planned | Cần OOD mới có quyền/human gold; preregistration rồi audit G5 |
| 6–7 | planned | API/KIE/final suite/deploy/release chưa làm |

### Git và checks

Main hiện chứa source Phase5 chưa commit; index trống. Owner tự stage/commit/push.
CI main f91c2df đã success ở run41967604919 (kiểm ở lượt audit trước),
không chứng nhận working tree Phase5. STATUS trước tích hợp đã lưu vào HISTORY.
Kết quả kiểm tra lượt tích hợp được ghi bên dưới sau khi hoàn tất.

### Ranh giới và bàn giao

G4 artifacts, Phase3 checkpoints, frozen split và PROJECT_OVERVIEW bất biến.
P2 43,34% thấp hơn L2 46,00% trên dev, dù hơn P1-size2,40pp; không sửa lại filter
hay train để đổi kết luận. Parent attempts bị ngắt vẫn giữ complete=false.
Grant Phase2 không mở sang Phase5; chưa đọc key/gọi API. AI OOD seed không là human gold.
Bước tiếp: kiểm outputs bridge, đánh giá/freeze verifier rồi mới mở calibration;
chuẩn bị quyền/API budget và OOD human song song, không cần train lại Phase3–4.

### Kiểm tra bàn giao 26/11/2026

- WSL CPU suite: **558 passed**, 1 Starlette/httpx deprecation warning. Sau thay đổi
  source-snapshot runner, targeted bridge **7 passed** cả Windows và WSL.
- Windows full trước2test runner bổ sung: **546 passed/10 skipped**; targeted cuối7passed.
- Ruff check/format: pass,213Python files; **93 schemas match**; repository policy381candidates pass.
- G4 baseline commit257source files khớp sau chỉ xét newline UTF-8; exceptions được
  báo bởi verify.integrity. Preservation **1.523/1.523** files pass.
- Export thực **666 observations**, P2seed42/step191; G4/cohort/checkpoint context pass.
- GPU mới/provider/paid API: chưa chạy; tests runner dùng synthetic mocks, không quality evidence.
- Doctor inference_ready=false/model_not_configured. Docker/public/release chưa xác minh.
- Source/docs local chưa stage/commit/push; không có CI cho thay đổi mới.

Chi tiết/lệnh: [Phase5 PC workflow](PHASE5_PC_WORKFLOW.md). G5 chưa đạt;
không nhận toàn Phase5 hoàn tất từ code/tests/export. Blocker external: cần grant mới
và price/budget/backend; human OOD cần owner cung cấp/thu nguồn có quyền và review thật.

## Snapshot STATUS 30/11/2026 — trước spot-check OOD và G5

Cập nhật 30/11/2026. G0–G4 đạt local; Phase5 **in_progress**, G5 chưa đạt.
SOT v1.19 / ADR-P5-006. Không có release hoặc inference API ready.

**30/11 — OOD reference (ADR-P5-006):** owner không có ảnh thật; bộ hóa đơn tiếng Việt công khai
đều dùng ảnh MC-OCR (nằm trong ReceiptVQA). Final OOD = hai lát đăng ký trước
(`configs/ood/reference_ood_v1.json`): hóa đơn tiếng Việt tổng hợp và ảnh thật CORD/SROIE (CC BY 4.0,
owner duyệt tải). Đã dựng xong bộ và gói kiểm 20%; **chờ owner chấm** rồi curate → preregister → G5.

**30/11 — verifier v2 và routing đã freeze (local):** owner review blind 97 QA, freeze
`open-tau-010` (`artifacts/phase5/verifier_freeze_v2`, selected_by Minh, có ghi hạn chế). Calibration
dev_calibrate 1.303 QA/190 ảnh chạy theo lưới đăng ký trước `configs/verifier/routing_grid_v1.json`;
không điểm nào đạt target, luật chọn ngưỡng **1.0** và owner duyệt freeze kèm hạn chế
(`artifacts/phase5/routing_freeze_v1`). Serving chưa nạp freeze này.

**30/11 — fallback chuyển sang local miễn phí (ADR-P5-004):** key OpenAI trả 401
`expired_secret_key` (probe `/v1/models` + 1 Responses tối thiểu, không usage/charge). Owner từ chối
nạp tiền. Đăng ký `configs/verifier/fallback_selection_v1.json` trước metric; owner duyệt tải
Qwen3-VL-8B-Instruct `0c351dd`: 15 file/17.545.914.364 bytes khớp hash upstream. Smoke WSL NF4
trên 1 ảnh tổng hợp: load 113 s, peak reserved 6,18 GiB nạp / 6,23 GiB sinh, không offload
(`artifacts/phase5/fallback_smoke_v1`); chưa là bằng chứng chất lượng hoặc pilot. **Không điền gói review 97 QA hiện tại**: binding fallback
đổi nên gói sẽ được dựng lại sau khi chọn fallback. Đã xóa `OPENAI_API_KEY` khỏi `.env`; API v1 chỉ
local/cascade-local (`allow_external=true` → 403); SOT/README/runbooks đồng bộ ADR-P5-004.

| Phase/task | State | Evidence / bước tiếp |
|---|---|---|
| 0–2 | done | Environment, split, evaluator, API baseline; reports lịch sử |
| 3 | done | G3 9/9; ba seed G10; không retrain |
| 4 | done | G4 10/10; artifacts/report giữ nguyên |
| P5-001 tích hợp tooling | done local | c2540fd nhập chọn lọc lên main f91c2df |
| P5-002 cohort/export/inference | done local | Export 666 observations; GPU smoke tái tạo 666/666 answers + token IDs |
| P5-003 verifier/freeze | done local | Owner review 97 QA; freeze `open-tau-010` ở `verifier_freeze_v2` (profile `a6c7b854…0d08`) |
| P5-004a fallback local | done local | `q8b-image-ocr` chọn theo rule (61,71% > P2 42,94%), freeze `fallback_freeze_v1`; pc binding cập nhật |
| P5-004 calibration/cascade | done local (target **không đạt**) | Student/OCR/teacher-all/verify/grid dev_calibrate; rule → ngưỡng 1.0, freeze `routing_freeze_v1`; serving chưa nạp |
| P5-005 OOD/final manifest/G5 | **blocked (owner)** | Reference OOD 446 tài liệu/2.118 QA + gói kiểm 424 QA đã dựng; systems/failure tests sẵn; chờ owner spot-check |
| 6–7 | planned | API/KIE/final suite/deploy/release chưa làm |

### OOD reference (ADR-P5-006, chưa có model nào chạy trên OOD)

| Lát | Tài liệu | QA | Trả lời được | Mẫu kiểm (20%) | Nguồn đáp án |
|---|---:|---:|---:|---:|---|
| A `synthetic_vi_receipt` | 199 | 1.174 | 1.076 | 235 | renderer (`synth_receipt_v1`) |
| B `public_real_cross_lingual` | 247 (CORD 97, SROIE 150) | 944 | 944 | 189 | annotation CORD/SROIE |

- Lát A: 200 hóa đơn (A4 50, 80mm 82, 58mm 68; photo 97, scan 59, clean 44), 10 loại cửa hàng + GTGT;
  20 QA bị loại vì không đạt ngưỡng đọc được. Bộ sinh tất định (test), font Windows ghim SHA.
- Lát B: CORD-v2 test `51c65f17…` và SROIE mirror test `04f8f31b…` khớp LFS; chỉ lấy từ giá trị
  (`is_key=0` ở CORD), bỏ địa chỉ SROIE.
- Dedup với 9.500 ảnh ReceiptVQA (ngưỡng Phase 1): cách ly `cord:0039`, `cord:0099`, `synthvi:0110`;
  khoảng cách nhỏ nhất còn lại full 6/rotation 6/crop60 6/gradient 7.
- Set `ac566c48…`, gói `artifacts/phase5/ood_spotcheck_v1` (packet `6027a673…`). Lát đạt khi
  sai+không chắc ≤3%; mẫu gắn cờ bị loại.
- Bằng chứng G5 khác đã có: `g5_v1/final_systems.json` (12 checkpoint G4 + fallback), JUnit
  `failure_tests.xml` 53/53 pass; snap không đổi chữ số (dev_select 17, dev_calibrate 22 snap).
  Chạy thử toàn chuỗi với submission giả trong scratchpad đã thông rồi bị xóa; **chưa phải kết quả G5**.

### Human review verifier v2 (97 QA blind, reviewer Minh)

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

### Calibration và routing dev_calibrate (1.303 QA/190 ảnh, cache_miss, 0 API)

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

### Fallback local dev_select (ADR-P5-004, 666 QA/100 ảnh, một QA/request)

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

### Verifier dev_select (P2 seed42/step191, 666 QA/100 ảnh, OCR v5 dev)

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

### Việc owner cần làm (blocker và điều kiện gỡ)

1. ~~Human error review (P5-003)~~ — xong 30/11, đã freeze verifier.
2. ~~Grant teacher-all OpenAI~~ — bỏ ngày 30/11 (key hết hạn, owner chọn miễn phí; ADR-P5-004).
3. ~~Duyệt routing~~ — xong 30/11, freeze ngưỡng 1.0 kèm hạn chế.
4. **Spot-check OOD (P5-005), blocker duy nhất còn lại của G5:** mở
   `artifacts/phase5/ood_spotcheck_v1/review.html` bằng trình duyệt, chấm 424 mẫu (tự đọc trước,
   rồi hiện tham chiếu), lưu `phase5-ood-spotcheck.json`. Sau đó curate → preregister → audit G5
   ([workflow](PHASE5_PC_WORKFLOW.md)). Không cần ảnh thật.
5. **Commit/push thủ công** các thay đổi local (không gồm `artifacts/`, `data/`, `.env`).

### Kiểm tra 30/11/2026 sau OOD reference (ADR-P5-006, Windows)

- pytest **608 passed/10 skipped** (1 cảnh báo Starlette/httpx); Ruff check/format pass 230 files;
  **100 schemas match**; repo policy PASS 413 files; doctor inference_ready=false/model_not_configured.
- `verify.integrity`: 257 source G4 (9 chỉ khác newline), preservation 1.523/1.523 pass.
- `data/raw/{cord_v2,sroie_mirror}`, ảnh OOD và artifacts đều git-ignored (dataset card đổi tên
  `DATASET_CARD.md` để không lọt quy tắc README). Không API, không model chạy trên OOD.
- Chưa chạy WSL CPU suite; chưa CI; không stage/commit/push.

### Kiểm tra 30/11/2026 sau routing freeze (ADR-P5-005, Windows)

- pytest **598 passed/10 skipped**, 1 cảnh báo Starlette/httpx; Ruff check/format pass 225 files;
  **96 schemas match**; repo policy PASS 401 files; doctor inference_ready=false/model_not_configured.
- `verify.integrity`: 257 source lịch sử G4 (9 chỉ khác newline), preservation 1.523/1.523 pass.
- `routing-select` replay grid khớp report trước khi ghi freeze. Không API, 0 ảnh gửi ngoài.
- Chưa chạy lại WSL CPU suite; chưa CI cho thay đổi mới; không stage/commit/push.

### Kiểm tra 30/11/2026 (ADR-P5-004, Windows)

- Sau freeze fallback: pytest **593 passed/10 skipped**, 1 cảnh báo Starlette/httpx; Ruff check/format
  pass 223 files; **96 schemas match**; repo policy 398 pass; doctor inference_ready=false/model_not_configured.
- `verify.integrity`: 257 source lịch sử G4 khớp (chỉ khác newline), preservation 1.523/1.523 pass.
- Chưa chạy lại WSL CPU suite; chưa có CI cho thay đổi mới; không stage/commit/push.

### Kiểm tra bàn giao 26/11/2026 (verifier v2)

- Windows pytest **575 passed/10 skipped**; WSL ML-repro CPU **585 passed**; 1 cảnh báo
  Starlette/httpx. Ruff check/format pass 218 files; **95 schemas match**; repo policy 391 pass.
- Integrity: 257 source lịch sử (9 chỉ khác newline), preservation 1.523/1.523 pass.
- GPU smoke `artifacts/phase5/inference_dev_select_v1`: 666/666 khớp, p50/p95 1,04/2,21 s.
- Doctor inference_ready=false/model_not_configured. Không gọi API, không tải model/dataset.
- Source/docs local chưa stage/commit/push; không có CI cho thay đổi mới.

G4 artifacts, Phase3 checkpoints, frozen split và PROJECT_OVERVIEW bất biến. Grant Phase2 không
mở sang Phase5. AI OOD seed không là human gold. Lịch sử trước: [STATUS_HISTORY](STATUS_HISTORY.md).
