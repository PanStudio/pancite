# Changelog

## 0.5.1 — 2026-12-23

- PanCite is now at https://github.com/panmorphic/pancite, and its MCP Registry name is
  `io.github.panmorphic/pancite`. The PyPI name is unchanged, and so are the tools. If you installed
  the plugin from `PanStudio/pancite`, remove that marketplace and add `panmorphic/pancite`.
- Claude Code and Codex can add this repository as a plugin marketplace and install PanCite from
  it. `scripts/prepare_release.py` generates `.claude-plugin/marketplace.json` and
  `.agents/plugins/marketplace.json`.

## 0.5.0 — 2026-12-13

PanCite 0.5.0 moves its MCP skills to packaged `SKILL.md` files, removes the remaining legacy
surface and tightens provider error and author-completeness reporting. Five changes can break a
setup: the `research-workflows` skill and `pancite://workflows` resource are removed, `scholar_id`
is removed from `get-citation` and `paper-metrics` (pass `identifier` with `scholar:<id>` instead),
`verify-citation` no longer accepts `identifier` as an alias of `citation`, `SERP_API_KEY` and
`SERPAPI_KEY` are no longer read (only `SERPAPI_API_KEY` is read), and `docs/migration.md` is
removed along with the remaining CiteNexus and WTF-P notes.

- Three `SKILL.md` files (`evidence-policy`, `literature-review` and `bibliography-audit`) live
  under `src/pancite/skill_files/<name>/SKILL.md` and ship in the wheel. `Skill.load` refuses
  non-canonical files. `skills/list`, `skills/get`, `skill://` resources, `pancite://methodology`
  and the `literature-review` and `bibliography-audit` prompts all serve the same text. The
  evidence-table retrieval dates, incomplete-author review and open-access steps from the removed
  `research-workflows` skill are folded into the remaining skills.
- A root `.gitattributes` checks out every `*.md` file with LF line endings, so `SKILL.md` files
  are byte-identical on Windows checkouts.
- A 401 or 403 response from a provider that needs no API key now reports that the provider
  refused access and needs no API key instead of telling the caller to check an API key.
- A record with no authors now reports `authors_complete` as `false`, and exporting it warns once
  that no authors were supplied.
- The set of keyed providers is derived from each provider class's `credential` field and its
  `optional_credential` flag (true on Semantic Scholar, whose key is optional) instead of a
  hand-maintained list. `scripts/prepare_release.py` also generates and `--check`s
  `.pancode/mcp.yaml` from `PANCODE_READ_TOOLS` as a project-scope PanCode declaration running
  `uv run --frozen pancite --no-env-file` from the checkout.

## 0.4.0 — 2026-12-01

PanCite 0.4.0 adds citation impact, serves its research skills, tasks and file arguments over
current MCP extensions, and ships one Agent Plugin for PanCode. Tool names and provider IDs from
0.3.0 are unchanged; `citation-impact` is new, for 12 tools in all. Two changes can break a setup:
the CLI no longer reads `./.env` implicitly, and the 0.1 Python helper modules are removed.

- `citation-impact` returns the citation count and Semantic Scholar's influential-citation count
  for 1–25 works, each named by identifier or by a title match checked against the supplied
  title and year. Semantic Scholar answers first, with or without a key; OpenAlex
  `cited_by_count` is the fallback when `OPENALEX_API_KEY` is set. Each item is `matched`,
  `ambiguous`, `not_found` or `unavailable` and carries its source record. More than one work
  runs as a task for clients that declare the Tasks extension. A blank title, identifier or key
  is refused before any request.
- The PanWrite companion adds `operation: "impact"` for 1–25 `{key, title, doi?, year?}` entries
  over `citation-impact`, in the same `pancite.panwrite/v1` envelope. `providers` and
  `timeout_seconds` default per operation (20 s for search, 90 s for impact).
- The 0.1 Python compatibility surface is gone: the `pancite.llm_factory`, `pancite.elicitation`
  and `pancite.tools` modules and the `legacy-ai` extra. The MCP server never used them. Python
  callers use `pancite.service.ResearchService`.
