from __future__ import annotations

from compass.models import ResearchSession


def serialize_research_brief(session: ResearchSession) -> str:
    requirements = session.requirements
    lines = [
        "# OpenData Compass research brief",
        "",
        f"**Created:** {session.created_at.isoformat()}",
        "",
        "## Original question",
        "",
        session.question,
        "",
        "## Extracted requirements",
        "",
    ]
    for key, value in requirements.items():
        display = ", ".join(str(item) for item in value) if isinstance(value, list) else value
        lines.append(f"- **{key.replace('_', ' ').title()}:** {display or 'Not provided'}")
    lines.extend(["", "## Recommended datasets", ""])
    for index, recommendation in enumerate(session.recommendations, start=1):
        dataset = recommendation["dataset"]
        limitations = (
            "; ".join(recommendation.get("limitations", []))
            or "None identified from the retrieved metadata"
        )
        lines.extend(
            [
                f"### {index}. {dataset['name']} — {recommendation['score']}/100",
                "",
                f"- **DataHub URN:** `{dataset['urn']}`",
                f"- **Provider:** {dataset.get('provider') or 'Not provided'}",
                f"- **Source:** {dataset.get('source_url') or 'Not provided'}",
                f"- **Why it matches:** {recommendation.get('explanation') or 'Not provided'}",
                f"- **Limitations:** {limitations}",
                "",
            ]
        )
    lines.extend(
        [
            "## Provenance",
            "",
            "Recommendations were generated from metadata returned by the DataHub MCP "
            "server and ranked deterministically by OpenData Compass.",
        ]
    )
    return "\n".join(lines)
