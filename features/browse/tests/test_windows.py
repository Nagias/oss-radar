"""Mốc so sánh 7 / 14 / 30 ngày ở trang Khám phá: chỉ đổi cách xem và sắp, không đổi luật chọn."""

from dataclasses import replace
from datetime import date, timedelta
from typing import Any

import pytest
from django.test import Client
from django.utils import timezone

from features.browse import services
from features.browse.filters import BrowseFilters, canonical_query
from features.browse.tests.conftest import add_repo
from features.catalog.models import Repository
from features.rising.models import DailyRun, RisingCheck

pytestmark = pytest.mark.django_db

TRENDING = BrowseFilters(tab="trending")
RISING = BrowseFilters(tab="rising")
ALL = BrowseFilters(tab="all")
WINDOW_END = date(2026, 11, 23)


def report() -> DailyRun:
    return DailyRun.objects.create(
        day=timezone.localdate(),
        status=DailyRun.Status.SUCCEEDED,
        step=DailyRun.Step.REPORT,
        window_end=WINDOW_END,
        trending_budget=300,
    )


def check(
    run: DailyRun, repo: Repository, *, gains: tuple[int, int, int], rising: bool = False
) -> RisingCheck:
    """Dòng đã xác minh với số tăng (7, 14, 30 ngày) cho trước."""
    gain_7d, gain_14d, gain_30d = gains
    return RisingCheck.objects.create(
        daily_run=run,
        repository=repo,
        stars=repo.stars,
        pool=RisingCheck.Pool.RISING if repo.stars < 1000 else RisingCheck.Pool.TRENDING,
        source=RisingCheck.Source.HISTORY,
        gain_1d=gain_7d // 7,
        gain_7d=gain_7d,
        gain_14d=gain_14d,
        gain_30d=gain_30d,
        series=[gain_7d // 7] * 30,
        window_end=WINDOW_END,
        is_trending=not rising,
        is_rising=rising,
    )


def ids(filters: BrowseFilters) -> list[int]:
    page = services.explore(filters)
    rows = page.report_rows if filters.tab != "all" else page.all_rows
    return [row.repository.github_id for row in rows]


def bursty_and_steady() -> None:
    """Repo 1 bùng lên tuần này; repo 2 tăng đều cả tháng nên thắng ở mốc 14 và 30 ngày."""
    run = report()
    check(run, add_repo(1, stars=20_000), gains=(900, 950, 1_000))
    check(run, add_repo(2, stars=20_000), gains=(500, 1_200, 3_000))


# --- Sắp theo mốc ------------------------------------------------------------------------------


@pytest.mark.parametrize(("window", "expected"), [(7, [1, 2]), (14, [2, 1]), (30, [2, 1])])
def test_trending_gain_sort_follows_the_window(window: int, expected: list[int]) -> None:
    bursty_and_steady()

    assert ids(replace(TRENDING, window=window)) == expected


def test_percent_sort_follows_the_window() -> None:
    run = report()
    # Repo 1: +10% trong 7 ngày (1.000 → 1.100) nhưng chỉ +10% trong 30 ngày.
    check(run, add_repo(1, stars=1_100), gains=(100, 100, 100))
    # Repo 2: +5% trong 7 ngày nhưng +50% trong 30 ngày (2.000 → 3.000).
    check(run, add_repo(2, stars=3_000), gains=(150, 400, 1_000))

    assert ids(replace(TRENDING, sort="percent")) == [1, 2]
    assert ids(replace(TRENDING, sort="percent", window=30)) == [2, 1]

    rows = services.explore(replace(TRENDING, sort="percent", window=30)).report_rows
    assert [row.window_gain for row in rows] == [1_000, 100]
    assert rows[0].window_percent == pytest.approx(50.0)


def test_rising_tab_gain_sort_follows_the_window() -> None:
    run = report()
    check(run, add_repo(1, stars=500), gains=(90, 95, 100), rising=True)
    check(run, add_repo(2, stars=500), gains=(60, 200, 400), rising=True)

    assert ids(replace(RISING, sort="gain")) == [1, 2]
    assert ids(replace(RISING, sort="gain", window=14)) == [2, 1]


def test_whole_catalog_shows_and_sorts_by_the_window() -> None:
    bursty_and_steady()
    add_repo(3, stars=90_000)  # chưa từng xác minh: không có số tăng, xếp cuối

    page = services.explore(replace(ALL, sort="gain", window=30))

    assert [row.repository.github_id for row in page.all_rows] == [2, 1, 3]
    assert [row.gain for row in page.all_rows] == [3_000, 1_000, None]


def test_selection_rule_stays_seven_days() -> None:
    # Repo tăng mạnh ở mốc 30 ngày mà không đạt luật 7 ngày thì vẫn không có mặt.
    run = report()
    check(run, add_repo(1, stars=20_000), gains=(900, 950, 1_000))
    RisingCheck.objects.create(
        daily_run=run,
        repository=add_repo(2, stars=20_000),
        stars=20_000,
        pool=RisingCheck.Pool.TRENDING,
        source=RisingCheck.Source.HISTORY,
        gain_7d=50,
        gain_14d=900,
        gain_30d=5_000,
        series=[0] * 30,
        window_end=WINDOW_END,
        is_trending=False,
    )

    assert ids(replace(TRENDING, window=30)) == [1]


def test_report_window_start_follows_the_window() -> None:
    bursty_and_steady()

    assert services.explore(TRENDING).window_start == WINDOW_END - timedelta(days=6)
    assert services.explore(replace(TRENDING, window=14)).window_start == WINDOW_END - timedelta(
        days=13
    )
    assert services.explore(replace(TRENDING, window=30)).window_start == WINDOW_END - timedelta(
        days=29
    )


# --- Địa chỉ, góc nhìn, chip -------------------------------------------------------------------


def test_default_window_is_not_written_so_saved_views_keep_their_query() -> None:
    assert canonical_query(BrowseFilters(window=7)) == ""
    assert canonical_query(BrowseFilters(tab="all", sort="forks", window=14)) == (
        "tab=all&sort=forks&window=14"
    )


def test_saved_query_reads_the_window_back() -> None:
    back = services.filters_from_query("tab=rising&window=30")

    assert back.window == 30


@pytest.mark.parametrize("raw", ["10", "abc", "0"])
def test_unknown_window_falls_back_to_seven(raw: str) -> None:
    assert services.filters_from_query(f"window={raw}").window == 7


def test_window_chip_and_tab_links_keep_the_window() -> None:
    filters = replace(TRENDING, window=14)

    chips = services.active_chips(filters)
    links = {link.key: link.url for link in services.tab_links(filters)}

    assert [(chip.label, chip.remove_url) for chip in chips] == [("So sánh 14 ngày", "/")]
    assert links["all"] == "/?tab=all&window=14"


def test_page_windows_match_the_growth_module() -> None:
    # `browse.filters` là hàm thuần nên giữ bản sao của danh sách mốc: hai nơi phải khớp nhau.
    from features.browse import filters
    from features.rising import services as rising

    assert filters.WINDOWS == rising.WINDOWS
    assert filters.DEFAULT_WINDOW == rising.WINDOW_DAYS


def test_sort_labels_name_the_window() -> None:
    labels = services.sort_choices(replace(TRENDING, window=30))

    assert labels["gain"] == "Tăng 30 ngày"
    assert labels["percent"] == "% tăng 30 ngày"
    assert labels["stars"] == "Nhiều star"


# --- Trang -------------------------------------------------------------------------------------


def test_page_offers_the_window_and_says_the_list_is_still_chosen_by_seven_days(
    client: Client,
) -> None:
    bursty_and_steady()

    default = client.get("/").text
    page = client.get("/", {"window": "14"}).text

    assert '<option value="14" selected>14 ngày</option>' in page
    assert '<option value="7" selected>7 ngày</option>' in default
    assert "+14 ngày" in page
    assert "Danh sách vẫn chọn theo luật 7 ngày; đang so sánh và sắp theo 14 ngày." in page
    assert "Danh sách vẫn chọn theo luật 7 ngày" not in default


def test_whole_catalog_column_names_the_window(client: Client) -> None:
    bursty_and_steady()

    page = client.get("/", {"tab": "all", "window": "30"}).text

    assert '<th class="num">+30 ngày</th>' in page
    assert "+3.000" in page


@pytest.mark.parametrize("tab", ["trending", "rising", "all"])
def test_query_count_with_a_window_does_not_grow_with_rows(
    client: Client, django_assert_max_num_queries: Any, tab: str
) -> None:
    run = report()
    for github_id in range(1, 4):
        check(run, add_repo(github_id, stars=800), gains=(300, 500, 900), rising=True)
    with django_assert_max_num_queries(40) as few:
        client.get("/", {"tab": tab, "window": "30"})
    for github_id in range(4, 40):
        check(run, add_repo(github_id, stars=800), gains=(300, 500, 900), rising=True)

    with django_assert_max_num_queries(len(few.captured_queries)):
        client.get("/", {"tab": tab, "window": "30"})
