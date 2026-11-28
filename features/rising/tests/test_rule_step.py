"""Lượt hằng ngày, bước "Phân loại repo": luật từ khoá cho cả kho trước, AI sau (gói 1b, F-013)."""

import pytest
import respx
from django.utils import timezone
from pytest_django.fixtures import Settings

from features.catalog.services import upsert_repositories
from features.rising import services
from features.rising.models import DailyRun, WatchQuery
from features.rising.tests.conftest import UseFake, days_ago, history, item, snapshot
from features.taxonomy.models import ClassifyRun, RepoClassification
from tests.factories import make_github_repo
from tests.fakes import LLM_CHAT_URL, FakeLlm

pytestmark = pytest.mark.django_db

Status = DailyRun.Status
Step = DailyRun.Step
FAST, MID, OTHER = 401, 402, 403
OUTSIDE = 999  # repo trong kho nhưng không thuộc lượt


@pytest.fixture
def use_fake(use_fake_github: UseFake) -> UseFake:
    return use_fake_github


def three_repos(use_fake: UseFake) -> None:
    """Ba repo của lượt (dựng từ một repo AI Agent thật: luật xếp được) và một repo ngoài lượt."""
    snapshot(FAST, stars=100)
    use_fake(
        [
            item(FAST, stars=160),
            item(MID, stars=200, created=days_ago(20)),
            item(OTHER, stars=300, created=days_ago(15)),
        ],
        {
            FAST: history(dict.fromkeys(range(30), 10)),
            MID: history({1: 10, 2: 10}),
            OTHER: history(dict.fromkeys(range(7), 20)),
        },
    )
    upsert_repositories(
        [
            make_github_repo(
                github_id=OUTSIDE,
                full_name="someone/project-999",
                topics=("comfyui",),
                description="Recipes",
            )
        ],
        seen_at=timezone.now(),
    )


def run_daily_now() -> DailyRun:
    run = services.prepare_daily_run()
    services.execute_daily_run(run.pk)
    run.refresh_from_db()
    return run


def sources() -> dict[int, str]:
    return dict(RepoClassification.objects.values_list("repository__github_id", "source"))


def test_rules_label_the_whole_catalog_without_ai_key(
    watch_list: list[WatchQuery], use_fake: UseFake, settings: Settings
) -> None:
    settings.LLM_API_KEY = ""
    three_repos(use_fake)

    run = run_daily_now()

    assert sources() == {FAST: "rule", MID: "rule", OTHER: "rule", OUTSIDE: "rule"}
    assert (run.status, run.step, run.ai_calls_used, run.problems) == (
        Status.SUCCEEDED,
        Step.REPORT,
        0,
        [],
    )
    assert ClassifyRun.objects.count() == 0


def test_ai_is_not_spent_on_repos_the_rules_placed(
    watch_list: list[WatchQuery],
    use_fake: UseFake,
    http_mock: respx.MockRouter,
    settings: Settings,
) -> None:
    settings.LLM_API_KEY = "khoa-thu"
    settings.LLM_BASE_URL = "http://localhost:20128/v1"
    settings.LLM_MIN_INTERVAL_SECONDS = 0.0
    fake = FakeLlm(labels=lambda _id: (["creator"], ["video"]))
    http_mock.post(LLM_CHAT_URL).mock(side_effect=fake)
    three_repos(use_fake)

    run = run_daily_now()

    assert fake.calls == []
    assert run.ai_calls_used == 0
    assert set(sources().values()) == {"rule"}
