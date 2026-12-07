"""Generate local registry/plugin metadata. Never installs, publishes or submits."""

import argparse
import json
import re
import tomllib
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Every tool the server registers. A tool a later release adds stays `unknown` in PanCode,
# which asks before each call, until it is listed here.
PANCODE_READ_TOOLS = (
    "batch-citations",
    "citation-impact",
    "enhance-citation",
    "find-open-access",
    "find-scholar-id",
    "get-citation",
    "list-providers",
    "paper-metrics",
    "related-papers",
    "resolve-paper",
    "search-papers",
    "verify-citation",
)

PANCODE_README = """\
# PanCite Agent Plugin

This Agent Plugin runs the PanCite MCP server. It holds only the Agent Plugins 1.0.0 manifests,
`plugin.json` and `mcp.json`, which PanCode reads. The plugin carries content only and runs no
code inside its host. PanCite is licensed under
Apache-2.0.

## Install

From the hub, once it lists this Agent Plugin:

```bash
pancode hub install plugin:pancite
```

From a checkout of this repository:

```bash
pancode hub install <checkout>/pancode --user
```

## Approve the server

PanCode asks for two approvals. The first approves the launch; the second approves the tool
surface the server serves. Without `--hash`, the second command prints the surface digest and
records nothing; repeat it with `--hash <digest>` to record it.

```bash
pancode mcp trust pancite
pancode mcp trust pancite --surface
```

## The launch

`mcp.json` launches `uvx --from pancite=={version} pancite --no-env-file`. The
exact version pins uv's input, not the bytes PyPI serves for it. The first launch needs PyPI
to install the package into uv's cache; later launches reuse that cache. `uvx` must be on
`PATH`. The server reads only its process environment and never a `.env` file in the
plugin directory.

## Action classes

Every tool is declared `read`, so lookups run without asking. No tool writes a file, takes a
file path or changes state outside the server's process: the server queries fixed scholarly
API hosts, formats BibTeX the caller supplies, reports its own provider configuration, and
caches metadata in process only. A tool a later PanCite release adds stays `unknown`, which
asks, until this plugin lists it.

## Keys and provider terms

PanCode passes an MCP server only a safe allowlist of environment variables, so no credential
in your shell reaches this server, and the plugin sets none. The free providers need no key. To
use a keyed or metered provider, write your own user-scope server declaration with the keys in
its `env`. Choosing such a provider accepts that provider's terms; see
[providers](https://github.com/PanStudio/pancite/blob/v{version}/docs/providers.md).

## Claude Code and Codex

Both hosts install the repository root as their plugin, from `.claude-plugin/`, `.codex-plugin/`
and `.mcp.json` there, and start the server with the same pinned `uvx` launch, without PanCode's
action classes. Pass optional provider keys through the
host's own environment or secret settings; none are bundled here.

## Network

Every lookup needs network. Inside a PanCode fleet worker the server reaches the network only
after `pancode mcp trust pancite --network`.

## Skills

PanCite owns its Agent Skills and ships them over MCP to every client that supports MCP skills,
so this plugin bundles no `SKILL.md`. The server serves `evidence-policy`, `research-workflows`,
`literature-review` and `bibliography-audit` over `skills/list`, plus the `literature-review`
and `bibliography-audit` prompts and the `pancite://methodology` and `pancite://workflows`
resources.

PanCode's hub still declares this server under its former id, `cite-nexus`. Until it lists this
plugin as `pancite`, installing both this plugin and the hub's `cite-nexus` plugin starts two
copies of the server.
"""


def citation(version: str) -> str:
    """CITATION.cff with this version; a new version is dated the day it is prepared."""
    text = (ROOT / "CITATION.cff").read_text()
    if re.search(rf'^version: "{re.escape(version)}"$', text, re.M):
        return text
    text = re.sub(r'^version: ".*"$', f'version: "{version}"', text, flags=re.M)
    return re.sub(r'^date-released: ".*"$', f'date-released: "{date.today()}"', text, flags=re.M)


