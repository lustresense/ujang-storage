# Streamable HTTP MCP & POST-Only Endpoint Configuration

Techniques and pitfalls for integrating remote Streamable HTTP MCP servers in Hermes Agent.

---

## 1. Streamable HTTP vs SSE Transport
Hermes Agent natively supports both SSE (`transport: sse`) and Streamable HTTP (`mcp.client.streamable_http`).
For Streamable HTTP, communication occurs over standard HTTP using JSON-RPC requests against the MCP endpoint.

---

## 2. The Preflight Probe Pitfall (`skip_preflight: true`)

### Problem
By default, Hermes' Streamable HTTP client executes an initial preflight probe (`HEAD` or `GET`) against the configured endpoint to inspect the returned `Content-Type`. This is intended to fail fast if a user accidentally points to a web-app HTML page.

However, strict/production Streamable HTTP endpoints (such as `https://three.ws/api/mcp-studio` and other cloud MCP gateways):
- **Only accept HTTP POST** with JSON-RPC payloads.
- Intentionally reject or return 404/405/HTML on `GET` and `HEAD` requests.

When Hermes sends the default preflight probe to these endpoints, it triggers `NonMcpEndpointError` and aborts connection before the MCP session handshake can even begin.

### Solution
Always set `skip_preflight: true` in `~/.hermes/config.yaml` under the server's entry:

```yaml
mcp_servers:
  three_studio:
    url: "https://three.ws/api/mcp-studio"
    skip_preflight: true  # Bypasses the GET/HEAD probe; directly initiates POST handshake
    timeout: 180
    connect_timeout: 60
```

---

## 3. CLI Configuration Limitation
`hermes mcp add` CLI argument parser does not currently expose a `--skip-preflight` flag. When registering endpoints that strictly require POST, either:
1. Run `hermes mcp add <name> --url <url>` and then edit/patch `~/.hermes/config.yaml` to add `skip_preflight: true`.
2. Add the configuration block directly to `~/.hermes/config.yaml`.
