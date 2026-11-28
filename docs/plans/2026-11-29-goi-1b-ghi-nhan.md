# Gói 1b — Luật từ khoá ghi nhãn vào kho (F-013): kế hoạch thực thi

> **Cho agent thực thi:** dùng superpowers:executing-plans. Bước dùng ô tick (`- [ ]`).

**Mục tiêu:** repo mới (6.197 repo quét từ 10 truy vấn tiếng Trung đêm 28/11) có nhãn nhóm dù tài khoản AI bị khoá, để
lọc theo "Marketer", "Video"… thì chúng hiện ra.

**Thiết kế:** `docs/designs/2026-11-28-f013-f015-bo-luat.md`, mục "Luật B", "Luật C" và "Gói 1a / 1b". Chủ dự án duyệt
kế hoạch 4 PR ngày 2026-11-29 (đây là PR 2).

## Ràng buộc (từ thiết kế)

- Luật không xếp được thì không ghi dòng nào; dòng của luật nay không còn khớp thì xoá.
- Luật không ghi đè nhãn AI; AI được ghi đè nhãn luật. Luật không đụng `ClassifyMiss`, không mở `ClassifyRun`.
- Bước phân loại của lượt hằng ngày chạy luật cho **cả kho**, **trước** chỗ kiểm `llm_configured()`.
- Không đổi `categories.toml` (đổi `version` ở đó làm 40.000 nhãn AI bị coi là cũ).

## Việc

- [x] Test đỏ: `taxonomy/tests/test_rule_labels.py`, `test_commands.py` (`--rules`), `rising/tests/test_rule_step.py`;
      `test_classify_step.py` cho bộ từ khoá rỗng để vẫn kiểm riêng đường AI; `browse/tests/test_views.py` (chú thích).
- [x] `RepoClassification.source`, `rules_version` + migration `taxonomy/0003`.
- [x] `services.apply_rule_labels`, `RuleOutcome`, `_save_rule_labels` (`prompt_version = 0`), `_replace_labels`;
      `_save` của AI ghi `source = ai`; `RepoLabels.by_rule`.
- [x] Lệnh `classify --rules`; `_runner._classify` gọi luật trước; `taxonomy/_labels.html` ghi ai gắn.
- [x] Kiểm chứng: `uv run poe check`; sao lưu CSDL thật, `migrate`, `classify --rules`; đếm trước / sau; đọc tay 30 repo
      tiếng Trung; mở trang Khám phá lọc Marketer + "抖音".
- [ ] PR, CI xanh, gộp.
