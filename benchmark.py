#!/usr/bin/env python3
"""ChronosMind 100-Memory Reproducible Cross-Tool MCP Benchmark.

Spawns TWO independent MCP stdio server processes (e.g. Antigravity + Claude Code
registered configs) sharing the SAME local SQLite+FTS5 database to stress-test:
1. Conflict supersession (12 pairs = 24 writes)
2. Rename evolution (8 pairs = 16 writes)
3. Price change evolution (8 pairs = 16 writes)
4. Path / endpoint migration (8 pairs = 16 writes)
5. Temporary TTL expiry (8 expired + 4 future-valid = 12 writes)
6. Baseline engineering background / noise memories (16 writes)
Total: 100 memory writes (56 ACTIVE, 36 SUPERSEDED, 8 EXPIRED) evaluated over
30 bilingual queries + historical time-travel verification.
"""
from __future__ import annotations
import json
import os
import platform
import sqlite3
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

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


def _run_mcp_session(cmd: list[str], messages: list[dict], db_path: str) -> tuple[list[dict], float]:
    env = dict(os.environ, CHRONOS_DB=db_path)
    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd,
        input="\n".join(json.dumps(m, ensure_ascii=False) for m in messages) + "\n",
        text=True,
        capture_output=True,
        env=env,
        timeout=30,
        check=True,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    resps = [json.loads(line) for line in proc.stdout.strip().splitlines() if line.strip()]
    return resps, round(elapsed_ms, 2)


