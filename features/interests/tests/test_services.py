"""Hồ sơ quan tâm (F-016, gói A): nhóm đang tắt lưu trong CSDL; bộ nhóm gốc vẫn ở file TOML."""

from typing import Any

import pytest
from django.utils import timezone

from features.catalog.models import Repository
from features.catalog.services import upsert_repositories
from features.interests import services
from features.interests.models import DisabledGroup
from features.taxonomy.services import load_taxonomy
from tests.factories import label_repository, make_github_repo

pytestmark = pytest.mark.django_db


def repo(github_id: int) -> Repository:
    [outcome] = upsert_repositories(
        [make_github_repo(github_id=github_id, full_name=f"chu/repo-{github_id}")],
        seen_at=timezone.now(),
    )
    return outcome.repository


def test_every_group_is_on_by_default() -> None:
    profile = services.profile()

    assert profile.disabled_codes("audience") == ()
    assert profile.disabled_codes("aspects") == ()


def test_turning_a_group_off_and_on_again() -> None:
    services.set_enabled("audience", "developer", enabled=False)
    services.set_enabled("audience", "developer", enabled=False)  # lần hai không tạo dòng trùng

    assert services.profile().disabled_codes("audience") == ("developer",)
    assert DisabledGroup.objects.count() == 1

    services.set_enabled("audience", "developer", enabled=True)

    assert services.profile().disabled_codes("audience") == ()


def test_profile_reads_one_query(django_assert_num_queries: Any) -> None:
    services.set_enabled("aspects", "video", enabled=False)

    with django_assert_num_queries(1):
        profile = services.profile()

    assert profile.is_disabled("aspects", "video")
    assert not profile.is_disabled("audience", "video")


@pytest.mark.parametrize(
    ("axis", "code", "error"),
    [
        ("audience", "khong_co", "không có trong bộ nhóm"),
        ("aspects", "developer", "không có trong bộ nhóm"),  # mã của lớp kia
        ("other", "video", "lớp"),
        ("aspects", "khac", "Khác"),
    ],
)
def test_refuses_unknown_groups_and_the_other_group(axis: str, code: str, error: str) -> None:
    with pytest.raises(ValueError, match=error):
        services.set_enabled(axis, code, enabled=False)

    assert DisabledGroup.objects.count() == 0


def test_group_rows_list_every_group_with_state_and_label_count() -> None:
    label_repository(repo(1), audience=("developer",), aspects=("video",))
    label_repository(repo(2), audience=("developer", "marketer"), aspects=("video",))
    services.set_enabled("audience", "developer", enabled=False)

    rows = services.group_rows()

    taxonomy = load_taxonomy()
    assert [(row.axis, row.category.code) for row in rows] == [
        *(("audience", c.code) for c in taxonomy.audience),
        *(("aspects", c.code) for c in taxonomy.aspects),
    ]
    by_code = {row.category.code: row for row in rows}
    assert (by_code["developer"].enabled, by_code["developer"].repo_count) == (False, 2)
    assert (by_code["marketer"].enabled, by_code["marketer"].repo_count) == (True, 1)
    assert by_code["developer"].hidden_count == 1  # repo 2 còn nhãn Marketer nên vẫn hiện
    assert by_code["khac"].can_disable is False
