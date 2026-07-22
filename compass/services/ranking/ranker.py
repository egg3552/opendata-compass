from __future__ import annotations

import re
from datetime import UTC, date, datetime

from compass.services.domain import DatasetMetadata, RankedDataset, RankingEvidence, SearchIntent

WEIGHTS = {
    "keywords": 35,
    "geography": 15,
    "temporal": 10,
    "format": 10,
    "licence": 5,
    "completeness": 12,
    "recency": 8,
    "provider": 5,
}
COMPLETENESS_FIELDS = (
    "description",
    "provider",
    "source_url",
    "geographic_coverage",
    "temporal_coverage",
    "formats",
    "licence",
    "update_frequency",
    "last_modified",
    "fields",
)


def _tokens(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]{3,}", value.casefold()))


def _contains_any(value: str | None, needles: list[str]) -> bool:
    haystack = (value or "").casefold()
    return any(needle.casefold() in haystack for needle in needles)


def _temporal_match(coverage: str | None, requested: str | None) -> bool:
    if not requested:
        return True
    if not coverage:
        return False
    requested_years = [int(year) for year in re.findall(r"\b(?:19|20)\d{2}\b", requested)]
    coverage_years = [int(year) for year in re.findall(r"\b(?:19|20)\d{2}\b", coverage)]
    if not requested_years or not coverage_years:
        return requested.casefold() in coverage.casefold()
    requested_start, requested_end = min(requested_years), max(requested_years)
    coverage_start = min(coverage_years)
    coverage_end = (
        9999
        if "onwards" in coverage.casefold() or "present" in coverage.casefold()
        else max(coverage_years)
    )
    return requested_start <= coverage_end and requested_end >= coverage_start


def _recency(last_modified: date | None, today: date | None = None) -> float:
    if not last_modified:
        return 0
    today = today or datetime.now(UTC).date()
    age = max((today - last_modified).days, 0)
    if age <= 365:
        return 1
    if age <= 365 * 3:
        return 0.7
    if age <= 365 * 7:
        return 0.4
    return 0.15


def rank_dataset(
    dataset: DatasetMetadata, intent: SearchIntent, today: date | None = None
) -> RankedDataset:
    searchable = " ".join(
        filter(
            None,
            [
                dataset.name,
                dataset.description,
                dataset.provider,
                dataset.geographic_coverage,
                *dataset.topics,
                *dataset.fields,
            ],
        )
    )
    dataset_tokens = _tokens(searchable)
    intent_terms = list(dict.fromkeys([intent.core_subject, *intent.keywords]))
    overlaps = [
        term
        for term in intent_terms
        if _tokens(term) & dataset_tokens or term.casefold() in searchable.casefold()
    ]
    keyword_ratio = min(len(overlaps) / max(min(len(intent_terms), 8), 1), 1)
    geography_match = (
        not intent.geography
        or _contains_any(dataset.geographic_coverage, intent.geography)
        or _contains_any(searchable, intent.geography)
    )
    temporal_match = _temporal_match(dataset.temporal_coverage, intent.time_range)
    format_match = [
        fmt
        for fmt in intent.preferred_formats
        if fmt.casefold() in {value.casefold() for value in dataset.formats}
    ]
    licence_match = not intent.licence_constraints or bool(dataset.licence)
    completeness = sum(bool(getattr(dataset, field)) for field in COMPLETENESS_FIELDS) / len(
        COMPLETENESS_FIELDS
    )
    recency = _recency(dataset.last_modified, today)
    provider_match = any(_contains_any(dataset.provider, [term]) for term in intent.keywords)
    contributions = {
        "keywords": WEIGHTS["keywords"] * keyword_ratio,
        "geography": WEIGHTS["geography"] * float(geography_match),
        "temporal": WEIGHTS["temporal"] * float(temporal_match),
        "format": WEIGHTS["format"]
        * (
            len(format_match) / max(len(intent.preferred_formats), 1)
            if intent.preferred_formats
            else 1
        ),
        "licence": WEIGHTS["licence"] * float(licence_match),
        "completeness": WEIGHTS["completeness"] * completeness,
        "recency": WEIGHTS["recency"] * recency,
        "provider": WEIGHTS["provider"] * float(provider_match),
    }
    evidence = RankingEvidence(
        keyword_overlap=overlaps,
        geography_match=geography_match,
        temporal_match=temporal_match,
        format_match=format_match,
        licence_match=licence_match,
        completeness=round(completeness, 2),
        recency=recency,
        provider_match=provider_match,
        contributions={key: round(value, 1) for key, value in contributions.items()},
    )
    limitations = [
        f"{label} not provided"
        for field, label in (
            ("geographic_coverage", "Geographic coverage"),
            ("temporal_coverage", "Temporal coverage"),
            ("licence", "Licence"),
            ("update_frequency", "Update frequency"),
            ("last_modified", "Last modified date"),
            ("fields", "Schema fields"),
        )
        if not getattr(dataset, field)
    ]
    return RankedDataset(
        dataset=dataset,
        score=round(sum(contributions.values())),
        evidence=evidence,
        limitations=limitations,
    )


def rank_datasets(
    datasets: list[DatasetMetadata], intent: SearchIntent, limit: int = 10
) -> list[RankedDataset]:
    deduplicated = {dataset.urn: dataset for dataset in datasets}
    ranked = [rank_dataset(dataset, intent) for dataset in deduplicated.values()]
    return sorted(ranked, key=lambda item: (-item.score, item.dataset.name.casefold()))[:limit]


def attach_related(ranked: list[RankedDataset], limit: int = 3) -> list[RankedDataset]:
    for item in ranked:
        candidates: list[tuple[int, RankedDataset]] = []
        item_topics = {tag.casefold() for tag in item.dataset.topics}
        item_fields = {field.casefold() for field in item.dataset.fields}
        for other in ranked:
            if other.dataset.urn == item.dataset.urn:
                continue
            affinity = 2 * len(item_topics & {tag.casefold() for tag in other.dataset.topics})
            affinity += len(item_fields & {field.casefold() for field in other.dataset.fields})
            affinity += int(
                bool(item.dataset.provider and item.dataset.provider == other.dataset.provider)
            )
            affinity += int(
                bool(
                    item.dataset.geographic_coverage
                    and item.dataset.geographic_coverage == other.dataset.geographic_coverage
                )
            )
            if affinity:
                candidates.append((affinity, other))
        item.related = [
            {
                "urn": other.dataset.urn,
                "name": other.dataset.name,
                "reason": "Shared DataHub metadata",
            }
            for _, other in sorted(candidates, key=lambda pair: (-pair[0], -pair[1].score))[:limit]
        ]
    return ranked
