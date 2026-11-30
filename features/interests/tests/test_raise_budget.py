"""Trang Mục quan tâm, gói B: số truy vấn theo dõi của nhóm và nút "Tăng mức quét"."""

import pytest
from django.test import Client

from features.rising import services as rising
from features.rising.models import WatchQuery

pytestmark = pytest.mark.django_db
URL = "/interests/"


def test_page_shows_watch_queries_and_the_raise_button(client: Client) -> None:
    page = client.get(URL).text

    # Gắn sẵn: "Trung Quốc · AI Agent" (5) + "AI Agent" (4) cùng nhóm agent.
    assert 'data-watch="agent">9</td>' in page
    assert "Tăng mức quét" in page
    assert "tối đa thêm" in page


def test_raise_button_moves_the_group_one_step(client: Client) -> None:
    before = dict(
        WatchQuery.objects.filter(query__in=["智能体", "topic:ai-agent"]).values_list(
            "query", "budget"
        )
    )

    response = client.post(f"{URL}raise/", {"axis": "aspects", "code": "agent"})

    after = dict(
        WatchQuery.objects.filter(query__in=["智能体", "topic:ai-agent"]).values_list(
            "query", "budget"
        )
    )
    assert (response.status_code, response["Location"]) == (302, URL)
    assert before == {"智能体": 50, "topic:ai-agent": 300}
    assert after == {"智能体": 300, "topic:ai-agent": 1000}


def test_raise_refuses_a_group_without_queries(client: Client) -> None:
    response = client.post(f"{URL}raise/", {"axis": "audience", "code": "research"})

    assert response.status_code == 400
    assert 'role="alert"' in response.text
    assert rising.group_watch_summary().get(("audience", "research")) is None
