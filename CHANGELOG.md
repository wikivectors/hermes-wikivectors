# Changelog

## 0.1.1 - 2026-12-22

- Accept `WIKIVECTORS_KEY` as the primary environment variable with `WIKIVECTORS_API_KEY` as a fallback alias (precedence: plugin `api_key` > `WIKIVECTORS_KEY` > `WIKIVECTORS_API_KEY`).
- Normalize keys by trimming surrounding quotes and an optional case-insensitive leading `Bearer ` prefix (including quoted `Bearer` tokens and empty/quote-only values).
- Updated `plugin.yaml`, missing-key guidance, README, and unit tests.

## 0.1.0 - 2026-12-15

- Initial release of the official zero-dependency Hermes Agent plugin for WikiVectors (`hermes-wikivectors`).
- Registers eight native Hermes tools (`search_wikipedia`, `answer_from_wikipedia`, `check_wikipedia_claims`, `get_wikipedia_pages`, `get_wikipedia_facts`, `get_wikipedia_tables`, `identify_wikipedia_page`, `wikipedia_changes`) and the bundled `wikivectors` skill via `ctx.register_tool` and `ctx.register_skill`.
- Supports keyless free tries on `search_wikipedia` and `get_wikipedia_pages` out of the box, and full access across all eight tools via Hermes `config_schema` `api_key` or `WIKIVECTORS_API_KEY` through `agent.secret_scope.get_secret`.
