"""Danh sách để đánh dấu repo Trung Quốc: đọc `china.toml` và kiểm chặt (file do người sửa tay)."""

import functools
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CHINA_PATH = Path(__file__).with_name("china.toml")
_KEYS = {"version", "orgs", "topics"}


@dataclass(frozen=True, slots=True)
class ChinaLists:
    version: int
    orgs: frozenset[str]  # tài khoản GitHub viết thường
    topics: frozenset[str]  # chủ đề GitHub viết thường


@functools.cache
def load_china_lists() -> ChinaLists:
    """Đọc một lần mỗi lần mở app (sửa file thì khởi động lại app)."""
    return parse_china_lists(CHINA_PATH.read_text(encoding="utf-8"))


def parse_china_lists(text: str) -> ChinaLists:
    data = tomllib.loads(text)
    unknown = set(data) - _KEYS
    if unknown:
        raise ValueError(f"Khoá lạ trong file: {', '.join(sorted(unknown))}")
    version = data.get("version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise ValueError("Thiếu `version` (số nguyên từ 1)")
    return ChinaLists(version=version, orgs=_names(data, "orgs"), topics=_names(data, "topics"))


def _names(data: dict[str, Any], key: str) -> frozenset[str]:
    values = data.get(key)
    if not isinstance(values, list):
        raise ValueError(f"`{key}` phải là danh sách chuỗi")
    seen: set[str] = set()
    for value in values:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"`{key}` có mục trống hoặc không phải chuỗi")
        if value != value.strip().lower():
            raise ValueError(f"`{key}`: «{value}» phải viết chữ thường, không có dấu cách thừa")
        if value in seen:
            raise ValueError(f"`{key}`: «{value}» bị trùng")
        seen.add(value)
    return frozenset(seen)
