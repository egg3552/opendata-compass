from datahub.metadata.schema_classes import (
    DataPlatformInfoClass,
    DatasetPropertiesClass,
    GlobalTagsClass,
    SchemaMetadataClass,
)

from compass.services.datahub.ingestion import dataset_aspects, public_data_platform_aspect
from tests.test_ranking import dataset


def test_ingestion_builds_properties_tags_and_schema():
    aspects = dataset_aspects(dataset())
    assert any(isinstance(item.aspect, DatasetPropertiesClass) for item in aspects)
    assert any(isinstance(item.aspect, GlobalTagsClass) for item in aspects)
    assert any(isinstance(item.aspect, SchemaMetadataClass) for item in aspects)
    properties = next(
        item.aspect for item in aspects if isinstance(item.aspect, DatasetPropertiesClass)
    )
    assert properties.customProperties["provider"] == "Housing Statistics Office"
    assert properties.customProperties["formats"] == "CSV"


def test_ingestion_registers_custom_data_platform():
    proposal = public_data_platform_aspect()

    assert proposal.entityUrn == "urn:li:dataPlatform:opendata"
    assert isinstance(proposal.aspect, DataPlatformInfoClass)
    assert proposal.aspect.displayName == "Open Public Data"
