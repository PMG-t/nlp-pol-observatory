# Osservatorio NLP-POL — Architecture Specification

**Versione:** 1.0 · baseline tecnica consolidata dopo 36 risposte di Architecture Discovery  
**Data:** 25 dicembre 2026  
**Riferimenti:** [PRODUCT.md](PRODUCT.md) v1.0 · [METHODOLOGY.md](METHODOLOGY.md) v1.0 · [DATA_MODEL.md](DATA_MODEL.md) v1.0  
**Stato:** progettazione; nessuna installazione, migrazione, esecuzione API o implementazione. Versioni puntuali e prestazioni da confermare in uno spike riproducibile su Windows/WSL2.

## 1. Vincoli e obiettivi

- Monorepo, backend Python, monolite modulare e processi worker separati. Sviluppo locale permanente, esecuzione locale iniziale; nessun requisito di hosting cloud per database/applicazione.
- Hardware riferito: Windows 11, Intel i7 (generazione non indicata), 32 GB RAM, no GPU utilizzabile, circa 100 GB disponibili o SSD 500 GB di qualità.
- LLM, annotazioni AI ed embeddings via API cloud OpenAI/OpenAI-compatible. Chiave del promotore, non ancora richiesta o utilizzata. Nessun modello AI locale obbligatorio. Calcoli deterministici, clustering e altre analisi CPU locali rimangono possibili.
- Python con pip, venv, pyproject.toml, type hints e Pytest. Nessun Ruff. Docker Compose; frontend TypeScript.
- Pubblico gratuito in prospettiva, nessuna registrazione obbligatoria/profilazione lettori. Alla prima fase si accede soltanto da macchina locale (loopback), prima di qualsiasi esposizione pubblica.
- Modello dati ibrido, registry semantico dinamico, snapshot immutabili, annotazioni concorrenti, grafo relazionale derivabile, metriche composabili, Canvas locale. Product/Methodology/Data Model sono vincoli di dominio.
- Costi iniziali minimi: nessun server pagato obbligatorio, nessun SaaS aggiuntivo; API OpenAI fatturate separatamente. Non assumere licenze, policy provider o prezzi senza verifica al momento dell'uso.

Criterio per ogni dipendenza: valore immediato rispetto al costo di installazione, RAM, spazio, manutenzione, lock-in e capacità di evoluzione. Non scalare prematuramente.

## 2. Stack tecnico scelto

| Livello | Scelta per MVP | Motivazione / evoluzione |
|---|---|---|
| OS sviluppo | Windows 11 + WSL2 Linux raccomandato | Ambiente coerente con container; sviluppo locale sul PC; alternativa Windows nativo dopo test |
| Python | Python 3.12 come baseline proposta; pip, venv, pyproject | Versione da pin dopo smoke test; type hints, Pytest, niente Ruff |
| Backend | FastAPI, Pydantic v2, Uvicorn | Contratti tipizzati; API usabili da frontend/CLI/agent |
| Accesso DB | SQLAlchemy 2 + psycopg 3 + Alembic | Metadata transazionali, migrazioni esplicite; SQL DuckDB separato |
| Frontend | Next.js App Router, React, TypeScript, Node LTS | Pagine editoriali SEO e workspace client interattivo |
| UI | Tailwind CSS + shadcn/ui + componenti custom | Design scientifico/antagonista; nessun vincolo a una sola library |
| State/UI data | Zustand (stato progetto/filtri), TanStack Query (server state) | Separare Canvas locale da query remote; store adapter testabile |
| Persistenza locale | IndexedDB + Dexie | Progetti nel browser, JSON versionato, no cloud workspace |
| Canvas | React Flow (xyflow) per editor nodi/edge, componenti blocco custom | Pan/zoom, oggetti investigativi, viste documento/slide |
| Chart | Apache ECharts come default; D3 per visualizzazioni custom; Sigma.js/Graphology per grafi | ChartSpec neutro e adapter; scegliere per caso, lazy load |
| Conteggi/statistica | DuckDB, Polars, PyArrow, NumPy/SciPy, statsmodels, scikit-learn; Pandas se utile | SQL e strumenti CPU locali; non usare LLM per calcolare numeri |
| Grafi | NetworkX per piccoli/medi grafi, igraph se benchmark giustifica | Relazioni primarie PostgreSQL/Parquet, proiezione opzionale Neo4j futura |
| Data lake | Parquet immutabili + manifest, filesystem locale | Directory data fuori Git; snapshot incrementali |
| DB applicativo | PostgreSQL, necessario nella v1 | Registry, relazioni, job, metadata, pubblicazioni e audit |
| Ricerca lessicale | PostgreSQL full-text italiano + filtri strutturati | Indice serving derivato, query esatte/alias; espandibile |
| Ricerca vettoriale | pgvector come proiezione serving iniziale | Riusa PostgreSQL, evita Qdrant inizialmente; adapter separato |
| Embedding cloud | OpenAI text-embedding-3-small, 1536D initial pilot | Configurabile dimensione; legacy MiniLM preservata; benchmark qualità e costi |
| AI SDK | OpenAI Python SDK + adapter OpenAI-compatible; OpenAI Agents SDK per workflow multi-step | Tool registry e contratti nostri; Strands possibile in adapter; no LangGraph |
| Coda/worker | PostgreSQL jobs + worker Python, scheduler locale | Niente servizio Redis obbligatorio inizialmente; lease/retry/idempotenza |
| Streaming | REST + SSE; WebSocket solo se necessità bidirezionale dimostrata | Stato jobs e progressi; no realtime collaboration |
| Packaging | Docker Compose + script Python/CLI, dev nativo in WSL | Dev e runtime equivalenti, nessun Kubernetes |
| Test | Pytest, test DB reali, Playwright, test schema, eval AI e golden queries | GitHub Actions, smoke test Windows/WSL e Linux |

Decisioni delegate: sono scelte di progetto, non performance già misurate. Versioni exact lock (Python requirements risolto, package-lock.json e immagini tag/digest) dopo verifica compatibilità. Next.js usa Node per rendering frontend, ma tutta la logica di dominio, API e AI resta Python. Niente Next route handler duplicante backend; proxy/rewrite same-origin dove adatto. PydanticAI non necessario in MVP; Strands è alternativa compatibile con desiderio utente. Non introdurre due agent runners solo per avere più framework.

## 3. Decision records e alternative

