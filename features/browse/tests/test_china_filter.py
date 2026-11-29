"""Ô lọc "Chỉ repo Trung Quốc" và nhãn Trung Quốc / Tiếng Trung trên mỗi dòng (gói 3, F-004)."""

from dataclasses import replace
from datetime import date
from typing import Any

import pytest
from django.test import Client
from django.utils import timezone

from features.browse import services
from features.browse.filters import BrowseFilters, canonical_query
from features.browse.tests.conftest import add_repo
from features.catalog.models import Repository
from features.rising.models import DailyRun, RisingCheck
from features.scoring import services as scoring

pytestmark = pytest.mark.django_db

WINDOW_END = date(2026, 11, 23)


def report() -> DailyRun:
    return DailyRun.objects.create(
        day=timezone.localdate(),
        status=DailyRun.Status.SUCCEEDED,
        step=DailyRun.Step.REPORT,
        window_end=WINDOW_END,
        trending_budget=300,
    )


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
    """Repo 1 mô tả tiếng Trung, repo 2 chủ đề douyin, repo 3 quốc tế; cả ba đều trending."""
    run = report()
    trending(run, add_repo(1, stars=5_000, description="大模型 一键生成短视频"), 900)
    trending(run, add_repo(2, stars=6_000, topics=("douyin",)), 800)
    trending(run, add_repo(3, stars=7_000, description="An agent framework"), 700)
    scoring.refresh_scores()


def ids(filters: BrowseFilters) -> list[int]:
    page = services.explore(filters)
    rows = page.report_rows if filters.tab != "all" else page.all_rows
    return [row.repository.github_id for row in rows]


@pytest.mark.parametrize("tab", ["trending", "all"])
def test_china_filter_keeps_both_levels_on_every_tab(tab: str) -> None:
    mix()
    filters = BrowseFilters(tab=tab, sort="stars")

    assert ids(filters) == [3, 2, 1]
    assert ids(replace(filters, china=True)) == [2, 1]


def test_repo_without_stored_level_is_not_in_the_china_filter() -> None:
    mix()
    add_repo(4, stars=9_000, description="新的仓库")  # vào kho sau lần tính điểm lưu sẵn

    assert 4 not in ids(BrowseFilters(tab="all", china=True))


def test_china_flag_is_written_only_when_on_so_saved_views_keep_their_query() -> None:
    assert canonical_query(BrowseFilters(tab="all")) == "tab=all"
    assert canonical_query(BrowseFilters(tab="all", show_suspicious=True, china=True)) == (
        "tab=all&show_suspicious=on&china=on"
    )
    assert services.filters_from_query("china=on").china is True


def test_china_chip_and_more_filters() -> None:
    filters = BrowseFilters(tab="all", china=True)

    chips = services.active_chips(filters)

    assert [(chip.label, chip.remove_url) for chip in chips] == [
        ("Chỉ repo Trung Quốc", "/?tab=all")
    ]
    assert services.has_more_filters(filters)


def test_rows_show_the_level_with_its_reasons(client: Client) -> None:
    mix()

    page = client.get("/", {"tab": "all"}).text

    assert 'title="mô tả có chữ Hán">Tiếng Trung</span>' in page
    assert 'title="chủ đề nền tảng Trung Quốc: douyin">Trung Quốc</span>' in page
    assert page.count('class="badge badge-china"') == 2
    trending_page = client.get("/").text
    assert trending_page.count('class="badge badge-china"') == 2


def test_page_offers_the_china_checkbox(client: Client) -> None:
    mix()

    page = client.get("/", {"tab": "all", "china": "on"}).text

    assert '<input type="checkbox" name="china" checked>' in page
    assert "Chỉ repo Trung Quốc" in page


@pytest.mark.parametrize("tab", ["trending", "all"])
def test_query_count_with_the_china_filter_does_not_grow_with_rows(
    client: Client, django_assert_max_num_queries: Any, tab: str
) -> None:
    run = report()
    for github_id in range(1, 4):
        trending(run, add_repo(github_id, stars=5_000, description="大模型"), 500)
    scoring.refresh_scores()
    with django_assert_max_num_queries(40) as few:
        client.get("/", {"tab": tab, "china": "on"})
    for github_id in range(4, 40):
        trending(run, add_repo(github_id, stars=5_000, description="大模型"), 500)
    scoring.refresh_scores()

    with django_assert_max_num_queries(len(few.captured_queries)):
        client.get("/", {"tab": tab, "china": "on"})
