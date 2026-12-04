# Runbook triển khai

**Hiện trạng (02/12/2026, ADR-P6-002/005):** API đã nạp pipeline thật trên PC/WSL khi đặt `VIDOCLENS_SERVING_ROOT` và `VIDOCLENS_OCR_PYTHON` (lệnh chạy ở [STATUS](../STATUS.md)); smoke GPU/API đã đạt; web client `web/` đã kiểm local; Docker/toolkit/Tailscale đã cài trong WSL; image serving GPU và compose ở `infra/docker` (ADR-P6-005) đã build và kiểm trên CPU ngày 02/12/2026, chưa chạy GPU; chưa bật Funnel. Phase 5 đã khóa verifier/fallback/routing (G5, [kết quả](../PHASE5_RESULTS.md)) và Phase 6 nạp chúng mà không sửa các file thuộc implementation hash. Docker CPU scaffold chỉ chứng minh có thể khởi động web/API; `/health/live` thành công không chứng minh OCR/student hoạt động. `/health/ready` phải trả `503` khi chưa cấu hình và load model. Chưa có triển khai GPU production được xác nhận.

Đích Phase 6 (ADR-P6-001, SOT §20.5): PC chủ dự án (Windows 11 + WSL2 Ubuntu, RTX 3060 12GB) chạy Docker Compose GPU gồm `api` (một worker giữ student + fallback local; OCR CPU là worker con trong venv OCR riêng của cùng image, ADR-P6-005) và reverse proxy Caddy local; đưa ra ngoài bằng Tailscale Funnel (HTTPS `*.ts.net`) theo khung giờ owner chọn, không 24/7. Link cố định là web client tĩnh trên Cloudflare Pages hoặc GitHub Pages; Gradio chỉ là client local tùy chọn. Cấu hình và tiêu chí cuối theo [SOURCE_OF_TRUTH.md](../../SOURCE_OF_TRUTH.md). Lệnh ở mục "Stack GPU" dưới đây đã kiểm trên CPU; các bước cần GPU chỉ thành lệnh triển khai chính thức sau khi smoke GPU trên PC đạt.

## Chuẩn bị release

1. Chốt commit và môi trường có lock; build immutable container digest. Không dùng tag `latest` để nhận diện release.
2. Tạo release manifest có base model revision, adapter hash, tokenizer/processor revision, OCR weights/config, verifier/router config, schema/prompt versions và data provenance.
3. Lưu model card, metrics, smoke fixtures hợp lệ, known issues và checksum. Chỉ chọn release qua dev/acceptance gates đã đóng băng.
4. Chạy test/scan cần thiết; kiểm tra quyền phân phối artifact. Không đóng API key hoặc raw training data trong image.
5. Giữ bundle release trước và backup metadata/config theo retention. Thử restore và rollback trước khi nhận traffic thực.

## Chuẩn bị host đích

Kiểm tra GPU/driver/runtime/container compatibility bằng bài smoke thực; có checkpoint load được không đủ chứng minh batch thực vừa VRAM. Chốt image pixel budget, sequence length, queue capacity và request timeout bằng load test.

Chạy service bằng user không đặc quyền. Mount model read-only, cache/data vào volume riêng có quyền tối thiểu; tách secrets khỏi repo/image. Giữ API và demo ở loopback/private network; chỉ reverse proxy được tiếp xúc internet. Bật TLS, xác thực, giới hạn request/rate và upload limit theo hợp đồng. Không bật auto-reload hoặc nhiều web workers cùng load GPU model.

Demo dùng API server qua backend. ADR-P5-004 (30/11/2026): không có provider external; mode `cascade` dùng fallback local trên cùng GPU, request đòi external bị từ chối.

## Runtime trên PC (ADR-P6-003)

Trong WSL Ubuntu: Docker Engine theo hướng dẫn chính thức của Docker cho Ubuntu, NVIDIA Container Toolkit theo hướng dẫn của NVIDIA (không cài driver Linux; driver Windows giữ nguyên), rồi kiểm `docker run --rm --gpus all` với image CUDA. Script `infra/scripts/install_wsl_runtime.sh` làm các bước này. Từ Windows chạy không cần mật khẩu: `wsl -d Ubuntu-24.04 -u root -- env VIDOCLENS_USER=vidoclens bash infra/scripts/install_wsl_runtime.sh`. Đã cài ngày 01/12/2026: Docker 29.10.1, toolkit 1.20.2, Tailscale 1.104.7.

Tailscale: owner tự đăng nhập bằng tài khoản của mình. Chạy `wsl -d Ubuntu-24.04 -u root tailscale up`, mở link in ra trong trình duyệt, rồi bật HTTPS và Funnel trong admin console. Assistant không gõ mật khẩu và không đăng nhập thay owner. Trạng thái 01/12/2026: đã đăng nhập, máy online với tên `vidoclens.tailc14637.ts.net`; HTTPS Certificates đã bật; policy có `"nodeAttrs": [{"target": ["autogroup:member"], "attr": ["funnel"]}]`; chưa có cấu hình serve/Funnel nào được bật.