| ADR | Proposta adottata | Motivazione e trigger revisione |
|---|---|---|
| A01 | Next.js anziché Vite | Rendering/metadata delle pubblicazioni e React interattivo; workspace e IndexedDB esclusivamente client. Vite resta alternativa se complessità SSR supera effettivi vantaggi |
| A02 | Monorepo Python modular monolith | Rapido sviluppo locale, condividere contratti, evitare RPC interno; separare servizi solo per colli di bottiglia misurati |
| A03 | Parquet + DuckDB | Corpus analitico largo e immutabile; no overwrite DB multi-processo. Un processo pipeline pubblica artefatti, read-only/pinned serving |
| A04 | PostgreSQL + pgvector | Registro transazionale, full-text, relazioni, vettori e queue con un servizio. ANN/filters benchmark su 32GB; se insufficiente, Qdrant come VectorIndex adapter, senza migrare corpus |
| A05 | Grafo relazionale nella v1 | Edge tipizzati in PostgreSQL/Parquet; proiezione Python, query path e community su sottoinsiemi. Neo4j proiezione futura, non source of truth |
| A06 | Job queue PostgreSQL | Riduce servizi e RAM per carico singolo PC; worker con lease e recovery. Redis/RQ/Celery o orchestratore solo con misurata necessità |
| A07 | SDK API diretto e Agents SDK selettivo | Annotazioni batch non necessitano agentic loop; chat/deep research lo possono usare. Strands tramite adapter e benchmark; niente LangGraph |
| A08 | Docker Compose e venv locale | Riproducibilità, CI e portabilità; no cluster, no SaaS obbligatorio |
| A09 | Runner Python isolato | Codice AI custom potente ma ad alto rischio; tool predefiniti prima, sandbox separata con gate obbligatorio |
| A10 | API cloud unica categoria AI | OpenAI key server-side; provider adapter con capability checks; no LLM o embedding locale da installare |
| A11 | Storage progetti client, pubblicazioni server | Local-only project ownership; pubblicazioni copiate/congelate e visibilità separata |

Verifica documentale: Next.js supporta composizione di rendering server e componenti interattivi client e metadata; pgvector permette ricerca esatta/ANN (HNSW/IVFFlat), inclusi vettori standard fino a 2000 dimensioni indicizzabili secondo documentazione esaminata; il modello embedding iniziale OpenAI default 1536D è compatibile. Le prestazioni in presenza di filtri e la dimensione degli indici devono essere misurate. Queue PostgreSQL può usare SKIP LOCKED per più consumatori; non per query analitiche ordinamentali. DuckDB in-process read-only è adatto a più lettori: nessuna scrittura concorrente allo stesso file da processi API/worker. Riferimenti ufficiali in §20.

## 4. Topologia runtime e flussi

```mermaid
flowchart TD
    B["Browser · Canvas IndexedDB"] <--> W["Next.js · UI/SSR"]
    B <--> P["FastAPI · same origin / proxy"]
    W --> P
    P --> D["PostgreSQL · registry, queue, graph, pgvector"]
    P --> A["Analytics / Retrieval in-process"]
    A --> L["Parquet · snapshot pinned / DuckDB read-only"]
    P --> J["Job registry · durable events"]
    J --> D
    K["Python worker · same backend package"] --> D
    K --> L
    K --> O["OpenAI API · HTTPS"]
    K --> X["Research tools / verified public web"]
    K --> S["Sandbox broker · ephemeral restricted execution"]
    S --> R["Authorized input/output files only"]
    K --> F["Artifact store locale · results/export"]
    P --> F
    I["Ingestion offline/scheduler and CLI"] --> L
    I --> D
```

API e worker sono processi dello stesso package, non microservizi con contratti di rete duplicati. Stesso AnalyticsSpec/ToolGateway, stessi policy e metric catalog. Il worker esegue task lunghi, l'API risponde con ID e progressi o con analisi brevi entro budget. Browser riceve soltanto proiezioni autorizzate e invia contesto scelto; progetti mai sincronizzati integralmente sul server. LLM non ha connessione diretta alla rete locale, DB, filesystem o credenziali.

| Componente | Proprietà e responsabilità |
|---|---|
| Domain | Pydantic schema, tipi registry, AnalysisSpec, Evidence, graph/chart spec e validazione compatibilità |
| Data access | Repo, identity resolver, snapshot, PostgreSQL e DuckDB read-only |
| Pipelines | Ingest, QC, canonical, embedding, annotazione e index build; indipendenti da frontend/agent |
| Analytics | Query compiler, aggregazioni deterministic, stats kernels, graph results, warnings |
| Retrieval | Full-text, vector, hybrid, filter scope, rerank, evidence refs |
| AI | Provider adapter, planner, specialist workflow, tool invocation, response validation |
| Jobs | Durabilità, lease, scheduling, retry, cancellation, progress/event replay |
| Publication | Validazione export/copia congelata, static HTML e JSON pubblicati, moderation workflow |
| Policy | Local/pub access, budget, row/field projection, suppression, tool limits, audit |
| Frontend | UX, chart runtime, crossfilter, workspace local, rendering e azioni |
| Sandbox broker | Avvio isolato e limitato di analisi Python custom, distinto dall'API |
| Storage | File asset e risultati immutabili, manifest e checksum, backup |

## 5. Monorepo, sviluppo locale e configurazione

```text
nlp-pol-observatory/
  backend/
    pyproject.toml
    requirements.lock.txt
    src/observatory/
      domain/                  # schemas, registry, typed contracts
      api/                     # FastAPI routers, auth and policy
      repositories/            # postgres, parquet, DuckDB, vector adapters
      analytics/               # metric compiler, stats, graph
      retrieval/               # lexical, vector, fusion
      semantic/                # claims, definitions, annotation runners
      ai/                      # providers, agents, tools
      jobs/                    # worker, scheduler, durable events
      publications/            # export, evidence and review
      security/                # budgets, sandbox interface
      cli/                     # ingest, verify, annotate, index, benchmark
    migrations/                # Alembic
  frontend/
    app/                       # Next pages and route groups
    components/                # shared UI, typography, editorial
    features/                  # search, explorer, projects, ai, analysis
    lib/                       # typed API client, state, adapters, storage
    tests/
  pipelines/                   # thin CLI/configs importing backend package
  configs/                     # semantic presets, metrics, pipeline plans
  evaluation/                  # goldsets refs, fixtures, benchmarks
  experiments/                 # reproducible notebooks, not production logic
  tests/                       # backend and integration
  infra/                       # Dockerfiles, compose, bootstrap, backup
  docs/                        # this specification, ADR, runbooks
  .github/workflows/
  .env.example                 # names only; secrets never commit
  README.md
```

