"""Thanh Góc nhìn đã lưu nằm trong thẻ lọc của trang Khám phá, không nằm ở thanh bên."""

import pytest
from django.test import Client

from features.browse.models import SavedView
from tests.html import nav_links

pytestmark = pytest.mark.django_db

SAVED_VIEWS_LABEL = "Góc nhìn đã lưu"


def views_in(page: str) -> list[tuple[str, bool]]:
    return [(link.text, link.current) for link in nav_links(page, label=SAVED_VIEWS_LABEL)]


def test_explore_lists_saved_views_inside_main_and_not_in_sidebar(client: Client) -> None:
    SavedView.objects.create(name="SEO", query="tab=all&q=seo", position=2)
    SavedView.objects.create(name="Video", query="tab=rising&aspects=video", position=1)

    explore_page = client.get("/").text
    sidebar_html = explore_page.split('<aside class="sidebar"', 1)[1].split("</aside>", 1)[0]
    main_html = explore_page.split("</aside>", 1)[1]
    assert "Góc nhìn" not in sidebar_html
    assert "Góc nhìn" in main_html
    assert [text for text, _ in views_in(explore_page)] == ["Video", "SEO", "Quản lý"]

    for path in ("/scan/", "/rising/watch/", "/interests/", "/views/"):
        other_page = client.get(path).text
        other_sidebar = other_page.split('<aside class="sidebar"', 1)[1].split("</aside>", 1)[0]
        assert "Góc nhìn" not in other_sidebar
        assert views_in(other_page) == []


def test_open_view_is_marked_by_its_id_even_after_filters_change(client: Client) -> None:
    video = SavedView.objects.create(name="Video", query="tab=rising&aspects=video")
    SavedView.objects.create(name="SEO", query="tab=all&q=seo")

    page = client.get("/", {"tab": "rising", "q": "khac", "view": str(video.pk)}).text

    assert views_in(page) == [("Video", True), ("SEO", False), ("Quản lý", False)]


def test_filters_equal_to_a_view_mark_it_without_an_id(client: Client) -> None:
    SavedView.objects.create(name="SEO", query="tab=all&q=seo")

    same = client.get("/", {"q": "seo", "tab": "all", "page": "2"}).text
    other = client.get("/", {"q": "seo"}).text

    assert views_in(same) == [("SEO", True), ("Quản lý", False)]
    assert views_in(other) == [("SEO", False), ("Quản lý", False)]


def test_saved_view_links_open_the_view_with_its_id(client: Client) -> None:
    view = SavedView.objects.create(name="SEO", query="tab=all&q=seo")

    [link, _manage] = nav_links(client.get("/").text, label=SAVED_VIEWS_LABEL)

    assert link.href == f"/?tab=all&q=seo&view={view.pk}"


def test_scan_limited_page_marks_no_view(client: Client) -> None:
    SavedView.objects.create(name="Toàn kho", query="tab=all")

    page = client.get("/", {"tab": "all", "scan": "5"}).text

    assert views_in(page) == [("Toàn kho", False), ("Quản lý", False)]


def test_views_manage_page_has_back_link_to_explore(client: Client) -> None:
    page = client.get("/views/").text

    assert '<a href="/">' in page
    assert "Quay lại Khám phá" in page