Tài khoản WSL `vidoclens` hiện bị khóa mật khẩu và không thuộc nhóm sudo, nên `sudo` luôn báo sai. Nếu owner muốn dùng sudo, chạy từ PowerShell `wsl -d Ubuntu-24.04 -u root passwd vidoclens` (tự gõ mật khẩu mới hai lần), rồi chạy `wsl -d Ubuntu-24.04 -u root usermod -aG sudo vidoclens`.

Mã truy cập: owner tự chọn chuỗi, chỉ đặt SHA-256 của nó vào `.env` (`VIDOCLENS_ACCESS_CODE_SHA256`, tính bằng `python -c "import hashlib,getpass;print(hashlib.sha256(getpass.getpass().encode()).hexdigest())"`), kèm `VIDOCLENS_CORS_ORIGINS` = origin của Pages và `VIDOCLENS_DISABLE_DOCS=1`. Web client: đặt `apiBase` trong `web/config.js` là URL `*.ts.net`.

## Stack GPU `infra/docker` (ADR-P6-005)

Trạng thái 02/12/2026: image đã build và kiểm trên CPU; **chưa chạy GPU** (chờ final suite trả GPU). Mọi lệnh
chạy trong WSL tại repo root, user `vidoclens` (Docker không cần sudo).

1. Build image (không dùng GPU): `docker build -f infra/docker/gpu.Dockerfile -t vidoclens-serving:local .`
2. Release manifest trên cây đã commit:
   `PYTHONPATH=src $PY -m vidoclens.serving.release release --output artifacts/phase6/releases/<tên>/release.json
   --image-id "$(docker image inspect vidoclens-serving:local --format '{{.Id}}')"`; kiểm lại bất cứ lúc nào bằng
   `... release verify --release <đường dẫn>`.
3. Chạy stack (chỉ khi không có job GPU khác):
   `docker compose --env-file .env -f infra/docker/compose.gpu.yml up -d`; chờ `docker compose ... ps` báo `api`
   healthy (readiness 200; ngoài container đã đo nạp 273 s, trong container chưa đo). `.env` chỉ được chứa hash mã
   truy cập, CORS origin và rate limit (SOT §21.2), không chứa bí mật.
4. Smoke qua proxy `http://127.0.0.1:8080`: `/health/ready` 200 kèm identity; `/v1/vqa` đúng mã → 200;
   sai mã → 401; `/docs` → 404; `/metrics` → 404 (chỉ nội bộ, ADR-P6-006); body > 11 MB → 413.
5. Tải 100 request (ảnh tổng hợp mới, không dùng ảnh dataset):
   `VIDOCLENS_ACCESS_CODE=… $PY -m vidoclens.serving.loadtest --base-url http://127.0.0.1:8080
   --images web/gallery/images --extract-every 10 --sample-gpu --output artifacts/phase6/load_v1/report.json`
   (chỉ 6 ảnh đã qua dedup; không dùng ảnh bị loại trong `artifacts/phase6/gallery_v1/images`).
   Thêm một lượt `--concurrency 8` để thấy 429 khi quá hàng chờ.
6. Bộ kết quả lưu sẵn: `VIDOCLENS_ACCESS_CODE=… $PY -m vidoclens.serving.gallery run --render artifacts/phase6/gallery_v1 --base-url
   http://127.0.0.1:8080 --release <release.json>`; ghi `web/gallery/gallery.json` và bản bằng chứng trong thư mục render.
7. Backup và diễn tập khôi phục: `... release backup --release <release.json> --output <thư mục ngoài ổ dữ liệu
   chính>`, rồi `... release restore-check --archive <file .tar.gz> --compare`.
8. Dừng: tắt Funnel trước, rồi `docker compose -f infra/docker/compose.gpu.yml down`.

Rollback: mỗi release gắn tag image `vidoclens-serving:<release_id>`. Code của release cũ lấy bằng
`git archive <commit> | tar -x -C <thư mục>` (không checkout cây chính), tạo sẵn hai thư mục rỗng `artifacts/`
và `data/` trong đó làm điểm mount; artifacts/data luôn mount chỉ đọc từ checkout chính (không nằm trong git, chỉ
ghi thêm). Trình tự: tắt Funnel → `down` → `VIDOCLENS_CODE_DIR=<thư mục> VIDOCLENS_IMAGE_TAG=<release_id cũ>
docker compose ... up -d` → readiness/smoke → `release verify` → mở lại Funnel. Bố cục mount này đã kiểm trên CPU
ngày 02/12/2026: identity serving từ bản export `1e39233` trùng cây hiện tại và venv WSL; diễn tập trọn với GPU
chưa làm.

## Mở và đóng demo công khai (ADR-P6-001)

