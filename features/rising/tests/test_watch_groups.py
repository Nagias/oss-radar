"""F-016 gói B: truy vấn theo dõi gắn với nhóm; nhóm tắt thì lượt hằng ngày bỏ qua truy vấn của nó.

Thiết kế 2026-11-29 mục 2.4 / 2.5:
- Truy vấn không gắn nhóm nào thì luôn chạy; gắn nhiều nhóm thì chạy khi còn ít nhất một nhóm bật.
- Không ghi vào `WatchQuery.enabled` (công tắc của người dùng): nghỉ hay chạy tính lúc chạy.
- "Tăng mức quét" nâng mỗi truy vấn của nhóm lên bậc kế tiếp của thang 1 → 50 → 300 → 1.000.
"""

import importlib
import re

import pytest
from django.apps import apps
from django.test import Client
from pytest_django.fixtures import Settings

from features.interests import services as interests
from features.rising import services
from features.rising.models import DailyRun, WatchQuery, WatchQueryGroup
from features.rising.tests.conftest import WATCHED, UseFake, calls_for, some_repos

pytestmark = pytest.mark.django_db

seed = importlib.import_module("features.rising.migrations.0009_seed_watch_query_groups")
A, B, C = WATCHED


@pytest.fixture
def use_fake(use_fake_github: UseFake) -> UseFake:
    return use_fake_github


def tag(watch: WatchQuery, *pairs: tuple[str, str]) -> None:
    services.set_watch_groups(watch, list(pairs))


def run_daily_now() -> DailyRun:
    run = services.prepare_daily_run()
    services.execute_daily_run(run.pk)
    run.refresh_from_db()
    return run


# --- Gắn sẵn 26 truy vấn theo nhãn "Mảng" (bảng ở mục 2.4 của thiết kế) ---------------------------


def test_seed_tags_the_26_suggested_queries_by_their_label() -> None:
    groups = {
        watch.query: sorted(f"{g.axis}:{g.code}" for g in watch.groups.all())
        for watch in WatchQuery.objects.prefetch_related("groups")
    }

    assert len(groups) == 26
    assert groups["topic:ai-agent"] == ["aspects:agent"]
    assert groups["topic:vibe-coding"] == ["aspects:devtools", "audience:developer"]
    assert groups["topic:comfyui"] == ["aspects:image", "audience:creator"]
    assert groups["topic:seo"] == ["audience:marketer"]
    assert groups["topic:solopreneur"] == ["audience:business"]
    assert groups["智能体"] == ["aspects:agent"]
    assert groups["抖音"] == ["aspects:social", "audience:marketer"]
    assert groups["飞书"] == ["aspects:productivity"]
    assert all(groups.values())


def test_seed_skips_queries_already_tagged_and_unknown_labels() -> None:
    mine = WatchQuery.objects.create(label="Của tôi", query="topic:llm", position=99)
    seed.seed_watch_query_groups(apps, None)  # chạy lại không tạo trùng

    assert not WatchQueryGroup.objects.filter(watch_query=mine).exists()
    assert WatchQueryGroup.objects.filter(watch_query__query="topic:ai-agent").count() == 1


# --- Nghỉ hay chạy --------------------------------------------------------------------------------


def test_query_rests_only_when_every_group_of_it_is_off(watch_list: list[WatchQuery]) -> None:
    first, second, third = watch_list
    tag(first, ("audience", "developer"))
    tag(second, ("audience", "developer"), ("audience", "marketer"))
    # third: không gắn nhóm nào → luôn chạy
    interests.set_enabled("audience", "developer", enabled=False)

    assert services.running_watch_ids() == [second.pk, third.pk]
    rows = {row.watch.pk: row for row in services.watch_overview()}
    assert rows[first.pk].resting == "Đang nghỉ vì nhóm Lập trình viên đang tắt"
    assert rows[second.pk].resting is None
    assert list(rows[second.pk].group_names) == ["Lập trình viên", "Marketer"]


def test_daily_run_skips_resting_queries_without_touching_enabled(
    watch_list: list[WatchQuery], use_fake: UseFake
) -> None:
    fake = use_fake(some_repos())
    tag(watch_list[1], ("aspects", "image"))
    interests.set_enabled("aspects", "image", enabled=False)

    run = run_daily_now()

    assert run.status == DailyRun.Status.SUCCEEDED
    assert calls_for(fake, B) == 0
    assert calls_for(fake, A) > 0
    assert calls_for(fake, C) > 0
    assert WatchQuery.objects.get(pk=watch_list[1].pk).enabled is True


