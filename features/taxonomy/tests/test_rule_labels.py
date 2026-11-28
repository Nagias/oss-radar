"""Gói 1b của bộ luật (F-013): luật từ khoá ghi nhãn vào kho, không cần AI.

Luật không xếp được thì không ghi gì (repo ở "Chưa phân loại", AI còn thấy); luật không ghi đè nhãn
AI; AI được ghi đè nhãn của luật.
"""

from dataclasses import replace

import pytest
from django.utils import timezone

from features.catalog.models import Repository
from features.catalog.services import upsert_repositories
from features.taxonomy import services
from features.taxonomy.keywords import load_keywords
from features.taxonomy.models import ClassifyMiss, ClassifyRun, RepoClassification, RepoLabel
from tests.factories import label_repository, make_github_repo
from tests.fakes import FakeLlm

pytestmark = pytest.mark.django_db


def repo(
    github_id: int, *, topics: tuple[str, ...] = (), description: str = "Recipes"
) -> Repository:
    # Tên trung tính để chỉ topic và mô tả quyết định nhãn của luật.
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


def codes(repository: Repository, axis: str) -> set[str]:
    return set(
        RepoLabel.objects.filter(repository=repository, axis=axis).values_list("code", flat=True)
    )


def test_rules_label_unlabelled_repos_and_say_so() -> None:
    comfy = repo(1, topics=("comfyui",))

    outcome = services.apply_rule_labels()

    row = RepoClassification.objects.get(repository=comfy)
    assert (row.source, row.rules_version) == ("rule", load_keywords().version)
    assert row.reason.startswith("Luật: ")
    assert "comfyui" in row.reason
    assert "image" in codes(comfy, "aspects")
    assert (outcome.labelled, outcome.removed, outcome.unplaced) == (1, 0, 0)
    assert ClassifyRun.objects.count() == 0  # không mở lần phân loại AI, không tốn lượt gọi


def test_repos_the_rules_cannot_place_stay_unclassified() -> None:
    plain = repo(1, topics=("cooking",))

    outcome = services.apply_rule_labels()

    assert not RepoClassification.objects.filter(repository=plain).exists()
    assert (outcome.labelled, outcome.unplaced) == (0, 1)
    assert [r.pk for r in services.repositories_needing_labels()] == [plain.pk]  # AI vẫn thấy


def test_rules_never_overwrite_ai_labels() -> None:
    ai = repo(1, topics=("comfyui",))
    label_repository(ai, aspects=("video",))

    outcome = services.apply_rule_labels()

    row = RepoClassification.objects.get(repository=ai)
    assert (row.source, row.reason) == ("ai", "lý do 1")
    assert codes(ai, "aspects") == {"video"}
    assert outcome.labelled == 0


def test_rules_do_not_touch_ai_misses() -> None:
    # Repo AI từng bỏ sót: luật gắn nhãn được nhưng không xoá sổ bỏ sót của AI.
    missed = repo(1, topics=("comfyui",))
    ClassifyMiss.objects.create(repository=missed, misses=1, last_missed_at=timezone.now())

    services.apply_rule_labels()

    assert ClassifyMiss.objects.filter(repository=missed).exists()


def test_running_again_rewrites_nothing() -> None:
    repo(1, topics=("comfyui",))
    services.apply_rule_labels()
    first = RepoClassification.objects.get().classified_at

    outcome = services.apply_rule_labels()

    assert RepoClassification.objects.get().classified_at == first
    assert (outcome.labelled, outcome.removed) == (0, 0)


def test_rule_labels_follow_a_changed_description() -> None:
    changing = repo(1, topics=("comfyui",))
    services.apply_rule_labels()

    repo(1, topics=("text-to-video",))  # quét lại: topic đổi
    outcome = services.apply_rule_labels()

    assert "video" in codes(changing, "aspects")
    assert "image" not in codes(changing, "aspects")
    assert outcome.labelled == 1


def test_rule_label_that_no_longer_matches_is_removed() -> None:
    changing = repo(1, topics=("comfyui",))
    services.apply_rule_labels()

    repo(1, topics=("cooking",))
    outcome = services.apply_rule_labels()

    assert not RepoClassification.objects.filter(repository=changing).exists()
    assert not RepoLabel.objects.filter(repository=changing).exists()
    assert (outcome.removed, outcome.unplaced) == (1, 1)


def test_new_keyword_version_relabels_rule_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    repo(1, topics=("comfyui",))
    services.apply_rule_labels()
    newer = replace(load_keywords(), version=load_keywords().version + 1)
    monkeypatch.setattr(services, "load_keywords", lambda: newer)

    outcome = services.apply_rule_labels()

    assert RepoClassification.objects.get().rules_version == newer.version
    assert outcome.labelled == 1


def test_rules_only_look_at_the_given_repos() -> None:
    inside = repo(1, topics=("comfyui",))
    repo(2, topics=("comfyui",))

    services.apply_rule_labels(among=Repository.objects.filter(pk=inside.pk))

    assert list(RepoClassification.objects.values_list("repository_id", flat=True)) == [inside.pk]


def test_ai_replaces_rule_labels_when_reclassifying(fake_llm: FakeLlm) -> None:
    ruled = repo(1, topics=("comfyui",))
    services.apply_rule_labels()
    assert services.repositories_needing_labels() == []  # nhãn luật đủ: AI không tốn lượt

    services.classify_catalog(budget=5, reclassify=True)

    row = RepoClassification.objects.get(repository=ruled)
    assert (row.source, row.rules_version) == ("ai", None)
    assert not row.reason.startswith("Luật: ")


def test_page_labels_say_who_placed_them() -> None:
    ruled = repo(1, topics=("comfyui",))
    ai = repo(2)
    label_repository(ai, aspects=("video",))
    services.apply_rule_labels()

    found = services.labels_for([ruled.pk, ai.pk])

    assert (found[ruled.pk].by_rule, found[ai.pk].by_rule) == (True, False)
