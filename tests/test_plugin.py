from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent

EXPECTED_TOOLS = [
    "search_wikipedia",
    "answer_from_wikipedia",
    "check_wikipedia_claims",
    "get_wikipedia_pages",
    "get_wikipedia_facts",
    "get_wikipedia_tables",
    "identify_wikipedia_page",
    "wikipedia_changes",
]


def _load_plugin_module():
    spec = importlib.util.spec_from_file_location(
        "hermes_wikivectors_test_pkg",
        str(ROOT / "__init__.py"),
        submodule_search_locations=[str(ROOT)],
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    mod.__path__ = [str(ROOT)]
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class FakeContext:
    def __init__(self, config: dict | None = None):
        self.plugin_config = dict(config or {})
        self.tools: dict[str, dict] = {}
        self.skills: list[dict] = []

    def get_config(self, key: str, default=None):
        return self.plugin_config.get(key, default)

    def register_tool(self, *, name, toolset, schema, handler, check_fn=None, requires_env=None, emoji=None, **_):
        self.tools[name] = {
            "name": name,
            "toolset": toolset,
            "schema": schema,
            "handler": handler,
            "check_fn": check_fn,
            "requires_env": requires_env,
            "emoji": emoji,
        }

    def register_skill(self, *, name, path, description):
        self.skills.append({"name": name, "path": Path(path), "description": description})


class TestHermesWikiVectorsPlugin(unittest.TestCase):
    def setUp(self):
        self.mod = _load_plugin_module()

    def test_register_exposes_all_8_tools_and_skill(self):
        ctx = FakeContext()
        self.mod.register(ctx)

        self.assertEqual(list(ctx.tools.keys()), EXPECTED_TOOLS)
        for name, entry in ctx.tools.items():
            self.assertEqual(entry["toolset"], "wikivectors")
            self.assertEqual(entry["schema"]["name"], name)
            self.assertEqual(entry["schema"]["parameters"]["type"], "object")
            self.assertIs(entry["schema"]["parameters"].get("additionalProperties"), False)

        self.assertEqual(len(ctx.skills), 1)
        skill = ctx.skills[0]
        self.assertEqual(skill["name"], "wikivectors")
        self.assertTrue(skill["path"].is_file())
        self.assertLessEqual(len(skill["description"]), 60)

    def test_keyless_fallback_and_keyed_missing_key_guidance(self):
        ctx = FakeContext()
        self.mod.register(ctx)

        seen: list[tuple[str, str, dict, dict | None]] = []

        def fake_request(method, url, headers, body=None, timeout=30):
            seen.append((method, url, headers, body))
            if body and body.get("params", {}).get("name") == "search_wikipedia":
                return 200, json.dumps({
                    "jsonrpc": "2.0",
                    "id": 1,
                    "result": {
                        "content": [{"type": "text", "text": "Ada Lovelace lead"}],
                        "structuredContent": {
                            "results": [
                                {
                                    "title": "Ada Lovelace",
                                    "section": "Lead",
                                    "text": "English mathematician.",
                                    "permalink": "https://en.wikipedia.org/w/index.php?oldid=123",
                                    "revision_id": 123,
                                }
                            ]
                        },
                    },
                }), {}
            return 200, json.dumps({
                "jsonrpc": "2.0",
                "id": 1,
                "result": {
                    "content": [{"type": "text", "text": "Ada Lovelace page"}],
                    "structuredContent": {
                        "pages": [{"title": "Ada Lovelace", "found": True, "revision_id": 123}]
                    },
                },
            }), {}

        with patch.object(self.mod.client, "_read_secret_env", return_value=""), \
             patch.object(self.mod.client, "_http_request", side_effect=fake_request):
            raw_search = ctx.tools["search_wikipedia"]["handler"]({"query": "Ada Lovelace", "limit": 2})
            parsed_search = json.loads(raw_search)
            self.assertEqual(parsed_search["results"][0]["title"], "Ada Lovelace")
            self.assertEqual(seen[0][1], "https://wikivectors.com/mcp")
            self.assertEqual(seen[0][2].get("X-WikiVectors-Keyless"), "1")

            raw_pages = ctx.tools["get_wikipedia_pages"]["handler"]({"titles": ["Ada Lovelace"]})
            parsed_pages = json.loads(raw_pages)
            self.assertEqual(parsed_pages["pages"][0]["title"], "Ada Lovelace")

            raw_ans = ctx.tools["answer_from_wikipedia"]["handler"]({"question": "When was Ada born?"})
            parsed_ans = json.loads(raw_ans)
            self.assertIn("error", parsed_ans)
            self.assertIn("wikivectors.com/account", parsed_ans["error"])
            self.assertIn("WIKIVECTORS_KEY", parsed_ans["error"])
            self.assertIn("WIKIVECTORS_API_KEY", parsed_ans["error"])

    def test_keyed_all_8_tools_and_secret_redaction(self):
        secret_key = "wv_sample_secret_key_for_unit_test"
        ctx = FakeContext({"api_key": f' "Bearer {secret_key}" '})
        self.mod.register(ctx)

        seen: list[tuple[str, str, dict, dict | None]] = []

        def fake_request(method, url, headers, body=None, timeout=30):
            seen.append((method, url, headers, body))
            if url.endswith("/v1/search"):
                return 200, json.dumps({"results": [{"title": "Ada Lovelace", "revision_id": 99}]}), {}
            if url.endswith("/v1/answer"):
                if "checks" in body:
                    self.assertEqual(body["checks"][0]["question"], "Born in 1815?")
                    self.assertNotIn("query", body["checks"][0])
                    return 200, json.dumps({"checks": [{"name": "born", "answered": True, "value": True}]}), {}
                return 200, json.dumps({"answered": True, "answer": "1815", "sources": []}), {}
            if url.endswith("/v1/pages"):
                return 200, json.dumps({"pages": [{"title": "Ada Lovelace", "found": True}]}), {}
            if "/facts" in url:
                return 200, json.dumps({"title": "Ada Lovelace", "status": "ok", "infobox": {"facts": [{"label": "Born", "value": "1815"}]}}), {}
            if "/tables" in url:
                self.assertNotIn("max_rows", url)
                self.assertIn("table=1", url)
                return 200, json.dumps({"title": "Solar System", "status": "ok", "tables": [{"caption": "Planets", "columns": ["Name"], "rows": [["Earth"], ["Mars"]]}]}), {}
            if url.endswith("/v1/identify"):
                return 200, json.dumps({"sure": True, "match": {"title": "Michael I. Jordan"}}), {}
            if "/v1/changes" in url:
                return 200, json.dumps({"changes": [{"change_id": 7, "title": "Ada Lovelace"}], "next_after": 7}), {}
            return 404, json.dumps({"message": "not found"}), {}

        with patch.object(self.mod.client, "_http_request", side_effect=fake_request):
            self.assertEqual(json.loads(ctx.tools["search_wikipedia"]["handler"]({"query": "Ada"}))["results"][0]["title"], "Ada Lovelace")
            self.assertEqual(json.loads(ctx.tools["answer_from_wikipedia"]["handler"]({"question": "When?"}))["answer"], "1815")
            self.assertTrue(json.loads(ctx.tools["check_wikipedia_claims"]["handler"]({"checks": [{"name": "born", "question": "Born in 1815?", "type": "yes_no"}]}))["checks"][0]["value"])
            self.assertEqual(json.loads(ctx.tools["get_wikipedia_pages"]["handler"]({"titles": ["Ada Lovelace"]}))["pages"][0]["title"], "Ada Lovelace")
            self.assertEqual(json.loads(ctx.tools["get_wikipedia_facts"]["handler"]({"title": "Ada Lovelace"}))["infobox"]["facts"][0]["value"], "1815")
            tables_res = json.loads(ctx.tools["get_wikipedia_tables"]["handler"]({"title": "Solar System", "table": 1, "max_rows": 1}))
            self.assertEqual(len(tables_res["tables"][0]["rows"]), 1)
            self.assertEqual(json.loads(ctx.tools["identify_wikipedia_page"]["handler"]({"name": "Michael Jordan", "hint": "ML"}))["match"]["title"], "Michael I. Jordan")
            self.assertEqual(json.loads(ctx.tools["wikipedia_changes"]["handler"]({"pages": ["Ada Lovelace"], "limit": 5}))["next_after"], 7)

        self.assertEqual(len(seen), 8)
        for _m, _u, hdrs, _b in seen:
            self.assertEqual(hdrs.get("Authorization"), f"Bearer {secret_key}")

        # Error path must redact API key if echoed back.
        def leaky_request(method, url, headers, body=None, timeout=30):
            return 401, json.dumps({"message": f"bad key {secret_key}"}), {}

        with patch.object(self.mod.client, "_http_request", side_effect=leaky_request):
            err_res = json.loads(ctx.tools["search_wikipedia"]["handler"]({"query": "Ada"}))
            self.assertIn("error", err_res)
            self.assertNotIn(secret_key, err_res["error"])
            self.assertIn("401", err_res["error"])

    def test_clean_api_key_trims_quotes_and_bearer(self):
        clean = self.mod.client.clean_api_key
        cases = [
            (None, ""),
            (123, ""),
            ("", ""),
            ("   ", ""),
            ('""', ""),
            ("''", ""),
            ('"  "', ""),
            ("'Bearer '", ""),
            ("wv_test_123456", "wv_test_123456"),
            ('  "wv_test_123456"  ', "wv_test_123456"),
            ("'wv_test_123456'", "wv_test_123456"),
            ('"Bearer wv_test_123456"', "wv_test_123456"),
            ("'bearer   wv_test_123456'", "wv_test_123456"),
            ('BEARER "wv_test_123456"', "wv_test_123456"),
            ("  Bearer 'wv_test_123456'  ", "wv_test_123456"),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(clean(raw), expected)

    def test_resolve_settings_key_precedence_and_fallback(self):
        resolve = self.mod.client.resolve_settings

        def make_env(mapping):
            return lambda name: self.mod.client.clean_api_key(mapping.get(name, ""))

        def make_getter(api_key=""):
            return lambda key: api_key if key == "api_key" else None

        # Primary env var alone.
        with patch.object(self.mod.client, "_read_secret_env", side_effect=make_env({"WIKIVECTORS_KEY": "  Bearer 'wv_primary_1'  "})):
            self.assertEqual(resolve(make_getter(""))["api_key"], "wv_primary_1")

        # Fallback alias alone when primary is unset or blank/quote-only.
        with patch.object(self.mod.client, "_read_secret_env", side_effect=make_env({"WIKIVECTORS_KEY": '""', "WIKIVECTORS_API_KEY": '"bearer wv_fallback_2"'})):
            self.assertEqual(resolve(make_getter(""))["api_key"], "wv_fallback_2")

        # Primary env var beats fallback alias.
        with patch.object(self.mod.client, "_read_secret_env", side_effect=make_env({"WIKIVECTORS_KEY": "wv_primary_3", "WIKIVECTORS_API_KEY": "wv_fallback_3"})):
            self.assertEqual(resolve(make_getter(""))["api_key"], "wv_primary_3")

        # Explicit plugin setting beats both env vars.
        with patch.object(self.mod.client, "_read_secret_env", side_effect=make_env({"WIKIVECTORS_KEY": "wv_primary_4", "WIKIVECTORS_API_KEY": "wv_fallback_4"})):
            self.assertEqual(resolve(make_getter("Bearer wv_setting_4"))["api_key"], "wv_setting_4")

        # Missing/blank/quote-only everywhere resolves to empty string.
        with patch.object(self.mod.client, "_read_secret_env", side_effect=make_env({"WIKIVECTORS_KEY": "   ", "WIKIVECTORS_API_KEY": "''"})):
            self.assertEqual(resolve(make_getter(' "Bearer " '))["api_key"], "")


if __name__ == "__main__":
    unittest.main()
