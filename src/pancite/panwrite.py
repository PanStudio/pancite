"""Bounded PanWrite companion process using the official MCP client and stdio server.

The bridge accepts a single JSON request. No command, URL, credential or file path
can be supplied in that request. Search records remain unverified candidates.
"""

import argparse
import asyncio
import json
import os
import signal
import sys
import time
import uuid
from typing import Annotated, Any, Literal, Self

import anyio
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client
from pydantic import Field, ValidationError, model_validator

from . import __version__
from .citations import bibtex, warnings
from .models import ImpactResult, Model, ProvidersResult, SearchResult, Text

SCHEMA: Literal["pancite.panwrite/v1"] = "pancite.panwrite/v1"
MAX_INPUT = 16384
MAX_OUTPUT = 2 * 1024 * 1024
Provider = Literal[
    "crossref",
    "datacite",
    "europe_pmc",
    "arxiv",
    "semantic_scholar",
    "openalex",
    "serpapi",
    "searchapi",
    "scopus",
    "wos",
]
# Forward runtime essentials and declared provider settings only. Do not inherit
# unrelated host tokens, Python injection options, proxies, or default providers.
ENVIRONMENT = (
    "PATH",
    "SYSTEMROOT",
    "WINDIR",
    "LANG",
    "LC_ALL",
    "TMPDIR",
    "TEMP",
    "TMP",
    "PANCITE_CONTACT_EMAIL",
    "SEMANTIC_SCHOLAR_API_KEY",
    "OPENALEX_API_KEY",
    "SERPAPI_API_KEY",
    "SEARCHAPI_API_KEY",
    "SCOPUS_API_KEY",
    "SCOPUS_INSTTOKEN",
    "WOS_API_KEY",
)


SEARCH_PROVIDERS: list[Provider] = ["crossref", "datacite", "europe_pmc"]
IMPACT_PROVIDERS: list[Provider] = ["semantic_scholar", "openalex"]


class ImpactRequestEntry(Model):
    key: Annotated[Text, Field(min_length=1, max_length=200)]
    title: Annotated[Text, Field(min_length=1, max_length=1000)]
    doi: Annotated[Text, Field(min_length=1, max_length=512)] | None = None
    year: Annotated[int, Field(strict=True, ge=1000, le=2200)] | None = None


class Request(Model):
    schema_version: Literal["pancite.panwrite/v1"] = SCHEMA
    operation: Literal["search", "providers", "impact"] = "search"
    query: Annotated[str, Field(min_length=1, max_length=512)] | None = None
    # Omitted: crossref, datacite and europe_pmc for search; semantic_scholar, openalex for impact.
    providers: Annotated[list[Provider], Field(min_length=1, max_length=10)] | None = None
    limit: Annotated[int, Field(strict=True, ge=1, le=25)] = 10
    year: Annotated[int, Field(strict=True, ge=1000, le=2200)] | None = None
    # Omitted: 20 s, or 90 s for impact, whose Semantic Scholar calls are paced one per second.
    timeout_seconds: Annotated[int, Field(strict=True, ge=1, le=600)] | None = None
    entries: Annotated[list[ImpactRequestEntry], Field(min_length=1, max_length=25)] | None = None
    # full keeps the pre-0.2.5 output; minimal and compact pass through to search-papers.
    detail: Literal["minimal", "compact", "full"] = "full"
    limit_total: Annotated[int, Field(strict=True, ge=1, le=150)] | None = None

    @model_validator(mode="after")
    def require_search_query(self) -> Self:
        if self.operation == "search" and (not self.query or not self.query.strip()):
            raise ValueError("A search query is required")
        if (self.operation == "impact") != (self.entries is not None):
            raise ValueError("entries are required for impact and accepted only there")
        if self.operation == "impact" and not set(self.selected) <= set(IMPACT_PROVIDERS):
            raise ValueError("impact supports semantic_scholar and openalex")
        return self

    @property
    def selected(self) -> list[Provider]:
        default = IMPACT_PROVIDERS if self.operation == "impact" else SEARCH_PROVIDERS
        return list(dict.fromkeys(self.providers or default))

    @property
    def timeout(self) -> int:
        return self.timeout_seconds or (90 if self.operation == "impact" else 20)


def server_parameters() -> StdioServerParameters:
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "pancite", "--no-env-file"],
        env={key: os.environ[key] for key in ENVIRONMENT if key in os.environ},
    )


