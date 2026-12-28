# 🧠 ChronosMind v1.0

**Local-First Bi-Temporal Agentic Memory Graph (SQLite + FTS5 BM25) & Native MCP Server.**

Stop repeating your preferences to every new AI chat — and stop flat RAG from hallucinating outdated decisions.

- **Live Landing Page & Time-Travel Sandbox**: https://chronosmind-production.up.railway.app
- **100-Memory Reproducible Benchmark Report**: [BENCHMARK_REPORT.md](./BENCHMARK_REPORT.md) (`/benchmark`)
- **100% Local Sovereign Storage**: One SQLite + FTS5 database (`~/.chronosmind/chronos.db`) shared simultaneously across **Antigravity, Claude Code, Claude Desktop, Cursor, and Codex**. Zero cloud upload.
- **Known Limitations**: [KNOWN_LIMITATIONS.md](./KNOWN_LIMITATIONS.md)

## Why Bi-Temporal Memory Beats Flat RAG
- **Automatic `SUPERSEDED` Evolution**: Every fact tracks `(valid_from, valid_until, ingested_at, superseded_by)`. Updating the same `(subject, predicate)` automatically supersedes the outdated belief so active recall never resurfaces stale decisions.
- **True SQLite FTS5 BM25 Bilingual Search**: Indexes English words and Chinese (CJK) bigrams directly in SQLite FTS5, combined with Ebbinghaus recency decay, importance weighting, and access reinforcement.
- **Dynamic Time-Travel Graph & Full CRUD**: Slide through your real memory timeline in the local Web UI (`web_ui.py`), edit/delete facts in place, and export/import portable JSON or Markdown snapshots.
- **6 Native MCP Tools (`stdio` JSON-RPC 2.0)**: `chronos_recall`, `chronos_remember`, `chronos_time_travel`, `chronos_edit`, `chronos_delete`, `chronos_export`.

## Quick Start (Zero-Clone One-Liner · 100% Local, Zero Upload)

```bash
# Option 1 (Recommended — Node/npx, zero clone):
npx github:oriesmith152-ops/chronosmind install --client antigravity
npx github:oriesmith152-ops/chronosmind web --demo

# Option 2 (Python/uvx, zero clone):
uvx --from git+https://github.com/oriesmith152-ops/chronosmind chronosmind install --client antigravity
uvx --from git+https://github.com/oriesmith152-ops/chronosmind chronosmind web --demo
```

### MCP Client Config (Antigravity / Claude Code / Cursor)
```json
{
  "mcpServers": {
    "chronos-mind": {
      "command": "npx",
      "args": ["github:oriesmith152-ops/chronosmind", "mcp"]
    }
  }
}
```

### Alternative: Clone & Run Locally
```bash
git clone https://github.com/oriesmith152-ops/chronosmind.git && cd chronosmind

# Register into Antigravity / Claude Code / Cursor (creates .bak-chronos backup)
python3 cli.py install --client antigravity --dry-run

# Launch Local Time-Travel Web UI (http://127.0.0.1:8795)
python3 cli.py web --demo

# Run Reproducible Cross-Tool MCP Benchmark
python3 cli.py benchmark
```

## Pricing
- **Open Local Core + MCP Server**: `$0` (MIT) — Bi-temporal SQLite+FTS5 engine, 6 MCP tools, Web Time-Travel UI, CRUD & JSON/Markdown import/export.
- **ChronosMind Pro**: **`$39` Early Bird / `$49` Regular** (国内 **早鸟 `¥129` / 正式 `¥169`**) — One-time buyout for indie developers (offline Ed25519 license, cross-device snapshot workflow, multi-client ingestion).
- **MCPGuard + ChronosMind Bundle（组合包）**: **`$59` / `¥199`** — Both Pro tools together.
- Support: `oriesmith152@gmail.com`