- The per-release notes, publication records, launch kit and 41-channel marketplace tracker
  (`docs/release/`, `release/marketplace*.json|csv`, `scripts/marketplaces.py`) are removed.
  This changelog is the release history and `docs/release/README.md` the release checklist.
- `pancode/` is the Agent Plugin and holds only `plugin.json`, `mcp.json`, the README and the
  licence files. The Claude Code and Codex manifests and `.mcp.json` moved from
  `packaging/pancite/`, which is removed, to the repository root, and
  every host now launches the pinned `uvx --from pancite==<version>` command instead of a
  `pancite` already on `PATH`.
- `scripts/check_panwrite.py` exercises PanWrite's current dispatchers,
  `pancode/plugin/tools/panwrite-tool.js` always and `vendors/claude/tools/panwrite-tool.js` when
  that directory exists, and checks for `panwrite_status`. Docs name PanCode and Claude Code as
  the hosts with the dispatcher binding and drop the old host and WTF-P names.
- The CLI no longer reads `./.env` from the directory it is launched in. A `.env` there belongs to
  whatever project the MCP client started in, and could silently supply or override provider
  keys. Name a file with `--env-file PATH`, or pass variables through the client's `env` block.
  `--no-env-file` is now the default and stays accepted.
- Every tool has a title, also set in `annotations.title`, and every parameter a description.
  `providers` is an enum of the provider IDs with 1–10 items and `related-papers` `provider` an
  enum of the graph providers, so an unknown ID is rejected before any request. The
  exactly-one-of arguments say so in both property descriptions.
- Resources and prompts carry titles; prompt arguments carry descriptions, and
  `completion/complete` suggests values for the `literature-review` `scope` argument.
- The server and its tools carry `data:` SVG and PNG icons; `server.json` lists the release's
  icon files.
- 2026-07-28 clients no longer see `listChanged` or `resources.subscribe`: PanCite's lists never
  change and it publishes nothing, so the unused `subscriptions/listen` handler is gone.
- Skills over MCP (`io.modelcontextprotocol/skills`): `skills/list` and `skills/get` serve
  `evidence-policy`, `research-workflows`, `literature-review` and `bibliography-audit`, with
  each `SKILL.md` readable at `skill://pancite/<name>/SKILL.md` and listed with its SHA-256
  digest and byte size. Clients on earlier protocol versions see the files as plain resources.
- The `evidence-policy` skill and `pancite://methodology` also state source fit, verification
  statuses, open-access results and task behaviour.
- Experimental file arguments (`io.modelcontextprotocol/files` draft): `verify-citation` accepts a
  `file` holding one BibTeX entry, RIS record, CSL-JSON item or identifier, and
  `enhance-citation` a BibTeX file, sent inline as base64 up to 100,000 bytes. The server
  advertises `maxInlineBytes` and no upload. Type, size and any SHA-256 digest are checked before
  the tool runs, and a file without `data` is refused with a message to send it inline. The
  optional `file` argument is listed in the shared public `tools/list` response alongside the
  existing string arguments.
- Tasks (`io.modelcontextprotocol/tasks`): for 2026-07-28 requests that declare the extension,
  `batch-citations` and `search-papers` across more than one provider return a task.
  `tasks/get` reports its status and, once completed, the tool result; `tasks/cancel` stops the
  work; `tasks/update` is acknowledged. Unknown or expired task IDs are invalid params. Task runs
  have no operation time budget and send no progress notifications. Tasks are kept in memory for
  an hour, at most 64 at once, and are lost on restart.
- Ordinary 2026-07-28 results carry the server identity without its icons; `server/discover` and
  `initialize` still carry them.

## 0.3.0 — 2026-11-26

CiteNexus is now PanCite. This release renames every identifier and
adds no aliases for the old names. Tool names, tool behavior and provider IDs are unchanged.

- The PyPI project is `pancite`; `cite-nexus-mcp` receives no further releases. Install with
  `uv tool install pancite==0.3.0` or launch with `uvx --from pancite==0.3.0 pancite`.
