from __future__ import annotations

import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import httpx
from django.conf import settings

from compass.services.datahub.urns import stable_dataset_urn
from compass.services.domain import DatasetMetadata


class PortalUnavailable(RuntimeError):
    pass


class CatalogueImporter(ABC):
    source_portal: str

    def __init__(self, limit: int = 50) -> None:
        self.limit = max(1, min(limit, 500))

    @abstractmethod
    def collect(self) -> list[DatasetMetadata]: ...

    @staticmethod
    def _get_json(url: str, params: dict[str, Any] | None = None) -> Any:
        try:
            response = httpx.get(
                url, params=params, timeout=settings.EXTERNAL_REQUEST_TIMEOUT, follow_redirects=True
            )
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise PortalUnavailable(f"Public portal unavailable: {exc}") from exc


class FixturesImporter(CatalogueImporter):
    source_portal = "fixtures"

    def collect(self) -> list[DatasetMetadata]:
        path = Path(settings.BASE_DIR) / "fixtures" / "public_datasets" / "catalogue.json"
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            records = payload["records"]
            if not isinstance(records, list):
                raise TypeError("records must be a list")
            return [normalize_fixture(record) for record in records[: self.limit]]
        except (KeyError, TypeError, ValueError, OSError) as exc:
            raise PortalUnavailable(f"Fixture catalogue is malformed: {exc}") from exc


class CKANImporter(CatalogueImporter):
    endpoint: str

    def collect(self) -> list[DatasetMetadata]:
        payload = self._get_json(self.endpoint, {"rows": self.limit})
        if (
            not isinstance(payload, dict)
            or not payload.get("success")
            or not isinstance(payload.get("result", {}).get("results"), list)
        ):
            raise PortalUnavailable(f"{self.source_portal} returned a malformed CKAN response")
        records: list[DatasetMetadata] = []
        for package in payload["result"]["results"]:
            if not isinstance(package, dict):
                continue
            try:
                records.append(self.normalize(package))
            except (AttributeError, KeyError, TypeError, ValueError):
                continue
        return records

    def normalize(self, package: dict[str, Any]) -> DatasetMetadata:
        resources = package.get("resources") or []
        if not isinstance(resources, list):
            resources = []
        resources = [resource for resource in resources if isinstance(resource, dict)]
        formats = list(
            dict.fromkeys(
                str(resource.get("format", "")).upper()
                for resource in resources
                if resource.get("format")
            )
        )
        extras = {
            item.get("key", ""): item.get("value", "")
            for item in package.get("extras", [])
            if isinstance(item, dict)
        }
        organisation = package.get("organization") or {}
        if not isinstance(organisation, dict):
            organisation = {}
        source_id = str(package["id"])
        return DatasetMetadata(
            urn=stable_dataset_urn(self.source_portal, source_id),
            name=package.get("title") or package.get("name") or source_id,
            description=package.get("notes"),
            provider=organisation.get("title") or extras.get("publisher"),
            source_portal=self.source_portal,
            source_url=package.get("url")
            or f"{self.portal_base}/dataset/{package.get('name', source_id)}",
            topics=[
                tag.get("display_name") or tag.get("name")
                for tag in package.get("tags", [])
                if isinstance(tag, dict) and (tag.get("display_name") or tag.get("name"))
            ],
            geographic_coverage=extras.get("geographic_coverage") or extras.get("spatial"),
            temporal_coverage=extras.get("temporal_coverage") or extras.get("temporal"),
            formats=formats,
            licence=package.get("license_title") or package.get("license_id"),
            update_frequency=extras.get("update_frequency"),
            last_modified=(package.get("metadata_modified") or "")[:10] or None,
            language=extras.get("language") or "English",
            fields=_resource_fields(resources),
            custom_properties={"source_id": source_id, "fixture_status": "live portal response"},
        )


class DataGovUKImporter(CKANImporter):
    source_portal = "data.gov.uk"
    endpoint = "https://ckan.publishing.service.gov.uk/api/3/action/package_search"
    portal_base = "https://www.data.gov.uk"


class USDataGovImporter(CKANImporter):
    source_portal = "Data.gov"
    endpoint = "https://catalog.data.gov/api/3/action/package_search"
    portal_base = "https://catalog.data.gov"


class WorldBankImporter(CatalogueImporter):
    source_portal = "World Bank Open Data"

    def collect(self) -> list[DatasetMetadata]:
        payload = self._get_json(
            "https://api.worldbank.org/v2/indicator", {"format": "json", "per_page": self.limit}
        )
        if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[1], list):
            raise PortalUnavailable("World Bank returned a malformed indicator response")
        records: list[DatasetMetadata] = []
        for indicator in payload[1]:
            if not isinstance(indicator, dict):
                continue
            source_id = str(indicator.get("id", ""))
            if not source_id or not indicator.get("name"):
                continue
            topics = [
                topic.strip()
                for topic in str(indicator.get("topics", "")).split(";")
                if topic.strip()
            ]
            records.append(
                DatasetMetadata(
                    urn=stable_dataset_urn(self.source_portal, source_id),
                    name=indicator["name"],
                    description=indicator.get("sourceNote") or None,
                    provider=_world_bank_provider(indicator),
                    source_portal=self.source_portal,
                    source_url=f"https://data.worldbank.org/indicator/{source_id}",
                    topics=topics,
                    geographic_coverage="Global — country and economy level",
                    temporal_coverage=None,
                    formats=["API", "CSV", "XML"],
                    licence="CC BY 4.0 (subject to dataset-specific terms)",
                    update_frequency=None,
                    language="English",
                    fields=["country", "country_code", "year", "value", "indicator_code"],
                    custom_properties={
                        "source_id": source_id,
                        "fixture_status": "live portal response",
                    },
                )
            )
        return records


def _resource_fields(resources: list[dict[str, Any]]) -> list[str]:
    fields: list[str] = []
    for resource in resources:
        schema = resource.get("schema") or {}
        for field in schema.get("fields", []) if isinstance(schema, dict) else []:
            name = field.get("id") or field.get("name")
            if name and name not in fields:
                fields.append(str(name))
    return fields[:100]


def _world_bank_provider(indicator: dict[str, Any]) -> str:
    source = indicator.get("source") or {}
    if not isinstance(source, dict):
        return "World Bank"
    return source.get("value") or "World Bank"


def normalize_fixture(record: dict[str, Any]) -> DatasetMetadata:
    source_portal = record["source_portal"]
    source_id = str(record["source_id"])
    return DatasetMetadata(
        urn=stable_dataset_urn(source_portal, source_id),
        name=record["name"],
        description=record.get("description"),
        provider=record.get("provider"),
        source_portal=source_portal,
        source_url=record.get("source_url"),
        topics=record.get("topics", []),
        geographic_coverage=record.get("geographic_coverage"),
        temporal_coverage=record.get("temporal_coverage"),
        formats=record.get("formats", []),
        licence=record.get("licence"),
        update_frequency=record.get("update_frequency"),
        last_modified=record.get("last_modified"),
        language=record.get("language"),
        fields=record.get("fields", []),
        custom_properties={
            "source_id": source_id,
            "fixture_status": "static fixture — verify freshness at source URL",
            "fixture_snapshot": record.get("fixture_snapshot", "2026-07-22"),
        },
    )
