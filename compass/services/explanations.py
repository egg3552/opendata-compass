import logging

from django.conf import settings
from openai import APIError, OpenAI

from compass.services.domain import RankedDataset, SearchIntent

logger = logging.getLogger(__name__)


def template_explanation(item: RankedDataset) -> str:
    evidence = item.evidence
    facts: list[str] = []
    if evidence.keyword_overlap:
        facts.append("matches " + ", ".join(evidence.keyword_overlap[:4]))
    if evidence.geography_match and item.dataset.geographic_coverage:
        facts.append(f"covers {item.dataset.geographic_coverage}")
    if evidence.format_match:
        facts.append("is available as " + ", ".join(evidence.format_match))
    if item.dataset.provider:
        facts.append(f"is published by {item.dataset.provider}")
    return (
        "This dataset " + "; ".join(facts) + "."
        if facts
        else "The retrieved metadata provides a partial match to the request."
    )


def explain(item: RankedDataset, intent: SearchIntent) -> str:
    if settings.DEMO_MODE or not settings.OPENAI_API_KEY:
        return template_explanation(item)
    metadata = item.dataset.model_dump(mode="json")
    client = OpenAI(api_key=settings.OPENAI_API_KEY, timeout=settings.EXTERNAL_REQUEST_TIMEOUT)
    try:
        response = client.responses.create(
            model=settings.OPENAI_MODEL,
            instructions=(
                "Write one concise sentence explaining why the dataset matches. "
                "Use only the supplied metadata and ranking evidence. "
                "Never infer missing facts; say 'Not provided' when relevant."
            ),
            input=str(
                {
                    "intent": intent.model_dump(),
                    "metadata": metadata,
                    "evidence": item.evidence.model_dump(),
                }
            ),
            max_output_tokens=120,
        )
    except APIError as exc:
        logger.warning("explanation.openai_fallback", extra={"error_type": type(exc).__name__})
        return template_explanation(item)
    return response.output_text.strip() or template_explanation(item)
