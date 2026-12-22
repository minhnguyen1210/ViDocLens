# Đóng Phase 6: mở demo công khai và audit G6

Soạn ngày 06/12/2026; cập nhật 22/12/2026: owner chốt host web client trên **Cloudflare Pages nối GitHub**. Mọi phần
local và GPU của Phase 6 đã xong ([STATUS](../STATUS.md)). G6 còn thiếu ba việc: smoke qua URL Funnel và web client tĩnh
thật, backup release mới ra nơi lưu tách riêng, và audit G6. Runbook này chia việc theo người làm. **Owner** tự tạo tài
khoản, tự giữ mã truy cập, tự push và tự deploy web. **Assistant** chạy lệnh trên PC sau khi owner cho phép. Assistant
không tạo tài khoản, không gõ mật khẩu hay mã truy cập, và không publish thay owner.

Tổng thời gian khoảng 1,5–2 giờ: phần owner khoảng 30–45 phút, phần chạy trên PC khoảng 45–60 phút.

## Bước 0 — Commit và push phần đã làm (owner, 5 phút)

1. Kiểm `web/config.js` đã có `apiBase: "https://vidoclens.tailc14637.ts.net",` (tên Funnel của PC, không có `/` ở
   cuối; đây không phải bí mật). Đã đặt ngày 22/12/2026. Làm việc này **trước** khi commit: nếu sửa sau, cây sẽ bẩn và
   lệnh tạo release ở Bước 6 từ chối chạy.
2. Review diff, commit rồi push `main` theo [CONTRIBUTING](../../CONTRIBUTING.md); chờ GitHub CI xanh.
3. Cloudflare build từ GitHub, nên bản web chỉ có những gì đã push. Từ đây tới Bước 6 không sửa thêm file nào được
   Git theo dõi; nếu buộc phải sửa thì commit và push lại trước khi tạo release.

## Bước 1 — Chốt năm lựa chọn (owner, 10 phút)

| Lựa chọn | Khuyến nghị | Ghi chú |
|---|---|---|
| Nơi host web | **Đã chốt 22/12/2026:** Cloudflare Pages, nối GitHub | Request tới file tĩnh miễn phí, không giới hạn; gói Free có 500 build/tháng. Tự deploy khi push `main`; dùng được cả khi repo private |
| Mã truy cập | Chuỗi ngẫu nhiên ≥ 16 ký tự | Chỉ đưa cho người xem demo. Không gửi vào chat với assistant |
| Khung giờ bật PC | Ví dụ 19:00–22:00 các ngày bạn chọn | Trong khung giờ, không dùng GPU cho việc khác |
| Nơi lưu backup | USB hoặc ổ ngoài | Máy hiện chỉ có ổ C. Backup chỉ gồm metadata, vài MB, không có dữ liệu thô hay weights |
| License code | Bạn tự chọn | Repo GitHub đang public (kiểm 22/12/2026) và chưa có license, trong khi SOT §20.4 yêu cầu chọn trước khi public: chọn license hoặc chuyển repo về private. Khi chưa chọn, mặc định bạn giữ mọi quyền |

## Bước 2 — Tạo project Cloudflare Pages nối GitHub (owner, 10 phút)

Giao diện Cloudflare có thể đổi tên nút; các bước dưới theo tài liệu Cloudflare tra ngày 22/12/2026.

1. Đăng ký hoặc đăng nhập `dash.cloudflare.com`. Nếu bị đòi thẻ thì dừng và báo lại (ràng buộc ADR-P6-001: không thẻ).
2. Vào **Workers & Pages** → **Create application** → ở cuối trang chọn liên kết sang Pages (**Get started** hoặc
   **Continue to Pages**) → **Import an existing Git repository**. Không chọn kiểu tải lên trực tiếp (Direct Upload):
   project kiểu đó không chuyển sang nối GitHub được, phải tạo lại.
3. Chọn **GitHub**. Khi GitHub hỏi quyền, chỉ cấp cho repo `ViDocLens`, không cấp cho mọi repo. Chọn repo →
   **Begin setup**.
