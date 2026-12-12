"""Docker container management tools.

This module provides tools for Docker container lifecycle and management
including listing containers with caching options, start/stop operations,
and detailed container information retrieval.
"""

from typing import Any

import httpx
from fastmcp import FastMCP

from ..config.logging import logger
from ..core.client import make_graphql_request
from ..core.exceptions import ToolError

# Image pulls and registry digest checks can take minutes
DOCKER_UPDATE_TIMEOUT = httpx.Timeout(10.0, read=600.0, connect=5.0)


def find_container_by_identifier(
    container_identifier: str, containers: list[dict[str, Any]]
) -> dict[str, Any] | None:
    """Find a container by ID or name with fuzzy matching.

    Args:
        container_identifier: Container ID or name to find
        containers: List of container dictionaries to search

    Returns:
        Container dictionary if found, None otherwise
    """
    if not containers:
        return None

    # Exact matches first
    for container in containers:
        if container.get("id") == container_identifier:
            return container

        # Check all names for exact match
        names = container.get("names", [])
        if container_identifier in names:
            return container

    # Fuzzy matching - case insensitive partial matches
    container_identifier_lower = container_identifier.lower()
    for container in containers:
        names = container.get("names", [])
        for name in names:
            if (
                container_identifier_lower in name.lower()
                or name.lower() in container_identifier_lower
            ):
                logger.info(
                    f"Found container via fuzzy match: '{container_identifier}' -> '{name}'"
                )
                return container

    return None


def get_available_container_names(containers: list[dict[str, Any]]) -> list[str]:
    """Extract all available container names for error reporting.

    Args:
        containers: List of container dictionaries

    Returns:
        List of container names
    """
    names = []
    for container in containers:
        container_names = container.get("names", [])
        names.extend(container_names)
    return names


VALID_CONTAINER_ACTIONS = ["start", "stop", "restart", "pause", "unpause"]


async def resolve_container_id(container_identifier: str) -> str:
    """Resolve a container name or ID to the container's PrefixedID.

    Raises:
        ToolError: If no container matches the identifier
    """
    query = """
    query ResolveContainerID {
      docker {
        containers {
          id
          names
        }
      }
    }
    """
    response = await make_graphql_request(query)
    containers = (response.get("docker") or {}).get("containers", [])
    container = find_container_by_identifier(container_identifier, containers)
    if not container:
        error_msg = f"Container '{container_identifier}' not found."
        available_names = get_available_container_names(containers)
        if available_names:
            error_msg += f" Available containers: {', '.join(available_names[:10])}"
        raise ToolError(error_msg)
    return str(container.get("id", ""))