- The repository moved to https://github.com/panmorphic/pancite and the official MCP Registry
  name is `io.github.PanStudio/pancite`.
- The `cite-nexus-mcp` and `cite-nexus-wtfp` commands are now `pancite` and `pancite-panwrite`.
- The Python import package `cite_nexus_mcp` is now `pancite`.
- Environment variables use the `PANCITE_` prefix: `PANCITE_CONTACT_EMAIL`,
  `PANCITE_DEFAULT_PROVIDERS`, `PANCITE_TIMEOUT`, `PANCITE_OPERATION_TIMEOUT`,
  `PANCITE_RETRIES`, `PANCITE_CONCURRENCY`, `PANCITE_CACHE_TTL` and `PANCITE_CACHE_SIZE`.
  `CITE_NEXUS_*` variables are no longer read.
- The MCP server name and the server id in the plugin and PanCode pack manifests are `pancite`;
  the plugin bundle moved to `packaging/pancite/`.
- WTF-P is now PanWrite. The companion module is `pancite.panwrite` and its protocol is
  `pancite.panwrite/v1`; each result carries its source record in `pancite` instead of
  `citeNexus`. PanWrite selects it with `--backend=pancite` and finds it through
  `PANWRITE_PANCITE_COMMAND`. PanWrite releases that expect `cite-nexus.wtfp/v1` do not work with
  this release. `scripts/check_wtfp.py --wtfp-root` is now `scripts/check_panwrite.py --panwrite-root`.
- The license changes from MIT to Apache-2.0, with a NOTICE file.

## 0.2.6 — 2026-11-25

Adds a PanCode pack. The server is unchanged from 0.2.5.

- A PanCode pack in `pancode/`, generated by `scripts/prepare_release.py`, launches
  `uvx --from cite-nexus-mcp==<version>` and declares every tool `read`.

## 0.2.5 — 2026-11-15

Tool output, descriptions and search relevance tuned after a live PanWrite run in an agent host,
where a 27B local model spent about 20K tokens on three searches and misread verification results.

- `search-papers` adds `limit_total`, which caps records across providers, and `detail: "minimal"`,
  which returns id, title, year, the first three authors, venue and DOI/arXiv/PMID and omits
  default-valued fields. The description states that `limit` applies per provider.
- `verify-citation` accepts `identifier` as an alias of `citation`. Results add `match`
  (`identifier` or `metadata`) and `claim_support: "not_checked"`; verification never checks
  whether a paper supports a claim.
- Records without an abstract return `abstract: null` with `abstract_missing_reason`, so callers
  do not infer findings from titles. Searches without `include_abstract` say abstracts were omitted.
- Every tool description includes one example call.
- The `cite-nexus.wtfp/v1` companion request accepts `detail` (`minimal`, `compact` or `full`;
  default `full`) and `limit_total`, passes both to `search-papers`, and echoes them in metadata.
  The default output is unchanged.
- arXiv plain-text queries require every non-stopword term. Previously `all:` applied only to the
  first word and the rest were OR'd, which ranked unrelated multi-agent papers first. Explicit
  field or boolean syntax passes through unchanged.
- `list-providers` and `search-papers` recommend `arxiv` and `semantic_scholar` for
  computer-science queries and state that ordering interleaves provider ranks.
- The README documents an agent host's `mcp.yaml` declaration and its plugin-scope network
  trust step.

## 0.2.4 — 2026-11-10

0.2.3 was tagged but never published to PyPI; 0.2.4 is the first published release with its changes,
including the SearchApi.io (`searchapi`) provider.

- Fix the installed-wheel distribution check, which expected exactly nine providers and failed on the
  ten that 0.2.3 lists. It now compares the companion's providers with those the installed package
  lists.

## 0.2.3 — 2026-09-23

Add SearchApi.io (`searchapi`) as an alternative commercial provider for Google Scholar discovery, resolution, and citation graphs.

