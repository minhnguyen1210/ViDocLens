# Nhật ký quyết định

Ngày khởi tạo: 02/11/2026. [SOURCE_OF_TRUTH.md](../SOURCE_OF_TRUTH.md) là quy định hiện hành; ADR ghi lý do và lịch sử. Khi có xung đột, sửa cả hai trong cùng thay đổi trước khi tiếp tục phần phụ thuộc.

| ID | Trạng thái | Quyết định | Lý do / hệ quả |
|---|---|---|---|
| ADR-001 | Chấp nhận | Một tài liệu chuẩn: `SOURCE_OF_TRUTH.md`; overview được bảo toàn làm lịch sử | Không duy trì hai bản thiết kế có thẩm quyền ngang nhau |
| ADR-002 | Chấp nhận; demo công khai thay bằng web client tĩnh (ADR-P6-001), Gradio còn là client local | Modular monolith Python; FastAPI phục vụ API, Gradio phục vụ demo | Phù hợp một người triển khai và một GPU; giữ module boundary để thay backend |
| ADR-003 | Chấp nhận | Tách pipeline offline khỏi request online | Huấn luyện, OCR corpus và sinh nhãn không chạy trong lifecycle request |
| ADR-004 | Chấp nhận | JSONL cho record trao đổi, Parquet cho phân tích lớn, SQLite cho ledger/cache metadata | Truy vết đủ dùng; chưa cần hệ thống phân tán hay vector database |
| ADR-005 | Chấp nhận | OCR support là bằng chứng phụ trợ, không phải chứng nhận đáp án đúng | Chuỗi có trên ảnh vẫn có thể thuộc sai trường; OCR cũng có lỗi |
| ADR-006 | Chấp nhận; mặc định đổi sang `cascade` local (ADR-P6-003), external vẫn tắt (ADR-P5-004) | Mặc định `local`, external off; yêu cầu cho phép gửi dữ liệu tường minh | Cascade không được tự gửi ảnh ra ngoài khi local yếu hoặc gặp lỗi |
| ADR-007 | Chấp nhận | Không huấn luyện từ output dịch vụ khi quyền sử dụng chưa rõ | Tách quyền inference và quyền dùng output cho student; ý kiến người hướng dẫn không thay thế điều khoản áp dụng |
| ADR-008 | Chấp nhận | Test/OOD chỉ dùng sau khi đóng băng cấu hình | Tránh lựa chọn prompt, threshold hoặc checkpoint từ kết quả test |
| ADR-009 | Chấp nhận | Release gồm base model + adapter + processor + verifier + schema + config tương thích | Rollback cả bundle, tránh ghép adapter với sai base revision |
| ADR-010 | Đã giải quyết: student Qwen3-VL-2B (G3, ADR-026), OCR PaddleOCR PP-OCRv5 CPU (ADR-018, Phase 5 freeze) | Chọn student/OCR chính | Tên candidate trong config không chứng minh tương thích, chất lượng hay vừa VRAM |
| ADR-011 | Đã chốt phạm vi Phase 2 — ADR-025 | Snapshot benchmark/fallback, price cards và cap 20 USD | Live dev evidence/role freeze ngày 03/11/2026; không mở quyền label export hoặc serving |
| ADR-012 | Chấp nhận — 02/11/2026 | Adapter ReceiptVQA giữ raw CSV, dùng qid có namespace dataset/version + image_id/question_id; chưa tự chuyển newline thành `¡sep¿` | Audit ZIP hash `226f7dcc6421115da254b2809dc9ebfd138be0c2f175a9c1c12f7a46ae6127ea`: question_id lặp giữa ảnh, cột index reset theo split, train có 879 answer chứa newline và 0 literal separator; SOT §11.1 đã bổ sung, scorer parity vẫn mở |
| ADR-013 | Chấp nhận — 02/11/2026 | Định vị đóng góp là thực nghiệm có kiểm soát; không nhận novelty riêng cho validated distillation/cascade | Matrix 12 công trình trong LITERATURE, đặc biệt DocVAL; SOT §4 cập nhật. Hidden gold vẫn không vào teacher/filter; không đổi RQ hoặc bắt buộc train CoT |
| ADR-014 | Chấp nhận — 02/11/2026; candidate đã qua pilot gate và sinh silver ở Phase 4 (ADR-P4-003) | Nhánh label teacher local Qwen3-VL-4B-Instruct khi quyền output API chưa rõ; load luân phiên với student | Model card/API khai báo Apache-2.0; access register ghi observed revision và gate. SOT §10.4 cập nhật. Chưa tải weights, chưa cấp quyền ảnh, chưa bật API; nếu pilot fail giữ gold-only và RQ2 chưa hoàn tất |
| ADR-015 | Chấp nhận — 02/11/2026 | Loader annotations dùng question contract không trường gold, manifest theo receipt/group gắn archive hash; gold training và gold evaluator tách API | SOT §7.4; source labels không bị serialize sang teacher/silver. Manifest phủ toàn selected split; test chưa mở trước frozen runner. Chưa tạo split thực hoặc coi receipt-only grouping là image dedup |
| ADR-016 | Chấp nhận — 02/11/2026 | Triển khai `strict_nfc_v1` với multiset F1, ANLS ngưỡng strict 0,5, max full references; missing/abstain/error giữ denominator | SOT §14.1; scorer nguồn tại commit cố định có set F1/mean references nên khác protocol. Official parity vẫn mở; giữ metric dự án và metric nguồn tách tên, không đổi primary EM |
| ADR-017 | Chấp nhận cho pilot kỹ thuật — 02/11/2026 | Dùng rotated_images.zip chính thức, mapping aliases đuôi file tường minh; chọn train pilot theo exact-byte groups tránh dev/test | Chủ dự án cho phép tải/cài. Hash/source và 7 aliases đã lưu; 15 nhóm trùng xuyên split cần quarantine 19 ảnh train theo SOT §7.3. Chưa nhận official preprocessing parity hoặc coi byte dedup thay near-dedup; SOT §7.2 cập nhật |
| ADR-018 | Chấp nhận profile feasibility — 02/11/2026 | Khóa stack inference Linux Python 3.11.14: Torch 2.8.0+cu126/vision 0.23.0+cu126, Transformers 4.57.1, PEFT 0.17.1, Accelerate 1.10.1, bitsandbytes 0.48.1; OCR CPU riêng Paddle/PaddleOCR/PaddleX 3.2.0 | Student NF4/BF16 và OCR v5 Việt chạy 20 ảnh train; hai venv mới từ hash locks khớp packages và 20/20 outputs. SOT §6/§22 và runbook cập nhật. G0 đạt; 7 student outputs chạm cap, OCR có lỗi dấu/tách dòng. Chưa chốt chất lượng OCR/student (ADR-010), chưa QLoRA train hoặc deploy; API readiness vẫn false |
| ADR-019 | Chấp nhận bước đầu Phase 1 — 02/11/2026 | Ingestion versioned raw/EXIF-RGB pixel hashes; nối exact byte/pixel graph, pHash full/crop chỉ đưa vào review; split đầu ra là `SplitDraft` không cấp quyền train | Không được freeze khi near-dedup chưa review. Quarantine xuyên official split, pilot groups không vào audit; nested gold IDs chỉ là dự kiến. Không materialize/re-encode toàn corpus hoặc giả có derivative file. SOT §7.3/§7.4 cập nhật; pHash không chứng minh hết leakage hoặc thay matching OCR/feature đầy đủ |

## ADR-020 — Containment bảo thủ và evaluator Phase 1

Chấp nhận triển khai ngày 02/11/2026 theo yêu cầu hoàn thiện Phase 1. Nối candidate chưa chắc vào leakage component, không nhận là duplicate đã chứng minh; exact graph và pending queue bất biến. Quarantine component xuyên official splits trước train. Đổi lại có thể mất nhiều dữ liệu do cùng template; báo riêng counts và giữ version split. Bổ sung feature rotation/crop với thresholds định trước trong SOT §7.4. Không dùng test QA để chọn thresholds. `conservative_candidate_graph` là grouping status mới; final plan không giả review con người. OCR dùng G10 train_fit sau freeze, không audit/calibration/test. User yêu cầu assistant tự review; các annotations này ghi AI-reviewed, không đóng yêu cầu human gold/OOD bằng nhãn AI. Scorer tương thích có tên commit + anls 0.0.2, giữ strict riêng và không tuyên bố tái lập dependency không pin của bài gốc.

## ADR-021 — Hoàn tất Phase 1 bằng AI, không nhận là human gold

Chấp nhận ngày 02/11/2026 theo chỉ dẫn tường minh mới: “sử dụng AI để hoàn thành toàn bộ phase 1”. Thay blocker human tại Phase 1 bằng AI review/reference có provenance và model local reference-free kiểm thêm; human flags giữ false. SOT §7.5 đặt tối thiểu 3 ảnh/30 dòng OCR review, 3 ảnh OOD có quyền/18 QA và 20% second AI review trước đóng gate. OOD seed phải ngoài ReceiptVQA, dedup với toàn corpus, giữ riêng khỏi train/tuning, có raw answers/bbox/answerability. Không biến sample/synthetic receipt thành giao dịch thật, không đánh giá/tune model trên OOD. Nguồn Wikimedia Commons có điều kiện giấy phép lưu theo từng file; tổng tải nhỏ, không API trả phí/weights mới. Human gold/full OOD validation ở phase sau không được tự nhận đã hoàn thành. Quyết định này thay riêng yêu cầu chờ human để đóng Phase 1 trong ADR-020, không thay mọi ràng buộc nghiên cứu/release của SOT.

**Bằng chứng thực thi ADR-021:** [G1 report](../artifacts/phase1/g1_ai_gate_v2.json) đạt; [Commons seed](data/COMMONS_OOD_SEED_V1.md) có 3 ảnh/24 QA và zero overlap candidates theo protocol; 38 dòng OCR và 24 QA có local second pass + 62 adjudications. Linux 205 tests/Windows 198 + 7 skips, 27 schemas. SOT v1.7 công nhận hoàn tất G1 theo phạm vi AI, giữ human/final OOD flags false và mọi artifact lịch sử bất biến.

## ADR-022 — Quản lý trạng thái và GitHub thủ công

Chấp nhận ngày 02/11/2026 theo yêu cầu nâng cấp repo và chỉ dẫn chủ dự án tự push. Giữ STATUS ngắn, có bảng 8 phase, queue task, blocker/owner/điều kiện gỡ, validation và bàn giao; lưu lịch sử cũ riêng, không đổi scientific evidence. CONTRIBUTING quy định task lifecycle, branch `codex/`, Conventional Commits, staged review và push thủ công; CHANGELOG theo phiên bản, Issue/PR templates phục vụ review. Local done/commit/push/CI/release là các trạng thái khác nhau. Bổ sung schema `--check` không ghi file và file policy names/sizes + YAML validation; chúng không là secret scan hoặc bằng chứng model/deploy. CI read-only không publish. SOT v1.8 §19.3 cập nhật cùng quyết định. Không đổi phase gates, môi trường ML, driver hoặc quyền dataset/teacher.

