from unittest.mock import Mock, patch

import httpx
import pytest
from django.test import override_settings
from openai import APIConnectionError
from pydantic import ValidationError

from compass.services.agent.intent import deterministic_intent, extract_intent
from compass.services.domain import SearchIntent


def test_deterministic_intent_extracts_constraints():
    intent = deterministic_intent(
        "Compare monthly UK housing affordability and income since 2020 as CSV"
    )
    assert "housing" in intent.keywords
    assert "house prices" in intent.keywords
    assert "and" not in intent.keywords
    assert "monthly" not in intent.keywords
    assert "csv" not in intent.keywords
    assert intent.geography == ["United Kingdom"]
    assert intent.preferred_formats == ["CSV"]
    assert intent.granularity is None
    assert intent.update_frequency == "Monthly"
    assert intent.time_range == "2020 onwards"


def test_deterministic_intent_detects_plural_granularity():
    regional = deterministic_intent("Compare housing across UK regions")
    cities = deterministic_intent("Find air quality for US cities")

    assert regional.granularity == "Regional"
    assert cities.granularity == "City"
    assert "regions" not in regional.keywords
    assert "cities" not in cities.keywords


def test_form_constraint_labels_do_not_become_topic_keywords():
    intent = deterministic_intent(
        "Find housing data\n\n"
        "Constraints: Geography: UK; Preferred format: CSV; Open licence required"
    )

    assert intent.keywords == ["housing", "house prices", "rent", "affordability", "dwelling"]
    assert intent.geography == ["United Kingdom"]
    assert intent.preferred_formats == ["CSV"]
    assert intent.licence_constraints == ["Open licence"]


def test_intent_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        SearchIntent(core_subject="housing", invented="value")


@override_settings(DEMO_MODE=False, OPENAI_API_KEY="test-key")
@patch("compass.services.agent.intent.OpenAI")
def test_openai_failure_falls_back_to_deterministic_intent(openai: Mock):
    openai.return_value.responses.parse.side_effect = APIConnectionError(
        request=httpx.Request("POST", "https://api.openai.com/v1/responses")
    )

    result = extract_intent("Find monthly UK housing data as CSV")

    assert result.geography == ["United Kingdom"]
    assert result.preferred_formats == ["CSV"]
