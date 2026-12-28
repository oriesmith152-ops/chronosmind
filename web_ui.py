#!/usr/bin/env python3
"""ChronosMind Interactive Web UI — Visualize, Edit, Export & Time-Travel your Bi-Temporal Memory Graph."""
from __future__ import annotations
import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from memory_engine import ChronosMemory, default_db_path

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "checkout_config.json")


def load_pricing_config() -> dict:
    default = {
        "pro_early_bird_usd": "$39",
        "pro_regular_usd": "$49",
        "pro_early_bird_cny": "¥129",
        "pro_regular_cny": "¥169",
        "bundle_usd": "$59",
        "bundle_cny": "¥199",
        "support_email": "oriesmith152@gmail.com",
        "github_repo_url": "https://github.com/oriesmith152-ops/chronosmind",
    }
    if os.path.isfile(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                default.update(json.load(f))
        except Exception:
            pass
    return default


HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>ChronosMind — Local-First Bi-Temporal Agentic Memory Graph</title>
<style>
  :root { --bg:#070b18; --card:#10172b; --border:#212f55; --text:#edf2ff; --muted:#94a3b8; --violet:#8b5cf6; --cyan:#22d3ee; --green:#10b981; --amber:#f59e0b; --red:#ef4444; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","SF Pro Display",sans-serif; background:radial-gradient(circle at 80% 0%,#1e1b4b,#070b18 55%); color:var(--text); }
  .wrap { max-width:1240px; margin:0 auto; padding:22px 20px 64px; }
  .head { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:18px; }
  .head h1 { margin:0; font-size:24px; }
  .head p { margin:4px 0 0; color:var(--muted); font-size:13px; }
  .grid2 { display:grid; grid-template-columns:1.25fr 1fr; gap:16px; }
  @media (max-width:900px) { .grid2 { grid-template-columns:1fr; } }
  .card { background:var(--card); border:1px solid var(--border); border-radius:14px; padding:16px; margin-bottom:16px; }
  .card h2 { margin:0 0 10px; font-size:15.5px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; }
  .btn { background:linear-gradient(135deg,#7c3aed,#2563eb); color:#fff; border:none; border-radius:9px; padding:8px 13px; font-weight:600; cursor:pointer; font-size:12.5px; text-decoration:none; display:inline-flex; align-items:center; gap:5px; }
  .btn-ghost { background:#131f3d; border:1px solid var(--border); }
  .btn-danger { background:#3b111a; border:1px solid #7f1d1d; color:#fca5a5; }
  .btn-sm { padding:4px 9px; font-size:11.5px; border-radius:7px; }
  input, textarea { background:#080d1c; color:var(--text); border:1px solid var(--border); border-radius:8px; padding:8px 10px; font-size:13px; width:100%; }
  .fact { background:#0a1124; border:1px solid #1d2a4e; border-radius:10px; padding:10px; margin-bottom:8px; font-size:12.5px; }
  .fact.sup { opacity:0.6; border-style:dashed; }
  .pill { display:inline-block; padding:2px 7px; border-radius:999px; font-size:10.5px; font-weight:700; }
  .active-p { background:rgba(16,185,129,.18); color:#34d399; }
  .sup-p { background:rgba(245,158,11,.18); color:#fbbf24; }
  pre { background:#060a15; border:1px solid #1c294a; border-radius:10px; padding:12px; overflow:auto; font-size:12px; line-height:1.5; color:#a5f3fc; white-space:pre-wrap; }
  svg { width:100%; height:360px; background:#060a15; border-radius:12px; border:1px solid #1c294a; }
  .bar { display:flex; gap:8px; flex-wrap:wrap; align-items:center; }
</style>
</head>
<body>
<div class="wrap">
  <div class="head">
    <div>
      <h1>🧠 ChronosMind <span style="font-size:12px;color:#a78bfa">Local-First Bi-Temporal Agentic Memory + MCP Server</span></h1>
      <p>双时间轴本地主权记忆图谱 · SQLite FTS5 中英文 BM25 精准召回 · 自动覆写过时决策 · 跨 Agent 零上传共享</p>
    </div>
    <div class="bar">
      <span id="statLine" style="font-size:12.5px;color:#22d3ee;font-weight:700"></span>
      <button class="btn btn-ghost" onclick="loadDemo()">🧪 加载脱敏示例数据</button>
      <a class="btn btn-ghost" href="/api/export?format=json&download=1">⬇️ 导出 JSON</a>
      <a class="btn btn-ghost" href="/api/export?format=markdown&download=1">⬇️ 导出 MD</a>
      <label class="btn btn-ghost" style="cursor:pointer">⬆️ 导入 JSON<input type="file" accept=".json,application/json" style="display:none" onchange="importJsonFile(this)" /></label>
    </div>
  </div>

  <div class="grid2">
    <div>
      <div class="card">
        <h2>
          <span>🕸️ 动态知识图谱 &amp; 时间旅行器</span>
          <span style="font-size:12px;color:#a78bfa">查看日期：<strong id="dateLabel">当前最新</strong></span>
        </h2>
        <div style="display:flex;gap:10px;align-items:center;margin-bottom:10px">
          <span id="minDateLbl" style="font-size:11.5px;color:var(--muted)">—</span>
          <input type="range" id="timeSlider" min="0" max="0" value="0" oninput="onSlide(this.value)" />
          <span id="maxDateLbl" style="font-size:11.5px;color:var(--muted)">—</span>
        </div>
        <svg id="graphSvg" viewBox="0 0 640 360"></svg>
      </div>

      <div class="card">
        <h2>⏳ 双时间轴记忆记录（绿色 = 当前生效 · 虚线 = 已自动替代 SUPERSEDED）</h2>
        <div id="timelineBox"></div>
      </div>
    </div>

    <div>
      <div class="card">
        <h2>⚡ FTS5 BM25 跨 Agent 记忆召回测试 <span style="font-size:11px;color:#34d399">SQLite FTS5 中英文</span></h2>
        <div style="display:flex;gap:8px;margin-bottom:10px">
          <input id="recallQ" value="" placeholder="输入中英文关键词（如：数据库 部署 PostgreSQL pytest）..." />
          <button class="btn" onclick="runRecall()">召回</button>
        </div>
        <pre id="recallOut">输入任意中英文关键词，体验 SQLite FTS5 BM25 + Ebbinghaus 衰减精准召回...</pre>
      </div>

      <div class="card">
        <h2>✍️ 写入 / 覆写记忆（同主语 + 谓语自动触发 SUPERSEDED）</h2>
        <div style="display:grid;gap:8px">
          <input id="fSub" placeholder="主语（例如：project:atlas-api 或 dev:alex）" />
          <input id="fPred" placeholder="属性/关系（例如：primary_database 或 部署方案）" />
          <input id="fObj" placeholder="记忆值（例如：PostgreSQL 16 + pgvector）" />
          <input id="fEv" placeholder="可选依据（例如：压测后切换）" />
          <button class="btn" onclick="addFact()">写入 / 自动覆写</button>
        </div>
        <div id="writeMsg" style="font-size:12px;color:#34d399;margin-top:8px"></div>
      </div>

      <div class="card">
        <h2>🔌 一行命令接入任意 MCP Agent（Antigravity / Claude Code / Cursor）</h2>
        <pre>{
  "mcpServers": {
    "chronos-mind": {
      "command": "npx",
      "args": ["github:oriesmith152-ops/chronosmind", "mcp"]
    }
  }
}</pre>
        <div style="font-size:11.5px;color:var(--muted);line-height:1.6">
          100% 本地 SQLite 存储（默认 <code>~/.chronosmind/chronos.db</code>），零云端上传。<br/>
          定价：开源核心免费 · Pro 早鸟 $39 / ¥129（正式 $49 / ¥169）· MCPGuard + ChronosMind 组合包 $59 / ¥199
        </div>
      </div>
    </div>
  </div>
</div>

<script>
let timelineMeta = { min_date: '', max_date: '', span_days: 0, center_entity: '' };

function escHtml(s) {
  return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
function dateAt(minDateStr, offsetDays) {
  const base = new Date(minDateStr + 'T00:00:00Z');
  if (isNaN(base.getTime())) return minDateStr;
  return new Date(base.getTime() + offsetDays * 86400000).toISOString().slice(0, 10);
}

async function loadGraph(asOf = null, syncSlider = true) {
  const url = asOf ? '/api/graph?as_of=' + encodeURIComponent(asOf) : '/api/graph';
  const d = await (await fetch(url)).json();
  document.getElementById('statLine').textContent = `实体 ${d.stats.entities} · 活跃事实 ${d.stats.active_facts} · 已替代 ${d.stats.superseded_facts}`;
  if (syncSlider && d.timeline_bounds) {
    timelineMeta = d.timeline_bounds;
    const slider = document.getElementById('timeSlider');
    slider.min = 0;
    slider.max = timelineMeta.span_days || 0;
    slider.value = timelineMeta.span_days || 0;
    document.getElementById('minDateLbl').textContent = timelineMeta.min_date || '—';
    document.getElementById('maxDateLbl').textContent = timelineMeta.max_date || '—';
  }
  drawGraph(d.active_graph_facts || [], timelineMeta.center_entity || '');
  const box = document.getElementById('timelineBox');
  if (!d.timeline_facts || !d.timeline_facts.length) {
    box.innerHTML = '<div style="color:var(--muted);font-size:13px">当前记忆库为空。你可以直接写入新记忆、通过 MCP 客户端写入，或点击右上角「加载脱敏示例数据」。</div>';
    return;
  }
  box.innerHTML = d.timeline_facts.map(f => `
    <div class="fact ${f.valid_until ? 'sup' : ''}">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap">
        <div>
          <span class="pill ${f.valid_until ? 'sup-p' : 'active-p'}">${f.valid_until ? 'SUPERSEDED → ' + escHtml(f.valid_until.slice(0,10)) : 'ACTIVE · ' + escHtml(f.valid_from.slice(0,10))}</span>
          <span style="color:var(--muted);font-size:11px;margin-left:6px">#${f.id} · ${escHtml(f.source)}</span>
        </div>
        <div class="bar">
          <button class="btn btn-ghost btn-sm" onclick="editFactPrompt(${f.id}, ${JSON.stringify(f.object).replace(/"/g,'&quot;')}, ${JSON.stringify(f.evidence || '').replace(/"/g,'&quot;')})">编辑</button>
          <button class="btn btn-danger btn-sm" onclick="deleteFact(${f.id})">删除</button>
        </div>
      </div>
      <div style="margin-top:6px"><strong>${escHtml(f.subject)}</strong> <span style="color:#a78bfa">─ ${escHtml(f.predicate)} ─▶</span> <code>${escHtml(f.object)}</code></div>
      ${f.evidence ? `<div style="color:var(--muted);font-size:11.5px;margin-top:3px">依据：${escHtml(f.evidence)}</div>` : ''}
    </div>
  `).join('');
}

function drawGraph(facts, centerEntity) {
  const svg = document.getElementById('graphSvg');
  if (!facts.length) {
    svg.innerHTML = '<text x="320" y="185" text-anchor="middle" fill="#64748b" font-size="14">No active facts at selected timestamp</text>';
    return;
  }
  const nodes = new Map();
  facts.forEach(f => {
    if (!nodes.has(f.subject)) nodes.set(f.subject, {id:f.subject, role:'sub'});
    const shortObj = f.object.length > 18 ? f.object.slice(0,18) + '…' : f.object;
    if (!nodes.has(shortObj)) nodes.set(shortObj, {id:shortObj, role:'obj'});
  });
  const list = Array.from(nodes.values());
  const centerId = centerEntity && nodes.has(centerEntity) ? centerEntity : list[0].id;
  const cx = 320, cy = 180;
  list.forEach((n, i) => {
    if (n.id === centerId) { n.x = cx; n.y = cy; }
    else {
      const a = (i / Math.max(list.length, 1)) * Math.PI * 2;
      const r = n.role === 'sub' ? 95 : 152;
      n.x = cx + Math.cos(a) * r * 1.42;
      n.y = cy + Math.sin(a) * r * 0.84;
    }
  });
  let out = '';
  facts.forEach(f => {
    const a = nodes.get(f.subject);
    const shortObj = f.object.length > 18 ? f.object.slice(0,18) + '…' : f.object;
    const b = nodes.get(shortObj);
    if (a && b) out += `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="#334155" stroke-width="1.4" />`;
  });
  list.forEach(n => {
    const fill = n.id === centerId ? '#7c3aed' : (n.role === 'sub' ? '#0284c7' : '#0f766e');
    const r = n.id === centerId ? 20 : (n.role === 'sub' ? 13 : 9);
    out += `<g><circle cx="${n.x}" cy="${n.y}" r="${r}" fill="${fill}" stroke="#e2e8f0" stroke-width="1.2"/>`
         + `<text x="${n.x}" y="${n.y + r + 12}" text-anchor="middle" fill="#cbd5e1" font-size="10">${escHtml(n.id)}</text></g>`;
  });
  svg.innerHTML = out;
}

function onSlide(v) {
  const num = Number(v);
  if (num >= (timelineMeta.span_days || 0)) {
    document.getElementById('dateLabel').textContent = '当前最新';
    loadGraph(null, false);
  } else {
    const ds = dateAt(timelineMeta.min_date, num);
    document.getElementById('dateLabel').textContent = ds + ' 历史认知切片';
    loadGraph(ds, false);
  }
}

async function runRecall() {
  const q = document.getElementById('recallQ').value;
  const d = await (await fetch('/api/recall?q=' + encodeURIComponent(q))).json();
  document.getElementById('recallOut').textContent = `${d.packet}\n\n[引擎: ${d.search_engine} · 估算体积: ~${d.est_tokens} tokens · 命中 ${d.count} 条活跃记忆]`;
}

async function addFact() {
  const payload = {
    subject: document.getElementById('fSub').value.trim(),
    predicate: document.getElementById('fPred').value.trim(),
    object: document.getElementById('fObj').value.trim(),
    evidence: document.getElementById('fEv').value.trim(),
  };
  if (!payload.subject || !payload.predicate || !payload.object) return;
  const res = await (await fetch('/api/remember', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)})).json();
  document.getElementById('writeMsg').textContent = `✅ 动作: ${res.action} (id=${res.id}, 自动替代旧记忆=${res.superseded_ids.length})`;
  document.getElementById('fObj').value = '';
  document.getElementById('fEv').value = '';
  loadGraph(null, true);
}

async function editFactPrompt(id, oldObj, oldEv) {
  const nextObj = prompt('修改记忆值 (object):', oldObj);
  if (nextObj === null || !nextObj.trim()) return;
  const nextEv = prompt('修改依据 (evidence，可留空):', oldEv);
  const res = await (await fetch('/api/edit', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({fact_id:id, object:nextObj.trim(), evidence:nextEv === null ? oldEv : nextEv.trim()})
  })).json();
  document.getElementById('writeMsg').textContent = res.ok ? `✅ 已更新记忆 #${id}` : `❌ ${res.error}`;
  loadGraph(null, true);
}

async function deleteFact(id) {
  if (!confirm(`确认删除记忆 #${id}？`)) return;
  const res = await (await fetch('/api/delete', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({fact_id:id})
  })).json();
  document.getElementById('writeMsg').textContent = res.ok ? `🗑️ 已删除记忆 #${id}` : `❌ ${res.error}`;
  loadGraph(null, true);
}

async function loadDemo() {
  const d = await (await fetch('/api/demo', {method:'POST'})).json();
  document.getElementById('writeMsg').textContent = `✅ 已加载 ${d.loaded} 条脱敏示例记忆`;
  loadGraph(null, true);
  runRecall();
}

async function importJsonFile(input) {
  const f = input.files && input.files[0];
  if (!f) return;
  const txt = await f.text();
  const res = await (await fetch('/api/import', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({payload:txt, mode:'merge'})
  })).json();
  document.getElementById('writeMsg').textContent = res.ok ? `✅ 导入完成：新增 ${res.imported} 条，跳过重复 ${res.skipped} 条` : `❌ ${res.error}`;
  input.value = '';
  loadGraph(null, true);
}

loadGraph(null, true);
</script>
</body>
</html>"""


def make_handler(mem: ChronosMemory):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code, body, ctype="application/json; charset=utf-8", extra_headers=None):
            raw = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(raw)))
            if extra_headers:
                for k, v in extra_headers.items():
                    self.send_header(k, v)
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, fmt, *args):
            pass

        def do_GET(self):
            u = urlparse(self.path)
            qs = parse_qs(u.query)
            if u.path == "/":
                self._send(200, HTML, "text/html; charset=utf-8")
            elif u.path == "/api/health":
                self._send(200, json.dumps({"ok": True, "service": "chronos-mind", "version": "1.0.0"}))
            elif u.path == "/api/config":
                self._send(200, json.dumps(load_pricing_config(), ensure_ascii=False))
            elif u.path == "/api/graph":
                as_of = qs.get("as_of", [None])[0]
                self._send(200, json.dumps(mem.graph_snapshot(as_of), ensure_ascii=False))
            elif u.path == "/api/recall":
                q = qs.get("q", [""])[0]
                limit = int(qs.get("limit", ["8"])[0] or 8)
                self._send(200, json.dumps(mem.recall_context(q, limit=limit), ensure_ascii=False))
            elif u.path == "/api/export":
                fmt = qs.get("format", ["json"])[0].lower()
                inc = qs.get("include_superseded", ["1"])[0] != "0"
                out = mem.export_facts(fmt=fmt, include_superseded=inc)
                ctype = "text/markdown; charset=utf-8" if fmt == "markdown" else "application/json; charset=utf-8"
                headers = {}
                if qs.get("download", ["0"])[0] == "1":
                    ext = "md" if fmt == "markdown" else "json"
                    headers["Content-Disposition"] = f'attachment; filename="chronosmind-export.{ext}"'
                self._send(200, out, ctype, extra_headers=headers)
            else:
                self._send(404, json.dumps({"error": "not found"}))

        def do_POST(self):
            u = urlparse(self.path)
            n = int(self.headers.get("Content-Length", "0"))
            d = json.loads(self.rfile.read(n).decode("utf-8") or "{}") if n else {}
            if u.path == "/api/remember":
                try:
                    res = mem.remember_fact(
                        d["subject"],
                        d["predicate"],
                        d["object"],
                        valid_from=d.get("valid_from"),
                        importance=float(d.get("importance", 0.85)),
                        source="web",
                        evidence=d.get("evidence", ""),
                    )
                    self._send(200, json.dumps(res, ensure_ascii=False))
                except Exception as e:
                    self._send(400, json.dumps({"ok": False, "error": str(e)}))
            elif u.path == "/api/edit":
                res = mem.edit_fact(
                    d["fact_id"],
                    subject=d.get("subject"),
                    predicate=d.get("predicate"),
                    obj=d.get("object"),
                    importance=d.get("importance"),
                    evidence=d.get("evidence"),
                )
                self._send(200 if res.get("ok") else 404, json.dumps(res, ensure_ascii=False))
            elif u.path == "/api/delete":
                res = mem.delete_fact(d["fact_id"])
                self._send(200 if res.get("ok") else 404, json.dumps(res, ensure_ascii=False))
            elif u.path == "/api/import":
                try:
                    res = mem.import_facts(d.get("payload", {}), mode=d.get("mode", "merge"))
                    self._send(200, json.dumps(res, ensure_ascii=False))
                except Exception as e:
                    self._send(400, json.dumps({"ok": False, "error": str(e)}))
            elif u.path == "/api/demo":
                cnt = mem.load_demo_dataset()
                self._send(200, json.dumps({"ok": True, "loaded": cnt}))
            else:
                self._send(404, json.dumps({"error": "not found"}))

    return Handler


def run_web_server(host: str = "127.0.0.1", port: int = 8795, db_path: str | None = None, load_demo: bool = False):
    mem = ChronosMemory(db_path or default_db_path())
    if load_demo and mem.graph_snapshot()["stats"]["active_facts"] == 0:
        mem.load_demo_dataset()
    srv = ThreadingHTTPServer((host, port), make_handler(mem))
    print(f"ChronosMind Web UI listening on http://{host}:{port} (db={mem.db_path})")
    srv.serve_forever()


def main(argv=None):
    ap = argparse.ArgumentParser(description="ChronosMind Web UI Server")
    ap.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8795")))
    ap.add_argument("--db", default=None)
    ap.add_argument("--demo", action="store_true", help="Preload anonymized sample dataset if DB is empty")
    args = ap.parse_args(argv)
    run_web_server(host=args.host, port=args.port, db_path=args.db, load_demo=args.demo)


if __name__ == "__main__":
    main()