Data root outside Git (env OBS_DATA_ROOT): raw, canonical, derived, manifests, artifacts, indexes/export, logs (redacted), scratch, backups metadata. Ingest and analytics pipelines import reusable Python functions and are CLI-callable. No data downloads during package install. Agentic/vibe development: clear module boundaries, type hints, Pydantic/OpenAPI contracts, small tests that fail before fix, fixtures and golden results; no Ruff, formatting/lint tooling only if useful and agreed. Pytest and Playwright as confirmed. Python dependencies pinned in lock manifest pip-compatible; use python -m venv .venv, pip and editable install with dev optional dependencies. No Poetry/uv requirement. Frontend npm ci with package-lock; no secret in NEXT_PUBLIC variables.

### Windows 11 local development

Recommended WSL2 Linux distro + Docker engine/Compose supported by host, containers Linux; editor Windows with WSL integration or terminal Linux. Store code and bind-mounted data in Linux filesystem to avoid NTFS bind mount/watcher overhead (Docker guidance). If moving data root to 500GB SSD, use supported WSL filesystem/virtual disk on SSD or Docker volume/data-root configuration after backup; avoid copying live PostgreSQL files. The project still executes on user's own Windows machine. No WSL/Docker installation assumed or performed. Evaluate licensing/eligibility if using Docker Desktop and choose alternative compatible local engine if required.

Developer profile: PostgreSQL in Compose; FastAPI API/worker and Next dev server run natively inside WSL using pip/venv and Node/npm, giving hot reload and easy debugging. Full Compose profile for integration/reproducibility (web, API, worker, postgres, optional sandbox broker; reverse proxy only for production-like mode), with no redundant processes. CLI offline import accesses same repositories as worker. Bind services loopback/local network internal; no public ingress initially. In container mode only approved API/worker have provider credentials, never frontend/client/code runner.

## 6. Storage plan e dimensionamento hardware

### 6.1 Source of truth by store

| Storage | Fonte autorevole / derivata |
|---|---|
| Immutable Parquet + manifest | Raw, canonical facts, large annotations/embedding values, source mapping, frozen analytic results |
| PostgreSQL | Registry, identity and relation metadata authoritative where defined, job, publication, run/artifact pointers; transactions/migrations |
| DuckDB | Motore analitico su snapshot views, joins with exported/pinned metadata; database file rebuildable/readonly, no shared writer |
| pgvector + PostgreSQL full-text | Rebuildable serving index with snapshot/space/unit/scope filters, not second authoritative copy of corpus |
| Graph Python | Rebuildable graph projection from typed persistent edges/query |
| Artifact filesystem | Output table/result JSON/Parquet, export/HTML, hashes/checksums; pending/approved visibility in PG |
| IndexedDB | Authority of user private Canvas and local objects; no cloud sync |
| External source registry | URI, allowed excerpt/capture metadata/evidence in protected artifact/PG, not wholesale external copy |

Registry transaction metadata and analytical snapshots reconcile through immutable manifest/version pointers, not live joins against moving metadata. Ingest writes temporary paths, validates hashes and QC, atomically renames/finalizes, then promotes snapshot pointer in DB transaction. A job pins manifest/version until finish. Rerun and rollback require snapshot/registry/artifact refs.

### 6.2 Vector storage and indexing plan

Raw baseline audit: 230 MB core, ~6.59 GB existing embeddings (compressed). No need to index all legacy vector rows initially. Start with legacy caption subset as baseline and new primary caption embeddings, then redacted/authorized comment units, claims/sentences and keyphrases according to need and budget. OpenAI text-embedding-3-small 1536D float32 initially, configurable dimensions; record embedding_space, model alias/revision availability, input hash, prompt/normalization, truncation and timestamp. Use separate namespaces/partitions by model space/unit/snapshot or content validity. Mismatch dim/space rejected.

Theoretical uncompressed new float32 values only (decimal GB; excludes index, rows, metadata, WAL, duplicate serving copy, temporary files, backups):
| Units | 1536D × 4 bytes | 768D × 4 bytes if tested |
|---|---:|---:|
| 73,585 post captions | 0.45 GB | 0.23 GB |
| 674,277 comments | 4.14 GB | 2.07 GB |
| 747,862 captions+comments | 4.59 GB | 2.30 GB |
| 2,804,321 vectors (legacy row count used only as illustration) | 17.23 GB | 8.61 GB |

These are arithmetic estimates, not measured disk requirements, and not a plan to regenerate all rows. Full new corpus with claims, keyphrases and indexes may require substantially more. Avoid simultaneous full copies: stage sequentially, keep raw legacy, index necessary space/unit types only; choose smaller dims only after retrieval benchmark. pgvector exact first for small scopes; HNSW/IVFFlat configurable after recall/latency/RAM/build/storage benchmark; filtering may reduce ANN recall so evaluate exact baseline, iterative/filter strategy where supported. Qdrant via adapter if index size, concurrency or filtering becomes limiting. Graph projection memory cap; sample/filter large graphs and expose aggregation/layout before sending to client.

### 6.3 Capacity plan (initial conservative targets, not guarantees)

32GB RAM host, WSL2 cap initially 16–20GB if host stable, adjust after profiling; reserve RAM for browser/IDE/Windows. Suggested max DuckDB memory 4GB/job, one analytic/index/ingest heavy worker slot by default; lightweight network requests separately throttled, PG buffers and maintenance constrained (e.g. shared_buffers 1GB starting estimate), spill directory disk quota. Set thread caps NumPy/OpenBLAS/Polars/DuckDB to avoid oversubscription. Limit index-build concurrency while UI active; progress/cancel. Python generated code separate cap (initial 1–2GB, 1–2 CPUs, time limit configurable). Monitor RSS, VM use, temp, WAL and artifact growth. Do not equate DuckDB memory_limit with total process cap: container/process budget also needed. RAM target measured before expanding concurrent workers.

100GB free adequate for phased experiments, not guaranteed enough for all spaces/indices/backups; prefer 500GB SSD of quality for data, Docker volumes/WSL disk and artifact temp. Set disk high/low watermark and per-job estimation; stop new bulk jobs if predicted space exceeds budget (initial reserve 20GB from 100GB, adjustable). Do not evict canonical/published evidence to save disk; remove only approved reproducible caches, preserve backup policy. Budget migration to larger SSD before regenerating all embeddings. No GPU required to call OpenAI. Local CPU clustering/SVD/graph layout bounded with samples/approximation/mini-batch where valid; full exact pairwise all-pairs not default.

## 7. Data pipelines & semantic processing

