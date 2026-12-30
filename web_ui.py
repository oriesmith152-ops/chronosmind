#!/usr/bin/env python3
"""ChronosMind Bilingual Landing Page, Interactive Time-Travel Graph & Legal Routes."""
from __future__ import annotations
import argparse
import html
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from memory_engine import ChronosMemory, default_db_path

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "checkout_config.json")
LIMITATIONS_PATH = os.path.join(BASE_DIR, "KNOWN_LIMITATIONS.md")
BENCHMARK_PATH = os.path.join(BASE_DIR, "BENCHMARK_REPORT.md")


def load_pricing_config() -> dict:
    default = {
        "domain": "https://chronosmind-production.up.railway.app",
        "github_repo_url": "https://github.com/oriesmith152-ops/chronosmind",
        "support_email": "oriesmith152@gmail.com",
        "install_command": "npx github:oriesmith152-ops/chronosmind install --client antigravity",
        "uvx_install_command": "uvx --from git+https://github.com/oriesmith152-ops/chronosmind chronosmind install --client antigravity",
        "pro_checkout_url": "[PRO_CHECKOUT_URL]",
        "cn_pro_checkout_url": "https://afdian.com/item/73dfe0d0029b11f29fbb525400c8052f",
        "combo_checkout_url": "[COMBO_CHECKOUT_URL]",
        "cn_combo_checkout_url": "https://afdian.com/item/7f984796029b11f2b71252540083324c",
        "pro_price_usd": "$39 early bird, then $49 one-time",
        "pro_price_cny": "早鸟 ¥129（正式价 ¥169 买断）",
        "combo_price_usd": "$59 one-time (MCPGuard Pro + ChronosMind Pro)",
        "combo_price_cny": "¥199 组合包（MCPGuard Pro + ChronosMind Pro）",
        "early_bird_deadline": "[EARLY_BIRD_DEADLINE]",
    }
    if os.path.isfile(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                default.update(json.load(f))
        except Exception:
            pass
    # Allow Railway env var overrides without committing secrets or editing code
    env_map = {
        "CHRONOS_PRO_CHECKOUT_URL": "pro_checkout_url",
        "CHRONOS_CN_PRO_CHECKOUT_URL": "cn_pro_checkout_url",
        "CHRONOS_COMBO_CHECKOUT_URL": "combo_checkout_url",
        "CHRONOS_CN_COMBO_CHECKOUT_URL": "cn_combo_checkout_url",
        "CHRONOS_PUBLIC_URL": "domain",
    }
    for env_k, cfg_k in env_map.items():
        val = os.environ.get(env_k, "").strip()
        if val:
            default[cfg_k] = val
    return default


HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>ChronosMind — AI 工具会忘，ChronosMind 只记住现在仍然成立的事 | MCP 记忆与 Token 账单省税</title>
<meta name="description" content="ChronosMind 是 100% 本地零上传的双时间轴 AI 记忆图谱与原生 MCP Server：SQLite FTS5 中英文 BM25，自动淘汰过时决策与临时过期记忆，100 条跨工具压测 30/30 命中、均值仅 175 Token，大幅降低 MCP Token 账单。" />
<meta name="keywords" content="ChronosMind,MCP 记忆,双时间轴 AI 记忆,MCP安全审计,Token账单,Claude Code MCP,Cursor MCP,SQLite FTS5" />
<link rel="canonical" href="https://chronosmind-production.up.railway.app/" />
<meta property="og:type" content="website" />
<meta property="og:title" content="ChronosMind — AI 工具会忘，只记住现在仍然成立的事" />
<meta property="og:description" content="100 条记忆压测 30/30 跨工具精准命中、均值 175 Token、0 旧记忆/过期泄露。本地 SQLite 零上传，一行 npx 接入 Antigravity / Claude Code / Cursor。" />
<meta property="og:url" content="https://chronosmind-production.up.railway.app/" />
<meta property="og:image" content="https://chronosmind-production.up.railway.app/og-zh.png" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta property="og:image:alternate" content="https://chronosmind-production.up.railway.app/og-en.png" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="ChronosMind — Bi-Temporal Local AI Memory MCP" />
<meta name="twitter:description" content="AI tools forget. Remember only what is still true today. 100-memory cross-tool benchmark: 30/30 hits, 175 avg tokens, 0 stale/expired leaks." />
<meta name="twitter:image" content="https://chronosmind-production.up.railway.app/og-en.png" />
<style>
  :root {
    --bg: #f5f5f7;
    --surface: #ffffff;
    --glass: rgba(255, 255, 255, 0.70);
    --glass-strong: rgba(255, 255, 255, 0.85);
    --glass-border: rgba(255, 255, 255, 0.92);
    --hairline: #e5e5ea;
    --text: #1d1d1f;
    --muted: #86868b;
    --blue: #0066cc;
    --blue-hover: #0055b3;
    --r-sm: 12px;
    --r-md: 20px;
    --r-lg: 28px;
    --r-pill: 999px;
    --ease: cubic-bezier(0.22, 1, 0.36, 1);
    --shadow-glass: inset 0 1px 0 rgba(255, 255, 255, 0.96), inset 0 -1px 0 rgba(29, 29, 31, 0.04), 0 16px 40px rgba(29, 29, 31, 0.06), 0 2px 8px rgba(29, 29, 31, 0.03);
    --shadow-float: inset 0 1px 0 #ffffff, 0 24px 56px rgba(29, 29, 31, 0.09), 0 4px 12px rgba(29, 29, 31, 0.04);
  }
  * { box-sizing: border-box; }
  html { scroll-behavior: smooth; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "PingFang SC", "Helvetica Neue", sans-serif;
    background: var(--bg);
    color: var(--text);
    -webkit-font-smoothing: antialiased;
    overflow-x: hidden;
  }
  .ambient {
    position: fixed; inset: 0; z-index: -1; pointer-events: none;
    background:
      radial-gradient(62% 48% at 16% 8%, rgba(204, 224, 248, 0.56), transparent 68%),
      radial-gradient(54% 46% at 86% 14%, rgba(216, 226, 244, 0.52), transparent 66%),
      radial-gradient(56% 52% at 50% 82%, rgba(226, 232, 240, 0.46), transparent 70%),
      linear-gradient(180deg, #ffffff 0%, #f5f5f7 44%, #f5f5f7 100%);
    animation: ambientBreath 20s ease-in-out infinite alternate;
  }
  @keyframes ambientBreath {
    0% { transform: scale(1) translate3d(0, 0, 0); }
    100% { transform: scale(1.03) translate3d(0, -10px, 0); }
  }
  @keyframes glassRise {
    from { opacity: 0; transform: translateY(16px); }
    to { opacity: 1; transform: translateY(0); }
  }
  .nav-shell { position: sticky; top: 16px; z-index: 40; max-width: 1080px; margin: 16px auto 0; padding: 0 24px; }
  nav {
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;
    padding: 12px 20px;
    background: rgba(255, 255, 255, 0.72);
    backdrop-filter: saturate(180%) blur(24px);
    -webkit-backdrop-filter: saturate(180%) blur(24px);
    border: 1px solid var(--glass-border);
    border-radius: var(--r-pill);
    box-shadow: var(--shadow-glass);
  }
  .logo { display: flex; align-items: center; gap: 8px; font-weight: 700; font-size: 17px; letter-spacing: -0.02em; }
  .tag { background: rgba(29, 29, 31, 0.06); color: var(--muted); font-size: 11px; padding: 4px 10px; border-radius: var(--r-pill); font-weight: 600; }
  .wrap { max-width: 1080px; margin: 0 auto; padding: 0 24px 96px; }
  .screen { padding: 72px 0; animation: glassRise 0.7s var(--ease) both; }
  .screen + .screen { border-top: 1px solid var(--hairline); }
  .screen-head { text-align: center; max-width: 760px; margin: 0 auto 40px; }
  .eyebrow { color: var(--muted); font-size: 13px; font-weight: 600; letter-spacing: 0.02em; margin-bottom: 12px; }
  .hero-screen { padding: 80px 0 72px; text-align: center; }
  .hero-screen h1 {
    margin: 0 auto 16px; max-width: 860px;
    font-size: clamp(34px, 5vw, 54px); font-weight: 700; line-height: 1.10; letter-spacing: -0.036em; color: var(--text);
  }
  .hero-sub { margin: 0 auto 40px; max-width: 680px; color: var(--muted); font-size: 18px; line-height: 1.56; }
  .screen-head h2 { margin: 0 0 12px; font-size: clamp(28px, 3.8vw, 40px); font-weight: 700; line-height: 1.14; letter-spacing: -0.03em; color: var(--text); }
  .screen-head p { margin: 0; font-size: 17px; line-height: 1.56; color: var(--muted); }
  .card {
    background: var(--glass);
    backdrop-filter: saturate(180%) blur(24px);
    -webkit-backdrop-filter: saturate(180%) blur(24px);
    border: 1px solid var(--glass-border);
    border-radius: var(--r-lg);
    padding: 32px;
    box-shadow: var(--shadow-glass);
  }
  .hero-dock { max-width: 860px; margin: 0 auto; text-align: left; }
  .proof-bar { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin: 0 auto 16px; }
  @media (max-width: 860px) { .proof-bar { grid-template-columns: repeat(2, 1fr); } }
  @media (max-width: 520px) { .proof-bar { grid-template-columns: 1fr; } }
  .proof-item {
    background: var(--glass);
    backdrop-filter: saturate(180%) blur(20px);
    border: 1px solid var(--glass-border);
    border-radius: var(--r-md);
    padding: 24px 20px;
    font-size: 15px; font-weight: 600; line-height: 1.45; color: var(--text);
    box-shadow: var(--shadow-glass);
    transition: transform 0.36s var(--ease), box-shadow 0.36s var(--ease);
  }
  .proof-item:hover { transform: translateY(-2px); box-shadow: var(--shadow-float); }
  .proof-note { font-size: 13.5px; color: var(--muted); text-align: center; line-height: 1.65; max-width: 820px; margin: 0 auto; }
  .grid2 { display: grid; grid-template-columns: 1.22fr 1fr; gap: 24px; }
  @media (max-width: 920px) { .grid2 { grid-template-columns: 1fr; } }
  .sub-panel { background: rgba(255, 255, 255, 0.78); border: 1px solid var(--hairline); border-radius: var(--r-md); padding: 20px; }
  .nav-link {
    background: transparent; border: none; color: var(--text); font-size: 13px; font-weight: 500;
    padding: 8px 12px; border-radius: var(--r-pill); text-decoration: none; cursor: pointer;
    transition: background 0.22s ease, color 0.22s ease;
  }
  .nav-link:hover { background: rgba(29, 29, 31, 0.05); color: var(--blue); text-decoration: none; }
  .btn {
    background: var(--blue); color: #ffffff; border: 1px solid rgba(255, 255, 255, 0.24);
    border-radius: var(--r-pill); padding: 10px 18px; font-weight: 600; cursor: pointer; font-size: 13.5px;
    text-decoration: none; display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.28), 0 6px 16px rgba(0, 102, 204, 0.18);
    transition: transform 0.32s var(--ease), background 0.22s ease, box-shadow 0.32s var(--ease);
  }
  .btn:hover { background: var(--blue-hover); transform: translateY(-1px); text-decoration: none; }
  .btn:active { transform: scale(0.98); }
  .btn-pro { background: var(--blue); }
  .btn-ghost {
    background: rgba(255, 255, 255, 0.80); color: var(--text); border: 1px solid rgba(29, 29, 31, 0.10);
    box-shadow: inset 0 1px 0 #ffffff, 0 2px 6px rgba(29, 29, 31, 0.04);
  }
  .btn-ghost:hover { background: #ffffff; color: var(--blue); }
  .btn-danger { background: rgba(255, 59, 48, 0.10); border: none; color: #c81e1e; box-shadow: none; }
  .btn-danger:hover { background: rgba(255, 59, 48, 0.16); color: #991b1b; }
  .btn-sm { padding: 6px 12px; font-size: 12px; }
  input {
    background: rgba(255, 255, 255, 0.90); color: var(--text); border: 1px solid var(--hairline);
    border-radius: var(--r-sm); padding: 10px 14px; font-size: 13.5px; width: 100%; outline: none;
  }
  input:focus { border-color: var(--blue); box-shadow: 0 0 0 4px rgba(0, 102, 204, 0.12); background: #ffffff; }
  input[type=range] { padding: 0; border: none; background: transparent; accent-color: var(--blue); }
  .fact { background: rgba(255, 255, 255, 0.84); border: 1px solid var(--hairline); border-radius: var(--r-sm); padding: 12px 14px; margin-bottom: 10px; font-size: 13px; }
  .fact.sup { opacity: 0.62; border-style: dashed; }
  .pill { display: inline-block; padding: 3px 10px; border-radius: var(--r-pill); font-size: 11px; font-weight: 600; border: none; }
  .active-p { background: rgba(52, 199, 89, 0.14); color: #1b7f37; }
  .sup-p { background: rgba(29, 29, 31, 0.08); color: #515154; }
  pre {
    background: rgba(245, 245, 247, 0.92); border: 1px solid var(--hairline); border-radius: var(--r-sm);
    padding: 14px; overflow: auto; font-size: 12px; line-height: 1.55; color: var(--text); white-space: pre-wrap;
    font-family: ui-monospace, "SF Mono", Menlo, monospace;
  }
  code { background: rgba(29, 29, 31, 0.06); padding: 2px 6px; border-radius: 6px; font-family: ui-monospace, "SF Mono", Menlo, monospace; font-size: 12px; color: var(--text); }
  svg { width: 100%; height: 340px; background: rgba(255, 255, 255, 0.78); border-radius: var(--r-md); border: 1px solid var(--hairline); }
  .bar { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
  .pricing { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; align-items: stretch; }
  @media (max-width: 860px) { .pricing { grid-template-columns: 1fr; } }
  .tier {
    background: var(--glass);
    backdrop-filter: saturate(180%) blur(24px);
    -webkit-backdrop-filter: saturate(180%) blur(24px);
    border: 1px solid var(--glass-border);
    border-radius: var(--r-lg);
    padding: 28px 24px;
    display: flex; flex-direction: column; gap: 12px;
    box-shadow: var(--shadow-glass);
    transition: transform 0.36s var(--ease), box-shadow 0.36s var(--ease);
  }
  .tier:hover { transform: translateY(-3px); box-shadow: var(--shadow-float); }
  .tier.featured {
    background: var(--glass-strong);
    box-shadow: inset 0 1px 0 #ffffff, 0 24px 56px rgba(0, 102, 204, 0.10), 0 4px 12px rgba(29, 29, 31, 0.04);
  }
  .tier h3 { margin: 0; font-size: 20px; font-weight: 700; letter-spacing: -0.02em; display: flex; align-items: center; gap: 8px; }
  .price { font-size: 24px; font-weight: 700; letter-spacing: -0.025em; color: var(--text); }
  ul { margin: 4px 0 8px; padding-left: 18px; color: #424245; font-size: 14px; line-height: 1.7; flex: 1; }
  a { color: var(--blue); text-decoration: none; }
  a:hover { text-decoration: underline; }
  footer {
    margin-top: 40px; padding-top: 24px; border-top: 1px solid var(--hairline);
    display: flex; justify-content: space-between; flex-wrap: wrap; gap: 16px;
    font-size: 13px; color: var(--muted);
  }
  @media (prefers-reduced-motion: reduce) {
    .ambient, .screen { animation: none; }
    .btn, .tier, .proof-item { transition: none; }
  }
</style>
</head>
<body>
<div class="ambient" aria-hidden="true"></div>
<div class="nav-shell">
  <nav>
    <div class="logo">ChronosMind <span class="tag">v1.0</span> <span class="tag">100% LOCAL</span></div>
    <div style="display:flex;gap:4px;flex-wrap:wrap;align-items:center">
      <button class="nav-link" onclick="toggleLang()" id="langBtn">EN / 中文</button>
      <a class="nav-link" href="/benchmark" target="_blank">100 条复现报告</a>
      <a class="nav-link" href="/limitations" target="_blank">Known Limitations</a>
      <a class="nav-link" id="ghLink" href="https://github.com/oriesmith152-ops/chronosmind" target="_blank">GitHub</a>
      <a class="btn btn-pro" href="#pricing" data-i18n="navPro" style="padding:8px 16px;font-size:13px">Pro 早鸟 $39 / ¥129</a>
    </div>
  </nav>
</div>

<div class="wrap">
  <section class="hero-screen">
    <div class="eyebrow" data-i18n="eyebrow">本地主权双时间轴 AI 记忆图谱 · 原生 MCP Server（Antigravity / Claude Code / Cursor / Codex）</div>
    <h1 data-i18n="h1">AI 工具会忘，ChronosMind 只记住现在仍然成立的事</h1>
    <p class="hero-sub" data-i18n="sub">把你的架构决策、技术栈偏好与避坑铁律存进本地 SQLite + FTS5 双时间轴图谱。旧方案变更时自动标为 SUPERSEDED，新对话跨工具召回只返回当前仍然成立的结论——100% 本地存储，零云端上传。</p>

    <div class="card hero-dock" style="padding:24px 28px">
      <div style="font-size:13px;font-weight:600;color:var(--text);margin-bottom:10px" data-i18n="cliTitle">免费一行命令零 clone 接入（本地 SQLite 零上传）</div>
      <div class="bar">
        <code id="installCmdBox" style="flex:1;min-width:260px;padding:10px 14px;font-size:12.5px;background:#ffffff;border:1px solid var(--hairline)">npx github:oriesmith152-ops/chronosmind install --client antigravity</code>
        <button class="btn btn-ghost" id="copyInstallBtn" onclick="copyInstallCmd()" data-i18n="copyBtn">复制命令</button>
        <a class="btn" href="#sandbox" data-i18n="tryBtn">体验在线时间旅行 Demo ↓</a>
      </div>
      <div style="margin-top:10px;font-size:12px;color:var(--muted);line-height:1.65">
        <span data-i18n="uvxLbl">Python (uvx 零 clone)：</span><code id="uvxCmdBox">uvx --from git+https://github.com/oriesmith152-ops/chronosmind chronosmind install --client antigravity</code> ·
        <span data-i18n="cloneLbl">传统 clone：</span><code>git clone https://github.com/oriesmith152-ops/chronosmind.git &amp;&amp; cd chronosmind &amp;&amp; python3 cli.py web --demo</code>
      </div>
    </div>
  </section>

  <section class="screen">
    <div class="screen-head">
      <div class="eyebrow">Reproducible Benchmark</div>
      <h2>100 memories. 30/30 cross-tool hits. Zero stale leaks.</h2>
      <p>
        <span data-i18n="pNote">以上为本机真实双客户端（Antigravity 与 Claude Code）100 条压测结果（覆盖冲突、改名、改价、改路径、临时过期 5 类高难演化），可本地执行 <code>python3 cli.py benchmark</code> 复现。</span>
        <a href="/benchmark" target="_blank" style="font-weight:600;margin-left:6px" data-i18n="benchLink">查看完整 100 条公开复现报告（/benchmark）→</a>
      </p>
    </div>
    <div class="proof-bar">
      <div class="proof-item" data-i18n="p1">100 条双语工程记忆（56 活跃 · 36 自动淘汰 · 8 临时过期）</div>
      <div class="proof-item" data-i18n="p2">30 / 30 跨工具精准命中（Antigravity → Claude Code）</div>
      <div class="proof-item" data-i18n="p3">均值召回 175 Token（60–294 tok · SQLite FTS5 BM25）</div>
      <div class="proof-item" data-i18n="p4">0 次错误召回 · 0 次旧记忆/过期泄露 · 时间旅行通过</div>
    </div>
  </section>

  <section class="screen" id="sandbox">
    <div class="screen-head">
      <div class="eyebrow">Interactive Time-Travel Workbench</div>
      <h2 data-i18n="sandboxTitle">在线互动沙盒：双时间轴图谱 · FTS5 中英文召回 · 自动覆写演示</h2>
      <p>Drag the timeline slider to inspect what your AI knew on any past date, or overwrite a decision to watch the old fact retire automatically.</p>
    </div>
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;margin-bottom:20px;padding-bottom:16px;border-bottom:1px solid var(--hairline)">
        <span id="statLine" style="font-size:13px;color:var(--muted);font-weight:600"></span>
        <div class="bar">
          <button class="btn btn-ghost btn-sm" onclick="loadDemo()" data-i18n="loadDemoBtn">加载脱敏示例</button>
          <a class="btn btn-ghost btn-sm" href="/api/export?format=json&download=1">导出 JSON</a>
          <a class="btn btn-ghost btn-sm" href="/api/export?format=markdown&download=1">导出 MD</a>
          <label class="btn btn-ghost btn-sm" style="cursor:pointer">导入 JSON<input type="file" accept=".json,application/json" style="display:none" onchange="importJsonFile(this)" /></label>
        </div>
      </div>
      <div class="grid2">
        <div>
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;font-size:13px">
            <strong data-i18n="graphTitle">动态知识图谱 &amp; 时间旅行器</strong>
            <span style="color:var(--muted)"><span data-i18n="dateLblPrefix">查看日期：</span><strong id="dateLabel" style="color:var(--text)">当前最新</strong></span>
          </div>
          <div style="display:flex;gap:12px;align-items:center;margin-bottom:12px">
            <span id="minDateLbl" style="font-size:12px;color:var(--muted)">—</span>
            <input type="range" id="timeSlider" min="0" max="0" value="0" oninput="onSlide(this.value)" />
            <span id="maxDateLbl" style="font-size:12px;color:var(--muted)">—</span>
          </div>
          <svg id="graphSvg" viewBox="0 0 640 340"></svg>
          <div style="margin-top:16px">
            <div style="font-size:13.5px;font-weight:600;margin-bottom:10px" data-i18n="timelineTitle">双时间轴记忆记录（绿色 = 当前生效 · 虚线 = SUPERSEDED 已自动淘汰）</div>
            <div id="timelineBox"></div>
          </div>
        </div>

        <div style="display:flex;flex-direction:column;gap:16px">
          <div class="sub-panel">
            <div style="font-weight:600;font-size:14.5px;margin-bottom:10px" data-i18n="recallTitle">FTS5 BM25 中英文召回测试（只返当前成立的结论）</div>
            <div style="display:flex;gap:8px;margin-bottom:10px">
              <input id="recallQ" value="代码审查 PostgreSQL" placeholder="输入中英文关键词（如：代码审查 部署 PostgreSQL）..." />
              <button class="btn" onclick="runRecall()" data-i18n="recallBtn" style="flex-shrink:0">召回</button>
            </div>
            <pre id="recallOut">点击「召回」查看 SQLite FTS5 BM25 精准召回结果...</pre>
          </div>

          <div class="sub-panel">
            <div style="font-weight:600;font-size:14.5px;margin-bottom:10px" data-i18n="writeTitle">写入 / 覆写记忆（同主语 + 谓语自动淘汰旧方案）</div>
            <div style="display:grid;gap:10px">
              <input id="fSub" placeholder="主语（如：project:atlas-api）" value="project:atlas-api" />
              <input id="fPred" placeholder="属性/关系（如：primary_database 或 部署方案）" value="primary_database" />
              <input id="fObj" placeholder="新方案（如：PostgreSQL 17 + Neon Branching）" />
              <input id="fEv" placeholder="可选依据（如：2026 Q2 架构升级）" />
              <button class="btn" onclick="addFact()" data-i18n="writeBtn">写入并自动淘汰旧值</button>
            </div>
            <div id="writeMsg" style="font-size:12.5px;color:#1b7f37;font-weight:600;margin-top:8px"></div>
          </div>
        </div>
      </div>
    </div>
  </section>

  <section class="screen" id="pricing">
    <div class="screen-head">
      <div class="eyebrow">Simple Buyout Pricing</div>
      <h2 data-i18n="priceTitle">定价 — 开源本地核心免费 · 个人 Pro 一次买断 · 组合包更划算</h2>
      <p>Own your local memory forever. Backed by a 7-day full refund policy.</p>
    </div>
    <div class="pricing">
      <div class="tier">
        <h3>Free Open Core</h3>
        <div class="price">$0 / ¥0</div>
        <ul>
          <li data-i18n="f1">本地双时间轴 SQLite + FTS5 中英文引擎（MIT 开源）</li>
          <li data-i18n="f2">6 个原生 MCP 工具，跨 Antigravity / Claude / Cursor 共享</li>
          <li data-i18n="f3">本地时间旅行 Web UI + 增删改与 JSON / Markdown 导入导出</li>
          <li data-i18n="f4">100% 本地运行，零云端上传</li>
        </ul>
        <a class="btn btn-ghost" href="https://github.com/oriesmith152-ops/chronosmind" target="_blank" id="freeGhBtn" data-i18n="freeBtn">前往 GitHub 免费使用 →</a>
      </div>

      <div class="tier featured">
        <h3>ChronosMind Pro <span class="tag">EARLY BIRD</span></h3>
        <div class="price" id="proUsdPrice">$39 early bird · $49 regular</div>
        <div id="proCnyPrice" style="font-size:13.5px;font-weight:600;color:var(--muted)">国内早鸟 ¥129（正式价 ¥169 买断）</div>
        <ul>
          <li data-i18n="pr1">包含 Free 全部能力 + 个人离线签名 Ed25519 买断授权</li>
          <li data-i18n="pr2">加密快照备份与跨设备迁移工作流</li>
          <li data-i18n="pr3">多客户端配置一键巡检与批量记忆归档</li>
          <li data-i18n="pr4">复用成熟收款发卡体系 · 7 天无理由全额退款</li>
        </ul>
        <a class="btn btn-pro" id="proBuyBtn" href="#pricing" target="_blank" data-i18n="proUsdBtn">Get Pro — $39 Early Bird (Dodo) →</a>
        <a class="btn btn-ghost" id="cnProBuyBtn" href="https://afdian.com/item/73dfe0d0029b11f29fbb525400c8052f" target="_blank" data-i18n="proCnyBtn">国内爱发电早鸟 ¥129（正式 ¥169）→</a>
      </div>

      <div class="tier">
        <h3>MCPGuard + ChronosMind <span class="tag">COMBO</span></h3>
        <div class="price" id="comboUsdPrice">$59 one-time</div>
        <div id="comboCnyPrice" style="font-size:13.5px;font-weight:600;color:var(--muted)">国内组合包 ¥199（两款 Pro 一次买断）</div>
        <ul>
          <li data-i18n="cb1">同时解锁 MCPGuard Pro（跨 Agent 安全审计 + Rug-Pull 告警）</li>
          <li data-i18n="cb2">同时解锁 ChronosMind Pro（双时间轴跨工具持久记忆）</li>
          <li data-i18n="cb3">先审计第三方 MCP 安全性，再共享你的个人长期工程记忆</li>
          <li data-i18n="cb4">立省单买差价 · 同样享 7 天无理由全额退款</li>
        </ul>
        <a class="btn" id="comboBuyBtn" href="#pricing" target="_blank" data-i18n="comboUsdBtn">Get Combo Bundle — $59 (Dodo) →</a>
        <a class="btn btn-ghost" id="cnComboBuyBtn" href="https://afdian.com/item/7f984796029b11f2b71252540083324c" target="_blank" data-i18n="comboCnyBtn">国内爱发电组合包 ¥199 →</a>
      </div>
    </div>
    <div class="card" style="margin-top:20px;padding:20px 24px;font-size:13.5px;color:#424245;line-height:1.65" data-i18n="refundNote">
      <strong style="color:var(--text)">交付与 7 天无理由退款：</strong>Pro 与组合包均为个人买断数字授权，复用现有 Dodo Payments（海外）/ 爱发电（国内）+ Brevo 交付体系，购买后 7 天内不满意可发邮件至 <a href="mailto:oriesmith152@gmail.com">oriesmith152@gmail.com</a> 原路全额退款。详情见 <a href="/refund">7 天退款政策</a> 与 <a href="/limitations">KNOWN_LIMITATIONS.md</a>。
    </div>
  </section>

  <footer>
    <div>ChronosMind · Remember only what is still true today.</div>
    <div style="display:flex;gap:16px;flex-wrap:wrap">
      <a href="/benchmark">Benchmark</a>
      <a href="/privacy">Privacy Policy</a>
      <a href="/terms">Terms of Service</a>
      <a href="/refund">7-Day Refund Policy</a>
      <a href="/limitations">KNOWN_LIMITATIONS.md</a>
      <a id="supportLink" href="mailto:oriesmith152@gmail.com">Support: <span id="supportEmailTxt">oriesmith152@gmail.com</span></a>
    </div>
  </footer>
</div>

<script>
let lang = 'zh';
let timelineMeta = { min_date: '', max_date: '', span_days: 0, center_entity: '' };

const COPY = {
  zh: {
    navPro:'Pro 早鸟 $39 / ¥129',
    eyebrow:'本地主权双时间轴 AI 记忆图谱 · 原生 MCP Server（Antigravity / Claude Code / Cursor / Codex）',
    h1:'AI 工具会忘，ChronosMind 只记住现在仍然成立的事',
    sub:'把你的架构决策、技术栈偏好与避坑铁律存进本地 SQLite + FTS5 双时间轴图谱。旧方案变更时自动标为 SUPERSEDED，新对话跨工具召回只返回当前仍然成立的结论——100% 本地存储，零云端上传。',
    cliTitle:'⚡ 免费一行命令零 clone 接入（本地 SQLite 零上传）',
    copyBtn:'复制命令', tryBtn:'体验在线时间旅行 Demo ↓',
    uvxLbl:'Python (uvx 零 clone)：', cloneLbl:'传统 clone：',
    p1:'100 条双语工程记忆（56 活跃 · 36 自动淘汰 · 8 临时过期）',
    p2:'30 / 30 跨工具精准命中（Antigravity → Claude Code）',
    p3:'均值召回 175 Token（60–294 tok · SQLite FTS5 BM25）',
    p4:'0 次错误召回 · 0 次旧记忆/过期泄露 · 时间旅行通过',
    pNote:'以上为本机真实双客户端（Antigravity 与 Claude Code）100 条压测结果（覆盖冲突、改名、改价、改路径、临时过期 5 类高难演化），可本地执行 python3 cli.py benchmark 复现。',
    benchLink:'查看完整 100 条公开复现报告（/benchmark）→',
    sandboxTitle:'🧪 在线互动沙盒：双时间轴图谱 · FTS5 中英文召回 · 自动覆写演示',
    loadDemoBtn:'加载脱敏示例', graphTitle:'🕸️ 动态知识图谱 & 时间旅行器',
    dateLblPrefix:'查看日期：', timelineTitle:'⏳ 双时间轴记忆记录（绿色 = 当前生效 · 虚线 = SUPERSEDED 已自动淘汰）',
    recallTitle:'⚡ FTS5 BM25 中英文召回测试（只返当前成立的结论）', recallBtn:'召回',
    writeTitle:'✍️ 写入 / 覆写记忆（同主语 + 谓语自动淘汰旧方案）', writeBtn:'写入并自动淘汰旧值',
    priceTitle:'定价 — 开源本地核心免费 · 个人 Pro 一次买断 · 组合包更划算',
    f1:'本地双时间轴 SQLite + FTS5 中英文引擎（MIT 开源）',
    f2:'6 个原生 MCP 工具，跨 Antigravity / Claude / Cursor 共享',
    f3:'本地时间旅行 Web UI + 增删改与 JSON / Markdown 导入导出',
    f4:'100% 本地运行，零云端上传',
    freeBtn:'前往 GitHub 免费使用 →',
    pr1:'包含 Free 全部能力 + 个人离线签名 Ed25519 买断授权',
    pr2:'加密快照备份与跨设备迁移工作流',
    pr3:'多客户端配置一键巡检与批量记忆归档',
    pr4:'复用成熟收款发卡体系 · 7 天无理由全额退款',
    proUsdBtn:'海外早鸟 $39 买断（正式 $49）→',
    proCnyBtn:'国内爱发电早鸟 ¥129（正式 ¥169）→',
    cb1:'同时解锁 MCPGuard Pro（跨 Agent 安全审计 + Rug-Pull 告警）',
    cb2:'同时解锁 ChronosMind Pro（双时间轴跨工具持久记忆）',
    cb3:'先审计第三方 MCP 安全性，再共享你的个人长期工程记忆',
    cb4:'组合立省 · 同样享 7 天无理由全额退款',
    comboUsdBtn:'海外组合包 $59（Dodo）→',
    comboCnyBtn:'国内爱发电组合包 ¥199 →'
  },
  en: {
    navPro:'Pro Early Bird $39',
    eyebrow:'Local-First Bi-Temporal AI Memory Graph · Native MCP Server (Antigravity / Claude Code / Cursor / Codex)',
    h1:'AI tools forget. ChronosMind remembers only what is still true today.',
    sub:'Store architecture decisions, workflow preferences, and project rules in a local SQLite + FTS5 bi-temporal graph. When a decision changes, the old belief is automatically marked SUPERSEDED so new chats across any MCP client recall only current truth—100% local, zero cloud upload.',
    cliTitle:'⚡ Free one-line zero-clone install (100% local SQLite, zero upload)',
    copyBtn:'Copy command', tryBtn:'Try live Time-Travel Demo ↓',
    uvxLbl:'Python (uvx, zero clone): ', cloneLbl:'Or clone: ',
    p1:'100 memories tested (56 active · 36 superseded · 8 expired)',
    p2:'30 / 30 cross-tool recall hits (Antigravity → Claude Code)',
    p3:'175 avg recalled tokens (60–294 tok · SQLite FTS5 BM25)',
    p4:'0 wrong recalls · 0 stale/expired leaks · time-travel PASS',
    pNote:'Measured across real Antigravity + Claude Code MCP configs over 100 memories covering conflict, rename, price change, path change, and temporary TTL expiry. Reproduce locally with python3 cli.py benchmark.',
    benchLink:'Read full 100-memory benchmark report (/benchmark) →',
    sandboxTitle:'🧪 Interactive Sandbox: Bi-Temporal Graph · FTS5 Bilingual Recall · Supersession',
    loadDemoBtn:'Load Sample Data', graphTitle:'🕸️ Dynamic Knowledge Graph & Time-Traveler',
    dateLblPrefix:'Viewing date: ', timelineTitle:'⏳ Bi-Temporal Fact Timeline (Green = Active · Dashed = Auto-Superseded)',
    recallTitle:'⚡ FTS5 BM25 Recall Test (Current Truth Only)', recallBtn:'Recall',
    writeTitle:'✍️ Remember / Supersede Fact (Same subject + predicate auto-retires old value)', writeBtn:'Write & Supersede',
    priceTitle:'Pricing — Free Open Local Core · One-Time Indie Pro · Bundle Savings',
    f1:'Local bi-temporal SQLite + FTS5 bilingual engine (MIT open source)',
    f2:'6 native stdio MCP tools shared across Antigravity / Claude Code / Cursor',
    f3:'Local Time-Travel Web UI + CRUD + JSON / Markdown import & export',
    f4:'100% local sovereign storage, zero cloud upload',
    freeBtn:'Use Free on GitHub →',
    pr1:'Everything in Free + offline signed Ed25519 personal Pro license',
    pr2:'Encrypted snapshot backup & cross-device migration workflow',
    pr3:'Multi-client config check & batch memory archiving',
    pr4:'Backed by our 7-day full refund policy',
    proUsdBtn:'Get Pro — $39 Early Bird (reg. $49) →',
    proCnyBtn:'China Afdian Early Bird ¥129 (reg. ¥169) →',
    cb1:'Includes MCPGuard Pro (cross-agent MCP security + Rug-Pull alerts)',
    cb2:'Includes ChronosMind Pro (bi-temporal cross-tool persistent memory)',
    cb3:'Audit third-party MCP tools first, then share persistent memory safely',
    cb4:'Save with one bundle · 7-day full refund policy included',
    comboUsdBtn:'Get Combo Bundle — $59 →',
    comboCnyBtn:'China Afdian Combo Bundle ¥199 →'
  }
};

function renderLang() {
  const c = COPY[lang];
  document.querySelectorAll('[data-i18n]').forEach(el => {
    const k = el.getAttribute('data-i18n');
    if (c[k]) el.textContent = c[k];
  });
}
function toggleLang() { lang = lang === 'zh' ? 'en' : 'zh'; renderLang(); }
async function copyInstallCmd() {
  const txt = document.getElementById('installCmdBox').textContent.trim();
  try { await navigator.clipboard.writeText(txt); } catch (e) {}
  const btn = document.getElementById('copyInstallBtn');
  btn.textContent = lang === 'zh' ? '已复制 ✅' : 'Copied ✅';
  setTimeout(() => { btn.textContent = COPY[lang].copyBtn; }, 1800);
}
function escHtml(s) {
  return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
function dateAt(minDateStr, offsetDays) {
  const base = new Date(minDateStr + 'T00:00:00Z');
  if (isNaN(base.getTime())) return minDateStr;
  return new Date(base.getTime() + offsetDays * 86400000).toISOString().slice(0, 10);
}
function wireCheckoutLink(elId, url) {
  const el = document.getElementById(elId);
  if (!el) return;
  if (url && /^https?:\/\//.test(url)) {
    el.href = url;
  } else {
    el.href = 'mailto:oriesmith152@gmail.com?subject=' + encodeURIComponent('ChronosMind Early Bird Access (' + elId + ')');
  }
}

async function boot() {
  renderLang();
  try {
    const cfg = await (await fetch('/api/config')).json();
    if (cfg.github_repo_url) {
      document.getElementById('ghLink').href = cfg.github_repo_url;
      document.getElementById('freeGhBtn').href = cfg.github_repo_url;
    }
    if (cfg.install_command) document.getElementById('installCmdBox').textContent = cfg.install_command;
    if (cfg.uvx_install_command) document.getElementById('uvxCmdBox').textContent = cfg.uvx_install_command;
    if (cfg.support_email) {
      document.getElementById('supportLink').href = 'mailto:' + cfg.support_email;
      document.getElementById('supportEmailTxt').textContent = cfg.support_email;
    }
    wireCheckoutLink('proBuyBtn', cfg.pro_checkout_url);
    wireCheckoutLink('cnProBuyBtn', cfg.cn_pro_checkout_url);
    wireCheckoutLink('comboBuyBtn', cfg.combo_checkout_url);
    wireCheckoutLink('cnComboBuyBtn', cfg.cn_combo_checkout_url);
  } catch (e) {}
  await loadGraph(null, true);
  runRecall();
}

async function loadGraph(asOf = null, syncSlider = true) {
  const url = asOf ? '/api/graph?as_of=' + encodeURIComponent(asOf) : '/api/graph';
  const d = await (await fetch(url)).json();
  document.getElementById('statLine').textContent = `实体 ${d.stats.entities} · 活跃 ${d.stats.active_facts} · 已淘汰 ${d.stats.superseded_facts}`;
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
    box.innerHTML = '<div style="color:var(--muted);font-size:13px">当前记忆库为空，点击上方「加载脱敏示例」或直接写入一条新记忆。</div>';
    return;
  }
  box.innerHTML = d.timeline_facts.slice(0, 14).map(f => `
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
      <div style="margin-top:6px"><strong>${escHtml(f.subject)}</strong> <span style="color:#86868b">─ ${escHtml(f.predicate)} ─▶</span> <code>${escHtml(f.object)}</code></div>
      ${f.evidence ? `<div style="color:var(--muted);font-size:11.5px;margin-top:3px">依据：${escHtml(f.evidence)}</div>` : ''}
    </div>
  `).join('');
}

function drawGraph(facts, centerEntity) {
  const svg = document.getElementById('graphSvg');
  if (!facts.length) {
    svg.innerHTML = '<text x="320" y="175" text-anchor="middle" fill="#86868b" font-size="14">No active facts at selected timestamp</text>';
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
  const cx = 320, cy = 170;
  list.forEach((n, i) => {
    if (n.id === centerId) { n.x = cx; n.y = cy; }
    else {
      const a = (i / Math.max(list.length, 1)) * Math.PI * 2;
      const r = n.role === 'sub' ? 92 : 148;
      n.x = cx + Math.cos(a) * r * 1.42;
      n.y = cy + Math.sin(a) * r * 0.82;
    }
  });
  let out = '';
  facts.forEach(f => {
    const a = nodes.get(f.subject);
    const shortObj = f.object.length > 18 ? f.object.slice(0,18) + '…' : f.object;
    const b = nodes.get(shortObj);
    if (a && b) out += `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="#d2d2d7" stroke-width="1.4" />`;
  });
  list.forEach(n => {
    const fill = n.id === centerId ? '#0066cc' : (n.role === 'sub' ? '#1d1d1f' : '#86868b');
    const r = n.id === centerId ? 18 : (n.role === 'sub' ? 12 : 8);
    out += `<g><circle cx="${n.x}" cy="${n.y}" r="${r}" fill="${fill}" stroke="#ffffff" stroke-width="2"/>`
         + `<text x="${n.x}" y="${n.y + r + 14}" text-anchor="middle" fill="#1d1d1f" font-size="10.5" font-weight="500">${escHtml(n.id)}</text></g>`;
  });
  svg.innerHTML = out;
}

function onSlide(v) {
  const num = Number(v);
  if (num >= (timelineMeta.span_days || 0)) {
    document.getElementById('dateLabel').textContent = lang === 'zh' ? '当前最新' : 'Latest';
    loadGraph(null, false);
  } else {
    const ds = dateAt(timelineMeta.min_date, num);
    document.getElementById('dateLabel').textContent = ds;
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
  document.getElementById('writeMsg').textContent = `✅ 动作: ${res.action} (id=${res.id}, 自动淘汰旧记忆=${res.superseded_ids.length})`;
  document.getElementById('fObj').value = '';
  document.getElementById('fEv').value = '';
  loadGraph(null, true);
}
async function editFactPrompt(id, oldObj, oldEv) {
  const nextObj = prompt('修改记忆值 (object):', oldObj);
  if (nextObj === null || !nextObj.trim()) return;
  const nextEv = prompt('修改依据 (evidence):', oldEv);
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

boot();
</script>
</body>
</html>"""


def _render_legal_page(title: str, inner_html: str, support_email: str) -> str:
    se = html.escape(support_email, quote=True)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} — ChronosMind</title>
<style>body{{margin:0;background:radial-gradient(60% 45% at 18% 0%,rgba(204,224,248,.48),transparent 70%),#f5f5f7;font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","PingFang SC","Helvetica Neue",sans-serif;line-height:1.7;color:#1d1d1f;-webkit-font-smoothing:antialiased}}.wrap{{max-width:860px;margin:48px auto;padding:0 24px}}.card{{background:rgba(255,255,255,.76);backdrop-filter:saturate(180%) blur(24px);-webkit-backdrop-filter:saturate(180%) blur(24px);border:1px solid rgba(255,255,255,.92);border-radius:24px;padding:40px;box-shadow:inset 0 1px 0 #fff,0 16px 40px rgba(29,29,31,.06)}}h1{{margin-top:0;letter-spacing:-0.03em}}h2{{margin-top:28px;letter-spacing:-0.02em}}p,li{{color:#424245}}code{{background:rgba(29,29,31,.06);padding:2px 6px;border-radius:6px;font-family:ui-monospace,"SF Mono",Menlo,monospace;font-size:12.5px}}a{{color:#0066cc;text-decoration:none}}pre{{background:rgba(245,245,247,.92);border:1px solid #e5e5ea;padding:16px;border-radius:14px;overflow:auto;font-family:ui-monospace,"SF Mono",Menlo,monospace;font-size:12.5px;color:#1d1d1f}}hr{{border:none;border-top:1px solid #e5e5ea;margin:24px 0}}</style></head><body><div class="wrap"><div class="card">
{inner_html}
<hr><p><a href="/">← Back to ChronosMind</a> · <a href="/privacy">Privacy</a> · <a href="/terms">Terms</a> · <a href="/refund">7-Day Refund</a> · <a href="/limitations">Known Limitations</a> · Support: <a href="mailto:{se}">{se}</a></p>
</div></div></body></html>"""


def _build_ai_catalog(cfg: dict) -> dict:
    dom = cfg["domain"].rstrip("/")
    host = urlparse(dom).netloc or "chronosmind-production.up.railway.app"
    return {
        "specVersion": "1.0",
        "host": {
            "displayName": "ChronosMind",
            "identifier": f"did:web:{host}",
        },
        "entries": [
            {
                "identifier": f"urn:air:{host}:chronos-mind:mcp",
                "type": "application/mcp-server-card+json",
                "url": f"{dom}/.well-known/mcp/server-card.json",
                "displayName": "ChronosMind MCP Server",
                "description": (
                    "Local bi-temporal MCP memory server with SQLite FTS5 bilingual (EN/CJK) retrieval, "
                    "automatic superseding of outdated facts, TTL expiry, and cross-agent recall."
                ),
                "version": "1.0.0",
                "tags": ["mcp", "memory", "sqlite", "fts5", "bi-temporal", "knowledge-graph", "local-first"],
            }
        ],
    }


def _build_mcp_server_card(cfg: dict) -> dict:
    dom = cfg["domain"].rstrip("/")
    return {
        "$schema": "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json",
        "name": "io.github.oriesmith152-ops/chronosmind",
        "version": "1.0.0",
        "title": "ChronosMind — Bi-Temporal Local AI Memory MCP Server",
        "description": (
            "Local bi-temporal MCP memory server with SQLite FTS5 bilingual (EN/CJK) retrieval, "
            "automatic superseding of outdated facts (SUPERSEDED), TTL expiry (EXPIRED), and cross-agent recall "
            "(100-memory benchmark: 30/30 cross-tool hits, avg 175 tokens, 0 stale/expired leaks)."
        ),
        "websiteUrl": dom,
        "documentationUrl": f"{dom}/benchmark",
        "repository": {
            "url": cfg.get("github_repo_url", "https://github.com/oriesmith152-ops/chronosmind"),
            "source": "github",
        },
        "license": "MIT",
        "transport": {
            "type": "stdio",
            "command": "uvx",
            "args": ["--from", "git+https://github.com/oriesmith152-ops/chronosmind.git", "chronosmind-mcp"],
        },
        "installation": {
            "uvx": cfg.get("uvx_install_command", "uvx --from git+https://github.com/oriesmith152-ops/chronosmind chronosmind install --client antigravity"),
            "npx": cfg.get("install_command", "npx github:oriesmith152-ops/chronosmind install --client antigravity"),
        },
        "authentication": {
            "required": False,
            "type": "none",
        },
        "tools": [
            "chronos_remember",
            "chronos_recall",
            "chronos_time_travel",
            "chronos_edit",
            "chronos_delete",
            "chronos_export",
        ],
        "supportEmail": cfg.get("support_email", "oriesmith152@gmail.com"),
    }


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
            cfg = load_pricing_config()
            se = cfg["support_email"]
            if u.path == "/":
                self._send(200, HTML, "text/html; charset=utf-8")
            elif u.path == "/robots.txt":
                dom = cfg["domain"].rstrip("/")
                txt = f"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: {dom}/sitemap.xml\n"
                self._send(200, txt, "text/plain; charset=utf-8")
            elif u.path == "/.well-known/ai-catalog.json":
                self._send(
                    200,
                    json.dumps(_build_ai_catalog(cfg), ensure_ascii=False, indent=2),
                    "application/json; charset=utf-8",
                    extra_headers={
                        "Access-Control-Allow-Origin": "*",
                        "Cache-Control": "public, max-age=3600",
                    },
                )
            elif u.path in ("/.well-known/mcp/server-card.json", "/server-card"):
                self._send(
                    200,
                    json.dumps(_build_mcp_server_card(cfg), ensure_ascii=False, indent=2),
                    "application/json; charset=utf-8",
                    extra_headers={
                        "Access-Control-Allow-Origin": "*",
                        "Cache-Control": "public, max-age=3600",
                    },
                )
            elif u.path == "/sitemap.xml":
                dom = cfg["domain"].rstrip("/")
                pages = [
                    ("/", "1.0", "daily"),
                    ("/benchmark", "0.9", "weekly"),
                    ("/limitations", "0.7", "monthly"),
                    ("/privacy", "0.4", "monthly"),
                    ("/terms", "0.4", "monthly"),
                    ("/refund", "0.5", "monthly"),
                ]
                urls = "".join(
                    f"  <url><loc>{dom}{path}</loc><changefreq>{freq}</changefreq><priority>{prio}</priority></url>\n"
                    for path, prio, freq in pages
                )
                xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n'
                self._send(200, xml, "application/xml; charset=utf-8")
            elif u.path in ("/og-zh.png", "/og-en.png"):
                img_path = os.path.join(BASE_DIR, "static", u.path.lstrip("/"))
                if os.path.isfile(img_path):
                    with open(img_path, "rb") as fh:
                        raw_img = fh.read()
                    self._send(200, raw_img, "image/png", extra_headers={"Cache-Control": "public, max-age=86400"})
                else:
                    self._send(404, json.dumps({"error": "OG image not found"}))
            elif u.path == "/benchmark":
                if os.path.isfile(BENCHMARK_PATH):
                    with open(BENCHMARK_PATH, encoding="utf-8") as fh:
                        txt = fh.read()
                else:
                    txt = "BENCHMARK_REPORT.md not generated yet."
                body = _render_legal_page("100-Memory Benchmark Report", f"<h1>ChronosMind 100-Memory Reproducible Benchmark</h1><pre>{html.escape(txt)}</pre>", se)
                self._send(200, body, "text/html; charset=utf-8")
            elif u.path == "/limitations":
                if os.path.isfile(LIMITATIONS_PATH):
                    with open(LIMITATIONS_PATH, encoding="utf-8") as fh:
                        txt = fh.read()
                else:
                    txt = "KNOWN_LIMITATIONS.md not found"
                body = _render_legal_page("Known Limitations", f"<h1>Known Limitations / 已知边界</h1><pre>{html.escape(txt)}</pre>", se)
                self._send(200, body, "text/html; charset=utf-8")
            elif u.path == "/privacy":
                inner = f"""<h1>Privacy Policy / 隐私政策</h1>
<p><em>Last updated: 2026-12-28 · Support: <a href="mailto:{html.escape(se)}">{html.escape(se)}</a></em></p>
<h2>1. Local-First Zero-Upload Architecture</h2>
<p>The ChronosMind open-source CLI and MCP server store all memories strictly in your local SQLite database (<code>~/.chronosmind/chronos.db</code>). Zero memory content, prompts, or code are uploaded to our servers.</p>
<h2>2. Public Demo Sandbox</h2>
<p>The hosted web page includes an optional public interactive sandbox preloaded with anonymized sample engineering facts. Do not enter private secrets, passwords, or personal data into the public demo sandbox.</p>
<h2>3. Billing &amp; Offline Licensing</h2>
<p>International payments are processed by Dodo Payments (Merchant of Record); domestic China orders are processed via Afdian. Offline Ed25519 license keys contain zero personal email data.</p>
<p><strong>中文概要：</strong>ChronosMind 本地 CLI 与 MCP Server 100% 本地运行、零云端上传；公网页面仅提供脱敏示例沙盒，请勿在公网沙盒输入真实密钥或个人隐私；数据删除或咨询请联系 <a href="mailto:{html.escape(se)}">{html.escape(se)}</a>。</p>"""
                self._send(200, _render_legal_page("Privacy Policy", inner, se), "text/html; charset=utf-8")
            elif u.path == "/terms":
                inner = f"""<h1>Terms of Service / 服务条款</h1>
<p><em>Last updated: 2026-12-28 · Support: <a href="mailto:{html.escape(se)}">{html.escape(se)}</a></em></p>
<ul>
  <li><strong>Free Open Core ($0 / ¥0, MIT):</strong> Local bi-temporal SQLite+FTS5 engine, 6 native MCP tools, local Time-Travel Web UI, CRUD &amp; JSON/Markdown export/import.</li>
  <li><strong>ChronosMind Pro ($39 early bird / $49 regular · ¥129 早鸟 / ¥169 正式):</strong> Personal one-time buyout license for indie developers.</li>
  <li><strong>MCPGuard + ChronosMind Combo Bundle ($59 · ¥199):</strong> One-time buyout bundle unlocking both Pro tools.</li>
</ul>
<p>ChronosMind uses deterministic SQLite FTS5 + Ebbinghaus scoring and exact <code>(subject, predicate)</code> supersession. Review <a href="/limitations">KNOWN_LIMITATIONS.md</a> for scope boundaries.</p>
<p><strong>中文概要：</strong>ChronosMind 开源核心免费，Pro 为个人买断授权（早鸟 $39/¥129，正式 $49/¥169），与 MCPGuard 组合包 $59/¥199；享 7 天无理由全额退款。</p>"""
                self._send(200, _render_legal_page("Terms of Service", inner, se), "text/html; charset=utf-8")
            elif u.path == "/refund":
                inner = f"""<h1>7-Day Full Refund Policy / 7 天无理由全额退款政策</h1>
<p><em>Last updated: 2026-12-28 · Support: <a href="mailto:{html.escape(se)}">{html.escape(se)}</a></em></p>
<p><strong>English:</strong> If ChronosMind Pro or the MCPGuard + ChronosMind Combo Bundle does not fit your workflow, email <a href="mailto:{html.escape(se)}">{html.escape(se)}</a> within <strong>7 days of purchase</strong> with your order email or payment ID for a full refund to the original payment method. No detailed explanation required.</p>
<p><strong>中文说明：</strong>购买 ChronosMind Pro 或组合包后 <strong>7 天内</strong>，如不符合你的工作流，发送订单邮箱或订单号至 <a href="mailto:{html.escape(se)}">{html.escape(se)}</a> 即可申请原路全额退款，无需详细说明理由。退款完成后对应 Pro 授权可能停用。本政策不影响法律法规赋予你的退款权利。</p>"""
                self._send(200, _render_legal_page("7-Day Refund Policy", inner, se), "text/html; charset=utf-8")
            elif u.path == "/api/health":
                self._send(200, json.dumps({"ok": True, "service": "chronos-mind", "version": "1.0.0", "data_dir": os.path.dirname(os.path.abspath(mem.db_path))}))
            elif u.path == "/api/config":
                self._send(200, json.dumps(cfg, ensure_ascii=False))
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
    if (load_demo or os.environ.get("CHRONOS_PUBLIC_DEMO") == "1") and mem.graph_snapshot()["stats"]["active_facts"] == 0:
        mem.load_demo_dataset()
    srv = ThreadingHTTPServer((host, port), make_handler(mem))
    print(f"ChronosMind Web UI listening on http://{host}:{port} (db={mem.db_path})")
    srv.serve_forever()


def main(argv=None):
    ap = argparse.ArgumentParser(description="ChronosMind Web UI Server")
    ap.add_argument("--host", default=os.environ.get("HOST", "0.0.0.0"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8795")))
    ap.add_argument("--db", default=None)
    ap.add_argument("--demo", action="store_true", help="Preload anonymized sample dataset if DB is empty")
    args = ap.parse_args(argv)
    run_web_server(host=args.host, port=args.port, db_path=args.db, load_demo=args.demo)


if __name__ == "__main__":
    main()
