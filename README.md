# OpenData Compass

[![test](https://github.com/egg3552/opendata-compass/actions/workflows/test.yml/badge.svg)](https://github.com/egg3552/opendata-compass/actions/workflows/test.yml)

OpenData Compass is an AI-assisted public-dataset discovery agent built on DataHub. Describe a research question or product idea; it searches dataset entities through the official DataHub MCP server, retrieves their metadata, ranks them transparently, and explains the strongest matches without inventing missing facts.

> Hackathon MVP · Django 5 · Python 3.12 · DataHub Core + Python SDK + MCP

Built for [Build with DataHub: The Agent Hackathon](https://datahub.devpost.com/) under
**Agents That Do Real Work**. DataHub is the system of record for discovery and write-back:
the agent reads governed dataset context through the official MCP server, completes a
transparent recommendation task, and saves the resulting research brief to DataHub for the
next person or agent.

> **Demo evidence status:** DataHub-backed screenshots and the under-three-minute video are
> pending the final local integration run. Until then, judges can inspect the
> [representative research brief](examples/04-sample-research-brief.md), automated-test badge,
> architecture, and complete demo storyboard. No fake screenshots or mocked integration states
> are used.

## The problem

Public data is abundant but fragmented across portals with inconsistent names, schemas, licences, geography labels, and update schedules. Keyword search often returns a long list of plausible links while leaving the user to decide whether a dataset actually covers the right place, years, format, and level of detail.

OpenData Compass turns a natural-language need into structured requirements, searches a governed metadata catalogue, compares candidates with a deterministic score, and preserves useful research as institutional knowledge.

## Why DataHub is essential

DataHub is the catalogue and source of truth—not an incidental database:

- The `acryl-datahub` Python SDK ingests each public record as a Dataset entity with stable, idempotent URNs, properties, tags, and schema fields.
- The official open-source DataHub MCP server performs every application search and full-entity retrieval (`search` → `get_entities`).
- Ranking and explanations use only metadata returned by DataHub. Fixture JSON is never searched directly by the web app, including in demo mode.
- `save_document` writes the question, extracted requirements, recommendations, reasoning, timestamp, and related dataset URNs back to DataHub as a Recommendation document.
- The results transparency panel shows MCP terms, candidate count, URNs, ranking fields, and write-back state.

If DataHub or MCP is unavailable, the UI says so and provides setup guidance. It does not silently substitute a fake catalogue.

## How it works

```mermaid
flowchart LR
    A[data.gov.uk / Data.gov / World Bank / fixture] -->|normalise metadata| B[Ingestion command]
    B -->|acryl-datahub SDK aspects| C[(DataHub Core)]
    U[Researcher] --> D[Django UI]
    D --> E[Validated intent]
    E -->|multiple targeted queries| F[Official DataHub MCP server]
    F -->|search + get_entities| C
    F --> G[Deterministic ranker]
    G --> H[Grounded explanation]
    H --> D
    D -->|save_document| F
    D --> I[(SQLite research session)]
```

The explicit pipeline is:

1. Extract and validate subject, synonyms, geography, time, format, granularity, freshness, intended use, and licence constraints.
2. Build several `/q` searches and call MCP `search`, filtered to Dataset entities.
3. Deduplicate returned DataHub URNs and batch-call MCP `get_entities`.
4. Calculate a normal-code 0–100 score from keyword overlap, geography, time, format, licence, completeness, recency, and provider evidence.
5. Generate a one-sentence explanation from the retrieved metadata and scoring evidence. Demo mode uses deterministic templates.
6. Find up to three related datasets by shared tags, provider, geography, or schema fields.
7. On explicit user action, serialize and write a DataHub research document using MCP `save_document`.

## Quick start

Prerequisites: Python 3.12; hardware virtualization enabled in BIOS/UEFI; Docker Desktop
configured with at least 2 CPUs, 8 GB RAM, 2 GB swap, and 13 GB free disk for local DataHub;
`uv`/`uvx` for the official MCP package; and Node.js/`npx` for the stdio-to-HTTP bridge below.
GNU Make is optional.

### 1. Install the app

```bash
git clone https://github.com/egg3552/opendata-compass.git
cd opendata-compass
python -m venv .venv
```

PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
python -m pip install -e ".[dev]"
python manage.py migrate
```

macOS/Linux:

```bash
source .venv/bin/activate
cp .env.example .env
python -m pip install -e ".[dev]"
python manage.py migrate
```

After activating the environment and copying `.env.example`, GNU Make users may replace the
two corresponding Python commands with `make install` and `make migrate`.

### 2. Start local DataHub Core

The [official DataHub quickstart](https://docs.datahub.com/docs/quickstart) uses:

```bash
datahub docker quickstart
```

Wait for the UI at <http://localhost:9002> and GMS at <http://localhost:8080>. Sign in to the
local UI with username `datahub` and password `datahub`. A local quickstart generally does not
require `DATAHUB_GMS_TOKEN`; authenticated deployments do.

### 3. Ingest the public catalogue

```bash
python manage.py ingest_public_datasets --source fixtures
# or: make seed
```

The fixture contains 42 static metadata records from data.gov.uk, U.S. Data.gov, and World Bank Open Data. Each record links to its source and is marked `static fixture — verify freshness at source URL` inside DataHub.

Live importers use official portal APIs and can be run separately:

```bash
python manage.py ingest_public_datasets --source data-gov-uk --limit 50
python manage.py ingest_public_datasets --source us-data-gov --limit 50
python manage.py ingest_public_datasets --source world-bank --limit 50
```

Use `--dry-run` to validate and count records without writing to DataHub. Repeated ingestion updates the same deterministic URNs.

### 4. Expose the official MCP server over HTTP

The application expects a streamable-HTTP endpoint. The official self-hosted server normally launches over stdio, so this development command uses `supergateway` only as a transport bridge; all tools still come from `mcp-server-datahub`.

PowerShell:

```powershell
$env:DATAHUB_GMS_URL="http://localhost:8080"
$env:DATAHUB_GMS_TOKEN=""
$env:TOOLS_IS_MUTATION_ENABLED="true"
$env:SAVE_DOCUMENT_TOOL_ENABLED="true"
npx -y supergateway@3.4.3 --stdio "uvx mcp-server-datahub@0.6.0" --outputTransport streamableHttp --stateful --port 8001
```

macOS/Linux:

```bash
DATAHUB_GMS_URL=http://localhost:8080 \
TOOLS_IS_MUTATION_ENABLED=true \
SAVE_DOCUMENT_TOOL_ENABLED=true \
npx -y supergateway@3.4.3 \
  --stdio "uvx mcp-server-datahub@0.6.0" \
  --outputTransport streamableHttp --stateful --port 8001
```

Leave this bridge running and open another terminal for Django. The command pins
[`mcp-server-datahub` 0.6.0](https://pypi.org/project/mcp-server-datahub/0.6.0/) and
[`supergateway` 3.4.3](https://www.npmjs.com/package/supergateway/v/3.4.3) so the judging setup
does not change unexpectedly. Update either version only after rerunning the live integration
test.

This exposes `http://localhost:8001/mcp`, matching `.env.example`. The official server requires
DataHub Core 1.4.0+ for `save_document`; the app discovers the tool at runtime and gives a precise
disabled message when it is absent. See
[DataHub’s current MCP guide](https://docs.datahub.com/docs/features/feature-guides/mcp) and
[the official MCP server](https://github.com/acryldata/mcp-server-datahub).

### 5. Run

```bash
python manage.py runserver
# or: make run
```

Open <http://127.0.0.1:8000>. The navigation indicator checks MCP independently so the page remains responsive when DataHub is down.

## Configuration

| Variable | Purpose | Default |
|---|---|---|
| `DATAHUB_GMS_URL` | DataHub metadata service used by ingestion; also export it for the MCP bridge | `http://localhost:8080` |
| `DATAHUB_GMS_TOKEN` | Optional DataHub PAT/service token | empty |
| `DATAHUB_MCP_URL` | Streamable-HTTP MCP endpoint used by Django | `http://localhost:8001/mcp` |
| `OPENAI_API_KEY` | Optional key for structured intent and prose | empty |
| `OPENAI_MODEL` | OpenAI model | `gpt-5-mini` |
| `DEMO_MODE` | Deterministic intent/explanations; still uses DataHub MCP | `true` |
| `DJANGO_SECRET_KEY` | Django signing key | unsafe local default |
| `DJANGO_DEBUG` | Detailed local error handling | `true` |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hosts accepted by Django | `localhost,127.0.0.1,testserver` |

Never commit `.env` or credentials. For unattended/production use, prefer a scoped DataHub service account token.

## Demo mode

Set `DEMO_MODE=true`, or leave `OPENAI_API_KEY` empty. The app then uses deterministic keyword/synonym intent extraction, the same real MCP discovery path and ranker, and metadata-grounded explanation templates. It shows a Demo mode badge. Demo mode intentionally does **not** bypass DataHub.

## Ranking

| Factor | Max points |
|---|---:|
| Keyword/topic/schema overlap | 35 |
| Geographic match | 15 |
| Temporal match | 10 |
| Format match | 10 |
| Licence constraint | 5 |
| Metadata completeness | 12 |
| Update recency | 8 |
| Provider relevance | 5 |

Missing values are rendered as “Not provided.” Missing coverage, format, licence,
update-frequency, last-modified, and schema metadata are surfaced under limitations, as are
mismatches against requested geography, time, format, and licence constraints.

## Tests and quality

Run the checks directly on every platform:

```bash
python -m ruff format --check .
python -m ruff check .
python manage.py check
python manage.py makemigrations --check --dry-run
python -m pytest
```

GNU Make users can run `make check` for formatting, lint, Django checks, and tests; run the migration-drift command separately.

The suite covers intent validation, stable URNs, fixture/live normalization, SDK aspect construction, ranking, deduplication, missing metadata, MCP errors/SSE decoding, demo explanations, brief serialization, and the main search view. An opt-in integration test is available:

PowerShell:

```powershell
$env:RUN_DATAHUB_INTEGRATION="1"
python -m pytest -m integration
```

macOS/Linux:

```bash
RUN_DATAHUB_INTEGRATION=1 python -m pytest -m integration
```

## Project map

```text
config/                         Django configuration
compass/services/agent/         intent extraction and orchestration
compass/services/datahub/       SDK ingestion, URNs, MCP client
compass/services/importers/     fixture and live portal collectors
compass/services/ranking/       transparent deterministic scoring
compass/management/commands/    ingest_public_datasets
fixtures/public_datasets/       42-record provenance-labelled ingestion fixture
templates/ and static/          responsive server-rendered UI
tests/                          unit, view, and optional integration tests
docs/                           DataHub setup, demo script, screenshots
examples/                       sample requests and representative outputs
```

See [PLAN.md](PLAN.md), [docs/datahub-setup.md](docs/datahub-setup.md),
[docs/demo-script.md](docs/demo-script.md), and
[docs/devpost-submission.md](docs/devpost-submission.md).

## Example queries

- “I am building a tool to compare housing affordability and average income across UK regions.”
- “Find monthly air quality and respiratory health datasets for US cities.”
- “I need country-level renewable energy and carbon emissions data from 2000 onwards via API.”

Representative, explicitly non-live outputs are in [`examples/`](examples/). Real rankings depend on the entities returned by your DataHub instance.
The folder also includes a
[representative serialized research brief](examples/04-sample-research-brief.md) for judging
without a running stack.

## Demo evidence

Currently inspectable evidence includes the
[representative research brief](examples/04-sample-research-brief.md), the green CI badge, and the
[under-three-minute demo storyboard](docs/demo-script.md). The final evidence set will add:

- Home and ranked-results screenshots from a running DataHub-backed instance.
- The expanded MCP transparency panel.
- The saved Recommendation document open in DataHub.
- A public demonstration video under three minutes.

Capture guidance is in [docs/screenshots/README.md](docs/screenshots/README.md). Screenshots are
intentionally not fabricated before the local DataHub-backed demo is running.

## Known limitations

- Search quality depends on DataHub’s keyword index and the richness of ingested metadata.
- Fixture dates are a static demo snapshot and must be verified at each source URL.
- The live CKAN normalizer cannot recover schema fields when a resource omits them.
- The HTTP client supports JSON and ordinary SSE tool responses, but not OAuth browser flows or resumable long-running streams.
- OpenAI prose adds latency; deterministic explanations are recommended for the demo.
- SQLite research sessions are local and are not a multi-user audit store.

## Future improvements

- Add DataHub semantic search when enabled by the deployment.
- Use lineage, usage, assertions, domains, and glossary terms as rank evidence.
- Add incremental harvesting, change detection, and ingestion run reporting.
- Support OAuth-protected managed MCP endpoints and async recommendation jobs.
- Add feedback capture and ranking-quality evaluation sets.

## Contributing and licence

See [CONTRIBUTING.md](CONTRIBUTING.md). Licensed under the [Apache License 2.0](LICENSE).