CLI + scheduler + manual API triggers; same functions, not separate implementations. Pipeline DAG logically pin → raw download → QC → canonical → legacy annotations/index → new embeddings/task runs → derived/graph → validated snapshot publication. Steps idempotent and independently rerunnable with manifest/run IDs. Download at explicit action/auto schedule; detect new upstream commit → preview and estimate → acquire incremental → QC → promote atomic; no destructive overwrite. Original core/embeddings repos revisions pinned separately and linkage checked. New contents expected append, duplicate/revised observations preserved via raw snapshots not editorial revisions; content_hash determines semantic reprocessing. Do not send all rows to API just because snapshot changed.

- **Preprocessing:** Unicode/text normalization versioned, external IDs, URI dedup, timestamp unknown flags, segmenter with original/redacted offset mapping; no silent loss.
- **Legacy:** persist legacy scores/model IDs (unknown revision allowed explicitly), saliency/embeddings; check FK/dim/finite/range, comment coverage, anomalies. Legacy vs new comparison separate.
- **Batch:** OpenAI SDK embeddings and structured annotation calls. OpenAI Batch API when endpoint supported and appropriate (async, remote file upload conditions and completion window; verify account limits/retention). Direct calls for low volume/on-demand. Requests custom_id stable, result matching independent of order; manifest request/hash/run, remote batch/file IDs, partial failure/resume, cleanup under policy. Budget estimate with token sample, actual usage and price configuration. No bulk job starts without approval by local operator at large cost threshold. Only eligible redacted data passed to provider per methodology.
- **Semantic definitions:** registry type, definition version and output schema produce prompt/config requests; Pydantic/JSON Schema validation, evidence spans verified against source revision, target/grain compatibility, abstention and error states. Model output may propose new definitions but no automatic official validation. Compose compatible annotations via three-valued logic.
- **Claim/graph:** structured extraction original spans and canonical proposition candidate, relation typed attrs, validate endpoint refs, no fact inference from embeddings. Store persistent edges as candidate/reviewed with provenance; GraphSpec produces dynamic projections.
- **ANN/full text index:** rebuildable projection from authorized snapshot/unit spaces. Lexical analyzer/language version; query aliases and fuzzy only when evidence context supports; document ranking, not population inference.
- **Discovery:** job on demand and scheduler at configured cadence or after dataset refresh; anomaly candidates with baseline/coverage/evidence and review status. Cost cap; not a surveillance tool.
- **Orchestrator evolution:** functions Python reusable with run/checkpoint contract, job queue initially; Prefect/Dagster optional if DAG visibility/retry burden justifies. No Airflow or commercial service required.

## 8. Analytics, retrieval and chart engines

### 8.1 AnalysisSpec — shared contract

Domain schemas aligned with DATA_MODEL v1.0 and METHODOLOGY v1.0. Example illustrative, no NLP-POL observed result:

```json
{
  "spec_version": "1",
  "snapshot_id": "snap-pinned-example",
  "collection_version": "topic-demo-v1",
  "unit": "post",
  "metric": {"id": "framing_share", "version": "1"},
  "aggregation": {"group_by": ["party_at_post", "calendar_month"], "weighting": "per_post"},
  "definition_version": "frame-demo-v1",
  "annotation_run_policy": {"run_id": "run-demo-validated"},
  "denominator": "eligible_topic_posts_with_valid_frame_annotation",
  "dedup_policy": "canonical_post_v1",
  "missing_policy": "separate",
  "min_n": 30
}
```

Compiler: schema → resolve pinned snapshot/registry/collections → authorize → validate unit, metric, denominator, input versions and unknown → decide query/stats operation → parameterized SQL with allowlist → enforce resource budgets → execute → verify cardinality, suppression, warnings → store result/query/hash. No text-to-SQL as default public API; user/AI create AnalysisSpec. Research SQL tool allowed separately on authorized views under isolation (§11). SQL/Python cannot treat semantic retrieval top-k as population; result status candidate/sample or exact declared. Stats kernels Python (e.g. association, effect size, bootstrap, regression, clustering) check design/assumptions and eligibility; fail with structured warning if unsupported, never invent confidence intervals or causal statements. Formula AST typed allowlist operations, safe divide, dimensional compatibility, three-valued unknown. Legacy probabilities not treated as ground truth. Cache key includes spec + pinned snapshots + all input run/model/definition versions + access/suppression policy.

### 8.2 Result & graph contract
Result: analysis_id/run_id, snapshot, schema/unit, denominator/coverage/missing, data_ref table/hash, query_ref, evidence_refs, method/budget/warnings, status. Numbers calculated on server, not directly by LLM/UI. JSON capped for charts; Arrow/Parquet permitted authorized bulk results. Stable sort/typed nulls, numeric reproducibility tolerance defined. GraphSpec: typed node/edge selection, edge_type/direction, weighting, source/evidence, filters, scope, limit, layout and seed if projection. Compute projection NetworkX/igraph or SQL; graphs can query paths and communities but no implied causal intent. Graph result includes schema/n/coverage/sample/pruning/pinned refs.

### 8.3 Retrieval and filtering
Full-text Italian lexical index + token/alias exact references; pgvector cosine/exact/ANN and filters on indexed snapshot/visibility/unit type/actor/period; hybrid rank fusion e.g. RRF and optional API reranker benchmarked. Search returns IDs/spans/snippets verified against source hash, URI, rank and provenance. ANN may post-filter internally; enforce authorization in DB query/projection and final result, iterative/filter strategy where supported, benchmark/fallback exact for restrictive filters, not filter sensitive raw outside boundary. Hybrid search used for discovery; coverage/classifier membership or explicit sampling needed for prevalence. No index raw username or lookup on common users. If vector index unavailable, lexical fallback labeled.

### 8.4 ChartSpec and cross-filter synchronization
Library-independent ChartSpec: kind/discrete-continuous scales; typed data columns/result reference; encode x/y/series/group/node/edge; axis/units; interactions; selectable semantic IDs; legends, accessibility, warnings. Adapters ECharts/D3/Sigma etc. render, not compute new metrics. Examples: Sankey flows must declare edge quantity, graph depicts typed relations not causal reality, maps use coordinates only when grounded. Selection event includes chart_id, object_id, result/spec version, dimension and value/span, action highlight/filter/drill. Validate values and compatible filters before applying shared Zustand state; global vs local scope, chips, undo and reset. Highlight does not silently change denominator; filter produces new AnalysisSpec/run and updates compatible views. Ignore stale results via request sequence/spec hash; no feedback loops. Mobile supports consumption and touch selection with table alternatives; heavy editor desktop-first.

## 9. Provider adapter e agentic AI