- Add `searchapi` provider adapter accessing `https://www.searchapi.io/api/v1/search` with the `google_scholar` engine.
- Provide a significantly more economical alternative to SerpAPI (~$4/1k queries vs ~$15–$25/1k on SerpAPI) with full parameter and feature parity (`q`, `cluster`, `cites`).
- Support automatic resolution for `scholar:<cluster_id>` identifiers using either `SEARCHAPI_API_KEY` or `SERPAPI_API_KEY`.
- Generalize Google Scholar parser in `commercial.py` to seamlessly normalize both SerpApi and SearchApi.io payload structures (including root-level `authors`, text `publication` summaries, `data_cid` cluster keys, and standard pagination).
- Expose `SEARCHAPI_API_KEY` across configuration, MCP stdio/HTTP servers, tools, and the `cite-nexus-wtfp` bridge companion.
- SerpAPI remains fully supported and unchanged for existing deployments.

## 0.2.2 — 2026-09-17

0.2.1 was merged but never tagged or published; its changes are folded into 0.2.2, the first
release after 0.2.0.

- Report invalid input, unknown providers and provider outcomes as readable tool errors. MCP SDK 2.2
  previously reduced them to "Error executing tool <name>".
- Name the providers that could not find an identifier and suggest search-papers for titles.
- Reject undeclared tool arguments in the input schema (`additionalProperties: false`) and on the
  server, listing the accepted names, so a misnamed `max_results` no longer returns a default page.
- Fix arXiv search and lookup, which failed with HTTP 406 in 0.2.0. arXiv's CDN refuses TLS
  handshakes that offer ALPN without TLS 1.3 post-handshake authentication, which is httpcore's
  default. The HTTP client now enables post-handshake authentication, as Python's `http.client` does.
- Resolve arXiv identifiers through their DataCite DOI (`10.48550/arXiv.<id>`) when arXiv does not
  answer. The record keeps both identifiers and the arXiv issue stays visible as a warning.
- **Default change:** `search-papers` accepts `detail` (`compact` or `full`, default `compact`).
  Compact records return an empty `field_sources`; `sources` still names each provider. Set
  `detail: "full"` for the 0.2.0 record. A default page for three providers drops from 45.4 KB to
  36.7 KB of structured content. The PanWrite companion requests `full`.
- Send tool results as unindented JSON text. The text block previously repeated structured content
  with two-space indentation, 75.0 KB for the same default page; it is now 36.7 KB.

## 0.2.0 — 2026-09-17

CiteNexus becomes a provider-independent scholarly metadata service with public API defaults.

- Migrate to MCP Python SDK 2.2 and protocol 2026-07-28, preserving the legacy protocol path.
- Add typed tools, output schemas, read-only annotations, resources, prompts and progress.
- Add local Streamable HTTP alongside stdio, plus configuration discovery and explicit `.env` loading.
- Add Crossref, DataCite, Europe PMC, arXiv, Semantic Scholar, OpenAlex, Scopus and Web of Science
  Starter alongside the revised SerpAPI integration; add optional Unpaywall enrichment.
- Introduce namespaced identifiers, exact lookup checks, provenance, retained source disagreements,
  version-aware deduplication, native Europe PMC cursor paging and bounded provider requests.
- Add deterministic BibTeX/RIS/CSL-JSON export, citation verification, bounded batch export,
  open-access discovery and citation/reference traversal.
- Correct the citation-count bug: provider totals replace citation-page lengths.
- Remove automatic AI formatting, inferred bibliographic facts and the paid-provider startup requirement.
- Move standalone legacy AI helpers to an optional extra; retain old MCP tool names and SerpAPI aliases.
- Add offline provider fixtures, protocol integration tests, a separate public-API smoke script,
  Python version CI, build configuration and a non-root stdio container definition.
- Rewrite product positioning, configuration, migration and source-access documentation.
- Integrate PanWrite's citation-search workflow through a bounded companion using real MCP stdio;
  preserve candidates and source records, select vendors explicitly, and test timeout cleanup.
- Add `cite-nexus-wtfp --check` and `--no-env-file` for reproducible client-managed configuration.
- Prepare versioned registry and portable/Codex/Claude plugin metadata, a 41-channel marketplace
  inventory, launch copy, icon/social assets, troubleshooting and agent installation guidance.

No release publication or registry registration is performed by this change.
