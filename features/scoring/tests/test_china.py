"""Gói 3 của bộ luật (F-004, Luật D): đánh dấu repo "Trung Quốc" / "Tiếng Trung", luôn kèm lý do.

- "Trung Quốc": chủ repo là tổ chức trong danh sách, hoặc có chủ đề nền tảng Trung Quốc.
- "Tiếng Trung": mô tả có chữ Hán mà không có kana (tiếng Nhật) hay hangul (tiếng Hàn).
- Chỉ có tên mô hình (`deepseek`, `qwen`) thì không tính: nhiều repo quốc tế cũng dùng.
"""

from pathlib import Path

import pytest
from django.core.checks import Error

from features.scoring import checks
from features.scoring.china import CHINA_PATH, ChinaLists, load_china_lists, parse_china_lists
from features.scoring.rules import ChinaLevel, china_signal

LISTS = ChinaLists(version=1, orgs=frozenset({"alibaba", "thudm"}), topics=frozenset({"douyin"}))


def signal(
    *, owner: str = "someone", description: str = "", topics: tuple[str, ...] = ()
) -> tuple[ChinaLevel, tuple[str, ...]]:
    found = china_signal(owner_login=owner, description=description, topics=topics, lists=LISTS)
    return found.level, found.reasons


def test_organisation_on_the_list_is_china() -> None:
    level, reasons = signal(owner="Alibaba")  # so không phân biệt hoa thường

    assert level == ChinaLevel.CHINA
    assert reasons == ("chủ repo «Alibaba» là tổ chức Trung Quốc trong danh sách",)


def test_platform_topic_is_china() -> None:
    level, reasons = signal(topics=("ai", "douyin"))

    assert level == ChinaLevel.CHINA
    assert reasons == ("chủ đề nền tảng Trung Quốc: douyin",)


def test_han_characters_in_description_is_chinese_language() -> None:
    level, reasons = signal(description="利用 AI 大模型一键生成短视频")

    assert level == ChinaLevel.CHINESE
    assert reasons == ("mô tả có chữ Hán",)


@pytest.mark.parametrize(
    "description",
    [
        "ローカルで動く大規模言語モデル",  # tiếng Nhật: có kana
        "한국어 대형 언어 모델",  # tiếng Hàn
        "An agent framework",
        "",
    ],
)
def test_not_chinese_language(description: str) -> None:
    assert signal(description=description)[0] == ChinaLevel.NONE


def test_model_name_alone_is_not_china() -> None:
    assert signal(topics=("deepseek", "qwen"), description="Run DeepSeek locally")[0] == (
        ChinaLevel.NONE
    )


def test_every_reason_is_listed_and_china_wins() -> None:
    level, reasons = signal(owner="thudm", description="清华大模型", topics=("douyin",))

    assert level == ChinaLevel.CHINA
    assert reasons == (
        "chủ repo «thudm» là tổ chức Trung Quốc trong danh sách",
        "chủ đề nền tảng Trung Quốc: douyin",
        "mô tả có chữ Hán",
    )


def test_level_labels() -> None:
    assert (ChinaLevel.CHINA.label, ChinaLevel.CHINESE.label, ChinaLevel.NONE.label) == (
        "Trung Quốc",
        "Tiếng Trung",
        "",
    )


# --- File danh sách china.toml ----------------------------------------------------------------


def test_real_file_loads_and_does_not_list_model_names() -> None:
    lists = load_china_lists()

    assert {"alibaba", "thudm", "deepseek-ai"} <= lists.orgs
    assert {"douyin", "wechat", "xiaohongshu", "feishu", "bilibili", "gitee"} <= lists.topics
    assert not {"deepseek", "qwen"} & lists.topics


@pytest.mark.parametrize(
    ("text", "error"),
    [
        ('orgs = ["a"]\ntopics = ["b"]', "version"),
        ('version = 1\ntopics = ["b"]', "orgs"),
        ('version = 1\norgs = "alibaba"\ntopics = ["b"]', "orgs"),
        ('version = 1\norgs = ["Alibaba"]\ntopics = ["b"]', "chữ thường"),
        ('version = 1\norgs = ["a", "a"]\ntopics = ["b"]', "trùng"),
        ('version = 1\norgs = [""]\ntopics = ["b"]', "trống"),
        ('version = 1\norgs = ["a"]\ntopics = ["b"]\nextra = 1', "extra"),
    ],
)
def test_broken_file_is_refused_with_a_clear_message(text: str, error: str) -> None:
    with pytest.raises(ValueError, match=error):
        parse_china_lists(text)


def test_check_reports_a_broken_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    broken = tmp_path / CHINA_PATH.name
    broken.write_text("version = 1\norgs = 5\n", encoding="utf-8")
    monkeypatch.setattr("features.scoring.china.CHINA_PATH", broken)
    load_china_lists.cache_clear()
    try:
        found = checks.check_china_lists(None)
    finally:
        load_china_lists.cache_clear()

    assert [(type(message), message.id) for message in found] == [(Error, "scoring.E001")]


def test_check_passes_on_the_real_file() -> None:
    assert checks.check_china_lists(None) == []