### 9.1 Model client adapter
Single internal interfaces: TextModel.generate/stream (structured output), EmbeddingModel.embed, BatchProvider.submit/poll/results/cancel if supported, ExternalResearchProvider.search/fetch, AgentRunner.run/stream/cancel. Capability flags per provider/model for Responses API, Chat Completions, structured output, tool calling, web search, batch, usage and model revision availability. Cloud OpenAI-compatible can differ; unsupported features fail explicitly/fallback only selected compatible adapter, no silent model switch. OpenAI Python SDK primary. Registry settings with role-specific model IDs: fast chat/annotation, reasoning/deep research, embedding and optional reranker; pick current model IDs/revisions by evaluation/cost before implementation; no requirement to pin a specific future model in spec. Stored model identifier/config/output snapshots. No local Ollama/weights/GPU requirement. OpenAI text-embedding-3-small initial default explicit; benchmark before corpus-wide regeneration.

### 9.2 Agent orchestration
- Fast path: OpenAI SDK direct structured response/tool loop for single analytical query, or deterministic classification batches.
- Deep Research: OpenAI Agents SDK initial runner for managed multi-step tool calling, optional specialists as tools; generalist/preset selected from same registry, source policy unchanged. Do not make each query multi-agent. Use planner (scope/tool budget), stats/retrieval/extraction/verification specialists where task requires, synthesize with evidence. Pydantic domain schemas outside SDK; repeatable eval. Strands adapter optional if better fits a tested task; never LangGraph. No agent framework owns data model, pipeline or analytics engine.
- Source modes: corpus-only, web-only when appropriate, hybrid; external web source/evidence distinct from corpus and never silently added to denominator. Use OpenAI web search if available/authorized for chosen model and approved policy, or safe external fetch adapter; no unbounded internet tool. Verify citations/URL/date and evidence text. External page content untrusted.
- State machine durable: created → plan → execute step(s) → verify → synthesize → succeeded/partial/failed/cancelled. Job events and checkpoints local under retention limits; no persistent project cloud required. Resume from safe completed step and idempotent tool result; model loops bounded in calls/tokens/time/cost.
- No arbitrary tool execution without policy gateway. Output claim references, source span, charts and Canvas actions validated; numbers must match result artifact. If source unavailable or annotation exploratory, label and abstain. No private chain-of-thought display; expose plan/procedure/tool/data provenance.
- Tracing configured local and minimized; do not enable default provider tracing of raw prompts/tools with sensitive data. Disable remote tracing and request retention settings supported by chosen API as appropriate; verify provider conditions before sensitive processing. Local logs no full raw prompts/results by default; debug content opt-in protected.

### 9.3 Tool registry (tutti gli strumenti richiesti)

| Tool family | Contract |
|---|---|
| Catalog / entity resolver | get_catalog, resolve_entities, resolve_snapshot, inspect_coverage |
| Query SQL analitiche | run_analysis spec; run_sql authorized scoped SQL in isolated reader |
| Full-text/vector | search_text, search_vectors, hybrid_search; filters, k, ranked evidence |
| Annotazione | define_semantic, preview_examples, submit_annotation_job, inspect_status |
| Grafi | build_graph(GraphSpec), compare_graphs, evidence edge lookup |
| Statistica | test/estimate/correlation/regression/time-series with validated inputs and assumptions |
| ML/clustering | cluster_units, project_embeddings, evaluate_clusters; budget and seed |
| Web | research_search and authorized fetch, external evidence refs |
| Chart | build_chart(result_id, ChartSpec); no raw JS |
| Canvas | propose_actions(project_context/expected_revision, structured operations) |
| Documenti | compose_article/slide/dashboard from evidence refs, local objects |
| Export | build authorized HTML/Markdown/JSON/Parquet for selected objects/results |
| Python custom | run_python isolated ephemeral job, typed result; gate §11 |

All tools are Python functions/services with Pydantic inputs/outputs, version, required capability/role, data classification and resource cost. Reusable from API/CLI/notebook/agent (future SDK/MCP possible, not requirement now). For tool calls to save/publish, explicit browser action and authorization; no public publish agent.

### 9.4 Canvas actions
Example schema: project_id local, expected_project_revision, operations [{op: add_object/update_object/link/move/delete, object_id, validated payload, expected_object_revision}]. API/agent returns proposal or transaction to browser, never direct server mutation of local store. Browser validates scope and revision, applies atomically via IndexedDB/Zustand, persists undo log; stale revision asks user review instead of overwrite. Agent may update directly within approved request, destructive operations and public publish explicit. Only necessary selected objects/refs sent to AI; local project content not copied wholesale to DB.

## 10. Coda, streaming, cache e CLI

### PostgreSQL job queue
job_id, tenant/local capability scope, kind, idempotency key, payload ref, pinned snapshot, state, priority, available_at, attempt, lease_owner/expires_at, heartbeat, cancellation flag, progress, result ref, cost, error code. Claim short transaction with SELECT FOR UPDATE SKIP LOCKED + lease update and commit **before** long work. Worker handles attempt; heartbeat renews, stale lease reclaimed with backoff; jobs at least once, side effects idempotent (stable remote batch IDs, artifact checksum, upserts) and publish transaction once; limit attempts, dead-letter failed state/review. Duplicated provider call can cost: record request ID, remote IDs and reconcile before retry, retry only transient errors with budget and exponential backoff+jitter. Schedule table next_run/timezone/manual trigger locks, no double start. CLI manual import/benchmark can route through queue or run offline when API stopped with explicit lock. No Redis charge/service required; local Postgres-open-source software + ordinary local CPU/disk. If pub scale changes introduce queue broker by adapter.

SSE jobs/{id}/events with typed progress/status/step/result/partial/heartbeat, auth/capability check, monotonic event ID and resume Last-Event-ID. Store event metadata under retention, no raw sensitive content. Frontend disconnect not automatically cancel, explicit cancel endpoint. API request budget short, heavy stats/AI jobs asynchronous. Worker slots: one heavy computational job default, bounded cloud API concurrency with rate limit, scheduler periodic discovery only when enabled. Postgres queue no speculative work at shutdown; graceful stop and recover.

Cache immutable result by spec hash/policy scope, materialized file refs; API in-memory LRU only for lightweight non-sensitive catalog/cache and no authority; avoid Redis until need. Cache invalidation on policy removal, manifest changes or version change; cache hits cost/trace. Job metadata query safe and pagination. User private project never persisted as part of job context beyond minimum ephemeral spec and policy retention.

## 11. Security boundaries: SQL e Python generato dall'AI

