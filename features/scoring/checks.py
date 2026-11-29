"""Kiểm `china.toml` khi chạy `manage.py check` / mở app: hỏng thì báo (nguyên tắc 7)."""

import tomllib
from collections.abc import Sequence
from typing import Any

from django.apps import AppConfig
from django.core.checks import CheckMessage, Error, register

from features.scoring import china


@register()
def check_china_lists(app_configs: Sequence[AppConfig] | None, **kwargs: Any) -> list[CheckMessage]:
    try:
        china.load_china_lists()
    except (OSError, tomllib.TOMLDecodeError, ValueError) as exc:
        return [
            Error(
                f"Danh sách Trung Quốc {china.CHINA_PATH.name} không đọc được: {exc}",
                hint="Sửa file theo hướng dẫn ở đầu file, rồi tăng `version`.",
                id="scoring.E001",
            )
        ]
    return []
