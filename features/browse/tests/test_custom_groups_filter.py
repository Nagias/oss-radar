"""F-016 gói C: nhóm riêng lọc được ở trang Khám phá như nhóm gốc, nhãn hiện trên dòng."""

import pytest
from django.test import Client

from features.browse import services
from features.browse.filters import BrowseFilters
from features.browse.tests.conftest import add_repo
from features.taxonomy import services as taxonomy

pytestmark = pytest.mark.django_db


def test_filter_and_label_by_a_custom_group(client: Client) -> None:
    add_repo(1, description="淘宝 采集工具")
    add_repo(2, description="Recipes")
    group = taxonomy.add_custom_group("Thương mại điện tử TQ", strong=["淘宝"], weak=[])
    taxonomy.apply_custom_labels()

    page = services.explore(BrowseFilters(tab="all", aspects=(group.code,)))
    html = client.get("/", {"tab": "all"}).text
    picked = services.filters_from_query(f"tab=all&aspects={group.code}")

    assert [row.repository.github_id for row in page.all_rows] == [1]
    assert page.counts[group.code] == 1
    assert picked.aspects == (group.code,)
    assert f'name="aspects" value="{group.code}"' in html
    assert "Thương mại điện tử TQ" in html
    chips = services.active_chips(picked)
    assert [chip.label for chip in chips] == ["Làm được gì: Thương mại điện tử TQ"]
