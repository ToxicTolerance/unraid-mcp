<p align="center">
  <img src="assets/banner.svg" alt="Unraid MCP: manage your Unraid server from Claude Code and any MCP client" width="100%">
</p>

<p align="center">
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.10+-3776AB?logo=python&logoColor=white" alt="Python 3.10+"></a>
  <a href="https://github.com/jlowin/fastmcp"><img src="https://img.shields.io/badge/FastMCP-2.11+-ff6a2b" alt="FastMCP 2.11+"></a>
  <a href="https://github.com/unraid/api"><img src="https://img.shields.io/badge/Unraid%20API-4.37-f15a2c" alt="Unraid API 4.37"></a>
  <a href="#-install-as-a-claude-code-plugin"><img src="https://img.shields.io/badge/Claude%20Code-plugin-d97757" alt="Claude Code plugin"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license"></a>
</p>

<p align="center">
  <b>Ask about your Unraid server in plain language.</b><br>
  An MCP server that exposes the Unraid GraphQL API as 55 tools: array and disks, Docker, VMs, shares, notifications, live metrics and more.
</p>

<p align="center">
  <a href="#-install-as-a-claude-code-plugin">Plugin install</a> ·
  <a href="#-other-ways-to-run-it">Other setups</a> ·
  <a href="#%EF%B8%8F-tools">Tools</a> ·
  <a href="#%EF%B8%8F-configuration">Configuration</a> ·
  <a href="#-troubleshooting">Troubleshooting</a> ·
  <a href="#-development">Development</a>
</p>

---

## ✨ What you can do with it

> *"Which containers have updates available?"* · *"Show me the last 50 log lines of Jellyfin."* ·
> *"How hot are my disks?"* · *"Is the parity check done?"* · *"Restart the AdGuard container."*

| | |
|---|---|
| 🧩 **Claude Code plugin** | Two commands to install in the CLI or the VS Code extension. No Docker, no open port. |
| 🔧 **55 tools** | Read and manage the array, disks, Docker, VMs, shares, notifications, API keys, UPS and rclone. |
| ✅ **Current schema** | Every query is validated against Unraid API 4.37.13 (Unraid 7.2). |
| 🔌 **Any MCP client** | Runs over stdio or as a streamable HTTP server, locally or in Docker. |
| 🔒 **Your keys stay local** | The plugin stores the API key in your system credential store. |

---

## 🚀 Install as a Claude Code plugin

