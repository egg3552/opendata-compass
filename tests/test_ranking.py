from datetime import date

from compass.services.datahub.urns import stable_dataset_urn
from compass.services.domain import DatasetMetadata, SearchIntent
from compass.services.ranking.ranker import _temporal_match, rank_dataset, rank_datasets


def dataset(source_id: str = "one", **overrides) -> DatasetMetadata:
    values = {
        "urn": stable_dataset_urn("test", source_id),
        "name": "UK regional house prices",
        "description": "Monthly housing affordability and property prices by region",
        "provider": "Housing Statistics Office",
        "source_portal": "test",
        "source_url": "https://example.org/data",
        "topics": ["housing", "prices"],
        "geographic_coverage": "United Kingdom; region",
        "temporal_coverage": "1995 onwards",
        "formats": ["CSV"],
        "licence": "Open Government Licence",
        "update_frequency": "Monthly",
        "last_modified": "2026-01-01",
        "language": "English",
        "fields": ["region", "average_price"],
    }
    values.update(overrides)
    return DatasetMetadata(**values)


def intent() -> SearchIntent:
    return SearchIntent(
        core_subject="housing affordability",
        keywords=["housing", "house prices", "income"],
        geography=["United Kingdom"],
        preferred_formats=["CSV"],
        intended_use="Compare affordability",
        licence_constraints=["Open licence"],
    )


def test_complete_matching_dataset_scores_higher():
    matching = rank_dataset(dataset(), intent(), today=date(2026, 7, 22))
    sparse = rank_dataset(
        dataset(
            "two",
            name="General statistics",
            description=None,
            provider=None,
            topics=[],
            geographic_coverage=None,
            temporal_coverage=None,
            formats=[],
            licence=None,
            update_frequency=None,
            last_modified=None,
            fields=[],
        ),
        intent(),
        today=date(2026, 7, 22),
    )
    assert matching.score > sparse.score
    assert matching.evidence.contributions["keywords"] > sparse.evidence.contributions["keywords"]


def test_deduplication_uses_datahub_urn():
    duplicate = dataset(name="Newer display name")
    ranked = rank_datasets([dataset(), duplicate], intent())
    assert len(ranked) == 1
    assert ranked[0].dataset.name == "Newer display name"


def test_ranking_excludes_candidates_without_topic_overlap():
    unrelated = dataset(
        "weather",
        name="Regional weather observations",
        description="Daily temperature and rainfall",
        provider="Meteorological Office",
        topics=["weather"],
        fields=["date", "temperature", "rainfall"],
    )

    ranked = rank_datasets([dataset(), unrelated], intent())

    assert [item.dataset.name for item in ranked] == ["UK regional house prices"]


def test_missing_metadata_becomes_limitations():
    item = rank_dataset(
        dataset(geographic_coverage=None, licence=None, fields=[]),
        intent(),
    )
    assert "Geographic coverage not provided" in item.limitations
    assert "Licence not provided" in item.limitations
    assert "Schema fields not provided" in item.limitations


def test_open_ended_temporal_coverage_matches_later_year():
    assert _temporal_match("1995 onwards", "2020–2020")


def test_disjoint_temporal_ranges_do_not_match():
    assert not _temporal_match("1995–2010", "2020–2024")


def test_keyword_matching_uses_whole_tokens():
    item = rank_dataset(
        dataset(name="Fair Market Rents", description="Rental estimates"),
        SearchIntent(core_subject="air", keywords=["air"], intended_use="Air quality"),
    )

    assert item.evidence.keyword_overlap == []


def test_uk_request_matches_constituent_country_coverage():
    item = rank_dataset(
        dataset(geographic_coverage="England and Wales; local authority"),
        intent(),
    )

    assert item.evidence.geography_match is True


def test_constraint_mismatches_are_exposed_as_limitations():
    requested = intent().model_copy(
        update={"time_range": "2020–2024", "preferred_formats": ["JSON"]}
    )
    item = rank_dataset(
        dataset(
            geographic_coverage="United States",
            temporal_coverage="1995–2010",
            formats=["CSV"],
        ),
        requested,
    )

    assert "Requested geography not matched" in item.limitations
    assert "Requested time range not matched" in item.limitations
    assert "Requested format not listed" in item.limitations


def test_open_licence_constraint_rejects_proprietary_licence():
    item = rank_dataset(dataset(licence="All rights reserved"), intent())

    assert item.evidence.licence_match is False
    assert "Open licence not confirmed" in item.limitations
