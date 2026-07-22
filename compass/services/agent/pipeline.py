from __future__ import annotations

import logging

from django.conf import settings

from compass.services.agent.intent import extract_intent
from compass.services.datahub.mcp import DataHubMCPClient
from compass.services.domain import PipelineResult, SearchIntent
from compass.services.explanations import explain
from compass.services.ranking.ranker import attach_related, rank_datasets

logger = logging.getLogger(__name__)

RANKING_FIELDS = [
    "name",
    "description",
    "tags",
    "schema fields",
    "provider",
    "geographic coverage",
    "temporal coverage",
    "formats",
    "licence",
    "update frequency",
    "last modified",
]


def build_search_terms(intent: SearchIntent) -> list[str]:
    terms: list[str] = []
    primary = [*intent.keywords[:3], *intent.geography[:1]]
    if primary:
        terms.append("/q " + "+".join(_mcp_term(term) for term in primary))
    terms.extend(f"/q {_mcp_term(term)}" for term in intent.keywords[:4])
    if intent.geography:
        terms.append(
            "/q " + "+".join(_mcp_term(term) for term in [intent.core_subject, intent.geography[0]])
        )
    return list(dict.fromkeys(terms))[:6] or ["/q " + _mcp_term(intent.core_subject)]


def _mcp_term(term: str) -> str:
    return "+".join(part for part in term.casefold().replace("/", " ").split() if part.isalnum())


def recommend(question: str) -> PipelineResult:
    intent = extract_intent(question)
    search_terms = build_search_terms(intent)
    logger.info(
        "recommendation.started",
        extra={"search_count": len(search_terms), "demo_mode": settings.DEMO_MODE},
    )
    with DataHubMCPClient(
        settings.DATAHUB_MCP_URL, timeout=settings.EXTERNAL_REQUEST_TIMEOUT
    ) as client:
        urns: list[str] = []
        for term in search_terms:
            urns.extend(client.search(term, count=20))
        urns = list(dict.fromkeys(urns))[:40]
        datasets = client.get_datasets(urns)
    ranked = attach_related(rank_datasets(datasets, intent, limit=10))
    for item in ranked:
        item.explanation = explain(item, intent)
    logger.info(
        "recommendation.completed",
        extra={"candidate_count": len(datasets), "result_count": len(ranked)},
    )
    return PipelineResult(
        intent=intent,
        recommendations=ranked,
        search_terms=search_terms,
        candidate_count=len(datasets),
        candidate_urns=[dataset.urn for dataset in datasets],
        fields_used=RANKING_FIELDS,
    )