**Requirements:** [uv](https://docs.astral.sh/uv/getting-started/installation/) on your `PATH`, and an Unraid API key
(Unraid web UI → **Settings → Management Access → API Keys**).

In the Claude Code prompt box (CLI or VS Code extension):

```text
/plugin marketplace add ToxicTolerance/unraid-mcp
/plugin install unraid-mcp@unraid-mcp
```

You are asked for three values:

| Option | Example | Notes |
|---|---|---|
| **Unraid API URL** | `https://192.168.1.10/graphql` | The `/graphql` endpoint of your server |
| **Unraid API key** | | Stored in the credential store, not in settings files |
| **Verify SSL certificate** | `false` | Use `false` for a self-signed certificate, or a path to a CA bundle |

That's it. The first start builds a Python environment, which can take a minute. Change the values later via
`/plugin` → *Configure options*.

> [!TIP]
> Many tools change things on your server (stop containers, start VMs, delete API keys). For read-only use, create a
> key with the **Viewer** role; the write tools then fail with a permission error.

---

## 🔌 Other ways to run it

<details>
<summary><b>Claude Code without the plugin</b> (<code>claude mcp add</code>)</summary>

<br>

```bash
git clone https://github.com/ToxicTolerance/unraid-mcp

claude mcp add --transport stdio --scope user \
  --env UNRAID_MCP_TRANSPORT=stdio \
  --env UNRAID_API_URL=https://your-unraid-server/graphql \
  --env UNRAID_API_KEY=your_api_key \
  unraid -- uv run --directory /path/to/unraid-mcp python -m unraid_mcp.main
```

If the clone contains a `.env` file, the URL and key can be left out of the command.

</details>

<details>
<summary><b>Other stdio clients</b> (Claude Desktop, Cursor, …)</summary>

<br>

Add this to the client's MCP configuration:

```json
{
  "mcpServers": {
    "unraid": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/unraid-mcp", "python", "-m", "unraid_mcp.main"],
      "env": {
        "UNRAID_MCP_TRANSPORT": "stdio",
        "UNRAID_API_URL": "https://your-unraid-server/graphql",
        "UNRAID_API_KEY": "your_api_key",
        "UNRAID_VERIFY_SSL": "false"
      }
    }
  }
}
```

</details>

<details>
<summary><b>Docker</b> (HTTP server for remote clients)</summary>

<br>

```bash
git clone https://github.com/ToxicTolerance/unraid-mcp
cd unraid-mcp
cp .env.example .env        # set UNRAID_API_URL and UNRAID_API_KEY

docker compose up -d
docker compose logs -f unraid-mcp
```

The server listens on `http://<host>:6970/mcp` (streamable HTTP). It has no authentication of its own, so keep it on
a trusted network.

</details>

<details>
<summary><b>From source</b> (HTTP server with <code>uv</code>)</summary>

<br>

```bash
git clone https://github.com/ToxicTolerance/unraid-mcp
cd unraid-mcp
cp .env.example .env        # set UNRAID_API_URL and UNRAID_API_KEY

uv sync
uv run unraid-mcp-server    # http://localhost:6970/mcp
```

</details>

---

## 🛠️ Tools

| Category | Tools | What it covers |
|---|:-:|---|
| 🖥️ System | 5 | Hardware, OS, array status, registration, variables |
| 📈 Metrics | 5 | CPU, memory, temperatures, network throughput, system time |
| 💾 Storage | 9 | Shares, disks and SMART data, log files, parity checks |
| 🐳 Docker | 7 | Containers, logs, updates, port conflicts |
| 💻 Virtual machines | 3 | List, inspect and control VMs |
| 🔔 Notifications | 5 | Read, create and archive notifications |
| 🔐 Security | 4 | API key management |
| ☁️ RClone | 4 | Cloud storage remotes |
| 🔗 Connect | 4 | Unraid Connect status and sign-in |
| 🧩 Plugins | 3 | Unraid API plugins |
| 🔋 UPS | 3 | UPS devices and configuration |
| 🏥 Health and diagnostics | 3 | Health check, subscription diagnostics |

<details>
<summary><b>🖥️ System</b></summary>

| Tool | Description |
|---|---|
| `get_system_info()` | OS, CPU, memory, baseboard and version information |
| `get_array_status()` | Array state, capacity and per-disk details |
| `get_network_config()` | Network access URLs |
| `get_registration_info()` | Unraid license and registration details |
| `get_unraid_variables()` | System variables and settings |

</details>

<details>
<summary><b>📈 Metrics</b></summary>

| Tool | Description |
|---|---|
| `get_system_metrics()` | Current CPU and memory utilization |
| `get_temperatures()` | Temperature sensors (CPU, board, disks, NVMe) with a summary |
| `get_network_metrics(include_virtual)` | Live per-interface throughput and error counters |
| `get_network_interfaces()` | Interface configuration: addresses, speed, state |
| `get_system_time()` | Server time, timezone and NTP configuration |

</details>

<details>
<summary><b>💾 Storage</b></summary>

| Tool | Description |
|---|---|
| `get_shares_info()` | User shares with usage and settings |
| `list_physical_disks()` | Physical disks in the system |
| `get_disk_details(disk_id)` | SMART status, temperature and partitions of one disk |
| `list_available_log_files()` | Log files that can be read |
| `get_logs(log_file_path, tail_lines)` | Tail of a log file |
| `start_parity_check(correct)` | Start a parity check, optionally correcting errors |
| `pause_parity_check()` | Pause the running parity check |
| `resume_parity_check()` | Resume a paused parity check |
| `cancel_parity_check()` | Cancel the running parity check |

</details>

<details>
<summary><b>🐳 Docker</b></summary>

| Tool | Description |
|---|---|
| `list_docker_containers()` | All containers with state, ports and update availability |
| `get_docker_container_details(container_identifier)` | Full details of one container, by ID or name |
| `get_docker_container_logs(container_identifier, tail, since)` | Recent log lines of a container |
| `manage_docker_container(container_id, action)` | `start`, `stop`, `restart`, `pause` or `unpause` |
| `get_docker_update_statuses()` | Image update status of every container |
| `update_docker_container(container_identifier)` | Pull the latest image and recreate the container |
| `get_docker_port_conflicts()` | Port conflicts between containers |

</details>

<details>
<summary><b>💻 Virtual machines</b></summary>

| Tool | Description |
|---|---|
| `list_vms()` | All VMs and their states |
| `get_vm_details(vm_identifier)` | Details of one VM, by ID, UUID or name |
| `manage_vm(vm_id, action)` | `start`, `stop`, `pause`, `resume`, `forceStop`, `reboot` or `reset` |

</details>

<details>
<summary><b>🔔 Notifications</b></summary>

| Tool | Description |
|---|---|
| `get_notifications_overview()` | Unread and archived counts by severity |
| `list_notifications(type, offset, limit, importance)` | Filtered notification list |
| `get_warnings_and_alerts()` | Deduplicated unread warnings and alerts |
| `send_notification(subject, description, importance, event, link)` | Create a notification |
| `archive_notification(notification_id)` | Archive (dismiss) a notification |

</details>

<details>
<summary><b>🔐 Security</b></summary>

| Tool | Description |
|---|---|
| `get_api_keys()` | API keys with roles and permissions (secrets are not returned) |
| `create_api_key(name, roles, description, permissions)` | Create a key; the secret is returned once |
| `update_api_key(key_id, name, roles, description, permissions)` | Change a key |
| `delete_api_key(key_id)` | Delete a key |

Roles are `ADMIN`, `CONNECT`, `GUEST` and `VIEWER`.

</details>

<details>
<summary><b>☁️ RClone</b></summary>

| Tool | Description |
|---|---|
| `list_rclone_remotes()` | Configured remotes |
| `get_rclone_config_form(provider_type)` | Configuration schema for a provider |
| `create_rclone_remote(name, provider_type, parameters)` | Create a remote |
| `delete_rclone_remote(name)` | Delete a remote |

</details>

<details>
<summary><b>🔗 Connect</b></summary>

| Tool | Description |
|---|---|
| `get_connect_status()` | Unraid Connect status and settings |
| `update_connect_settings(...)` | Change Connect settings |
| `sign_in_connect(...)` | Sign in to Unraid Connect |
| `sign_out_connect()` | Sign out of Unraid Connect |

</details>

<details>
<summary><b>🧩 Plugins</b></summary>

| Tool | Description |
|---|---|
| `list_plugins()` | Installed Unraid API plugins |
| `add_plugin(names, restart)` | Add API plugins |
| `remove_plugin(names, restart)` | Remove API plugins |

</details>

<details>
<summary><b>🔋 UPS</b></summary>

| Tool | Description |
|---|---|
| `get_ups_devices()` | UPS status, battery and power readings |
| `get_ups_config()` | UPS configuration |
| `configure_ups(config)` | Change the UPS configuration |

</details>

<details>
<summary><b>🏥 Health and diagnostics</b></summary>

| Tool | Description |
|---|---|
| `health_check()` | API reachability, latency, array state, alerts and container summary |
| `test_subscription_query(subscription_query)` | Try a GraphQL subscription over WebSocket |
| `diagnose_subscriptions()` | State of the subscription system |

**Resource:** `unraid://logs/stream` streams the Unraid syslog live. It needs
`UNRAID_AUTO_START_SUBSCRIPTIONS=true`, which the plugin turns off by default.

</details>

---

## ⚙️ Configuration

The plugin takes its settings from the install dialog. Every other setup reads environment variables, or a `.env`
file in the project root (see [.env.example](.env.example)).

| Variable | Default | Description |
|---|---|---|
| `UNRAID_API_URL` | *required* | GraphQL endpoint, e.g. `https://tower.local/graphql` |
| `UNRAID_API_KEY` | *required* | Unraid API key |
| `UNRAID_VERIFY_SSL` | `true` | `true`, `false`, or a path to a CA bundle |
| `UNRAID_MCP_TRANSPORT` | `streamable-http` | `streamable-http`, `stdio`, or `sse` (deprecated) |
| `UNRAID_MCP_HOST` | `0.0.0.0` | Bind address for the HTTP transports |
| `UNRAID_MCP_PORT` | `6970` | Port for the HTTP transports |
| `UNRAID_MCP_LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING` or `ERROR` |
| `UNRAID_MCP_LOG_FILE` | `unraid-mcp.log` | Log file name inside `unraid_mcp/logs/` |
| `UNRAID_AUTO_START_SUBSCRIPTIONS` | `true` | Start the live log subscription automatically |
| `UNRAID_MAX_RECONNECT_ATTEMPTS` | `10` | WebSocket reconnect attempts |
| `UNRAID_AUTOSTART_LOG_PATH` | | Log file to stream instead of the default syslog |

Variables already set in the environment win over the `.env` file. An `http://` URL works too: the server follows
Unraid's redirect to `https://`.

---

## 🐛 Troubleshooting

<details>
<summary><b>The plugin's server does not start</b></summary>

<br>

- Check that `uv --version` works in a new terminal. Claude Code starts the server with `uv run`.
- The first start downloads dependencies and can take a minute. Reload with `/reload-plugins` afterwards.
- Look at the server log in `unraid_mcp/logs/unraid-mcp.log` inside the plugin directory.
- On Windows, an instance started by plugin version 0.2.0 blocks newer ones ("failed to remove file ...
  unraid-mcp-server.exe"). Close every Claude Code window and the Claude app once, then start them again.

</details>

<details>
<summary><b>SSL or certificate errors</b></summary>

<br>

Unraid uses a self-signed certificate unless you set one up. Set *Verify SSL certificate* (plugin) or
`UNRAID_VERIFY_SSL` to `false`, or point it at your CA bundle.

</details>

<details>
<summary><b>Authentication or permission errors</b></summary>

<br>

Test the URL and key directly:

```bash
curl -k -X POST https://your-unraid-server/graphql \
  -H "x-api-key: your_api_key" -H "Content-Type: application/json" \
  -d '{"query":"{ info { versions { core { unraid api } } } }"}'
```

A permission error on a single tool means the key's role does not allow that action.

</details>

<details>
<summary><b>A tool reports a GraphQL error after an Unraid update</b></summary>

<br>

The Unraid API changes between releases. The tools are written against the schema in [Schema.txt](Schema.txt)
(API 4.37.13). Please [open an issue](https://github.com/ToxicTolerance/unraid-mcp/issues) with the tool name and
the error message.

</details>

<details>
<summary><b>Port 6970 is already in use</b> (HTTP setups)</summary>

<br>

Set `UNRAID_MCP_PORT` to another port, or run `./dev.sh`, which stops a previous instance before starting.

</details>

---

## 🔧 Development

```bash
uv sync --extra dev

uv run pytest                 # tests
uv run ruff check unraid_mcp  # lint
uv run mypy unraid_mcp        # type check
uv run black unraid_mcp       # format

./dev.sh                      # run the HTTP server, replacing a running instance
./dev.sh --kill               # stop it
```

<details>
<summary><b>Project structure</b></summary>

```
unraid-mcp/
├── .claude-plugin/           # Claude Code plugin and marketplace manifests
├── assets/                   # README banner
├── unraid_mcp/
│   ├── main.py               # Entry point
│   ├── server.py             # FastMCP server setup and tool registration
│   ├── config/               # Settings and logging
│   ├── core/                 # GraphQL client, exceptions, shared types
│   ├── subscriptions/        # WebSocket subscriptions, resources, diagnostics
│   └── tools/                # One module per tool category
├── tests/                    # Unit tests
├── Schema.txt                # Unraid GraphQL schema the tools are written against
├── Dockerfile
├── docker-compose.yml
└── dev.sh                    # Development server script
```

</details>

<details>
<summary><b>Adding a tool</b></summary>

<br>

1. Pick the matching module in `unraid_mcp/tools/`, or add one and register it in `server.py`.
2. Add the function inside `register_*_tools()` with the `@mcp.tool()` decorator. Its docstring is what MCP clients see.
3. Write the GraphQL operation against `Schema.txt` and raise `ToolError` for user-facing errors.
4. Add the tool to this README and cover it with a test in `tests/`.

Code style: line length 100, type hints on every function (mypy runs in strict mode), imports sorted by ruff.

</details>

<details>
<summary><b>Debugging GraphQL issues</b></summary>

<br>

1. Check `Schema.txt`; field types must match exactly (a common issue is Int vs Float).
2. Set `UNRAID_MCP_LOG_LEVEL=DEBUG` to log queries and variables, then read `unraid_mcp/logs/`.
3. Use `test_subscription_query()` and `diagnose_subscriptions()` for WebSocket subscriptions.

</details>

---

## 🙏 Credits

Based on [jmagar/unraid-mcp](https://github.com/jmagar/unraid-mcp), updated to the current Unraid GraphQL schema and
packaged as a Claude Code plugin. Built with [FastMCP](https://github.com/jlowin/fastmcp).

This project is not affiliated with Lime Technology or Unraid.

## 📄 License

[MIT](LICENSE)
