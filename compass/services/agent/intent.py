from __future__ import annotations

import logging
import re

from django.conf import settings
from openai import APIError, OpenAI

from compass.services.domain import SearchIntent

logger = logging.getLogger(__name__)

SYNONYMS = {
    "housing": ["house prices", "rent", "affordability", "dwelling"],
    "income": ["earnings", "wages", "salary"],
    "health": ["healthcare", "mortality", "disease"],
    "climate": ["weather", "temperature", "emissions"],
    "employment": ["jobs", "unemployment", "labour"],
    "population": ["demography", "census", "residents"],
    "transport": ["traffic", "travel", "mobility"],
    "education": ["schools", "students", "attainment"],
}
STOP_WORDS = {
    "and",
    "about",
    "across",
    "after",
    "also",
    "annual",
    "api",
    "are",
    "authority",
    "but",
    "build",
    "building",
    "compare",
    "constraints",
    "countries",
    "country",
    "country-level",
    "csv",
    "city",
    "cities",
    "daily",
    "data",
    "dataset",
    "datasets",
    "find",
    "for",
    "format",
    "from",
    "geography",
    "geojson",
    "have",
    "into",
    "json",
    "licence",
    "license",
    "local",
    "monthly",
    "nation",
    "national",
    "neighborhood",
    "neighborhoods",
    "neighbourhood",
    "neighbourhoods",
    "not",
    "need",
    "onwards",
    "open",
    "our",
    "please",
    "postcode",
    "postcodes",
    "preferred",
    "quarterly",
    "region",
    "regional",
    "regions",
    "required",
    "since",
    "the",
    "that",
    "their",
    "this",
    "tool",
    "via",
    "want",
    "with",
    "would",
    "using",
    "your",
    "weekly",
    "xlsx",
    "xml",
    "yearly",
    "research",
    "application",
    "average",
}
KNOWN_GEOGRAPHIES = {
    "uk": "United Kingdom",
    "united kingdom": "United Kingdom",
    "england": "England",
    "scotland": "Scotland",
    "wales": "Wales",
    "northern ireland": "Northern Ireland",
    "us": "United States",
    "usa": "United States",
    "united states": "United States",
    "global": "Global",
    "world": "Global",
    "europe": "Europe",
    "africa": "Africa",
    "asia": "Asia",
    "london": "London",
}
KNOWN_FORMATS = {
    "csv": "CSV",
    "json": "JSON",
    "api": "API",
    "xml": "XML",
    "xlsx": "XLSX",
    "geojson": "GeoJSON",
}


def deterministic_intent(question: str) -> SearchIntent:
    lowered = question.casefold()
    words = re.findall(r"[a-z][a-z0-9-]{2,}", lowered)
    keywords: list[str] = []
    for word in words:
        if word not in STOP_WORDS and word not in keywords:
            keywords.append(word)
    expanded = list(keywords[:10])
    for keyword in keywords:
        expanded.extend(term for term in SYNONYMS.get(keyword, []) if term not in expanded)
    geography = [
        label
        for term, label in KNOWN_GEOGRAPHIES.items()
        if re.search(rf"\b{re.escape(term)}\b", lowered)
    ]
    formats = [label for term, label in KNOWN_FORMATS.items() if re.search(rf"\b{term}\b", lowered)]
    years = re.findall(r"\b(?:19|20)\d{2}\b", question)
    subject = " ".join(keywords[:4]) or question[:100]
    time_range = None
    if years:
        time_range = (
            f"{years[0]} onwards"
            if len(years) == 1 and re.search(r"\b(?:from|since|onwards)\b", lowered)
            else "–".join([years[0], years[-1]])
        )
    return SearchIntent(
        core_subject=subject,
        keywords=expanded[:20],
        geography=list(dict.fromkeys(geography)),
        time_range=time_range,
        preferred_formats=formats,
        granularity=_detect_granularity(lowered),
        update_frequency=_detect_frequency(lowered),
        intended_use=question.strip(),
        licence_constraints=["Open licence"]
        if "open licence" in lowered or "open license" in lowered
        else [],
    )


def _detect_granularity(text: str) -> str | None:
    for label, terms in (
        ("Postcode", ("postcode", "postcodes")),
        ("Neighbourhood", ("neighbourhood", "neighbourhoods", "neighborhood", "neighborhoods")),
        ("Local Authority", ("local authority", "local authorities")),
        ("City", ("city", "cities")),
        ("Regional", ("region", "regions", "regional")),
        ("National", ("nation", "national")),
        ("Country", ("country", "countries")),
    ):
        if any(re.search(rf"\b{re.escape(term)}\b", text) for term in terms):
            return label
    return None


def _detect_frequency(text: str) -> str | None:
    for value in ("real-time", "daily", "weekly", "monthly", "quarterly", "annual", "yearly"):
        if value in text:
            return "Annual" if value == "yearly" else value.title()
    return None


def extract_intent(question: str) -> SearchIntent:
    if settings.DEMO_MODE or not settings.OPENAI_API_KEY:
        return deterministic_intent(question)
    client = OpenAI(api_key=settings.OPENAI_API_KEY, timeout=settings.EXTERNAL_REQUEST_TIMEOUT)
    try:
        response = client.responses.parse(
            model=settings.OPENAI_MODEL,
            instructions=(
                "Extract public-dataset search requirements. Return only JSON matching "
                "the supplied schema. Do not add facts not present in the question; "
                "use null or empty lists for absent constraints."
            ),
            input=question,
            text_format=SearchIntent,
        )
    except APIError as exc:
        logger.warning("intent.openai_fallback", extra={"error_type": type(exc).__name__})
        return deterministic_intent(question)
    if response.output_parsed is None:
        return deterministic_intent(question)
    return SearchIntent.model_validate(response.output_parsed)
