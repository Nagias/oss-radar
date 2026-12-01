"""F-016 gói D: hồ sơ mẫu, xuất / nhập hồ sơ (thiết kế mục 2.7).

- Hồ sơ = nhóm đang tắt + nhóm riêng + truy vấn theo dõi (kèm nhóm của chúng).
- Nhập là dữ liệu không tin cậy: kiểm chặt từng mục; xem trước thay đổi và ước tính lượt gọi tối đa
  trước khi áp dụng. Áp dụng chỉ THÊM nhóm riêng / truy vấn chưa có, không sửa hay xoá cái đang có;
  riêng danh sách nhóm tắt được đặt đúng như hồ sơ.
"""

import json

import pytest
from django.test import Client

from features.interests import profiles
from features.interests import services as interests
from features.rising import services as rising
from features.rising.models import WatchQuery
from features.taxonomy import services as taxonomy

pytestmark = pytest.mark.django_db
URL = "/interests/"


def build_state() -> None:
    interests.set_enabled("audience", "developer", enabled=False)
    group = taxonomy.add_custom_group("Thương mại điện tử", strong=["淘宝"], weak=[])
    interests.set_enabled("aspects", group.code, enabled=False)
    watch = WatchQuery.objects.create(label="Shop", query="topic:shopify", budget=50, position=99)
    rising.set_watch_groups(watch, [("aspects", group.code), ("audience", "marketer")])


# --- Xuất / nhập ----------------------------------------------------------------------------------


def test_export_then_import_on_a_clean_install_rebuilds_the_profile() -> None:
    build_state()
    exported = profiles.export_profile()
    text = json.dumps(exported, ensure_ascii=False)
    assert exported["version"] == 1
    assert "custom:Thương mại điện tử" in exported["disabled"]
    shop = next(q for q in exported["watch_queries"] if q["query"] == "topic:shopify")
    assert sorted(shop["groups"]) == ["audience:marketer", "custom:Thương mại điện tử"]

    # Cài mới: không nhóm tắt, không nhóm riêng, không truy vấn tự thêm.
    interests.set_enabled("audience", "developer", enabled=True)
    interests.delete_custom_group("u_1")
    WatchQuery.objects.filter(query="topic:shopify").delete()

    plan = profiles.parse_profile(text)
    profiles.apply_profile(plan)

    current = interests.profile()
    new_code = taxonomy.custom_groups()[0].code
    assert current.is_disabled("audience", "developer")
    assert current.is_disabled("aspects", new_code)
    watch = WatchQuery.objects.get(query="topic:shopify")
    assert (watch.label, watch.budget) == ("Shop", 50)
    assert sorted(rising.group_pairs(watch)) == [("aspects", new_code), ("audience", "marketer")]


def test_import_never_overwrites_existing_queries_or_custom_groups() -> None:
    WatchQuery.objects.create(label="Của tôi", query="topic:shopify", budget=1000, position=99)
    taxonomy.add_custom_group("Thương mại điện tử", strong=["淘宝"], weak=[])
    text = json.dumps(
        {
            "version": 1,
            "disabled": [],
            "custom_groups": [{"name": "Thương mại điện tử", "strong": ["khac"], "weak": []}],
            "watch_queries": [
                {
                    "label": "Khác",
                    "query": "topic:shopify",
                    "min_stars": 10,
                    "max_stars": None,
                    "budget": 50,
                    "enabled": True,
                    "groups": [],
                }
            ],
        }
    )

    plan = profiles.parse_profile(text)
    profiles.apply_profile(plan)

    assert (plan.new_custom_groups, plan.new_queries) == ((), ())
    watch = WatchQuery.objects.get(query="topic:shopify")
    assert (watch.label, watch.budget) == ("Của tôi", 1000)
    assert taxonomy.custom_groups()[0].strong == ["淘宝"]