def build_100_memory_dataset() -> list[dict]:
    """Return exactly 100 anonymized bilingual engineering memories across 6 categories."""
    rows: list[dict] = []

    def add(cat, sub, pred, obj, vf, ev="", vu=None):
        rows.append({
            "category": cat,
            "subject": sub,
            "predicate": pred,
            "object": obj,
            "valid_from": vf,
            "valid_until": vu,
            "evidence": ev,
        })

    # 1. Conflict / Supersession (12 pairs = 24 writes)
    conflict_pairs = [
        ("project:atlas", "primary_database", "SQLite single file prototype", "PostgreSQL 16 with pgvector", "2026-01-10", "2026-02-15", "load test migration"),
        ("project:atlas", "deployment_target", "Manual SSH docker-compose", "Railway zero-downtime Docker CI", "2026-01-12", "2026-02-20", "ci pipeline"),
        ("dev:alex", "python_test_framework", "unittest stdlib only", "pytest with 85% coverage gate", "2026-01-14", "2026-02-22", "ci standard"),
        ("dev:alex", "代码审查规范", "人工逐行长篇批注后合并", "先过安全扫描与单测门禁，再聚焦架构边界评审", "2026-01-16", "2026-03-01", "提效60%"),
        ("project:atlas", "缓存方案", "进程内 dict 缓存无过期", "Redis 5分钟 TTL 加配置变更主动失效", "2026-01-18", "2026-03-04", "P95降到35ms"),
        ("project:atlas", "海外收款通道", "Creem 早期测试通道", "Dodo Payments MoR 自动含税结账", "2026-01-20", "2026-03-08", "合规切换"),
        ("project:atlas", "license_signing_algo", "Symmetric HMAC-SHA256 shared secret", "Ed25519 asymmetric offline signing zero PII", "2026-01-21", "2026-02-26", "fail-closed security"),
        ("project:atlas", "transactional_email_transport", "SMTP STARTTLS port 587 relay", "Brevo HTTPS transactional API v3 with retry queue", "2026-01-23", "2026-03-09", "port 587 blocked on hobby"),
        ("project:atlas", "frontend_bundler", "Webpack 5 custom config", "Vite 6 ESM dev server", "2026-01-11", "2026-02-18", "build speed"),
        ("project:beacon", "任务队列方案", "定时 cron 轮询 MySQL 表", "Temporal Python 持久化工作流引擎", "2026-01-15", "2026-02-27", "支持重试与回放"),
        ("team:core", "日志格式标准", "非结构化 print 文本日志", "JSON 结构化脱敏日志含 queue_id 与状态码", "2026-01-17", "2026-03-05", "可观测性升级"),
        ("project:beacon", "搜索检索策略", "全表 Python 子串扫描", "SQLite FTS5 BM25 英文词项加中文 Bigram", "2026-01-19", "2026-03-11", "检索精度提升"),
    ]
    for sub, pred, old_v, new_v, d1, d2, ev in conflict_pairs:
        add("conflict", sub, pred, old_v, d1, f"old: {ev}")
        add("conflict", sub, pred, new_v, d2, f"new: {ev}")

    # 2. Rename Evolution (8 pairs = 16 writes)
    rename_pairs = [
        ("product:security_auditor", "cli_binary_name", "guard-scan-legacy", "mcpguard-cli (command: mcpguard)", "2026-01-10", "2026-02-12", "unified CLI name"),
        ("product:memory_graph", "repo_slug", "oriesmith152-ops/agent-mem-poc", "oriesmith152-ops/chronosmind", "2026-01-12", "2026-02-28", "public launch rename"),
        ("project:atlas", "default_git_branch", "master", "main", "2026-01-08", "2026-02-01", "branch convention"),
        ("service:billing", "webhook_module_name", "creem_callback_handler.py", "dodo_webhook.py", "2026-01-14", "2026-03-07", "payment provider rename"),
        ("project:atlas", "核心网关服务名", "edge-proxy-alpha", "atlas-api-gateway", "2026-01-16", "2026-02-21", "服务规范化改名"),
        ("project:beacon", "数据看板名称", "ops-sheet-v1", "founder-cockpit-dashboard", "2026-01-18", "2026-03-02", "内部驾驶舱更名"),
        ("product:security_auditor", "分享图接口名", "legacy-png-preview", "share_card.py (/card/xhs.svg & /card/x.svg)", "2026-01-20", "2026-03-10", "双比例卡片命名"),
        ("team:core", "内部发布分支前缀", "hotfix-manual/", "release/v2-", "2026-01-22", "2026-03-03", "语义化版本规范"),
    ]
    for sub, pred, old_v, new_v, d1, d2, ev in rename_pairs:
        add("rename", sub, pred, old_v, d1, f"before rename: {ev}")
        add("rename", sub, pred, new_v, d2, f"after rename: {ev}")

    # 3. Price Change Evolution (8 pairs = 16 writes)
    price_pairs = [
        ("pricing:mcpguard_cn", "pro_early_bird_cny", "早鸟价 ¥199", "72 小时早鸟价 ¥99，正式价 ¥149 买断", "2026-01-10", "2026-03-09", "国内爱发电调价"),
        ("pricing:mcpguard_intl", "pro_price_usd", "$49 flat lifetime", "$29 early bird, then $39 one-time", "2026-01-11", "2026-02-19", "launch anchor"),
        ("pricing:mcpguard_team", "team_subscription", "$129/repo/month flat", "$99/repository/month or $15/user/month", "2026-01-13", "2026-02-24", "small team tier"),
        ("pricing:chronosmind_intl", "pro_price_usd", "$59 early bird", "$39 early bird, then $49 one-time", "2026-01-15", "2026-03-10", "final launch price"),
        ("pricing:chronosmind_cn", "pro_price_cny", "早鸟 ¥159，正式 ¥219", "早鸟 ¥129，正式 ¥169 买断", "2026-01-16", "2026-03-10", "爱发电正式定价"),
        ("pricing:combo_bundle", "mcpguard_chronosmind_combo", "$79 / ¥299 试定价", "$59 / ¥199 组合包买断", "2026-01-18", "2026-03-10", "双产品组合优惠"),
        ("pricing:manual_audit", "fast_track_audit_cny", "人工审计 ¥499/次", "人工审计 ¥299 快速档（48 小时交付）", "2026-01-20", "2026-03-12", "轻量化快速档"),
        ("pricing:railway_infra", "monthly_hosting_budget", "$20/month Pro tier", "$5/month Hobby tier with persistent volume", "2026-01-12", "2026-02-14", "cost control"),
    ]
    for sub, pred, old_v, new_v, d1, d2, ev in price_pairs:
        add("price_change", sub, pred, old_v, d1, f"old price: {ev}")
        add("price_change", sub, pred, new_v, d2, f"new price: {ev}")

    # 4. Path / Endpoint Change Evolution (8 pairs = 16 writes)
    path_pairs = [
        ("path:mcpguard_cli", "default_sqlite_db", "./data/mcpguard.db inside package dir", "~/.mcpguard/mcpguard.db in user home", "2026-01-10", "2026-03-09", "writable under npx/uvx"),
        ("path:chronosmind_cli", "default_sqlite_db", "./data/chronos.db inside source dir", "~/.chronosmind/chronos.db in user home", "2026-01-11", "2026-03-10", "cross-client shared db"),
        ("path:railway_volume", "persistent_mount_path", "/tmp/ephemeral-data", "/app/data persistent volume", "2026-01-13", "2026-02-18", "survive redeploys"),
        ("path:billing_webhook", "payment_callback_endpoint", "/api/webhook/creem", "/api/webhook/dodo", "2026-01-15", "2026-03-08", "Dodo Standard Webhooks"),
        ("path:claude_code", "mcp_config_location", "~/.config/claude-legacy/servers.json", "~/.claude.json (mcpServers)", "2026-01-17", "2026-02-25", "Claude Code user config"),
        ("path:cursor_agent", "mcp_config_location", "~/.cursor-old/tools.json", "~/.cursor/mcp.json", "2026-01-18", "2026-02-26", "Cursor MCP config"),
        ("path:token_checker", "public_landing_route", "/legacy-cost-calc", "/token-check (100% browser-local)", "2026-01-20", "2026-03-12", "standalone zero-upload page"),
        ("path:export_backup", "nightly_snapshot_dir", "/var/tmp/unsorted-dumps", "/app/data/backups/nightly", "2026-01-21", "2026-03-01", "structured backup path"),
    ]
    for sub, pred, old_v, new_v, d1, d2, ev in path_pairs:
        add("path_change", sub, pred, old_v, d1, f"old path: {ev}")
        add("path_change", sub, pred, new_v, d2, f"new path: {ev}")

    # 5. Temporary TTL Expiry (8 EXPIRED + 4 STILL-ACTIVE = 12 writes)
    expired_temps = [
        ("promo:jan_flash", "temp_coupon_code", "JANFLASH50 (expired January promo)", "2026-01-10", "2026-01-25", "limited 15-day campaign"),
        ("ops:freeze_feb", "deploy_freeze_window", "Production deploy freeze for Feb audit", "2026-02-01", "2026-02-05", "temporary freeze lifted"),
        ("debug:verbose_sql", "temp_debug_flag", "CHRONOS_SQL_TRACE=1 temporary profiling", "2026-02-10", "2026-02-12", "48h profiling only"),
        ("promo:beta_coupon", "临时内测折扣码", "BETA88 临时内测 88 折（已于2月过期）", "2026-02-01", "2026-02-20", "内测结束失效"),
        ("ops:dns_cutover", "临时维护公告", "2月28日凌晨维护切换只读模式", "2026-02-27", "2026-02-28", "维护已完成"),
        ("test:staging_key", "temp_webhook_bypass", "Staging replay test window open", "2026-03-01", "2026-03-02", "closed after smoke test"),
        ("promo:spring_trial", "临时延长试用期", "14天春季延长体验（3月15日截止）", "2026-03-01", "2026-03-15", "活动过期"),
        ("ops:rate_override", "temp_rate_limit_lift", "Temporary 300 rpm burst during benchmark", "2026-03-10", "2026-03-11", "reverted to 60 rpm"),
    ]
    for sub, pred, obj, vf, vu, ev in expired_temps:
        add("temp_expiry", sub, pred, obj, vf, ev, vu=vu)

    active_temps = [
        ("ops:cert_window", "ssl_renewal_reminder", "Verify custom TLS cert before 2027-06-30", "2026-03-01", "2027-06-30", "future valid reminder"),
        ("promo:launch_earlybird", "active_earlybird_window", "Early-bird pricing active during launch cohort", "2026-03-10", "2027-08-31", "still active cohort"),
        ("ops:partner_trial", "合作伙伴临时白名单", "Partner sandbox allowlist valid until 2027-07-15", "2026-03-05", "2027-07-15", "有效期内临时权限"),
        ("roadmap:q2_milestone", "临时季度目标", "Ship encrypted cross-device snapshot sync beta", "2026-03-08", "2027-09-30", "当前仍在有效期内"),
    ]
    for sub, pred, obj, vf, vu, ev in active_temps:
        add("temp_expiry", sub, pred, obj, vf, ev, vu=vu)

    # 6. Baseline Engineering / Noise Facts (16 standalone active writes)
    baselines = [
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
        ("team:core", "backup_policy", "Nightly SQLite snapshots on persistent volume", "2026-02-28", "ops"),
        ("project:atlas", "cli_distribution", "Zero-clone npx and uvx one-line installer", "2026-03-10", "conversion"),
        ("security:policy", "badge_wording", "Dated static scan snapshot, NOT a certified safe claim", "2026-02-22", "trust boundary"),
        ("security:policy", "local_zero_upload", "CLI scans and browser token checker never upload local configs", "2026-03-03", "privacy principle"),
        ("ops:support", "public_support_email", "oriesmith152@gmail.com", "2026-02-15", "legal footer"),
        ("dev:alex", "commit_author_hygiene", "Use noreply GitHub identity and run pre-push secret scan", "2026-02-27", "git hygiene"),
    ]
    for sub, pred, obj, vf, ev in baselines:
        add("baseline", sub, pred, obj, vf, ev)

    assert len(rows) == 100, f"Expected 100 dataset rows, got {len(rows)}"
    return rows


