"""Tool execution handlers for the WikiVectors Hermes Agent plugin."""

from __future__ import annotations

import json
import urllib.parse
from typing import Any, Callable

from .client import WikiVectorsClient, WikiVectorsError, missing_key_message, resolve_settings

LICENSE_NOTE = "Wikipedia text via WikiVectors, CC BY-SA 4.0: cite the exact revision permalink."


def _json_ok(payload: dict[str, Any]) -> str:
    out = dict(payload)
    out.setdefault("license_note", LICENSE_NOTE)
    return json.dumps(out, ensure_ascii=False)


def _json_err(message: str) -> str:
    return json.dumps({"error": message}, ensure_ascii=False)


def _require_str(args: dict[str, Any], key: str) -> str:
    val = args.get(key)
    if not isinstance(val, str) or not val.strip():
        raise WikiVectorsError(f"Missing required string parameter: {key}")
    return val.strip()


def _client(get_setting: Callable[[str], Any]) -> tuple[WikiVectorsClient, dict[str, Any]]:
    settings = resolve_settings(get_setting)
    return WikiVectorsClient(settings), settings


def search_wikipedia(args: dict[str, Any], get_setting: Callable[[str], Any]) -> str:
    try:
        client, settings = _client(get_setting)
        query = _require_str(args, "query")
        limit = args.get("limit", settings["default_limit"])
        body: dict[str, Any] = {"query": query, "limit": limit}
        if args.get("min_match") is not None:
            body["min_match"] = args["min_match"]
        if args.get("max_age_days") is not None:
            body["max_age_days"] = args["max_age_days"]
        if not client.has_api_key:
            return _json_ok(client.mcp_keyless("search_wikipedia", body))
        return _json_ok(client.rest("POST", "/v1/search", body=body))
    except WikiVectorsError as exc:
        return _json_err(str(exc))


def answer_from_wikipedia(args: dict[str, Any], get_setting: Callable[[str], Any]) -> str:
    try:
        client, _ = _client(get_setting)
        if not client.has_api_key:
            return _json_err(missing_key_message("answer_from_wikipedia"))
        question = _require_str(args, "question")
        body: dict[str, Any] = {"query": question}
        if isinstance(args.get("options"), list) and args["options"]:
            body["options"] = args["options"]
        return _json_ok(client.rest("POST", "/v1/answer", body=body))
    except WikiVectorsError as exc:
        return _json_err(str(exc))


def check_wikipedia_claims(args: dict[str, Any], get_setting: Callable[[str], Any]) -> str:
    try:
        client, _ = _client(get_setting)
        if not client.has_api_key:
            return _json_err(missing_key_message("check_wikipedia_claims"))
        raw_checks = args.get("checks")
        if not isinstance(raw_checks, list) or not (1 <= len(raw_checks) <= 10):
            return _json_err("check_wikipedia_claims requires checks list with 1 to 10 items.")
        default_type = args.get("type")
        checks = []
        for c in raw_checks:
            if not isinstance(c, dict) or not isinstance(c.get("question"), str) or not c["question"].strip():
                return _json_err("Each item in checks must include a non-empty question string.")
            item: dict[str, Any] = {"question": c["question"].strip()}
            if c.get("name"):
                item["name"] = c["name"]
            if c.get("type") or default_type:
                item["type"] = c.get("type") or default_type
            if isinstance(c.get("options"), list) and c["options"]:
                item["options"] = c["options"]
            checks.append(item)
        return _json_ok(client.rest("POST", "/v1/answer", body={"checks": checks}))
    except WikiVectorsError as exc:
        return _json_err(str(exc))


