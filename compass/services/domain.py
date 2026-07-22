from __future__ import annotations

import re
from datetime import date
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class SearchIntent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    core_subject: str = Field(min_length=2, max_length=200)
    keywords: list[str] = Field(default_factory=list, max_length=20)
    geography: list[str] = Field(default_factory=list, max_length=10)
    time_range: str | None = Field(default=None, max_length=100)
    preferred_formats: list[str] = Field(default_factory=list, max_length=10)
    granularity: str | None = Field(default=None, max_length=100)
    update_frequency: str | None = Field(default=None, max_length=100)
    intended_use: str = Field(default="Research", max_length=500)
    licence_constraints: list[str] = Field(default_factory=list, max_length=10)

    @field_validator("keywords", "geography", "preferred_formats", "licence_constraints")
    @classmethod
    def clean_lists(cls, values: list[str]) -> list[str]:
        cleaned: list[str] = []
        for value in values:
            item = re.sub(r"\s+", " ", str(value)).strip()
            if item and item.casefold() not in {entry.casefold() for entry in cleaned}:
                cleaned.append(item[:100])
        return cleaned


class DatasetMetadata(BaseModel):
    model_config = ConfigDict(extra="ignore")

    urn: str = Field(pattern=r"^urn:li:dataset:")
    name: str = Field(min_length=1, max_length=500)
    description: str | None = None
    provider: str | None = None
    source_portal: str | None = None
    source_url: HttpUrl | None = None
    topics: list[str] = Field(default_factory=list)
    geographic_coverage: str | None = None
    temporal_coverage: str | None = None
    formats: list[str] = Field(default_factory=list)
    licence: str | None = None
    update_frequency: str | None = None
    last_modified: date | None = None
    language: str | None = None
    fields: list[str] = Field(default_factory=list)
    custom_properties: dict[str, str] = Field(default_factory=dict)

    def display(self, field: str) -> Any:
        value = getattr(self, field)
        return value if value not in (None, "", []) else "Not provided"


class RankingEvidence(BaseModel):
    keyword_overlap: list[str] = Field(default_factory=list)
    geography_match: bool = False
    temporal_match: bool = False
    format_match: list[str] = Field(default_factory=list)
    licence_match: bool = False
    completeness: float = 0
    recency: float = 0
    provider_match: bool = False
    contributions: dict[str, float] = Field(default_factory=dict)


class RankedDataset(BaseModel):
    dataset: DatasetMetadata
    score: int = Field(ge=0, le=100)
    evidence: RankingEvidence
    explanation: str = ""
    limitations: list[str] = Field(default_factory=list)
    related: list[dict[str, Any]] = Field(default_factory=list)


class PipelineResult(BaseModel):
    intent: SearchIntent
    recommendations: list[RankedDataset]
    search_terms: list[str]
    candidate_count: int
    candidate_urns: list[str]
    fields_used: list[str]
