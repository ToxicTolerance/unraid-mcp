"""Tests for tools updated to the Unraid API 4.37 schema."""

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from unraid_mcp.core import client as client_module
from unraid_mcp.core.exceptions import ToolError
from unraid_mcp.tools.docker import register_docker_tools
from unraid_mcp.tools.notifications import register_notification_tools
from unraid_mcp.tools.security import register_security_tools


def collect_tools(register: Any) -> dict[str, Any]:
    """Register tools on a mock FastMCP and return them by function name."""
    tools: dict[str, Any] = {}
    mock_mcp = MagicMock()

    def tool_decorator(*args: Any, **kwargs: Any) -> Any:
        def wrapper(func: Any) -> Any:
            tools[func.__name__] = func
            return func

        return wrapper

    mock_mcp.tool.side_effect = tool_decorator
    register(mock_mcp)
    return tools


async def test_create_api_key_uses_nested_mutation_and_roles() -> None:
    tools = collect_tools(register_security_tools)
    with patch(
        "unraid_mcp.tools.security.make_graphql_request", new_callable=AsyncMock
    ) as mock_request:
        mock_request.return_value = {"apiKey": {"create": {"id": "1", "name": "k", "key": "s"}}}
        result = await tools["create_api_key"]("k", roles=["viewer"])

    query, variables = mock_request.call_args.args
    assert "apiKey" in query and "create(input: $input)" in query
    assert variables == {"input": {"name": "k", "roles": ["VIEWER"]}}
    assert result["key"] == "s"


async def test_create_api_key_rejects_unknown_role() -> None:
    tools = collect_tools(register_security_tools)
    with pytest.raises(ToolError):
        await tools["create_api_key"]("k", roles=["READ_ONLY"])


async def test_delete_api_key_sends_id_list() -> None:
    tools = collect_tools(register_security_tools)
    with patch(
        "unraid_mcp.tools.security.make_graphql_request", new_callable=AsyncMock
    ) as mock_request:
        mock_request.return_value = {"apiKey": {"delete": True}}
        result = await tools["delete_api_key"]("abc")

    assert mock_request.call_args.args[1] == {"input": {"ids": ["abc"]}}
    assert result["success"] is True


async def test_send_notification_maps_to_create_notification() -> None:
    tools = collect_tools(register_notification_tools)
    with patch(
        "unraid_mcp.tools.notifications.make_graphql_request", new_callable=AsyncMock
    ) as mock_request:
        mock_request.return_value = {"createNotification": {"id": "n1", "importance": "INFO"}}
        result = await tools["send_notification"]("subj", "body", importance="normal")

    query, variables = mock_request.call_args.args
    assert "createNotification" in query
    assert variables["input"] == {
        "title": "Unraid MCP",
        "subject": "subj",
        "description": "body",
        "importance": "INFO",
    }
    assert result["success"] is True


async def test_docker_logs_resolves_container_name() -> None:
    tools = collect_tools(register_docker_tools)
    with patch(
        "unraid_mcp.tools.docker.make_graphql_request", new_callable=AsyncMock
    ) as mock_request:
        mock_request.side_effect = [
            {"docker": {"containers": [{"id": "host:abc", "names": ["/Jellyfin"]}]}},
            {"docker": {"logs": {"containerId": "host:abc", "lines": [], "cursor": None}}},
        ]
        result = await tools["get_docker_container_logs"]("jellyfin", tail=5)

    assert mock_request.call_args.args[1] == {"id": "host:abc", "tail": 5}
    assert result["containerId"] == "host:abc"


async def test_manage_docker_container_rejects_invalid_action() -> None:
    tools = collect_tools(register_docker_tools)
    with pytest.raises(ToolError):
        await tools["manage_docker_container"]("abc", "destroy")


async def test_post_is_replayed_on_http_to_https_redirect() -> None:
    seen: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.method, str(request.url)))
        if request.url.scheme == "http":
            return httpx.Response(302, headers={"location": "https://tower.local/graphql"})
        return httpx.Response(200, json={"data": {"ok": True}})

    real_client = httpx.AsyncClient

    def fake_client(**kwargs: Any) -> httpx.AsyncClient:
        return real_client(transport=httpx.MockTransport(handler))

    with (
        patch.object(client_module, "UNRAID_API_URL", "http://tower.local/graphql"),
        patch.object(client_module, "UNRAID_API_KEY", "key"),
        patch.object(client_module.httpx, "AsyncClient", fake_client),
    ):
        data = await client_module.make_graphql_request("query { ok }")

    assert data == {"ok": True}
    assert seen == [
        ("POST", "http://tower.local/graphql"),
        ("POST", "https://tower.local/graphql"),
    ]