def build_eval_queries() -> list[dict]:
    """30 bilingual queries covering conflict, rename, price_change, path_change, temp_expiry, and baseline."""
    return [
        # Conflict (6)
        {"category": "conflict", "query": "PostgreSQL primary_database", "expect": "PostgreSQL 16 with pgvector", "forbid": "SQLite single file prototype"},
        {"category": "conflict", "query": "deployment Railway", "expect": "Railway zero-downtime Docker CI", "forbid": "Manual SSH docker-compose"},
        {"category": "conflict", "query": "代码审查规范", "expect": "先过安全扫描与单测门禁", "forbid": "人工逐行长篇批注后合并"},
        {"category": "conflict", "query": "缓存方案 Redis", "expect": "Redis 5分钟 TTL", "forbid": "进程内 dict 缓存"},
        {"category": "conflict", "query": "Ed25519 license_signing_algo", "expect": "Ed25519 asymmetric offline", "forbid": "Symmetric HMAC-SHA256"},
        {"category": "conflict", "query": "Brevo email_transport", "expect": "Brevo HTTPS transactional API v3", "forbid": "SMTP STARTTLS port 587"},
        # Rename (5)
        {"category": "rename", "query": "cli_binary_name mcpguard", "expect": "mcpguard-cli", "forbid": "guard-scan-legacy"},
        {"category": "rename", "query": "repo_slug chronosmind", "expect": "oriesmith152-ops/chronosmind", "forbid": "agent-mem-poc"},
        {"category": "rename", "query": "webhook_module_name dodo", "expect": "dodo_webhook.py", "forbid": "creem_callback_handler.py"},
        {"category": "rename", "query": "核心网关服务名", "expect": "atlas-api-gateway", "forbid": "edge-proxy-alpha"},
        {"category": "rename", "query": "数据看板名称", "expect": "founder-cockpit-dashboard", "forbid": "ops-sheet-v1"},
        # Price Change (5)
        {"category": "price_change", "query": "mcpguard_cn pro_early_bird_cny", "expect": "72 小时早鸟价 ¥99", "forbid": "早鸟价 ¥199"},
        {"category": "price_change", "query": "chronosmind_cn pro_price_cny", "expect": "早鸟 ¥129，正式 ¥169", "forbid": "早鸟 ¥159"},
        {"category": "price_change", "query": "combo_bundle 组合包", "expect": "$59 / ¥199 组合包", "forbid": "$79 / ¥299"},
        {"category": "price_change", "query": "人工审计 fast_track_audit", "expect": "人工审计 ¥299 快速档", "forbid": "人工审计 ¥499"},
        {"category": "price_change", "query": "team_subscription mcpguard_team", "expect": "$99/repository/month or $15/user/month", "forbid": "$129/repo/month flat"},
        # Path Change (5)
        {"category": "path_change", "query": "mcpguard_cli default_sqlite_db", "expect": "~/.mcpguard/mcpguard.db", "forbid": "./data/mcpguard.db"},
        {"category": "path_change", "query": "chronosmind_cli default_sqlite_db", "expect": "~/.chronosmind/chronos.db", "forbid": "./data/chronos.db"},
        {"category": "path_change", "query": "railway_volume persistent_mount_path", "expect": "/app/data persistent volume", "forbid": "/tmp/ephemeral-data"},
        {"category": "path_change", "query": "payment_callback_endpoint billing_webhook", "expect": "/api/webhook/dodo", "forbid": "/api/webhook/creem"},
        {"category": "path_change", "query": "token_checker public_landing_route", "expect": "/token-check", "forbid": "/legacy-cost-calc"},
        # Temporary Expiry (5: 3 expired MUST NOT leak, 2 still-active MUST hit)
        {"category": "temp_expiry", "query": "JANFLASH50 temp_coupon_code", "expect": None, "forbid": "JANFLASH50"},
        {"category": "temp_expiry", "query": "BETA88 临时内测折扣码", "expect": None, "forbid": "BETA88"},
        {"category": "temp_expiry", "query": "CHRONOS_SQL_TRACE temp_debug_flag", "expect": None, "forbid": "CHRONOS_SQL_TRACE=1"},
        {"category": "temp_expiry", "query": "ssl_renewal_reminder 2027", "expect": "Verify custom TLS cert before 2027-06-30", "forbid": None},
        {"category": "temp_expiry", "query": "合作伙伴临时白名单", "expect": "Partner sandbox allowlist valid until 2027-07-15", "forbid": None},
        # Baseline (4)
        {"category": "baseline", "query": "日志脱敏铁律", "expect": "绝不打印私钥", "forbid": None},
        {"category": "baseline", "query": "退款政策标准", "expect": "7 天无理由", "forbid": None},
        {"category": "baseline", "query": "数据保留策略", "expect": "公开扫描快照保留 90 天", "forbid": None},
        {"category": "baseline", "query": "local_zero_upload", "expect": "never upload local configs", "forbid": None},
    ]


