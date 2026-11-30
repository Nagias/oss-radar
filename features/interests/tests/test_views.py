"""Trang Mục quan tâm (`/interests/`): công tắc bật / tắt từng nhóm, không cần JavaScript."""

import pytest
from django.test import Client

from features.interests import services
from features.interests.models import DisabledGroup
from tests.html import forms, nav_links

pytestmark = pytest.mark.django_db
URL = "/interests/"


def test_page_lists_both_axes_and_is_the_current_sidebar_item(client: Client) -> None:
    page = client.get(URL).text

    assert "Dành cho ai" in page
    assert "Làm được gì" in page
    assert "Lập trình viên" in page
    current = [link for link in nav_links(page) if link.current]
    assert [link.href for link in current] == [URL]


def test_each_group_has_a_post_form_to_switch_it(client: Client) -> None:
    services.set_enabled("audience", "developer", enabled=False)

    page = client.get(URL).text

    switches = [form for form in forms(page) if form.action == URL and form.method == "post"]
    labels = [button.text for form in switches for button in form.buttons]
    assert "Bật lại" in labels  # nhóm đang tắt
    assert "Tắt" in labels
    assert "Đang tắt" in page


def test_switching_off_then_on_redirects_back(client: Client) -> None:
    response = client.post(URL, {"axis": "audience", "code": "developer", "enabled": "off"})

    assert (response.status_code, response["Location"]) == (302, URL)
    assert services.profile().is_disabled("audience", "developer")

    client.post(URL, {"axis": "audience", "code": "developer", "enabled": "on"})

    assert not services.profile().is_disabled("audience", "developer")


@pytest.mark.parametrize(
    "data",
    [
        {"axis": "aspects", "code": "khac", "enabled": "off"},
        {"axis": "audience", "code": "khong_co", "enabled": "off"},
        {"axis": "audience", "code": "developer", "enabled": "co_le"},
    ],
)
def test_bad_switch_is_refused_with_a_message(client: Client, data: dict[str, str]) -> None:
    response = client.post(URL, data)

    assert response.status_code == 400
    assert 'role="alert"' in response.text
    assert DisabledGroup.objects.count() == 0


def test_page_says_what_turning_off_does(client: Client) -> None:
    page = client.get(URL).text

    assert "không xoá dữ liệu" in page
    assert "Khác" in page
