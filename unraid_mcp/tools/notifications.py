"""Notification management tools.

This module provides tools for retrieving, listing, and sending system notifications.
"""

from typing import Any

from fastmcp import FastMCP

from ..config.logging import logger
from ..core.client import make_graphql_request
from ..core.exceptions import ToolError


def register_notification_tools(mcp: FastMCP) -> None:
    """Register all notification tools with the FastMCP instance.

    Args:
        mcp: FastMCP instance to register tools with
    """

    @mcp.tool()
    async def get_notifications_overview() -> dict[str, Any]:
        """Retrieves an overview of system notifications (unread and archive counts by severity)."""
        query = """
        query GetNotificationsOverview {
          notifications {
            overview {
              unread { info warning alert total }
              archive { info warning alert total }
            }
          }
        }
        """
        try:
            logger.info("Executing get_notifications_overview tool")
            response_data = await make_graphql_request(query)
            if response_data.get("notifications"):
                overview = response_data["notifications"].get("overview", {})
                return dict(overview) if isinstance(overview, dict) else {}
            return {}
        except Exception as e:
            logger.error(f"Error in get_notifications_overview: {e}", exc_info=True)
            raise ToolError(f"Failed to retrieve notifications overview: {str(e)}") from e

    @mcp.tool()
    async def list_notifications(
        type: str, offset: int, limit: int, importance: str | None = None
    ) -> list[dict[str, Any]]:
        """Lists notifications with filtering. Type: UNREAD/ARCHIVE. Importance: INFO/WARNING/ALERT."""
        query = """
        query ListNotifications($filter: NotificationFilter!) {
          notifications {
            list(filter: $filter) {
              id
              title
              subject
              description
              importance
              link
              type
              timestamp
              formattedTimestamp
            }
          }
        }
        """
        variables = {
            "filter": {
                "type": type.upper(),
                "offset": offset,
                "limit": limit,
                "importance": importance.upper() if importance else None,
            }
        }
        # Remove null importance from variables if not provided, as GraphQL might be strict
        if not importance:
            del variables["filter"]["importance"]

        try:
            logger.info(
                f"Executing list_notifications: type={type}, offset={offset}, limit={limit}, importance={importance}"
            )
            response_data = await make_graphql_request(query, variables)
            if response_data.get("notifications"):
                notifications_list = response_data["notifications"].get("list", [])
                return list(notifications_list) if isinstance(notifications_list, list) else []
            return []
        except Exception as e:
            logger.error(f"Error in list_notifications: {e}", exc_info=True)
            raise ToolError(f"Failed to list notifications: {str(e)}") from e

    @mcp.tool()
    async def get_warnings_and_alerts() -> list[dict[str, Any]]:
        """Lists the deduplicated unread warning and alert notifications."""
        query = """
        query GetWarningsAndAlerts {
          notifications {
            warningsAndAlerts {
              id
              title
              subject
              description
              importance
              link
              type
              timestamp
              formattedTimestamp
            }
          }
        }
        """
        try:
            logger.info("Executing get_warnings_and_alerts tool")
            response_data = await make_graphql_request(query)
            items = (response_data.get("notifications") or {}).get("warningsAndAlerts", [])
            return list(items) if isinstance(items, list) else []
        except Exception as e:
            logger.error(f"Error in get_warnings_and_alerts: {e}", exc_info=True)
            raise ToolError(f"Failed to retrieve warnings and alerts: {str(e)}") from e

    @mcp.tool()
    async def send_notification(
        subject: str,
        description: str,
        importance: str = "info",
        event: str = "Unraid MCP",
        link: str | None = None,
    ) -> dict[str, Any]:
        """
        Creates a system notification.

        Args:
            subject: Notification subject
            description: Notification body text
            importance: Importance level (info, warning, alert). "normal" is accepted as info.
            event: Notification title / event source name (default: "Unraid MCP")
            link: Optional link URL
        """
        mutation = """
        mutation CreateNotification($input: NotificationData!) {
          createNotification(input: $input) {
            id
            title
            subject
            description
            importance
            type
            timestamp
          }
        }
        """
        level = importance.upper()
        if level == "NORMAL":
            level = "INFO"
        if level not in ("INFO", "WARNING", "ALERT"):
            raise ToolError("Invalid importance. Must be 'info', 'warning' or 'alert'.")
        notification_input: dict[str, Any] = {
            "title": event,
            "subject": subject,
            "description": description,
            "importance": level,
        }
        if link:
            notification_input["link"] = link
        try:
            logger.info(f"Executing send_notification: {subject}")
            response_data = await make_graphql_request(mutation, {"input": notification_input})
            created = response_data.get("createNotification")
            if not isinstance(created, dict):
                raise ToolError("Notification was not created (unexpected response).")
            result = dict(created)
            result["success"] = True
            result["message"] = "Notification sent successfully"
            return result
        except Exception as e:
            logger.error(f"Error in send_notification: {e}", exc_info=True)
            raise ToolError(f"Failed to send notification: {str(e)}") from e

    @mcp.tool()
    async def archive_notification(notification_id: str) -> dict[str, Any]:
        """
        Archives (dismisses) an unread notification.

        Args:
            notification_id: ID of the notification to archive
        """
        mutation = """
        mutation ArchiveNotification($id: PrefixedID!) {
          archiveNotification(id: $id) {
            id
            title
            subject
            importance
            type
          }
        }
        """
        try:
            logger.info(f"Executing archive_notification: {notification_id}")
            response_data = await make_graphql_request(mutation, {"id": notification_id})
            archived = response_data.get("archiveNotification", {})
            return dict(archived) if isinstance(archived, dict) else {}
        except Exception as e:
            logger.error(f"Error in archive_notification: {e}", exc_info=True)
            raise ToolError(f"Failed to archive notification: {str(e)}") from e

    logger.info("Notification tools registered successfully")
