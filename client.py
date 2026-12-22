"""Zero-dependency HTTP client for the WikiVectors Hermes Agent plugin."""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

PRIMARY_API_KEY_ENV = "WIKIVECTORS_KEY"
API_KEY_ENV = "WIKIVECTORS_API_KEY"
API_KEY_ENVS = (PRIMARY_API_KEY_ENV, API_KEY_ENV)
USER_AGENT = "hermes-wikivectors/0.1.1"
DEFAULTS: dict[str, Any] = {
    "api_key": "",
    "base_url": "https://wikivectors.com",
    "default_limit": 5,
    "timeout_seconds": 30,
}

_RETRYABLE_STATUSES = {429, 502, 503}
_KEY_RE = re.compile(r"wv_(?:live|test)_[A-Za-z0-9_-]{6,}")


def clean_api_key(raw: Any) -> str:
    if not isinstance(raw, str):
        return ""
    val = raw.strip()
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        val = val[1:-1].strip()
    if val.lower().startswith("bearer "):
        val = val[7:].strip()
    elif val.lower() == "bearer":
        return ""
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        val = val[1:-1].strip()
    return val


def _read_secret_env(name: str) -> str:
    """Read an env secret through Hermes's active-agent secret scope (Catalog Rule 11)."""
    try:
        from agent.secret_scope import get_secret  # type: ignore[import-not-found]

        val = get_secret(name)
        if val:
            return clean_api_key(val)
    except Exception:
        pass
    return ""


def resolve_settings(get_setting: Callable[[str], Any]) -> dict[str, Any]:
    api_key = (
        clean_api_key(get_setting("api_key"))
        or _read_secret_env(PRIMARY_API_KEY_ENV)
        or _read_secret_env(API_KEY_ENV)
    )
    raw_base = get_setting("base_url")
    base_url = (raw_base.strip() if isinstance(raw_base, str) and raw_base.strip() else DEFAULTS["base_url"]).rstrip("/")

    try:
        default_limit = int(get_setting("default_limit"))
    except (TypeError, ValueError):
        default_limit = DEFAULTS["default_limit"]
    if not 1 <= default_limit <= 10:
        default_limit = DEFAULTS["default_limit"]

    try:
        timeout_seconds = int(get_setting("timeout_seconds"))
    except (TypeError, ValueError):
        timeout_seconds = DEFAULTS["timeout_seconds"]
    if not 1 <= timeout_seconds <= 120:
        timeout_seconds = DEFAULTS["timeout_seconds"]

    return {
        "api_key": api_key,
        "base_url": base_url,
        "default_limit": default_limit,
        "timeout_seconds": timeout_seconds,
    }


def redact_secrets(text: Any, api_key: str = "") -> str:
    out = str(text or "")
    if api_key and len(api_key) >= 6:
        out = out.replace(api_key, "[redacted]")
    return _KEY_RE.sub("[redacted]", out)


def missing_key_message(tool_name: str) -> str:
    return (
        f"{tool_name} requires a WikiVectors API key. "
        "Get a free key (1,000 searches/month, no credit card) at https://wikivectors.com/account, "
        "then set WIKIVECTORS_KEY (or WIKIVECTORS_API_KEY) or configure api_key in the WikiVectors plugin settings."
    )


def _http_request(
    method: str,
    url: str,
    headers: dict[str, str],
    body: dict[str, Any] | None = None,
    timeout: int = 30,
) -> tuple[int, str, dict[str, str]]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = int(resp.status)
            raw = resp.read().decode("utf-8", errors="replace")
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            return status, raw, resp_headers
    except urllib.error.HTTPError as exc:
        raw = ""
        try:
            raw = exc.read().decode("utf-8", errors="replace")
        except Exception:
            raw = str(exc.reason or "")
        resp_headers = {k.lower(): v for k, v in (exc.headers.items() if exc.headers else [])}
        return int(exc.code), raw, resp_headers


def _retry_after_seconds(headers: dict[str, str]) -> float:
    raw = headers.get("retry-after", "")
    if not raw:
        return 0.0
    try:
        val = float(raw)
        if 0.0 <= val <= 10.0:
            return val
    except ValueError:
        pass
    return 0.0


