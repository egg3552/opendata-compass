from unittest.mock import patch

import pytest
from django.urls import reverse

from compass.models import ResearchSession
from compass.services.domain import PipelineResult
from compass.services.explanations import template_explanation
from compass.services.ranking.ranker import rank_dataset
from tests.test_ranking import dataset, intent


@pytest.mark.django_db
def test_home_page(client):
    response = client.get(reverse("compass:home"))
    assert response.status_code == 200
    assert b"Find the dataset" in response.content


@pytest.mark.django_db
def test_main_search_view_persists_and_redirects(client):
    item = rank_dataset(dataset(), intent())
    item.explanation = template_explanation(item)
    result = PipelineResult(
        intent=intent(),
        recommendations=[item],
        search_terms=["/q housing+income"],
        candidate_count=1,
        candidate_urns=[item.dataset.urn],
        fields_used=["description"],
    )
    with patch("compass.views.recommend", return_value=result):
        response = client.post(
            reverse("compass:search"),
            {"question": "Compare housing affordability across UK regions"},
        )
    assert response.status_code == 302
    session = ResearchSession.objects.get()
    assert session.status == "complete"
    page = client.get(response.url)
    assert b"Recommended datasets" in page.content
    assert b"UK regional house prices" in page.content


@pytest.mark.django_db
def test_search_view_validates_short_input(client):
    response = client.post(reverse("compass:search"), {"question": "short"})
    assert response.status_code == 400
