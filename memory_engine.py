#!/usr/bin/env python3
"""ChronosMind: Local-First Bi-Temporal Agentic Memory Graph Engine (SQLite + FTS5 BM25).

Key capabilities:
- Bi-temporal facts: (valid_from, valid_until, ingested_at, superseded_by) with automatic
  supersession on conflicting active (subject, predicate) pairs.
- True SQLite FTS5 BM25 bilingual search (English words + CJK character bigrams/unigrams)
  combined with Ebbinghaus recency decay, importance weighting, and access reinforcement.
- Full CRUD (remember, recall, time_travel, edit, delete) and portable JSON/Markdown
  import & export.
- 100% local SQLite storage with zero cloud upload and zero hardcoded personal data.
"""
from __future__ import annotations
import json
import math
import os
import re
import sqlite3
from datetime import datetime, timezone

_ASCII_WORD_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
_CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()[:19] + "Z"


def default_db_path() -> str:
    env_db = os.environ.get("CHRONOS_DB", "").strip()
    if env_db:
        return os.path.expanduser(env_db)
    env_dir = os.environ.get("CHRONOS_DATA_DIR", "").strip()
    if env_dir:
        return os.path.join(os.path.expanduser(env_dir), "chronos.db")
    return os.path.join(os.path.expanduser("~"), ".chronosmind", "chronos.db")


def extract_index_tokens(text: str) -> list[str]:
    """Extract normalized search tokens for both English words and Chinese (CJK) bigrams."""
    s = str(text or "")
    tokens = []
    seen = set()

    for w in _ASCII_WORD_RE.findall(s.lower()):
        if len(w) >= 2 and w not in seen:
            seen.add(w)
            tokens.append(w)
        # Also split dotted/hyphenated identifiers like "atlas-api" -> "atlas", "api"
        for part in re.split(r"[_.-]+", w):
            if len(part) >= 2 and part not in seen:
                seen.add(part)
                tokens.append(part)

    for run in _CJK_RUN_RE.findall(s):
        n = len(run)
        if n == 1:
            if run not in seen:
                seen.add(run)
                tokens.append(run)
        else:
            if n <= 4 and run not in seen:
                seen.add(run)
                tokens.append(run)
            for i in range(n - 1):
                bg = run[i : i + 2]
                if bg not in seen:
                    seen.add(bg)
                    tokens.append(bg)
    return tokens


def build_fts_search_text(*fields: str) -> str:
    joined = " ".join(str(x or "") for x in fields)
    return " ".join(extract_index_tokens(joined))


def build_fts_match_query(query: str) -> str:
    tokens = extract_index_tokens(query)
    if not tokens:
        return ""
    # Escape double quotes inside token defensively and join with OR for smooth BM25 ranking
    safe = ['"' + t.replace('"', '""') + '"' for t in tokens[:24]]
    return " OR ".join(safe)