class WikiVectorsError(RuntimeError):
    """Sanitized error from a WikiVectors API or network call."""


class WikiVectorsClient:
    def __init__(self, settings: dict[str, Any]):
        self.settings = settings

    @property
    def has_api_key(self) -> bool:
        return bool(self.settings.get("api_key"))

    def _send_json(
        self,
        method: str,
        url: str,
        headers: dict[str, str],
        body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        api_key = self.settings.get("api_key", "")
        timeout = int(self.settings.get("timeout_seconds", 30))
        max_retries = 2

        for attempt in range(max_retries + 1):
            try:
                status, raw, resp_headers = _http_request(method, url, headers, body=body, timeout=timeout)
            except Exception as exc:
                reason = redact_secrets(exc, api_key)
                raise WikiVectorsError(
                    f"Could not reach WikiVectors ({reason}). Check internet connectivity or https://wikivectors.com/health"
                ) from None

            if status in _RETRYABLE_STATUSES and attempt < max_retries:
                delay = _retry_after_seconds(resp_headers) or (0.4 * (attempt + 1))
                if delay <= 10.0:
                    time.sleep(delay)
                    continue

            parsed: Any = None
            if raw:
                try:
                    parsed = json.loads(raw)
                except json.JSONDecodeError:
                    parsed = None

            if status < 200 or status >= 300:
                detail = ""
                if isinstance(parsed, dict):
                    err_obj = parsed.get("error")
                    if isinstance(parsed.get("message"), str):
                        detail = parsed["message"]
                    elif isinstance(err_obj, dict) and isinstance(err_obj.get("message"), str):
                        detail = err_obj["message"]
                    elif isinstance(err_obj, str):
                        detail = err_obj
                if not detail:
                    detail = raw[:300] or f"HTTP {status}"
                raise WikiVectorsError(f"WikiVectors API error (HTTP {status}): {redact_secrets(detail, api_key)}")

            if not isinstance(parsed, dict):
                raise WikiVectorsError("WikiVectors API returned non-JSON response.")
            return parsed

        raise WikiVectorsError("WikiVectors request failed after retries.")

    def rest(
        self,
        method: str,
        path: str,
        *,
        body: dict[str, Any] | None = None,
        query: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if not self.has_api_key:
            raise WikiVectorsError(missing_key_message(path))
        url = f"{self.settings['base_url']}{path}"
        if query:
            pairs: list[tuple[str, str]] = []
            for k, v in query.items():
                if v is None or v == "":
                    continue
                if isinstance(v, list):
                    for item in v:
                        if item is not None and item != "":
                            pairs.append((k, str(item)))
                else:
                    pairs.append((k, str(v)))
            if pairs:
                url = f"{url}?{urllib.parse.urlencode(pairs)}"

        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {self.settings['api_key']}",
            "User-Agent": USER_AGENT,
        }
        if body is not None:
            headers["Content-Type"] = "application/json"
        return self._send_json(method, url, headers, body=body)

    def mcp_keyless(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.settings['base_url']}/mcp"
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        }
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
            "X-WikiVectors-Keyless": "1",
        }
        data = self._send_json("POST", url, headers, body=payload)
        if "error" in data and data["error"]:
            err = data["error"]
            msg = err.get("message") if isinstance(err, dict) else str(err)
            raise WikiVectorsError(f"WikiVectors MCP error: {redact_secrets(msg, self.settings.get('api_key', ''))}")
        result = data.get("result") or {}
        if result.get("isError"):
            chunks = [
                item.get("text", "")
                for item in (result.get("content") or [])
                if isinstance(item, dict) and item.get("type") == "text"
            ]
            msg = "\n".join(c for c in chunks if c) or "WikiVectors tool error"
            raise WikiVectorsError(redact_secrets(msg, self.settings.get("api_key", "")))
        structured = result.get("structuredContent")
        if isinstance(structured, dict):
            return structured
        return {"content": result.get("content") or []}