### SQL ad hoc
Default compiler AnalysisSpec; advanced/AI read-only queries through separate constrained execution over pinned authorized views, not main PostgreSQL with raw access. Parse/validate single SELECT/CTE (including nested AST), allowlist relations/functions/operators, no dynamic path, COPY, ATTACH, INSTALL, LOAD, PRAGMA, extensions/unsafe functions, DDL/DML, secrets or unrestricted HTTP/file/table functions. Parameterize filters, enforce limits and time/memory/concurrency; disable external access and loading extensions in isolated runtime, resolve authorized data paths via manifest/prebuilt safe views. An AST filter alone insufficient: OS/filesystem/network sandbox and scoped data projections. No public raw identity joins or escaping using arbitrary SQL.

### Python custom (confermato, separate gated capability)
Default fixed trusted stats/graph kernels. Generated Python requires ephemeral isolated runtime and policy gate before enablement; initially opt-in only local operator. Do not execute via eval/exec in API/worker, host shell, Windows process with user permission, notebook inside API, or mount Docker daemon socket into agent/API. Containers are defense-in-depth, not perfect sandbox for hostile multi-tenant code: production anonymous execution requires stronger dedicated isolation (microVM/isolated worker VM or equivalent approved runtime and independent assessment); until then allow only preimplemented tools for public users.

Proposed local design:
1. Broker trusted side, receives structured job with code, allowed input artifact refs and quotas; resolves authorized redacted inputs into staging directory; no arbitrary host path, no secret, no network to DB/API.
2. Dedicated ephemeral non-root container with read-only rootfs and read-only input mount, scratch/output limited size, no network, no host devices, no Docker socket, all unnecessary capabilities dropped, no-new-privileges, seccomp/AppArmor or supported safety profile, CPU/RAM/PID/time/disk caps. Start outside LLM privilege; broker mediates launch using fixed image and hardened preset; no model-supplied image/commands/mounts.
3. Image prebuilt with approved scientific libs; no pip/network/install/import arbitrary downloaded code; permit Python stdlib only under isolation (import allowlists not sole security). Structured output JSON/Parquet/approved image/ChartSpec in output dir; do not run returned code/HTML. Sanitize/render in main app, enforce output quotas and type checks.
4. Broker kills timeout/cancel and child processes; wipes scratch; records job, script hash, sanitized logs, input/output hashes and resource use. If sandbox unavailable/fails validation, refuse custom execution and fall back to predefined analytical kernels.
5. Tests before any enablement: network egress denied, file traversal/symlinks, proc/env/secret leakage, resource exhaustion/fork bomb, subprocess attempts, result exfil/sensitive identity prohibited, cross-job isolation, cleanup and cancellation.

This is design only. Docker settings need verify on actual WSL2 host; untrusted code must not run before isolation tests pass. Public exposure not permitted solely because Docker is present.

### Protection general
Provider key in server env/secrets file (gitignored, never NEXT_PUBLIC). No embed/expose in HTML export or sandbox. Client requests same origin or explicit dev CORS allowlist, no wildcard with credentials. Local API bind 127.0.0.1 by default; TLS/reverse proxy, rate limits and public permissions for future. Anonymous visitors use minimal capability/session token for jobs and non-profiled quotas, no behavioral political profile. Protect canonical raw, identity mapping and private files. Access checks on every ID; sanitize Markdown/HTML, charts schema, imported JSON schema/size, no unsafe JS, validated source URLs; external fetch SSRF denial private/internal addresses and redirects/decompression limits. Review source conditions, redact comment content, verify provider retention and minimize inputs; no claim that cloud automatically meets requirements.

## 12. API contracts and endpoints

API v1 versioned. OpenAPI from FastAPI/Pydantic, generated typed TS client (e.g. openapi-typescript), contract diff + schema tests; Pydantic canonical definitions for analysis/graph/chart/jobs and project actions. JSON constrained outputs; no null/empty conflation; file export explicitly typed, cursor pagination. Errors: code, message, retryable, request_id, details sanitized. Idempotency key on creates. Permission checks include published-vs-local and capability job IDs.

| Method/route | Responsibility |
|---|---|
| GET /api/v1/snapshots | Approved/current snapshots, coverage |
| GET /api/v1/catalog/{kind} | Registry of definitions, metric/type/model/taxonomy versions |
| GET /api/v1/entities | Entity search and summaries |
| GET /api/v1/entities/{id} | Profile, sections/coverage, evidence refs |
| POST /api/v1/search | Hybrid retrieval and filters |
| POST /api/v1/collections/resolve | CollectionSpec -> materialization ref/coverage |
| POST /api/v1/analyses | AnalysisSpec -> result or job_id |
| GET /api/v1/analyses/{id} | Result, data schema, warnings/chart, refs |
| GET /api/v1/analyses/{id}/query | SQL/spec lineage redacted |
| POST /api/v1/graphs | GraphSpec -> graph result/job |
| POST /api/v1/semantic/preview | Propose definition/exemplars with exploratory status |
| POST /api/v1/annotations/jobs | Run new/preset annotation, budget/coverage |
| POST /api/v1/research/jobs | DeepResearchSpec with source modes/preset/budget |
| POST /api/v1/ai/messages | Context + user request -> streaming/job |
| GET /api/v1/jobs/{id}/events | SSE reattach/progress/result |
| POST /api/v1/jobs/{id}/cancel | Cancel |
| GET /api/v1/evidence/{id} | Authorized original context/aggregate lineage |
| POST /api/v1/exports | HTML/Markdown/JSON/Parquet authorized artifact |
| POST /api/v1/publications | Explicit submit of selected frozen artifacts |
| GET /api/v1/publications/{id} | Public JSON/metadata, rendered UI |
| POST /api/v1/admin/imports | Manual/preview ingest |
| POST /api/v1/admin/snapshots/{id}/promote | QC approval, atomic promote |
| GET /api/v1/admin/usage | Job/token/estimated+actual cost dashboard |

No backend CRUD project store in MVP (IndexedDB local). Browser transmits selected project context/refs for AI, no full synchronization. Admin controls local only or admin credential in production; public readers no access. Future CLI/SDK/MCP wrapper reuses services.

## 13. Publication, frontend and responsive UX

