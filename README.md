# 🚀 Unraid MCP Server

[![Python Version](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastMCP](https://img.shields.io/badge/FastMCP-2.11.2+-green.svg)](https://github.com/jlowin/fastmcp)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**A powerful MCP (Model Context Protocol) server that provides comprehensive tools to interact with an Unraid server's GraphQL API.**

> [!NOTE]
> This repository is a fork of [jmagar/unraid-mcp](https://github.com/jmagar/unraid-mcp) but with the currently up-to-date GraphQL schema.

## ✨ Features

- 🔧 **55 Tools**: Complete Unraid management through MCP protocol
- 🧩 **Claude Code Plugin**: Installable as a plugin for Claude Code (CLI and VS Code)
- ✅ **Current Schema**: Verified against Unraid API 4.37.13 (Unraid 7.2)
- 🏗️ **Modular Architecture**: Clean, maintainable, and extensible codebase  
- ⚡ **High Performance**: Async/concurrent operations with optimized timeouts
- 🔄 **Real-time Data**: WebSocket subscriptions for live log streaming
- 📊 **Health Monitoring**: Comprehensive system diagnostics and status
- 🐳 **Docker Ready**: Full containerization support with Docker Compose
- 🔒 **Secure**: Proper SSL/TLS configuration and API key management
- 📝 **Rich Logging**: Structured logging with rotation and multiple levels

---

## 📋 Table of Contents

- [Quick Start](#-quick-start)
- [Installation](#-installation)
- [Claude Code Plugin](#-claude-code-plugin)
- [Configuration](#-configuration)
- [Available Tools & Resources](#-available-tools--resources)
- [Development](#-development)
- [Architecture](#-architecture)
- [Troubleshooting](#-troubleshooting)

---

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose (recommended)
- OR Python 3.10+ with [uv](https://github.com/astral-sh/uv) for development
- Unraid server with GraphQL API enabled

### 1. Clone Repository
```bash
git clone https://github.com/ToxicTolerance/unraid-mcp
cd unraid-mcp
```

### 2. Configure Environment
```bash
cp .env.example .env
# Edit .env with your Unraid API details
```

### 3. Deploy with Docker (Recommended)
```bash
# Start with Docker Compose
docker compose up -d

# View logs
docker compose logs -f unraid-mcp
```

### OR 3. Run for Development
```bash
# Install dependencies
uv sync

# Run development server
./dev.sh
```

---

## 📦 Installation

### 🐳 Docker Deployment (Recommended)

The easiest way to run the Unraid MCP Server is with Docker:

```bash
# Clone repository
git clone https://github.com/ToxicTolerance/unraid-mcp
cd unraid-mcp

# Set required environment variables
export UNRAID_API_URL="http://your-unraid-server/graphql"
export UNRAID_API_KEY="your_api_key_here"

# Deploy with Docker Compose
docker compose up -d

# View logs
docker compose logs -f unraid-mcp
```

#### Manual Docker Build
```bash
# Build and run manually
docker build -t unraid-mcp-server .
docker run -d --name unraid-mcp \
  --restart unless-stopped \
  -p 6970:6970 \
  -e UNRAID_API_URL="http://your-unraid-server/graphql" \
  -e UNRAID_API_KEY="your_api_key_here" \
  unraid-mcp-server
```

### 🔧 Development Installation

For development and testing:

```bash
# Clone repository
git clone https://github.com/ToxicTolerance/unraid-mcp
cd unraid-mcp

# Install dependencies with uv
uv sync

# Install development dependencies  
uv sync --extra dev

# Configure environment
cp .env.example .env
# Edit .env with your settings

# Run development server
./dev.sh
```

---

## 🧩 Claude Code Plugin

This repository is also a [Claude Code](https://claude.com/claude-code) plugin and its own
single-plugin marketplace. It runs the server over stdio, so no Docker or open port is needed.
Requires [uv](https://github.com/astral-sh/uv) on your `PATH`.

### Install (Claude Code CLI or the VS Code extension)

In the Claude Code prompt box:

```text
/plugin marketplace add ToxicTolerance/unraid-mcp
/plugin install unraid-mcp@unraid-mcp
```

To install from a local clone instead, pass its path:
`/plugin marketplace add C:\path\to\unraid-mcp`.

On install you are asked for the **Unraid API URL** (e.g. `https://192.168.1.10/graphql`), the
**API key** (stored in your credential store, not in settings files) and whether to
**verify SSL** (`false` for self-signed certificates). Change them later via `/plugin` →
*Configure options*. The first start creates a Python environment, which can take a minute.

### Alternative: plain MCP server (no plugin)

```bash
claude mcp add --transport stdio --scope user \
  --env UNRAID_MCP_TRANSPORT=stdio \
  --env UNRAID_API_URL=https://your-unraid-server/graphql \
  --env UNRAID_API_KEY=your_api_key \
  unraid -- uv run --directory /path/to/unraid-mcp unraid-mcp-server
```

If a `.env` file exists in the clone, the URL and key can be omitted from the command.

---

## ⚙️ Configuration

### Environment Variables

Create `.env` file in the project root:

```bash
# Core API Configuration (Required)
UNRAID_API_URL=https://your-unraid-server-url/graphql
UNRAID_API_KEY=your_unraid_api_key

# MCP Server Settings
UNRAID_MCP_TRANSPORT=streamable-http  # streamable-http (recommended), sse (deprecated), stdio
UNRAID_MCP_HOST=0.0.0.0
UNRAID_MCP_PORT=6970

# Logging Configuration
UNRAID_MCP_LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR
UNRAID_MCP_LOG_FILE=unraid-mcp.log

# SSL/TLS Configuration  
UNRAID_VERIFY_SSL=true  # true, false, or path to CA bundle

# Optional: Log Stream Configuration
# UNRAID_AUTOSTART_LOG_PATH=/var/log/syslog  # Path for log streaming resource
```

### Transport Options

| Transport | Description | Use Case |
|-----------|-------------|----------|
| `streamable-http` | HTTP-based (recommended) | Most compatible, best performance |
| `sse` | Server-Sent Events (deprecated) | Legacy support only |
| `stdio` | Standard I/O | Direct integration scenarios |

---

## 🛠️ Available Tools & Resources

### System Information & Status
- `get_system_info()` - Comprehensive system, OS, CPU, memory, hardware info
- `get_array_status()` - Storage array status, capacity, and disk details
- `get_unraid_variables()` - System variables and settings
- `get_network_config()` - Network configuration and access URLs
- `get_registration_info()` - Unraid registration details

### Metrics
- `get_system_metrics()` - Current CPU and memory utilization
- `get_temperatures()` - Temperature sensors (CPU, board, disks, NVMe) with summary
- `get_network_metrics(include_virtual)` - Live per-interface throughput and error counters
- `get_network_interfaces()` - Interface configuration (addresses, speed, state)
- `get_system_time()` - Server time, timezone and NTP configuration

### Storage Management
- `get_shares_info()` - User shares information
- `list_physical_disks()` - Physical disk discovery
- `get_disk_details(disk_id)` - SMART data and detailed disk info
- `list_available_log_files()` - Available system logs
- `get_logs(log_file_path, tail_lines)` - Log file content retrieval
- `start_parity_check(correct)` / `pause_parity_check()` / `resume_parity_check()` / `cancel_parity_check()` - Parity check control

### Docker Container Management
- `list_docker_containers()` - List all containers, including update availability
- `manage_docker_container(container_id, action)` - start / stop / restart / pause / unpause (by ID or name)
- `get_docker_container_details(container_identifier)` - Detailed container information
- `get_docker_container_logs(container_identifier, tail, since)` - Recent container log lines
- `get_docker_update_statuses()` - Image update status of every container
- `update_docker_container(container_identifier)` - Pull the latest image and recreate the container
- `get_docker_port_conflicts()` - Port conflicts between containers

### Virtual Machine Management
- `list_vms()` - List all VMs and their states
- `manage_vm(vm_id, action)` - VM lifecycle (start/stop/pause/resume/forceStop/reboot/reset)
- `get_vm_details(vm_identifier)` - Detailed VM information

### Cloud Storage (RClone)
- `list_rclone_remotes()` - List configured remotes
- `get_rclone_config_form(provider_type)` - Configuration schemas
- `create_rclone_remote(...)` - Create new remote
- `delete_rclone_remote(name)` - Remove existing remote

### Health Monitoring
- `health_check()` - Comprehensive system health assessment

### Connect Management
- `get_connect_status()` - Unraid Connect status and settings
- `update_connect_settings(...)` - Update Connect settings
- `sign_in_connect(...)` / `sign_out_connect()` - Connect sign-in management

### Notifications
- `get_notifications_overview()` - Notification counts by severity
- `list_notifications(type, offset, limit, importance)` - Filtered notification listing
- `get_warnings_and_alerts()` - Deduplicated unread warnings and alerts
- `send_notification(subject, description, importance, event, link)` - Create a notification
- `archive_notification(notification_id)` - Archive (dismiss) a notification

### Plugins
- `list_plugins()` - List installed API plugins
- `add_plugin(names, restart)` / `remove_plugin(names, restart)` - Manage API plugins

### Security
- `get_api_keys()` - List API keys with roles and permissions (secrets are not returned)
- `create_api_key(name, roles, description, permissions)` - Create an API key
- `update_api_key(key_id, ...)` - Update name, roles, description or permissions
- `delete_api_key(key_id)` - Delete an API key

### UPS Management
- `get_ups_devices()` - UPS status and metrics
- `get_ups_config()` - UPS configuration
- `configure_ups(config)` - Update UPS configuration

### Real-time Subscriptions & Resources
- `test_subscription_query(query)` - Test GraphQL subscriptions
- `diagnose_subscriptions()` - Subscription system diagnostics

### MCP Resources (Real-time Data)
- `unraid://logs/stream` - Live log streaming from `/var/log/syslog` with WebSocket subscriptions

> **Note**: MCP Resources provide real-time data streams that can be accessed via MCP clients. The log stream resource automatically connects to your Unraid system logs and provides live updates.

---


## 🔧 Development

### Project Structure
```
unraid-mcp/
├── unraid_mcp/               # Main package
│   ├── main.py               # Entry point
│   ├── config/               # Configuration management
│   │   ├── settings.py       # Environment & settings
│   │   └── logging.py        # Logging setup
│   ├── core/                 # Core infrastructure  
│   │   ├── client.py         # GraphQL client
│   │   ├── exceptions.py     # Custom exceptions
│   │   └── types.py          # Shared data types
│   ├── subscriptions/        # Real-time subscriptions
│   │   ├── manager.py        # WebSocket management
│   │   ├── resources.py      # MCP resources
│   │   └── diagnostics.py    # Diagnostic tools
│   ├── tools/                # MCP tool categories
│   │   ├── docker.py         # Container management
│   │   ├── system.py         # System information
│   │   ├── storage.py        # Storage & monitoring
│   │   ├── health.py         # Health checks
│   │   ├── metrics.py        # CPU, memory, temperature & network metrics
│   │   ├── virtualization.py # VM management
│   │   ├── rclone.py         # Cloud storage
│   │   ├── connect.py        # Connect management
│   │   ├── notifications.py  # Notification management
│   │   ├── plugins.py        # Plugin management
│   │   ├── security.py       # Security management
│   │   └── ups.py            # UPS management
│   └── server.py             # FastMCP server setup
├── tests/                    # Unit tests
├── .claude-plugin/           # Claude Code plugin & marketplace manifests
├── Schema.txt                # Unraid GraphQL schema the tools are written against
├── dev.sh                    # Development script  
└── docker-compose.yml        # Docker Compose deployment
```

### Code Quality Commands
```bash
# Format code
uv run black unraid_mcp/

# Lint code  
uv run ruff check unraid_mcp/

# Type checking
uv run mypy unraid_mcp/

# Run tests
uv run pytest
```

### Development Workflow
```bash
# Start development server (kills existing processes safely)
./dev.sh

# Stop server only
./dev.sh --kill
```

### Adding a New Tool
1. Pick the matching module in `unraid_mcp/tools/` (or add one and register it in `server.py`)
2. Add the function inside `register_*_tools()` with the `@mcp.tool()` decorator
3. Write the GraphQL operation against `Schema.txt` and raise `ToolError` for user-facing errors
4. Add it to the tool list in this README and cover it with a test in `tests/`

### Debugging GraphQL Issues
1. Check `Schema.txt` for the current schema; field types must match exactly (a common issue is Int vs Float)
2. Review the server log in `unraid_mcp/logs/` (set `UNRAID_MCP_LOG_LEVEL=DEBUG` for queries and variables)
3. Use `test_subscription_query()` and `diagnose_subscriptions()` for WebSocket subscriptions

### Code Style
- Line length 100 (black and ruff), imports sorted by ruff
- Type hints on all functions (mypy runs in strict mode)
- Docstrings on public functions; tool docstrings are what MCP clients see

### Environment File Lookup
The first file that exists is loaded; variables already set in the environment win:
1. `/app/.env.local` (container mount)
2. `.env.local` in the project root
3. `.env` in the project root
4. `unraid_mcp/.env`

---

## 🏗️ Architecture

### Core Principles
- **Modular Design**: Separate concerns across focused modules
- **Async First**: All operations are non-blocking and concurrent-safe  
- **Error Resilience**: Comprehensive error handling with graceful degradation
- **Configuration Driven**: Environment-based configuration with validation
- **Observability**: Structured logging and health monitoring

### Key Components

| Component | Purpose |
|-----------|---------|
| **FastMCP Server** | MCP protocol implementation and tool registration |
| **GraphQL Client** | Async HTTP client with timeout management |
| **Subscription Manager** | WebSocket connections for real-time data |
| **Tool Modules** | Domain-specific business logic (Docker, VMs, etc.) |
| **Configuration System** | Environment loading and validation |
| **Logging Framework** | Structured logging with file rotation |

---

## 🐛 Troubleshooting

### Common Issues

**🔥 Port Already in Use**
```bash
./dev.sh  # Automatically kills existing processes
```

**🔧 Connection Refused**
```bash
# Check Unraid API configuration
curl -k "${UNRAID_API_URL}" -H "X-API-Key: ${UNRAID_API_KEY}"
```

**📝 Import Errors**  
```bash
# Reinstall dependencies
uv sync --reinstall
```

**🔍 Debug Mode**
```bash
# Enable debug logging
export UNRAID_MCP_LOG_LEVEL=DEBUG
uv run unraid-mcp-server
```

### Health Check
```bash
# Use the built-in health check tool via MCP client
# or check logs at: logs/unraid-mcp.log
```

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`  
3. Run tests: `uv run pytest`
4. Commit changes: `git commit -m 'Add amazing feature'`
5. Push to branch: `git push origin feature/amazing-feature`
6. Open a Pull Request

---

## 📞 Support

- 📚 Documentation: Check inline code documentation
- 🐛 Issues: [GitHub Issues](https://github.com/ToxicTolerance/unraid-mcp/issues)
- 💬 Discussions: Use GitHub Discussions for questions

---

*Built with ❤️ for the Unraid community*