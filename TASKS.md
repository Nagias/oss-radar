# TASKS — việc đang làm

## Dựng nền dự án (2026-10-21)

- [x] Khảo sát máy, tra cứu phiên bản thư viện và cú pháp cấu hình hiện hành
- [x] Đề xuất kiến trúc → `docs/ARCHITECTURE.md`
- [x] `CLAUDE.md` (mục đích nguyên văn, nguyên tắc kiểu Dune, đường đúng, đường cấm, lệnh, quy trình)
- [x] Khung `FEATURE_MAP.md`, sổ nợ `DEBT.md`
- [x] `.claude/settings.json` phân quyền 3 vòng (allow / ask / deny)
- [x] CI `.github/workflows/ci.yml` + cấu hình bảo vệ nhánh + script tạo repo
- [x] Khung Django + bộ kiểm tra chung (`uv run poe check` xanh)
- [x] Commit nền móng đầu tiên trên `main`
- [x] Walking skeleton F-001 trên nhánh `feat/f001-quet-github` (TDD)
- [x] Chạy thật F-001 (dòng lệnh + trình duyệt + `poe test-live`)
- [x] Ghi nợ của F-001 vào `DEBT.md` (D-003, D-004, D-005), cập nhật `FEATURE_MAP.md`
- [x] Chủ dự án chọn public → chạy `scripts/github_setup.ps1`, CI xanh trên `main` (trả nợ D-002)
- [x] Mở PR F-001 (Nagias/oss-radar#1), CI xanh
- [x] Chủ dự án duyệt nền → squash-merge vào `main` (commit `726fe2d`, 2026-10-21)

## Tiếp theo

- [ ] Chủ dự án tạo token GitHub fine-grained (chỉ đọc repo public), điền `GITHUB_TOKEN` vào `.env`
- [x] F-002 Quét sâu: thiết kế đã duyệt, kế hoạch, code theo TDD (xem mục dưới)

## F-002 Quét sâu (2026-10-22)

- [x] Thiết kế `docs/designs/2026-10-22-f002-quet-sau.md` — agent độc lập rà soát, chủ dự án duyệt
- [x] Kế hoạch `docs/plans/2026-10-22-f002-quet-sau.md`
- [x] Task 1–6: giả lập GitHub, giãn nhịp/thử lại/ngân sách, chia lát, chạy nền, vòng quét, trang web + lệnh
- [x] Sổ sách: CLAUDE.md, ARCHITECTURE (QĐ-14), FEATURE_MAP (F-002), DEBT (trả D-003/4/5, thêm D-006/7)
- [x] Chạy thật: lệnh (ai-video 404/404; ai-agent 4.616/4.618, 68 lượt), trình duyệt (Dừng/Tiếp tục, tắt app giữa chừng), `poe test-live` 2/2
- [x] Agent độc lập rà soát cả nhánh (0 nghiêm trọng, 3 quan trọng) — đã sửa và kiểm lại
- [x] PR Nagias/oss-radar#2, CI xanh, chủ dự án duyệt → squash-merge vào `main` (commit `76730c9`, 2026-10-22)

## Tiếp theo (sau F-002)

- [x] Chủ dự án chọn tính năng kế tiếp: F-005 rising star + quét hằng ngày (2026-10-22)

## F-005 Rising star + quét hằng ngày (2026-10-22, nhánh `feat/f005-rising-star`)

- [x] Đo thật: độ tươi số star của Search, endpoint lịch sử star mới, phân bố tăng star, 16 chủ đề gợi ý
- [x] Chủ dự án chọn lịch chạy trong app, chạy bù khi mở app
- [x] Thiết kế `docs/designs/2026-10-22-f005-rising-star.md` — agent độc lập rà soát, đã chốt 7 điểm
- [x] Chủ dự án duyệt thiết kế (2026-10-22)
- [x] Kế hoạch `docs/plans/2026-10-22-f005-rising-star.md` (9 task)
- [x] Code theo TDD: 8 task (client lịch sử star, ảnh chụp star, bộ nhịp, tự chạy tiếp D-006, hàm tính tăng star,
      lượt hằng ngày, lọc thô/xác minh/báo cáo, trang + lệnh `daily`) — mỗi task có agent độc lập rà soát
- [x] Sổ sách: CLAUDE.md, ARCHITECTURE (QĐ-15, QĐ-16), FEATURE_MAP (F-005), DEBT (trả D-006; thêm D-008, D-009)
- [x] Chạy thật trên CSDL thật (2026-10-23, không token): lượt tự chạy lúc 10:23 khi mở app; app khởi động lại
      giữa chừng → 10:30 tự nối tiếp; máy cạn bộ nhớ → lượt Lỗi (MemoryError) → `manage.py daily` chạy tiếp
      từ truy vấn 9, xong 16/16: 596 lượt Search, 50/50 lượt xác minh, 47 rising star; `poe test-live` 3/3
- [x] PR Nagias/oss-radar#3, CI xanh, chủ dự án duyệt → squash-merge vào `main` (commit `9553d54`, 2026-10-23)

## Tiếp theo (sau F-005)

- [x] Chủ dự án điền `GITHUB_TOKEN` (xác minh 300 repo/ngày thay vì 50, quét nhanh gấp ~3 lần)
- [x] PR `fix/d008-diem-nho-f002` trả D-008 (5 điểm nhỏ của F-002) — xem mục dưới
- [ ] Chủ dự án chọn tính năng kế tiếp trong lộ trình FEATURE_MAP (F-003 làm giàu, F-004 ưu tiên Trung Quốc,
      F-006 chấm điểm + lọc star giả…) → thiết kế → duyệt → kế hoạch → TDD

## Trả nợ D-008 (2026-10-23, nhánh `fix/d008-diem-nho-f002`)

- [x] Test đỏ trước cho 5 điểm (11 test mới), rồi sửa cho xanh
- [x] Ngân sách chỉ trừ khi thật sự gọi; giờ chờ theo đồng hồ GitHub (header `Date`); lệnh `scan` in "?";
      mọi lát lỗi → "Lỗi" nhưng vẫn Tiếp tục được; migration đóng dòng `queued` cũ
- [x] Sổ sách: DEBT (D-008 đã trả), FEATURE_MAP
- [x] `poe check` xanh (526 test, độ phủ 99,06%); `poe test-live` 3/3; migrate CSDL thật (0 dòng `queued`);
      quét thật `topic:indie-hacker` mức Nhanh: 29/29 repo, đúng 1/1 lượt gọi
- [x] PR Nagias/oss-radar#4, CI xanh, chủ dự án duyệt → squash-merge vào `main` (commit `0d59a9a`, 2026-10-23)

## F-006 Chấm điểm Chất lượng / Tiềm năng, lọc star giả (2026-10-23, nhánh `feat/f006-cham-diem`)

- [x] Đo thật: tỉ lệ fork/star toàn kho, 47 rising star, hồ sơ chủ repo, hiệu chỉnh ngưỡng nghi star giả
- [x] Chủ dự án chọn: ẩn mặc định repo nghi star giả (có nút hiện); lấy hồ sơ chủ chỉ cho rising star
- [x] Thiết kế `docs/designs/2026-10-23-f006-cham-diem.md` — tự rà soát với vai người làm theo, chốt 7 điểm
- [x] Chủ dự án duyệt thiết kế (2026-10-23)
- [x] Kế hoạch `docs/plans/2026-10-23-f006-cham-diem.md` (10 task)
- [x] Code theo TDD (task 1–9): `poe check` xanh — 673 test, độ phủ 99,07%
- [x] Sổ sách: ARCHITECTURE (QĐ-17), FEATURE_MAP (F-006), DEBT (D-009 dời sang PR `fix/` sau F-006)
- [x] `poe check` xanh (674 test, 99,07%); `poe test-live` 4/4; chạy thật trên CSDL thật (sao lưu
      `data/backup-truoc-f006-2026-10-23.sqlite3`, migrate, 20 lượt gọi hồ sơ chủ không token): khớp 3 ví dụ
      thiết kế — `genspark-claw` 75 Nghi cao (ẩn), `xop01` 50 Cần xem, `feder-cr/git-ai` không nghi; trang
      `/rising/` 46 dòng + 1 ẩn, trang lần quét #7 có cột điểm. Chạy thật lộ ra 2 điểm đã sửa: ưu tiên hồ sơ
      chủ của repo đang bị nghi; phần giải thích điểm tràn cột
- [x] Agent độc lập rà soát cả nhánh: 0 nghiêm trọng, 1 quan trọng (kẹt ở bước hồ sơ chủ thì mất báo cáo
      của ngày — đã sửa: bước này không còn chặn báo cáo), 7 nhỏ (sửa 4; còn lại ghi trong báo cáo)
- [x] PR Nagias/oss-radar#5, CI xanh, chủ dự án duyệt → squash-merge vào `main`

## F-010 Phân loại repo bằng AI, trang Kho repo (2026-10-27, nhánh `feat/f010-phan-loai-duyet-kho`)

- [x] Hỏi đáp với chủ dự án; thiết kế `docs/designs/2026-10-27-f010-phan-loai-duyet-kho.md` — đọc thử với vai
      người làm theo, chủ dự án duyệt (2026-10-27); đo thật 9router
- [x] Kế hoạch `docs/plans/2026-10-27-f010-phan-loai-duyet-kho.md` (9 task)
- [x] Code theo TDD (task 1–8)
- [x] Sổ sách: ARCHITECTURE (QĐ-18 thay QĐ-12, QĐ-19), FEATURE_MAP (F-010, `integrations/llm`), DEBT (D-007 đã trả)
- [x] Agent độc lập rà soát cả nhánh: 1 nghiêm trọng (một lô bị bộ lọc an toàn của AI chặn thì kẹt mãi —
      đã sửa: chia đôi lô hỏng tới khi cô lập repo hỏng), các điểm quan trọng/nhỏ đã sửa (thiết kế §16)
- [x] Chạy thật trên CSDL thật (sao lưu `data/backup-truoc-f010-2026-10-27.sqlite3`, migrate, `rescore`
      32.412 repo trong 4,4 giây): `classify --budget 1000` gắn nhãn 32.371 repo, 41 repo AI bỏ sót — 811 lượt
      gọi, 5,56 triệu token vào + 1,57 triệu token ra, 162 phút; chạy bù bằng code mới: 41/41 repo, 2 lượt gọi
- [x] Kiểm tay 30 repo ngẫu nhiên: 28 nhãn hợp lý, 2 lệch nhẹ (không sai hẳn)
- [x] Trang `/repos/` trên dữ liệu thật: mọi bộ lọc/sắp 0,06–0,15 giây, cả trang 0,16 giây; lọc nhóm, chỉ
      rising star, nhập sai (báo lỗi, bỏ qua ô), trang quá lớn (về trang cuối), màn hình điện thoại (không tràn
      ngang); trang lần quét có nhãn + link sang Kho repo; không lỗi console
- [x] Lượt hằng ngày 27/10 chạy thật (bấm "Chạy ngay", 52 phút): 580 lượt Search, 300 xác minh, 100 hồ sơ chủ,
      4 lượt gọi AI (trần 5), 268 rising star, 691 repo mới; phân loại dần tự chạy mỗi 5 phút (3 lượt/nhịp) →
      33.103/33.103 repo có nhãn, 268/268 rising star có nhãn
- [x] `poe check` xanh (817 test, độ phủ 98,65%); `poe test-live` 5/5 (GitHub + 9router)
- [x] PR Nagias/oss-radar#6, CI xanh, chủ dự án duyệt → squash-merge vào `main`

## Sửa: trang `/rising/` quá nặng (2026-10-27, nhánh `fix/rising-chia-trang`)

- [x] Đo trên bản sao CSDL thật: báo cáo 27/10 nặng 1.355 KB (bảng rising 262 dòng ~869 KB, mỗi dòng ~3,4 KB vì
      có giải thích điểm; 337 ứng viên chưa xác minh ~389 KB), báo cáo 23/10 nặng 737 KB
- [x] Test đỏ trước (service, form, trang) → chia trang: bảng rising 25 dòng/trang (`page`), mục chưa xác minh
      20 dòng/trang (`upage`, gập sẵn, mở sẵn khi đang lật trang của nó); link giữ mọi ô lọc
- [x] Đo lại: 27/10 còn 129 KB, 23/10 còn 125 KB; trình duyệt: lật trang hai mục, bộ lọc giữ nguyên, đánh số
      tiếp 26, 27…, không lỗi console
- [x] `poe check` xanh (825 test, độ phủ 98,66%)
- [x] PR Nagias/oss-radar#7, CI xanh, chủ dự án duyệt → squash-merge vào `main`
- [x] Kiểm thêm sau khi mở PR: giả lập lượt đang chạy trên bản sao CSDL → trang tự tải lại mỗi 10 giây,
      mỗi lần ~130 KB, giữ đúng trang và bộ lọc

## Khám phá + trending + giao diện mới (2026-11-23) — thiết kế `docs/designs/2026-11-23-f011-f012-kham-pha-trending.md`

- [x] Chủ dự án chốt: trending mọi cỡ (≥ 200 star/7 ngày và ≥ 2%), góc nhìn đã lưu, gộp trang Khám phá (tab đầu
      Trending), nền trắng-đen tự tối, phông Be Vietnam Pro, JS tự viết, giữ báo cáo lượt làm trang chi tiết
- [x] PR A `chore/giao-dien-nen` — kế hoạch `docs/plans/2026-11-23-pr-a-giao-dien-nen.md`
  - [x] Bộ đọc HTML cho test; test điều hướng và nút đọc theo ý nghĩa
  - [x] Phông Be Vietnam Pro đóng gói sẵn (12 file, 189.656 byte), lính gác cấm tải tài nguyên từ mạng
  - [x] Khung trang mới (thanh bên trái, token sáng/tối), `app.js` tăng cường dần
  - [x] Áp lên mọi trang; form lọc tự gửi; ô tìm có phím `/`; số `?v=` chống trình duyệt giữ CSS cũ
  - [x] Sổ sách: QĐ-20, CLAUDE.md, FEATURE_MAP, D-010
  - [x] Kiểm chứng: `poe check`, trình duyệt 1440/375 sáng tối, rà soát độc lập, mở PR
- [x] PR A merge vào `main` (Nagias/oss-radar#9, commit `11d0dcb`, 2026-11-24)
- [x] PR B `feat/f011-trending` — kế hoạch `docs/plans/2026-11-24-pr-b-f011-trending.md`
  - [x] Trả D-009: tách `services.py` rising (1.670 dòng → 5 module, lớn nhất `_runner.py` ~790), lọc thô theo ngày của lượt, nhãn
        "Mới" theo ngưỡng đang lọc, số ngày dọn là một hằng ở catalog
  - [x] Quy tắc trending (≥ 200 star và ≥ 2%), cột `pool` / `is_trending`, migration `rising/0005_trending`
  - [x] Lượt hằng ngày: lọc thô 2 nhóm, bước 7 xác minh trending ngân sách riêng, số đếm báo cáo không lẫn
  - [x] Ô "Chỉ trending" ở Kho repo, cột Trending ở Theo dõi, lệnh `daily` in số trending; sổ sách QĐ-21, QĐ-22
  - [x] Kiểm chứng: `poe check`, `poe test-live`, chạy thật trên bản sao CSDL, trình duyệt, rà soát độc lập, mở PR
  - [x] Chạy thật `daily` trên bản sao CSDL (2026-11-24): 87,5 phút, 380 ứng viên trending, xác minh 300/300, 229 repo
        trending (176 từ 1.000 star), 108 rising; số star top 10 khớp GitHub
- [x] PR B merge vào `main` (Nagias/oss-radar#10, commit `4e5774b`, 2026-11-24)
- [x] PR C `feat/f012-kham-pha` (Nagias/oss-radar#11, commit `a00ced9`, 2026-11-25) — kế hoạch `docs/plans/2026-11-24-pr-c-f012-kham-pha.md`
  - [x] `rising.services.latest_report_rows`: dòng trending / đang lên của báo cáo mới nhất, lý do riêng cho trending
  - [x] Trang chi tiết lượt `/rising/runs/<id>/`; `/rising/` và `/repos/` cũ chuyển hướng; Theo dõi có thẻ báo cáo mới nhất
  - [x] Trang Khám phá 3 tab ở `/`, Quét chuyển sang `/scan/`; tìm nhiều từ cả trong chủ đề; chip gỡ từng ô lọc
  - [x] Góc nhìn đã lưu: model, form, trang quản lý, thanh bên (context processor, QĐ-23)
  - [x] Sổ sách: FEATURE_MAP F-012, QĐ-23, CLAUDE.md
  - [x] Kiểm chứng: `poe check`, tốc độ và độ nặng trang trên bản sao CSDL, trình duyệt 1440/375 sáng tối, rà soát độc lập, mở PR
  - [x] Đo trên bản sao CSDL thật: 24 trường hợp 105–241 ms, 12–15 truy vấn, trang ≤ 125 KB; sửa 1 mục quan trọng + 5 mục nhỏ của rà soát

## Đưa CSDL thật lên bản mới và quét bù (2026-11-25 → 27)

- [x] Sao lưu `data/backup-sau-nang-cap-f011-f012-2026-11-25.sqlite3`; migration `browse/0001`, `rising/0005` đã áp
- [x] Lượt 25/11 Lỗi (MemoryError — cả máy cạn bộ nhớ ảo, app chỉ dùng ~66 MB); lượt 26/11 chạy lại: 695 lượt Search,
      300 xác minh, 300 xác minh trending, 100 hồ sơ chủ; 231 trending, 213 rising; kho 39.830 repo
- [x] Phân loại bù bằng model mới (`gemini-4-hydrogen`, qua CLI Proxy cổng 8317): 8.974 repo, 39.830/39.830 có nhãn,
      0 bỏ sót; đọc tay 20 nhãn ngẫu nhiên — 19 hợp lý

## Sửa: lệnh `classify` báo nhầm "AI bỏ sót" khi hết ngân sách (2026-11-27, nhánh `fix/classify-bao-bo-sot`)

- [x] Test đỏ trước (hết ngân sách → "N repo chưa có nhãn — chạy lại lệnh để làm tiếp"; AI bỏ sót thật vẫn báo bỏ sót)
- [x] Sửa dòng tổng kết của lệnh; `poe check` xanh (980 test, độ phủ 98,55%)
- [ ] Chạy thật `classify --budget 1` trên bản sao CSDL — bị chặn: 27/11 Gemini hết hạn mức (chờ ~3 giờ); 28/11
      CLI Proxy trả 403 "service has been disabled in this account for violation of Terms of Service". Chờ chủ dự
      án có tài khoản / nguồn AI khác
- [x] PR Nagias/oss-radar#12, CI xanh, gộp (commit `2730736`)

## Bộ luật thay AI (2026-11-28) — thiết kế `docs/designs/2026-11-28-f013-f015-bo-luat.md`

- [x] Đo trên kho thật (40.134 repo): star, độ cũ, dấu hiệu Trung Quốc, luật từ khoá thô so với nhãn AI, số kết quả tìm
      bằng tiếng Trung; agent độc lập rà bản nháp (10 lỗ hổng, đã đưa cách tránh vào thiết kế)
- [x] Chủ dự án duyệt năm bộ luật A–E, ẩn mặc định kết quả kém, thứ tự sáu gói (2026-11-28)
- [x] Gói 0 `feat/f004-truy-van-tieng-trung` — kế hoạch `docs/plans/2026-11-28-goi-0-truy-van-tieng-trung.md`
  - [x] Test đỏ trước; migration `rising/0006_seed_china_watch_queries` (10 truy vấn, từ 20 star, 50 lượt gọi)
  - [x] Sổ sách: FEATURE_MAP (F-004 phần tìm, lộ trình F-013/F-014/F-015 thay F-007), QĐ-24
  - [x] Kiểm chứng: `poe check` (984 test); quét thật 10 truy vấn trên bản sao: 103 lượt gọi, 6.197 repo mới (86% mô tả
        chữ Hán); PR Nagias/oss-radar#14 gộp 2026-11-28; CSDL thật đã migrate (26 truy vấn)
- [x] Gói 1a `feat/f013-luat-phan-loai` — kế hoạch `docs/plans/2026-11-28-goi-1a-luat-phan-loai.md`
  - [x] Test đỏ trước; `keywords.toml` + `keywords.py` (E002), `rules.py`, `compare_rules_with_ai`, `--compare-rules`
  - [x] Chỉnh từ khoá theo số đo trên 39.830 nhãn AI: không xếp được 4,7%; Video 93 / 80, Ảnh 90 / 81, Game 82 / 83
        đạt; Agent 95 / 77, Công cụ lập trình 80 / 76 gần đạt; nhóm nhỏ đúng 70–82% nhưng bắt được 31–66%
  - [x] Đọc tay 50 repo ngẫu nhiên: 46 hợp lý, 4 lệch
  - [x] PR Nagias/oss-radar#15, CI xanh, gộp 2026-11-28
- [x] Gói 1b `feat/f013-ghi-nhan-luat` — kế hoạch `docs/plans/2026-11-28-goi-1b-ghi-nhan-luat.md`
  - [x] Test đỏ trước; cột `source` / `rules_version` (migration `taxonomy/0003`), `classify_catalog_by_rules`,
        bước hằng ngày gọi luật cho cả kho trước chỗ kiểm khoá AI, lệnh `classify --rules`
  - [x] Chạy thật trên bản sao (40.138 repo có nhãn AI + 6.197 repo tiếng Trung chưa nhãn): luật xếp được 5.159
        (83%), 16 giây; lần hai không ghi lại gì; nhãn AI không đổi; đọc tay 30 repo → bổ sung từ khoá tiếng Trung
  - [x] PR Nagias/oss-radar#16, CI xanh, gộp 2026-11-29; CSDL thật đã sao lưu, `migrate`, `classify --rules`: 5.159
        repo có nhãn luật, 1.038 chưa xếp được, 40.138 nhãn AI giữ nguyên; chạy lần hai không ghi gì
- [ ] Gói 2 — Luật A: lọc kết quả kém (F-014)
- [x] Gói 3 — đánh dấu repo Trung Quốc (F-004) — Nagias/oss-radar#20
- [ ] Gói 4 — điểm gợi ý và tab Gợi ý (F-015)

## Mốc 14/30 ngày, nhãn bằng luật, lọc repo Trung Quốc, hồ sơ quan tâm (2026-11-29)

Chủ dự án duyệt kế hoạch 4 PR ngày 2026-11-29: mốc 14/30 ngày chỉ để xem và sắp (luật chọn vẫn 7 ngày); sau đó gói 1b,
gói 3 của bộ luật; cuối cùng viết thiết kế F-016 "Hồ sơ quan tâm" rồi dừng chờ duyệt. Trước đó (đêm 28/11) đã quét
thật 10 truy vấn tiếng Trung trên CSDL thật: kho 40.138 → 46.335 repo, repo có chữ Hán 3.995 → 9.319.

- [x] PR 1 `feat/moc-14-30-ngay` — kế hoạch `docs/plans/2026-11-29-moc-14-30-ngay.md`
  - [x] Test đỏ trước; cột `RisingCheck.gain_14d` + migration `rising/0007` (điền từ chuỗi 30 ngày); ô "So sánh trong"
        7 / 14 / 30 ngày ở trang Khám phá; cột +14 ngày ở chi tiết lượt
  - [x] Kiểm chứng: `poe check` (1.057 test); CSDL thật đã sao lưu và migrate: 1.545 / 1.545 dòng có số 14 ngày, 0 dòng
        lệch; mở ba tab trong trình duyệt với mốc 14 và 30 ngày
  - [x] PR Nagias/oss-radar#18, CI xanh, gộp
- [x] PR 2 — gói 1b: chủ dự án chọn giữ Nagias/oss-radar#16 (bộ từ khoá tiếng Trung tốt hơn), đóng
      Nagias/oss-radar#19 (trùng việc); gỡ 4.976 nhãn và hai cột của #19 khỏi CSDL thật (sao lưu trước)
- [x] PR 3 `feat/f004-goi-3-danh-dau-trung-quoc` — kế hoạch `docs/plans/2026-11-29-goi-3-danh-dau-trung-quoc.md`
  - [x] Test đỏ trước; `china.toml` + `china.py` (E001), `china_signal`, `ScoreCache.china_level` (migration
        `scoring/0002`), ô "Chỉ repo Trung Quốc" và nhãn Trung Quốc / Tiếng Trung trên mọi dòng Khám phá
  - [x] Kiểm chứng trên bản sao CSDL thật: `rescore` 46.335 repo trong 12 giây; "Trung Quốc" 1.002, "Tiếng Trung"
        8.478; đọc tay 30 mẫu: 30 hợp lý; trình duyệt: Toàn kho 9.449 repo, Trending 40 repo, không lỗi
  - [x] PR Nagias/oss-radar#20, CI xanh, gộp; CSDL thật đã sao lưu, `migrate`, `rescore`: 1.002 / 8.478
- [x] PR 4 `docs/f016-ho-so-quan-tam` — thiết kế `docs/designs/2026-11-29-f016-ho-so-quan-tam.md`; trợ lý độc lập rà
      (10 điểm, đã xử lý); chủ dự án duyệt 2026-11-29 kể cả 5 đề xuất ở mục 3
- [x] F-016 gói A `feat/f016-goi-a-bat-tat-nhom` — kế hoạch `docs/plans/2026-11-29-f016-goi-a.md`
  - [x] Test đỏ trước; `features/interests/` (`DisabledGroup`, `profile`, `set_enabled`, `group_rows`,
        trang `/interests/`), ẩn theo từng lớp ở trang Khám phá và chi tiết lượt, ô `show_disabled`, QĐ-25
  - [x] Kiểm chứng: `poe check` (1.136 test); CSDL thật (chỉ đọc): 26.265 repo chỉ mang nhãn "Lập trình viên"
        (thiết kế đo 25.940 trước khi gói 1b gắn lại nhãn); trình duyệt trên bản sao không có việc định kỳ: bấm Tắt →
        Toàn kho 46.234 → 20.024 repo, "Đã ẩn 26.210", Trending ẩn 99, chi tiết lượt ẩn 111, hiện lại về đủ 46.234
  - [x] PR Nagias/oss-radar#22, CI xanh, gộp; CSDL thật đã sao lưu, `migrate` (chưa nhóm nào tắt)
- [x] F-016 gói B `feat/f016-goi-b-truy-van-theo-nhom` — kế hoạch `docs/plans/2026-11-30-f016-goi-b.md`
  - [x] Test đỏ trước; `WatchQueryGroup` (+ gắn sẵn 26 truy vấn), lượt hằng ngày bỏ truy vấn của nhóm tắt,
        ô "Thuộc nhóm", nút "Tăng mức quét", ước tính tối đa mỗi ngày
  - [x] Kiểm chứng: `poe check` (1.153 test); bản sao CSDL thật (không có việc định kỳ): 26 / 26 truy vấn chạy, tối
        đa 6.000 lượt; tắt Marketer + Mạng xã hội → 5 truy vấn marketing nghỉ, tối đa 5.000; bấm "Tăng mức quét" ở
        AI Agent: 4 truy vấn 300 → 1.000, 5 truy vấn 50 → 300, tối đa 9.050 (khớp "thêm 4.050" trang báo trước)
  - [x] PR Nagias/oss-radar#23, CI xanh, gộp; CSDL thật đã sao lưu, `migrate`: 26 truy vấn có nhóm (37 dòng gắn)
- [x] F-016 gói C `feat/f016-goi-c-nhom-rieng` — kế hoạch `docs/plans/2026-11-30-f016-goi-c.md`
  - [x] Test đỏ trước; `CustomGroup`, `RepoLabel.custom` (migration `taxonomy/0004`), `taxonomy/custom.py`, việc
        định kỳ và lượt hằng ngày gắn nhãn nhóm riêng, phần "Thêm nhóm riêng" ở trang Mục quan tâm, QĐ-26
  - [x] Kiểm chứng: `poe check` (1.176 test); bản sao CSDL thật: nhóm "Thương mại điện tử Trung Quốc" (淘宝, 拼多多,
        shopify, 电商 / shop, store, cart) — xem trước 220 repo (2,7 giây) = gắn thật 220 (2,9 giây), 213 trong số đó
        đã có nhãn AI / luật; chạy lại không đổi bỏ qua ngay; luật gốc gắn lại vẫn còn 220 / 220; đọc tay 20: 16 đúng,
        4 chỉ nhắc 电商 như một công dụng; trình duyệt: xem trước "Giáo dục" 110 repo, lọc nhóm riêng 219 repo
  - [x] PR Nagias/oss-radar#24, CI xanh, gộp; CSDL thật đã nâng cấp (app của chủ dự án tự `migrate` khi mở)
- [x] F-016 gói D `feat/f016-goi-d-ho-so-mau` — kế hoạch `docs/plans/2026-12-02-f016-goi-d.md`
  - [x] Test đỏ trước; `interests/profiles.py` (xuất, kiểm + xem trước, áp dụng), 5 hồ sơ mẫu, trang Mục quan tâm
  - [x] Kiểm chứng: `poe check` (1.194 test); bản sao CSDL thật (1 nhóm riêng, 35 truy vấn của chủ dự án), gửi yêu cầu
        web thật qua các view: tải hồ sơ (đủ nhóm riêng và 35 truy vấn); mẫu "Chỉ marketing" xem trước 7 nhóm sẽ tắt,
        chưa đổi gì, áp dụng thì tắt đúng 7 nhóm; nhập lại file vừa tải về đúng như cũ, không sinh trùng; hồ sơ hỏng
        bị từ chối (400, có câu báo)
  - [x] PR Nagias/oss-radar#25, CI xanh, gộp (không có migration)

## Chốt bản final (2026-12-02) — kế hoạch 7 PR chủ dự án duyệt ngày 2026-12-02

Chủ dự án chốt: F-009 chỉ báo trong app; F-008 làm cả Exa và Tavily (chủ dự án tự điền khoá); thanh Góc nhìn do Claude
hoàn thiện và gộp. Duyệt kế hoạch = duyệt thiết kế F-009, F-003, F-008.

- [ ] PR 0 `feat/thanh-goc-nhin` — Góc nhìn đã lưu chuyển từ thanh bên vào thẻ lọc trang Khám phá; dọn checklist
- [ ] PR 1 — F-014 lọc kết quả kém (gói 2 của bộ luật)
- [ ] PR 2 — F-015 điểm gợi ý và tab Gợi ý (gói 4 của bộ luật)
- [ ] PR 3 — F-009 "Mới hôm nay" trong app
- [ ] PR 4 — F-003 làm giàu: contributor, tổ chức uy tín
- [ ] PR 5 — F-008 nguồn tìm phụ Exa, Tavily
- [ ] PR 6 — chốt: kiểm lượt hằng ngày thật, bấm tay các trang mới, README cho người dùng mới
