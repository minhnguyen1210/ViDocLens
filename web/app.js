// ViDocLens static client (ADR-P6-001). Talks only to the configured API; holds no secret.
(function () {
  "use strict";

  const config = window.VIDOCLENS_CONFIG || {};
  const local = ["localhost", "127.0.0.1", "[::1]"].includes(location.hostname);
  const override = new URLSearchParams(location.search).get("api");
  const apiBase = ((local && override) || config.apiBase || "").replace(/\/+$/, "");
  const $ = (id) => document.getElementById(id);

  const REASONS = {
    supported: "Có bằng chứng OCR khớp trường được hỏi.",
    snapped_and_rechecked: "Đã khớp với chuỗi OCR gần nhất và kiểm tra lại.",
    local_supported: "Student trả lời và có bằng chứng.",
    teacher_verified: "Model dự phòng local trả lời và có bằng chứng OCR.",
    local_only: "Chế độ local: student không đủ bằng chứng nên từ chối; chọn cascade để thử model dự phòng.",
    teacher_verification_failed: "Không tìm được bằng chứng OCR đủ chắc cho câu trả lời, nên từ chối.",
    ocr_unavailable: "Không đọc được chữ trong ảnh (OCR lỗi hoặc rỗng), nên từ chối.",
    student_runtime_error: "Model gặp lỗi khi chạy, nên từ chối.",
    request_deadline_exceeded: "Quá thời gian xử lý cho phép, nên từ chối.",
    provider_circuit_open: "Model dự phòng tạm ngắt do lỗi liên tiếp, nên từ chối.",
    fallback_not_configured: "Model dự phòng chưa sẵn sàng, nên từ chối.",
  };
  const ERRORS = {
    access_denied: "Mã truy cập không đúng.",
    rate_limited: "Máy chủ đang giới hạn số lượt hỏi, thử lại sau ít phút.",
    overloaded: "Máy chủ đang bận, thử lại sau.",
    model_not_ready: "Model chưa nạp xong hoặc đang tắt.",
    image_too_large: "Ảnh vượt 10 MiB.",
    image_dimensions_too_large: "Ảnh vượt 20 triệu điểm ảnh.",
    unsupported_media_type: "Chỉ nhận JPEG, PNG hoặc WEBP.",
    image_type_mismatch: "Định dạng ảnh không khớp nội dung tệp.",
    invalid_image: "Không đọc được ảnh.",
    empty_question: "Hãy nhập câu hỏi.",
  };

  function text(tag, content, className) {
    const node = document.createElement(tag);
    node.textContent = content;
    if (className) node.className = className;
    return node;
  }

  function setStatus(kind, message) {
    $("status").className = "status " + kind;
    $("status-text").textContent = message;
  }

  async function checkReady() {
    try {
      const response = await fetch(apiBase + "/health/ready", { cache: "no-store" });
      const body = await response.json();
      if (response.ok) {
        const id = body.identity || {};
        setStatus("ready", id.fixture_only ? "Sẵn sàng (FIXTURE, không phải model thật)" : "Model đang online");
        $("identity").textContent =
          "Phiên bản: verifier " + String(id.verifier_profile_sha256 || "").slice(0, 8) +
          ", routing " + String(id.routing_policy_sha256 || "").slice(0, 8) + ".";
        $("gallery-section").hidden = true;
        return true;
      }
      setStatus("loading", body.reason === "model_loading" ? "Model đang nạp…" : "Model chưa sẵn sàng");
    } catch (error) {
      setStatus("offline", "Model đang offline");
    }
    showGallery();
    return false;
  }

  let galleryLoaded = false;
  async function showGallery() {
    $("gallery-section").hidden = false;
    if (galleryLoaded) return;
    galleryLoaded = true;
    const holder = $("gallery");
    try {
      const response = await fetch(config.galleryUrl || "gallery/gallery.json", { cache: "no-store" });
      const data = await response.json();
      if (!data.items || !data.items.length) {
        holder.replaceChildren(text("p", "Chưa có kết quả lưu sẵn.", "muted"));
        return;
      }
      holder.replaceChildren(
        ...data.items.map((item) => {
          const figure = document.createElement("figure");
          const image = document.createElement("img");
          image.src = item.image;
          image.alt = "Hóa đơn tổng hợp";
          image.loading = "lazy";
          const caption = document.createElement("figcaption");
          caption.append(
            text("strong", item.question),
            document.createElement("br"),
            text(
              "span",
              item.status === "answered"
                ? "Trả lời: " + item.answer
                : REASONS[item.reason] || "Từ chối: " + item.reason
            ),
            document.createElement("br"),
            text("span", "Chạy ngày " + item.run_date + ", release " + item.release, "muted"),
          );
          figure.append(image, caption);
          return figure;
        }),
      );
    } catch (error) {
      holder.replaceChildren(text("p", "Không tải được kết quả lưu sẵn.", "muted"));
    }
  }

  function drawBoxes(evidence) {
    const layer = $("boxes");
    layer.replaceChildren();
    for (const part of evidence || []) {
      for (const box of part.boxes || []) {
        const node = document.createElement("div");
        node.style.left = box.x0 * 100 + "%";
        node.style.top = box.y0 * 100 + "%";
        node.style.width = (box.x1 - box.x0) * 100 + "%";
        node.style.height = (box.y1 - box.y0) * 100 + "%";
        node.title = part.text;
        layer.append(node);
      }
    }
  }

  function showResult(body) {
    const holder = $("result");
    const items = [];
    if (body.status === "answered") {
      items.push(text("p", body.answer, "answer"));
      items.push(text("span", body.source === "student" ? "Nguồn: student" : "Nguồn: model dự phòng local", "badge"));
    } else {
      items.push(text("p", "Không trả lời", "answer"));
      items.push(text("span", "Từ chối vì thiếu bằng chứng", "badge warn"));
    }
    if (body.identity && body.identity.fixture_only) items.push(text("span", "FIXTURE", "badge warn"));
    items.push(text("p", REASONS[body.reason] || "Lý do: " + body.reason));
    const meta = document.createElement("dl");
    meta.className = "meta";
    const total = body.timings_ms && body.timings_ms.total;
    for (const [key, value] of [
      ["Chế độ", body.mode],
      ["Mã lý do", body.reason],
      ["Thời gian", total ? (total / 1000).toFixed(1) + " s" : "—"],
      ["Request", body.request_id],
    ]) {
      meta.append(text("dt", key), text("dd", value));
    }
    items.push(meta);
    holder.replaceChildren(...items);
    drawBoxes(body.status === "answered" ? body.evidence : []);
  }

  const FIELD_NAMES = {
    seller_name: "Tên đơn vị bán",
    seller_address: "Địa chỉ",
    timestamp: "Ngày",
    total_amount: "Tổng thanh toán",
  };

  function showExtraction(body) {
    const holder = $("result");
    const items = [text("span", "Trạng thái: " + body.status, "badge")];
    if (body.identity && body.identity.fixture_only) items.push(text("span", "FIXTURE", "badge warn"));
    const meta = document.createElement("dl");
    meta.className = "meta";
    const evidence = [];
    for (const [key, label] of Object.entries(FIELD_NAMES)) {
      const field = (body.fields || {})[key] || {};
      let value = "Không trả lời (" + (field.reason || "?") + ")";
      if (field.status === "answered") {
        value = field.raw + (field.normalized ? " → " + field.normalized : "");
        evidence.push(...(field.evidence || []));
      }
      meta.append(text("dt", label), text("dd", value));
    }
    const total = body.timings_ms && body.timings_ms.total;
    meta.append(text("dt", "Thời gian"), text("dd", total ? (total / 1000).toFixed(1) + " s" : "—"));
    items.push(meta);
    items.push(text("p", "Giá trị chuẩn hóa chỉ điền khi định dạng không mơ hồ; tiền tệ chỉ khi có ký hiệu.", "muted"));
    holder.replaceChildren(...items);
    drawBoxes(evidence);
  }

  async function send(path, form, render) {
    const code = $("code").value;
    try { sessionStorage.setItem("vidoclens-code", code); } catch (error) { /* ignore */ }
    const headers = code ? { "X-Access-Code": code } : {};
    $("submit").disabled = $("extract").disabled = true;
    $("result").replaceChildren(text("p", "Đang xử lý…", "muted"));
    try {
      const response = await fetch(apiBase + path, { method: "POST", body: form, headers });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) {
        const reason = body.detail && body.detail.code;
        showError(ERRORS[reason] || "Lỗi máy chủ (" + response.status + ").");
        $("result").replaceChildren(text("p", "Không có kết quả.", "muted"));
        if (response.status === 503) checkReady();
        return;
      }
      render(body);
    } catch (error) {
      showError("Không kết nối được máy chủ; model có thể đang offline.");
      $("result").replaceChildren(text("p", "Không có kết quả.", "muted"));
      checkReady();
    } finally {
      $("submit").disabled = $("extract").disabled = false;
    }
  }

  function showError(message) {
    const node = $("form-error");
    node.textContent = message;
    node.hidden = !message;
  }

  $("image").addEventListener("change", () => {
    const file = $("image").files[0];
    $("boxes").replaceChildren();
    if (!file) return;
    $("preview").src = URL.createObjectURL(file);
    $("viewer").hidden = false;
  });

  try {
    $("code").value = sessionStorage.getItem("vidoclens-code") || "";
  } catch (error) { /* storage unavailable */ }

  function baseForm() {
    showError("");
    const file = $("image").files[0];
    if (!file) return showError("Hãy chọn ảnh.");
    if (file.size > 10 * 1024 * 1024) return showError(ERRORS.image_too_large);
    const form = new FormData();
    form.append("image", file);
    form.append("mode", $("mode").value);
    return form;
  }

  $("ask").addEventListener("submit", (event) => {
    event.preventDefault();
    const form = baseForm();
    if (!form) return;
    const question = $("question").value.trim();
    if (!question) return showError(ERRORS.empty_question);
    form.append("question", question);
    send("/v1/vqa", form, showResult);
  });

  $("extract").addEventListener("click", () => {
    const form = baseForm();
    if (form) send("/v1/extract", form, showExtraction);
  });

  checkReady();
  setInterval(checkReady, (config.readyPollSeconds || 30) * 1000);
})();
