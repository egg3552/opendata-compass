from unittest.mock import Mock

import httpx
import pytest

from compass.services.datahub.mcp import (
    DataHubMCPClient,
    MCPError,
    MCPUnavailable,
    _find_dataset_urns,
    _safe_endpoint,
)


def test_find_dataset_urns_handles_nested_search_response():
    urn = "urn:li:dataset:(urn:li:dataPlatform:opendata,test.one,PROD)"
    payload = {"searchResults": [{"entity": {"urn": urn}}, {"entity": {"urn": "urn:li:chart:x"}}]}
    assert list(_find_dataset_urns(payload)) == [urn]


def test_client_wraps_connection_errors():
    client = DataHubMCPClient("http://localhost:1/mcp")
    request = httpx.Request("POST", client.url)
    client.client.post = Mock(side_effect=httpx.ConnectError("refused", request=request))
    with pytest.raises(MCPUnavailable, match="unavailable"):
        client.initialize()


def test_client_closes_when_initialization_fails():
    client = DataHubMCPClient("http://localhost:1/mcp")
    client.initialize = Mock(side_effect=MCPUnavailable("unavailable"))
    client.client.close = Mock()

    with pytest.raises(MCPUnavailable), client:
        pass

    client.client.close.assert_called_once()


def test_error_endpoint_does_not_expose_credentials_or_tokens():
    endpoint = _safe_endpoint("https://user:secret@example.test/mcp?token=private#fragment")
    assert endpoint == "https://example.test/mcp"


def test_malformed_tool_list_raises_protocol_error():
    client = DataHubMCPClient("http://localhost:8001/mcp")
    client._request = Mock(return_value={"tools": [{"description": "missing name"}]})

    with pytest.raises(MCPError, match="malformed tool list"):
        client.list_tools()


def test_event_stream_response_is_decoded():
    response = httpx.Response(
        200,
        headers={"content-type": "text/event-stream"},
        text='event: message\ndata: {"jsonrpc":"2.0","id":1,"result":{"tools":[]}}\n\n',
    )
    assert DataHubMCPClient._decode_response(response)["result"] == {"tools": []}
