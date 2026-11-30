"""Nghiệp vụ Hồ sơ quan tâm (F-016, gói A): bật / tắt nhóm phân loại. Tính năng khác chỉ gọi ở đây.

- Bộ nhóm gốc vẫn là `categories.toml` (qua `taxonomy.load_taxonomy`, cũng là thứ gửi AI): hồ sơ
  chỉ ghi nhóm nào đang tắt, không đổi `version`, không làm nhãn AI bị coi là cũ (thiết kế 2.2).
- Tắt nhóm không xoá dữ liệu. Repo bị ẩn khi, TRONG LỚP của nhóm đã tắt, mọi nhãn của nó đều thuộc
  nhóm đã tắt; repo không có nhãn ở lớp đó luôn hiện (thiết kế mục 2.3).
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from django.db import transaction
from django.db.models import QuerySet

from features.interests.models import DisabledGroup
from features.taxonomy import services as taxonomy
from features.taxonomy.categories import AXES, OTHER, Axis, Category

KEEP_ON = frozenset({OTHER})  # nhóm "Khác": bắt buộc có, chỉ AI gắn → không cho tắt


@dataclass(frozen=True, slots=True)
class Profile:
    """Hồ sơ quan tâm đang dùng: các cặp (lớp, mã nhóm) đang tắt."""

    disabled: frozenset[tuple[str, str]]

    def disabled_codes(self, axis: str) -> tuple[str, ...]:
        return tuple(sorted(code for disabled_axis, code in self.disabled if disabled_axis == axis))

    def is_disabled(self, axis: str, code: str) -> bool:
        return (axis, code) in self.disabled


@dataclass(frozen=True, slots=True)
class GroupRow:
    """Một dòng của trang Mục quan tâm."""

    axis: Axis
    category: Category
    enabled: bool
    repo_count: int  # số repo đang có nhãn này
    hidden_count: int  # số repo chỉ có nhãn này ở lớp của nó: tắt nhóm này thì chúng bị ẩn

    @property
    def can_disable(self) -> bool:
        return self.category.code not in KEEP_ON

    @property
    def is_custom(self) -> bool:
        return taxonomy.is_custom_code(self.category.code)


def profile() -> Profile:
    """Đọc hồ sơ (một câu truy vấn). Không giữ bộ nhớ đệm: luồng nền thấy ngay thay đổi."""
    return Profile(disabled=frozenset(DisabledGroup.objects.values_list("axis", "code")))


def set_enabled(axis: str, code: str, *, enabled: bool) -> None:
    """Bật / tắt một nhóm của bộ nhóm hiện hành. Mã lạ, lớp lạ, nhóm "Khác" → `ValueError`."""
    typed_axis = next((known for known in AXES if known == axis), None)
    if typed_axis is None:
        raise ValueError(f"Không có lớp «{axis}» (chỉ có: {', '.join(AXES)}).")
    if code not in taxonomy.all_groups().codes(typed_axis):
        raise ValueError(f"Nhóm «{code}» không có trong bộ nhóm của lớp «{axis}».")
    if enabled:
        DisabledGroup.objects.filter(axis=axis, code=code).delete()
        return
    if code in KEEP_ON:
        raise ValueError('Không tắt được nhóm "Khác": nhóm này bắt buộc có trong bộ nhóm.')
    DisabledGroup.objects.get_or_create(axis=axis, code=code)


def delete_custom_group(code: str) -> None:
    """Xoá nhóm riêng (F-016 gói C) cùng nhãn của nó, và bỏ trạng thái tắt của nhóm nếu có."""
    with transaction.atomic():
        DisabledGroup.objects.filter(code=code).delete()
        taxonomy.delete_custom_group(code)


def group_rows() -> list[GroupRow]:
    """Mọi nhóm của hai lớp theo thứ tự bộ nhóm, kèm trạng thái và số repo.

    Số câu truy vấn cố định, không theo số nhóm.
    """
    groups = taxonomy.all_groups()
    current = profile()
    counts = taxonomy.label_counts()
    only = taxonomy.single_label_counts()
    return [
        GroupRow(
            axis=axis,
            category=category,
            enabled=not current.is_disabled(axis, category.code),
            repo_count=counts.get(category.code, 0),
            hidden_count=only.get((axis, category.code), 0),
        )
        for axis in AXES
        for category in groups.of(axis)
    ]


def hidden_repository_ids(
    *, keep: Mapping[str, Iterable[str]] | None = None
) -> list[QuerySet[Any, int]]:
    """Các truy vấn con (mỗi lớp có nhóm tắt một cái): id repo bị ẩn vì chỉ thuộc nhóm đã tắt.

    `keep`: mã nhóm đang được chọn rõ trong bộ lọc, theo lớp — các nhóm này không gây ẩn. Dùng làm
    `exclude(pk__in=…)`; chạy trong CSDL, không thêm câu truy vấn theo số dòng.
    """
    keep = keep or {}
    subqueries: list[QuerySet[Any, int]] = []
    for axis in AXES:
        codes = DisabledGroup.objects.filter(axis=axis).exclude(code__in=list(keep.get(axis, ())))
        subqueries.append(
            taxonomy.repository_ids_only_labelled(axis, codes.values_list("code", flat=True))
        )
    return subqueries
