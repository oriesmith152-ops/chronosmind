#!/usr/bin/env python3
"""ChronosMind One-Click MCP Installer for Antigravity, Claude Code, Claude Desktop, and Cursor.

Safely merges `chronos-mind` into each client's MCP JSON configuration while creating a
`.bak-chronos` backup and preserving all existing MCP servers.
"""
from __future__ import annotations
import argparse
import json
import os
import shutil
import sys

SERVER_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chronos_mcp_server.py")


def get_client_targets(home: str | None = None) -> dict[str, str]:
    h = os.path.expanduser(home or "~")
    return {
        "antigravity": os.path.join(h, ".gemini", "config", "mcp_config.json"),
        "claude-code": os.path.join(h, ".claude.json"),
        "claude-desktop": os.path.join(h, "Library", "Application Support", "Claude", "claude_desktop_config.json"),
        "cursor": os.path.join(h, ".cursor", "mcp.json"),
    }


def build_server_entry(runner: str = "python", db_path: str | None = None) -> dict:
    if runner == "npx":
        entry = {
            "command": "npx",
            "args": ["github:oriesmith152-ops/chronosmind", "mcp"],
        }
    elif runner == "uvx":
        entry = {
            "command": "uvx",
            "args": ["--from", "git+https://github.com/oriesmith152-ops/chronosmind", "chronosmind", "mcp"],
        }
    else:
        entry = {
            "command": sys.executable,
            "args": [SERVER_SCRIPT],
        }
    if db_path:
        entry["env"] = {"CHRONOS_DB": db_path}
    return entry


def install_target(name: str, path: str, runner: str = "python", db_path: str | None = None, dry_run: bool = False) -> dict:
    cfg = {}
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read().strip()
            cfg = json.loads(raw) if raw else {}
    servers = cfg.setdefault("mcpServers", {})
    entry = build_server_entry(runner=runner, db_path=db_path)
    servers["chronos-mind"] = entry

    if dry_run:
        print(f"[DRY-RUN] Would update {name} -> {path}")
        print(json.dumps({"chronos-mind": entry}, ensure_ascii=False, indent=2))
        return {"client": name, "path": path, "dry_run": True, "entry": entry}

    os.makedirs(os.path.dirname(path), exist_ok=True)
    backup_path = None
    if os.path.isfile(path):
        backup_path = path + ".bak-chronos"
        shutil.copy2(path, backup_path)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"INSTALLED ✅ ChronosMind MCP into {name}: {path}")
    return {"client": name, "path": path, "backup": backup_path, "entry": entry}


def main(argv=None):
    targets = get_client_targets()
    p = argparse.ArgumentParser(description="Register ChronosMind MCP into your AI Agent clients (with backup).")
    p.add_argument(
        "--client",
        choices=["antigravity", "claude-code", "claude-desktop", "cursor", "all"],
        default="antigravity",
    )
    p.add_argument("--runner", choices=["python", "npx", "uvx"], default="python")
    p.add_argument("--db", default=None, help="Optional custom CHRONOS_DB path to pin in MCP env")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args(argv)
    names = list(targets.keys()) if args.client == "all" else [args.client]
    for n in names:
        install_target(n, targets[n], runner=args.runner, db_path=args.db, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
