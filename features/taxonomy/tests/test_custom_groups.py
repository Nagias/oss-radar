"""F-016 gói C: nhóm riêng ở lớp "Làm được gì", nhãn do luật từ khoá gắn, nguồn riêng, cộng thêm.

Thiết kế 2026-11-29 mục 2.6:
- Mã tự sinh `u_<số>`, tên không trùng nhóm gốc (cả hai lớp) hay nhóm riêng khác.
- Nhãn nhóm riêng gắn cho MỌI repo (kể cả repo có nhãn AI); AI hay luật gốc gắn lại nhãn thì không
  xoá nhãn nhóm riêng. Xoá nhóm thì xoá nhãn của nó trong cùng transaction.
- Lưu nhóm không chạy gắn nhãn ngay: việc nền nhặt khi bộ nhóm riêng đổi.
"""

import pytest
from django.utils import timezone

from features.catalog.models import Repository
from features.catalog.services import upsert_repositories
from features.taxonomy import services
from features.taxonomy.models import CustomGroup, RepoLabel
from tests.factories import label_repository, make_github_repo
from tests.fakes import FakeLlm

pytestmark = pytest.mark.django_db


def repo(
    github_id: int, *, topics: tuple[str, ...] = (), description: str = "Recipes"
) -> Repository:
    upsert_repositories(
        [
            make_github_repo(
                github_id=github_id,
                full_name=f"someone/project-{github_id}",
                topics=topics,
                description=description,
            )
        ],
        seen_at=timezone.now(),
    )
    return Repository.objects.get(github_id=github_id)


def custom_codes(repository: Repository) -> set[str]:
    return set(
        RepoLabel.objects.filter(repository=repository, custom=True).values_list("code", flat=True)
    )


def shop_group() -> CustomGroup:
    return services.add_custom_group(
        "Thương mại điện tử TQ", strong=["淘宝", "拼多多"], weak=["shop"]
    )


# --- Thêm, kiểm tên, xoá --------------------------------------------------------------------------


def test_custom_codes_are_generated_and_never_reused() -> None:
    first = shop_group()
    second = services.add_custom_group("Bất động sản", strong=["real-estate"], weak=[])
    services.delete_custom_group(second.code)
    third = services.add_custom_group("Giáo dục", strong=["edtech"], weak=[])

    assert (first.code, second.code, third.code) == ("u_1", "u_2", "u_3")


@pytest.mark.parametrize(
    ("name", "strong", "weak", "error"),
    [
        ("", ["x"], [], "tên"),
        ("Marketer", ["x"], [], "trùng"),  # tên nhóm gốc lớp "Dành cho ai"
        ("video & LÀM PHIM AI", ["x"], [], "trùng"),  # không phân biệt hoa thường
        ("Thương mại điện tử TQ", ["x"], [], "trùng"),  # trùng nhóm riêng đã có
        ("Mới", [], ["chi-mot-tu-yeu"], "từ khoá"),  # cần một từ mạnh hoặc hai từ yếu
        ("Mới", ["x" * 41], [], "40 ký tự"),
        ("Mới", ["Có Hoa"], [], "chữ thường"),
    ],
)
def test_bad_custom_groups_are_refused(
    name: str, strong: list[str], weak: list[str], error: str
) -> None:
    shop_group()

    with pytest.raises(ValueError, match=error):
        services.add_custom_group(name, strong=strong, weak=weak)

    assert CustomGroup.objects.count() == 1


def test_all_groups_adds_custom_groups_to_the_aspects_axis() -> None:
    group = shop_group()

    groups = services.all_groups()

    assert groups.aspects[-1].code == group.code
    assert groups.name_of(group.code) == "Thương mại điện tử TQ"
    assert group.code not in services.load_taxonomy().codes("aspects")  # file gốc không đổi


# --- Gắn nhãn -------------------------------------------------------------------------------------


def test_custom_labels_reach_every_repo_and_say_why() -> None:
    ai = repo(1, description="淘宝 商品 采集")
    label_repository(ai, aspects=("scraping",))  # có nhãn AI
    weak_twice = repo(2, topics=("shop", "shopify"), description="online shop")
    plain = repo(3, description="Recipes")
    shop_group()

    outcome = services.apply_custom_labels()

    assert custom_codes(ai) == {"u_1"}
    assert custom_codes(plain) == set()
    assert outcome is not None
    assert outcome.labelled == 1
    note = RepoLabel.objects.get(repository=ai, custom=True).note
    assert "淘宝" in note
    assert custom_codes(weak_twice) == set()  # "shop" chỉ một dấu hiệu yếu: chưa đủ 2 điểm


def test_apply_skips_when_nothing_changed_unless_forced() -> None:
    repo(1, description="拼多多")
    shop_group()
    services.apply_custom_labels()
    newcomer = repo(2, description="淘宝")

    assert services.apply_custom_labels() is None  # bộ nhóm riêng không đổi: không quét lại
    assert services.custom_labels_pending() is False

    services.apply_custom_labels(force=True)  # lượt hằng ngày: gắn cho repo mới vào kho

    assert custom_codes(newcomer) == {"u_1"}


def test_saving_a_group_marks_labels_pending() -> None:
    shop_group()

    assert services.custom_labels_pending() is True
    services.apply_custom_labels()
    assert services.custom_labels_pending() is False


def test_ai_and_rule_relabelling_keep_custom_labels(fake_llm: FakeLlm) -> None:
    target = repo(1, description="淘宝 商品")
    shop_group()
    services.apply_custom_labels()

    services.classify_catalog_by_rules()
    services.classify_catalog(budget=5, reclassify=True)

    assert custom_codes(target) == {"u_1"}


def test_deleting_a_group_removes_its_labels() -> None:
    target = repo(1, description="淘宝")
    group = shop_group()
    services.apply_custom_labels()

    services.delete_custom_group(group.code)

    assert custom_codes(target) == set()
    assert not CustomGroup.objects.exists()


def test_label_follows_a_changed_description() -> None:
    target = repo(1, description="淘宝")
    shop_group()
    services.apply_custom_labels()

    repo(1, description="Recipes")
    services.apply_custom_labels(force=True)

    assert custom_codes(target) == set()


# --- Đọc nhãn cho trang, xem trước ----------------------------------------------------------------


def test_page_labels_include_custom_groups_even_without_base_labels() -> None:
    only_custom = repo(1, description="拼多多 工具")
    shop_group()
    services.apply_custom_labels()

    found = services.labels_for([only_custom.pk])

    assert [c.name for c in found[only_custom.pk].aspects] == ["Thương mại điện tử TQ"]
    assert "拼多多" in found[only_custom.pk].custom_reason


def test_preview_counts_matches_with_the_real_rule() -> None:
    repo(1, description="淘宝")
    repo(2, description="拼多多 淘宝")
    repo(3, topics=("shop",), description="shop")

    preview = services.preview_custom_group(strong=["淘宝"], weak=["shop"])

    assert preview.count == 2
    assert [example.full_name for example in preview.examples] == [
        "someone/project-1",
        "someone/project-2",
    ]