4. Điền cấu hình:

   | Mục | Giá trị |
   |---|---|
   | Project name | `vidoclens` (quyết định địa chỉ `https://vidoclens.pages.dev`) |
   | Production branch | `main` |
   | Framework preset | None |
   | Build command | `exit 0` (không có bước build) |
   | Build output directory | `web` |
   | Root directory | Để trống |
   | Environment variables | `SKIP_DEPENDENCY_INSTALL` = `1` (không cài gói Python của repo) |

   Không đặt mã truy cập hay hash của nó trong Cloudflare; web client không cần.

## Bước 3 — Deploy và kiểm trạng thái offline (owner, 5 phút)

1. Bấm **Save and Deploy**, chờ build xong. Ghi lại đúng địa chỉ `*.pages.dev` Cloudflare cấp (tên có thể khác nếu
   `vidoclens` đã có người dùng).
2. Mở địa chỉ đó: trang phải hiện "Model đang offline" và 18 thẻ kết quả lưu sẵn (PC chưa bật Funnel nên offline là
   đúng). Chỉ 11 file trong `web/` được đưa lên: HTML, CSS, JS, `gallery/gallery.json` và 6 ảnh hóa đơn tổng hợp;
   không có ảnh dataset, model hay mã truy cập.
3. Tắt bản preview: **Settings** → **Builds** → **Branch control** → **Preview branch** chọn **None**. Bản preview có
   địa chỉ riêng và công khai, không nằm trong CORS nên cũng không gọi được API.
4. Từ đây mỗi lần push `main`, Cloudflare tự deploy lại; không cần upload tay.

## Bước 4 — Đặt hash mã truy cập và CORS trong `.env` (owner, 5 phút)

1. Tính SHA-256 của mã truy cập. Lệnh dưới ẩn chữ khi gõ và chỉ in ra hash:

   ```powershell
   .venv\Scripts\python.exe -c "import hashlib,getpass;print(hashlib.sha256(getpass.getpass('Ma truy cap: ').encode()).hexdigest())"
   ```

2. Mở `.env` ở thư mục gốc repo (không commit file này) và thêm ba dòng, thay giá trị của bạn:

   ```text
   VIDOCLENS_ACCESS_CODE_SHA256=<64 ký tự hex vừa in ra>
   VIDOCLENS_CORS_ORIGINS=https://vidoclens.pages.dev
   VIDOCLENS_RATE_LIMIT_PER_MINUTE=12
   ```

   `VIDOCLENS_CORS_ORIGINS` phải trùng từng ký tự với địa chỉ production đã ghi ở Bước 3: có `https://`, không có `/` ở cuối.
3. Lưu mã truy cập ở nơi riêng của bạn, ví dụ trình quản lý mật khẩu. Repo chỉ giữ hash.

## Bước 5 — Báo assistant (owner, 1 phút)

Gửi trong chat: địa chỉ Pages, "đã cập nhật `.env`", đường dẫn nơi lưu backup (ví dụ `E:\vidoclens-backup`), và lời
cho phép bật Funnel cho buổi kiểm tra. **Không gửi mã truy cập.**

## Bước 6 — Release, backup và smoke trước khi mở (assistant, ~25 phút)

1. Tạo release trên cây sạch: `release release --output artifacts/phase6/releases/public_v1/release.json --image-id …`
   (không dùng `--allow-dirty`), rồi `release verify`.
2. Backup ra nơi owner chọn: `release backup --release … --output <thư mục>`, rồi `release restore-check --archive …
   --compare`.
3. Giữ một phiên WSL nền, `docker compose --env-file .env -f infra/docker/compose.gpu.yml up -d`, chờ `/health/ready`
   200 (khoảng 5 phút).
4. Smoke local qua `127.0.0.1:8080` không cần mã: thiếu mã → 401; `/docs`, `/metrics` → 404; body > 11 MB → 413; CORS
   từ origin Pages được cho phép, origin lạ bị từ chối.
5. Bật Funnel: `wsl -d Ubuntu-24.04 -u root -- tailscale funnel --bg 8080`; kiểm `tailscale funnel status`.
6. Lặp lại bước 4 qua `https://vidoclens.tailc14637.ts.net`, thêm `/health/ready` 200 kèm identity trùng release.