# --- Tăng mức quét và ước tính tối đa --------------------------------------------------------


@pytest.mark.parametrize(("before", "after"), [(1, 50), (50, 300), (300, 1000), (1000, 1000)])
def test_next_budget_climbs_the_existing_ladder(before: int, after: int) -> None:
    assert services.next_budget(before) == after


def test_raising_a_group_moves_each_of_its_queries_one_step(
    watch_list: list[WatchQuery],
) -> None:
    first, second, third = watch_list
    WatchQuery.objects.filter(pk=first.pk).update(budget=50)
    WatchQuery.objects.filter(pk=second.pk).update(budget=1000)
    tag(first, ("aspects", "video"))
    tag(second, ("aspects", "video"))
    tag(third, ("aspects", "image"))

    changed = services.raise_group_budget("aspects", "video")

    budgets = dict(WatchQuery.objects.values_list("pk", "budget"))
    assert changed == 1  # truy vấn đã ở 1.000 thì giữ nguyên
    assert (budgets[first.pk], budgets[second.pk], budgets[third.pk]) == (300, 1000, 300)


def test_group_summary_counts_queries_and_extra_calls(watch_list: list[WatchQuery]) -> None:
    first, second, _third = watch_list
    WatchQuery.objects.filter(pk=first.pk).update(budget=50)
    tag(first, ("aspects", "video"))
    tag(second, ("aspects", "video"), ("audience", "creator"))

    summary = services.group_watch_summary()

    video = summary[("aspects", "video")]
    assert (video.queries, video.extra_calls) == (2, 250 + 700)  # 50 → 300, 300 → 1.000
    assert summary[("audience", "creator")].queries == 1
    assert ("audience", "developer") not in summary


def test_max_daily_estimate_adds_running_queries_and_fixed_budgets(
    watch_list: list[WatchQuery], settings: Settings
) -> None:
    settings.GITHUB_TOKEN = "test-token"
    tag(watch_list[0], ("aspects", "image"))
    interests.set_enabled("aspects", "image", enabled=False)

    estimate = services.daily_max_estimate()

    # 2 truy vấn còn chạy, mỗi truy vấn 300 + xác minh 300 + trending 300 + hồ sơ chủ 100 = 1.300.
    assert estimate.calls == 1300
    assert estimate.minutes == 46  # 1.300 lượt, mỗi lượt 2,1 giây = 2.730 giây, làm tròn lên


# --- Trang Theo dõi và form sửa truy vấn ----------------------------------------------------------


def test_edit_form_saves_the_groups(client: Client, watch_list: list[WatchQuery]) -> None:
    watch = watch_list[0]
    data = {
        "label": watch.label,
        "query": watch.query,
        "min_stars": 10,
        "budget": 300,
        "enabled": "on",
        "position": 1,
        "groups": ["audience:marketer", "aspects:ads"],
    }

    response = client.post(f"/rising/watch/{watch.pk}/", data)

    assert response.status_code == 302
    assert sorted(f"{g.axis}:{g.code}" for g in watch.groups.all()) == [
        "aspects:ads",
        "audience:marketer",
    ]
    page = client.get(f"/rising/watch/{watch.pk}/").text
    assert re.search(r'value="audience:marketer"[^>]*checked', page)


def test_edit_form_refuses_unknown_groups(client: Client, watch_list: list[WatchQuery]) -> None:
    watch = watch_list[0]
    data = {
        "label": watch.label,
        "query": watch.query,
        "min_stars": 10,
        "budget": 300,
        "position": 1,
        "groups": ["audience:khong_co"],
    }

    response = client.post(f"/rising/watch/{watch.pk}/", data)

    assert response.status_code == 200
    assert not watch.groups.exists()


def test_watch_page_shows_groups_resting_and_max_estimate(
    client: Client, watch_list: list[WatchQuery]
) -> None:
    tag(watch_list[0], ("aspects", "image"))
    interests.set_enabled("aspects", "image", enabled=False)

    page = client.get("/rising/watch/").text

    assert "Ảnh &amp; thiết kế AI" in page
    assert "Đang nghỉ vì nhóm Ảnh &amp; thiết kế AI đang tắt" in page
    assert "Tối đa mỗi ngày" in page
