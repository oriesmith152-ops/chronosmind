# ChronosMind 100-Memory Cross-Tool Benchmark Report

> **Reproducible, local-first evaluation** — zero cloud APIs, zero fabricated metrics, zero personal data.

## 1. Test Setup & Reproduction
- **Generated At**: `2026-12-28T09:54:34Z`
- **Environment**: Python `3.9.6` · SQLite `3.54.0` · Engine `sqlite_fts5_bm25` · `Darwin arm64`
- **Cross-Tool MCP Sessions**: Client A (`config:mcp_config.json`) writes 100 memories over stdio JSON-RPC 2.0 → Client B (`config:.claude.json`) spawns an independent MCP process against the same local SQLite file to run 30 bilingual recalls + historical time-travel.
- **How to reproduce locally**:
```bash
python3 cli.py benchmark --report-md BENCHMARK_REPORT.md
```

## 2. Overall Results
| Metric | Measured Value |
|---|---:|
| Total Memory Writes | **100** |
| Active / Auto-Superseded / Auto-Expired | **56 ACTIVE / 36 SUPERSEDED / 8 EXPIRED** |
| Cross-Tool Bilingual Queries Evaluated | **30** |
| Correct Recalls | **30 / 30** |
| Wrong Recalls | **0** |
| Stale `SUPERSEDED` Leaks | **0** |
| Temporary `EXPIRED` Leaks | **0** |
| Recalled Packet Size (avg / min / p95 / max) | **175.1 / 60 / 294 / 294 est. tokens** |
| MCP Write Session (100 writes) / Recall Session (30 queries + time-travel) | **125.25 ms / 46.6 ms** (~1.46 ms/op) |
| Historical Time-Travel (`2026-01-24` pre-change + live Jan promo) | **PASS** |

## 3. Category Breakdown (冲突 / 改名 / 改价 / 改路径 / 临时过期 / 常驻)
| Category | Writes | Queries | Hits | Wrong | Superseded Leaks | Expired Leaks | Avg Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| 冲突演化 (Conflict) | 24 | 6 | 6/6 | 0 | 0 | 0 | 118.2 |
| 改名演化 (Rename) | 16 | 5 | 5/5 | 0 | 0 | 0 | 186.4 |
| 改价演化 (Price Change) | 16 | 5 | 5/5 | 0 | 0 | 0 | 208.2 |
| 改路径演化 (Path Change) | 16 | 5 | 5/5 | 0 | 0 | 0 | 257.4 |
| 临时过期 (Temporary TTL) | 12 | 5 | 5/5 | 0 | 0 | 0 | 120.0 |
| 常驻工程背景 (Baseline) | 16 | 4 | 4/4 | 0 | 0 | 0 | 170.8 |

## 4. Per-Query Transparency Log (All 30 Queries)
| # | Category | Query | Est. Tokens | Expected Matched | Stale/Expired Leak |
|---:|---|---|---:|---|---|
| 1 | `conflict` | `PostgreSQL primary_database` | 76 | YES | NO |
| 2 | `conflict` | `deployment Railway` | 182 | YES | NO |
| 3 | `conflict` | `代码审查规范` | 132 | YES | NO |
| 4 | `conflict` | `缓存方案 Redis` | 103 | YES | NO |
| 5 | `conflict` | `Ed25519 license_signing_algo` | 84 | YES | NO |
| 6 | `conflict` | `Brevo email_transport` | 132 | YES | NO |
| 7 | `rename` | `cli_binary_name mcpguard` | 282 | YES | NO |
| 8 | `rename` | `repo_slug chronosmind` | 273 | YES | NO |
| 9 | `rename` | `webhook_module_name dodo` | 214 | YES | NO |
| 10 | `rename` | `核心网关服务名` | 60 | YES | NO |
| 11 | `rename` | `数据看板名称` | 103 | YES | NO |
| 12 | `price_change` | `mcpguard_cn pro_early_bird_cny` | 294 | YES | NO |
| 13 | `price_change` | `chronosmind_cn pro_price_cny` | 274 | YES | NO |
| 14 | `price_change` | `combo_bundle 组合包` | 74 | YES | NO |
| 15 | `price_change` | `人工审计 fast_track_audit` | 123 | YES | NO |
| 16 | `price_change` | `team_subscription mcpguard_team` | 276 | YES | NO |
| 17 | `path_change` | `mcpguard_cli default_sqlite_db` | 292 | YES | NO |
| 18 | `path_change` | `chronosmind_cli default_sqlite_db` | 288 | YES | NO |
| 19 | `path_change` | `railway_volume persistent_mount_path` | 293 | YES | NO |
| 20 | `path_change` | `payment_callback_endpoint billing_webhook` | 127 | YES | NO |
| 21 | `path_change` | `token_checker public_landing_route` | 287 | YES | NO |
| 22 | `temp_expiry` | `JANFLASH50 temp_coupon_code` | 78 | YES | NO |
| 23 | `temp_expiry` | `BETA88 临时内测折扣码` | 144 | YES | NO |
| 24 | `temp_expiry` | `CHRONOS_SQL_TRACE temp_debug_flag` | 85 | YES | NO |
| 25 | `temp_expiry` | `ssl_renewal_reminder 2027` | 150 | YES | NO |
| 26 | `temp_expiry` | `合作伙伴临时白名单` | 143 | YES | NO |
| 27 | `baseline` | `日志脱敏铁律` | 102 | YES | NO |
| 28 | `baseline` | `退款政策标准` | 139 | YES | NO |
| 29 | `baseline` | `数据保留策略` | 148 | YES | NO |
| 30 | `baseline` | `local_zero_upload` | 294 | YES | NO |

## 5. Honest Scope & Limitations
- Token counts use the deterministic formula `max(1, int(len(packet) / 2.5))` on the recalled packet returned over MCP stdio.
- Supersession relies on exact `(subject, predicate)` matching; paraphrased predicates are not auto-merged without an LLM (see [KNOWN_LIMITATIONS.md](./KNOWN_LIMITATIONS.md)).
- Retrieval uses SQLite FTS5 BM25 with English tokenization + CJK bigrams; purely semantic queries with zero lexical/bigram overlap are outside deterministic FTS5 scope.
