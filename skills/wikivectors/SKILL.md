---
name: wikivectors
description: Search, cite, and verify facts on live English Wikipedia.
license: MIT
metadata:
  author: WikiVectors
  version: "0.1.0"
---

# WikiVectors: current English Wikipedia for Hermes Agent

WikiVectors indexes all of English Wikipedia as short, citable paragraphs and
follows live Wikipedia edits within the hour. Every result carries its article
title, section heading, canonical URL, exact `revision_id`, `permalink`
(`https://en.wikipedia.org/w/index.php?oldid=<revision_id>`), and CC BY-SA 4.0
attribution.

## When to use WikiVectors

- **Recent or changing facts**: current office holders, recent releases, sports
  results, deaths, or anything after your training cutoff.
- **Rare or exact facts**: dates, numbers, locations, memberships, or spellings
  where guessing would be wrong.
- **Fact-checking and citations**: verifying one or more claims with exact
  Wikipedia revision proof.
- **Structured Wikipedia data**: infobox fields (`get_wikipedia_facts`),
  wikitables (`get_wikipedia_tables`), name disambiguation
  (`identify_wikipedia_page`), full articles (`get_wikipedia_pages`), or recent
  edits (`wikipedia_changes`).

Do not use WikiVectors for private company data, live market prices, or
software documentation that Wikipedia does not cover.

## Native Hermes tools

| Tool | What it does | Keyless free try? |
| --- | --- | --- |
| `search_wikipedia` | Hybrid keyword + meaning search over Wikipedia paragraphs (`query`, `limit`, `min_match`, `max_age_days`). Start here. | Yes |
| `answer_from_wikipedia` | Short cited answer to a factual question (`question`, optional `options`). Returns `answered: false` rather than guessing. | Needs API key |
| `check_wikipedia_claims` | Batch fact-check 1–10 typed claims in parallel (`yes_no`, `choice`, `number`, `text`). | Needs API key |
| `get_wikipedia_pages` | Fetch 1–20 pages by `titles`, `wikidata_ids`, or `page_ids` (optional `full`, `as_of`). Follows redirects. | Yes (1–5 titles) |
| `get_wikipedia_facts` | Structured infobox facts (born, died, office, founders, population, etc.) for a page (optional `as_of`). | Needs API key |
| `get_wikipedia_tables` | Structured wikitables (columns, rows, captions, notes) for a page (optional `table`, `max_rows`). | Needs API key |
| `identify_wikipedia_page` | Resolve an ambiguous name (`name`, optional `hint`, `kind`). Only trust `match` when `sure` is `true`; otherwise inspect `candidates`. | Needs API key |
| `wikipedia_changes` | Recent edits, moves, and deletes (last 30 days) with changed paragraphs and `diff_url`, filtered by `pages`, `prefix`, or `pattern`. | Needs API key |

## Rules for every answer

1. **Ground every claim in returned text.** Quote or closely paraphrase only
   what the returned passages, infobox facts, or tables say. Never fill gaps
   from memory without explicitly saying so.
2. **Respect "no answer".** If `answer_from_wikipedia` returns `answered: false`
   or `search_wikipedia` returns empty `results`, retry once with clearer terms
   if helpful, and otherwise state clearly that Wikipedia did not cover it
   rather than guessing.
3. **Cite exact revisions and license.** Link every source using its exact
   revision permalink (`[Title](permalink)`) and note Wikipedia **CC BY-SA 4.0**
   attribution.
4. **Pick the right tool.** Prefer `search_wikipedia` when you can read
   paragraphs directly, `get_wikipedia_pages` / `get_wikipedia_facts` /
   `get_wikipedia_tables` when you already know the page title, and
   `answer_from_wikipedia` or `check_wikipedia_claims` when you need a crisp
   cited answer or batch claim verification.
