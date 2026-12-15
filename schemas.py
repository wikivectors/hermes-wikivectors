"""Tool JSON schemas for the WikiVectors Hermes Agent plugin."""

from __future__ import annotations

SEARCH_WIKIPEDIA = {
    "name": "search_wikipedia",
    "description": (
        "Search current English Wikipedia by meaning and keywords (updated within the hour). "
        "Returns citable paragraphs with exact revision permalinks and CC BY-SA 4.0 attribution. "
        "Works without an API key for free tries."
    ),
    "parameters": {
        "type": "object",
        "additionalProperties": False,
        "required": ["query"],
        "properties": {
            "query": {
                "type": "string",
                "description": "Plain-English question or search terms.",
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 10,
                "description": "Number of paragraphs to return (1-10, default 5).",
            },
            "min_match": {
                "type": "number",
                "minimum": 0,
                "maximum": 1,
                "description": "Optional minimum relevance threshold (0-1).",
            },
            "max_age_days": {
                "type": "integer",
                "minimum": 1,
                "description": "Optional filter for pages edited within the last N days.",
            },
        },
    },
}

ANSWER_FROM_WIKIPEDIA = {
    "name": "answer_from_wikipedia",
    "description": (
        "Get a short cited answer to a factual question from current English Wikipedia, "
        "with exact revision permalinks. Returns answered: false rather than guessing."
    ),
    "parameters": {
        "type": "object",
        "additionalProperties": False,
        "required": ["question"],
        "properties": {
            "question": {
                "type": "string",
                "description": "Factual question in plain English.",
            },
            "options": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 2,
                "maxItems": 10,
                "description": "Optional multiple-choice options.",
            },
        },
    },
}

CHECK_WIKIPEDIA_CLAIMS = {
    "name": "check_wikipedia_claims",
    "description": (
        "Fact-check or answer 1 to 10 typed claims/questions in parallel against current English Wikipedia "
        "(yes_no, choice, number, or text), returning typed values and cited revision permalinks."
    ),
    "parameters": {
        "type": "object",
        "additionalProperties": False,
        "required": ["checks"],
        "properties": {
            "checks": {
                "type": "array",
                "minItems": 1,
                "maxItems": 10,
                "description": "1 to 10 claims or questions to verify in parallel.",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["question"],
                    "properties": {
                        "name": {"type": "string", "description": "Optional label echoed back."},
                        "question": {"type": "string", "description": "Claim or question to verify."},
                        "type": {
                            "type": "string",
                            "enum": ["yes_no", "choice", "number", "text"],
                            "description": "Expected answer type.",
                        },
                        "options": {
                            "type": "array",
                            "items": {"type": "string"},
                            "minItems": 2,
                            "maxItems": 10,
                            "description": "Choices when type is choice.",
                        },
                    },
                },
            },
            "type": {
                "type": "string",
                "enum": ["yes_no", "choice", "number", "text"],
                "description": "Optional default type for checks that omit one.",
            },
        },
    },
}

GET_WIKIPEDIA_PAGES = {
    "name": "get_wikipedia_pages",
    "description": (
        "Fetch 1 to 20 English Wikipedia pages by exact title, Wikidata ID, or page ID (redirects followed). "
        "Works without an API key for 1 to 5 titles."
    ),
    "parameters": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "titles": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "maxItems": 20,
                "description": 'Exact page titles or Wikipedia URLs, e.g. ["Ada Lovelace"].',
            },
            "wikidata_ids": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "maxItems": 20,
                "description": 'Wikidata Q-IDs, e.g. ["Q7259"].',
            },
            "page_ids": {
                "type": "array",
                "items": {"type": "integer"},
                "minItems": 1,
                "maxItems": 20,
                "description": "Wikipedia numeric page IDs.",
            },
            "full": {
                "type": "boolean",
                "description": "Return full article paragraphs instead of opening text (requires API key).",
            },
            "as_of": {
                "type": "string",
                "description": "Optional YYYY-MM-DD date for a historical revision (requires API key).",
            },
        },
    },
}

GET_WIKIPEDIA_FACTS = {
    "name": "get_wikipedia_facts",
    "description": (
        "Read structured infobox facts (born, died, population, office, founders, etc.) "
        "from an English Wikipedia page."
    ),
    "parameters": {
        "type": "object",
        "additionalProperties": False,
        "required": ["title"],
        "properties": {
            "title": {
                "type": "string",
                "description": 'Wikipedia page title, e.g. "Ada Lovelace".',
            },
            "as_of": {
                "type": "string",
                "description": "Optional YYYY-MM-DD date for a historical revision's infobox.",
            },
        },
    },
}

GET_WIKIPEDIA_TABLES = {
    "name": "get_wikipedia_tables",
    "description": "Extract structured wikitables (columns, rows, captions, notes) from an English Wikipedia page.",
    "parameters": {
        "type": "object",
        "additionalProperties": False,
        "required": ["title"],
        "properties": {
            "title": {
                "type": "string",
                "description": 'Wikipedia page title, e.g. "List of countries by population".',
            },
            "table": {
                "type": "integer",
                "minimum": 1,
                "description": "Optional 1-based table number (1 is the first table).",
            },
            "max_rows": {
                "type": "integer",
                "minimum": 1,
                "maximum": 500,
                "description": "Optional maximum rows per table returned in output (default 20).",
            },
        },
    },
}

IDENTIFY_WIKIPEDIA_PAGE = {
    "name": "identify_wikipedia_page",
    "description": (
        "Resolve an ambiguous name or entity to the exact English Wikipedia page. "
        "Trust match only when sure is true; otherwise inspect candidates."
    ),
    "parameters": {
        "type": "object",
        "additionalProperties": False,
        "required": ["name"],
        "properties": {
            "name": {
                "type": "string",
                "description": 'Entity or topic name, e.g. "Michael Jordan".',
            },
            "hint": {
                "type": "string",
                "description": 'Optional disambiguation context, e.g. "machine learning professor".',
            },
            "kind": {
                "type": "string",
                "description": 'Optional entity type hint, e.g. "person", "place", "company", "work".',
            },
        },
    },
}

WIKIPEDIA_CHANGES = {
    "name": "wikipedia_changes",
    "description": (
        "List recent English Wikipedia edits, moves, and deletes (last 30 days) "
        "with changed paragraphs and diff URLs."
    ),
    "parameters": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "pages": {
                "type": "array",
                "items": {"type": "string"},
                "maxItems": 50,
                "description": "Up to 50 Wikipedia page titles to watch.",
            },
            "prefix": {
                "type": "string",
                "description": 'Case-insensitive title prefix, e.g. "2026 in ".',
            },
            "pattern": {
                "type": "string",
                "description": 'Wildcard title pattern, e.g. "* in film".',
            },
            "since": {
                "type": "string",
                "description": "RFC 3339 timestamp or YYYY-MM-DD date (default: 24 hours ago).",
            },
            "after": {
                "type": "integer",
                "minimum": 0,
                "description": "Pagination cursor from a previous response's next_after.",
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 500,
                "description": "Maximum changes to return (1-500, default 100).",
            },
        },
    },
}