def get_wikipedia_pages(args: dict[str, Any], get_setting: Callable[[str], Any]) -> str:
    try:
        client, _ = _client(get_setting)
        has_titles = isinstance(args.get("titles"), list) and len(args["titles"]) > 0
        has_wikidata = isinstance(args.get("wikidata_ids"), list) and len(args["wikidata_ids"]) > 0
        has_page_ids = isinstance(args.get("page_ids"), list) and len(args["page_ids"]) > 0
        if not (has_titles or has_wikidata or has_page_ids):
            return _json_err("get_wikipedia_pages requires titles, wikidata_ids, or page_ids.")
        body: dict[str, Any] = {}
        if has_titles:
            body["titles"] = args["titles"]
        if has_wikidata:
            body["wikidata_ids"] = args["wikidata_ids"]
        if has_page_ids:
            body["page_ids"] = args["page_ids"]
        if not client.has_api_key:
            if args.get("full") or args.get("as_of"):
                return _json_err(missing_key_message("get_wikipedia_pages (full/as_of)"))
            return _json_ok(client.mcp_keyless("get_pages", body))
        if args.get("full") is not None:
            body["full"] = bool(args["full"])
        if args.get("as_of"):
            body["as_of"] = args["as_of"]
        return _json_ok(client.rest("POST", "/v1/pages", body=body))
    except WikiVectorsError as exc:
        return _json_err(str(exc))


def get_wikipedia_facts(args: dict[str, Any], get_setting: Callable[[str], Any]) -> str:
    try:
        client, _ = _client(get_setting)
        if not client.has_api_key:
            return _json_err(missing_key_message("get_wikipedia_facts"))
        title = _require_str(args, "title")
        encoded = urllib.parse.quote(title.replace(" ", "_"), safe="")
        query = {"as_of": args["as_of"]} if args.get("as_of") else None
        return _json_ok(client.rest("GET", f"/v1/pages/{encoded}/facts", query=query))
    except WikiVectorsError as exc:
        return _json_err(str(exc))


def get_wikipedia_tables(args: dict[str, Any], get_setting: Callable[[str], Any]) -> str:
    try:
        client, _ = _client(get_setting)
        if not client.has_api_key:
            return _json_err(missing_key_message("get_wikipedia_tables"))
        title = _require_str(args, "title")
        encoded = urllib.parse.quote(title.replace(" ", "_"), safe="")
        query: dict[str, Any] = {}
        if args.get("table") is not None:
            query["table"] = args["table"]
        data = client.rest("GET", f"/v1/pages/{encoded}/tables", query=query)
        max_rows = args.get("max_rows", 20)
        if isinstance(max_rows, int) and max_rows >= 1 and isinstance(data.get("tables"), list):
            trimmed_tables = []
            for tbl in data["tables"]:
                if isinstance(tbl, dict) and isinstance(tbl.get("rows"), list):
                    t_copy = dict(tbl)
                    t_copy["rows"] = tbl["rows"][:max_rows]
                    trimmed_tables.append(t_copy)
                else:
                    trimmed_tables.append(tbl)
            data = dict(data)
            data["tables"] = trimmed_tables
        return _json_ok(data)
    except WikiVectorsError as exc:
        return _json_err(str(exc))


def identify_wikipedia_page(args: dict[str, Any], get_setting: Callable[[str], Any]) -> str:
    try:
        client, _ = _client(get_setting)
        if not client.has_api_key:
            return _json_err(missing_key_message("identify_wikipedia_page"))
        name = _require_str(args, "name")
        body: dict[str, Any] = {"name": name}
        if args.get("hint"):
            body["hint"] = args["hint"]
        if args.get("kind"):
            body["kind"] = args["kind"]
        return _json_ok(client.rest("POST", "/v1/identify", body=body))
    except WikiVectorsError as exc:
        return _json_err(str(exc))


def wikipedia_changes(args: dict[str, Any], get_setting: Callable[[str], Any]) -> str:
    try:
        client, _ = _client(get_setting)
        if not client.has_api_key:
            return _json_err(missing_key_message("wikipedia_changes"))
        query: dict[str, Any] = {}
        if isinstance(args.get("pages"), list) and args["pages"]:
            query["pages"] = "|".join(str(p) for p in args["pages"])
        if args.get("prefix"):
            query["prefix"] = args["prefix"]
        if args.get("pattern"):
            query["pattern"] = args["pattern"]
        if args.get("since"):
            query["since"] = args["since"]
        if args.get("after") is not None:
            query["after"] = args["after"]
        if args.get("limit") is not None:
            query["limit"] = args["limit"]
        return _json_ok(client.rest("GET", "/v1/changes", query=query))
    except WikiVectorsError as exc:
        return _json_err(str(exc))
