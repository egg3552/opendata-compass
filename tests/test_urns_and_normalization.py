from compass.services.datahub.mcp import normalize_mcp_entity
from compass.services.datahub.urns import stable_dataset_urn
from compass.services.importers.catalogues import FixturesImporter


def test_dataset_urn_is_deterministic_and_source_scoped():
    first = stable_dataset_urn("data.gov.uk", "A Dataset / 123")
    assert first == stable_dataset_urn("data.gov.uk", "A Dataset / 123")
    assert first != stable_dataset_urn("Data.gov", "A Dataset / 123")
    assert first.startswith("urn:li:dataset:(urn:li:dataPlatform:opendata,")


def test_fixture_has_at_least_40_valid_records():
    records = FixturesImporter(limit=100).collect()
    assert len(records) >= 40
    assert all(record.source_url for record in records)
    assert all("static fixture" in record.custom_properties["fixture_status"] for record in records)


def test_normalize_mcp_entity_reads_ingested_custom_properties():
    urn = stable_dataset_urn("data.gov.uk", "housing")
    entity = {
        "urn": urn,
        "properties": {
            "name": "Housing data",
            "description": "Prices by region",
            "externalUrl": "https://example.gov/housing",
            "customProperties": [
                {"key": "provider", "value": "Statistics Office"},
                {"key": "formats", "value": "CSV, API"},
                {"key": "last_modified", "value": "2026-01-02"},
            ],
        },
        "schemaMetadata": {"fields": [{"fieldPath": "region"}]},
        "globalTags": {
            "tags": [{"tag": {"urn": "urn:li:tag:housing", "properties": {"name": "housing"}}}]
        },
    }
    normalized = normalize_mcp_entity(entity)
    assert normalized.provider == "Statistics Office"
    assert normalized.formats == ["CSV", "API"]
    assert normalized.fields == ["region"]
    assert normalized.topics == ["housing"]
