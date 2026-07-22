from __future__ import annotations

import json
import logging
from collections.abc import Iterable
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import httpx

from compass.services.domain import DatasetMetadata

logger = logging.getLogger(__name__)


class MCPError(RuntimeError):
    pass


class MCPUnavailable(MCPError):
    pass


class MCPToolUnavailable(MCPError):
    pass


class DataHubMCPClient:
    protocol_version = "2025-03-26"

    def __init__(self, url: str, timeout: float = 12) -> None:
        self.url = url
        self.client = httpx.Client(
            timeout=timeout, headers={"Accept": "application/json, text/event-stream"}
        )
        self._request_id = 0
        self._session_id: str | None = None
        self._tools: dict[str, dict[str, Any]] | None = None

    def __enter__(self) -> DataHubMCPClient:
        try:
            self.initialize()
        except Exception:
            self.client.close()
            raise
        return self

    def __exit__(self, *_args) -> None:
        self.client.close()

    def _post(self, payload: dict[str, Any], *, notification: bool = False) -> dict[str, Any]:
        headers = {"Content-Type": "application/json"}
        if self._session_id:
            headers["Mcp-Session-Id"] = self._session_id
        try:
            response = self.client.post(self.url, json=payload, headers=headers)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            endpoint = _safe_endpoint(self.url)
            raise MCPUnavailable(
                f"DataHub MCP server unavailable at {endpoint} ({type(exc).__name__})"
            ) from exc
        if session_id := response.headers.get("mcp-session-id"):
            self._session_id = session_id
        if notification or not response.content:
            return {}
        data = self._decode_response(response)
        if not isinstance(data, dict):
            raise MCPError("MCP server returned an invalid JSON-RPC response")
        if "error" in data:
            error = data["error"]
            detail = (
                error.get("message", "Unknown MCP error") if isinstance(error, dict) else str(error)
            )
            raise MCPError(detail)
        result = data.get("result", {})
        if not isinstance(result, dict):
            raise MCPError("MCP server returned an invalid JSON-RPC result")
        return result

    @staticmethod
    def _decode_response(response: httpx.Response) -> dict[str, Any]:
        content_type = response.headers.get("content-type", "")
        if "text/event-stream" not in content_type:
            try:
                return response.json()
            except ValueError as exc:
                raise MCPError("MCP server returned malformed JSON") from exc
        for line in response.text.splitlines():
            if line.startswith("data:"):
                try:
                    return json.loads(line[5:].strip())
                except json.JSONDecodeError as exc:
                    raise MCPError("MCP server returned malformed event data") from exc
        raise MCPError("MCP server returned an empty event stream")

    def _request(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self._request_id += 1
        return self._post(
            {"jsonrpc": "2.0", "id": self._request_id, "method": method, "params": params or {}}
        )

    def initialize(self) -> None:
        self._request(
            "initialize",
            {
                "protocolVersion": self.protocol_version,
                "capabilities": {},
                "clientInfo": {"name": "opendata-compass", "version": "0.1.0"},
            },
        )
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"}, notification=True)

    def list_tools(self, *, refresh: bool = False) -> dict[str, dict[str, Any]]:
        if self._tools is None or refresh:
            result = self._request("tools/list")
            tools = result.get("tools", [])
            if not isinstance(tools, list) or not all(
                isinstance(tool, dict) and isinstance(tool.get("name"), str) for tool in tools
            ):
                raise MCPError("MCP server returned a malformed tool list")
            self._tools = {tool["name"]: tool for tool in tools}
        return self._tools

    def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        if name not in self.list_tools():
            raise MCPToolUnavailable(f"The DataHub MCP server does not expose '{name}'.")
        result = self._request("tools/call", {"name": name, "arguments": arguments})
        if result.get("isError"):
            raise MCPError(_content_text(result) or f"MCP tool '{name}' failed")
        if "structuredContent" in result:
            structured = result["structuredContent"]
            if isinstance(structured, dict) and "result" in structured and len(structured) == 1:
                return structured["result"]
            return structured
        text = _content_text(result)
        if not text:
            return result
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return text

    def search(self, query: str, count: int = 20) -> list[str]:
        result = self.call_tool(
            "search",
            {"query": query, "filter": "entity_type = dataset", "num_results": min(count, 50)},
        )
        return list(dict.fromkeys(_find_dataset_urns(result)))

    def get_datasets(self, urns: list[str]) -> list[DatasetMetadata]:
        if not urns:
            return []
        result = self.call_tool("get_entities", {"urns": urns})
        entities = result if isinstance(result, list) else [result]
        datasets: list[DatasetMetadata] = []
        for entity in entities:
            if isinstance(entity, dict) and not entity.get("error"):
                try:
                    datasets.append(normalize_mcp_entity(entity))
                except (ValueError, TypeError) as exc:
                    logger.warning("Skipping malformed DataHub entity", extra={"error": str(exc)})
        return datasets

    def save_document(self, title: str, content: str, related_assets: list[str]) -> str:
        result = self.call_tool(
            "save_document",
            {
                "document_type": "Recommendation",
                "title": title,
                "content": content,
                "topics": ["open-data", "research-brief"],
                "related_assets": related_assets,
            },
        )
        if not isinstance(result, dict) or not result.get("success") or not result.get("urn"):
            message = result.get("message") if isinstance(result, dict) else str(result)
            raise MCPError(message or "DataHub did not confirm the saved document")
        return str(result["urn"])


def _content_text(result: dict[str, Any]) -> str:
    return "\n".join(
        str(block.get("text", ""))
        for block in result.get("content", [])
        if isinstance(block, dict) and block.get("type") == "text"
    ).strip()


def _safe_endpoint(url: str) -> str:
    """Return endpoint without credentials, query parameters, or fragments."""
    parsed = urlsplit(url)
    host = parsed.hostname or "unknown-host"
    if parsed.port:
        host = f"{host}:{parsed.port}"
    return urlunsplit((parsed.scheme, host, parsed.path, "", ""))


def _find_dataset_urns(value: Any) -> Iterable[str]:
    if isinstance(value, str):
        if value.startswith("urn:li:dataset:"):
            yield value
        return
    if isinstance(value, dict):
        for key, child in value.items():
            if key == "urn" and isinstance(child, str) and child.startswith("urn:li:dataset:"):
                yield child
            else:
                yield from _find_dataset_urns(child)
    elif isinstance(value, list):
        for child in value:
            yield from _find_dataset_urns(child)


def _tag_names(entity: dict[str, Any]) -> list[str]:
    values: list[str] = []
    tag_container = entity.get("globalTags") or entity.get("tags") or {}
    for association in tag_container.get("tags", []) if isinstance(tag_container, dict) else []:
        tag = association.get("tag", association) if isinstance(association, dict) else {}
        name = ((tag.get("properties") or {}).get("name") if isinstance(tag, dict) else None) or (
            tag.get("name") if isinstance(tag, dict) else None
        )
        urn = tag.get("urn") if isinstance(tag, dict) else None
        value = name or (urn.rsplit(":", 1)[-1] if urn else None)
        if value:
            values.append(str(value))
    return values


def normalize_mcp_entity(entity: dict[str, Any]) -> DatasetMetadata:
    properties = entity.get("properties") or entity.get("datasetProperties") or {}
    if not isinstance(properties, dict):
        properties = {}
    custom = properties.get("customProperties") or {}
    if isinstance(custom, list):
        custom = {
            item.get("key", ""): item.get("value", "") for item in custom if isinstance(item, dict)
        }
    if not isinstance(custom, dict):
        custom = {}
    schema = entity.get("schemaMetadata") or {}
    if not isinstance(schema, dict):
        schema = {}
    fields = [
        field.get("fieldPath")
        for field in schema.get("fields", [])
        if isinstance(field, dict) and field.get("fieldPath")
    ]
    formats = [part.strip() for part in custom.get("formats", "").split(",") if part.strip()]
    last_modified = custom.get("last_modified") or None
    external_url = properties.get("externalUrl") or properties.get("uri") or None
    return DatasetMetadata(
        urn=entity.get("urn"),
        name=properties.get("name")
        or entity.get("name")
        or entity.get("urn", "").rsplit(",", 2)[-2],
        description=properties.get("description"),
        provider=custom.get("provider") or _owner_name(entity),
        source_portal=custom.get("source_portal"),
        source_url=external_url,
        topics=_tag_names(entity),
        geographic_coverage=custom.get("geographic_coverage"),
        temporal_coverage=custom.get("temporal_coverage"),
        formats=formats,
        licence=custom.get("licence"),
        update_frequency=custom.get("update_frequency"),
        last_modified=last_modified,
        language=custom.get("language"),
        fields=fields,
        custom_properties={str(k): str(v) for k, v in custom.items()},
    )


def _owner_name(entity: dict[str, Any]) -> str | None:
    ownership = entity.get("ownership") or {}
    owners = ownership.get("owners", []) if isinstance(ownership, dict) else []
    if not owners:
        return None
    owner = owners[0].get("owner", {}) if isinstance(owners[0], dict) else {}
    return (owner.get("properties") or {}).get("displayName") or owner.get("username")