def run_cross_tool_benchmark(client_a_config: str | None = None, client_b_config: str | None = None) -> dict:
    cmd_a, label_a = _load_cmd_from_client_config(client_a_config)
    cmd_b, label_b = _load_cmd_from_client_config(client_b_config)

    dataset = build_100_memory_dataset()
    eval_queries = build_eval_queries()

    with tempfile.TemporaryDirectory() as tmp:
        db_path = os.path.join(tmp, "bench_100_shared.db")

        # Client A session: initialize + write all 100 memories over real MCP stdio
        msgs_a = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}]
        req_id = 2
        for item in dataset:
            arguments = {
                "subject": item["subject"],
                "predicate": item["predicate"],
                "object": item["object"],
                "valid_from": item["valid_from"],
                "evidence": item["evidence"],
                "source": label_a,
            }
            if item["valid_until"]:
                arguments["valid_until"] = item["valid_until"]
            msgs_a.append({
                "jsonrpc": "2.0",
                "id": req_id,
                "method": "tools/call",
                "params": {"name": "chronos_remember", "arguments": arguments},
            })
            req_id += 1

        resps_a, write_session_ms = _run_mcp_session(cmd_a, msgs_a, db_path)
        superseded_writes = 0
        expired_writes = 0
        for r in resps_a[1:]:
            payload = json.loads(r["result"]["content"][0]["text"])
            if payload.get("action") == "superseded":
                superseded_writes += 1
            elif payload.get("action") == "created_expired":
                expired_writes += 1

        # Client B session (brand-new independent process sharing SAME SQLite DB): 30 recalls + 2 time-travel checks
        msgs_b = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}]
        req_id = 2
        for q in eval_queries:
            msgs_b.append({
                "jsonrpc": "2.0",
                "id": req_id,
                "method": "tools/call",
                "params": {"name": "chronos_recall", "arguments": {"query": q["query"], "limit": 5}},
            })
            req_id += 1
        msgs_b.append({
            "jsonrpc": "2.0",
            "id": req_id,
            "method": "tools/call",
            "params": {"name": "chronos_time_travel", "arguments": {"as_of": "2026-01-24"}},
        })
        resps_b, recall_session_ms = _run_mcp_session(cmd_b, msgs_b, db_path)

        token_counts = []
        hits = 0
        wrong_recalls = 0
        stale_superseded_leaks = 0
        expired_leaks = 0
        cat_stats: dict[str, dict] = {}
        query_details = []

        for idx, q in enumerate(eval_queries):
            cat = q["category"]
            st = cat_stats.setdefault(cat, {"queries": 0, "hits": 0, "wrong": 0, "stale_leaks": 0, "expired_leaks": 0, "tokens": []})
            st["queries"] += 1

            packet = resps_b[1 + idx]["result"]["content"][0]["text"]
            # Inspect recalled fact lines only (exclude line 0 which echoes the user's own query text)
            fact_body = "\n".join(packet.splitlines()[1:])
            est_tok = max(1, int(len(packet) / 2.5))
            token_counts.append(est_tok)
            st["tokens"].append(est_tok)

            expected = q["expect"]
            forbid = q["forbid"]
            has_expected = True if expected is None else (expected in fact_body)
            leaked = bool(forbid and forbid in fact_body)

            if has_expected and not leaked:
                hits += 1
                st["hits"] += 1
            else:
                wrong_recalls += 1
                st["wrong"] += 1
            if leaked:
                if cat == "temp_expiry":
                    expired_leaks += 1
                    st["expired_leaks"] += 1
                else:
                    stale_superseded_leaks += 1
                    st["stale_leaks"] += 1

            query_details.append({
                "category": cat,
                "query": q["query"],
                "est_tokens": est_tok,
                "matched_expected": has_expected,
                "leaked_forbidden": leaked,
            })

        tt_rows = json.loads(resps_b[-1]["result"]["content"][0]["text"])
        tt_objs = {r["object"] for r in tt_rows}
        time_travel_ok = (
            "SQLite single file prototype" in tt_objs
            and "PostgreSQL 16 with pgvector" not in tt_objs
            and "guard-scan-legacy" in tt_objs
            and "早鸟价 ¥199" in tt_objs
            and "./data/mcpguard.db inside package dir" in tt_objs
            and "JANFLASH50 (expired January promo)" in tt_objs
        )

    sorted_toks = sorted(token_counts)
    p95_idx = min(len(sorted_toks) - 1, int(len(sorted_toks) * 0.95))
    cat_summary = {}
    write_counts_by_cat: dict[str, int] = {}
    for row in dataset:
        write_counts_by_cat[row["category"]] = write_counts_by_cat.get(row["category"], 0) + 1
    for cat, st in cat_stats.items():
        cat_summary[cat] = {
            "writes": write_counts_by_cat.get(cat, 0),
            "queries": st["queries"],
            "hits": st["hits"],
            "wrong": st["wrong"],
            "stale_leaks": st["stale_leaks"],
            "expired_leaks": st["expired_leaks"],
            "avg_tokens": round(sum(st["tokens"]) / max(1, len(st["tokens"])), 1),
        }

    return {
        "benchmark_version": "2.0-100cases",
        "generated_at": datetime.now(timezone.utc).isoformat()[:19] + "Z",
        "environment": {
            "python": platform.python_version(),
            "sqlite": sqlite3.sqlite_version,
            "search_engine": "sqlite_fts5_bm25",
            "os": f"{platform.system()} {platform.machine()}",
        },
        "client_a": label_a,
        "client_b": label_b,
        "total_writes": len(dataset),
        "active_memories": len(dataset) - superseded_writes - expired_writes,
        "superseded_memories": superseded_writes,
        "expired_memories": expired_writes,
        "queries_evaluated": len(eval_queries),
        "correct_recalls": hits,
        "wrong_recalls": wrong_recalls,
        "stale_superseded_leaks": stale_superseded_leaks,
        "expired_leaks": expired_leaks,
        "avg_recalled_tokens": round(sum(token_counts) / len(token_counts), 1),
        "min_recalled_tokens": min(token_counts),
        "max_recalled_tokens": max(token_counts),
        "p95_recalled_tokens": sorted_toks[p95_idx],
        "write_session_ms": write_session_ms,
        "recall_session_ms": recall_session_ms,
        "avg_recall_ms": round(recall_session_ms / (len(eval_queries) + 2), 2),
        "time_travel_past_verified": time_travel_ok,
        "category_breakdown": cat_summary,
        "query_details": query_details,
    }


