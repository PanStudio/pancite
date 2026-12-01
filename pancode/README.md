# PanCite Agent Plugin

This Agent Plugin runs the PanCite MCP server. One directory serves PanCode, Claude Code and
Codex: `plugin.json` and `mcp.json` are the Agent Plugins 1.0.0 manifests PanCode reads, and
`.claude-plugin/`, `.codex-plugin/` and `.mcp.json` are the manifests those hosts read. The
plugin carries content only and runs no code inside its host. PanCite is licensed under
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

`mcp.json` launches `uvx --from pancite==0.3.0 pancite --no-env-file`. The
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
[providers](https://github.com/PanStudio/pancite/blob/v0.3.0/docs/providers.md).

## Claude Code and Codex

Both hosts load this directory unchanged and start the server from `.mcp.json` with the same
pinned `uvx` launch, without PanCode's action classes. Pass optional provider keys through the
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