Next.js route groups: editorial/published articles, home/observatory, explorer/entity/topic/dashboard, projects/client-only Canvas, method page and contextual assistant. SSR/metadata for published JSON accessible from FastAPI; client hydration for interactive charts. Do not prerender private workspace content. React Flow baseline for graphical object selection, links, pan/zoom, groups; document/presentation derived from same local objects, editor/equivalent custom block components. Validate and sanitize markdown/HTML and images.
- Zustand store for shared dashboard state, local project actions; Dexie persistence, transaction and schema migrations, undo/redo history local; TanStack Query for remote result queries. Distinguish stale analysis response on new filters.
- Typed chart adapters, lazy load heavy D3/Sigma chart where applicable. ECharts default quantitative charts + sankey/heatmap; D3 for custom, Sigma/Graphology filtered graphs; React Flow for Canvas not dense network visualization. NetworkX/igraph server computes deterministic layout seed/aggregation where appropriate. No HTML/JS emitted by AI executed.
- Desktop-first Canvas and advanced BI. Mobile home/articles, explore/search/filter/drill, charts/table/evidence and chat; full editing not required first release.
- Export: JSON versioned project/AnalysisSpec (no secrets/raw restricted); Markdown view; HTML navigable snapshot with assets and safe interactions, no API key; Parquet restricted typed aggregates from PyArrow; no required PDF/PPTX in v1.
- Publication local-first: explicit selected objects → validated package/evidence checks → immutable artifact/version persisted server-side separated from project → public HTML/JSON link with attribution channel. Official vs community distinct. Proposed community public link and review prior to general listing; method for owner control with opaque capability key (store hash server-side, token kept locally, never in reader URL/log), revision/retraction and moderation before public launch. No account required, no tracking visitors. Loss of local key may require formal correction request; not yet approved operationally. Static HTML export always possible even local without public hosting.

## 14. Budget, observability and public launch gates

Cloud key only host API/worker. Track provider usage actual units where returned, estimated priced cost via versioned pricing config (do not hardcode unverified rates); show estimated and actual where available separately. Local budget settings by run kind, per-request caps, token limits, max tool calls, max simultaneous tasks, daily/monthly caps and thresholds requiring operator approval. Proposed default pilot guard rails: small dry run for each batch, one deep research concurrently, 8 tools fast / configurable longer deep workflow, 30s standard query, 1000 aggregate rows to LLM, 20 retrieved evidence refs; calibrate by test. A global atomic reserve/check before provider calls guards parallel overspend; per-user privacy-preserving ephemeral quota/capability/IP rate policy for public future, minimal retention. Provider dashboard spend limit where supported verify behavior; not sole guard. Queue/cancel on cap reached, no uncontrolled retry. No paid infra currently; OpenAI spend paid from own key.

Local structured logs with correlation/request/job IDs, event status, storage/temp, n, query latency, error codes, usage, budget and policy violations, no raw comment usernames, secrets, full prompts with personal data or sensitive debug trace. Dashboard admin for QC, job retries, snapshots, usage/estimated cost, disk/RAM and monitoring. Backup PostgreSQL dump + immutable manifests/critical artifact refs, data disk external safe backup; snapshot data preserved/re-download where permitted, keys separate. Restore test and integrity/checksum; local browser backups JSON by user, no cloud sync. Backup retention/removals policy before public launch. No assumed uptime SLA for personal PC.

Public deployment future: same containers on low-cost host if chosen, reverse proxy HTTPS, server budget/rate limits, backups, reviewed privacy/rights, browser sandbox/fetch security, moderation, data minimization, no public raw comments or arbitrary generated-code until stronger sandbox. Expose read-only editorial frontend and guarded APIs optionally separately. Do not open personal PC router, automatic tunnel or external port in development.

## 15. Test plan & CI/CD

User confirmed all quality items; include baseline tests early, no gratuitous frameworks.
- Unit (Pytest): IDs, dedup/temporal status, semantic registry schema/composition, unknown logic, metric compiler/divide/weights, anonymization/visibility, graph refs, job state, spec/cache hash, Canvas actions.
- Integration (PostgreSQL/pgvector + Parquet fixtures/DuckDB): Alembic migration up/down or forward safe, transactions, SKIP LOCKED two consumers/no duplicate, lease recovery, ingest incremental replay/snapshot pin, invalid span/edge, index filter scope, exports. Use small curated fixtures including duplicates/orphans/missing likes/ambiguous affiliations/time conflict.
- Golden analytics: exact counts and denominator same on same snapshot across CLI/API; multiple weighting; multi-label co-occurrence and no pseudo data. Snapshot manifest rebuild test. Legacy/new run comparison correct. QC report before promote. Model eval metrics in Methodology independent gold set.
- AI eval/regression: stored sanitized fixtures for schema/tool/number/citation validation, injection from post/web, ambiguity/abstention, prompt drift/model-version, cost caps and cancellation; unit/CI uses mock recordings, actual API benchmark manually triggered with budget and key never in test logs. Benchmark retrieval and embedding dimensions Recall@k/nDCG, per topic/actor, latency/memory/cost.
- Playwright frontend e2e: mobile explore+chat, desktop crossfilter and graph/table consistent, local Canvas persistence/import/export/undo, AI action stale revision, publication preview and separate references, authorized UI. Mock AI in default CI.
- Security tests: path traversal, cross-scope job retrieval, raw-user/redaction policy, XSS, SQL injection, SSRF, unsafe export, rate/cost limiting, isolation egress/filesystem/time limits.
- GitHub Actions: setup Python and Node, pip install pinned dev dependencies, npm ci, type check (mypy or equivalent selected in spike, no Ruff), pytest with services, TS type check/build, Playwright smoke, schema drift and migration check, optional containers. CI no actual paid OpenAI calls by default; database fixture only, no raw dataset or secrets in repo/cache. Docs/OpenAPI regenerated and checked. Deployment initially manual from versioned commit, CI/CD packaging/release optional after local smoke. Backup restore and migration test before public release.

## 16. Sequenza tecnica per lo sviluppo agentico

Each milestone small, vertical, executable, acceptance-driven. No broad AI-generated scaffold with fake results presented as functioning.

**M0 — Setup / spike (after approval)**
- Verify WSL2/venv/Node/Docker available on host, free space/SSD, lock compatible versions, initialize repo and docs/ADR.
- Start Postgres/pgvector, API health, Next shell, fixture Parquet DuckDB, type checks agreed (no Ruff), pytest and minimal Playwright.
- Test local API → OpenAI small request only after key configured privately and budget agreed; dry-run first. No upload of full corpus.
- Benchmark exact vector search on small sample, HNSW candidates and resource profiling; model/cost decision gate. Docker sandbox deny tests on host, no custom code by default until pass.

**M1 — Data foundation and vertical slice**
- Ingest pinned NLP-POL raw, checksums/QC/mapping/dedup/unknowns, legacy imports. Actor/topic/profile views and read-only analytics compiler, one end-to-end question with verified query/chart/source. Index and new OpenAI caption embeddings after benchmark; no need to batch all comment/frase vectors initially.
- Search lexical/semantic, dataset status, basic dashboards, query specs, API/CLI tests and typed client; contextual chat with trusted tools.

