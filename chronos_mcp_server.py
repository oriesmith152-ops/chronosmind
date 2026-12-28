#!/usr/bin/env python3
"""ChronosMind Native MCP Server (JSON-RPC 2.0 over stdio).

Works locally across Antigravity, Claude Code, Claude Desktop, Cursor, and Codex
using one shared local SQLite + FTS5 bi-temporal memory database (zero cloud upload).
"""
from __future__ import annotations
import json
import sys

from memory_engine import ChronosMemory, default_db_path

TOOLS = [
    {
        "name": "chronos_recall",
        "description": "Recall a compact (<600 token) temporally-grounded memory packet using SQLite FTS5 BM25 + Ebbinghaus decay, automatically excluding superseded outdated facts unless include_superseded=true.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Topic, project, or preference to recall (English or Chinese)"},
                "limit": {"type": "integer", "default": 8},
                "include_superseded": {"type": "boolean", "default": False},
            },
            "required": ["query"],
        },
    },
    {
        "name": "chronos_remember",
        "description": "Store a new bi-temporal fact (subject, predicate, object). Automatically supersedes any conflicting older active fact with the same subject+predicate.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "subject": {"type": "string"},
                "predicate": {"type": "string"},
                "object": {"type": "string"},
                "valid_from": {"type": "string", "description": "Optional ISO timestamp or YYYY-MM-DD"},
                "valid_until": {"type": "string", "description": "Optional TTL expiration ISO timestamp or YYYY-MM-DD for temporary facts"},
                "importance": {"type": "number", "default": 0.8},
                "evidence": {"type": "string", "default": ""},
                "source": {"type": "string", "default": "mcp"},
            },
            "required": ["subject", "predicate", "object"],
        },
    },
    {
        "name": "chronos_time_travel",
        "description": "Query the exact belief state of the knowledge graph as of a past date (YYYY-MM-DD or ISO timestamp).",
        "inputSchema": {
            "type": "object",
            "properties": {"as_of": {"type": "string", "description": "ISO date e.g. 2026-02-01"}},
            "required": ["as_of"],
        },
    },
    {
        "name": "chronos_edit",
        "description": "Edit an existing memory fact by ID and update the FTS5 search index.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "fact_id": {"type": "integer"},
                "subject": {"type": "string"},
                "predicate": {"type": "string"},
                "object": {"type": "string"},
                "importance": {"type": "number"},
                "evidence": {"type": "string"},
            },
            "required": ["fact_id"],
        },
    },
    {
        "name": "chronos_delete",
        "description": "Delete a memory fact by ID from both the graph and the FTS5 index.",
        "inputSchema": {
            "type": "object",
            "properties": {"fact_id": {"type": "integer"}},
            "required": ["fact_id"],
        },
    },
    {
        "name": "chronos_export",
        "description": "Export the local memory graph as portable JSON or Markdown.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "format": {"type": "string", "enum": ["json", "markdown"], "default": "json"},
                "include_superseded": {"type": "boolean", "default": True},
            },
        },
    },
]


def handle_request(mem: ChronosMemory, req: dict):
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "chronos-mind", "version": "1.0.0"},
            },
        }
    if method == "notifications/initialized":
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        if name == "chronos_recall":
            out = mem.recall_context(
                args.get("query", ""),
                limit=int(args.get("limit", 8)),
                include_superseded=bool(args.get("include_superseded", False)),
            )
            text = out["packet"]
        elif name == "chronos_remember":
            out = mem.remember_fact(
                args["subject"],
                args["predicate"],
                args["object"],
                valid_from=args.get("valid_from"),
                valid_until=args.get("valid_until"),
                importance=float(args.get("importance", 0.8)),
                source=args.get("source", "mcp"),
                evidence=args.get("evidence", ""),
            )
            text = json.dumps(out, ensure_ascii=False)
        elif name == "chronos_time_travel":
            out = mem.time_travel(args["as_of"])
            text = json.dumps(out, ensure_ascii=False, indent=2)
        elif name == "chronos_edit":
            out = mem.edit_fact(
                args["fact_id"],
                subject=args.get("subject"),
                predicate=args.get("predicate"),
                obj=args.get("object"),
                importance=args.get("importance"),
                evidence=args.get("evidence"),
            )
            text = json.dumps(out, ensure_ascii=False)
        elif name == "chronos_delete":
            out = mem.delete_fact(args["fact_id"])
            text = json.dumps(out, ensure_ascii=False)
        elif name == "chronos_export":
            text = mem.export_facts(
                fmt=args.get("format", "json"),
                include_superseded=bool(args.get("include_superseded", True)),
            )
        else:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown tool: {name}"}}
        return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": text}]}}

    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def serve_stdio(db_path: str | None = None):
    mem = ChronosMemory(db_path or default_db_path())
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            resp = handle_request(mem, req)
            if resp is not None:
                sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
                sys.stdout.flush()
        except Exception as e:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(e)}}) + "\n")
            sys.stdout.flush()


def main():
    serve_stdio()


if __name__ == "__main__":
    main()
