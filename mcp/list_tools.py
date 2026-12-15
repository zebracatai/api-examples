"""Connects to the Zebracat MCP server with your API key and lists its tools, marking the ones that can spend or post.

    export ZEBRACAT_API_KEY=sk-...
    python list_tools.py

It sends initialize and tools/list only, so it is free and creates nothing. Use it to check a key and see what an
agent connected to Zebracat can do. Standard library only.
"""

import json
import os
import sys
import urllib.error
import urllib.request

MCP_URL = os.environ.get("ZEBRACAT_MCP_URL", "https://mcp.zebracat.ai/mcp")


def rpc(message, session=None):
    """POST one JSON-RPC message; returns (answer or None, session id). The server may answer JSON or an SSE stream."""
    headers = {
        "X-API-KEY": os.environ["ZEBRACAT_API_KEY"],
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if session:
        headers["Mcp-Session-Id"] = session
    request = urllib.request.Request(MCP_URL, json.dumps(message).encode(), headers, method="POST")
    with urllib.request.urlopen(request, timeout=30) as answer:
        session = answer.headers.get("Mcp-Session-Id") or session
        raw = answer.read().decode()
        if not raw.strip():
            return None, session
        if answer.headers.get("Content-Type", "").startswith("text/event-stream"):
            data = [line[len("data:") :].strip() for line in raw.splitlines() if line.startswith("data:")]
            raw = data[-1]
        return json.loads(raw), session


def main():
    if not os.environ.get("ZEBRACAT_API_KEY"):
        print("Set ZEBRACAT_API_KEY first. Make a key at https://studio.zebracat.ai/developers", file=sys.stderr)
        return 1
    hello = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "zebracat-api-examples", "version": "1"},
        },
    }
    try:
        answer, session = rpc(hello)
        rpc({"jsonrpc": "2.0", "method": "notifications/initialized"}, session)
        tools, _ = rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, session)
    except urllib.error.HTTPError as error:
        print(f"The MCP server answered {error.code}: {error.read().decode()[:300]}", file=sys.stderr)
        return 1
    server = answer["result"].get("serverInfo", {})
    print(f"Connected to {server.get('name', 'the server')} {server.get('version', '')} at {MCP_URL}")
    for tool in tools["result"]["tools"]:
        spends = tool.get("annotations", {}).get("destructiveHint")
        mark = "  (asks first: can spend, post or cancel)" if spends else ""
        print(f"- {tool['name']}: {tool.get('title') or tool.get('description', '')}{mark}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
