import json
import os
import sys
import time
from typing import Any

import requests
from dotenv import load_dotenv


load_dotenv()

DASHSCOPE_MCP_ENDPOINT = "https://dashscope.aliyuncs.com/api/v1/mcps/WebSearch/mcp"


def _clean_text(value: str) -> str:
    return value.replace("\ufffd", "")


def _result(title: str, url: str, snippet: str, provider: str) -> dict[str, Any]:
    return {
        "title": _clean_text(title),
        "url": _clean_text(url),
        "snippet": _clean_text(snippet),
        "provider": provider,
        "doc_type": "web",
        "source_priority": "P4",
    }


def _search_api_key() -> str | None:
    """Read search API key and ignore placeholder values from .env templates."""
    for name in ("DASHSCOPE_API_KEY", "MONI_API_KEY", "SEARCH_API_KEY"):
        value = os.getenv(name)
        if value and not value.startswith("your_"):
            return value
    return None


def _dashscope_rpc(
    method: str,
    params: dict[str, Any] | None = None,
    session_id: str | None = None,
) -> tuple[dict[str, Any], str | None]:
    api_key = _search_api_key()
    if not api_key:
        raise RuntimeError(
            "Missing DASHSCOPE_API_KEY/MONI_API_KEY/SEARCH_API_KEY for WebSearch."
        )

    endpoint = os.getenv("SEARCH_ENDPOINT") or DASHSCOPE_MCP_ENDPOINT
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if session_id:
        headers["Mcp-Session-Id"] = session_id

    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": method,
        "params": params or {},
    }
    last_error: requests.RequestException | None = None
    for attempt in range(3):
        try:
            response = requests.post(
                endpoint,
                headers=headers,
                json=payload,
                timeout=30,
            )
            response.raise_for_status()
            break
        except requests.RequestException as exc:
            last_error = exc
            if attempt == 2:
                raise
            time.sleep(1.5 * (attempt + 1))
    if last_error is not None and "response" not in locals():
        raise last_error

    new_session_id = response.headers.get("Mcp-Session-Id") or session_id
    text = response.text.strip()
    if text.startswith("event:") or "\ndata:" in text:
        for line in text.splitlines():
            if line.startswith("data:"):
                text = line.removeprefix("data:").strip()
                break

    data = json.loads(text) if text else {}
    if "error" in data:
        raise RuntimeError(f"DashScope MCP error: {data['error']}")
    return data, new_session_id


def _dashscope_initialize() -> str | None:
    params = {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {"name": "cubesat-rag", "version": "0.1.0"},
    }
    _, session_id = _dashscope_rpc("initialize", params=params)
    return session_id


def dashscope_list_tools() -> dict[str, Any]:
    session_id = _dashscope_initialize()
    data, _ = _dashscope_rpc("tools/list", session_id=session_id)
    return data


def _normalize_dashscope_results(raw: Any) -> list[dict[str, Any]]:
    if isinstance(raw, dict):
        candidates = (
            raw.get("results")
            or raw.get("items")
            or raw.get("web_search_results")
            or raw.get("pages")
            or raw.get("data")
            or []
        )
    elif isinstance(raw, list):
        candidates = raw
    else:
        candidates = []

    results = []
    for item in candidates:
        if not isinstance(item, dict):
            continue
        results.append(
            _result(
                title=item.get("title") or item.get("name") or "",
                url=item.get("url") or item.get("link") or "",
                snippet=item.get("snippet")
                or item.get("summary")
                or item.get("content")
                or "",
                provider="dashscope_websearch",
            )
        )
    return results


def search_dashscope_websearch(query: str, max_results: int) -> list[dict[str, Any]]:
    session_id = _dashscope_initialize()
    tools_payload, session_id = _dashscope_rpc("tools/list", session_id=session_id)
    tools = tools_payload.get("result", {}).get("tools", [])
    if not tools:
        raise RuntimeError("DashScope WebSearch MCP did not return any tools.")

    tool_name = tools[0].get("name")
    for tool in tools:
        name = tool.get("name", "")
        if "search" in name.lower() or "web" in name.lower():
            tool_name = name
            break
    if not tool_name:
        raise RuntimeError("DashScope WebSearch MCP returned an unnamed tool.")

    params = {
        "name": tool_name,
        "arguments": {"query": query, "count": max_results},
    }
    data, _ = _dashscope_rpc("tools/call", params=params, session_id=session_id)
    result = data.get("result", {})
    content = result.get("content", result)

    if isinstance(content, list) and content:
        first = content[0]
        if isinstance(first, dict) and first.get("type") == "text":
            try:
                content = json.loads(first.get("text", ""))
            except json.JSONDecodeError:
                content = [{"title": query, "url": "", "snippet": first.get("text", "")}]

    return _normalize_dashscope_results(content)[:max_results]


