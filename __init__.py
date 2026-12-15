"""hermes-wikivectors: Current English Wikipedia tools for Hermes Agent.

Zero third-party dependencies. Uses only Hermes's public plugin API
(``ctx.register_tool``, ``ctx.get_config``, ``ctx.register_skill``) and
``agent.secret_scope.get_secret`` for active-agent secret resolution.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import client, schemas, tools

TOOLSET = "wikivectors"
SKILL_NAME = "wikivectors"
# Hermes <available_skills> enforces a 60-character limit on skill descriptions.
SKILL_DESCRIPTION = "Search, cite, and verify facts on live English Wikipedia."

_TOOL_SPECS = (
    (schemas.SEARCH_WIKIPEDIA, tools.search_wikipedia, "🔍"),
    (schemas.ANSWER_FROM_WIKIPEDIA, tools.answer_from_wikipedia, "💬"),
    (schemas.CHECK_WIKIPEDIA_CLAIMS, tools.check_wikipedia_claims, "✅"),
    (schemas.GET_WIKIPEDIA_PAGES, tools.get_wikipedia_pages, "📄"),
    (schemas.GET_WIKIPEDIA_FACTS, tools.get_wikipedia_facts, "📋"),
    (schemas.GET_WIKIPEDIA_TABLES, tools.get_wikipedia_tables, "📊"),
    (schemas.IDENTIFY_WIKIPEDIA_PAGE, tools.identify_wikipedia_page, "🧭"),
    (schemas.WIKIPEDIA_CHANGES, tools.wikipedia_changes, "🕒"),
)


def register(ctx: Any) -> None:
    def setting(key: str) -> Any:
        return ctx.get_config(key, default=client.DEFAULTS.get(key))

    def bind(handler):
        def run(args: dict[str, Any], **_kwargs: Any) -> str:
            return handler(args or {}, setting)

        return run

    for schema, handler, emoji in _TOOL_SPECS:
        ctx.register_tool(
            name=schema["name"],
            toolset=TOOLSET,
            schema=schema,
            handler=bind(handler),
            emoji=emoji,
        )

    skill_path = Path(__file__).resolve().parent / "skills" / SKILL_NAME / "SKILL.md"
    ctx.register_skill(
        name=SKILL_NAME,
        path=skill_path,
        description=SKILL_DESCRIPTION,
    )


__all__ = ["register", "client", "schemas", "tools", "TOOLSET", "SKILL_NAME", "SKILL_DESCRIPTION"]
