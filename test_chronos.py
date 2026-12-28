#!/usr/bin/env python3
"""Comprehensive automated unit, FTS5 bilingual search, CRUD, HTTP UI, zero-PII, and live MCP stdio tests."""
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from contextlib import redirect_stdout
from http.server import ThreadingHTTPServer

from benchmark import run_cross_tool_benchmark
from chronos_install import get_client_targets, install_target
from memory_engine import ChronosMemory, build_fts_match_query, extract_index_tokens
import web_ui

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class TestChronosMindCore(unittest.TestCase):
    def test_bitemporal_supersession_reinforcement_and_time_travel(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = ChronosMemory(os.path.join(tmp, "c.db"))
            r1 = m.remember_fact("project:atlas", "primary_db", "SQLite", valid_from="2026-01-10T00:00:00Z")
            self.assertEqual(r1["action"], "created")

            # Reinforce exact duplicate
            r1_dup = m.remember_fact("project:atlas", "primary_db", "SQLite", importance=0.9)
            self.assertEqual(r1_dup["action"], "reinforced")
            self.assertEqual(r1_dup["id"], r1["id"])

            # Supersede with newer decision
            r2 = m.remember_fact("project:atlas", "primary_db", "PostgreSQL 16", valid_from="2026-02-15T00:00:00Z")
            self.assertEqual(r2["action"], "superseded")
            self.assertEqual(len(r2["superseded_ids"]), 1)
            self.assertEqual(r2["superseded_ids"][0]["old_object"], "SQLite")

            # Time-travel to Jan 20 sees OLD truth
            jan20 = m.time_travel("2026-01-20")
            self.assertEqual(len(jan20), 1)
            self.assertEqual(jan20[0]["object"], "SQLite")

            # Time-travel to Feb 20 sees NEW truth only
            feb20 = m.time_travel("2026-02-20")
            self.assertEqual(len(feb20), 1)
            self.assertEqual(feb20[0]["object"], "PostgreSQL 16")

            # Active recall excludes superseded outdated value
            rec = m.recall_context("primary_db PostgreSQL")
            self.assertEqual(rec["search_engine"], "sqlite_fts5_bm25")
            self.assertIn("PostgreSQL 16", rec["packet"])
            self.assertNotIn("SQLite", rec["packet"])

    def test_fts5_bilingual_chinese_without_spaces_and_english(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = ChronosMemory(os.path.join(tmp, "fts.db"))
            m.remember_fact("project:atlas", "部署策略", "使用GitHubActions自动构建并滚动发布到Railway", valid_from="2026-02-01")
            m.remember_fact("project:atlas", "缓存架构", "热点查询走Redis五分钟过期并支持配置变更主动失效", valid_from="2026-02-05")
            m.remember_fact("dev:alex", "test_runner", "pytest with strict fixtures", valid_from="2026-02-06")

            # Chinese substring without spaces must hit via FTS5 bigram index
            r_zh = m.recall_context("滚动发布")
            self.assertEqual(r_zh["count"], 1)
            self.assertIn("Railway", r_zh["packet"])

            r_zh2 = m.recall_context("热点查询 主动失效")
            self.assertEqual(r_zh2["count"], 1)
            self.assertIn("Redis", r_zh2["packet"])

            # English query hits cleanly
            r_en = m.recall_context("pytest fixtures")
            self.assertEqual(r_en["count"], 1)
            self.assertIn("pytest", r_en["packet"])

            # Tokenizer sanity
            toks = extract_index_tokens("数据库选型 PostgreSQL-16")
            self.assertIn("数据", toks)
            self.assertIn("postgresql", toks)
            self.assertIn("OR", build_fts_match_query("数据库 选型"))

    def test_edit_and_delete_sync_fts5(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = ChronosMemory(os.path.join(tmp, "crud.db"))
            r = m.remember_fact("dev:alex", "editor", "Vim", evidence="old note")
            fid = r["id"]

            ed = m.edit_fact(fid, obj="Neovim with LazyVim", evidence="updated note")
            self.assertTrue(ed["ok"])
            self.assertEqual(ed["fact"]["object"], "Neovim with LazyVim")

            # FTS5 reflects updated value and no longer matches removed old term
            rec_new = m.recall_context("LazyVim")
            self.assertEqual(rec_new["count"], 1)
            self.assertIn("Neovim with LazyVim", rec_new["packet"])

            # Delete removes from both facts and FTS5
            dl = m.delete_fact(fid)
            self.assertTrue(dl["ok"])
            self.assertEqual(m.recall_context("LazyVim")["count"], 0)
            self.assertFalse(m.delete_fact(99999)["ok"])

    def test_export_and_import_json_and_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            m1 = ChronosMemory(os.path.join(tmp, "src.db"))
            m1.load_demo_dataset()
            exported_json = m1.export_facts(fmt="json", include_superseded=True)
            exported_md = m1.export_facts(fmt="markdown", include_superseded=True)

            self.assertIn("PostgreSQL 16", exported_json)
            self.assertIn("| ID | Status | Subject |", exported_md)

            m2 = ChronosMemory(os.path.join(tmp, "dst.db"))
            imp1 = m2.import_facts(exported_json, mode="merge")
            self.assertTrue(imp1["ok"])
            self.assertEqual(imp1["imported"], 12)
            self.assertEqual(imp1["skipped"], 0)

            # Re-importing in merge mode skips duplicates cleanly
            imp2 = m2.import_facts(exported_json, mode="merge")
            self.assertEqual(imp2["imported"], 0)
            self.assertEqual(imp2["skipped"], 12)

            # Imported facts are immediately searchable via FTS5
            rec = m2.recall_context("代码审查")
            self.assertGreaterEqual(rec["count"], 1)
            self.assertIn("安全扫描", rec["packet"])
            self.assertNotIn("长篇逐行书面报告", rec["packet"])

    def test_dynamic_timeline_bounds_not_hardcoded(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = ChronosMemory(os.path.join(tmp, "dyn.db"))
            m.remember_fact("service:billing", "currency", "USD", valid_from="2025-05-01")
            m.remember_fact("service:billing", "provider", "Dodo", valid_from="2025-05-11")
            snap = m.graph_snapshot()
            tb = snap["timeline_bounds"]
            self.assertEqual(tb["min_date"], "2025-05-01")
            self.assertEqual(tb["max_date"], "2025-05-11")
            self.assertEqual(tb["span_days"], 10)
            self.assertEqual(tb["center_entity"], "service:billing")

    def test_installer_dry_run_and_backup_merge(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = os.path.join(tmp, ".gemini", "config", "mcp_config.json")
            os.makedirs(os.path.dirname(cfg_path), exist_ok=True)
            with open(cfg_path, "w", encoding="utf-8") as f:
                json.dump({"mcpServers": {"existing-tool": {"command": "echo"}}}, f)

            res = install_target("antigravity", cfg_path, runner="npx", dry_run=False)
            self.assertTrue(os.path.isfile(res["backup"]))
            with open(cfg_path, encoding="utf-8") as f:
                updated = json.load(f)
            self.assertIn("existing-tool", updated["mcpServers"])
            self.assertIn("chronos-mind", updated["mcpServers"])
            self.assertEqual(updated["mcpServers"]["chronos-mind"]["command"], "npx")
            self.assertIn("claude-code", get_client_targets(tmp))

    def test_live_mcp_stdio_all_six_tools(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, CHRONOS_DB=os.path.join(tmp, "mcp.db"))
            srv = os.path.join(BASE_DIR, "chronos_mcp_server.py")
            msgs = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "chronos_remember", "arguments": {"subject": "app:web", "predicate": "框架", "object": "Flask", "valid_from": "2026-01-01"}}},
                {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "chronos_remember", "arguments": {"subject": "app:web", "predicate": "框架", "object": "FastAPI异步服务", "valid_from": "2026-02-01"}}},
                {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "chronos_recall", "arguments": {"query": "异步服务"}}},
                {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "chronos_time_travel", "arguments": {"as_of": "2026-01-15"}}},
                {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "chronos_edit", "arguments": {"fact_id": 2, "object": "FastAPI 0.115 异步服务"}}},
                {"jsonrpc": "2.0", "id": 8, "method": "tools/call", "params": {"name": "chronos_export", "arguments": {"format": "json"}}},
                {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "chronos_delete", "arguments": {"fact_id": 2}}},
            ]
            proc = subprocess.run(
                [sys.executable, srv],
                input="\n".join(json.dumps(m, ensure_ascii=False) for m in msgs) + "\n",
                text=True,
                capture_output=True,
                env=env,
                timeout=15,
                check=True,
            )
            resps = [json.loads(l) for l in proc.stdout.strip().splitlines()]
            self.assertEqual(resps[0]["result"]["serverInfo"]["name"], "chronos-mind")
            self.assertEqual(len(resps[1]["result"]["tools"]), 6)
            self.assertIn("FastAPI异步服务", resps[4]["result"]["content"][0]["text"])
            self.assertNotIn("Flask", resps[4]["result"]["content"][0]["text"])
            tt = json.loads(resps[5]["result"]["content"][0]["text"])
            self.assertEqual(tt[0]["object"], "Flask")
            self.assertTrue(json.loads(resps[6]["result"]["content"][0]["text"])["ok"])
            self.assertIn("FastAPI 0.115", resps[7]["result"]["content"][0]["text"])
            self.assertTrue(json.loads(resps[8]["result"]["content"][0]["text"])["ok"])

    def test_cross_tool_benchmark_zero_wrong_or_stale_recalls(self):
        res = run_cross_tool_benchmark()
        self.assertEqual(res["total_writes"], 100)
        self.assertEqual(res["active_memories"], 56)
        self.assertEqual(res["superseded_memories"], 36)
        self.assertEqual(res["expired_memories"], 8)
        self.assertEqual(res["queries_evaluated"], 30)
        self.assertEqual(res["wrong_recalls"], 0)
        self.assertEqual(res["stale_superseded_leaks"], 0)
        self.assertEqual(res["expired_leaks"], 0)
        self.assertTrue(res["time_travel_past_verified"])
        self.assertLess(res["avg_recalled_tokens"], 300)
        for cat in ("conflict", "rename", "price_change", "path_change", "temp_expiry", "baseline"):
            self.assertIn(cat, res["category_breakdown"])

    def test_temporary_ttl_expiry_exclusion_and_future_retention(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = ChronosMemory(os.path.join(tmp, "ttl.db"))
            r_exp = m.remember_fact("promo:old", "code", "EXPIRED99", valid_from="2026-01-01", valid_until="2026-01-15")
            self.assertEqual(r_exp["action"], "created_expired")
            r_live = m.remember_fact("promo:live", "code", "FUTURE2027", valid_from="2026-03-01", valid_until="2027-12-31")
            self.assertEqual(r_live["action"], "created")

            rec_exp = m.recall_context("EXPIRED99")
            self.assertEqual(rec_exp["count"], 0)
            rec_live = m.recall_context("FUTURE2027")
            self.assertEqual(rec_live["count"], 1)
            self.assertIn("FUTURE2027", rec_live["packet"])

            # Time-travel to Jan 10 sees EXPIRED99 while it was valid
            tt = m.time_travel("2026-01-10")
            self.assertTrue(any(f["object"] == "EXPIRED99" for f in tt))

    def test_web_ui_http_crud_export_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            mem = ChronosMemory(os.path.join(tmp, "web.db"))
            httpd = ThreadingHTTPServer(("127.0.0.1", 0), web_ui.make_handler(mem))
            port = httpd.server_address[1]
            t = threading.Thread(target=httpd.serve_forever, daemon=True)
            t.start()
            try:
                base = f"http://127.0.0.1:{port}"
                with urllib.request.urlopen(f"{base}/api/health", timeout=5) as r:
                    self.assertEqual(r.status, 200)

                # Landing page & legal routes
                with urllib.request.urlopen(f"{base}/", timeout=5) as r:
                    self.assertEqual(r.status, 200)
                    home = r.read().decode("utf-8")
                    self.assertIn("AI 工具会忘，ChronosMind 只记住现在仍然成立的事", home)
                    self.assertIn("100 条双语工程记忆", home)
                    self.assertIn("30 / 30", home)
                    self.assertIn("175 Token", home)
                    self.assertIn('href="/benchmark"', home)
                    self.assertIn("og:image", home)
                    self.assertIn("Token账单", home)
                    self.assertIn("MCP安全审计", home)
                    self.assertIn("$39", home)

                with urllib.request.urlopen(f"{base}/robots.txt", timeout=5) as r:
                    self.assertEqual(r.status, 200)
                    self.assertIn("Sitemap:", r.read().decode("utf-8"))
                with urllib.request.urlopen(f"{base}/sitemap.xml", timeout=5) as r:
                    self.assertEqual(r.status, 200)
                    sm = r.read().decode("utf-8")
                    self.assertIn("<urlset", sm)
                    self.assertIn("/benchmark", sm)
                for og_p in ("/og-zh.png", "/og-en.png"):
                    with urllib.request.urlopen(f"{base}{og_p}", timeout=5) as r:
                        self.assertEqual(r.status, 200)
                        self.assertEqual(r.headers.get("Content-Type"), "image/png")
                        self.assertTrue(r.read(8) == b"\x89PNG\r\n\x1a\n")
                    self.assertIn("¥129", home)
                    self.assertIn("$59", home)
                    self.assertIn("¥199", home)
                    self.assertIn("KNOWN_LIMITATIONS.md", home)

                for legal_path in ("/privacy", "/terms", "/refund", "/limitations", "/benchmark"):
                    with urllib.request.urlopen(f"{base}{legal_path}", timeout=5) as r:
                        self.assertEqual(r.status, 200)
                        txt = r.read().decode("utf-8")
                        self.assertIn("oriesmith152@gmail.com", txt)

                # Load demo via POST
                req = urllib.request.Request(f"{base}/api/demo", data=b"{}", method="POST")
                with urllib.request.urlopen(req, timeout=5) as r:
                    self.assertEqual(json.loads(r.read())["loaded"], 12)

                # Export JSON download header
                with urllib.request.urlopen(f"{base}/api/export?format=json&download=1", timeout=5) as r:
                    self.assertIn("attachment;", r.headers.get("Content-Disposition", ""))
                    exported = r.read().decode("utf-8")
                    self.assertIn("PostgreSQL 16", exported)

                # Recall Chinese via HTTP
                with urllib.request.urlopen(f"{base}/api/recall?q=%E4%BB%A3%E7%A0%81%E5%AE%A1%E6%9F%A5", timeout=5) as r:
                    rec = json.loads(r.read())
                    self.assertEqual(rec["search_engine"], "sqlite_fts5_bm25")
                    self.assertIn("安全扫描", rec["packet"])
            finally:
                httpd.shutdown()
                httpd.server_close()

    def test_zero_personal_privacy_leaks_and_packaging_integrity(self):
        import re
        forbidden_patterns = [
            ("local_home_path", re.compile(r"(?:/Users/[A-Za-z0-9_.-]+|/home/[A-Za-z0-9_.-]+)")),
            ("legacy_private_ingest", re.compile(r"\b(ingest_local_antigravity|BRAIN_ROOT|SUMMARIES_DB)\b")),
            ("legacy_hardcoded_slider", re.compile(r"2026-12-03T00:00:00Z")),
            ("legacy_placeholder_store", re.compile(r"(?i)your-store\.")),
        ]
        source_files = [
            "memory_engine.py",
            "chronos_mcp_server.py",
            "web_ui.py",
            "chronos_install.py",
            "cli.py",
            "benchmark.py",
            "README.md",
            "KNOWN_LIMITATIONS.md",
            "checkout_config.json",
            "package.json",
            "pyproject.toml",
            "Dockerfile",
            "bin/chronosmind.js",
        ]
        for rel in source_files:
            fp = os.path.join(BASE_DIR, rel)
            self.assertTrue(os.path.isfile(fp), f"Missing {rel}")
            with open(fp, encoding="utf-8") as f:
                txt = f.read()
            for pname, pat in forbidden_patterns:
                self.assertIsNone(pat.search(txt), f"Forbidden pattern {pname} found in {rel}")

        with open(os.path.join(BASE_DIR, "package.json"), encoding="utf-8") as f:
            pkg = json.load(f)
        self.assertEqual(pkg["bin"]["chronosmind"], "./bin/chronosmind.js")
        self.assertNotIn("scripts", pkg)
        self.assertTrue(os.access(os.path.join(BASE_DIR, "bin", "chronosmind.js"), os.X_OK))

        with open(os.path.join(BASE_DIR, "checkout_config.json"), encoding="utf-8") as f:
            cfg = json.load(f)
        self.assertIn("$39", cfg["pro_price_usd"])
        self.assertIn("$49", cfg["pro_price_usd"])
        self.assertIn("¥129", cfg["pro_price_cny"])
        self.assertIn("¥169", cfg["pro_price_cny"])
        self.assertIn("$59", cfg["combo_price_usd"])
        self.assertIn("¥199", cfg["combo_price_cny"])
        for k in ("pro_checkout_url", "cn_pro_checkout_url", "combo_checkout_url", "cn_combo_checkout_url"):
            self.assertIn(k, cfg)
        self.assertEqual(cfg["domain"], "https://chronosmind-production.up.railway.app")
        self.assertEqual(cfg["cn_pro_checkout_url"], "https://afdian.com/item/73dfe0d0029b11f29fbb525400c8052f")
        self.assertEqual(cfg["cn_combo_checkout_url"], "https://afdian.com/item/7f984796029b11f2b71252540083324c")
        self.assertEqual(cfg["pro_checkout_url"], "[PRO_CHECKOUT_URL]")
        self.assertEqual(cfg["combo_checkout_url"], "[COMBO_CHECKOUT_URL]")

        with open(os.path.join(BASE_DIR, "README.md"), encoding="utf-8") as f:
            rm = f.read()
        for needle in (
            "https://mcpguard-production-1e3e7264.up.railway.app/token-check",
            "https://afdian.com/item/af2b4d3e02a311f2af92525400c8052f",
            "https://afdian.com/a/mcpguard",
            "https://chronosmind-production.up.railway.app/benchmark",
            "30 / 30",
            "175.1",
        ):
            self.assertIn(needle, rm)

    def test_cli_remember_recall_edit_delete_in_clean_home(self):
        import cli
        with tempfile.TemporaryDirectory() as clean_home:
            dbp = os.path.join(clean_home, ".chronosmind", "chronos.db")
            buf = io.StringIO()
            with redirect_stdout(buf):
                cli.main(["--db", dbp, "remember", "dev:sam", "构建工具", "Turborepo缓存流水线"])
            created = json.loads(buf.getvalue())
            self.assertEqual(created["action"], "created")

            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                cli.main(["--db", dbp, "recall", "缓存流水线", "--json"])
            rec = json.loads(buf2.getvalue())
            self.assertEqual(rec["count"], 1)
            self.assertIn("Turborepo", rec["packet"])

    def test_import_replace_mode_and_include_superseded_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = ChronosMemory(os.path.join(tmp, "rep.db"))
            m.remember_fact("app:x", "db", "MySQL", valid_from="2026-01-01")
            m.remember_fact("app:x", "db", "PostgreSQL", valid_from="2026-02-01")
            # Default recall excludes MySQL; include_superseded=True surfaces both
            r_active = m.recall_context("db")
            self.assertIn("PostgreSQL", r_active["packet"])
            self.assertNotIn("MySQL", r_active["packet"])
            r_all = m.recall_context("db", include_superseded=True)
            self.assertIn("PostgreSQL", r_all["packet"])
            self.assertIn("MySQL", r_all["packet"])

            # Replace mode overwrites DB cleanly
            snap = json.dumps({"facts": [{"subject": "app:y", "predicate": "lang", "object": "Rust", "valid_from": "2026-03-01T00:00:00Z"}]})
            res = m.import_facts(snap, mode="replace")
            self.assertEqual(res["imported"], 1)
            self.assertEqual(len(m.all_facts()), 1)
            self.assertEqual(m.recall_context("Rust")["count"], 1)
            self.assertEqual(m.recall_context("PostgreSQL")["count"], 0)

    def test_http_edit_delete_and_import_endpoints(self):
        with tempfile.TemporaryDirectory() as tmp:
            mem = ChronosMemory(os.path.join(tmp, "http_crud.db"))
            httpd = ThreadingHTTPServer(("127.0.0.1", 0), web_ui.make_handler(mem))
            port = httpd.server_address[1]
            t = threading.Thread(target=httpd.serve_forever, daemon=True)
            t.start()
            try:
                base = f"http://127.0.0.1:{port}"
                def post(path, obj):
                    req = urllib.request.Request(
                        base + path,
                        data=json.dumps(obj).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=5) as r:
                        return json.loads(r.read().decode("utf-8"))

                created = post("/api/remember", {"subject": "svc:auth", "predicate": "algo", "object": "HMAC"})
                fid = created["id"]
                edited = post("/api/edit", {"fact_id": fid, "object": "Ed25519"})
                self.assertTrue(edited["ok"])
                self.assertEqual(edited["fact"]["object"], "Ed25519")

                deleted = post("/api/delete", {"fact_id": fid})
                self.assertTrue(deleted["ok"])

                imp = post("/api/import", {"payload": json.dumps({"facts": [{"subject": "svc:pay", "predicate": "mor", "object": "Dodo Payments"}]}), "mode": "merge"})
                self.assertEqual(imp["imported"], 1)
            finally:
                httpd.shutdown()
                httpd.server_close()

    def test_validation_rejects_empty_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = ChronosMemory(os.path.join(tmp, "val.db"))
            with self.assertRaises(ValueError):
                m.remember_fact("", "pred", "obj")
            r = m.remember_fact("sub", "pred", "obj")
            bad_edit = m.edit_fact(r["id"], obj="   ")
            self.assertFalse(bad_edit["ok"])

    def test_well_known_ai_catalog_and_mcp_server_card(self):
        with tempfile.TemporaryDirectory() as tmp:
            mem = ChronosMemory(os.path.join(tmp, "catalog.db"))
            httpd = ThreadingHTTPServer(("127.0.0.1", 0), web_ui.make_handler(mem))
            port = httpd.server_address[1]
            t = threading.Thread(target=httpd.serve_forever, daemon=True)
            t.start()
            try:
                base = f"http://127.0.0.1:{port}"
                with urllib.request.urlopen(f"{base}/.well-known/ai-catalog.json", timeout=5) as r:
                    self.assertEqual(r.status, 200)
                    self.assertEqual(r.headers.get("Access-Control-Allow-Origin"), "*")
                    cat = json.loads(r.read().decode("utf-8"))
                self.assertEqual(cat["specVersion"], "1.0")
                self.assertEqual(cat["host"]["displayName"], "ChronosMind")
                self.assertEqual(len(cat["entries"]), 1)
                entry = cat["entries"][0]
                self.assertEqual(entry["type"], "application/mcp-server-card+json")
                self.assertTrue(entry["url"].endswith("/.well-known/mcp/server-card.json"))

                with urllib.request.urlopen(f"{base}/.well-known/mcp/server-card.json", timeout=5) as r:
                    self.assertEqual(r.status, 200)
                    self.assertEqual(r.headers.get("Access-Control-Allow-Origin"), "*")
                    card = json.loads(r.read().decode("utf-8"))
                self.assertEqual(card["name"], "io.github.oriesmith152-ops/chronosmind")
                self.assertEqual(card["transport"]["type"], "stdio")
                self.assertEqual(len(card["tools"]), 6)
                self.assertIn("chronos_recall", card["tools"])
                self.assertEqual(card["repository"]["url"], "https://github.com/oriesmith152-ops/chronosmind")
            finally:
                httpd.shutdown()
                httpd.server_close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