def dashscope_debug_call(query: str, max_results: int = 3) -> dict[str, Any]:
    """Debug the Bailian MCP response shape without printing any secret."""
    session_id = _dashscope_initialize()
    tools_payload, session_id = _dashscope_rpc("tools/list", session_id=session_id)
    tools = tools_payload.get("result", {}).get("tools", [])
    tool_name = tools[0].get("name") if tools else ""

    call_payload: dict[str, Any] = {}
    if tool_name:
        params = {
            "name": tool_name,
            "arguments": {"query": query, "count": max_results},
        }
        call_payload, _ = _dashscope_rpc("tools/call", params=params, session_id=session_id)

    return {
        "tool_names": [tool.get("name") for tool in tools],
        "first_tool": tools[0] if tools else {},
        "call_payload": call_payload,
    }


def search_tavily(query: str, max_results: int) -> list[dict[str, Any]]:
    api_key = os.getenv("SEARCH_API_KEY")
    if not api_key:
        raise RuntimeError("Missing SEARCH_API_KEY.")

    response = requests.post(
        "https://api.tavily.com/search",
        json={
            "api_key": api_key,
            "query": query,
            "search_depth": "basic",
            "max_results": max_results,
            "include_answer": False,
        },
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    return [
        _result(
            title=item.get("title", ""),
            url=item.get("url", ""),
            snippet=item.get("content", ""),
            provider="tavily",
        )
        for item in payload.get("results", [])
    ]


def search_serpapi(query: str, max_results: int) -> list[dict[str, Any]]:
    api_key = os.getenv("SEARCH_API_KEY")
    if not api_key:
        raise RuntimeError("Missing SEARCH_API_KEY.")

    response = requests.get(
        "https://serpapi.com/search.json",
        params={
            "engine": "google",
            "q": query,
            "api_key": api_key,
            "num": max_results,
        },
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    return [
        _result(
            title=item.get("title", ""),
            url=item.get("link", ""),
            snippet=item.get("snippet", ""),
            provider="serpapi",
        )
        for item in payload.get("organic_results", [])[:max_results]
    ]


def search_bing(query: str, max_results: int) -> list[dict[str, Any]]:
    api_key = os.getenv("SEARCH_API_KEY")
    endpoint = os.getenv("SEARCH_ENDPOINT") or "https://api.bing.microsoft.com/v7.0/search"
    if not api_key:
        raise RuntimeError("Missing SEARCH_API_KEY.")

    response = requests.get(
        endpoint,
        headers={"Ocp-Apim-Subscription-Key": api_key},
        params={"q": query, "count": max_results},
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    return [
        _result(
            title=item.get("name", ""),
            url=item.get("url", ""),
            snippet=item.get("snippet", ""),
            provider="bing",
        )
        for item in payload.get("webPages", {}).get("value", [])[:max_results]
    ]


def web_search(query: str, max_results: int = 5) -> dict[str, Any]:
    provider = (os.getenv("SEARCH_PROVIDER") or "disabled").lower()
    if provider in {"", "disabled", "none"}:
        return {
            "enabled": False,
            "provider": provider,
            "results": [],
            "note": "SEARCH_PROVIDER is disabled; web search skipped.",
        }

    if provider in {"dashscope", "dashscope_websearch", "aliyun_websearch"}:
        results = search_dashscope_websearch(query, max_results)
    elif provider == "tavily":
        results = search_tavily(query, max_results)
    elif provider == "serpapi":
        results = search_serpapi(query, max_results)
    elif provider == "bing":
        results = search_bing(query, max_results)
    else:
        raise RuntimeError(f"Unsupported SEARCH_PROVIDER: {provider}")

    return {
        "enabled": True,
        "provider": provider,
        "results": results,
        "note": "Web results should be checked by the review agent before use.",
    }


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        print('Usage: python rag/web_search.py "search query"')
        return 1
    if sys.argv[1] == "--dashscope-debug":
        query = " ".join(sys.argv[2:]) or "CubeSat lunar mission design"
        payload = dashscope_debug_call(query)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    payload = web_search(" ".join(sys.argv[1:]))
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
