"""F-016 gói B: truy vấn theo dõi gắn với nhóm phân loại; nhóm tắt thì truy vấn của nó nghỉ.

Thiết kế `docs/designs/2026-11-29-f016-ho-so-quan-tam.md` mục 2.4 / 2.5:
- Truy vấn không gắn nhóm nào luôn chạy; gắn nhóm thì chạy khi còn ít nhất một nhóm đang bật.
- Không ghi vào `WatchQuery.enabled` (công tắc của người dùng): nghỉ hay chạy tính lúc chạy.
- "Tăng mức quét" nâng mỗi truy vấn của nhóm lên bậc kế tiếp của thang mức quét có sẵn.
- Ước tính "tối đa" = tổng mức quét của truy vấn sẽ chạy + ngân sách cố định (xác minh, trending, hồ
  sơ chủ repo), nhân nhịp giãn của GitHub. Mức quét chỉ là trần: thường dùng ít hơn.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

from django.conf import settings
from django.db import transaction

from features.discovery import services as discovery
from features.interests import services as interests
from features.rising._common import _owner_budget, _trending_budget, _verify_budget
from features.rising.models import WatchQuery, WatchQueryGroup
from features.taxonomy.categories import AXES
from features.taxonomy.services import load_taxonomy
from integrations.github.pacing import MIN_INTERVAL_ANONYMOUS, MIN_INTERVAL_WITH_TOKEN

LADDER = tuple(sorted(budget for budget, _label in discovery.BUDGET_CHOICES))  # 1, 50, 300, 1.000
RESTING_NOTE = "Đang nghỉ vì nhóm {names} đang tắt"


@dataclass(frozen=True, slots=True)
class GroupWatch:
    """Truy vấn theo dõi của một nhóm: số truy vấn, và số lượt gọi tối đa thêm nếu tăng mức."""

    queries: int
    extra_calls: int  # chỉ tính truy vấn đang bật
    extra_minutes: int


@dataclass(frozen=True, slots=True)
class MaxEstimate:
    calls: int
    minutes: int
    has_token: bool


def next_budget(budget: int) -> int:
    """Bậc kế tiếp của thang mức quét; đã ở bậc cao nhất thì giữ nguyên."""
    return next((step for step in LADDER if step > budget), max(budget, LADDER[-1]))


def group_pairs(watch: WatchQuery) -> list[tuple[str, str]]:
    return [(group.axis, group.code) for group in watch.groups.all()]


def set_watch_groups(watch: WatchQuery, pairs: Sequence[tuple[str, str]]) -> None:
    """Đặt lại nhóm của một truy vấn. Mã lạ hoặc lớp lạ → `ValueError` (form đã kiểm trước)."""
    taxonomy = load_taxonomy()
    for axis, code in pairs:
        typed = next((known for known in AXES if known == axis), None)
        if typed is None or code not in taxonomy.codes(typed):
            raise ValueError(f"Nhóm «{axis}:{code}» không có trong bộ nhóm.")
    with transaction.atomic():
        WatchQueryGroup.objects.filter(watch_query=watch).delete()
        WatchQueryGroup.objects.bulk_create(
            [WatchQueryGroup(watch_query=watch, axis=axis, code=code) for axis, code in set(pairs)]
        )


def resting_note(pairs: Sequence[tuple[str, str]], profile: interests.Profile) -> str | None:
    """Lý do truy vấn đang nghỉ; `None` = chạy (không gắn nhóm, hoặc còn nhóm đang bật)."""
    if not pairs or any(not profile.is_disabled(axis, code) for axis, code in pairs):
        return None
    taxonomy = load_taxonomy()
    names = ", ".join(taxonomy.name_of(code) or code for _axis, code in sorted(pairs))
    return RESTING_NOTE.format(names=names)


def running_watch_ids() -> list[int]:
    """Truy vấn sẽ chạy trong lượt hằng ngày: đang bật và không nghỉ, theo thứ tự danh sách."""
    profile = interests.profile()
    watches = WatchQuery.objects.filter(enabled=True).prefetch_related("groups")
    return [w.pk for w in watches if resting_note(group_pairs(w), profile) is None]


def group_watch_summary() -> dict[tuple[str, str], GroupWatch]:
    """Theo (lớp, mã nhóm): số truy vấn gắn nhóm đó và số lượt gọi tối đa thêm nếu tăng mức."""
    seconds = _seconds_per_call()
    counts: dict[tuple[str, str], int] = {}
    extra: dict[tuple[str, str], int] = {}
    for group in WatchQueryGroup.objects.select_related("watch_query"):
        key = (group.axis, group.code)
        watch = group.watch_query
        counts[key] = counts.get(key, 0) + 1
        if watch.enabled:
            extra[key] = extra.get(key, 0) + next_budget(watch.budget) - watch.budget
    return {
        key: GroupWatch(
            queries=count,
            extra_calls=extra.get(key, 0),
            extra_minutes=_minutes(extra.get(key, 0), seconds),
        )
        for key, count in counts.items()
    }


def raise_group_budget(axis: str, code: str) -> int:
    """Nâng mỗi truy vấn của nhóm lên bậc kế tiếp; trả số truy vấn đã đổi mức.

    Nhóm không có truy vấn nào → `ValueError` (trang báo lỗi thay vì im lặng không làm gì).
    """
    watches = list(WatchQuery.objects.filter(groups__axis=axis, groups__code=code).distinct())
    if not watches:
        raise ValueError("Nhóm này chưa có truy vấn theo dõi nào — thêm ở trang Theo dõi.")
    changed = 0
    with transaction.atomic():
        for watch in watches:
            higher = next_budget(watch.budget)
            if higher != watch.budget:
                WatchQuery.objects.filter(pk=watch.pk).update(budget=higher)
                changed += 1
    return changed


def daily_max_estimate() -> MaxEstimate:
    """Số lượt gọi GitHub TỐI ĐA một ngày với danh sách theo dõi và nhóm đang bật hiện tại."""
    ids = running_watch_ids()
    scans = sum(WatchQuery.objects.filter(pk__in=ids).values_list("budget", flat=True))
    calls = scans + _verify_budget() + _trending_budget() + _owner_budget()
    return MaxEstimate(
        calls=calls,
        minutes=_minutes(calls, _seconds_per_call()),
        has_token=bool(settings.GITHUB_TOKEN),
    )


def _seconds_per_call() -> float:
    return MIN_INTERVAL_WITH_TOKEN if settings.GITHUB_TOKEN else MIN_INTERVAL_ANONYMOUS


def _minutes(calls: int, seconds: float) -> int:
    # Làm tròn giây trước khi chia (như `daily_estimate`): tránh sai số của số thực.
    return math.ceil(round(calls * seconds) / 60)
