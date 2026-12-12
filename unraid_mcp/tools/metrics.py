"""System metrics tools.

This module provides tools for live system metrics: CPU and memory utilization,
temperature sensors, network throughput, network interfaces and system time.
"""

from typing import Any

from fastmcp import FastMCP

from ..config.logging import logger
from ..core.client import make_graphql_request
from ..core.exceptions import ToolError


def register_metrics_tools(mcp: FastMCP) -> None:
    """Register all metrics tools with the FastMCP instance.

    Args:
        mcp: FastMCP instance to register tools with
    """

    @mcp.tool()
    async def get_system_metrics() -> dict[str, Any]:
        """Retrieves current CPU and memory utilization."""
        query = """
        query GetSystemMetrics {
          metrics {
            cpu {
              percentTotal
              cpus { percentTotal percentUser percentSystem percentIdle }
            }
            memory {
              total
              used
              free
              available
              percentTotal
              swapTotal
              swapUsed
              swapFree
              percentSwapTotal
            }
          }
        }
        """
        try:
            logger.info("Executing get_system_metrics tool")
            response_data = await make_graphql_request(query)
            metrics = response_data.get("metrics", {})
            return dict(metrics) if isinstance(metrics, dict) else {}
        except Exception as e:
            logger.error(f"Error in get_system_metrics: {e}", exc_info=True)
            raise ToolError(f"Failed to retrieve system metrics: {str(e)}") from e

    @mcp.tool()
    async def get_temperatures() -> dict[str, Any]:
        """Retrieves temperature sensor readings (CPU, motherboard, disks, NVMe, GPU) and a summary.

        Requires Unraid API 4.30+ with temperature monitoring available.
        """
        query = """
        query GetTemperatures {
          metrics {
            temperature {
              summary {
                average
                warningCount
                criticalCount
                hottest { name type current { value unit status } }
                coolest { name type current { value unit status } }
              }
              sensors {
                id
                name
                type
                location
                warning
                critical
                current { value unit status timestamp }
              }
            }
          }
        }
        """
        try:
            logger.info("Executing get_temperatures tool")
            response_data = await make_graphql_request(query)
            temperature = (response_data.get("metrics") or {}).get("temperature")
            if not isinstance(temperature, dict):
                return {"available": False, "message": "No temperature data reported"}
            return dict(temperature)
        except Exception as e:
            logger.error(f"Error in get_temperatures: {e}", exc_info=True)
            raise ToolError(f"Failed to retrieve temperatures: {str(e)}") from e

    @mcp.tool()
    async def get_network_metrics(include_virtual: bool = False) -> list[dict[str, Any]]:
        """Retrieves live per-interface network throughput and error counters.

        Args:
            include_virtual: Include loopback, veth and vnet interfaces (default False)
        """
        query = """
        query GetNetworkMetrics {
          metrics {
            network {
              name
              operstate
              rxSec
              txSec
              utilizationPercent
              bytesReceived
              bytesSent
              receiveErrors
              transmitErrors
              receiveDropped
              transmitDropped
              lastUpdated
            }
          }
        }
        """
        try:
            logger.info("Executing get_network_metrics tool")
            response_data = await make_graphql_request(query)
            interfaces = (response_data.get("metrics") or {}).get("network", [])
            if not isinstance(interfaces, list):
                return []
            if include_virtual:
                return list(interfaces)
            return [
                iface
                for iface in interfaces
                if not str(iface.get("name", "")).startswith(("lo", "veth", "vnet"))
            ]
        except Exception as e:
            logger.error(f"Error in get_network_metrics: {e}", exc_info=True)
            raise ToolError(f"Failed to retrieve network metrics: {str(e)}") from e

    @mcp.tool()
    async def get_network_interfaces() -> list[dict[str, Any]]:
        """Retrieves the configuration of all network interfaces (addresses, speed, state)."""
        query = """
        query GetNetworkInterfaces {
          networkInterfaces {
            id
            name
            description
            macAddress
            mtu
            speed
            duplex
            operstate
            type
            vlanId
            status
            protocol
            ipAddress
            netmask
            gateway
            useDhcp
            ipv6Address
            ipv6Gateway
            useDhcp6
          }
        }
        """
        try:
            logger.info("Executing get_network_interfaces tool")
            response_data = await make_graphql_request(query)
            interfaces = response_data.get("networkInterfaces", [])
            return list(interfaces) if isinstance(interfaces, list) else []
        except Exception as e:
            logger.error(f"Error in get_network_interfaces: {e}", exc_info=True)
            raise ToolError(f"Failed to retrieve network interfaces: {str(e)}") from e

    @mcp.tool()
    async def get_system_time() -> dict[str, Any]:
        """Retrieves the server's current time, timezone and NTP configuration."""
        query = """
        query GetSystemTime {
          systemTime {
            currentTime
            timeZone
            useNtp
            ntpServers
          }
        }
        """
        try:
            logger.info("Executing get_system_time tool")
            response_data = await make_graphql_request(query)
            system_time = response_data.get("systemTime", {})
            return dict(system_time) if isinstance(system_time, dict) else {}
        except Exception as e:
            logger.error(f"Error in get_system_time: {e}", exc_info=True)
            raise ToolError(f"Failed to retrieve system time: {str(e)}") from e

    logger.info("Metrics tools registered successfully")
