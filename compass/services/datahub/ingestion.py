from __future__ import annotations

import json
from collections.abc import Iterable

from datahub.emitter.mce_builder import make_data_platform_urn, make_tag_urn
from datahub.emitter.mcp import MetadataChangeProposalWrapper
from datahub.emitter.rest_emitter import DatahubRestEmitter
from datahub.metadata.schema_classes import (
    DataPlatformInfoClass,
    DatasetPropertiesClass,
    GlobalTagsClass,
    OtherSchemaClass,
    PlatformTypeClass,
    SchemaFieldClass,
    SchemaFieldDataTypeClass,
    SchemaMetadataClass,
    StringTypeClass,
    TagAssociationClass,
    TagPropertiesClass,
)

from compass.services.domain import DatasetMetadata


class DataHubIngestionError(RuntimeError):
    pass


def public_data_platform_aspect() -> MetadataChangeProposalWrapper:
    return MetadataChangeProposalWrapper(
        entityUrn=make_data_platform_urn("opendata"),
        aspect=DataPlatformInfoClass(
            name="opendata",
            displayName="Open Public Data",
            type=PlatformTypeClass.OTHERS,
            datasetNameDelimiter=".",
        ),
    )


def dataset_aspects(dataset: DatasetMetadata) -> list[MetadataChangeProposalWrapper]:
    properties = DatasetPropertiesClass(
        name=dataset.name,
        description=dataset.description,
        externalUrl=str(dataset.source_url) if dataset.source_url else None,
        customProperties={
            key: str(value)
            for key, value in {
                "provider": dataset.provider or "",
                "source_portal": dataset.source_portal or "",
                "geographic_coverage": dataset.geographic_coverage or "",
                "temporal_coverage": dataset.temporal_coverage or "",
                "formats": ", ".join(dataset.formats),
                "licence": dataset.licence or "",
                "update_frequency": dataset.update_frequency or "",
                "last_modified": dataset.last_modified.isoformat() if dataset.last_modified else "",
                "language": dataset.language or "",
                **dataset.custom_properties,
            }.items()
            if value not in (None, "")
        },
    )
    aspects = [MetadataChangeProposalWrapper(entityUrn=dataset.urn, aspect=properties)]
    if dataset.topics:
        for tag in dataset.topics:
            aspects.append(
                MetadataChangeProposalWrapper(
                    entityUrn=make_tag_urn(tag),
                    aspect=TagPropertiesClass(
                        name=tag,
                        description="Topic supplied by the public dataset catalogue metadata.",
                    ),
                )
            )
        tags = GlobalTagsClass(
            tags=[TagAssociationClass(tag=make_tag_urn(tag)) for tag in dataset.topics]
        )
        aspects.append(MetadataChangeProposalWrapper(entityUrn=dataset.urn, aspect=tags))
    if dataset.fields:
        fields = [
            SchemaFieldClass(
                fieldPath=field,
                type=SchemaFieldDataTypeClass(type=StringTypeClass()),
                nativeDataType="string",
                description="Field reported by the source catalogue metadata.",
            )
            for field in dataset.fields
        ]
        schema = SchemaMetadataClass(
            schemaName=dataset.name,
            platform=make_data_platform_urn("opendata"),
            version=0,
            hash="",
            platformSchema=OtherSchemaClass(rawSchema=json.dumps(dataset.fields)),
            fields=fields,
        )
        aspects.append(MetadataChangeProposalWrapper(entityUrn=dataset.urn, aspect=schema))
    return aspects


def ingest_datasets(
    datasets: Iterable[DatasetMetadata], gms_url: str, token: str = "", timeout: float = 12
) -> int:
    emitter = DatahubRestEmitter(gms_url, token=token or None, timeout_sec=timeout)
    emitted = 0
    try:
        emitter.test_connection()
        emitter.emit_mcp(public_data_platform_aspect())
        for dataset in datasets:
            for proposal in dataset_aspects(dataset):
                emitter.emit_mcp(proposal)
            emitted += 1
    except Exception as exc:
        raise DataHubIngestionError(f"DataHub ingestion failed: {exc}") from exc
    finally:
        emitter.close()
    return emitted