## Bước 7 — Kiểm trên trình duyệt thật (owner, 10 phút)

Mở địa chỉ Pages (nên thử thêm một điện thoại dùng 4G):

1. Trang chuyển sang trạng thái online.
2. Nhập sai mã truy cập, gửi một câu hỏi: phải báo "Mã truy cập không đúng".
3. Nhập đúng mã, upload một ảnh trong `web/gallery/images`, hỏi "Tổng số tiền khách phải thanh toán là bao nhiêu?":
   có câu trả lời hoặc lời từ chối kèm lý do; nếu trả lời, có khung bằng chứng vẽ trên ảnh.
4. Bấm "Trích xuất 4 trường": có kết quả cho 4 trường.
5. Báo assistant từng mục đạt hay không. Không gửi mã truy cập.

## Bước 8 — Đóng buổi kiểm tra và audit G6 (assistant, ~15 phút)

1. Tắt Funnel trước: `wsl -d Ubuntu-24.04 -u root -- tailscale funnel --https=443 off`; rồi `docker compose … down`.
2. Mở lại trang Pages: phải về "Model đang offline" và hiện kết quả lưu sẵn.
3. Đọc `/metrics` và log JSON của buổi kiểm tra (không có câu hỏi, ảnh hay mã truy cập).
4. Audit G6 theo SOT Phase 6 và [RELEASE_CHECKLIST](../RELEASE_CHECKLIST.md); ghi URL, release ID, ngày, kết quả smoke,
   known issues vào STATUS, CHANGELOG, SOT. Trạng thái đúng sau khi đạt: "public demo theo khung giờ, không 24/7".
5. Owner commit và push (Cloudflare deploy lại; nội dung `web/` không đổi).

## Vận hành demo theo khung giờ (sau khi G6 đạt)

**Mở** (giữ cửa sổ WSL thứ nhất mở suốt khung giờ, vì WSL tắt thì Docker dừng theo):

```powershell
wsl -d Ubuntu-24.04 -u vidoclens -- bash -lc "cd /mnt/c/Users/Admin/Desktop/ViDocLens && docker compose --env-file .env -f infra/docker/compose.gpu.yml up -d && sleep infinity"
```

Chờ khoảng 5 phút cho model nạp, rồi trong cửa sổ khác:

```powershell
wsl -d Ubuntu-24.04 -u root -- tailscale funnel --bg 8080
```

**Đóng:**

```powershell
wsl -d Ubuntu-24.04 -u root -- tailscale funnel --https=443 off
```

```powershell
wsl -d Ubuntu-24.04 -u vidoclens -- bash -lc "cd /mnt/c/Users/Admin/Desktop/ViDocLens && docker compose -f infra/docker/compose.gpu.yml down"
```

Sau đó đóng cửa sổ WSL thứ nhất.

**Đổi mã truy cập:** tính hash mới (Bước 4), sửa `.env`, rồi đóng và mở lại stack.

## Sự cố thường gặp

| Hiện tượng | Kiểm tra |
|---|---|
| Trang vẫn "offline" dù stack đã chạy | Cửa sổ WSL thứ nhất còn mở không; `tailscale funnel status`; bản deploy mới nhất trên Cloudflare có thành công và `config.js` của nó có đúng tên `*.ts.net` không |
| Trình duyệt báo lỗi CORS | `VIDOCLENS_CORS_ORIGINS` phải trùng địa chỉ production của Pages, không phải địa chỉ preview `<hash>.….pages.dev`; sửa xong thì đóng và mở lại stack |
| 401 dù đã nhập mã | Hash trong `.env` không khớp mã; tính lại hash |
| 429 "Máy chủ đang bận" hoặc "giới hạn số lượt hỏi" | Đúng thiết kế: hàng đợi 1 + 4 job, 12 lượt/phút cho mọi người dùng chung |
| Câu trả lời mất 20–35 giây | Đúng như load test khi có 2 người dùng cùng lúc; một người dùng khoảng 10–15 giây |
