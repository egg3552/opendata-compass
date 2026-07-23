# Under-three-minute demo script

Target length: 2:35–2:50.

The recording must visibly prove three things: DataHub contains the source metadata, the
application retrieves and ranks that metadata through MCP, and the finished recommendation is
written back to DataHub.

## 0:00–0:20 — Problem and catalogue

“Public datasets live across dozens of portals, and titles alone don’t tell us whether a source covers the right geography, years, format, or licence. OpenData Compass uses DataHub as a governed public-data catalogue.”

Show DataHub at `localhost:9002`, search the `opendata` platform, and open a fixture-ingested Dataset. Point to its description, tags, custom properties, schema, external URL, and static-fixture label.

## 0:20–0:45 — Ask naturally

Open OpenData Compass. Point to the green MCP indicator and Demo mode badge. Paste:

> I am building a tool to compare housing affordability and average income across UK regions.

Submit.

## 0:45–1:25 — Requirements and rankings

Show the interpreted subject and geography. Scroll through ranked cards and call out the deterministic score, provider, geography, time, formats, licence, grounded explanation, limitations, and expandable URN/schema/related datasets.

Say: “The language model never chooses the ranking, and in this demo there is no paid model at all. Demo mode still searches real DataHub metadata.”

## 1:25–1:55 — Transparency

Expand **How DataHub powered this recommendation**. Show the multiple `/q` terms, candidate count, metadata fields, and DataHub URNs.

Say: “Every displayed dataset came back from the official MCP server; there is no hidden fixture search.”

## 1:55–2:25 — Write knowledge back

Click **Save research brief**. Show the success message and updated write-back state/URN. Return to DataHub, open Documents under Shared, and show the new Recommendation with the question, requirements, ranked URNs, reasoning, timestamp, and related assets.

## 2:25–2:45 — Close

“OpenData Compass turns fragmented public metadata into an explainable shortlist, with DataHub powering ingestion, discovery, governance, and reusable knowledge. Next we would add semantic search, lineage and quality signals, and more live connectors.”

## Pre-recording checklist

- DataHub Core, MCP bridge, and Django are warm.
- Run fixture ingestion once immediately before recording.
- Confirm `save_document` appears in MCP `tools/list`.
- Use Demo mode to remove model latency and paid-key risk.
- Keep the browser at 1280×800 or wider and zoom at 100%.
- Close terminals, notifications, bookmarks, tokens, and unrelated browser tabs.
- Rehearse once with a timer; cut pauses rather than speeding up narration.
- Record one uninterrupted backup take before attempting close-up edits.

## Shot checklist

- DataHub Dataset entity with tags, custom properties, schema, and source URL.
- Green **DataHub MCP connected** state.
- Natural-language query submission.
- Interpreted requirements and at least two ranked results.
- Score evidence, limitations, URN, and related datasets.
- Expanded DataHub transparency panel.
- Successful **Save research brief** state.
- Saved Recommendation document open in DataHub with related assets.

## Claims to avoid

- Do not call fixture metadata live or current.
- Do not claim semantic search, lineage-based ranking, or production readiness.
- Do not imply the optional OpenAI model chooses rankings.
- Do not show results produced while MCP or DataHub is unavailable.
