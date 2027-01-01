# 🧠 ChronosMind v1.0
[![oriesmith152-ops/chronosmind MCP server](https://glama.ai/mcp/servers/oriesmith152-ops/chronosmind/badges/score.svg)](https://glama.ai/mcp/servers/oriesmith152-ops/chronosmind)
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-oriesmith152-ops-chronosmind-2d7d94f4/badge.svg)](https://www.tensorblock.co/mcp/servers/github-oriesmith152-ops-chronosmind-2d7d94f4)


**Local-First Bi-Temporal Agentic Memory Graph (SQLite + FTS5 BM25) & Native MCP Server.**

Stop repeating your preferences to every new AI chat — and stop flat RAG from hallucinating outdated decisions.

- **Live Landing Page & Time-Travel Sandbox**: https://chronosmind-production.up.railway.app
- **100-Memory Reproducible Benchmark Report**: [BENCHMARK_REPORT.md](./BENCHMARK_REPORT.md) · [Online View](/benchmark) (`https://chronosmind-production.up.railway.app/benchmark`)
- **Free MCP Token Bill Checker (100% Browser-Local, Zero Upload)**: https://mcpguard-production-1e3e7264.up.railway.app/token-check
- **100% Local Sovereign Storage**: One SQLite + FTS5 database (`~/.chronosmind/chronos.db`) shared simultaneously across **Antigravity, Claude Code, Claude Desktop, Cursor, and Codex**. Zero cloud upload.
- **Known Limitations**: [KNOWN_LIMITATIONS.md](./KNOWN_LIMITATIONS.md)

## Verified 100-Memory Cross-Tool Benchmark (Reproducible)
Measured across two real independent MCP client configs (**Antigravity** `~/.gemini/config/mcp_config.json` → **Claude Code** `~/.claude.json`) sharing one local SQLite+FTS5 DB:
- **Dataset**: **100 memories** covering conflict (24), rename (16), price change (16), path change (16), temporary TTL expiry (12), and baseline facts (16) → **56 ACTIVE / 36 SUPERSEDED / 8 EXPIRED**.
- **Cross-Tool Recall Accuracy**: **30 / 30 bilingual hits (100%)**, **0 wrong recalls**, **0 `SUPERSEDED` leaks**, **0 `EXPIRED` leaks**.
- **Recalled Packet Size & Latency**: **avg 175.1 tokens** (min 60 / p95 294 / max 294), **avg 1.46 ms/op**.
- **Historical Time-Travel (`2026-01-24`)**: **PASS** — accurately restores pre-change decisions and still-valid temporary records.
- Full transparency log: [BENCHMARK_REPORT.md](./BENCHMARK_REPORT.md) · https://chronosmind-production.up.railway.app/benchmark

## Why Bi-Temporal Memory Beats Flat RAG
- **Automatic `SUPERSEDED` & `EXPIRED` Lifecycle**: Every fact tracks `(valid_from, valid_until, ingested_at, superseded_by)`. Conflicting updates auto-supersede older beliefs and temporary TTL records auto-expire out of active recall.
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

# Reproduce the 100-Memory Cross-Tool Benchmark Report
python3 cli.py benchmark --report-md BENCHMARK_REPORT.md
```

## Pricing & Support (国内爱发电 / 海外 Dodo)
- **Open Local Core + MCP Server**: `$0` (MIT) — Bi-temporal SQLite+FTS5 engine, 6 MCP tools, Web Time-Travel UI, CRUD & JSON/Markdown import/export.
- **ChronosMind Pro**: **`$39` Early Bird / `$49` Regular** · 国内 **早鸟 `¥129` / 正式 `¥169`**（[爱发电购买](https://afdian.com/item/73dfe0d0029b11f29fbb525400c8052f)）
- **MCPGuard + ChronosMind Bundle（组合包）**: **`$59` / `¥199`**（[爱发电组合包](https://afdian.com/item/7f984796029b11f2b71252540083324c)）
- **MCPGuard 人工审计 ¥299 快速档（48 小时逐行安全与 Token 复核）**: [爱发电预约入口](https://afdian.com/item/af2b4d3e02a311f2af92525400c8052f)
- **爱发电创作者主页（赞助与全部商品）**: https://afdian.com/a/mcpguard · Support: `oriesmith152@gmail.com`
