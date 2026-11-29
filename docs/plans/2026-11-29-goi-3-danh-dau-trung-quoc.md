# Gói 3 — Đánh dấu và ô lọc repo Trung Quốc (F-004): kế hoạch thực thi

> **Cho agent thực thi:** dùng superpowers:executing-plans. Bước dùng ô tick (`- [ ]`).

**Mục tiêu:** chủ dự án xem riêng được repo Trung Quốc (đo 2026-11-29: khoảng 20% kho) thay vì để chúng chìm giữa repo
tiếng Anh.

**Thiết kế:** `docs/designs/2026-11-28-f013-f015-bo-luat.md`, mục "Luật D" và "Gói 3". Chủ dự án duyệt kế hoạch 4 PR
ngày 2026-11-29 (đây là PR 3).

## Ràng buộc (từ thiết kế)

- Hai mức, luôn kèm lý do. Chỉ có tên mô hình (`deepseek`, `qwen`) thì không tính.
- Chữ Hán cũng có trong tiếng Trung phồn thể và chữ kanji Nhật: mức chỉ dựa vào chữ gọi đúng tên là "Tiếng Trung".
- Danh sách tổ chức và chủ đề ở `features/scoring/china.toml`, sửa tay được; file hỏng thì báo khi mở app.
- `ScoreCache` thêm cột, không dùng RunPython: điền bằng `manage.py rescore`; tăng `FORMULA_VERSION`; sửa QĐ-19.
- Ô lọc theo đúng mẫu `show_suspicious`; ghi vào góc nhìn sau cùng và chỉ khi bật.
- Chưa lấy `location` / `company` của chủ repo (để F-003).

## Việc

- [x] Test đỏ: `scoring/tests/test_china.py` (hai mức, lý do, kana / hangul, tên mô hình, file thật, 7 kiểu file hỏng,
      check `scoring.E001`), `test_cache.py` (mức lưu sẵn khớp mức tính trực tiếp), `browse/tests/test_china_filter.py`
      (lọc ở hai kiểu tab, repo chưa có điểm lưu sẵn, chuỗi góc nhìn, chip, nhãn và lý do trên trang, số câu truy vấn).
- [x] `china.toml`, `china.py`, `checks.py` (+ `apps.ready`), `rules.ChinaLevel` / `ChinaSignal` / `china_signal`.
- [x] `ScoreCache.china_level` + migration `scoring/0002`; `RepoScores.china`; `refresh_scores`;
      `repository_ids_from_china`.
- [x] `browse`: ô `china` (filters, form, `_filtered`, chip, "Lọc thêm"); template ô tick và nhãn `scoring/_china.html`;
      CSS `.badge-china` (đổi `?v=` trong `base.html`).
- [x] Kiểm chứng trên **bản sao** CSDL thật (gói 1b còn chờ chủ dự án chọn PR #16 hay #19 nên chưa đụng kho thật):
      `migrate`, `rescore`, đếm từng mức, đọc tay 15 mẫu mỗi mức, mở trang lọc ở tab Toàn kho và Trending.
- [ ] PR, CI xanh, gộp; sau đó `migrate` + `rescore` trên kho thật.
