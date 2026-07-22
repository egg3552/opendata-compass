# OpenData Compass implementation plan

## Architecture

OpenData Compass is a Django 5 application with server-rendered Bootstrap views. SQLite stores only research sessions; public dataset metadata is ingested into and retrieved from DataHub.

```mermaid
flowchart LR
    Portal[Public portal APIs / fixture] --> Importer[Django ingestion command]
    Importer -->|Python SDK metadata aspects| DH[(Local DataHub Core)]
    Browser --> Django[Django application]
    Django --> Intent[Intent extraction]
    Intent --> MCP[Official DataHub MCP server]
    MCP -->|search + get_entities| DH
    Django --> Rank[Deterministic ranker]
    Rank --> Explain[Grounded template / OpenAI explanation]
    Django -->|save_document| MCP
    Django --> SQLite[(Research session state)]
```

Service boundaries:

- `compass.services.importers`: fixture and live public-portal normalization.
- `compass.services.datahub.ingestion`: SDK-based, idempotent metadata emission.
- `compass.services.datahub.mcp`: capability-discovered MCP search, retrieval, and document write-back.
- `compass.services.agent`: validated intent extraction and pipeline orchestration.
- `compass.services.ranking`: deterministic, explainable scoring and related-dataset selection.
- `compass.services.explanations`: metadata-grounded template and optional OpenAI prose.

## Risks and mitigations

- DataHub or MCP is absent during judging: show a specific health/error state; never silently query fixture data.
- MCP schemas evolve: discover tools at runtime, send only documented inputs, and isolate protocol handling behind one client.
- Portal APIs change or throttle: use timeouts, validate responses, continue per-source, and ship a provenance-labelled fixture.
- Sparse metadata: score completeness explicitly and render `Not provided` instead of guessing.
- LLM output drifts: validate intent JSON, supply only retrieved metadata, and fall back to deterministic extraction/explanations.
- Document tools vary by DataHub version: inspect `tools/list`; disable save with setup guidance if `save_document` is absent.

## Phases

- [x] Inspect repository and verify current official SDK/MCP usage.
- [x] Scaffold Django, settings, persistence, and developer tooling.
- [x] Implement fixture normalization, stable URNs, and SDK ingestion.
- [x] Implement MCP search/retrieval, intent validation, ranking, and grounded explanations.
- [x] Build the complete search/results/save vertical slice and error states.
- [x] Add live importers for data.gov.uk, Data.gov, and World Bank.
- [x] Add at least 40 provenance-labelled fixture records.
- [x] Complete tests, documentation, examples, CI, and demo script.
- [x] Run migrations, tests, lint, and Django checks.
