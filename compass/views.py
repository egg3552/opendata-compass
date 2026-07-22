from __future__ import annotations

import logging

from django.conf import settings
from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from compass.forms import SearchForm
from compass.models import ResearchSession
from compass.services.agent.pipeline import recommend
from compass.services.briefs import serialize_research_brief
from compass.services.datahub.mcp import (
    DataHubMCPClient,
    MCPError,
    MCPToolUnavailable,
    MCPUnavailable,
)

logger = logging.getLogger(__name__)


@require_GET
def home(request: HttpRequest) -> HttpResponse:
    return render(request, "compass/home.html", {"form": SearchForm()})


@require_POST
def search(request: HttpRequest) -> HttpResponse:
    form = SearchForm(request.POST)
    if not form.is_valid():
        return render(request, "compass/home.html", {"form": form}, status=400)
    question = form.cleaned_data["question"]
    constraints = []
    if geography := form.cleaned_data.get("geography"):
        constraints.append(f"Geography: {geography}")
    if preferred_format := form.cleaned_data.get("preferred_format"):
        constraints.append(f"Preferred format: {preferred_format}")
    if form.cleaned_data.get("open_licence"):
        constraints.append("Open licence required")
    pipeline_question = question + (
        "\n\nConstraints: " + "; ".join(constraints) if constraints else ""
    )
    session = ResearchSession.objects.create(question=question, status="running")
    try:
        result = recommend(pipeline_question)
        session.requirements = result.intent.model_dump(mode="json")
        session.recommendations = [item.model_dump(mode="json") for item in result.recommendations]
        session.transparency = {
            "search_terms": result.search_terms,
            "candidate_count": result.candidate_count,
            "candidate_urns": result.candidate_urns,
            "fields_used": result.fields_used,
            "brief_written": False,
        }
        session.status = "complete"
    except MCPUnavailable as exc:
        session.status = "datahub_unavailable"
        session.error_message = str(exc)
    except MCPToolUnavailable as exc:
        session.status = "mcp_misconfigured"
        session.error_message = str(exc)
    except MCPError as exc:
        session.status = "mcp_error"
        session.error_message = str(exc)
    except Exception:
        logger.exception("recommendation.failed")
        session.status = "error"
        session.error_message = (
            "The recommendation pipeline could not complete. Check the application logs."
        )
    session.save()
    return redirect("compass:results", session_id=session.id)


@require_GET
def results(request: HttpRequest, session_id) -> HttpResponse:
    session = get_object_or_404(ResearchSession, id=session_id)
    return render(request, "compass/results.html", {"research": session})


@require_POST
def save_brief(request: HttpRequest, session_id) -> HttpResponse:
    session = get_object_or_404(ResearchSession, id=session_id)
    if session.status != "complete" or not session.recommendations:
        messages.error(request, "Only a completed recommendation can be saved.")
        return redirect("compass:results", session_id=session.id)
    if session.datahub_document_urn:
        messages.info(request, "This research brief is already saved in DataHub.")
        return redirect("compass:results", session_id=session.id)
    title = f"Research brief: {session.question[:100]}"
    related_assets = [item["dataset"]["urn"] for item in session.recommendations]
    try:
        with DataHubMCPClient(
            settings.DATAHUB_MCP_URL, timeout=settings.EXTERNAL_REQUEST_TIMEOUT
        ) as client:
            urn = client.save_document(title, serialize_research_brief(session), related_assets)
    except MCPToolUnavailable:
        messages.error(
            request,
            "Write-back is disabled. Start the official DataHub MCP server with "
            "TOOLS_IS_MUTATION_ENABLED=true and SAVE_DOCUMENT_TOOL_ENABLED=true "
            "(DataHub Core 1.4.0+).",
        )
    except MCPError as exc:
        messages.error(request, f"The research brief was not saved: {exc}")
    else:
        session.datahub_document_urn = urn
        transparency = dict(session.transparency)
        transparency["brief_written"] = True
        session.transparency = transparency
        session.save(update_fields=["datahub_document_urn", "transparency"])
        messages.success(request, "Research brief saved to DataHub.")
    return redirect("compass:results", session_id=session.id)


@require_GET
def integration_status(_request: HttpRequest) -> HttpResponse:
    try:
        with DataHubMCPClient(settings.DATAHUB_MCP_URL, timeout=2.5) as client:
            tools = client.list_tools()
        if {"search", "get_entities"}.issubset(tools):
            return HttpResponse('<span class="status-dot online"></span> DataHub MCP connected')
        return HttpResponse(
            '<span class="status-dot warning"></span> MCP missing discovery tools', status=503
        )
    except MCPError:
        return HttpResponse(
            '<span class="status-dot offline"></span> DataHub MCP unavailable', status=503
        )