async def execute(request: Request, server: Any = None) -> dict[str, Any]:
    started = time.monotonic()
    request_id = str(uuid.uuid4())
    # Use AnyIO cancellation so the SDK's shielded process-group shutdown can
    # finish. Native asyncio Task.cancel() can interrupt that cleanup.
    with anyio.fail_after(request.timeout):
        # Suppress SDK/server diagnostics here: a tool boundary must not relay
        # third-party exception bodies, private queries or environment values.
        with open(os.devnull, "w") as diagnostics:  # noqa: ASYNC230 -- local null device
            async with Client(
                server
                if server is not None
                else stdio_client(server_parameters(), errlog=diagnostics),
                read_timeout_seconds=request.timeout,
            ) as client:
                arguments: dict[str, Any] = {}
                tool = "list-providers"
                if request.operation == "search":
                    if not request.query or not request.query.strip():
                        raise ValueError("empty query")
                    tool = "search-papers"
                    arguments = {
                        "query": request.query,
                        "providers": request.selected,
                        "limit": min(request.limit, 20)
                        if any(p in request.selected for p in ("serpapi", "searchapi"))
                        else request.limit,
                        "include_abstract": True,
                        "detail": request.detail,
                    }
                    if request.limit_total is not None:
                        arguments["limit_total"] = request.limit_total
                    if request.year is not None:
                        arguments.update(year_from=request.year, year_to=request.year)
                elif request.operation == "impact":
                    tool = "citation-impact"
                    arguments = {
                        "papers": [
                            {
                                "key": entry.key,
                                "title": entry.title,
                                **({"identifier": entry.doi} if entry.doi else {}),
                                **({"year": entry.year} if entry.year is not None else {}),
                            }
                            for entry in request.entries or []
                        ],
                        "providers": request.selected,
                    }
                result = await client.call_tool(tool, arguments)
    if result.is_error or result.structured_content is None:
        raise ValueError("MCP tool did not return a successful structured result")
    data = result.structured_content
    metadata: dict[str, Any] = {
        "backend": "pancite",
        "version": __version__,
        "transport": "mcp-stdio",
        "request_id": request_id,
        "elapsed_ms": round((time.monotonic() - started) * 1000),
    }
    if request.operation == "providers":
        return {
            "schema_version": SCHEMA,
            "providers": ProvidersResult.model_validate(data).model_dump(),
            "metadata": metadata,
        }
    if request.operation == "impact":
        impact = ImpactResult.model_validate(data)
        metadata.update(
            operation="impact",
            providers=request.selected,
            returned=len(impact.items),
            matched=impact.matched,
            ambiguous=impact.ambiguous,
            not_found=impact.not_found,
            unavailable=impact.unavailable,
            errors=[
                {"key": item.key, **issue.model_dump()}
                for item in impact.items
                for issue in item.issues
            ],
            interpretation=impact.interpretation,
        )
        return {
            "schema_version": SCHEMA,
            "results": [
                {
                    "key": item.key,
                    "status": item.status,
                    "title": item.title,
                    "year": item.year,
                    "citation_count": item.citation_count,
                    "influential_citation_count": item.influential_citation_count,
                    "provider": item.provider,
                    "identifier": item.identifier,
                    "observed_at": item.observed_at,
                    "warnings": item.warnings,
                    "pancite": item.paper.model_dump(
                        exclude={"abstract", "abstract_missing_reason"}
                    )
                    if item.paper
                    else None,
                }
                for item in impact.items
            ],
            "metadata": metadata,
        }
    search = SearchResult.model_validate(data)
    papers = search.papers[: request.limit]
    metadata.update(
        query=search.query,
        total=search.returned,
        returned=len(papers),
        providers=search.providers,
        errors=[issue.model_dump() for issue in search.issues],
        warnings=search.warnings,
        ordering="Provider ranks interleaved; no global relevance or citation-count ranking.",
        truncated=len(search.papers) > len(papers),
        # Keep provider page state explicitly separate from the displayed total limit.
        provider_limit=arguments["limit"],
        detail=request.detail,
        limit_total=request.limit_total,
        next_offsets=search.next_offsets,
        next_cursors=search.next_cursors,
    )
    return {
        "schema_version": SCHEMA,
        "results": [
            {
                "id": paper.id,
                "title": paper.title,
                "year": paper.year,
                "doi": paper.identifiers.get("doi"),
                "venue": paper.venue,
                "authors": [author.model_dump(exclude_none=True) for author in paper.authors],
                "abstract": paper.abstract,
                "source": "pancite",
                "url": paper.url,
                "externalIds": {"DOI": paper.identifiers["doi"]}
                if "doi" in paper.identifiers
                else {},
                "verification": "candidate",
                "bibtex": bibtex(paper),
                "warnings": warnings(paper),
                # The record's abstract is already top-level; minimal omits defaults and the copy.
                "pancite": paper.model_dump()
                if request.detail == "full"
                else paper.model_dump(
                    exclude_defaults=request.detail == "minimal", exclude={"abstract"}
                ),
            }
            for paper in papers
        ],
        "metadata": metadata,
    }


async def _supervised(request: Request) -> dict[str, Any]:
    loop = asyncio.get_running_loop()
    with anyio.CancelScope() as scope:
        if sys.platform != "win32":
            for sig in (signal.SIGTERM, signal.SIGINT):
                loop.add_signal_handler(sig, scope.cancel)
        result = await execute(request)
    if scope.cancel_called:
        raise TimeoutError("Companion cancelled")
    return result


def run() -> None:
    parser = argparse.ArgumentParser(
        description="PanCite companion bridge for PanWrite (one JSON request on stdin)"
    )
    parser.add_argument("--version", action="version", version=f"pancite-panwrite {__version__}")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check real MCP startup and provider configuration without API calls",
    )
    args = parser.parse_args()
    try:
        if args.check:
            request = Request(operation="providers")
        else:
            raw = sys.stdin.buffer.read(MAX_INPUT + 1)
            if len(raw) > MAX_INPUT:
                raise ValueError("request too large")
            payload = json.loads(raw)
            request = Request.model_validate(payload)
            if request.operation == "search" and "query" not in payload:
                raise ValueError("query is required")
        output = json.dumps(asyncio.run(_supervised(request)), ensure_ascii=False).encode("utf-8")
        if len(output) > MAX_OUTPUT:
            raise ValueError("response too large")
        sys.stdout.buffer.write(output + b"\n")
    except (ValidationError, ValueError, UnicodeError):
        print(
            json.dumps(
                {
                    "error": "Invalid request or incompatible PanCite response; check bridge versions and input bounds."
                }
            ),
            file=sys.stderr,
        )
        raise SystemExit(1) from None
    except (TimeoutError, asyncio.CancelledError, KeyboardInterrupt):
        print(json.dumps({"error": "PanCite request timed out."}), file=sys.stderr)
        raise SystemExit(124) from None
    except Exception:
        print(
            json.dumps({"error": "PanCite MCP connection failed; run pancite-panwrite --check."}),
            file=sys.stderr,
        )
        raise SystemExit(1) from None


if __name__ == "__main__":
    run()
