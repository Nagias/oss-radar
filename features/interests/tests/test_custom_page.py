"""Trang Mục quan tâm, gói C: thêm nhóm riêng (có xem trước), xoá, tắt như nhóm gốc."""

import pytest
from django.test import Client
from django.utils import timezone

from features.catalog.services import upsert_repositories
from features.interests import services as interests
from features.taxonomy import services as taxonomy
from features.taxonomy.models import CustomGroup
from tests.factories import make_github_repo

pytestmark = pytest.mark.django_db
URL = "/interests/"


def store(github_id: int, description: str) -> None:
    upsert_repositories(
        [
            make_github_repo(
                github_id=github_id, full_name=f"someone/p-{github_id}", description=description
            )
        ],
        seen_at=timezone.now(),
    )


def form(action: str, **extra: str) -> dict[str, str]:
    data = {
        "name": "Thương mại điện tử TQ",
        "strong": "淘宝, 拼多多",
        "weak": "shop",
        "action": action,
    }
    data.update(extra)
    return data


def test_preview_shows_matches_without_saving(client: Client) -> None:
    store(1, "淘宝 采集")
    store(2, "Recipes")

    page = client.post(f"{URL}custom/", form("preview")).text

    assert "Nhóm này sẽ gắn cho 1 repo" in page
    assert "someone/p-1" in page
    assert not CustomGroup.objects.exists()
    assert 'value="Thương mại điện tử TQ"' in page  # ô nhập giữ chữ đã gõ


def test_save_creates_the_group_and_says_labels_are_coming(client: Client) -> None:
    response = client.post(f"{URL}custom/", form("save"))

    assert (response.status_code, response["Location"]) == (302, URL)
    group = CustomGroup.objects.get()
    assert (group.code, group.strong, group.weak) == ("u_1", ["淘宝", "拼多多"], ["shop"])
    page = client.get(URL).text
    assert "Thương mại điện tử TQ" in page
    assert "đang chờ gắn nhãn" in page


def test_bad_group_is_refused_with_a_message(client: Client) -> None:
    response = client.post(f"{URL}custom/", form("save", name="Marketer"))

    assert response.status_code == 400
    assert 'role="alert"' in response.text
    assert not CustomGroup.objects.exists()


def test_custom_group_can_be_switched_off_and_deleted(client: Client) -> None:
    group = taxonomy.add_custom_group("Giáo dục", strong=["edtech"], weak=[])

    client.post(URL, {"axis": "aspects", "code": group.code, "enabled": "off"})
    assert interests.profile().is_disabled("aspects", group.code)

    page = client.get(URL).text
    assert f'action="/interests/custom/{group.code}/delete/"' in page

    response = client.post(f"{URL}custom/{group.code}/delete/")

    assert (response.status_code, response["Location"]) == (302, URL)
    assert not CustomGroup.objects.exists()
    assert not interests.profile().is_disabled("aspects", group.code)  # bỏ luôn trạng thái tắt
