# PanCite release checks

`CHANGELOG.md` is the release history. Every generated version derives from `pyproject.toml`;
`release/product.json` holds the canonical name, descriptions, keywords, registry namespace and
release authorization, and `scripts/prepare_release.py` writes `server.json` and the plugin
manifests from it.

## Assets

| Asset | Purpose |
|---|---|
| `release/product.json` | Canonical product metadata and release authorization |
| `server.json` | Official MCP Registry metadata for the PyPI artifact |
| `CITATION.cff` | Citation metadata; `prepare_release.py` sets its `version` and dates a new version the day it runs |
| README `mcp-name` marker | PyPI package ownership evidence for `io.github.panmorphic/pancite` |
| `pancode/` | The Agent Plugin: Agent Plugins 1.0.0 `plugin.json` and `mcp.json` only |
| `.claude-plugin/`, `.codex-plugin/`, `.mcp.json` | Claude Code and Codex plugin manifests for the repository root |
| `assets/` | Icons and the social card |
| `llms-install.md` | Pinned installation steps for agents |
| `release/schemas/` | Pinned upstream schemas for offline validation, with attribution |

The registry schema version is **2025-12-11**. It is independent of the **2026-07-28** MCP wire
specification; do not rename one to match the other.

## Local checks

```bash
uv sync --locked
uv run ruff check src tests scripts
uv run ruff format --check src tests scripts
uv run mypy src/pancite
uv run python scripts/prepare_release.py --check
uv run pytest -q
uv build
uv run python scripts/check_distribution.py --directory dist --install
uv run pancite-panwrite --check
uv run python scripts/check_panwrite.py --panwrite-root ../panwrite
```

`scripts/smoke_public.py` is a separate, explicit check against the free public APIs.
Licensed providers need a configured account before any live-access claim.

## Publishing

CI never publishes. The manual `publish.yml` workflow runs `scripts/release_gate.py` against a
reviewed tag, repeats the checks above and publishes the tested wheel and sdist through PyPI
Trusted Publishing. Register `server.json` with the MCP Registry only after the PyPI artifact is
live, since registry ownership validation reads it.
