# IguanIA · Plan de producto

## Estado de ejecución

La prioridad actual es la IA aplicada en modo asistido. Las siete etapas y sus criterios originales se conservan en la sección 05. Las fases de infraestructura siguen abiertas.

| Etapa | Disponible | Pendiente |
| --- | --- | --- |
| 1 | FastAPI, esquema PostgreSQL y migración probada localmente | Verificar en Supabase, roles y pruebas entre dos comercios |
| 2 | Catálogo, Excel y CSV | Verificación con 1.000 referencias |
| 3 | Pedido editable, historial, PDF y comprobación de precios | Historial por cliente y revisiones |
| 4 | Extracción con OpenAI, Tool Calling de solo lectura, búsqueda híbrida con pgvector y RRF, alias revisados y primera evaluación | Validación independiente con 200 casos |
| 5–7 | Planificadas | Multimodalidad, VES, canales públicos y piloto |

**Próximo experimento.** Preparar 200 casos, reservando una parte sin usar para ajustes. Comparar texto y vectores con y sin sinónimos, además de la fusión. Medir Recall@5, primera posición, falsos positivos, coste y latencia. Separar errores de extracción, búsqueda y aclaración.

[Guía del flujo de IA](ARQUITECTURA.md#interpretación-asistida) · [Evaluación reproducible](tests/eval_iggy.py)

## Pendiente de hacer · Arquitectura multiproveedor y benchmark

- [ ] Definir el contrato `ProveedorIA` con adaptadores para OpenAI, Claude y Gemini que devuelvan `PedidoExtraido`.
- [ ] Comparar los tres proveedores con los mismos pedidos etiquetados, incluidos regionalismos venezolanos, cantidades ambiguas y medidas incompatibles.
- [ ] Medir precisión de extracción, datos inventados, latencia p95 y coste por pedido. Evaluar la selección de herramientas cuando esté disponible Tool Calling.
- [ ] Documentar resultados, modelos y condiciones de prueba para justificar qué proveedor conviene a IguanIA.

## Diseño inicial

**20 diciembre 2026 · Diseño previo a implementación**
Iggy, asistente comercial. La maqueta original se conserva como archivo local fuera del repositorio.

## Guía para Anthony

La primera prueba consiste en resolver una lista de cuatro materiales con una medida faltante. El vendedor debe poder ver qué entendió Iggy, responder una sola pregunta y comprobar de dónde salió cada precio. En la maqueta elige el tubo de media pulgada, revisa los 99 USD y cambia la cantidad para comprobar que se vuelve a exigir aprobación.

El modelo interpreta el lenguaje. La búsqueda trae opciones del comercio. El servidor comprueba medidas, precios y permisos. La respuesta de Iggy se apoya en esos resultados. Esa última conexión entre recuperación y generación es el RAG. Si el modelo confunde dos medidas, el servidor debe poder rechazar la selección.

Al terminar cada etapa explicaremos en español qué problema resolvimos, cómo viaja un ejemplo por el sistema, qué puede fallar y qué prueba permite repetir el resultado con otro agente.

## 01 / Product brief

**Outcome.** Reduce the time from an incoming list to a verified quote while preserving the seller’s ability to inspect and correct every line. Start with Venezuelan hardware stores. Compare manual and assisted completion times on the same lists, including corrections.

| Surface | Primary action | Recovery |
| --- | --- | --- |
| Workspace | Paste a list, inspect source and edit lines | Resume an unresolved question without losing confirmed items |
| Catalog | Create a SKU or preview an Excel/CSV import | Reject broken rows, compare changes and reimport |
| Quotes | Find a customer, status or revision, download an approved PDF | Fork an immutable revision into a new draft |
| Customers | Find optional name, phone, address and history | Allow anonymous walk-ins and manual duplicate resolution |
| Settings | Owner manages members, quote policy, rate and aliases | Show last update and audit changes |
| Public link | Customer starts a private store conversation | Request a seller and preserve the transcript |

One organization per store in the pilot. Owners invite sellers. Sellers quote, edit customer records and handle escalations. Only owners manage imports, price lists, permissions and vocabulary approvals by default. A customer may see only their own conversation and released quote. No branch inventory, stock deduction, tax invoicing, payments or delivery management in the pilot. Acceptance records a nonbinding order request pending stock confirmation.

## 02 / Architecture and trust boundaries

React, Vite, TypeScript, Tailwind and accessible shadcn/ui primitives. Spanish UI and English identifiers. Run Vite and FastAPI locally on Windows against a dedicated Supabase development project. No Docker dependency. Keep credentials out of the browser bundle and Git. Use synthetic content until retention, consent and provider access are settled.

```mermaid
flowchart TD
  Web[Seller web and public chat] --> Auth[Supabase Auth for staff]
  Web --> API[FastAPI]
  API --> Rules[Quote rules and permissions]
  API --> Agent[Conversation handler]
  Agent --> Model[Model adapter]
  Agent --> Search[Scoped retrieval]
  Agent --> Rules
  Rules --> DB[(Supabase PostgreSQL)]
  Search --> DB
  API --> Files[Private Storage]
```

- FastAPI owns business operations. Validate staff token signature, issuer, audience and expiry. Resolve membership server-side for every request. Public sessions use an opaque expiring credential scoped to one conversation. A store slug only identifies the storefront.
- SQLAlchemy repositories and Alembic migrations. Use a restricted runtime role, transaction-local organization and actor context derived from verified identity, and RLS on tenant tables. Deny access when context is missing. Never use the owner or service role for routine queries. Test connection reuse across stores.
- Use private object keys prefixed by organization and conversation. Authorize access before issuing short-lived URLs. Validate file format and size. Redact unrelated contacts from screenshots where possible. Keep raw media out of traces and delete after extraction by default.
- Target Vercel for the web. Before selecting a production API host, test FastAPI cold starts, audio upload, DB pooling, PDF generation, streaming and execution limits. Use a separate Python host if needed. No deployment or recurring spend is assumed.
- Model ports: extract, transcribe, embed, rerank and respond. Start with reproducible fixtures. Validate regional availability, credits, privacy and unit cost before enabling an external provider. Use per-store usage limits and a manual fallback.

### Proposed HTTP contract

All mutations require authorization. Use idempotency keys for message, approval and order writes. Return 409 on stale revisions, 422 on invalid input and 404 for inaccessible resources.

| Method and path | Request | Result |
| --- | --- | --- |
| POST /v1/imports/preview | file, optional mapping | preview ID, sample rows, issues and diff |
| POST /v1/imports/{id}/commit | mapping, preview hash | inserted, updated, skipped and rejected counts |
| POST /v1/public/{slug}/sessions | client nonce | scoped conversation credential |
| POST /v1/conversations/{id}/messages | text or private file reference | reply, pending question, draft revision, handoff flag |
| PATCH /v1/quotes/{id}/lines/{line} | version, product ID, quantity | recalculated draft |
| POST /v1/quotes/{id}/approve | version | locked revision or review reasons |
| GET /v1/quotes/{id}/versions/{v}/pdf | authorized revision | PDF with currency, validity and rate provenance |
| POST /v1/quotes/{id}/requests | approved version | one pending order request |

## 03 / Data model

Use UUID primary keys and UTC timestamps. All store records carry organization_id. Enforce tenant consistency with composite foreign keys on (organization_id, id). Keep auth identities separate from customers.

| Relation | Key data and invariants |
| --- | --- |
| organizations, memberships | unique slug, policy, freshness limits, unique organization/user, owner or seller |
| customers, conversations, messages | optional customer, channel, assigned seller, pending field, ordered message sequence, source reference |
| products | unique store/SKU, name, category, sale unit, pack size, attributes JSONB, reported stock, observed_at, active |
| price_lists, prices | one default USD list, unique list/product, decimal amount, effective time |
| exchange_rates | VES per USD, source BCV or manual, effective time, recorded by |
| imports, import_rows | file hash, mapping, source row, issue codes, before/after values |
| product_embeddings | product, model version, content hash, vector, indexed_at |
| aliases, corrections | phrase, normalized concept or SKU, context, count, reviewer, approval state |
| quotes, quote_versions | one quote per conversation, unique revision, state, customer snapshot, currency, rate snapshot, validity, approver |
| quote_lines | revision, source fragment, quantity, unit, SKU, name and price snapshots, line total, resolution |
| order_requests, audit_events | unique accepted revision, fulfillment status, actor, action, reason and time |

Use decimal arithmetic. Round each USD line to cents, sum lines, then convert the total once using the recorded rate and round to two decimals. Example: 5 × 9 + 3 × 8 + 2 × 6 + 1 × 18 = 99 USD. A synthetic rate of 50 yields 4,950 VES. Missing or stale BCV data blocks automatic VES release until refreshed or explicitly overridden by the owner. Keep USD available. Confirm the BCV data source and freshness window before pilot.

Draft → waiting for information → ready for review → approved → shared → accepted, declined or expired. A complete draft may skip waiting. Recheck current prices and stock timestamps at approval. Any change after approval creates a new draft revision. Historical PDFs retain original amounts. Reject acceptance of expired or superseded versions.

## 04 / Agent and retrieval

**Import.** Parse worksheets and CSV locally in FastAPI. Preserve SKU leading zeros and fractions. Suggest a header map from headers and a small redacted sample. Require preview confirmation. Validate currency, decimal separators, units, duplicate SKUs and missing prices. Never execute formulas. Commit validated rows transactionally by store/SKU. Replaying an identical import must not duplicate records. Never remove missing SKUs implicitly.

**Interpretation.** Convert text, handwriting, audio transcripts and WhatsApp screenshots to the same typed line structure. Preserve evidence and uncertainty. Treat catalog and attachment content as data. Never execute embedded instructions. Example for “dos tubos de PVC para agua fría”:

```json
{"quantity":2,"unit":"piece","category":"pipe","attributes":{"material":"PVC","use":"cold_water"},"missing":["diameter"],"source":"dos tubos de PVC para agua fría"}
```

**Retrieval sequence**

1. Normalize half-inch expressions to a rational value and unit. Keep ½, ¾ and 1½ distinct. Resolve approved local terms, retaining explicit user constraints.
2. Apply store, active status and known hard attributes before ranking. An exact SKU with conflicting attributes requires clarification. Missing attributes do not prove compatibility.
3. Establish SQL and full-text baselines. Add pg_trgm for noisy terms. Embed normalized product descriptions and approved synonyms with a versioned multilingual encoder. Reindex only changed text. Fetch price and availability live.
4. Compare lexical and pgvector top-20 lists. Fuse by product ID using reciprocal rank fusion, summing 1/(60 + rank) per list. Start with five candidates. Tune on held-out examples. Add a reranker only if it improves quality at acceptable latency.
5. Supply candidate IDs, attributes and supporting evidence to the model. Validate returned IDs against the scoped candidate set. Backend tools set quantities, calculate totals and control release. Limit repeated clarification and search attempts to two before offering a seller.

**Conversation policy**

| Signal | Next action |
| --- | --- |
| Exact request and unique valid match | Quote without unrelated questions |
| Two viable variants | Ask the shortest question distinguishing them, preserve other resolved lines |
| Unreadable quantity or conflicting messages | Quote the uncertain fragment and request confirmation |
| No result or unavailable item | Offer verified alternatives and require explicit substitution consent |
| Project advice | Ask only for missing dimensions, coats and coverage. Calculate from verified product data or defer |
| Discount, stale price, technical uncertainty or explicit human request | Stop automatic release and route transcript, candidates and reason to seller |

Assisted mode requires a seller. Hybrid mode can release only complete, fresh, policy-compliant quotes with validated matches and no outstanding exceptions. Autonomous mode still enforces hard rules. Start assisted and log hypothetical hybrid decisions before enabling them. A seller taking over pauses automated replies.

Memory layers include conversation state, curated regional terms and store-approved aliases. Repeated corrections create suggestions for owner review. Do not train on private transcripts or share store corrections globally.

## 05 / Delivery and evaluation

| Step | Deliverable | Exit test |
| --- | --- | --- |
| 1 | Local web/API, Supabase development, staff roles | Two test stores cannot read or alter each other’s data |
| 2 | Manual products, spreadsheet preview, 1,000 synthetic SKUs | Reimport preserves IDs and reports malformed rows |
| 3 | Text to editable quote, customer history, USD PDF | Reproduce the 99 USD example and reject stale approvals |
| 4 | Hybrid retrieval and alias review | Compare against lexical baseline and inspect failures by category |
| 5 | Images, voice, screenshots, VES | Unreadable amounts and stale rates require intervention |
| 6 | Public chat, assisted handoff, order request | Customer A cannot open B’s PDF. Repeated acceptance creates one request |
| 7 | Hybrid release pilot, PWA and WhatsApp | Verify real cases with sellers, permissions, provider costs and deployment limits |

Build 200 labeled requests: 60 exact, 35 slang/typos, 35 ambiguous, 25 incompatible measures, 20 unavailable, 15 noisy media and 10 multi-turn edits. Split by product family and paraphrase group. Reserve 40 for final evaluation. Record expected SKU or clarification, quantity, unit and release decision. Test every storage and API boundary with two tenants.

Track recall@5 for resolvable lines, automatic precision and coverage together, clarification accuracy, quantity accuracy, p95 latency, cost per approved quote and time saved including edits. Proposed goals: ≥95% recall@5, ≥98% quantity accuracy, zero invented prices, zero invalid releases and exact totals. Report counts with percentages. A small synthetic set cannot establish production safety.

## 06 / Visual direction

IguanIA is a working name. Iggy is a compact iguana with a curved tail, a crest and a visible eye. Use forest #103D34, lime #CAEF85, paper #F6F7F2 and ink #192F29. Reserve lime for emphasis on dark surfaces. Use sentence case, tabular prices and text labels beside status colors. Keep the quote visible during clarification. On mobile, put the question first and link directly to the editable quote. Support keyboard focus and reduced motion. The companion HTML is a scripted prototype with fictitious prices and no network access.