def register_docker_tools(mcp: FastMCP) -> None:
    """Register all Docker tools with the FastMCP instance.

    Args:
        mcp: FastMCP instance to register tools with
    """

    @mcp.tool()
    async def list_docker_containers() -> list[dict[str, Any]]:
        """Lists all Docker containers on the Unraid system.

        Returns:
            List of Docker container information dictionaries
        """
        query = """
        query ListDockerContainers {
          docker {
            containers(skipCache: false) {
              id
              names
              image
              imageId
              command
              created
              state
              status
              autoStart
              isUpdateAvailable
              isRebuildReady
              webUiUrl
              ports {
                ip
                privatePort
                publicPort
                type
              }
            }
          }
        }
        """
        try:
            logger.info("Executing list_docker_containers tool")
            response_data = await make_graphql_request(query)
            if response_data.get("docker"):
                containers = response_data["docker"].get("containers", [])
                return list(containers) if isinstance(containers, list) else []
            return []
        except Exception as e:
            logger.error(f"Error in list_docker_containers: {e}", exc_info=True)
            raise ToolError(f"Failed to list Docker containers: {str(e)}") from e

    @mcp.tool()
    async def manage_docker_container(container_id: str, action: str) -> dict[str, Any]:
        """Starts, stops, restarts, pauses or unpauses a specific Docker container.

        Args:
            container_id: Container ID or name to manage
            action: Action to perform - 'start', 'stop', 'restart', 'pause' or 'unpause'

        Returns:
            Dict containing operation result and container information
        """
        import asyncio

        if action.lower() not in VALID_CONTAINER_ACTIONS:
            logger.warning(f"Invalid action '{action}' for manage_docker_container")
            raise ToolError(f"Invalid action. Must be one of {VALID_CONTAINER_ACTIONS}.")

        mutation_name = action.lower()

        # Step 1: Execute the operation mutation
        operation_query = f"""
        mutation ManageDockerContainer($id: PrefixedID!) {{
          docker {{
            {mutation_name}(id: $id) {{
              id
              names
              state
              status
            }}
          }}
        }}
        """

        variables = {"id": container_id}

        try:
            logger.info(f"Executing manage_docker_container: action={action}, id={container_id}")

            # Step 1: Resolve container identifier to actual container ID if needed
            actual_container_id = container_id
            # Simple heuristic: if it doesn't look like a long ID, try to resolve it
            if len(container_id) < 64 or ":" not in container_id:
                # This looks like a name, not a full container ID - need to resolve it
                logger.info(
                    f"Resolving container identifier '{container_id}' to actual container ID"
                )
                list_query = """
                query ResolveContainerID {
                  docker {
                    containers(skipCache: true) {
                      id
                      names
                    }
                  }
                }
                """
                list_response = await make_graphql_request(list_query)
                if list_response.get("docker"):
                    containers = list_response["docker"].get("containers", [])
                    resolved_container = find_container_by_identifier(container_id, containers)
                    if resolved_container:
                        actual_container_id = str(resolved_container.get("id", ""))
                        logger.info(
                            f"Resolved '{container_id}' to container ID: {actual_container_id}"
                        )
                    else:
                        available_names = get_available_container_names(containers)
                        error_msg = f"Container '{container_id}' not found for {action} operation."
                        if available_names:
                            error_msg += f" Available containers: {', '.join(available_names[:10])}"
                        raise ToolError(error_msg)

            # Update variables with the actual container ID
            variables = {"id": actual_container_id}

            # Execute the operation with idempotent error handling
            operation_context = {"operation": action}
            operation_response = await make_graphql_request(
                operation_query, variables, operation_context=operation_context
            )

            # Handle idempotent success case
            if operation_response.get("idempotent_success"):
                logger.info(
                    f"Container {action} operation was idempotent: {operation_response.get('message')}"
                )
                # Get current container state since the operation was already complete
                try:
                    list_query = """
                    query GetContainerStateAfterIdempotent($skipCache: Boolean!) {
                      docker {
                        containers(skipCache: $skipCache) {
                          id
                          names
                          image
                          state
                          status
                          autoStart
                        }
                      }
                    }
                    """
                    list_response = await make_graphql_request(list_query, {"skipCache": True})

                    if list_response.get("docker"):
                        containers = list_response["docker"].get("containers", [])
                        container = find_container_by_identifier(container_id, containers)

                        if container:
                            # Merge container details into top level
                            result = dict(container)
                            result["success"] = True
                            result["message"] = f"Container {action} operation was already complete - current state returned"
                            result["idempotent"] = True
                            return result

                except Exception as lookup_error:
                    logger.warning(
                        f"Could not retrieve container state after idempotent operation: {lookup_error}"
                    )

                return {
                    "id": container_id,
                    "success": True,
                    "message": f"Container {action} operation was already complete",
                    "idempotent": True,
                }

            # Handle normal successful operation
            if not (
                operation_response.get("docker") and operation_response["docker"].get(mutation_name)
            ):
                raise ToolError(f"Failed to execute {action} operation on container")

            # Normal successful operation - the mutation succeeded
            logger.info(f"Container {action} operation completed for {container_id}")

            # Step 2: Wait briefly for state to propagate, then fetch current container details
            await asyncio.sleep(1.0)  # Give the container state time to update

            # Step 3: Try to get updated container details with retry logic
            max_retries = 3
            retry_delay = 1.0

            for attempt in range(max_retries):
                try:
                    # Query all containers and find the one we just operated on
                    list_query = """
                    query GetUpdatedContainerState($skipCache: Boolean!) {
                      docker {
                        containers(skipCache: $skipCache) {
                          id
                          names
                          image
                          state
                          status
                          autoStart
                        }
                      }
                    }
                    """

                    # Skip cache to get fresh data
                    list_response = await make_graphql_request(list_query, {"skipCache": True})

                    if list_response.get("docker"):
                        containers = list_response["docker"].get("containers", [])

                        # Find the container using our helper function
                        container = find_container_by_identifier(container_id, containers)
                        if container:
                            logger.info(f"Found updated container state for {container_id}")
                            # Merge container details into top level
                            result = dict(container)
                            result["success"] = True
                            result["message"] = f"Container {action} operation completed successfully"
                            return result

                    # If not found in this attempt, wait and retry
                    if attempt < max_retries - 1:
                        logger.warning(
                            f"Container {container_id} not found after {action}, retrying in {retry_delay}s (attempt {attempt + 1}/{max_retries})"
                        )
                        await asyncio.sleep(retry_delay)
                        retry_delay *= 1.5  # Exponential backoff

                except Exception as query_error:
                    logger.warning(
                        f"Error querying updated container state (attempt {attempt + 1}): {query_error}"
                    )
                    if attempt < max_retries - 1:
                        await asyncio.sleep(retry_delay)
                        retry_delay *= 1.5
                    else:
                        # On final attempt failure, still return operation success
                        logger.warning(
                            f"Could not retrieve updated container details after {action}, but operation succeeded"
                        )
                        return {
                            "id": container_id,
                            "success": True,
                            "message": f"Container {action} operation completed, but updated state could not be retrieved",
                            "warning": "Container state query failed after operation - this may be due to timing or the container not being found in the updated state",
                        }

            # If we get here, all retries failed to find the container
            logger.warning(
                f"Container {container_id} not found in any retry attempt after {action}"
            )
            return {
                "id": container_id,
                "success": True,
                "message": f"Container {action} operation completed, but container not found in subsequent queries",
                "warning": "Container not found in updated state - this may indicate the operation succeeded but container is no longer listed",
            }

        except Exception as e:
            logger.error(f"Error in manage_docker_container ({action}): {e}", exc_info=True)
            raise ToolError(f"Failed to {action} Docker container: {str(e)}") from e

    @mcp.tool()
    async def get_docker_container_details(container_identifier: str) -> dict[str, Any]:
        """Retrieves detailed information for a specific Docker container by its ID or name.

        Args:
            container_identifier: Container ID or name to retrieve details for

        Returns:
            Dict containing detailed container information
        """
        # This tool fetches all containers and then filters by ID or name.
        # More detailed query for a single container if found:
        detailed_query_fields = """
              id
              names
              image
              imageId
              command
              created
              ports { ip privatePort publicPort type }
              sizeRootFs
              labels
              state
              status
              hostConfig { networkMode }
              networkSettings
              mounts
              autoStart
              autoStartOrder
              autoStartWait
              isUpdateAvailable
              isRebuildReady
              isOrphaned
              lanIpPorts
              webUiUrl
              iconUrl
              projectUrl
              supportUrl
              registryUrl
              templatePath
              shell
              sizeRw
              sizeLog
              tailscaleEnabled
        """

        # Fetch all containers first
        list_query = f"""
        query GetAllContainerDetailsForFiltering {{
          docker {{
            containers(skipCache: false) {{
              {detailed_query_fields}
            }}
          }}
        }}
        """
        try:
            logger.info(
                f"Executing get_docker_container_details for identifier: {container_identifier}"
            )
            response_data = await make_graphql_request(list_query)

            containers = []
            if response_data.get("docker"):
                containers = response_data["docker"].get("containers", [])

            # Use our enhanced container lookup
            container = find_container_by_identifier(container_identifier, containers)
            if container:
                logger.info(f"Found container {container_identifier}")
                return container

            # Container not found - provide helpful error message with available containers
            available_names = get_available_container_names(containers)
            logger.warning(f"Container with identifier '{container_identifier}' not found.")
            logger.info(f"Available containers: {available_names}")

            error_msg = f"Container '{container_identifier}' not found."
            if available_names:
                error_msg += (
                    f" Available containers: {', '.join(available_names[:10])}"  # Limit to first 10
                )
                if len(available_names) > 10:
                    error_msg += f" (and {len(available_names) - 10} more)"
            else:
                error_msg += " No containers are currently available."

            raise ToolError(error_msg)

        except Exception as e:
            logger.error(f"Error in get_docker_container_details: {e}", exc_info=True)
            raise ToolError(f"Failed to retrieve Docker container details: {str(e)}") from e

    @mcp.tool()
    async def get_docker_container_logs(
        container_identifier: str, tail: int = 100, since: str | None = None
    ) -> dict[str, Any]:
        """Retrieves recent log lines of a Docker container.

        Args:
            container_identifier: Container ID or name
            tail: Number of most recent lines to return (default 100)
            since: Optional ISO-8601 timestamp (or the cursor of a previous call) to
                only return lines after that point

        Returns:
            Dict with containerId, lines (timestamp, message) and a cursor for follow-up calls
        """
        query = """
        query GetDockerContainerLogs($id: PrefixedID!, $since: DateTime, $tail: Int) {
          docker {
            logs(id: $id, since: $since, tail: $tail) {
              containerId
              cursor
              lines { timestamp message }
            }
          }
        }
        """
        try:
            logger.info(f"Executing get_docker_container_logs for {container_identifier}")
            variables: dict[str, Any] = {
                "id": await resolve_container_id(container_identifier),
                "tail": tail,
            }
            if since:
                variables["since"] = since
            response_data = await make_graphql_request(query, variables)
            logs = (response_data.get("docker") or {}).get("logs", {})
            return dict(logs) if isinstance(logs, dict) else {}
        except Exception as e:
            logger.error(f"Error in get_docker_container_logs: {e}", exc_info=True)
            raise ToolError(f"Failed to retrieve Docker container logs: {str(e)}") from e

    @mcp.tool()
    async def get_docker_update_statuses() -> list[dict[str, Any]]:
        """Lists the image update status of every Docker container.

        Returns:
            List of {name, updateStatus} where updateStatus is UP_TO_DATE,
            UPDATE_AVAILABLE, REBUILD_READY or UNKNOWN
        """
        query = """
        query GetDockerUpdateStatuses {
          docker {
            containerUpdateStatuses { name updateStatus }
          }
        }
        """
        try:
            logger.info("Executing get_docker_update_statuses tool")
            response_data = await make_graphql_request(query, custom_timeout=DOCKER_UPDATE_TIMEOUT)
            statuses = (response_data.get("docker") or {}).get("containerUpdateStatuses", [])
            return list(statuses) if isinstance(statuses, list) else []
        except Exception as e:
            logger.error(f"Error in get_docker_update_statuses: {e}", exc_info=True)
            raise ToolError(f"Failed to retrieve Docker update statuses: {str(e)}") from e

    @mcp.tool()
    async def update_docker_container(container_identifier: str) -> dict[str, Any]:
        """Updates a Docker container to the latest version of its image.

        This pulls the new image and recreates the container, which restarts it.

        Args:
            container_identifier: Container ID or name to update

        Returns:
            Dict with the updated container's state
        """
        mutation = """
        mutation UpdateDockerContainer($id: PrefixedID!) {
          docker {
            updateContainer(id: $id) {
              id
              names
              image
              state
              status
              isUpdateAvailable
            }
          }
        }
        """
        try:
            logger.info(f"Executing update_docker_container for {container_identifier}")
            container_id = await resolve_container_id(container_identifier)
            response_data = await make_graphql_request(
                mutation, {"id": container_id}, custom_timeout=DOCKER_UPDATE_TIMEOUT
            )
            updated = (response_data.get("docker") or {}).get("updateContainer")
            if not isinstance(updated, dict):
                raise ToolError("Unexpected response from update operation")
            result = dict(updated)
            result["success"] = True
            result["message"] = "Container updated successfully"
            return result
        except Exception as e:
            logger.error(f"Error in update_docker_container: {e}", exc_info=True)
            raise ToolError(f"Failed to update Docker container: {str(e)}") from e

    @mcp.tool()
    async def get_docker_port_conflicts() -> dict[str, Any]:
        """Lists port conflicts between Docker containers.

        Returns:
            Dict with containerPorts and lanPorts conflict lists
        """
        query = """
        query GetDockerPortConflicts {
          docker {
            portConflicts {
              containerPorts { privatePort type containers { id name } }
              lanPorts { lanIpPort publicPort type containers { id name } }
            }
          }
        }
        """
        try:
            logger.info("Executing get_docker_port_conflicts tool")
            response_data = await make_graphql_request(query)
            conflicts = (response_data.get("docker") or {}).get("portConflicts", {})
            return dict(conflicts) if isinstance(conflicts, dict) else {}
        except Exception as e:
            logger.error(f"Error in get_docker_port_conflicts: {e}", exc_info=True)
            raise ToolError(f"Failed to retrieve Docker port conflicts: {str(e)}") from e

    logger.info("Docker tools registered successfully")
