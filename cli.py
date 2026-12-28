#!/usr/bin/env python3
"""ChronosMind Unified CLI (works zero-clone via npx/uvx, or locally via python3 cli.py)."""
from __future__ import annotations
import argparse
import json
import sys

from benchmark import render_benchmark_markdown, run_cross_tool_benchmark
from chronos_install import main as install_main
from chronos_mcp_server import serve_stdio
from memory_engine import ChronosMemory, default_db_path
from web_ui import run_web_server


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="chronosmind",
        description="ChronosMind v1.0 — Local-First Bi-Temporal Agentic Memory Graph & MCP Server (100% local, zero upload).",
    )
    p.add_argument("--db", default=None, help="Path to SQLite database (default: ~/.chronosmind/chronos.db)")
    sub = p.add_subparsers(dest="cmd")

    sub.add_parser("mcp", help="Run native MCP stdio JSON-RPC 2.0 server")

    pw = sub.add_parser("web", help="Launch local Time-Travel Web UI")
    pw.add_argument("--host", default="127.0.0.1")
    pw.add_argument("--port", type=int, default=8795)
    pw.add_argument("--demo", action="store_true", help="Preload anonymized sample data if empty")

    pr = sub.add_parser("remember", help="Store or supersede a bi-temporal fact")
    pr.add_argument("subject")
    pr.add_argument("predicate")
    pr.add_argument("object")
    pr.add_argument("--valid-from", default=None)
    pr.add_argument("--valid-until", default=None)
    pr.add_argument("--importance", type=float, default=0.8)
    pr.add_argument("--evidence", default="")

    pq = sub.add_parser("recall", help="Recall compact FTS5 BM25 memory packet")
    pq.add_argument("query", nargs="?", default="")
    pq.add_argument("--limit", type=int, default=8)
    pq.add_argument("--include-superseded", action="store_true")
    pq.add_argument("--json", action="store_true")

    pe = sub.add_parser("edit", help="Edit a memory fact by ID")
    pe.add_argument("fact_id", type=int)
    pe.add_argument("--subject", default=None)
    pe.add_argument("--predicate", default=None)
    pe.add_argument("--object", dest="obj", default=None)
    pe.add_argument("--importance", type=float, default=None)
    pe.add_argument("--evidence", default=None)

    pd = sub.add_parser("delete", help="Delete a memory fact by ID")
    pd.add_argument("fact_id", type=int)

    pt = sub.add_parser("time-travel", help="Inspect belief state as of YYYY-MM-DD")
    pt.add_argument("as_of")

    px = sub.add_parser("export", help="Export memories as JSON or Markdown")
    px.add_argument("--format", choices=["json", "markdown"], default="json")
    px.add_argument("--active-only", action="store_true")
    px.add_argument("--out", default=None)

    pi = sub.add_parser("import", help="Import memories from a JSON export file")
    pi.add_argument("file")
    pi.add_argument("--mode", choices=["merge", "replace"], default="merge")

    sub.add_parser("demo", help="Load anonymized bilingual engineering sample memories")

    pins = sub.add_parser("install", help="Register chronos-mind MCP into local AI clients")
    pins.add_argument("--client", choices=["antigravity", "claude-code", "claude-desktop", "cursor", "all"], default="antigravity")
    pins.add_argument("--runner", choices=["python", "npx", "uvx"], default="python")
    pins.add_argument("--dry-run", action="store_true")

    pb = sub.add_parser("benchmark", help="Run reproducible 100-memory cross-tool MCP stdio benchmark")
    pb.add_argument("--client-a-config", default=None)
    pb.add_argument("--client-b-config", default=None)
    pb.add_argument("--report-md", default=None, help="Write reproducible public Markdown benchmark report")

    raw = sys.argv[1:] if argv is None else list(argv)
    if not raw:
        raw = ["--help"]
    args = p.parse_args(raw)
    db_path = args.db or default_db_path()

    if args.cmd == "mcp":
        serve_stdio(db_path=db_path)
    elif args.cmd == "web":
        run_web_server(host=args.host, port=args.port, db_path=db_path, load_demo=args.demo)
    elif args.cmd == "remember":
        res = ChronosMemory(db_path).remember_fact(
            args.subject, args.predicate, args.object,
            valid_from=args.valid_from, valid_until=args.valid_until,
            importance=args.importance, source="cli", evidence=args.evidence,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.cmd == "recall":
        res = ChronosMemory(db_path).recall_context(
            args.query, limit=args.limit, include_superseded=args.include_superseded
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(res["packet"])
            print(f"\n[engine={res['search_engine']} | count={res['count']} | est_tokens={res['est_tokens']}]")
    elif args.cmd == "edit":
        res = ChronosMemory(db_path).edit_fact(
            args.fact_id, subject=args.subject, predicate=args.predicate,
            obj=args.obj, importance=args.importance, evidence=args.evidence,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if not res.get("ok"):
            sys.exit(2)
    elif args.cmd == "delete":
        res = ChronosMemory(db_path).delete_fact(args.fact_id)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if not res.get("ok"):
            sys.exit(2)
    elif args.cmd == "time-travel":
        res = ChronosMemory(db_path).time_travel(args.as_of)
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.cmd == "export":
        out = ChronosMemory(db_path).export_facts(fmt=args.format, include_superseded=not args.active_only)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(out)
            print(f"Exported -> {args.out}")
        else:
            print(out)
    elif args.cmd == "import":
        with open(args.file, "r", encoding="utf-8") as f:
            res = ChronosMemory(db_path).import_facts(f.read(), mode=args.mode)
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.cmd == "demo":
        cnt = ChronosMemory(db_path).load_demo_dataset()
        print(json.dumps({"ok": True, "loaded": cnt, "db": db_path}, ensure_ascii=False))
    elif args.cmd == "install":
        iargs = ["--client", args.client, "--runner", args.runner]
        if args.db:
            iargs += ["--db", args.db]
        if args.dry_run:
            iargs.append("--dry-run")
        install_main(iargs)
    elif args.cmd == "benchmark":
        res = run_cross_tool_benchmark(
            client_a_config=args.client_a_config,
            client_b_config=args.client_b_config,
        )
        if args.report_md:
            md = render_benchmark_markdown(res)
            with open(args.report_md, "w", encoding="utf-8") as f:
                f.write(md)
            print(f"Benchmark report written -> {args.report_md}")
        print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
