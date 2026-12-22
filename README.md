# hermes-wikivectors

Official [WikiVectors](https://wikivectors.com) plugin for [Hermes Agent](https://github.com/NousResearch/hermes-agent).

Give Hermes Agent live, current English Wikipedia (updated within the hour of every Wikipedia edit) with semantic + keyword search, cited short answers, batch claim verification, full pages, infobox facts, structured wikitables, entity disambiguation, and paragraph-level edit tracking — with **zero third-party Python dependencies**.

## Install

Install directly from GitHub in Hermes Agent:

```bash
hermes plugins install https://github.com/wikivectors/hermes-wikivectors
```

Verify the manifest and registrations:

```bash
hermes plugins validate ~/.hermes/plugins/wikivectors
```

> Prefer remote MCP instead? Hermes also supports connecting directly to WikiVectors's Streamable HTTP MCP server (`https://wikivectors.com/mcp` with Bearer auth or `https://wikivectors.com/mcp/connect` with OAuth) under `mcp_servers` in `config.yaml`.

## Configuration

`search_wikipedia` and `get_wikipedia_pages` (1–5 titles) work out of the box with zero API key via keyless free tries.

To unlock all eight tools and 1,000 free searches/month (no credit card), get a key at [wikivectors.com/account](https://wikivectors.com/account) and set `WIKIVECTORS_KEY` (or `WIKIVECTORS_API_KEY` as a fallback alias, or save `api_key` in the WikiVectors plugin settings in Hermes). Surrounding quotes and an optional leading `Bearer ` prefix are trimmed automatically.

## Tools

| Tool | Description | Keyless try |
| --- | --- | --- |
| `search_wikipedia` | Hybrid keyword + semantic search over English Wikipedia paragraphs with revision permalinks | Yes |
| `answer_from_wikipedia` | Short cited answer to a factual question (or `answered: false` rather than guessing) | API key |
| `check_wikipedia_claims` | Parallel batch fact-check of 1–10 typed claims (`yes_no`, `choice`, `number`, `text`) | API key |
| `get_wikipedia_pages` | Fetch 1–20 pages by title, Wikidata ID, or page ID (follows redirects; optional `full`, `as_of`) | Yes (1–5 titles) |
| `get_wikipedia_facts` | Structured infobox facts (`born`, `died`, `office`, `founders`, `population`, etc.) | API key |
| `get_wikipedia_tables` | Structured wikitables (captions, columns, rows) | API key |
| `identify_wikipedia_page` | Disambiguate a name/entity to the exact Wikipedia page (`sure: true` or candidate list) | API key |
| `wikipedia_changes` | Recent edits, moves, and deletes (last 30 days) with changed paragraphs and `diff_url` | API key |

The plugin also registers the bundled `wikivectors` skill (`skills/wikivectors/SKILL.md`).

## Disclosure

- **Network calls:** Sends the search queries, factual questions, entity names, and Wikipedia page titles issued by the agent over HTTPS to `https://wikivectors.com` (or your configured `base_url`).
- **Credentials:** Reads `api_key` via Hermes's plugin config (`ctx.get_config("api_key")`), then `WIKIVECTORS_KEY` (primary) and `WIKIVECTORS_API_KEY` (fallback alias) via `agent.secret_scope.get_secret`. Never reads `.env` files, keychains, or other tools' credentials. API keys are redacted from all error messages.
- **Filesystem & processes:** Read-only at runtime. Never spawns shell commands, never writes local files, never runs background daemons, and contains no self-updating code.

## Testing locally

```bash
python -m unittest discover -s tests -v
```

## Links

- Documentation: https://wikivectors.com/docs/mcp#hermes-plugin
- Get a free API key: https://wikivectors.com/account
- License: MIT (Wikipedia text returned by the API is licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/))
