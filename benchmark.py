#!/usr/bin/env python3
"""ChronosMind Reproducible Cross-Tool MCP Benchmark.

Spawns TWO independent MCP stdio server processes (using two registered AI client configs,
e.g. Antigravity + Claude Code) pointing at the SAME local SQLite DB to verify:
1. Client A writes initial engineering facts + later superseding decisions.
2. Client B recalls bilingual (English + Chinese) queries via SQLite FTS5 BM25.
3. Measures exact memory counts, recalled token budget, stale/superseded leak count,
   wrong recall count, and historical time-travel accuracy.
"""
from __future__ import annotations
import json
import os
import subprocess
import sys
import tempfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SERVER = os.path.join(BASE_DIR, "chronos_mcp_server.py")


def _load_cmd_from_client_config(config_path: str | None) -> tuple[list[str], str]:
    if config_path and os.path.isfile(config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        entry = (cfg.get("mcpServers") or {}).get("chronos-mind")
        if entry and entry.get("command"):
            cmd = [entry["command"]] + list(entry.get("args") or [])
            return cmd, f"config:{os.path.basename(config_path)}"
    return [sys.executable, DEFAULT_SERVER], "direct:chronos_mcp_server.py"


def _run_mcp_session(cmd: list[str], messages: list[dict], db_path: str) -> list[dict]:
    env = dict(os.environ, CHRONOS_DB=db_path)
    proc = subprocess.run(
        cmd,
        input="\n".join(json.dumps(m, ensure_ascii=False) for m in messages) + "\n",
        text=True,
        capture_output=True,
        env=env,
        timeout=20,
        check=True,
    )
    return [json.loads(line) for line in proc.stdout.strip().splitlines() if line.strip()]


def run_cross_tool_benchmark(client_a_config: str | None = None, client_b_config: str | None = None) -> dict:
    cmd_a, label_a = _load_cmd_from_client_config(client_a_config)
    cmd_b, label_b = _load_cmd_from_client_config(client_b_config)

    # 20 initial/standalone facts + 6 superseding updates = 26 writes -> 20 active + 6 superseded
    writes_client_a = [
        # 6 pairs that evolve over time (old -> superseded by new)
        ("project:atlas", "primary_database", "SQLite single file", "2026-01-10", "v1 prototype"),
        ("project:atlas", "primary_database", "PostgreSQL 16 with pgvector", "2026-02-15", "v2 production scale"),
        ("project:atlas", "deployment_target", "Manual SSH docker-compose", "2026-01-12", "early deploy"),
        ("project:atlas", "deployment_target", "Railway zero-downtime Docker CI", "2026-02-20", "automated release"),
        ("dev:alex", "python_test_framework", "unittest stdlib only", "2026-01-14", "initial scripts"),
        ("dev:alex", "python_test_framework", "pytest with 85% coverage gate", "2026-02-22", "ci standard"),
        ("dev:alex", "代码审查规范", "人工逐行长篇批注后合并", "2026-01-16", "旧流程"),
        ("dev:alex", "代码审查规范", "先过安全扫描与单测门禁，再聚焦架构边界评审", "2026-03-01", "提效60%"),
        ("project:atlas", "缓存方案", "进程内 dict 缓存无过期", "2026-01-18", "初版"),
        ("project:atlas", "缓存方案", "Redis 5分钟 TTL 加配置变更主动失效", "2026-03-04", "P95降到35ms"),
        ("project:atlas", "海外收款通道", "手工发 Stripe 账单链接", "2026-01-20", "早期验证"),
        ("project:atlas", "海外收款通道", "Dodo Payments MoR 自动含税结账加 Ed25519 离线发卡", "2026-03-08", "上线方案"),
        # 14 active standalone facts (noise + domain diversity to test precision)
        ("project:atlas", "auth_signing", "Ed25519 asymmetric offline license key with zero PII", "2026-02-25", "security spec"),
        ("project:atlas", "email_transport", "Brevo HTTPS transactional API with retry queue", "2026-03-09", "port 587 blocked"),
        ("project:atlas", "api_rate_limit", "60 requests per minute per IP via token bucket", "2026-02-10", "ddos guard"),
        ("dev:alex", "package_manager", "uv for Python and pnpm for TypeScript", "2026-02-01", "fast lockfiles"),
        ("dev:alex", "frontend_style", "Minimalist dark UI with high contrast badges", "2026-02-04", "design token"),
        ("dev:alex", "日志脱敏铁律", "绝不打印私钥 API Key SMTP 密码与完整邮件正文", "2026-03-02", "安全红线"),
        ("team:core", "incident_sla", "Acknowledge critical alerts within 15 minutes", "2026-02-06", "oncall"),
        ("team:core", "release_cadence", "Weekly Tuesday cut with changelog and rollback script", "2026-02-08", "release"),
        ("project:beacon", "vector_index", "HNSW cosine index with ef_search 64", "2026-02-11", "retrieval"),
        ("project:beacon", "embedding_model", "text-embedding-3-small 1536 dims", "2026-02-12", "cost optimal"),
        ("project:beacon", "数据保留策略", "公开扫描快照保留 90 天，支持邮箱一键删除", "2026-02-18", "隐私政策"),
        ("dev:alex", "退款政策标准", "数字授权 7 天无理由原路全额退款", "2026-03-06", "合规页"),
        ("team:core", "backup_policy", "Nightly encrypted SQLite snapshots on persistent volume", "2026-02-28", "ops"),
        ("project:atlas", "cli_distribution", "Zero-clone npx and uvx one-line installer", "2026-03-10", "conversion"),
    ]

    eval_queries = [
        ("PostgreSQL database", "PostgreSQL 16", "SQLite single file"),
        ("deployment Railway", "Railway zero-downtime", "Manual SSH docker-compose"),
        ("pytest coverage", "pytest with 85%", "unittest stdlib only"),
        ("代码审查", "先过安全扫描与单测门禁", "人工逐行长篇批注"),
        ("缓存 TTL Redis", "Redis 5分钟 TTL", "进程内 dict 缓存"),
        ("海外收款通道", "Dodo Payments MoR", "手工发 Stripe 账单"),
        ("Ed25519 license", "Ed25519 asymmetric", None),
        ("Brevo email", "Brevo HTTPS transactional", None),
        ("日志脱敏", "绝不打印私钥", None),
        ("退款政策", "7 天无理由", None),
        ("npx uvx cli", "Zero-clone npx", None),
        ("数据保留 隐私", "公开扫描快照保留 90 天", None),
    ]

    with tempfile.TemporaryDirectory() as tmp:
        db_path = os.path.join(tmp, "bench_shared.db")

        # Client A session: initialize + write all 26 facts via MCP stdio
        msgs_a = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}]
        req_id = 2
        for sub, pred, obj, vf, ev in writes_client_a:
            msgs_a.append({
                "jsonrpc": "2.0",
                "id": req_id,
                "method": "tools/call",
                "params": {
                    "name": "chronos_remember",
                    "arguments": {
                        "subject": sub,
                        "predicate": pred,
                        "object": obj,
                        "valid_from": vf,
                        "evidence": ev,
                        "source": label_a,
                    },
                },
            })
            req_id += 1
        resps_a = _run_mcp_session(cmd_a, msgs_a, db_path)
        superseded_writes = 0
        for r in resps_a[1:]:
            payload = json.loads(r["result"]["content"][0]["text"])
            if payload.get("action") == "superseded":
                superseded_writes += 1

        # Client B session (independent process reading SAME SQLite DB): recall + time-travel
        msgs_b = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}]
        req_id = 2
        for q, _, _ in eval_queries:
            msgs_b.append({
                "jsonrpc": "2.0",
                "id": req_id,
                "method": "tools/call",
                "params": {"name": "chronos_recall", "arguments": {"query": q, "limit": 5}},
            })
            req_id += 1
        # Historical time-travel check (2026-01-25 should see OLD SQLite + OLD 手工 SSH + OLD 人工逐行批注)
        msgs_b.append({
            "jsonrpc": "2.0",
            "id": req_id,
            "method": "tools/call",
            "params": {"name": "chronos_time_travel", "arguments": {"as_of": "2026-01-25"}},
        })
        resps_b = _run_mcp_session(cmd_b, msgs_b, db_path)

        token_counts = []
        hits = 0
        stale_leaks = 0
        wrong_recalls = 0
        query_details = []
        for idx, (q, expected, forbidden_old) in enumerate(eval_queries):
            packet = resps_b[1 + idx]["result"]["content"][0]["text"]
            est_tok = max(1, int(len(packet) / 2.5))
            token_counts.append(est_tok)
            has_expected = expected in packet
            leaked_old = bool(forbidden_old and forbidden_old in packet)
            if has_expected and not leaked_old:
                hits += 1
            else:
                wrong_recalls += 1
            if leaked_old:
                stale_leaks += 1
            query_details.append({
                "query": q,
                "est_tokens": est_tok,
                "matched_expected": has_expected,
                "leaked_superseded": leaked_old,
            })

        tt_rows = json.loads(resps_b[-1]["result"]["content"][0]["text"])
        tt_objs = {r["object"] for r in tt_rows}
        time_travel_ok = (
            "SQLite single file" in tt_objs
            and "PostgreSQL 16 with pgvector" not in tt_objs
            and "人工逐行长篇批注后合并" in tt_objs
        )

    return {
        "client_a": label_a,
        "client_b": label_b,
        "total_writes": len(writes_client_a),
        "active_memories": len(writes_client_a) - superseded_writes,
        "superseded_memories": superseded_writes,
        "queries_evaluated": len(eval_queries),
        "correct_recalls": hits,
        "wrong_recalls": wrong_recalls,
        "stale_superseded_leaks": stale_leaks,
        "avg_recalled_tokens": round(sum(token_counts) / len(token_counts), 1),
        "min_recalled_tokens": min(token_counts),
        "max_recalled_tokens": max(token_counts),
        "time_travel_past_verified": time_travel_ok,
        "query_details": query_details,
    }


if __name__ == "__main__":
    print(json.dumps(run_cross_tool_benchmark(), ensure_ascii=False, indent=2))