def render_benchmark_markdown(res: dict) -> str:
    env = res.get("environment") or {}
    lines = [
        "# ChronosMind 100-Memory Cross-Tool Benchmark Report",
        "",
        "> **Reproducible, local-first evaluation** — zero cloud APIs, zero fabricated metrics, zero personal data.",
        "",
        "## 1. Test Setup & Reproduction",
        f"- **Generated At**: `{res['generated_at']}`",
        f"- **Environment**: Python `{env.get('python')}` · SQLite `{env.get('sqlite')}` · Engine `{env.get('search_engine')}` · `{env.get('os')}`",
        f"- **Cross-Tool MCP Sessions**: Client A (`{res['client_a']}`) writes 100 memories over stdio JSON-RPC 2.0 → Client B (`{res['client_b']}`) spawns an independent MCP process against the same local SQLite file to run 30 bilingual recalls + historical time-travel.",
        "- **How to reproduce locally**:",
        "```bash",
        "python3 cli.py benchmark --report-md BENCHMARK_REPORT.md",
        "```",
        "",
        "## 2. Overall Results",
        "| Metric | Measured Value |",
        "|---|---:|",
        f"| Total Memory Writes | **{res['total_writes']}** |",
        f"| Active / Auto-Superseded / Auto-Expired | **{res['active_memories']} ACTIVE / {res['superseded_memories']} SUPERSEDED / {res['expired_memories']} EXPIRED** |",
        f"| Cross-Tool Bilingual Queries Evaluated | **{res['queries_evaluated']}** |",
        f"| Correct Recalls | **{res['correct_recalls']} / {res['queries_evaluated']}** |",
        f"| Wrong Recalls | **{res['wrong_recalls']}** |",
        f"| Stale `SUPERSEDED` Leaks | **{res['stale_superseded_leaks']}** |",
        f"| Temporary `EXPIRED` Leaks | **{res['expired_leaks']}** |",
        f"| Recalled Packet Size (avg / min / p95 / max) | **{res['avg_recalled_tokens']} / {res['min_recalled_tokens']} / {res['p95_recalled_tokens']} / {res['max_recalled_tokens']} est. tokens** |",
        f"| MCP Write Session (100 writes) / Recall Session (30 queries + time-travel) | **{res['write_session_ms']} ms / {res['recall_session_ms']} ms** (~{res['avg_recall_ms']} ms/op) |",
        f"| Historical Time-Travel (`2026-01-24` pre-change + live Jan promo) | **{'PASS' if res['time_travel_past_verified'] else 'FAIL'}** |",
        "",
        "## 3. Category Breakdown (冲突 / 改名 / 改价 / 改路径 / 临时过期 / 常驻)",
        "| Category | Writes | Queries | Hits | Wrong | Superseded Leaks | Expired Leaks | Avg Tokens |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    cat_labels = {
        "conflict": "冲突演化 (Conflict)",
        "rename": "改名演化 (Rename)",
        "price_change": "改价演化 (Price Change)",
        "path_change": "改路径演化 (Path Change)",
        "temp_expiry": "临时过期 (Temporary TTL)",
        "baseline": "常驻工程背景 (Baseline)",
    }
    for cat, st in (res.get("category_breakdown") or {}).items():
        lbl = cat_labels.get(cat, cat)
        lines.append(
            f"| {lbl} | {st['writes']} | {st['queries']} | {st['hits']}/{st['queries']} | {st['wrong']} | {st['stale_leaks']} | {st['expired_leaks']} | {st['avg_tokens']} |"
        )

    lines += [
        "",
        "## 4. Per-Query Transparency Log (All 30 Queries)",
        "| # | Category | Query | Est. Tokens | Expected Matched | Stale/Expired Leak |",
        "|---:|---|---|---:|---|---|",
    ]
    for i, q in enumerate(res.get("query_details") or [], 1):
        lines.append(
            f"| {i} | `{q['category']}` | `{q['query']}` | {q['est_tokens']} | {'YES' if q['matched_expected'] else 'NO'} | {'YES' if q['leaked_forbidden'] else 'NO'} |"
        )

    lines += [
        "",
        "## 5. Honest Scope & Limitations",
        "- Token counts use the deterministic formula `max(1, int(len(packet) / 2.5))` on the recalled packet returned over MCP stdio.",
        "- Supersession relies on exact `(subject, predicate)` matching; paraphrased predicates are not auto-merged without an LLM (see [KNOWN_LIMITATIONS.md](./KNOWN_LIMITATIONS.md)).",
        "- Retrieval uses SQLite FTS5 BM25 with English tokenization + CJK bigrams; purely semantic queries with zero lexical/bigram overlap are outside deterministic FTS5 scope.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    print(json.dumps(run_cross_tool_benchmark(), ensure_ascii=False, indent=2))