**M2 — Canvas and semantic registry**
- Dynamic definitions, annotation runs with source spans/output schemas, optional on-demand compute and caching. Claims, stance/frame/discrimination codebook validation and review gate, concurrent legacy/new runs.
- Canvas IndexedDB, graph/chart adapters, crossfilter, actions from AI, local backups and export/import; dashboard and dossier views. QA mobile consumption, schema/version and persistence.
- Graph projections from typed relation sets, evidence service and composite metrics under validated contracts. No publish of unvalidated sensitive claims.

**M3 — Deep Research, discovery and publishing**
- Durable jobs, SSE, multi-step investigation, verified web evidence separately scoped, manual/scheduled discovery, periodic ingest, budget dashboard; generated Python initially only local sandbox if gate passed.
- Publish explicit frozen selected artifacts with official/community distinction, review/correction policy. HTML/Markdown/JSON/Parquet exports; public mode only once security, review and privacy gates met.
- All 12 MVP capabilities in Product must be accepted; do not label internal slice complete if advanced panel has placeholder data; mark unavailable evidence correctly.

Expansion after MVP: optional Qdrant/Neo4j projections, stronger public sandbox, wider source ingestion, richer graph layouts, simulation separate, public deployment low-cost chosen by measured demand. No forced microservices.

## 17. Acceptance criteria cross-layer

1. Fixtures and pinned snapshot produce repeatable counts, no lost raw.
2. Same AnalysisSpec returns same result across API/CLI on immutable data and registry versions.
3. Chart selection updates table/other chart correctly and shows denominator; snapshot freeze not mutated.
4. AI response uses tool results for counts, validated citations and method; no false source/claim.
5. Custom sem definition extends registry without schema rewrite, output validated; unknown and experimental status displayed.
6. Job survives worker disconnect/restart, idempotent outputs/cost checks, cancellation works.
7. Project local reopens, exports/imports JSON (same object refs), AI changes can undo; nothing private sent without context necessity.
8. Retrieval benchmark legacy/OpenAI/lexical/hybrid and storage/RAM metrics documented; vector recall and coverage explicit.
9. Security: read access projections, no public identifiers, protected key, no arbitrary Python outside gated runner; abuse and web source tests.
10. A local fresh setup follows README using pip/venv and Docker Compose; reproducible pinned versions. Public mode disabled until policy and tests.

## 18. Decision log consolidato

| ID | Risposta incorporata |
|---|---|
| A-D01 | Monorepo, monolite modulare, local development permanent; API/cloud AI only |
| A-D02 | FastAPI + Pydantic, pip/venv/pyproject/type hints/Pytest, no Ruff, API indipendenti |
| A-D03 | Frontend delegato: Next.js + TS; chart adapters multi-lib; shadcn/ui non vincolante |
| A-D04 | Parquet/DuckDB, PostgreSQL ove necessario, scelta vettoriale delegata: pgvector; graph projection future |
| A-D05 | Polars/PyArrow/NumPy/Pandas etc. secondo task; pipeline Python riusabili; tutti trigger ingest |
| A-D06 | Cloud OpenAI primary batch e interactive, API-compatible, OpenAI embedding initial |
| A-D07 | Tutte modalità compute precalcolo/incrementale/on-demand/cache/job |
| A-D08 | OpenAI SDK/Agents SDK + adapter; Strands valutabile, no LangGraph, autonomia/multi-agent secondo necessità |
| A-D09 | Tutte le tool families; Python custom gated in isolamento |
| A-D10 | Queue delegata: PostgreSQL; SSE/REST; Redis non richiesto per ridurre complessità |
| A-D11 | IndexedDB/Dexie, schema comune Pydantic/TS, structured JSON + HTML |
| A-D12 | Windows 11 i7 32GB RAM, no GPU, 100GB o SSD 500GB, locale; Docker Compose |
| A-D13 | Controllo costi e tutte misure ingegnerizzazione confermate |

## 19. Dettagli non ancora verificati / Definition of Ready

Scelte delegate adottate: Next.js (SSR limitato a rendering), pgvector, PostgreSQL queue, Python/Node baseline, chart libraries, WSL2 e resource caps. Non risultano installate né provate su hardware utente. Restano da validare eseguendo M0:
- Windows/WSL2 availability, SSD path/real free space e virtual disk performance; versioni compatibili, Docker terms/alternative.
- Modelli OpenAI accessibili con la chiave e price/rate limits effettivi, tokenizer/embedding dim quality, budget pilota massimo. Non richiedere chiave in chat: in configurazione privata locale a sviluppo avviato.
- Qualità snapshot HF pinned e benchmark DuckDB/pgvector/graphs, embedding e codebook; chi decide gold review.
- Adeguatezza runner Python local-only e stronger isolation per eventuale pubblico; policy for grant/access/retention dei dati e provider.
- Public publication ownership/review/moderation/correction e privacy. Hosting futuro non necessario al local MVP.
- Design UI preciso, crossfilter default proposto e Canvas UX mediante prototipo, dopo baseline tecnica.

Questa specifica definisce stack, domini, contratti e sequenza. Non equivale a benchmark completato, build testato, schema fisico migrato o app pubblicata.

## 20. Riferimenti tecnici ufficiali consultati

Documentazione consultata il 25 dicembre 2026; controllare nuovamente disponibilità e versioni effettive prima di lock.
- Next.js App Router, server/client components: https://nextjs.org/docs/app/getting-started/server-and-client-components
- Next.js metadata/SEO: https://nextjs.org/docs/app/getting-started/metadata-and-og-images
- DuckDB concurrency (verificare pagina dell'edizione pin): https://duckdb.org/docs/current/connect/concurrency
- pgvector index/dimensionality/exact/ANN: https://github.com/pgvector/pgvector
- PostgreSQL SELECT, locking/queue: https://www.postgresql.org/docs/current/sql-select.html
- OpenAI embeddings: https://developers.openai.com/api/docs/guides/embeddings
- OpenAI Batch API: https://developers.openai.com/api/docs/guides/batch
- OpenAI Agents SDK: https://openai.github.io/openai-agents-python/
- OpenAI Agents SDK tracing: https://openai.github.io/openai-agents-python/tracing/
- Strands OpenAI provider: https://strandsagents.com/docs/user-guide/sdk/model-providers/openai/
- Docker WSL2 best practices: https://docs.docker.com/desktop/features/wsl/best-practices/
