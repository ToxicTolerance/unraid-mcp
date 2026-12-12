"""Security and access control tools.

This module provides tools for managing API keys and access controls.
"""

from typing import Any

from fastmcp import FastMCP

from ..config.logging import logger
from ..core.client import make_graphql_request
from ..core.exceptions import ToolError

VALID_ROLES = ["ADMIN", "CONNECT", "GUEST", "VIEWER"]

API_KEY_FIELDS = """
            id
            name
            description
            roles
            createdAt
            permissions { resource actions }
"""


def _normalize_roles(roles: list[str] | None) -> list[str] | None:
    """Upper-case and validate a list of API key roles."""
    if roles is None:
        return None
    normalized = [role.upper() for role in roles]
    invalid = [role for role in normalized if role not in VALID_ROLES]
    if invalid:
        raise ToolError(f"Invalid role(s) {invalid}. Must be one of {VALID_ROLES}.")
    return normalized


def register_security_tools(mcp: FastMCP) -> None:
    """Register all security tools with the FastMCP instance.

    Args:
        mcp: FastMCP instance to register tools with
    """

    @mcp.tool()
    async def get_api_keys() -> list[dict[str, Any]]:
        """Retrieves a list of all API keys with their roles and permissions.

        The secret key values are intentionally not returned.
        """
        query = f"""
        query GetApiKeys {{
          apiKeys {{
            {API_KEY_FIELDS}
          }}
        }}
        """
        try:
            logger.info("Executing get_api_keys tool")
            response_data = await make_graphql_request(query)
            api_keys = response_data.get("apiKeys", [])
            return list(api_keys) if isinstance(api_keys, list) else []
        except Exception as e:
            logger.error(f"Error in get_api_keys: {e}", exc_info=True)
            raise ToolError(f"Failed to retrieve API keys: {str(e)}") from e

    @mcp.tool()
    async def create_api_key(
        name: str,
        roles: list[str] | None = None,
        description: str | None = None,
        permissions: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """
        Creates a new API key. The secret key value is only returned by this call.

        Args:
            name: Name for the API key
            roles: Roles to grant (ADMIN, CONNECT, GUEST, VIEWER). Defaults to ["VIEWER"]
                when neither roles nor permissions are given.
            description: Optional description
            permissions: Optional fine-grained permissions, e.g.
                [{"resource": "DOCKER", "actions": ["READ_ANY"]}]
        """
        mutation = f"""
        mutation CreateApiKey($input: CreateApiKeyInput!) {{
          apiKey {{
            create(input: $input) {{
              key
              {API_KEY_FIELDS}
            }}
          }}
        }}
        """
        key_input: dict[str, Any] = {"name": name}
        normalized_roles = _normalize_roles(roles)
        if normalized_roles is None and not permissions:
            normalized_roles = ["VIEWER"]
        if normalized_roles is not None:
            key_input["roles"] = normalized_roles
        if description is not None:
            key_input["description"] = description
        if permissions:
            key_input["permissions"] = permissions
        try:
            logger.info(f"Executing create_api_key: {name}")
            response_data = await make_graphql_request(mutation, {"input": key_input})
            api_key = (response_data.get("apiKey") or {}).get("create", {})
            return dict(api_key) if isinstance(api_key, dict) else {}
        except Exception as e:
            logger.error(f"Error in create_api_key: {e}", exc_info=True)
            raise ToolError(f"Failed to create API key: {str(e)}") from e

    @mcp.tool()
    async def delete_api_key(key_id: str) -> dict[str, Any]:
        """
        Deletes an API key.

        Args:
            key_id: ID of the API key to delete
        """
        mutation = """
        mutation DeleteApiKey($input: DeleteApiKeyInput!) {
          apiKey {
            delete(input: $input)
          }
        }
        """
        variables = {"input": {"ids": [key_id]}}
        try:
            logger.info(f"Executing delete_api_key: {key_id}")
            response_data = await make_graphql_request(mutation, variables)
            success = bool((response_data.get("apiKey") or {}).get("delete", False))
            return {
                "success": success,
                "message": (
                    "API key deleted successfully" if success else "Failed to delete API key"
                ),
            }
        except Exception as e:
            logger.error(f"Error in delete_api_key: {e}", exc_info=True)
            raise ToolError(f"Failed to delete API key: {str(e)}") from e

    @mcp.tool()
    async def update_api_key(
        key_id: str,
        name: str | None = None,
        roles: list[str] | None = None,
        description: str | None = None,
        permissions: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """
        Updates an existing API key. Only the provided fields are changed.

        Args:
            key_id: ID of the API key to update
            name: New name (optional)
            roles: New list of roles: ADMIN, CONNECT, GUEST, VIEWER (optional)
            description: New description (optional)
            permissions: New fine-grained permissions (optional), e.g.
                [{"resource": "DOCKER", "actions": ["READ_ANY"]}]
        """
        mutation = f"""
        mutation UpdateApiKey($input: UpdateApiKeyInput!) {{
          apiKey {{
            update(input: $input) {{
              {API_KEY_FIELDS}
            }}
          }}
        }}
        """
        key_input: dict[str, Any] = {"id": key_id}
        if name is not None:
            key_input["name"] = name
        normalized_roles = _normalize_roles(roles)
        if normalized_roles is not None:
            key_input["roles"] = normalized_roles
        if description is not None:
            key_input["description"] = description
        if permissions is not None:
            key_input["permissions"] = permissions

        try:
            logger.info(f"Executing update_api_key: {key_id}")
            response_data = await make_graphql_request(mutation, {"input": key_input})
            api_key = (response_data.get("apiKey") or {}).get("update", {})
            return dict(api_key) if isinstance(api_key, dict) else {}
        except Exception as e:
            logger.error(f"Error in update_api_key: {e}", exc_info=True)
            raise ToolError(f"Failed to update API key: {str(e)}") from e

    logger.info("Security tools registered successfully")