def outputs() -> dict[str, str]:
    product = json.loads((ROOT / "release/product.json").read_text())
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    server = {
        "command": "uvx",
        "args": ["--from", f"pancite=={version}", "pancite", "--no-env-file"],
    }
    interface = {
        "displayName": product["name"],
        "shortDescription": product["short_description"],
        "longDescription": product["description"],
        "developerName": product["author"]["name"],
        "category": "Productivity",
        "capabilities": ["Read"],
        "websiteURL": product["repository"],
        "brandColor": "#145C53",
        "logo": "./assets/pancite.svg",
        "defaultPrompt": "Search free scholarly sources for my topic, retain source evidence, and verify identifiers before exporting citations.",
    }
    common = {
        "name": product["slug"],
        "version": version,
        "description": product["description"],
        "author": product["author"],
        "homepage": product["repository"],
        "repository": product["repository"],
        "license": product["license"],
        "keywords": product["keywords"],
    }
    optional = {
        "PANCITE_CONTACT_EMAIL": (False, "Optional Crossref polite-pool contact email"),
        "SEMANTIC_SCHOLAR_API_KEY": (True, "Optional Semantic Scholar account key"),
        "OPENALEX_API_KEY": (
            True,
            "Key for explicitly selected OpenAlex queries; account credits apply",
        ),
        "SERPAPI_API_KEY": (True, "Key for explicitly selected commercial Google Scholar queries"),
        "SEARCHAPI_API_KEY": (
            True,
            "Key for explicitly selected commercial Google Scholar queries via SearchApi.io",
        ),
        "SCOPUS_API_KEY": (
            True,
            "Key for explicitly selected Scopus queries; entitlement required",
        ),
        "SCOPUS_INSTTOKEN": (True, "Optional Scopus institutional token"),
        "WOS_API_KEY": (True, "Key for explicitly selected Web of Science Starter queries"),
        "UNPAYWALL_EMAIL": (False, "Optional email for Unpaywall open-access enrichment"),
    }
    # Registry icons must be HTTPS URLs; the release tag pins them to this version's assets.
    raw = (
        product["repository"].replace("https://github.com/", "https://raw.githubusercontent.com/")
        + f"/v{version}"
    )
    files = {
        "server.json": {
            "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
            "name": product["registry_name"],
            "title": product["name"],
            "description": product["short_description"],
            "version": version,
            "repository": {"url": product["repository"], "source": "github"},
            "websiteUrl": product["repository"],
            "icons": [
                {
                    "src": f"{raw}/assets/pancite.svg",
                    "mimeType": "image/svg+xml",
                    "sizes": ["any"],
                },
                {
                    "src": f"{raw}/assets/pancite-400.png",
                    "mimeType": "image/png",
                    "sizes": ["400x400"],
                },
            ],
            "packages": [
                {
                    "registryType": "pypi",
                    "identifier": "pancite",
                    "version": version,
                    "runtimeHint": "uvx",
                    "transport": {"type": "stdio"},
                    "packageArguments": [{"type": "named", "name": "--no-env-file"}],
                    "environmentVariables": [
                        {
                            "name": name,
                            "description": description,
                            "isRequired": False,
                            "isSecret": secret,
                            "format": "string",
                        }
                        for name, (secret, description) in optional.items()
                    ],
                }
            ],
        },
        "pancode/plugin.json": {
            "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
            **common,
            "extensions": {
                "dev.pancode": {
                    "manifestVersion": 1,
                    "compatibility": {"pancode": ">=0.9.0-0"},
                },
            },
        },
        # Claude Code and Codex install the repository root as their plugin; pancode/ holds only
        # the Agent Plugin.
        ".claude-plugin/plugin.json": common,
        ".codex-plugin/plugin.json": {
            **common,
            "mcpServers": "./.mcp.json",
            "interface": interface,
        },
        ".mcp.json": {"mcpServers": {"pancite": {"type": "stdio", **server}}},
        # PanCode's plugin fields (timeoutMs, toolActionClasses) are outside the Agent Plugins
        # schema, so this file carries no $schema.
        "pancode/mcp.json": {
            "mcpServers": {
                "pancite": {
                    "type": "stdio",
                    **server,
                    "timeoutMs": 120000,
                    "toolActionClasses": {tool: "read" for tool in PANCODE_READ_TOOLS},
                }
            }
        },
    }
    rendered = {
        path: json.dumps(data, indent=2, ensure_ascii=False) + "\n" for path, data in files.items()
    }
    rendered["pancode/LICENSE"] = (ROOT / "LICENSE").read_text()
    rendered["pancode/NOTICE"] = (ROOT / "NOTICE").read_text()
    rendered["pancode/README.md"] = PANCODE_README.format(version=version)
    rendered["CITATION.cff"] = citation(version)
    return rendered


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Report drift without writing files")
    args = parser.parse_args()
    rendered = outputs()
    drift = []
    # The Agent Plugin directory holds generated files only.
    for path in sorted((ROOT / "pancode").rglob("*")):
        relative = path.relative_to(ROOT).as_posix()
        if path.is_file() and relative not in rendered:
            drift.append(relative)
            if not args.check:
                path.unlink()
    for relative, content in rendered.items():
        path = ROOT / relative
        if path.exists() and path.read_text() == content:
            continue
        drift.append(relative)
        if not args.check:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
    if args.check and drift:
        raise SystemExit("Release metadata drift: " + ", ".join(drift))
    print(
        f"Release metadata {'checked' if args.check else 'prepared'} locally; {len(drift)} changed files; nothing published."
    )


if __name__ == "__main__":
    main()