Bằng chứng ADR-022: Linux **223 passed**, Windows **216 passed/7 skipped**, Ruff lint/format đạt, 27 schemas match; 32 Markdown được kiểm UTF-8/liên kết local. File policy/YAML check đạt; index chưa có staged file nên chưa chứng nhận commit sẵn sàng. GitHub CI chưa xác minh chạy. Không có stage/commit/push hoặc thay remote trong lượt nâng cấp.

## ADR-023 — Teacher có gate quyền, cache và ledger trước API pilot (02/11/2026)

- **Trạng thái:** chấp nhận triển khai local theo yêu cầu Phase 2; model/permission/role vẫn là candidate hoặc pending tại thời điểm này (chốt ở ADR-025; thay bằng local ở ADR-P5-004).
- **Vấn đề:** không để retry/concurrency/cache gây vượt budget, không đưa gold vào request hoặc dùng evaluation output để huấn luyện.
- **Quyết định:** Pydantic contracts, Responses REST qua httpx optional, SQLite transactions lưu identity/raw/parsed/checksum và từng attempt; cap integer micro-USD, unknown charge giữ reservation. Reserve full documented model input limit ở tier đắt nhất + max output. Không lấy token estimate chưa kiểm chứng làm safety bound. Retry bounded, Retry-After dài thì dừng; crash không auto-release. Batch reserve toàn shard trước upload, custom_id theo request hash, đối soát output/error terminal trước retry phần chưa chạy.
- **Dữ liệu/thí nghiệm:** 50 G10 train integration đã exposed ở Phase 1; 100 component dev_select seed42, question-only. Cùng tập cho A1/A2/A3 mạnh và A5 model rẻ với prompt A3, không mở test/OOD. Prompt v2 giữ newline/raw text; không ép literal separator từ paper vào archive CSV.
- **Candidate:** GPT-5.4-2026-03-05 và GPT-5.4-mini-2026-03-17, reasoning none, high detail, output cap4096. GPT-4.1 đã marked deprecated trong tài liệu hiện tại nên không chọn cho pilot mới. Chưa chứng nhận account access, chất lượng hoặc vai trò thắng cuộc; local4B ADR-014 vẫn pending cho training labels.
- **Nguồn:** [Responses structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs), [Batch](https://developers.openai.com/api/docs/guides/batch), [GPT-5.4](https://developers.openai.com/api/docs/models/gpt-5.4), [mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini), [data controls](https://developers.openai.com/api/docs/guides/your-data), kiểm 02/11/2026; price cards có SHA256 snapshot tài liệu local.
- **Tác động:** reservations lớn hơn chi phí kỳ vọng; sync tuần tự settle theo usage thật. Template Git vẫn deny/cap0. Trong lượt này chủ dự án đã duyệt cap20 USD và xác nhận quyền dữ liệu/terms/retention cho benchmark đúng150 ảnh/511 request keys, lưu grant local riêng; training/batch permissions vẫn false. Đây là xác nhận của chủ dự án, không là assistant kiểm hợp đồng tài khoản. Lần thử đầu chưa có key nên0 API calls/0 spend. Unit fixtures là synthetic, không là inference evidence; G2 cần pilot/baseline/role freeze thật.
- **Thay đổi:** SOT §10, contracts/schemas, configs/prompts, teacher/evaluator/CLI, protocol/status. Không thay ADR-014/021/022 hoặc scientific gates.
- **Xem xét lại:** model/snapshot/giá/terms đổi, cần provider khác, workload vượt model limit hoặc role chưa đạt chất lượng.

## ADR-024 — Credential file và quy tắc chọn role Phase2 (02/11/2026)

- **Trạng thái:** chấp nhận thực thi theo yêu cầu tiếp tục Phase2; cap20 và scope511 keys giữ nguyên.
- **Credential:** chủ dự án tạo `.env` và yêu cầu dùng key trong đó. CLI thêm `--env-file .env`, runtime chỉ đọc OPENAI_API_KEY sau permission gates; không eval/interpolate, không đưa giá trị vào log/artifacts hoặc đổi biến môi trường khác. Environment vẫn là default nếu không chỉ định file; external serving flag không tự thay bằng quyền teacher. [.env.example](../.env.example) cập nhật hướng dẫn, không sửa `.env` của chủ dự án.
- **Selection freeze trước dev predictions/metrics:** [selection_v1.json](../configs/teacher/selection_v1.json) dùng strict_nfc_em, hòa thì ANLS, rồi actual cost/QA, rồi ID. Benchmark so A1/A2/A3/A5. Fallback chọn A5 chỉ nếu không giảm quá2pp EM so best image-capable strong A2/A3 và rẻ hơn; ngược lại dùng strong đó. Đây là operating candidate tạm, không chứng nhận cascade/gần-teacher trên test.
- **Thống kê:** bootstrap2000 lần seed42 theo frozen component; paired A3−A2 và A5−A3; giữ error/null trong denominator, báo hai metric protocols riêng. Label role chuyển nhánh local4B có điều kiện theo ADR-014, API training export vẫnfalse; phải pilot license/VRAM/quality trướcPhase4.
- **Vận hành:** các experiment độc lập có thể chạy đồng thời tối đa2 process, mỗi process1 request; cùng transactional ledger/cap20. Run timestamps và báo cáo ghi overlap; không coi thời gian này là deployment latency. Không mở rộng ảnh/model/prompt, không resubmit cache success.
- **Không đổi scientific gates:** G2 vẫn yêu cầu pilot/baselines/cost/replay/role evidence thật. Không chọn trên test/OOD/dev_calibrate.

## ADR-025 — Đóng G2 và freeze teacher từ dev thực tế (03/11/2026)

- **Trạng thái:** chấp nhận; G2 đạt theo SOT v1.10, không sửa gate. [Báo cáo](PHASE2_RESULTS.md), [report local](../artifacts/phase2/final_v1/report.json), [role freeze](../artifacts/phase2/final_v1/role_freeze.json).
- **Bằng chứng:** pilot 50 ảnh/344 QA/59 groups; A1/A2/A3/A5 cùng 100 dev components/666 QA/113 groups mỗi arm. Tổng 511 live attempts, không retry; replay 511 cache hits không thêm calls/spend. Chi phí usage × price cards là 6,080008 USD trong cap 20 USD; reserved/uncertain đều 0, chưa đối soát hóa đơn account.
- **Quyết định:** theo policy ADR-024 khóa trước dev output, benchmark và fallback đều là A3: `gpt-5.4-2026-03-05`, image+OCR, `teacher_vqa_v2`, high detail, reasoning none, output cap 4096, store false. Strict EM 76,28%; A2 73,72%; A5 70,27%. A3−A2 = +2,55pp, paired component-bootstrap 95% CI [+0,43; +4,75]pp. Chỉ diễn giải trên dev subset; không suy final-test superiority.
- **Lựa chọn chi phí:** A5 tốn 0,520879 USD so A3 1,750404 USD trên cùng 666 QA, nhưng giảm 6,01pp EM, vượt ngưỡng 2pp. Do đó chưa chọn cheap làm fallback. Một A5 schema error giữ đủ 6 QA vào error denominator; raw/usage được giữ và không gọi lại để cải thiện metric.
- **Label/serving:** chọn chiến lược local open-weight theo ADR-014; 4B còn gate license/VRAM/quality trước Phase 4. `training_export_allowed=false`, fallback serving disabled, không có quyền Batch upload hoặc external cho dữ liệu mới. Kết quả Phase 2 không chứng nhận cascade/training/deployment.
- **Thay đổi:** cấu hình role, SOT §10/22, STATUS/results/workflow/access register/budget/CHANGELOG khớp report SHA `7c0462bce5ffc7b888b4293376b06573c1e1926f72f080438217ef2116347e21`. Snapshot plan/prompt/policy và artifacts cũ giữ nguyên; không mở test/OOD/dev_calibrate/audit để chọn teacher.
- **Tiếp theo:** Phase 3 student training smoke/save/reload/resume và gold-only baselines. Model/giá/prompt/dữ liệu thay đổi phải lập campaign/ADR mới theo ảnh hưởng, không sửa lịch sử hoặc tự tái dùng grant.

## ADR-026 — Protocol student gold-only Phase 3 (03/11/2026)

- **Trạng thái:** chấp nhận protocol trước dev predictions; G3 đạt sau đó ngày 03/11/2026. Chủ dự án yêu cầu hoàn thành Phase 3; không cấp thêm paid API hoặc quyền publish.
- **Dữ liệu:** toàn G10 containment v1, 454 ảnh/405 nhóm/3.053 QA; dev cùng 100 nhóm/666 QA Phase 2. Train loader chỉ nhận gold G10; inference dev không nhận gold. Không dùng API output, test/OOD/audit/dev_calibrate.
- **Budget:** một epoch hoàn chỉnh, 191 updates × ba seed 17/42/2026; microbatch1, accumulation16 (cuối13), LR1e-4, AdamW weight_decay0.01, cosine/warmup ceil(3%), clip1.0, rank8/alpha16/dropout0.05. Khóa trước khi biết L1/L2 quality; không giảm còn vài bước rồi gọi là baseline. k5/k25/k100 và model phụ là extensions theo SOT.
- **Input:** Qwen3-VL-2B revision đã tải, NF4 double quant, BF16 autocast, SDPA, pixel cap262144/context2048/output128. Prompt concise v1 cố định, giữ raw answers/digits; mỗi QA một example. Processor không truncate; tokenization/prefix mismatch phải fail.
- **Loss:** chỉ assistant answer + EOS; dùng supported `logits_to_keep` ở source Transformers4.57.1 để tính CE tại đúng causal positions, test loss/gradient so full masked CE. Không đổi training objective để giảm memory. Vision/base frozen; LoRA language attention names phải enumerate từ model thật.
- **Selection:** checkpoint giữa/cuối epoch trên dev subset; EM → Numeric EM (gold có digit, không alpha) → p50 latency → step sớm. Freeze numeric membership trước inference. Báo mean/sample-std cả ba seed, group bootstrap riêng; không cherry-pick seed hoặc tune test.
- **Smoke/resume:** 52 updates/64 train QA gồm longest answers; độc lập với L2. Checkpoint50→resume52, optimizer/scheduler/Python/NumPy/CPU/CUDA RNG đầy đủ. Tensor tolerance rtol1e-4/atol1e-5; greedy output token IDs phải trùng; nếu không đạt ghi fail và sửa nguyên nhân.
- **Amendment trước dev predictions:** smoke v2 trên protocol v1 hoàn tất 52 updates nhưng resume khác greedy IDs; adapter max abs diff `8.498318493366241e-09`, nằm trong tolerance. Reload từng adapter khớp chính probe của nó; sai khác số học backward là giả thuyết cần kiểm, chưa khẳng định nguyên nhân. Protocol `phase3_gold_v2` buộc SDPA math, deterministic algorithms, CUBLAS `:4096:8`, TF32 off; giữ toàn bộ dữ liệu/prompt/budget/tiêu chí. Smoke v3 và resume mới phải đạt trước campaign. Lỗi progress writer của smoke v1 cũng được lưu riêng; không ghi đè lịch sử.
- **Vận hành:** Phase 3 dùng các module Python trong runbook, nhận frozen plan và output directory mới; config được bind bằng hash. Nhóm CLI `vidoclens student` vẫn là spec. `save_checkpoint` xuất adapter/processor/state local, chưa tạo release bundle hoặc serving backend.
- **Nguồn:** [PEFT quantization v0.17](https://huggingface.co/docs/peft/v0.17.0/en/developer_guides/quantization), [PyTorch2.8 checkpoint](https://docs.pytorch.org/docs/2.8/checkpoint.html); đối chiếu trực tiếp source Transformers4.57.1/PEFT0.17.1 đã cài. Không nâng dependency/driver. [Workflow](PHASE3_WORKFLOW.md).

## ADR-027 — Tiếp tục evaluation sau pause, giữ nguyên provenance (03/11/2026)

- **Trạng thái:** chấp nhận; chủ dự án yêu cầu đọc handoff và tiếp tục Phase 3. Không cấp quyền push hoặc mở thêm phạm vi API/data.
- **Bối cảnh:** cả ba seed train đủ191 updates; L1 và dev seed17/42 hoàn tất. Chủ dự án yêu cầu pause khi seed2026/step96 có238/666 predictions, chưa chạy step191. Parent campaign giữ SIGINT exit-2/fail-fast RuntimeError; không phải lỗi training.
- **Quyết định:** giữ nguyên parent/partial artifacts; chạy lại toàn bộ666 QA cho step96 và chạy step191 vào `continuation_v1`. Không train lại, không nối phần238 vào run mới, không thay completed runs hoặc lựa theo kết quả.
- **Contract và audit:** `Phase3Continuation` trong `contracts/phase3.py`, JSON schema được sinh; manifest bind parent/pause/execution/runs bằng checksum. Resolver chỉ chấp nhận evaluation continuation khi toàn bộ training đã hoàn tất, run mới đủ và mọi command thành công. Final audit kiểm source snapshots/profile/config/seed/checkpoints, chấm lại raw predictions, tổng hợp đủ ba seed. Parent `complete=false` giữ nguyên; report G3 thể hiện rõ continuation hash và nguồn từng run.
- **Tác động:** chỉ orchestration/audit, không sửa code training/inference, data split, prompt, model, hyperparameters, budget hoặc checkpoint rule đã freeze. Vẫn cùng dev_select, không mở test/OOD/audit/dev_calibrate. Không có API spend, downloads, thay hệ thống, commit/push.
- **SOT:** §12.4, v1.12. Bằng chứng: `pause_event_v1.json`, `campaign_v1/campaign.json`, continuation execution/manifest và G3 report khi hoàn tất; hiện trạng xem STATUS. Kiểm thử negative cases bảo vệ partial/checksum/population/source drift.

- **Kết quả thực thi ADR-027:** continuation hoàn tất hai lượt666 QA, manifest adopt10 completed runs và giữ1 partial. G3 report9/9 pass; cả ba seed chọnstep191, mean EM46,00%, SD0,483 điểm %, paired mean−L1 +11,612pp [8,736;14,467]pp. Parent campaign vẫn failed do pause; source train/infer không đổi. [Kết quả](PHASE3_RESULTS.md).

## ADR-P4-001 — Chuẩn bị Phase 4 CPU song song với Phase 3 trên PC (03/11/2026)

- **Trạng thái:** chấp nhận theo yêu cầu chủ dự án. Nhánh tên tường minh `phase4-offline`, base `d13360e`; ID ADR riêng để tránh trùng số với thay đổi chưa thấy trên PC.
- **Bối cảnh:** Phase 3 đang dở trên PC và chưa push; laptop chỉ có mốc Phase 2. Không suy đoán trainer/collator/checkpoint interface hoặc đánh dấu G3 đạt.
- **Quyết định:** thêm silver contracts, frozen question-only pool builder, local-result import format, F0/F1 và immutable replay bundle; privileged audit evaluator; nine matched experiment selections. CLI riêng dưới `vidoclens.filtering`, không sửa student/core CLI/ML locks. SOT v1.11 §11.4 ghi protocol và các defaults còn uncalibrated.
- **Boundary:** local open-weight result exchange không là model runner. API evaluation caches/export grants giữ nguyên. G10 gold chỉ qua loader riêng của Phase 3; filter không nhận gold. Audit holdout chỉ sau dev freeze; test/OOD/calibration không mở. Fixture provenance truyền qua freeze và selections, không tự trở thành run thật.
- **Protocol:** NFC/whitespace evidence normalization, raw target bất biến, numeric/hybrid exact, bounded contiguous spans, text minimum-length/margin, multipart literal chỉ khi khai báo. `semantic_check=unknown` do semantic checker chưa có. Không nhận OCR agreement là semantic correctness.
- **So sánh:** P1-size deterministic hash-rank trong strata question heuristic/answer type để match F1; cùng G10/seeds/profile/update budget, ratio 1:1 và equal weights. Phase 3 consumer phải xác minh profile/G3, thực hiện sampler/resume và ghi exposure; opaque profile hash không là training certification.
- **Đánh đổi:** giảm conflict và có tests CPU trước khi dùng GPU; vẫn cần review interface/diff PC và real-data calibration. Exact matching bảo thủ có thể giảm recall; chưa chọn threshold từ dữ liệu thật. Contracts/additional schemas có thể cần adapter sau merge nhưng không sửa lịch sử runs.
- **Gates giữ nguyên:** local teacher pilot/quyền, G3, silver thật, holdout audit/human error review và core training ba seed trước G4. Không API call, không tải weights/dataset, không public hosting. Chủ dự án tự commit/push; không thêm author/co-author.
- **Bàn giao:** [workflow](PHASE4_OFFLINE_WORKFLOW.md), [PC integration](PHASE4_OFFLINE_HANDOFF.md), [STATUS](STATUS.md). Kết quả tests không là metric nghiên cứu.

## ADR-P4-002 — Hoàn thiện tooling Phase 4 khả thi trên laptop (03/11/2026)

- **Trạng thái:** chấp nhận theo yêu cầu tiếp tục triển khai của chủ dự án; bổ sung ADR-P4-001, SOT v1.12 §11.5. Base bổ sung là commit owner đã push `3ae2c4f` trên `phase4-offline`.
- **Khoảng thiếu:** package đầu chỉ nhận local labels, chạy từng filter config, liệt kê review qids và xuất selections. Các phần điều phối/review/comparison vẫn làm được bằng CPU dù chưa có PC trainer/weights.
- **Quyết định:** thêm local teacher plan/parser/SQLite resume và lazy Qwen adapter; dev threshold grid + selection record; blind human audit packet/import; trainer-independent results + fairness/3-seed/paired-bootstrap reports. Tách module mới và CLI riêng, không đổi student, Phase 2 providers, locks, data/splits hoặc root CLI.
- **Local generation:** candidate image-only, prompt không gold, request split deterministic; snapshot/config/plan hashes và actual image hashes. Data/model/generation grant theo plan, pilot dev-only, silver cần quality pilot; audit_holdout sau freeze. Model chỉ đọc local snapshot, không tải; GPU adapter dùng pattern của Phase 0 và [Qwen docs](https://huggingface.co/docs/transformers/model_doc/qwen3_vl) kiểm ngày 03/11/2026, nhưng **chưa smoke host thật**. Không suy license, nguồn revision hoặc quality từ manifest tự khai báo.
- **Cache/artifacts:** SQLite transaction lưu raw cả lỗi/retries; bound inputs/environment, checksum/reparse, không replay lỗi thành answered. Complete runs immutable, kể cả failures; crash có thể recompute một request chưa commit, không hứa exactly-once. Single-writer lock cần owner kiểm process trước khi gỡ lock stale. Atomic exclusive file publish trên NTFS/ext4, không overwrite evidence.
- **Evaluation:** grid giữ mọi candidate; owner chọn bằng tradeoff và rationale, không tự tối ưu retention. Reviewer không thấy gold/outcome trong packet; sampling key giữ riêng. Strict judgments + image attestation, không nâng AI/fixtures thành human evidence hoặc tự sửa gold. Comparison chỉ dev_select, 12 run/9 selections, actual exposure logs kể cả zero; CI theo component, seed variance tách riêng. Manifest checks không chứng minh GPU training đúng.
- **Bằng chứng:** CPU fixtures và CLI integration ghi tại STATUS; không gọi model/API, không có nhãn/quality metrics thật hoặc G4 mới. F2/F3/correction là extension, semantic gate không bị thêm vào F1.
- **Bàn giao:** [công cụ mới](PHASE4_LOCAL_TOOLS.md), [hợp nhất PC](PHASE4_OFFLINE_HANDOFF.md). Owner tự commit/push; CI cũ không chứng nhận bổ sung chưa commit.

## ADR-P4-003 — Tích hợp trên main G3 và protocol chạy thật (03/11/2026)

- **Trạng thái:** triển khai xong local; G4 pass 10/10 ngày 05/11/2026. [Báo cáo](PHASE4_RESULTS.md) và checksum evidence nằm trong G4 report. Tại thời điểm này chưa stage/commit/push; sau đó owner push `f91c2df`. Serving nạp ở ADR-P6-002.
- **Bảo toàn:** main `0060c32`, nhánh nguồn `2fa55cd`; nhập bằng working-tree patch, không stage/commit/push. Snapshot checksum1.523files/1.222.982.190bytes gồm artifacts Phase3, frozen split và PROJECT_OVERVIEW tại `artifacts/phase4/integration_baseline_v1/preservation.json`. Runtime/trainer cũ giữ nguyên để G3 source replay vẫn hợp lệ.
- **Quyết định:** SOT §11.6 khóa cohort666QA, pilot capability/quality gate, grid selection trước output và191update matched silver sampler. Module distillation tái dùng core Phase3, kiểm actual artifacts/exposures và đóng gate bằng evidence.
- **Đánh đổi:** L2 cuối epoch13QA; silver arms cần16 để literal1:1. Chênh3exposures, không đổi updates/hyperparameters; primary P2/P1-size khớp ngân sách updates/exposures và gold order; FLOPs/wall time thực tế có thể khác theo ảnh/target, L2 là secondary có hạn chế được công bố. Selected-checkpoint exposures không được khai là toàn191updates nếu chọn96.
- **Boundary:** không API labels, không test/OOD/calibration, không giả human attestation. Download chỉ public pinned4B cần cho phase đã được giao; không đổi CUDA/MLlocks. Full silver4073images/27774QA, audit504images/3454QA; reuse cache OCR cùng identity khi có.
- **Bằng chứng:** STATUS sẽ cập nhật khi thực thi; fixtures không thay pilot/training/human audit. Source/weights/config revisions đóng băng từng run; mọi thay đổi sau quan sát là amendment có lịch sử.

#### Các điều chỉnh thực thi ADR-P4-003

- **Transport, trước pilot:** `request_local_v1` ánh xạ `q0`…`q7` tới canonical qids theo thứ tự request đã hash. Parser chỉ nhận đúng alias, không trùng; labels lưu canonical qids và raw response hash. Runtime dùng 4 CPU threads, một attempt mỗi request; giữ nguyên mọi failure.
- **Greedy runtime:** pilot_v1 bị ngắt khi phát hiện Transformers 4.57.1 ghi đè `GenerationConfig(do_sample=False)` bằng default model. V2 truyền `use_model_defaults=False` và `do_sample=False` trực tiếp; regression kiểm thư viện thật trên CPU. Giữ log/cache v1; giữ nguyên cohort, prompt, model và ngưỡng ở v2; không dùng v1 làm quality evidence.
- **OCR diagnostics, trước holdout:** phân nhóm theo mean `engine_score` <0,8 / [0,8; 0,95) / ≥0,95; missing/empty riêng. Tính không đọc gold. Đây là proxy confidence của engine, không phải CER hoặc xác suất đúng. Human review ghi chất lượng OCR riêng trên mẫu bốn strata.
- **Strict-item parser, trước quality metrics:** diagnostics 23 requests đầu của v2 cho thấy một item sai schema có thể loại cả nhóm. `strict_item_reparse_v1` replay batch gốc rồi kiểm từng item. Envelope sai, qid lạ hoặc trùng vẫn loại cả request; lỗi riêng từng item chỉ làm qid đó `parse_error`. Không sửa JSON, answerable, null, answer hoặc digit. Derived batch có run ID và parser manifest riêng; raw cache giữ nguyên. Áp cùng policy cho pilot/grid/audit/train, báo cả status counts gốc và derived; giữ ngưỡng answered 90%, EM ≥ L1 và toàn cohort.
- **Candidate raw single-QA, trước gold metrics:** thêm `local_labels_single_raw_v1`, cùng 4B/NF4/pixel cap/seed, một câu hỏi mỗi request, prompt tiếng Việt cố định, output cap 128 và greedy. Target giữ nguyên raw UTF-8; chỉ kiểm sentinel `<unanswerable>` sau strip, blank/cap/error thành trạng thái riêng. `evidence_text=null`, canonical qid lấy từ request. Chạy đủ cùng 666 QA. Chọn giữa structured+strict-item và raw trong các candidate qua cùng gate: strict EM giảm dần, ANLS giảm dần, tổng generation seconds tăng dần, rồi tên mode. Ghi cả candidate lỗi và chi phí; không chọn theo audit/H2/test. Selection report bind checksum hai báo cáo và được replay trước silver generation.
- **OCR cache warming:** worker được xử lý shard liên tiếp trên exact frozen pool bằng cùng model/recipe/4 threads/cache identity. Shard có snapshot/log riêng và `complete_pool=false`; exporter vẫn cần mọi document/checksum của full pool. Run chính tiếp tục với source snapshot cũ; output khác trên cùng cache key bị chặn. Không dùng shard để nhận full coverage hoặc mở audit trước filter freeze.

## Mẫu ADR tiếp theo

```text
ID / ngày / người quyết định:
Trạng thái: đề xuất | chấp nhận | thay thế | bác bỏ
Vấn đề cần giải quyết:
Các lựa chọn đã xét:
Quyết định:
Bằng chứng (run ID / tài liệu / URL + ngày truy cập):
Tác động dữ liệu, chi phí, chất lượng, bảo mật:
Phần SOT / config / schema bị thay đổi:
Điều kiện cần xem xét lại:
Thay thế ADR nào:
```

Những thay đổi bắt buộc có ADR: đổi bài toán chính, nguồn gold, split, preprocessing metric, teacher/student, policy dữ liệu ra ngoài, tiêu chí nhận release hoặc cắt một đầu ra cam kết.

## ADR-P6-006 — Log JSON và `/metrics` nội bộ cho API (04/12/2026)

- **Trạng thái:** chấp nhận; owner yêu cầu ngày 04/12/2026 "rà soát toàn bộ các task tiếp theo … cái nào có thể
  làm bây giờ luôn thì bạn hãy làm luôn" trong lúc phiên 10 final suite chạy. Ràng buộc như ADR-P6-005: không dùng
  GPU, không sửa file thuộc `run.SOURCES`.
- **Vấn đề:** SOT §17.1/§21.1 và Phase 6 yêu cầu log JSON và metrics; API chưa có cả hai, nên load test, demo theo
  khung giờ và rollback không có số đo vận hành ngoài output của công cụ load.
- **Quyết định:**
  1. `vidoclens.serving.metrics` (không thêm dependency): counter request theo route/mã HTTP (path lạ gộp thành
     `other` để không tăng cardinality), kết quả theo route/mode/trạng thái/nguồn, số lần fallback, tổng/đếm thời
     gian từng stage từ `timings_ms`, histogram độ trễ cho `/v1/vqa` và `/v1/extract`, gauge ready và hàng chờ.
     Label không bao giờ chứa câu hỏi, câu trả lời, ảnh, request ID hay địa chỉ client.
  2. `GET /metrics` trả text Prometheus 0.0.4, không có trong OpenAPI, cần mã truy cập khi bật; proxy Caddy không
     chuyển tiếp nên Funnel không lộ route này (allowlist ADR-P6-005 giữ nguyên).
  3. Mỗi request ngoài `/health/*` và `/metrics` ghi một dòng JSON ra stderr: thời điểm, route, mã HTTP, thời gian;
     với inference thêm request ID, mode, trạng thái, nguồn, reason, `fallback_attempted` (VQA) hoặc trạng
     thái/nguồn từng trường (Track B) và `timings_ms`. Không ghi câu hỏi, câu trả lời, evidence, ảnh hay mã truy cập.
  4. Không đổi `pipeline.py`, `runtime.py`, contract response hay image Docker; mã chạy trong container qua mount
     code chỉ đọc như ADR-P6-005.
- **Bằng chứng (04/12/2026, CPU):** test API mới cho metrics, mã truy cập, histogram tích lũy, log JSON không chứa
  nội dung và metrics Track B; chạy trên Windows và venv ML WSL (chi tiết ở STATUS). Chưa chạy trên GPU/container.
- **Chưa làm:** release ID trong log, GPU memory, dung lượng đĩa, trạng thái circuit fallback, alert (SOT §21.1:
  chỉ đặt alert khi metrics có dữ liệu thật).
- **SOT bị đổi (v1.24):** đầu trang, bảng công nghệ (dòng Vận hành), §17.1, §21.1.

## ADR-P6-005 — Đóng gói serving GPU, công cụ release/backup/load và bộ kết quả lưu sẵn (02/12/2026)

- **Trạng thái:** chấp nhận; owner yêu cầu ngày 02/12/2026 "rà soát toàn bộ các task tiếp theo … cái nào có thể
  làm bây giờ luôn thì bạn hãy làm luôn" trong lúc final suite chạy. Ràng buộc: không dùng GPU cho việc khác
  trong phiên, không sửa file thuộc `run.SOURCES` (gồm `serving/ocr_client.py`, `ocr_worker.py`, `runtime.py`).
- **Vấn đề:** ADR-P6-001/SOT §20.5 dự kiến ba container `api`, `ocr`, proxy. Tách `ocr` thành service mạng
  đòi sửa `ocr_client`/`runtime` (đang bị niêm phong bởi final suite) và làm mất bằng chứng parity đã có
  (`serving_smoke_v1`, OCR worker stdio).
- **Quyết định:**
  1. **Một image `vidoclens-serving`** (`infra/docker/gpu.Dockerfile`) chứa Python 3.11.14 và **hai venv dựng
     từ đúng hash lock Phase 0** (ML, OCR); OCR vẫn chạy như worker con qua stdio trong cùng container, đúng
     đường code đã smoke. Code, freeze và weights **không copy vào image**: compose mount code/config **chỉ đọc**
     (mặc định checkout này; `VIDOCLENS_CODE_DIR` cho bản `git archive` của commit cũ khi rollback) và mount
     `artifacts/`, `data/` chỉ đọc từ checkout chính (không nằm trong git, chỉ ghi thêm). Container chạy uid 1000,
     root FS chỉ đọc, `/tmp` tmpfs, bỏ mọi capability, `no-new-privileges`, offline với Hugging Face. Base image
     pin digest.
  2. **Proxy Caddy** (`infra/docker/Caddyfile`, `caddy:2.10.0-alpine` pin digest): chỉ publish `127.0.0.1:8080`;
     chỉ cho `/health/live|ready`, `/v1/vqa`, `/v1/extract`; body ≤ 11 MB; chờ phản hồi ≤ 180 s; không access log.
     Funnel trỏ vào cổng này. `api` không publish cổng ra host. Proxy bỏ mọi capability trừ `NET_BIND_SERVICE`
     (binary caddy mang file capability này; thiếu nó thì exec bị từ chối).
  3. **`vidoclens.serving.release`:** `release.json` (commit, image id, serving identity, SHA-256 các file định
     danh câu trả lời), `verify`, `backup` (metadata SOT §21.3, ledger SQLite qua online backup, không `.env`,
     không dữ liệu thô/weights), `restore-check` (giải nén vào thư mục tạm, kiểm checksum, so với cây hiện tại).
  4. **`vidoclens.serving.loadtest`:** N request (mặc định 100), concurrency cố định, đếm mã HTTP/mã lỗi/độ trễ,
     tùy chọn đỉnh VRAM; không chấm câu trả lời; mã truy cập đọc từ biến môi trường.
  5. **Bộ kết quả lưu sẵn (`vidoclens.serving.gallery`, `configs/showcase/gallery_v1.json`):** seed mới
     20261202, renderer dự án, font **DejaVu Sans** (giấy phép cho phép phát hành ảnh; font Microsoft của Track B
     chưa được rà license nên không dùng cho ảnh công khai). Dedup với ReceiptVQA, lát tổng hợp OOD v2 và ảnh
     Track B; quy tắc chọn ghi trước khi có output model. `run` hỏi mỗi câu đăng ký đúng một lần sau final suite,
     ghi ngày chạy và release id; không chấm, không chạy lại để chọn câu trả lời đẹp.
- **Bằng chứng (02/12/2026, CPU, không dùng GPU; chi tiết ở STATUS):** package trong image khớp lock 71/71 và
  91/91; OCR một ảnh trong container `--network none` trùng digest với venv WSL (42 span); proxy: live 200, ready
  503 khi chưa nạp, `/docs` 404, thiếu/sai mã 401, body 12 MiB 413, CORS đúng origin; identity serving
  (`frozen_policy`) trong container — cả cây hiện tại lẫn bản export `1e39233` theo bố cục rollback — trùng venv
  WSL; release drill + backup 153 file + restore-check đạt. Render gallery: 10 tài liệu, 7 đủ điều kiện (3 tài liệu A4
  có cạnh dedup với lát A OOD), chọn 6 (`artifacts/phase6/gallery_v1`). Lần render đầu dùng DejaVu Sans Mono bị
  loại trước mọi lượt model vì đặt sai dấu kép tiếng Việt (ế, ề, ổ) dù bộ kiểm glyph của renderer vẫn đạt;
  DejaVu Serif thiếu ký hiệu ₫.
- **Chưa làm (cần GPU, sau final suite):** smoke GPU trong container (parity với `serving_smoke_v1`), load
  100 request, chạy gallery, diễn tập rollback, mở Funnel; deploy Pages cần tài khoản của owner.
- **SOT bị đổi (v1.23):** đầu trang, §20.2, §20.5, §21.3, §23, §26.1. **Thay thế:** bổ sung ADR-P6-001 mục 2 (gộp `ocr` vào image `api`).

## ADR-P6-004 — Runner final suite một chiến dịch, niêm phong trước khi mở gold (01/12/2026)

- **Trạng thái:** chấp nhận; owner yêu cầu "Bắt đầu viết runner" ngày 01/12/2026 (ADR-P6-003 mục 4).
  Runner đã viết và test; **chưa có grant thực thi, chưa model nào chạy trên test/OOD**.
- **Đăng ký trước:** `configs/final_suite/runner_v1.json` (bind SHA plan `1e0e8758…`): membership test
  (950 ảnh, partition test của frozen plan) và OOD v2 (2.014 QA); input từng hệ thống; hệ thống dẫn xuất
  P3-check/P3-snap/P4 trên P2/42; luật chấm; cấm chỉnh sau khi thấy output. Luật mới duy nhất so với G5:
  câu OOD không trả lời được loại khỏi strict EM và báo riêng tỷ lệ từ chối đúng (SOT §7.5 dùng chúng cho
  phân tích sản phẩm), ghi trước khi có output.
- **Quy trình (`python -m vidoclens.final_suite …`):** `check` (mọi hash plan/freeze/evaluator/OOD/split và
  12 checkpoint đúng step G4 đã chọn) → `authorize` (owner ghi lệnh cho phép, một grant/run) → `prepare`
  (câu hỏi test không nhãn + OOD bỏ reference) → `ocr` (CPU, chạy song song được) → `students` (12 hệ thống,
  batch 1, từng hệ thống một trên GPU) → `teacher` → `seal` (đủ mọi câu, nguồn không đổi, replay
  verifier/routing đã freeze → P3/P4, băm mọi file) → `score` (mở gold test chỉ khi seal hợp lệ).
  Mỗi stage ghi nối thêm và chạy tiếp được; lỗi từng câu giữ trong mẫu số.
- **Mở khóa test:** `data/receiptvqa._read_split` vẫn từ chối test; thêm `_read_final_test` chỉ nhận
  `FinalSuiteGrant` đã xác minh. Gold test chỉ đọc qua `access.test_gold` sau seal.
- **P4 replay:** `cascade()` đã freeze với backend phát lại câu trả lời teacher đã niêm phong; không tính
  hàng đợi/latency (như calibration), chi phí = GPU-giây sinh của teacher.
- **Pilot kỹ thuật (01/12/2026, `artifacts/phase6/final_suite_pilot_v1`, 12 QA dev_select đầu theo qid, không grant,
  không test/OOD, không chấm):** đủ stage prepare→ocr→students→teacher→seal; P2/42 12/12 và P1-full/42
  (checkpoint step 96 do G4 chọn) 12/12 trùng predictions lịch sử; teacher 12/12 trùng `fallback_pilot_v1`.
- **Bổ sung 01/12/2026 — chạy theo phiên 3–4 giờ (owner yêu cầu chia nhỏ thay vì chạy liền 33–40 giờ):**
  `ocr`/`students`/`teacher` nhận `--hours`. Hết giờ thì dừng giữa hai câu, lần gọi sau chạy tiếp; quy tắc
  kết quả không đổi (batch 1, mỗi câu độc lập). Mỗi phiên ghi `sessions.jsonl`. Phiên bị từ chối nếu
  Python/package/GPU khác lúc `prepare`. Driver/kernel đổi thì được ghi `environment_drift` trong
  `seal.json` để công bố. `seal` từ chối nếu có phiên lệch môi trường, và niêm phong luôn `sessions.jsonl`.
  `progress` báo số câu đã xong và số giờ còn lại, không mở gold.
  Kiểm GPU trên `final_suite_pilot_v3` (dev_select): phiên 0,013 giờ dừng ở 4/12, phiên sau chạy nốt 8,
  trùng lịch sử 12/12. Lịch khoảng 10–12 phiên ở [runbook](runbooks/FINAL_SUITE.md).
- **Chưa làm:** cấp grant và chạy thật (ước tính khoảng 33–40 giờ GPU+CPU, chưa đo); không chạy song song serving.

## ADR-P6-003 — Chốt các lựa chọn còn mở của Phase 6 (01/12/2026)

- **Trạng thái:** chấp nhận; owner ủy quyền ngày 01/12/2026 ("xem xét và chọn ra phương án tốt nhất và
  tiếp tục … hoàn thiện phase 6").
- **1. Chế độ mặc định = `cascade`** (API và web client). Lý do: routing đã freeze ngưỡng 1.0 có local
  coverage 0% trên dev_calibrate, nên `local` gần như luôn abstain; `cascade` chính là operating point
  P4 đã đăng ký. `local` vẫn chọn được và vẫn không gọi fallback. Không đổi ngưỡng hay luồng routing.
- **2. Bảo vệ endpoint công khai (ADR-P6-001 mục 4):** header `X-Access-Code`, server chỉ giữ SHA-256
  trong `VIDOCLENS_ACCESS_CODE_SHA256`; khi biến này có giá trị, mọi `/v1/*` cần mã đúng (401 nếu sai).
  Rate limit cửa sổ trượt toàn server `VIDOCLENS_RATE_LIMIT_PER_MINUTE` (mặc định 12/phút, vượt → 429)
  cộng hàng chờ 4. CORS chỉ cho các origin trong `VIDOCLENS_CORS_ORIGINS`; mặc định không có origin
  nào. `VIDOCLENS_DISABLE_DOCS=1` tắt `/docs` và `/openapi.json` khi mở Funnel. So sánh mã bằng
  `hmac.compare_digest`; không log mã.
- **3. Track B gold:** bộ KIE **tổng hợp mới** sinh bằng renderer dự án (`data/synth_receipts.py`) với seed
  đăng ký mới, dedup với OOD v2 và ReceiptVQA, nhãn 4 trường lấy đúng chữ renderer đã vẽ (kèm box).
  Đăng ký protocol, câu hỏi chuẩn và cỡ mẫu trước mọi lượt model; báo cáo ghi rõ "tổng hợp, không phải
  hóa đơn thật". Không dùng SROIE/CORD (đã thuộc OOD đăng ký trước) hay ReceiptVQA test.
- **4. Thứ tự GPU:** final suite chạy **một lần** bằng runner riêng sau khi runner được test bằng fixture;
  một job GPU tại một thời điểm, không serving song song; kết quả không dùng để chỉnh bất cứ thứ gì.
  Track B eval và final suite đều xong trước khi mở demo công khai.
- **5. Docker GPU:** máy chưa có Docker/NVIDIA Container Toolkit/Tailscale và cài cần sudo của owner;
  owner cài theo runbook, sau đó mới viết/build/smoke image (không viết config GPU chưa kiểm chứng).
- **Không đổi:** freeze verifier/routing/fallback/student, split, OOD, final suite plan.
- **Hiện thực Track B (01/12/2026):** `/v1/extract` chạy một lượt OCR rồi 4 câu hỏi chuẩn
  (`kie/questions.py`, test bằng nhau với đăng ký) qua cùng `cascade()`; mỗi câu có deadline routing
  riêng; `raw` giữ nguyên, `normalized` theo luật đăng ký (null khi mơ hồ), tiền tệ chỉ khi có ký hiệu,
  không điền múi giờ. Bộ gold: 240 render → 233 đủ trường → dedup loại 32 (đều trùng bố cục với lát A
  OOD, 0 với ReceiptVQA) → **201 tài liệu** ([data card](data/KIE_SYNTHETIC_V1.md)).
  Kết quả một lượt `cascade` (`artifacts/phase6/kie_eval_v1/score.json`, 201 tài liệu tổng hợp, không đọc gold khi chạy): exact raw / coverage / selective exact — tên 28,9% / 34,3% / 84,1%; địa chỉ 0,5% / 4,0% / 12,5%; ngày 90,0% / 97,5% / 92,3%; tổng tiền 53,7% / 58,2% / 92,3%; chuẩn hóa đúng: ngày 64,2%, tổng tiền 30,8% (luật null khi mơ hồ); document exact 0% (2 complete/198 partial/1 abstained). Mọi trường answered đều đến từ fallback 8B qua verifier (ngưỡng 1.0), có evidence 100%. Phần lớn abstain là `teacher_verification_failed` (địa chỉ 193/201, tên 132/201): verifier từ chối câu trả lời của fallback; nguyên nhân (nghi do địa chỉ/tên nhiều dòng, thiếu nhãn trường) chưa phân tích từng mẫu. p50/p95 22,6/26,6 s mỗi tài liệu. Kết quả âm trên địa chỉ được báo nguyên trạng; không chỉnh câu hỏi/verifier sau khi xem (đăng ký cấm).
- **Cài phần mềm hệ thống:** owner yêu cầu assistant cài; assistant soạn `infra/scripts/install_wsl_runtime.sh`
  (repo apt chính thức). Ban đầu dự định owner chạy với sudo; tài khoản WSL `vidoclens` bị khóa mật khẩu và không
  thuộc nhóm sudo, nên script được chạy bằng `wsl -u root` (đã cài 01/12/2026: Docker 29.10.1, toolkit 1.20.2,
  Tailscale 1.104.7). Owner tự đăng nhập Tailscale, bật HTTPS và quyền Funnel; assistant không gõ mật khẩu.

## ADR-P6-002 — Serving thật bọc cascade đã freeze (01/12/2026)

- **Trạng thái:** chấp nhận khi triển khai theo chỉ dẫn owner "bắt đầu" bước nối model thật vào API.
  Chưa Docker, chưa Funnel/web client, chưa mã truy cập/CORS, chưa Track B, chưa đo tải 100 request.
- **Vấn đề:** API là scaffold 501. Phase 6 phải nạp đúng các freeze G5 mà không sửa file thuộc
  implementation hash của verifier/routing/fallback; OCR (Paddle) và ML (Torch) có lock riêng (D04).
- **Quyết định:**
  1. `serving.pipeline.OnlinePipeline` gọi `verify.runtime.cascade()` nguyên trạng; `serving.runtime`
     nạp `verifier_freeze_v2`, `routing_freeze_v1`, `fallback_freeze_v1` và student G4 (P2 seed42
     step191 qua `verify.pc.context`), kiểm manifest/hash/binding và fail closed nếu lệch.
  2. **Định danh online:** contract đã freeze chỉ nhận `SilverSample`, nên request được bọc trong
     namespace dự trữ `ONLINE_ARCHIVE_SHA256 = sha256("vidoclens:online-request-namespace:v1")`, không
     phải archive thật; `source_split="test"` chỉ mang nghĩa held-out, không dùng để chọn gì. Bản ghi
     online chỉ tồn tại trong request, không ghi vào data/cache/pool.
  3. **Ảnh:** EXIF transpose → RGB → PNG; OCR, student và fallback đọc đúng một file này; tọa độ evidence
     chuẩn hóa trong không gian đó (`coordinate_space=exif_rgb_normalized`).
  4. **OCR:** worker riêng trong venv OCR (`serving.ocr_worker`, JSON lines qua stdio), settings dùng
     chung `ocr.paddle` = calibration; worker phải báo preprocessing hash trùng bundle OCR đã freeze
     (test so với `calibration_ocr_v1`), nếu không thì không ready.
  5. **GPU:** một process nạp fallback trước (kernel mặc định như lúc freeze) rồi student (math SDPA,
     deterministic như Phase 3); `TorchModes` đặt lại cờ kernel theo engine mỗi lượt sinh.
  6. **API:** pipeline nạp nền khi có `VIDOCLENS_SERVING_ROOT` + `VIDOCLENS_OCR_PYTHON`; readiness 503
     tới khi xong; `/v1/vqa` trả `VqaResponse` (schema), 503 `model_not_ready` thay 501, 429 khi quá
     1 + 4 request; GPU một request mỗi lúc; lỗi chỉ trả mã, không trace/đường dẫn. `/v1/extract` giữ 501 tại bước này (hiện thực ở ADR-P6-003).
  7. **Deadline:** `request_timeout_seconds=45` của routing tính từ đầu request; nếu OCR + student đã
     vượt, không gọi fallback, trả abstain `request_deadline_exceeded`.
  8. Chế độ mặc định API vẫn `local` (owner chưa chốt); với ngưỡng 1.0 đã freeze, `local` gần như luôn
     abstain, `cascade` là đường trả lời thực tế.
- **Bằng chứng (01/12/2026, WSL `vidoclens-ml-repro` + `vidoclens-ocr-repro`, RTX 3060):**
  `artifacts/phase6/serving_smoke_v1` — 30 QA đầu theo qid của dev_calibrate (6 tài liệu, không đọc
  gold): OCR 6/6 tài liệu trùng span/box/score với `calibration_ocr_v1`; student 30/30 và fallback
  30/30 trùng raw answer của `calibration_student_v1`/`calibration_teacher_v1`; kết quả cascade
  end-to-end 30/30 trùng replay verifier freeze trên teacher đã freeze (18 answered/12 abstained).
  Nạp 2B + 8B cùng process: đỉnh reserved 9,13 GiB (≤ 11 GiB, không cần nạp luân phiên); nạp 273 s
  gồm kiểm hash snapshot; end-to-end p50 11,5 s/p95 14,8 s (OCR CPU ~7–10 s chiếm phần lớn).
  `artifacts/phase6/api_smoke_v1` — uvicorn thật: readiness 503 `model_loading` → 200 kèm identity;
  `/v1/vqa` cascade 200 (10,8 s), local 200 `local_only` (9,9 s); `allow_external=true` → 403.
  dev_calibrate đã dùng chọn routing: đây là kiểm chứng kỹ thuật, không phải ước lượng độ chính xác.
- **Không đổi:** verifier/routing/fallback/student, prompt, ngưỡng, split; không API ngoài; không chạy
  test/OOD.

## ADR-P6-001 — Demo công khai miễn phí: web client tĩnh + GPU trên PC qua Tailscale Funnel (01/12/2026)

- **Trạng thái:** chấp nhận theo chỉ dẫn chủ dự án ngày 01/12/2026 ("tôi chấp nhận với phương án trên
  … vừa muốn free và không cần thẻ"). Đây là **kế hoạch triển khai Phase 6**: chưa có code, container,
  URL hay smoke; không đánh dấu deploy.
- **Vấn đề:** SOT §25 để mở host/domain trước Phase 6. Ràng buộc owner: 0 chi phí hosting, **không thêm
  thẻ thanh toán**, không bắt buộc bật PC 24/7. Ràng buộc kỹ thuật: runtime đã khóa cần CUDA + bf16 và
  từ chối CPU; student Qwen3-VL-2B + fallback Qwen3-VL-8B NF4 (8B đỉnh reserved 7,34 GB đã đo, cùng nạp
  chưa đo); weights gốc ~21 GB; profile fallback bind snapshot gốc nên không lượng tử hóa trước nếu
  không có ADR và phép thử tương đương đầu ra.
- **Lựa chọn đã xét** (tra cứu web 01/12/2026; giá/credit là snapshot từ trang nhà cung cấp hoặc nguồn
  thứ ba, phải kiểm lại khi dùng):
  - GPU serverless có credit: Modal (1 USD, 30 USD/tháng chỉ khi thêm thẻ), Cerebrium (~30 USD một lần),
    Beam (nguồn mâu thuẫn), Lightning AI (từ 09/2026 là credit một lần) → cần thẻ hoặc không lâu dài.
  - Cloud GPU trả phí: AWS (credit 100–200 USD một lần, cần thẻ; g6.xlarge L4 ~0,80 USD/giờ), Cloud Run
    L4, HF Spaces GPU, RunPod, Hetzner GEX44 → vượt ràng buộc 0 đồng/không thẻ.
  - HF ZeroGPU: cần PRO để host; chỉ Gradio SDK; bitsandbytes 4-bit chưa chắc chạy.
  - Host CPU free (HF Spaces cpu-basic, Northflank Sandbox, Oracle Always Free): không chạy được runtime;
    cpu-basic có báo cáo 2026 bị giới hạn quota với tài khoản mới; Northflank có nguồn nói đòi thẻ.
  - Colab/Kaggle + tunnel: Colab cấm web service/remote proxy trên runtime managed; phiên giới hạn giờ.
  - Fly.io GPU: ngừng sau 01/08/2026. Cloudflare Tunnel: link cố định cần domain riêng (tốn phí).
- **Quyết định:**
  1. **Web client tĩnh** (HTML/JS, không server) trong thư mục `web/`, host trên Cloudflare Pages hoặc
     GitHub Pages; owner chọn khi tạo tài khoản. GitHub Pages free cần repo public: nếu repo chính
     private thì dùng Cloudflare Pages hoặc repo public riêng chỉ chứa `web/`. Đây là link cố định.
  2. **Inference thật trên PC chủ dự án** (Windows 11 + WSL2 Ubuntu 24.04, RTX 3060 12 GB) bằng Docker
     Compose GPU: `api` (FastAPI, wrap `cascade()` và các freeze Phase 5 mà không sửa file trong
     implementation hash; 1 worker, GPU semaphore 1, hàng chờ 4 → 429), `ocr` (PaddleOCR CPU, lock OCR
     riêng, chỉ mạng nội bộ), reverse proxy local giới hạn body/timeout trước parser. Weights/bundle
     mount chỉ đọc, kèm `release.json` và hash.
  3. **Expose qua Tailscale Funnel** (gói Personal miễn phí, phi thương mại; HTTPS trên tên
     `<máy>.<tailnet>.ts.net`). Theo tài liệu Tailscale, TLS kết thúc trên máy, relay không giải mã nội
     dung. PC bật theo khung giờ owner chọn; **không cam kết 24/7**, không serve khi đang train (§20.1).
  4. **Bảo vệ endpoint:** trang tĩnh không giữ được bí mật, nên API yêu cầu **mã truy cập** do owner
     phát (so với hash trong `.env` local), rate limit, CORS chỉ cho origin của web client, giới hạn
     upload §17.1, không lưu ảnh, log không chứa ảnh/OCR/câu hỏi/đáp án.
  5. **Trạng thái offline trung thực:** khi API không phản hồi hoặc `/health/ready` khác 200, web client
     hiện "Model đang offline" và bộ **kết quả lưu sẵn**, ghi rõ không phải inference trực tiếp, kèm
     ngày chạy và release ID. Ảnh của bộ này là hóa đơn tổng hợp **mới** do renderer dự án sinh với seed
     mới, dedup với OOD v2 và ReceiptVQA; không thuộc dev/test/OOD và không dùng để chọn hay chỉnh bất
     kỳ thứ gì. Web không chứa ảnh ReceiptVQA, CORD hoặc SROIE.
  6. Gradio (`app/demo.py`) giữ làm client local tùy chọn; demo công khai dùng web client tĩnh. D02
     giữ nguyên nguyên tắc: UI chỉ là client, không chứa logic OCR/model.
- **Tác động dữ liệu/quyền:** ảnh người dùng đi trình duyệt → relay Tailscale (mã hóa) → PC; không tới
  bên cung cấp model, không vào training. Adapter (phái sinh ReceiptVQA, CC BY-NC-SA 4.0) không rời PC,
  không phân phối; demo phi thương mại. Trang tĩnh chỉ chứa code client và kết quả lưu sẵn trên ảnh
  tổng hợp. Public repo/code license vẫn là quyết định riêng của owner (license chưa chọn).
- **Chi phí:** 0 USD hosting, không thẻ. Chi phí thực là điện PC khi bật (chưa đo). Owner tự tạo tài
  khoản Tailscale và Cloudflare Pages hoặc GitHub; assistant không tạo tài khoản hay push.
- **G6 theo quyết định này:** smoke qua URL Funnel thật và web client tĩnh thật (HTTPS, mã truy cập,
  CORS, rate limit, trạng thái offline); restore/rollback diễn tập trên PC; STATUS ghi "public demo
  theo khung giờ, không 24/7", không ghi "full deploy always-on".
- **Hạn chế/rủi ro:** PC tắt thì không có inference; Funnel đang beta, giới hạn băng thông không công
  bố; điều khoản gói free có thể đổi; tên `ts.net` phụ thuộc tên máy/tailnet; ảnh/latency qua mạng
  nhà; số liệu giá/credit chỉ là tra cứu, không phải hóa đơn.
- **SOT bị đổi (v1.21):** §2.2, §3 D02, §5, §6, §17.3, §20.1, §20.2, §20.4, §20.5 (mới), §21.2,
  §22 Phase 6/G6, §23, §25.
- **Xem lại khi:** owner chấp nhận thêm thẻ (đường nâng cấp đã nghiên cứu: Modal GPU bật theo request,
  dùng cùng image), có host GPU luôn bật, điều khoản Tailscale/Pages đổi, hoặc cần SLA/uptime công bố.
- **Thay thế:** không thay ADR nào; bổ sung ADR-002 cho demo công khai và đóng rủi ro "Host/domain
  chưa chọn" ở SOT §25.
- **Nguồn (truy cập 01/12/2026):** [Tailscale Funnel](https://tailscale.com/docs/features/tailscale-funnel),
  [Tailscale free plan](https://tailscale.com/blog/free-plan), [Modal pricing](https://modal.com/pricing),
  [AWS Free Tier](https://aws.amazon.com/free/faqs/), [HF ZeroGPU](https://huggingface.co/docs/hub/spaces-zerogpu),
  [Colab terms](https://research.google.com/colaboratory/tos_v5.html),
  [Fly.io GPU deprecation](https://community.fly.io/t/gpu-migration-fly-io-gpus-will-be-deprecated-as-of-july-31-2026/27110).

## ADR-P5-007 — Spot-check OOD bằng AI theo chỉ dẫn owner; reference OOD v2 (30/11/2026)

- **Trạng thái:** chấp nhận theo chỉ dẫn chủ dự án ngày 30/11/2026 ("tự chấm spotcheck OOD cho tôi,
  tự lưu file"); owner duyệt gửi ảnh CORD/SROIE trong gói kiểm tới Anthropic (model của assistant)
  chỉ cho việc kiểm này, và chọn "v2: sửa lát B" sau khi lát B v1 bị loại.
- **Bối cảnh:** ADR-P5-006 yêu cầu người kiểm ≥20%/lát. Owner không tự chấm. Assistant không được
  ký thay xác nhận "người đã tự xem ảnh", nên bài chấm ghi `reviewer_type=ai`, không đứng tên owner.
- **Quyết định:** contract `OODSpotCheckSubmission` nhận `reviewer_type="ai"` khi kèm
  `ai_protocol_sha256` (quy trình đăng ký trước tại `configs/ood/ai_spot_check_v1.json`) và
  `blind_readings_sha256` (bài đọc blind đã đóng băng); `curate` kiểm hash bài đọc, báo
  `spot_check_requirement_met` riêng và giữ `human_review_requirement_met=false` cho AI. Preregister
  và audit G5 dùng `spot_check_requirement_met`, ghi reviewer type vào bằng chứng/hạn chế.
- **Quy trình AI:** mỗi lô, assistant xem ảnh + câu hỏi (crop quanh vùng tham chiếu, hoặc toàn ảnh khi
  tham chiếu không trả lời được), ghi bài đọc trước; hash bài đọc được log trước khi hiện đáp án/khung;
  phân xử trên pixel (zoom), mọi Sai/Không chắc có lý do. Assistant không phải hệ thống được đánh
  giá; không model/OCR/teacher nào của dự án thấy ảnh OOD.
- **Kết quả v1 (gói `6027a673…`):** lát A 2/235 gắn cờ (0,85%) → đạt; lát B 15/189 (7,94%) → **loại**.
  Lỗi lát B đều do luật dựng tham chiếu: SROIE viết hoa toàn bộ (tên công ty, tháng chữ) khác ảnh;
  CORD ghép từ bằng khoảng trắng (`Rp 35.000`) hoặc đếm kèm `x` (`1 x`, `x1`); 1 dấu phân cách mờ.
  Curation v1 lưu ở `artifacts/phase5/ood_curated_v1` làm bằng chứng, không preregister.
- **v2 (`configs/ood/reference_ood_v2.json`):** chỉ đổi luật lát B (`reference_rules=v2`): CORD
  giá trị số/đếm phải là đúng một từ annotation, số lượng chỉ gồm chữ số; SROIE bỏ giá trị có chữ cái.
  Lát A dùng lại nguyên byte từ v1; phán quyết v1 của lát A chỉ được chuyển khi
  (qid, ảnh, câu hỏi, tham chiếu) trùng khớp tuyệt đối. Lát B v2 có mẫu kiểm 20% mới.
- **Kết quả v2 (gói `7c2407e0…`, 404 mẫu):** lát A 235/235 trùng khớp v1, 2 không chắc (0,85%); lát B
  247 tài liệu/844 QA, 169 mẫu, 2 không chắc (1,18%) → cả hai đạt. Curation `ood_curated_v2` 2.014 QA;
  preregister `final_suite_plan.json`; audit G5 `phase5_g5_audit_v1` 5/5 đạt local
  (`artifacts/phase5/g5_v1/g5_audit.json`, JUnit mới `failure_tests_v2.xml` 53/53).
- **Hạn chế:** đây không phải human review (§7.5 vẫn là mục tiêu trước khi công bố xác nhận/release);
  blind có gợi ý vị trí/answerability; không có người kiểm thứ hai; assistant đã thấy một số ảnh lát B
  ở v1. v2 được thiết kế sau khi xem lỗi spot-check v1 (không xem kết quả model nào).

## ADR-P5-006 — OOD reference: hóa đơn tổng hợp + ảnh thật công khai, người kiểm mẫu (30/11/2026)

- **Trạng thái:** chấp nhận theo chỉ dẫn chủ dự án ngày 30/11/2026: không thể cung cấp ảnh thật;
  OOD phải do assistant tự research/sinh, không gồm ảnh thật owner phải có. Owner duyệt plan và
  tải CORD/SROIE test.
- **Bối cảnh:** §7.5 yêu cầu OOD human gold. Research 30/11: bộ hóa đơn tiếng Việt công khai đều
  dùng ảnh MC-OCR, mà bài báo ReceiptVQA ghi đã dùng MC-OCR → không phải OOD; Viet-Receipt-VQA
  nhãn Gemini; hoainv/Kaggle không license; Commons chỉ 3 ảnh (đã là seed). Ảnh diffusion sai dấu
  tiếng Việt và không có đáp án.
- **Quyết định:** final OOD gồm hai lát báo cáo riêng, đăng ký trước tại
  `configs/ood/reference_ood_v1.json` (trước mọi lần model/OCR/teacher thấy ảnh OOD):
  (A) `synthetic_vi_receipt` — 200 hóa đơn tiếng Việt sinh bằng `vidoclens.data.synth_receipts`
  (Pillow; 10 loại cửa hàng + hóa đơn GTGT A4; 3 khổ giấy; chụp clean/scan/photo với cong giấy,
  phối cảnh, bóng, ánh sáng, mờ, nhiễu, JPEG). Đáp án là đúng chuỗi renderer đã vẽ, khung là glyph
  box qua cùng phép biến đổi; QA không đạt ngưỡng đọc được bị loại. Nội dung hư cấu, số điện
  thoại che một phần. (B) `public_real_cross_lingual` — CORD-v2 test (CC BY 4.0) và SROIE test bản
  mirror (CC BY 4.0), câu hỏi tiếng Việt sinh theo mẫu từ chính annotation của dataset; chỉ dùng
  trường có span nhìn thấy, không gõ lại; với CORD chỉ lấy từ giá trị (`is_key=0`), vì từ nhãn
  in sẵn ("Total", "Kembali") không phải đáp án.
- **Người kiểm:** gói spot-check 20%/lát (seed 42), người kiểm tự đọc trước rồi mới hiện tham chiếu;
  lát đạt khi tỷ lệ sai+không chắc ≤3%; mẫu bị gắn cờ bị loại; lát không đạt không được sửa tại chỗ
  mà cần version mới. Contract `OODReferenceSet`/`OODSpotCheckSubmission`, curation
  `reference_ood_curation_v1`; `FinalSuitePlan.ood_protocol` ghi loại OOD; `preregister` replay.
- **Dedup:** mọi ảnh OOD so với toàn inventory ReceiptVQA bằng ngưỡng `candidate_reasons` đã dùng
  ở Phase 1; có cạnh → cách ly tài liệu.
- **Hệ quả/hạn chế:** đây không phải "OOD do người gán trên hóa đơn tiếng Việt thật". Lát A đo
  dịch chuyển bố cục/cách chụp/nội dung của ảnh render; lát B là ảnh thật nhưng chữ không phải
  tiếng Việt và có thể đã nằm trong dữ liệu pretrain. Không gộp số hai lát; không dùng OOD để chọn
  hay chỉnh bất cứ thứ gì. Font hệ thống Windows chỉ dùng để render, không phân phối; phát hành ảnh
  cần rà license font. Đường human OOD cũ (`ood-packets`/`ood-curate`) giữ nguyên cho tương lai.

## ADR-P5-005 — Calibration dev_calibrate và freeze routing ngưỡng 1.0 (30/11/2026)

- **Trạng thái:** chấp nhận; owner duyệt freeze verifier ("Freeze, ghi hạn chế") và routing
  ("Freeze ngưỡng 1.0") ngày 30/11/2026.
- **Verifier:** review blind 97 QA (reviewer Minh): accepted-gold-đúng 20/20, abstained-raw-đúng
  20/20; ước lượng ~67% đúng trên 221 answered (gold EM 58,4%), ~23% nhầm field, snap đúng 6/17.
  Freeze `open-tau-010` ở `artifacts/phase5/verifier_freeze_v2` với hạn chế này trong rationale.
- **Đăng ký trước metric:** `configs/verifier/routing_grid_v1.json` — 15 ngưỡng dày ở 0,30–0,50
  (từ quantile rule score dev_select), mọi QA eligible cho fallback local, `fallback_gpu_ms`,
  targets local ≥0,70 / cost ≤0,40 / EM gap ≤0,02, luật chọn và tie-breaker. Code mới
  `verify.calibration` (ocr, teacher, routing-plan, routing-rule) không đọc gold; không sửa file
  nằm trong implementation hash verifier/fallback/routing.
- **Kết quả:** không điểm nào đạt target; luật trả `1.0` (`highest_em_no_point_meets_gap`).
  Ngưỡng 1.0: EM 35,61%, coverage 52,42%, selective EM 67,94%, cost ratio 1,0; teacher thô EM
  61,63%; paired −26,0 pp [−28,7; −23,5]. Student local không cải thiện EM ở ngưỡng nào.
- **Quyết định:** freeze `artifacts/phase5/routing_freeze_v1` (`min_local_score=1.0`,
  `frozen_dev_calibrate`). Hạn chế sản phẩm: cascade thực chất là fallback 8B + verifier, trả lời
  ~52% câu; RQ4 (cascade rẻ hơn mà giữ chất lượng) không được hỗ trợ trên dev_calibrate.
- **Loại:** đổi luồng sau khi xem calibration (bỏ P3-check cho fallback, lưới mới) — in-sample,
  chỉ được làm qua version/đăng ký mới và báo rõ. Không dùng test/OOD để chọn lại.
- **Còn lại (tại 30/11):** serving chưa nạp routing freeze (đã nạp ở ADR-P6-002); OOD theo ADR-P5-006/007.

## ADR-P5-004 — Fallback teacher local miễn phí thay A3 (30/11/2026)

- **Trạng thái:** chấp nhận theo chỉ dẫn chủ dự án ngày 30/11/2026 ("bỏ phương án tạo key mới và
  nạp tiền, dùng phương án miễn phí"); lựa chọn candidate còn chờ pilot dev_select.
- **Bối cảnh:** probe ngày 30/11 với key trong `.env` trả 401 `expired_secret_key` cho cả
  `GET /v1/models` và một Responses request tối thiểu; không có usage/charge. Role fallback A3
  (ADR-025, `gpt-5.4-2026-03-05`) không chạy được cho teacher-all dev_calibrate, P4 và final suite.
  Kết quả Phase 2 giữ nguyên và replay từ cache, không cần API.
- **Loại:** nạp credit/key mới (owner từ chối); Gemini unpaid tier (điều khoản cho phép dùng nội
  dung để phát triển sản phẩm và human review, trái quyền dữ liệu/PII); Qwen3-VL-30B-A3B (NF4 vượt
  12 GB); InternVL3.5-8B-HF tạm hoãn vì cần adapter mới; Qwen3-VL-4B image-only vì strict EM
  36,49% < P2 42,94%.
- **Quyết định:** fallback role là model open-weight chạy local, cùng loader NF4/BF16/SDPA và stack
  ML đã khóa. Candidate, prompt, OCR context, gate và rule chọn đăng ký trước metric tại
  `configs/verifier/fallback_selection_v1.json`: q8b-image, q8b-image-ocr (Qwen3-VL-8B-Instruct
  revision `0c351dd`, Apache-2.0 theo card), q4b-image-ocr. Gate: đủ 666 QA, 0 inference error,
  ≥90% output không lỗi, peak reserved ≤11 GiB và strict EM > P2. Chọn theo strict EM, ANLS, thời
  gian generation. Không dùng dev_calibrate/test/OOD để chọn.
- **Hệ quả:** RQ4 đo chi phí bằng GPU-giây/latency và exposure = 0 ảnh gửi ngoài, không còn USD API;
  báo cáo phải ghi rõ đây không phải so sánh cascade với API. Baseline API RQ1 chỉ có số dev Phase 2.
  `PipelineBinding.fallback_profile_sha256` đổi nên bundle/selection/review packet verifier v2 phải
  dựng lại trước khi owner review; số verifier không đổi vì verifier không đọc fallback. Routing
  cần chi phí GPU-giây thay `cost_micro_usd` (teacher-all 0 USD làm cost ratio không xác định).
  Nếu không candidate nào qua gate: không freeze fallback, báo P4/RQ4 không được hỗ trợ bởi
  fallback khả dụng, không hạ gate.
- **Tải:** `scripts/download_phase5_fallback.py` tải public revision-pinned, kiểm LFS SHA-256/Git
  blob SHA-1 trước publish, evidence ở `artifacts/phase5/fallback_download_v1` (ignored).
- **Đồng bộ toàn repo (30/11, theo yêu cầu owner):** dòng `OPENAI_API_KEY` bị xóa khỏi `.env`
  (không có ở biến môi trường Windows/WSL); `.env.example` và compose bỏ biến external. API v1 chỉ
  còn mode `local`/`cascade`; `cascade` là fallback local nên không cần consent gửi ngoài, còn
  `allow_external=true` bị từ chối 403 vì không có provider. SOT, README, runbooks, release
  checklist, budget/register cập nhật theo. Code/config Phase 2 (teacher CLI, price cards,
  `configs/teacher/openai.yaml`) giữ nguyên làm bằng chứng tái lập và replay cache, không dùng live.
  External gate trong `verify.runtime` giữ cho provider tương lai, chỉ test bằng mock.
- **Kết quả pilot (30/11):** cả ba candidate qua gate; rule chọn `q8b-image-ocr` strict EM 61,71%
  (411/666) so P2 42,94%, ANLS 82,18%, peak 6,42 GiB, 0 lỗi; q4b-image-ocr 55,11%, q8b-image 47,75%.
  In-sample dev_select. Freeze bằng `verify.fallback_freeze` (replay select) ở
  `artifacts/phase5/fallback_freeze_v1`, profile `a1c42dfd…f5ac`.
- **Sửa code đồng bộ:** `verify.pc.context` bind fallback đã freeze (không còn đọc role A3);
  `verify.runtime.cascade` có nhánh backend `local=True` (không external gate/budget/cache, một lượt,
  vẫn verify, `fallback_attempted`); `eval.routing` mặc định `cost_metric=fallback_gpu_ms`,
  `fallback_eligible_qids`, thresholds bắt buộc khai báo.

## ADR-P5-003 — Verifier v2 chọn trên dev_select, review người trước freeze (26/11/2026)

- **Trạng thái:** chấp nhận theo yêu cầu hoàn thành Phase 5. Freeze chờ owner review lỗi thật (đã freeze 30/11/2026, xem ADR-P5-005).
- **Bằng chứng v1:** đăng ký `configs/verifier/selection_v1.json` trước metric, chạy đủ4 candidate
  tau trên666QA thật. Cả4 chỉ answered8/666 (1,2%): 385 `missing_evidence`, 270 `field_unknown`.
  Giữ v1 nguyên trạng ở `artifacts/phase5/verifier_v1` kèm source snapshot; không freeze v1.
- **Nguyên nhân đo trên dev_select:** biên số v1 coi mọi token lân cận có chữ số là vi phạm (ngày
  đứng trước giờ chặn `13:22`); field gate chỉ nhận `pass` khi 435/666 câu hỏi không xác định field.
  Trim dấu ngoặc/đơn vị dính token không giúp nên không đưa vào.
- **Quyết định v2:** `field_lexical_verifier_v2`, giữ v1 tái lập bằng config. (1) `digit_group_v2`:
  chỉ chặn neighbour có thể nối cùng số (nhóm nghìn, đuôi thập phân, nhóm số bên trái, dấu, %).
  Đơn vị/tiền tệ tách token được phép. (2) `require_field_support=false` nhận field unknown với
  rule score ×0,5; field fail vẫn abstain; unknown thua nếu cùng chuỗi mang nhãn field khác.
  (3) Rule score nhân min OCR engine_score của span (0,5 nếu thiếu); chỉ là thứ tự cho routing,
  không phải xác suất. Không sửa chữ số, không đổi F1/`filtering.matching` đã freeze.
- **Chọn:** đăng ký `selection_v2.json` (SHA `7278f920…8c79`) trước metric v2: 8 candidate
  (strict/open × 4 tau). Ràng buộc: numeric edits0, harm ≤ corrections, selective EM > P2.
  Primary số câu đúng được giữ local; tie selective, coverage, strict, tau nhỏ.
- **Kết quả:** chọn `open-tau-010`: answered221/666 (33,2%), đúng129, selective58,37% so P2
  42,94%; 17 snaps (3 sửa đúng, 3 làm hỏng, 0 chữ số). Đây là số in-sample trên dev_select
  dùng để phát triển rule; dev_calibrate/test mới là ước lượng không chọn.
- **Review người:** gói blind 97 QA/5 strata (seed42, ≤20/stratum), che gold/trạng thái/stratum;
  sampling key để riêng. Freeze v2 bắt buộc replay rule selection và human review summary;
  reviewer có thể chặn freeze, khi đó cần version mới, không đổi sang candidate khác.
- **Hệ quả:** coverage local tối đa 33% trên dev_select nên target ≥70% gần như không đạt; báo
  kết quả âm theo SOT §14.3, không hạ ngưỡng ẩn. Implementation hash đổi nên profile v1 không
  replay bằng code mới; source v1 được snapshot. GPU runner `verify.pc infer` tái tạo666/666
  answers/token IDs của G4 P2-42 step191.

## ADR-P5-002 — Tích hợp PC, cohort và bridge (26/11/2026)

Chấp nhận theo yêu cầu triển khai hai bước đầu Phase5. ADR-P5-001 ở nhánh laptop
chỉ mô tả tooling CPU; PC dùng SOT v1.15 §15.4 và G4 đã hoàn tất.
Nhập riêng implementation/contracts/tests từ c2540fd, hợp nhất schema registry,
không áp toàn branch cũ lên main. Chốt666QA/100components để paired comparisons
trực tiếp với P2; seed42 đại diện cố định, checkpoint191 đã chọn trong G4.
Calibration toàn1.303QA chỉ sau freeze; không thay split hoặc tune trên test/OOD.
Default/cap verifier3dòng theo SOT, không sửa frozen filter lịch sử.
Bridge kiểm provenance artifacts thật, giữ raw/seconds; export không là inference mới.
Runner inference local riêng dùng runtime/collator cũ, không mở loader train/calibration
chung, không sửa checkpoint/sampler. Backend API/human OOD/G5 thuộc việc tiếp theo.
Chỉ canonicalize newline khi audit source UTF-8 lịch sử; model/data/artifact vẫn
SHA bytes tuyệt đối. G4 manifest giữ nguyên; checks Phase5 phải ghi riêng.

## ADR-P5-001 — Phase 5 CPU offline tách khỏi trainer/API trên PC (03/11/2026)

- **Trạng thái:** chấp nhận theo yêu cầu triển khai của chủ dự án; SOT v1.13 §15.4. Branch `phase5-offline` tạo từ `phase4-offline` tại `2fa55cd`; không stage/commit/push hoặc thêm author/co-author.
- **Bối cảnh:** không có Phase 3 source/checkpoint/G3/G4, dataset/OCR payload hoặc fallback grant mới trên laptop. Có thể chuẩn bị verifier, orchestration, evaluators và exchange contracts bằng CPU fixtures; chưa thể chạy nghiên cứu/calibration thật.
- **Quyết định:** P3-check/P3-snap với numeric/occurrence/field rules; code-bound profiles và immutable replay; rule-based routing grid/selection trên dev_calibrate sau freeze; injected fallback + riêng SQLite budget/cache + circuit/timeout; blind human OOD packets/reconciliation; final-suite preregistration không mở gold. CLI riêng `vidoclens.verify`, 22 root schemas mới.
- **Tách scope:** đọc lại helper matching/io/metrics/frozen loaders của Phase 4/1 nhưng không sửa chúng, F0/F1, trainer, Phase 2 provider/grant/ledger, API/root CLI hoặc ML locks. New verification pool mở calibration đúng phase, không nới `SilverPool` hay teacher request cũ. Raw outputs giữ riêng; rule confidence không là probability.
- **Tradeoff:** heuristic label/geometry cố ý abstain khi field unknown; chỉ text không protected content được snap, có thể giảm coverage. Không gọi support là semantic truth. Ngưỡng default chưa calibrated; so P3check/snap và đo cả harm/abstention trước freeze. Grid counterfactual không đo live queue/budget contention, latency hay provider reliability.
- **Runtime:** interface nhận backend do PC triển khai; không code HTTP/provider mới hoặc key access trong lượt này. Exact-request permission và health vẫn kiểm khi replay. Một transport attempt, không retry; unknown spend được giữ. Timeout cần backend hợp tác; cap cần price upper bound được kiểm thật. Overrun ghi chi phí thật và trả failure, không che billing bằng clamp. Không dùng ledger này làm nguồn budget chung với Phase 2.
- **OOD:** unseen sources và ≥20% QA human review; cùng người ≥24h delayed blind theo protocol v1, ghi hạn chế. Rights/near-duplicate/human fields là attestation, không authentication. Chỉ check raw/pixel overlap với inventory supplied; không tự đóng full OOD/G5 từ form hợp lệ hoặc đổi seed AI thành gold.
- **Final freeze:** cấu hình + comparison registrations có đủ hashes, fixture flag, `execution_enabled=false`/`g5_certified=false`. Không mở test CSV, không sửa evaluation lịch sử. Phase 6 vẫn cần final inference/evaluator/deployment thật.
- **Bằng chứng và điều kiện xem lại:** CPU tests/checks và limitations tại [STATUS](STATUS.md); PC phải review merge/interface, hoàn tất G3/G4, đo dev thật, bổ sung backend/price/permission/timeout integration và human OOD. Rule/code thay đổi sau freeze làm profile/policy cũ bị từ chối; version run mới và đánh giá lại trên split cho phép.
- **Bàn giao:** [workflow](PHASE5_OFFLINE_WORKFLOW.md), [merge checklist](PHASE5_OFFLINE_HANDOFF.md). Không tuyên bố merge sạch khi chưa đọc source PC, không dùng CI Phase 4 làm CI Phase 5.


Mốc laptop lịch sử; tích hợp PC và hiện trạng theo ADR-P5-002.
