# Devpost submission package

Use this copy for **Build with DataHub: The Agent Hackathon**. Replace every unchecked URL
placeholder only after the final DataHub-backed recording is complete.

## Submission fields

### Project name

OpenData Compass

### Tagline

Turn a public-data research question into an explainable shortlist grounded in DataHub.

### Challenge

Agents That Do Real Work

### Repository

<https://github.com/egg3552/opendata-compass>

### Project URL

Use the public repository URL above unless a hosted application is available before submission.
The hackathon accepts a repository with clear setup instructions as the project access URL.

### Video URL

Pending — add the public YouTube or Vimeo URL after recording. Keep the final cut under three
minutes.

## Short description

OpenData Compass is an AI-assisted public-dataset discovery agent built on DataHub. A researcher
describes a question or product idea in natural language. The agent extracts requirements such as
subject, geography, time range, format, granularity, freshness, and licence; searches governed
Dataset entities through the official DataHub MCP server; retrieves full metadata; and ranks the
strongest matches with a deterministic 0–100 score.

Every recommendation exposes its evidence, limitations, DataHub URN, metadata fields, and search
provenance. Missing facts remain explicitly “Not provided.” On request, the agent writes the
question, interpreted requirements, ranked recommendations, reasoning, timestamp, and related
dataset URNs back to DataHub as a Recommendation document. This turns one researcher’s discovery
work into reusable context for the next person or agent.

DataHub is the foundation rather than a storage detail: its Python SDK ingests normalized public
metadata, its official MCP server handles all application discovery and entity retrieval, and its
`save_document` tool preserves the result. The application never silently searches fixture JSON
when DataHub is unavailable.

## Devpost narrative

### Inspiration

Public data is abundant but fragmented across portals. Dataset titles rarely reveal whether a
source covers the right geography, years, format, licence, or level of detail. Researchers often
repeat the same discovery and comparison work, then lose the reasoning behind their choice.

OpenData Compass treats discovery as a governed agent task. DataHub supplies trusted context,
while the application makes the ranking logic visible and stores the completed research back in
the context graph.

### What it does

- Converts a natural-language need into validated dataset requirements.
- Sends several targeted searches to DataHub through the official MCP server.
- Deduplicates Dataset URNs and retrieves full entity metadata.
- Scores candidates deterministically across topic, geography, time, format, licence,
  completeness, recency, and provider evidence.
- Explains each result using retrieved metadata only and exposes limitations.
- Finds related datasets from shared tags, providers, geography, and schema fields.
- Saves a reusable Recommendation document to DataHub through MCP.
- Shows precise unavailable and misconfiguration states instead of substituting fake results.

### How it was built

The server-rendered application uses Django 5 and Python 3.12. Importers normalize metadata from
data.gov.uk, U.S. Data.gov, World Bank Open Data, or a provenance-labelled 42-record fixture.
The `acryl-datahub` SDK emits stable Dataset entities, tags, custom properties, and schema fields
to DataHub Core.

At query time, the application uses the official DataHub MCP server’s `search` and `get_entities`
tools. Normal Python code calculates the score, making rankings reproducible and inspectable.
Demo mode uses deterministic intent extraction and explanation templates; an OpenAI model is
optional. SQLite stores only local research-session state. Explicit user action calls the MCP
`save_document` tool to write the final brief back to DataHub.

### Challenges

- Mapping inconsistent portal metadata into stable DataHub entities without hiding provenance.
- Handling sparse metadata honestly while still producing useful comparisons.
- Supporting MCP JSON and event-stream responses behind a streamable-HTTP bridge.
- Keeping LLM output away from ranking decisions and preventing unsupported claims.
- Making DataHub and MCP failures visible without silently falling back to fixture search.

### Accomplishments

- DataHub-backed discovery and document write-back form one complete agent workflow.
- Deterministic 0–100 scoring exposes evidence and limitations for every recommendation.
- Stable URNs make repeated ingestion idempotent.
- Fixture and live importers preserve source URLs and provenance.
- Automated tests cover intent, normalization, ingestion aspects, ranking, MCP handling,
  explanations, brief serialization, and Django views.
- The application remains useful without a paid model while still using real DataHub metadata.

### What was learned

Reliable agents need more than retrieval. They need governed context, explicit evidence, failure
states, and a way to preserve completed work. DataHub’s entity model and MCP tools made it
possible to keep discovery grounded while making each recommendation traceable.

### What is next

- Add DataHub semantic search when enabled.
- Use lineage, assertions, glossary terms, domains, and usage as ranking evidence.
- Add incremental harvesting and source-change detection.
- Capture feedback and build ranking-quality evaluation sets.
- Support authenticated managed MCP endpoints and asynchronous recommendation jobs.

## Judging evidence

### Use of DataHub

- SDK ingestion creates Dataset entities, platform metadata, tags, properties, and schema fields.
- MCP `search` and `get_entities` power every application recommendation.
- MCP `save_document` writes completed research and related Dataset URNs back to DataHub.
- The transparency panel exposes search terms, candidate counts, fields, and URNs.

### Technical execution

- Unit suite, Ruff formatting/lint, Django checks, and migration drift checks run in CI.
- Stable URNs and normalized metadata make ingestion repeatable.
- MCP tool discovery, JSON/SSE decoding, malformed responses, timeouts, and disabled mutation
  states are handled explicitly.
- Live DataHub coverage is isolated behind an opt-in integration test.

### Originality

OpenData Compass is not another catalogue search box. It composes requirement extraction,
multi-query retrieval, deterministic comparison, grounded explanation, related-data discovery,
and knowledge write-back into one traceable public-data research workflow.

### Real-world usefulness

Researchers, product teams, journalists, and public-sector analysts can compare fragmented
sources without losing constraints or repeating selection work. Saved briefs preserve both the
choice and its rationale.

### Submission quality

- README contains setup, architecture, configuration, examples, limits, and troubleshooting.
- `examples/` contains three representative scenarios and a sample research brief.
- `docs/demo-script.md` provides an under-three-minute recording plan.
- `docs/screenshots/README.md` defines honest DataHub-backed screenshots.

## Final submission checklist

- [ ] Enable hardware virtualization and run the full DataHub-backed flow.
- [ ] Confirm `search`, `get_entities`, and `save_document` in MCP `tools/list`.
- [ ] Run the live integration test.
- [ ] Capture the four documented screenshots.
- [ ] Record and publish a video under three minutes.
- [ ] Add the public video URL above and to Devpost.
- [x] Confirm the GitHub repository is public and anonymously readable.
- [x] Confirm GitHub detects the `Apache-2.0` licence.
- [x] Confirm the current pushed `main` workflow succeeds.
- [ ] Reconfirm the workflow after these submission-readiness changes are pushed.
- [ ] Add a GitHub About description and topics:
  `AI-assisted public dataset discovery agent grounded in DataHub metadata`;
  `datahub`, `mcp`, `ai-agent`, `open-data`, `django`, `hackathon`.
- [x] Check all 42 fixture source URLs and the documented setup links anonymously; replace the
  retired GOV.UK road-safety URL.
- [ ] Submit before the Devpost deadline.