Trước khi mở Funnel: không có job train/eval GPU đang chạy; compose đã lên, `/health/ready` trả 200 sau warmup; mã truy cập (chỉ hash trong `.env` local) và CORS origin của web client đã cấu hình; `/docs` không đi qua Funnel. Smoke qua đúng URL `*.ts.net` và web client tĩnh thật: request hợp lệ, sai mã truy cập, origin lạ, ảnh quá lớn, quá tải (429). Đóng demo: tắt Funnel trước, drain request, rồi dừng compose; kiểm tra web client chuyển sang trạng thái offline. Ghi khung giờ mở, release ID và kết quả smoke. Tài khoản Tailscale/Pages do owner tạo; owner tự push mã nguồn web client.

## Trình tự đưa bản mới vào sử dụng

1. Kiểm tra backup và release manifest; đảm bảo bundle có thể rollback. Với single GPU 12GB, đặt maintenance window, drain và dừng runtime cũ trước khi nạp candidate; không mặc định đủ VRAM cho hai model đồng thời.
2. Mount bundle candidate và khởi động trên cổng nội bộ. Readiness vẫn fail trong lúc weights/OCR đang load.
3. Warm-up bằng fixture được phép dùng; đo VRAM, latency, schema và readiness. Model load lỗi không được “healthy” bằng fallback giả.
4. Chạy smoke Track A, Track B, abstention, local-only, lỗi upload và external denied. Smoke cascade đo VRAM khi student và fallback cùng nạp (mục tiêu ≤11 GiB) hoặc latency khi nạp luân phiên.
5. Chạy tải giới hạn và kiểm tra 429/503 khi bận, timeout có hủy/giải phóng tài nguyên, và OOM không làm hệ thống lặp retry vô hạn.
6. Chuyển traffic bằng reverse proxy sau gate; quan sát error rate, queue, VRAM, latency và chi phí. Giữ release cũ đủ lâu theo rollback policy.

Lệnh chạy nền móng hiện có nằm trong README. Image/config GPU thực đã có ở `infra/docker` (ADR-P6-005) nhưng mới kiểm trên CPU; chỉ coi là lệnh triển khai GPU chính thức sau khi smoke trên host đích đạt; không thay Docker CPU bằng một nhãn “GPU” mà chưa kiểm chứng.

## Quan sát và lưu trữ

Log structured gồm request/run ID, release ID, mode, timing từng stage, reason codes và số đo usage. Không ghi ảnh/OCR đầy đủ, secrets hoặc nội dung chứng từ vào log vận hành mặc định. Phân biệt chất lượng offline với số đo online: lượng OCR-supported response không phải online accuracy.

Đã có trong API (ADR-P6-006, kiểm bằng unit test, chưa chạy trên GPU): mỗi request ngoài `/health/*` và `/metrics` ghi
một dòng JSON ra stderr (`docker compose ... logs api`) gồm thời điểm, route, mã HTTP, thời gian, request ID, mode, trạng
thái/nguồn/reason và thời gian từng bước; không có câu hỏi, câu trả lời, evidence, ảnh, địa chỉ client hay mã truy cập.
`GET /metrics` (định dạng text Prometheus) gồm ready, hàng chờ, số request theo route/mã, kết quả theo mode/trạng
thái/nguồn, số lần gọi fallback, thời gian từng bước và histogram độ trễ. Proxy không chuyển tiếp `/metrics`; đọc trong
container: `docker compose ... exec api /opt/venvs/ml/bin/python -c "import urllib.request as u;
print(u.urlopen('http://127.0.0.1:8000/metrics').read().decode())"` (khi bật mã truy cập, thêm header `X-Access-Code`).
Chưa có: release ID trong log, GPU memory, dung lượng đĩa, trạng thái circuit fallback; chưa đặt alert.

Theo dõi liveness/readiness, latency p50/p95, queue depth, error/abstention/fallback rates, fallback GPU-giây, GPU memory và OCR failure. Ngưỡng alert được chốt từ pilot; không hứa SLO khi chưa đo. Upload tạm phải hết hạn và được dọn, kể cả request lỗi.

## Rollback và hoàn thành

Khi schema/quality/runtime gate thất bại, ngừng nhận request mới, cho request đang chạy kết thúc hoặc timeout có kiểm soát, dừng candidate rồi nạp lại bundle cũ. Warm-up và kiểm tra readiness trước khi mở lại proxy. Release đầu chưa có bản cũ thì quay về maintenance state. Rollback nguyên bundle; không ghép adapter cũ với processor mới. Cache namespaced theo version, database migration phải tương thích rollback hoặc có kế hoạch restore đã thử.

Deployment chỉ hoàn tất khi có URL/môi trường truy cập thực, commit/digest/manifest, log smoke, kiểm tra quyền truy cập và bằng chứng rollback. Docker build thành công trên laptop chưa phải deployment hoàn tất. Với ADR-P6-001, trạng thái đúng là "public demo theo khung giờ, không 24/7".