def test_preview_lists_changes_and_extra_calls_without_changing_anything() -> None:
    text = json.dumps(
        {
            "version": 1,
            "disabled": ["audience:developer", "aspects:game"],
            "custom_groups": [],
            "watch_queries": [
                {
                    "label": "Mới",
                    "query": "topic:shopify",
                    "min_stars": 10,
                    "max_stars": None,
                    "budget": 300,
                    "enabled": True,
                    "groups": [],
                }
            ],
        }
    )

    plan = profiles.parse_profile(text)

    assert plan.turn_off == ("Lập trình viên", "Game engine & tài nguyên game")
    assert plan.turn_on == ()
    assert [q.query for q in plan.new_queries] == ["topic:shopify"]
    assert plan.extra_calls == 300
    assert interests.profile().disabled == frozenset()
    assert not WatchQuery.objects.filter(query="topic:shopify").exists()


@pytest.mark.parametrize(
    ("text", "error"),
    [
        ("không phải json", "JSON"),
        ('{"version": 2}', "phiên bản"),
        ('{"version": 1, "disabled": ["audience:khong_co"]}', "khong_co"),
        ('{"version": 1, "disabled": ["aspects:khac"]}', "Khác"),
        ('{"version": 1, "disabled": [], "extra": 1}', "extra"),
        (
            '{"version": 1, "watch_queries": [{"label": "x", "query": "ai stars:>5",'
            ' "min_stars": 1,'
            ' "max_stars": null, "budget": 50, "enabled": true, "groups": []}]}',
            "stars:",
        ),
        (
            '{"version": 1, "watch_queries": [{"label": "x", "query": "topic:ai", "min_stars": 1,'
            ' "max_stars": null, "budget": 7, "enabled": true, "groups": []}]}',
            "Mức quét",
        ),
        (
            '{"version": 1, "watch_queries": [{"label": "x", "query": "topic:ai", "min_stars": 1,'
            ' "max_stars": null, "budget": 50, "enabled": true, "groups": ["custom:Không có"]}]}',
            "Không có",
        ),
        (
            '{"version": 1, "custom_groups": [{"name": "Marketer", "strong": ["x"], "weak": []}]}',
            "trùng",
        ),
    ],
)
def test_bad_profiles_are_refused_clearly(text: str, error: str) -> None:
    with pytest.raises(ValueError, match=error):
        profiles.parse_profile(text)


# --- Hồ sơ mẫu ------------------------------------------------------------------------------------


def test_templates_are_listed_and_only_marketing_turns_off_coding_groups() -> None:
    names = [template.name for template in profiles.templates()]
    assert names[0] == "Đủ cả"
    assert "Chỉ marketing" in names

    profiles.apply_profile(profiles.parse_profile(profiles.template_text("chi-marketing")))

    off = interests.profile().disabled
    assert ("audience", "developer") in off
    assert ("audience", "marketer") not in off
    assert ("aspects", "devtools") in off

    profiles.apply_profile(profiles.parse_profile(profiles.template_text("du-ca")))
    assert interests.profile().disabled == frozenset()


def test_every_template_is_a_valid_profile() -> None:
    for template in profiles.templates():
        profiles.parse_profile(profiles.template_text(template.key))


# --- Trang ----------------------------------------------------------------------------------------


def test_export_downloads_a_json_file(client: Client) -> None:
    build_state()

    response = client.get(f"{URL}export/")

    assert response["Content-Type"].startswith("application/json")
    assert 'attachment; filename="ho-so-quan-tam.json"' in response["Content-Disposition"]
    assert json.loads(response.content)["version"] == 1


def test_upload_shows_a_preview_then_apply_changes(client: Client) -> None:
    text = json.dumps({"version": 1, "disabled": ["audience:gamedev"]})

    page = client.post(f"{URL}import/", {"step": "preview", "text": text}).text

    assert "Sẽ tắt: Làm game" in page
    assert not interests.profile().disabled

    response = client.post(f"{URL}import/", {"step": "apply", "text": text})

    assert (response.status_code, response["Location"]) == (302, URL)
    assert interests.profile().is_disabled("audience", "gamedev")


def test_bad_upload_is_refused_with_a_message(client: Client) -> None:
    response = client.post(f"{URL}import/", {"step": "preview", "text": '{"version": 9}'})

    assert response.status_code == 400
    assert 'role="alert"' in response.text


def test_page_offers_templates(client: Client) -> None:
    page = client.get(URL).text

    assert "Hồ sơ mẫu" in page
    assert 'value="chi-marketing"' in page
    assert f'href="{URL}export/"' in page