class ChronosMemory:
    def __init__(self, db_path: str | None = None):
        self.db_path = db_path or default_db_path()
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self._init_schema()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self):
        with self._conn() as c:
            c.execute("""
                CREATE TABLE IF NOT EXISTS entities (
                    name TEXT PRIMARY KEY,
                    kind TEXT NOT NULL,
                    first_seen TEXT NOT NULL,
                    last_seen TEXT NOT NULL,
                    mentions INTEGER NOT NULL DEFAULT 1
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS facts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    subject TEXT NOT NULL,
                    predicate TEXT NOT NULL,
                    object TEXT NOT NULL,
                    valid_from TEXT NOT NULL,
                    valid_until TEXT,
                    ingested_at TEXT NOT NULL,
                    superseded_by INTEGER,
                    importance REAL NOT NULL DEFAULT 0.75,
                    access_count INTEGER NOT NULL DEFAULT 0,
                    source TEXT NOT NULL DEFAULT 'manual',
                    evidence TEXT NOT NULL DEFAULT ''
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS episodes (
                    id TEXT PRIMARY KEY,
                    ts TEXT NOT NULL,
                    title TEXT NOT NULL,
                    summary TEXT NOT NULL
                )
            """)
            # Ensure facts_fts has the bilingual `search_text` column; migrate older DBs automatically
            fts_cols = [r["name"] for r in c.execute("PRAGMA table_info(facts_fts)").fetchall()]
            if "search_text" not in fts_cols:
                c.execute("DROP TABLE IF EXISTS facts_fts")
                c.execute("""
                    CREATE VIRTUAL TABLE facts_fts USING fts5(
                        fact_id UNINDEXED,
                        subject,
                        predicate,
                        object,
                        evidence,
                        search_text,
                        tokenize = 'unicode61'
                    )
                """)
                existing = c.execute("SELECT id, subject, predicate, object, evidence FROM facts").fetchall()
                for row in existing:
                    st = build_fts_search_text(row["subject"], row["predicate"], row["object"], row["evidence"])
                    c.execute(
                        "INSERT INTO facts_fts (fact_id, subject, predicate, object, evidence, search_text) VALUES (?, ?, ?, ?, ?, ?)",
                        (row["id"], row["subject"], row["predicate"], row["object"], row["evidence"], st),
                    )

    def _index_fact_in_fts(self, conn: sqlite3.Connection, fact_id: int, subject: str, predicate: str, obj: str, evidence: str):
        conn.execute("DELETE FROM facts_fts WHERE fact_id = ?", (fact_id,))
        st = build_fts_search_text(subject, predicate, obj, evidence)
        conn.execute(
            "INSERT INTO facts_fts (fact_id, subject, predicate, object, evidence, search_text) VALUES (?, ?, ?, ?, ?, ?)",
            (fact_id, subject, predicate, obj, evidence, st),
        )

    def rebuild_fts_and_entities(self):
        """Rebuild FTS5 index and entity table cleanly from `facts`."""
        with self._conn() as c:
            c.execute("DELETE FROM facts_fts")
            c.execute("DELETE FROM entities")
            rows = c.execute("SELECT * FROM facts ORDER BY id ASC").fetchall()
            ent_map: dict[str, dict] = {}
            for r in rows:
                self._index_fact_in_fts(c, r["id"], r["subject"], r["predicate"], r["object"], r["evidence"])
                s = r["subject"]
                vf = r["valid_from"]
                if s not in ent_map:
                    ent_map[s] = {"kind": "Entity", "first": vf, "last": vf, "mentions": 1}
                else:
                    ent_map[s]["first"] = min(ent_map[s]["first"], vf)
                    ent_map[s]["last"] = max(ent_map[s]["last"], vf)
                    ent_map[s]["mentions"] += 1
            for name, meta in ent_map.items():
                c.execute(
                    "INSERT INTO entities (name, kind, first_seen, last_seen, mentions) VALUES (?, ?, ?, ?, ?)",
                    (name, meta["kind"], meta["first"], meta["last"], meta["mentions"]),
                )

    def upsert_entity(self, name: str, kind: str, ts: str | None = None):
        ts = ts or utc_now()
        with self._conn() as c:
            row = c.execute("SELECT first_seen, mentions FROM entities WHERE name = ?", (name,)).fetchone()
            if row:
                first = min(row["first_seen"], ts)
                c.execute(
                    "UPDATE entities SET first_seen=?, last_seen=MAX(last_seen, ?), mentions=mentions+1 WHERE name=?",
                    (first, ts, name),
                )
            else:
                c.execute(
                    "INSERT INTO entities (name, kind, first_seen, last_seen, mentions) VALUES (?, ?, ?, ?, 1)",
                    (name, kind, ts, ts),
                )

    def remember_fact(
        self,
        subject: str,
        predicate: str,
        obj: str,
        valid_from: str | None = None,
        valid_until: str | None = None,
        importance: float = 0.75,
        source: str = "manual",
        evidence: str = "",
        subject_kind: str = "Entity",
        object_kind: str = "Value",
    ) -> dict:
        """Bi-temporal write: supersedes conflicting active (subject, predicate) and supports optional TTL valid_until."""
        subject = subject.strip()
        predicate = predicate.strip()
        obj = obj.strip()
        if not subject or not predicate or not obj:
            raise ValueError("subject, predicate, and object must be non-empty")

        vf = (valid_from or utc_now()).strip()
        if len(vf) == 10:
            vf = vf + "T00:00:00Z"
        vu = valid_until.strip() if isinstance(valid_until, str) and valid_until.strip() else None
        if vu and len(vu) == 10:
            vu = vu + "T23:59:59Z"
        now = utc_now()
        importance = max(0.05, min(1.0, float(importance)))

        self.upsert_entity(subject, subject_kind, vf)
        if object_kind in ("Project", "Tool", "Repo", "Skill", "Service"):
            self.upsert_entity(obj, object_kind, vf)

        with self._conn() as c:
            dup = c.execute(
                """SELECT id FROM facts
                   WHERE subject=? AND predicate=? AND object=?
                     AND superseded_by IS NULL
                     AND (valid_until IS NULL OR valid_until > ?)""",
                (subject, predicate, obj, now),
            ).fetchone()
            if dup and vu is None:
                c.execute(
                    "UPDATE facts SET importance=MAX(importance, ?), access_count=access_count+1, evidence=CASE WHEN ?!='' THEN ? ELSE evidence END WHERE id=?",
                    (importance, evidence, evidence, dup["id"]),
                )
                row = c.execute("SELECT subject, predicate, object, evidence FROM facts WHERE id=?", (dup["id"],)).fetchone()
                self._index_fact_in_fts(c, dup["id"], row["subject"], row["predicate"], row["object"], row["evidence"])
                return {"id": dup["id"], "action": "reinforced", "superseded_ids": []}

            prev_rows = c.execute(
                """SELECT id, object FROM facts
                   WHERE subject=? AND predicate=?
                     AND superseded_by IS NULL
                     AND (valid_until IS NULL OR valid_until > ?)""",
                (subject, predicate, vf),
            ).fetchall()

            cur = c.execute(
                """INSERT INTO facts (subject, predicate, object, valid_from, valid_until, ingested_at, importance, source, evidence)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (subject, predicate, obj, vf, vu, now, importance, source, evidence),
            )
            new_id = cur.lastrowid
            self._index_fact_in_fts(c, new_id, subject, predicate, obj, evidence)

            superseded = []
            for pr in prev_rows:
                c.execute("UPDATE facts SET valid_until=?, superseded_by=? WHERE id=?", (vf, new_id, pr["id"]))
                superseded.append({"id": pr["id"], "old_object": pr["object"]})

        is_expired = bool(vu and vu <= now)
        action = "superseded" if superseded else ("created_expired" if is_expired else "created")
        return {"id": new_id, "action": action, "superseded_ids": superseded, "valid_until": vu}

    def edit_fact(
        self,
        fact_id: int,
        subject: str | None = None,
        predicate: str | None = None,
        obj: str | None = None,
        importance: float | None = None,
        evidence: str | None = None,
        valid_from: str | None = None,
    ) -> dict:
        """Edit an existing fact in place and synchronize the FTS5 index."""
        with self._conn() as c:
            row = c.execute("SELECT * FROM facts WHERE id = ?", (int(fact_id),)).fetchone()
            if not row:
                return {"ok": False, "error": f"Fact {fact_id} not found"}

            new_sub = (subject if subject is not None else row["subject"]).strip()
            new_pred = (predicate if predicate is not None else row["predicate"]).strip()
            new_obj = (obj if obj is not None else row["object"]).strip()
            if not new_sub or not new_pred or not new_obj:
                return {"ok": False, "error": "subject, predicate, and object cannot be empty"}

            new_imp = max(0.05, min(1.0, float(importance))) if importance is not None else float(row["importance"])
            new_ev = evidence if evidence is not None else row["evidence"]
            new_vf = (valid_from if valid_from is not None else row["valid_from"]).strip()
            if len(new_vf) == 10:
                new_vf = new_vf + "T00:00:00Z"

            c.execute(
                """UPDATE facts
                   SET subject=?, predicate=?, object=?, importance=?, evidence=?, valid_from=?
                   WHERE id=?""",
                (new_sub, new_pred, new_obj, new_imp, new_ev, new_vf, int(fact_id)),
            )
            self._index_fact_in_fts(c, int(fact_id), new_sub, new_pred, new_obj, new_ev)
            updated = dict(c.execute("SELECT * FROM facts WHERE id = ?", (int(fact_id),)).fetchone())

        self.upsert_entity(new_sub, "Entity", new_vf)
        return {"ok": True, "fact": updated}

    def delete_fact(self, fact_id: int) -> dict:
        """Delete a fact and clean its FTS5 entry and dangling superseded_by references."""
        fid = int(fact_id)
        with self._conn() as c:
            row = c.execute("SELECT id FROM facts WHERE id = ?", (fid,)).fetchone()
            if not row:
                return {"ok": False, "error": f"Fact {fid} not found"}
            c.execute("UPDATE facts SET superseded_by = NULL WHERE superseded_by = ?", (fid,))
            c.execute("DELETE FROM facts_fts WHERE fact_id = ?", (fid,))
            c.execute("DELETE FROM facts WHERE id = ?", (fid,))
        return {"ok": True, "deleted_id": fid}

    def _score_fact(self, row, now_dt) -> float:
        try:
            dt = datetime.fromisoformat(row["valid_from"].replace("Z", "+00:00"))
            age_days = max(0.0, (now_dt - dt).total_seconds() / 86400.0)
        except Exception:
            age_days = 15.0
        recency = math.exp(-age_days / 30.0)
        reinf = 1.0 + 0.25 * math.log1p(row["access_count"])
        return round(float(row["importance"]) * (0.45 + 0.55 * recency) * reinf, 4)

    def recall_context(self, query: str, limit: int = 8, include_superseded: bool = False, as_of: str | None = None) -> dict:
        """Bilingual SQLite FTS5 BM25 retrieval + Ebbinghaus decay + automatic exclusion of superseded and expired facts."""
        now_dt = datetime.now(timezone.utc)
        ref_now = (as_of or utc_now()).strip()
        if len(ref_now) == 10:
            ref_now = ref_now + "T23:59:59Z"
        limit = max(1, min(50, int(limit or 8)))
        q_clean = (query or "").strip()
        fts_query = build_fts_match_query(q_clean)
        candidates = []

        with self._conn() as c:
            if fts_query:
                if include_superseded:
                    rows = c.execute(
                        """SELECT f.*, bm25(facts_fts, 3.0, 2.5, 2.0, 1.0, 1.5) AS bm25_rank
                           FROM facts_fts
                           JOIN facts f ON f.id = facts_fts.fact_id
                           WHERE facts_fts MATCH ?
                           ORDER BY bm25_rank ASC
                           LIMIT ?""",
                        (fts_query, max(limit * 4, 24)),
                    ).fetchall()
                else:
                    rows = c.execute(
                        """SELECT f.*, bm25(facts_fts, 3.0, 2.5, 2.0, 1.0, 1.5) AS bm25_rank
                           FROM facts_fts
                           JOIN facts f ON f.id = facts_fts.fact_id
                           WHERE facts_fts MATCH ?
                             AND f.superseded_by IS NULL
                             AND (f.valid_until IS NULL OR f.valid_until > ?)
                           ORDER BY bm25_rank ASC
                           LIMIT ?""",
                        (fts_query, ref_now, max(limit * 4, 24)),
                    ).fetchall()
                q_tokens = extract_index_tokens(q_clean)
                for r in rows:
                    base = self._score_fact(r, now_dt)
                    bm25_mag = max(0.05, -float(r["bm25_rank"] or 0.0))
                    hay = f"{r['subject']} {r['predicate']} {r['object']} {r['evidence']}".lower()
                    coverage = sum(1 for t in q_tokens if t in hay) / max(1, len(q_tokens))
                    score = round(base * (1.0 + bm25_mag) * (0.6 + 0.8 * coverage), 4)
                    d = dict(r)
                    d.pop("bm25_rank", None)
                    candidates.append((score, d))
            else:
                if include_superseded:
                    rows = c.execute("SELECT * FROM facts").fetchall()
                else:
                    rows = c.execute(
                        "SELECT * FROM facts WHERE superseded_by IS NULL AND (valid_until IS NULL OR valid_until > ?)",
                        (ref_now,),
                    ).fetchall()
                for r in rows:
                    candidates.append((self._score_fact(r, now_dt), dict(r)))

            candidates.sort(key=lambda x: x[0], reverse=True)
            top = candidates[:limit]
            for _, f in top:
                c.execute("UPDATE facts SET access_count = access_count + 1 WHERE id = ?", (f["id"],))

        lines = [f"# ChronosMind Recalled Memory Packet (query: {q_clean or '*'})"]
        for sc, f in top:
            if f["superseded_by"] is not None:
                status = f"SUPERSEDED@{(f['valid_until'] or '')[:10]}"
            elif f["valid_until"] is not None and f["valid_until"] <= ref_now:
                status = f"EXPIRED@{f['valid_until'][:10]}"
            elif f["valid_until"] is not None:
                status = f"ACTIVE(until {f['valid_until'][:10]})"
            else:
                status = "ACTIVE"
            lines.append(
                f"- [{status} | score={sc}] **{f['subject']}** — *{f['predicate']}* → `{f['object']}` (since {f['valid_from'][:10]})"
            )
        if not top:
            lines.append("- (No matching active memories found)")
        packet = "\n".join(lines)
        return {
            "query": q_clean,
            "search_engine": "sqlite_fts5_bm25",
            "count": len(top),
            "est_tokens": max(1, int(len(packet) / 2.5)),
            "packet": packet,
            "facts": [dict(f, score=sc) for sc, f in top],
        }

    def time_travel(self, as_of_iso: str) -> list[dict]:
        """Return exact belief state that was true at timestamp as_of_iso."""
        as_of_iso = (as_of_iso or "").strip()
        if len(as_of_iso) == 10:
            as_of_iso = as_of_iso + "T23:59:59Z"
        with self._conn() as c:
            rows = c.execute(
                """SELECT * FROM facts
                   WHERE valid_from <= ? AND (valid_until IS NULL OR valid_until > ?)
                   ORDER BY importance DESC, valid_from DESC""",
                (as_of_iso, as_of_iso),
            ).fetchall()
        return [dict(r) for r in rows]

    def timeline_bounds(self) -> dict:
        """Compute dynamic min/max date and highest-mention center entity from DB facts."""
        with self._conn() as c:
            mm = c.execute("SELECT MIN(valid_from) AS min_d, MAX(valid_from) AS max_d FROM facts").fetchone()
            top_sub = c.execute(
                "SELECT subject, COUNT(*) AS cnt FROM facts GROUP BY subject ORDER BY cnt DESC LIMIT 1"
            ).fetchone()
            date_rows = c.execute(
                "SELECT DISTINCT substr(valid_from, 1, 10) AS d FROM facts ORDER BY d ASC"
            ).fetchall()
        today = utc_now()[:10]
        min_d = (mm["min_d"][:10] if mm and mm["min_d"] else today)
        max_d = (mm["max_d"][:10] if mm and mm["max_d"] else today)
        try:
            d0 = datetime.fromisoformat(min_d)
            d1 = datetime.fromisoformat(max_d)
            span_days = max(0, (d1 - d0).days)
        except Exception:
            span_days = 0
        return {
            "min_date": min_d,
            "max_date": max_d,
            "span_days": span_days,
            "key_dates": [r["d"] for r in date_rows],
            "center_entity": top_sub["subject"] if top_sub else "",
        }

    def graph_snapshot(self, as_of_iso: str | None = None) -> dict:
        ref_now = utc_now()
        facts = self.time_travel(as_of_iso) if as_of_iso else self.all_facts(active_only=True)
        with self._conn() as c:
            entities = [dict(r) for r in c.execute("SELECT * FROM entities ORDER BY mentions DESC LIMIT 60").fetchall()]
            all_f = [dict(r) for r in c.execute("SELECT * FROM facts ORDER BY id DESC LIMIT 120").fetchall()]
            eps = [dict(r) for r in c.execute("SELECT * FROM episodes ORDER BY ts DESC LIMIT 20").fetchall()]
        sup_cnt = sum(1 for f in all_f if f["superseded_by"] is not None)
        exp_cnt = sum(1 for f in all_f if f["superseded_by"] is None and f["valid_until"] is not None and f["valid_until"] <= ref_now)
        active_cnt = len(all_f) - sup_cnt - exp_cnt
        return {
            "stats": {
                "entities": len(entities),
                "active_facts": active_cnt,
                "superseded_facts": sup_cnt,
                "expired_facts": exp_cnt,
                "episodes": len(eps),
            },
            "timeline_bounds": self.timeline_bounds(),
            "entities": entities,
            "active_graph_facts": facts,
            "timeline_facts": all_f,
            "episodes": eps,
        }

    def all_facts(self, active_only: bool = False) -> list[dict]:
        ref_now = utc_now()
        with self._conn() as c:
            if active_only:
                rows = c.execute(
                    "SELECT * FROM facts WHERE superseded_by IS NULL AND (valid_until IS NULL OR valid_until > ?) ORDER BY valid_from DESC, id DESC",
                    (ref_now,),
                ).fetchall()
            else:
                rows = c.execute("SELECT * FROM facts ORDER BY valid_from DESC, id DESC").fetchall()
            return [dict(r) for r in rows]

    def export_facts(self, fmt: str = "json", include_superseded: bool = True) -> str:
        """Export memory graph as portable JSON or human-readable Markdown."""
        facts = self.all_facts(active_only=not include_superseded)
        with self._conn() as c:
            entities = [dict(r) for r in c.execute("SELECT * FROM entities ORDER BY mentions DESC").fetchall()]

        if fmt.lower() == "markdown":
            lines = [
                f"# ChronosMind Memory Export ({utc_now()})",
                "",
                f"- **Total Facts**: {len(facts)} (Active: {sum(1 for f in facts if not f['valid_until'])}, Superseded: {sum(1 for f in facts if f['valid_until'])})",
                "",
                "| ID | Status | Subject | Predicate | Object | Valid From | Valid Until | Source |",
                "|---:|---|---|---|---|---|---|---|",
            ]
            for f in facts:
                st = "ACTIVE" if not f["valid_until"] else "SUPERSEDED"
                vu = (f["valid_until"] or "—")[:10]
                lines.append(
                    f"| {f['id']} | {st} | {f['subject']} | {f['predicate']} | `{f['object']}` | {f['valid_from'][:10]} | {vu} | {f['source']} |"
                )
            return "\n".join(lines) + "\n"

        payload = {
            "schema_version": "1.0",
            "exported_at": utc_now(),
            "entities": entities,
            "facts": facts,
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)

    def import_facts(self, payload, mode: str = "merge") -> dict:
        """Import memories from a JSON string or dict snapshot (merge or replace)."""
        data = json.loads(payload) if isinstance(payload, str) else payload
        if not isinstance(data, dict) or not isinstance(data.get("facts"), list):
            raise ValueError("Invalid ChronosMind export payload: expected object with 'facts' list")

        mode = (mode or "merge").lower()
        if mode not in ("merge", "replace"):
            raise ValueError("mode must be 'merge' or 'replace'")

        imported = 0
        skipped = 0
        now = utc_now()
        with self._conn() as c:
            if mode == "replace":
                c.execute("DELETE FROM facts_fts")
                c.execute("DELETE FROM facts")
                c.execute("DELETE FROM entities")

            for item in data["facts"]:
                sub = str(item.get("subject", "")).strip()
                pred = str(item.get("predicate", "")).strip()
                obj = str(item.get("object", "")).strip()
                if not sub or not pred or not obj:
                    skipped += 1
                    continue
                vf = str(item.get("valid_from") or now).strip()
                vu = item.get("valid_until")
                ing = str(item.get("ingested_at") or now).strip()
                imp = max(0.05, min(1.0, float(item.get("importance", 0.75))))
                acc = int(item.get("access_count", 0) or 0)
                src = str(item.get("source") or "import").strip()
                ev = str(item.get("evidence") or "")

                if mode == "merge":
                    exists = c.execute(
                        "SELECT id FROM facts WHERE subject=? AND predicate=? AND object=? AND valid_from=?",
                        (sub, pred, obj, vf),
                    ).fetchone()
                    if exists:
                        skipped += 1
                        continue

                c.execute(
                    """INSERT INTO facts (subject, predicate, object, valid_from, valid_until, ingested_at, superseded_by, importance, access_count, source, evidence)
                       VALUES (?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, ?)""",
                    (sub, pred, obj, vf, vu, ing, imp, acc, src, ev),
                )
                imported += 1

        self.rebuild_fts_and_entities()
        return {"ok": True, "mode": mode, "imported": imported, "skipped": skipped}

    def load_demo_dataset(self) -> int:
        """Load anonymized, bilingual engineering sample memories (opt-in only, zero personal data)."""
        samples = [
            # Bi-temporal evolution #1: Primary database
            ("project:atlas-api", "primary_database", "SQLite single-node file", "2026-01-10T09:00:00Z", 0.65, "demo", "Initial prototype database", "Project", "Value"),
            ("project:atlas-api", "primary_database", "PostgreSQL 16 with pgvector and read replica", "2026-02-14T11:30:00Z", 0.95, "demo", "Migrated after write-concurrency load test", "Project", "Value"),
            # Bi-temporal evolution #2: Testing framework
            ("dev:alex", "python_test_runner", "unittest standard library only", "2026-01-12T10:00:00Z", 0.60, "demo", "Early script tests", "Person", "Tool"),
            ("dev:alex", "python_test_runner", "pytest with strict fixtures and CI coverage gate >= 85%", "2026-02-20T15:00:00Z", 0.92, "demo", "Adopted across all microservices", "Person", "Tool"),
            # Bi-temporal evolution #3: Chinese preference evolution
            ("dev:alex", "代码审查风格", "长篇逐行书面报告，合并前人工逐条签字", "2026-01-18T08:00:00Z", 0.62, "demo", "早期流程耗时较长", "Person", "Value"),
            ("dev:alex", "代码审查风格", "先跑 CI 门禁与安全扫描，PR 评论只聚焦架构风险和边界条件", "2026-03-01T10:00:00Z", 0.96, "demo", "评审耗时降低 60%", "Person", "Value"),
            # Bi-temporal evolution #4: Deployment platform
            ("project:atlas-api", "部署方案", "手工 SSH 登录 ECS 执行 docker compose up", "2026-01-22T14:00:00Z", 0.58, "demo", "容易漏环境变量", "Project", "Value"),
            ("project:atlas-api", "部署方案", "GitHub Actions 自动构建镜像 + Railway 零停机滚动发布", "2026-03-05T16:30:00Z", 0.94, "demo", "已实现一键回滚", "Project", "Value"),
            # Active standalone engineering facts
            ("dev:alex", "preferred_package_manager", "uv for Python and pnpm for TypeScript monorepos", "2026-02-05T09:15:00Z", 0.88, "demo", "Faster reproducible lockfiles", "Person", "Tool"),
            ("project:atlas-api", "auth_architecture", "Ed25519 asymmetric offline license verification with zero PII", "2026-02-25T13:00:00Z", 0.95, "demo", "Private key isolated in secret manager", "Project", "Value"),
            ("project:atlas-api", "缓存策略", "热点查询走 Redis 5 分钟 TTL，配置变更主动失效", "2026-03-08T11:00:00Z", 0.87, "demo", "P95 延迟从 240ms 降至 35ms", "Project", "Value"),
            ("team:platform", "incident_postmortem_rule", "Blameless timeline + root cause + permanent regression test within 48h", "2026-03-10T09:00:00Z", 0.90, "demo", "Engineering handbook v2", "Team", "Value"),
        ]
        count = 0
        for s, p, o, vf, imp, src, ev, sk, ok in samples:
            self.remember_fact(s, p, o, valid_from=vf, importance=imp, source=src, evidence=ev, subject_kind=sk, object_kind=ok)
            count += 1
        return count
