"""F-016 gói A: repo chỉ thuộc nhóm đã tắt bị ẩn ở trang Khám phá, xét theo TỪNG lớp, có nút hiện.

Luật (thiết kế 2026-11-29, mục 2.3): repo bị ẩn khi, trong lớp của nhóm đã tắt, mọi nhãn của nó
đều thuộc nhóm đã tắt. Repo không có nhãn nào ở lớp đó thì luôn hiện. Nhóm đang được chọn rõ trong
bộ lọc thì không gây ẩn.
"""

from dataclasses import replace
from datetime import date
from typing import Any

import pytest
from django.test import Client
from django.utils import timezone

from features.browse import services
from features.browse.filters import BrowseFilters, canonical_query
from features.browse.tests.conftest import add_repo, label
from features.catalog.models import Repository
from features.interests import services as interests
from features.rising.models import DailyRun, RisingCheck

pytestmark = pytest.mark.django_db

ALL = BrowseFilters(tab="all")
TRENDING = BrowseFilters(tab="trending")
WINDOW_END = date(2026, 11, 23)


def trending(run: DailyRun, repo: Repository, gain: int) -> None:
    RisingCheck.objects.create(
        daily_run=run,
        repository=repo,
        stars=repo.stars,
        pool=RisingCheck.Pool.TRENDING,
        source=RisingCheck.Source.HISTORY,
        gain_1d=gain // 7,
        gain_7d=gain,
        gain_14d=gain * 2,
        gain_30d=gain * 3,
        series=[gain // 7] * 30,
        window_end=WINDOW_END,
        is_trending=True,
    )


def mix() -> None:
    """Repo 1 chỉ "Lập trình viên"; repo 2 "Lập trình viên" + "Marketer"; repo 3 chỉ có nhãn
    "Làm được gì"; repo 4 chưa phân loại. Cả bốn đều trending (repo 1 nhiều star nhất)."""
    run = DailyRun.objects.create(
        day=timezone.localdate(),
        status=DailyRun.Status.SUCCEEDED,
        step=DailyRun.Step.REPORT,
        window_end=WINDOW_END,
        trending_budget=300,
    )
    repos = [add_repo(github_id, stars=10_000 - github_id) for github_id in range(1, 5)]
    label(repos[0], audience=("developer",), aspects=("devtools",))
    label(repos[1], audience=("developer", "marketer"), aspects=("ads",))
    label(repos[2], aspects=("video",))
    for repo in repos:
        trending(run, repo, 500)


def ids(filters: BrowseFilters) -> list[int]:
    page = services.explore(replace(filters, sort="stars"))
    rows = page.report_rows if filters.tab != "all" else page.all_rows
    return [row.repository.github_id for row in rows]


@pytest.mark.parametrize("tab", [ALL, TRENDING])
def test_repo_only_in_a_disabled_group_is_hidden_per_axis(tab: BrowseFilters) -> None:
    mix()
    assert ids(tab) == [1, 2, 3, 4]

    interests.set_enabled("audience", "developer", enabled=False)

    assert ids(tab) == [2, 3, 4]
    assert services.explore(tab).disabled_hidden_count == 1


def test_disabling_every_group_of_a_repo_on_one_axis_hides_it() -> None:
    mix()
    interests.set_enabled("audience", "developer", enabled=False)
    interests.set_enabled("audience", "marketer", enabled=False)

    assert ids(ALL) == [3, 4]  # không có nhãn "Dành cho ai" / chưa phân loại: luôn hiện


def test_aspect_axis_is_checked_on_its_own() -> None:
    mix()
    interests.set_enabled("aspects", "video", enabled=False)

    assert ids(ALL) == [1, 2, 4]


@pytest.mark.parametrize("tab", [ALL, TRENDING])
def test_show_disabled_brings_them_back(tab: BrowseFilters) -> None:
    mix()
    interests.set_enabled("audience", "developer", enabled=False)

    page = services.explore(replace(tab, show_disabled=True))

    assert page.disabled_hidden_count == 0
    assert ids(replace(tab, show_disabled=True)) == [1, 2, 3, 4]


def test_a_group_picked_in_the_filter_is_not_hidden() -> None:
    mix()
    interests.set_enabled("audience", "developer", enabled=False)

    assert ids(replace(ALL, audience=("developer",))) == [1, 2]


def test_saved_view_with_a_disabled_group_keeps_every_code() -> None:
    interests.set_enabled("audience", "developer", enabled=False)

    filters = services.filters_from_query("tab=all&audience=developer&audience=marketer")

    assert filters.audience == ("developer", "marketer")
    assert canonical_query(filters) == "tab=all&audience=developer&audience=marketer"


def test_show_disabled_is_written_last_and_only_when_on() -> None:
    assert canonical_query(BrowseFilters(tab="all", window=14)) == "tab=all&window=14"
    assert canonical_query(BrowseFilters(tab="all", window=14, show_disabled=True)) == (
        "tab=all&window=14&show_disabled=on"
    )
    chips = services.active_chips(BrowseFilters(tab="all", show_disabled=True))
    assert [(chip.label, chip.remove_url) for chip in chips] == [
        ("Hiện cả repo của nhóm đã tắt", "/?tab=all")
    ]


def test_counts_beside_groups_follow_the_hidden_list() -> None:
    mix()
    interests.set_enabled("audience", "developer", enabled=False)

    counts = services.explore(ALL).counts

    assert (counts["developer"], counts["marketer"]) == (1, 1)  # chỉ repo 2 còn hiện


def test_page_hides_disabled_checkboxes_and_offers_to_show(client: Client) -> None:
    mix()
    interests.set_enabled("audience", "developer", enabled=False)

    page = client.get("/", {"tab": "all"}).text
    picked = client.get("/", {"tab": "all", "audience": "developer"}).text

    assert 'name="audience" value="developer"' not in page
    assert 'name="audience" value="marketer"' in page
    assert "Đã ẩn 1 repo chỉ thuộc nhóm bạn đã tắt" in page
    assert 'href="/?tab=all&amp;show_disabled=on"' in page
    assert 'href="/interests/"' in page
    # Nhóm đã tắt mà đang được chọn (vd từ góc nhìn đã lưu) vẫn hiện ô tick, có ghi chú.
    assert 'name="audience" value="developer" checked' in picked
    assert "(đang tắt)" in picked


@pytest.mark.parametrize("tab", ["trending", "all"])
def test_query_count_with_disabled_groups_does_not_grow_with_rows(
    client: Client, django_assert_max_num_queries: Any, tab: str
) -> None:
    mix()
    interests.set_enabled("audience", "developer", enabled=False)
    with django_assert_max_num_queries(45) as few:
        client.get("/", {"tab": tab})
    run = DailyRun.objects.get()
    for github_id in range(5, 40):
        repo = add_repo(github_id, stars=5_000)
        label(repo, audience=("developer",))
        trending(run, repo, 400)

    with django_assert_max_num_queries(len(few.captured_queries)):
        client.get("/", {"tab": tab})
