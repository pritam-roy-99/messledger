# NVIDIA NOCA integration

Reviewed the official upstream documentation: https://github.com/NVIDIA/NOCA/blob/main/docs/mcp-support.md (checked 26 December 2026). NOCA supports external MCP stdio servers through its CLI. The CLI's registration is not a deployment mechanism; the Python environment and workspace must already exist on the chosen execution host.

## Register (from the NOCA CLI host, e.g. WSL)

Follow the official NOCA installation documentation first. Install MessLedger in that same host's Python virtual environment. Use a path only you can access:

```bash
export MESSLEDGER_HOME="$HOME/messledger-private"
noca mcp add messledger --command /absolute/path/messledger/.venv/bin/python \
  --summary 'Import purchase bills and validate and export human-reviewed monthly L/D workbooks' \
  --env-var MESSLEDGER_HOME=MESSLEDGER_HOME \
  -- -m messledger.mcp_server
noca mcp list
noca mcp check messledger
```

If running in a NOCA sandbox, use the upstream documented sync command `noca sandbox mcp sync <target>` and `noca mcp check messledger --sandbox <target>`. Ensure the process execution host has the installation and appropriate access to the same private workspace. If installing on the agent rather than the CLI host, follow NOCA's documented execution-host and credential-reference settings. On WSL use an absolute Linux path; Windows paths are not automatically valid in WSL. Do not expose the UI or Ollama to an untrusted network.

Available tools: `list_bills`, `import_pink_bill`, `validate_bill`, `list_templates`, `suggest_item`, `generate_monthly_ld`. A tool only reads bill filenames in the private inbox and writes new exports; it cannot mark bills approved or approve missing days. The treasurer uses the loopback web UI for those actions. Template mapping must be supplied explicitly for generation.

Suggested instruction: "Import the photographs in the approved local inbox, list validation issues, and stop for treasurer review. Once I approve the records and no-purchase days, export the monthly L/D workbook with the mapping I confirmed."

Compatibility status: upstream registration syntax verified against official docs; a real MCP stdio client handshake and tool call is exercised by our automated tests. NOCA binary itself, sandbox relay, Windows controller and actual model-driven task execution have NOT been integration-tested. Run the upstream connection check before using a real task.
