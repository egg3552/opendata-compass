# DataHub and MCP setup

This app has two independent connections:

- Django’s ingestion command writes metadata directly to GMS using the installed `acryl-datahub` SDK.
- Django’s recommendation pipeline talks only to a streamable-HTTP endpoint exposing the official `mcp-server-datahub` tools.

## Required versions

- The current DataHub Core quickstart is recommended.
- The official MCP server documents `save_document` for DataHub Core 1.4.0+ and gates mutation tools behind `TOOLS_IS_MUTATION_ENABLED=true`.
- OpenData Compass uses MCP protocol version `2025-03-26` and discovers `search`, `get_entities`, and `save_document` through `tools/list`.

## Bring-up order

1. Run `datahub docker quickstart`.
2. Confirm <http://localhost:9002> and <http://localhost:8080> respond.
3. Run `python manage.py ingest_public_datasets --source fixtures`.
4. Open DataHub and search for platform `opendata`.
5. Start the official MCP server behind the HTTP bridge from the README.
6. Run `python manage.py runserver`.
7. Confirm the navbar changes to “DataHub MCP connected”.

## Troubleshooting

### DataHub ingestion failed

- Confirm CPU virtualization is enabled in BIOS/UEFI and Docker's Linux engine is running.
- Confirm GMS is `http://localhost:8080`, not the UI port `9002`.
- Run `datahub docker check` and inspect quickstart container logs.
- For an authenticated instance, set `DATAHUB_GMS_TOKEN` to a scoped PAT.
- Re-run with `--dry-run` to separate record validation from connectivity.

### DataHub MCP unavailable

- Confirm `DATAHUB_MCP_URL` includes `/mcp`.
- Keep the gateway and MCP process running in a separate terminal.
- Verify the process inherits `DATAHUB_GMS_URL` and, if needed, `DATAHUB_GMS_TOKEN`.
- Corporate proxies may block `uvx`/`npx` on first use; install tools before the demo.

### MCP missing discovery tools

The endpoint did not advertise both `search` and `get_entities`. Confirm the gateway launches the official DataHub MCP package rather than another MCP server.

### Write-back disabled

Restart the MCP server with:

```text
TOOLS_IS_MUTATION_ENABLED=true
SAVE_DOCUMENT_TOOL_ENABLED=true
```

Then save again. The app never falls back to a direct GMS document write because the acceptance flow specifically requires MCP mutation.

### Missing OpenAI key

This is expected in demo mode. Set `DEMO_MODE=true`; DataHub search and ranking still run normally. To enable optional LLM extraction and prose, set `OPENAI_API_KEY`, `OPENAI_MODEL`, and `DEMO_MODE=false`.

### Public portal unavailable

Live import jobs fail with a source-specific command error. Other sources and the 42-record fixture remain usable. Never present fixture metadata as live; its `fixture_status` property and snapshot date are ingested into DataHub.
