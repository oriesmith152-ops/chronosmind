# Known Limitations & Honest Engineering Boundaries

ChronosMind is designed to be a **deterministic, local-first, zero-cloud bi-temporal memory graph**. Being explicit about what it does *and does not* do prevents surprises in real engineering workflows.

## 1. Retrieval Engine (SQLite FTS5 BM25 + CJK Bigrams, Not Vector Embeddings)
- ChronosMind uses SQLite `FTS5` with `unicode61` tokenization plus normalized CJK character bigrams and Ebbinghaus recency/importance weighting.
- It does **not** run a cloud embedding API or local neural model in the open-source local core. Purely paraphrased queries with zero lexical/bigram overlap (e.g., searching `"DB"` when the stored fact only says `"PostgreSQL"` without mentioning `"DB"`) may miss unless overlapping keywords are present.

## 2. Exact `(subject, predicate)` Supersession
- Automatic `SUPERSEDED` marking triggers when a new fact shares the exact normalized `(subject, predicate)` pair with an active fact.
- If you write `"primary_database"` once and `"main_db"` later, ChronosMind treats them as two distinct predicates rather than silently merging them with an LLM. Use consistent predicate names or use `chronos_edit` / `chronos_delete` to tidy duplicates.

## 3. Time-Travel Precision
- `chronos_time_travel(as_of)` evaluates `valid_from <= as_of AND (valid_until IS NULL OR valid_until > as_of)`.
- If a date-only string (`YYYY-MM-DD`) is passed, it is interpreted as end-of-day UTC (`T23:59:59Z`). Backdated writes out of chronological order do not retroactively rewrite earlier `valid_until` intervals automatically.

## 4. Storage, Concurrency & Local Privacy
- All memories live in a single local SQLite file (default `~/.chronosmind/chronos.db`, overridable via `CHRONOS_DB`). Zero memory data is uploaded to any remote server.
- SQLite handles concurrent local reads and sequential writes across multiple MCP clients well for individual developer workloads, but is not designed as a multi-tenant high-QPS cloud database.
- Do **not** store raw API keys, passwords, or private keys inside memory facts—treat `~/.chronosmind/chronos.db` like any local plaintext developer note database unless you enable full-disk encryption (FileVault / BitLocker).

## 5. Free Local Core vs. Pro
- The open-source local core includes bi-temporal storage, FTS5 bilingual recall, CRUD, JSON/Markdown import & export, the local Web Time-Travel UI, and the native 6-tool MCP server.
- Cross-device encrypted sync and automated multi-client ingestion pipelines are part of the paid Pro roadmap and are not active in the open local core.
