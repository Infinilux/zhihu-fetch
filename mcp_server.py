#!/usr/bin/env python3
"""MCP server (stdio) so AI tools that speak MCP can call zhihu-fetch.

Zero dependencies. Register in your AI client, e.g.:

    {
      "mcpServers": {
        "zhihu-fetch": {
          "command": "python3",
          "args": ["/path/to/zhihu-fetch/mcp_server.py"]
        }
      }
    }

Tools:
    fetch_webpage(url, format="md") -> exported content as text
        (md/txt/html/json inline; docx/pdf/png return a note to use
        the HTTP API or CLI, since MCP text cannot carry the file)
"""

from __future__ import annotations

import json
import os
import sys

import zhihu

TOOLS = [{
    "name": "fetch_webpage",
    "description": ("Fetch a Zhihu question/answer/article or any web page "
                    "and return its content. Self-written fetcher, no "
                    "third-party scraping service."),
    "inputSchema": {
        "type": "object",
        "properties": {
            "url": {"type": "string", "description": "Page link to fetch"},
            "format": {
                "type": "string",
                "enum": ["md", "txt", "html", "json"],
                "default": "md",
            },
        },
        "required": ["url"],
    },
}]


def call_tool(name: str, args: dict) -> dict:
    if name != "fetch_webpage":
        raise ValueError(f"unknown tool {name}")
    fmt = args.get("format", "md")
    result = zhihu.fetch_one(
        args["url"], backend="auto",
        cookie=os.environ.get("ZHIHU_COOKIE") or None,
        limit_answers=20, timeout=120)
    if fmt == "json":
        text = json.dumps(result, ensure_ascii=False, indent=2)
    elif fmt == "txt":
        text = zhihu.markdown_to_text(zhihu.render_markdown(result))
    elif fmt == "html":
        text = zhihu.standalone_html(result)
    else:
        text = zhihu.render_markdown(result)
    return {"content": [{"type": "text", "text": text}]}


def handle(msg: dict) -> dict | None:
    method = msg.get("method", "")
    mid = msg.get("id")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "zhihu-fetch", "version": "1.0.0"}}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = msg.get("params", {})
        try:
            result = call_tool(params.get("name", ""),
                               params.get("arguments", {}))
        except Exception as exc:
            result = {"content": [{"type": "text", "text": f"error: {exc}"}],
                      "isError": True}
        return {"jsonrpc": "2.0", "id": mid, "result": result}
    if mid is None:
        return None  # notification
    return {"jsonrpc": "2.0", "id": mid,
            "error": {"code": -32601, "message": f"unknown method {method}"}}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            reply = handle(json.loads(line))
        except Exception:
            continue
        if reply is not None:
            sys.stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
