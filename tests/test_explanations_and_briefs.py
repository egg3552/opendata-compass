from unittest.mock import Mock, patch

import httpx
import pytest
from django.test import override_settings
from openai import APIConnectionError

from compass.models import ResearchSession
from compass.services.briefs import serialize_research_brief
from compass.services.explanations import explain, template_explanation
from compass.services.ranking.ranker import rank_dataset
from tests.test_ranking import dataset, intent


def test_demo_explanation_is_grounded_in_evidence():
    item = rank_dataset(dataset(), intent())
    explanation = template_explanation(item)
    assert "housing" in explanation
    assert "United Kingdom" in explanation
    assert "Housing Statistics Office" in explanation


@override_settings(DEMO_MODE=False, OPENAI_API_KEY="test-key")
@patch("compass.services.explanations.OpenAI")
def test_openai_failure_falls_back_to_grounded_template(openai: Mock):
    item = rank_dataset(dataset(), intent())
    openai.return_value.responses.create.side_effect = APIConnectionError(
        request=httpx.Request("POST", "https://api.openai.com/v1/responses")
    )

    assert explain(item, intent()) == template_explanation(item)


@pytest.mark.django_db
def test_research_brief_serializes_question_reasoning_and_urn():
    item = rank_dataset(dataset(), intent())
    item.explanation = template_explanation(item)
    session = ResearchSession.objects.create(
        question="Compare UK housing affordability",
        requirements=intent().model_dump(mode="json"),
        recommendations=[item.model_dump(mode="json")],
        transparency={},
    )
    content = serialize_research_brief(session)
    assert "Compare UK housing affordability" in content
    assert item.dataset.urn in content
    assert "Why it matches" in content
    assert session.created_at.isoformat() in content
