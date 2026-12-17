---
title: Project layout and checks
description: Where each responsibility lives, what the tests cover, and the documented gaps.
---

# Project layout and checks

## Tree

```text
.
├── src/traceline/
│   ├── schemas.py                 Pydantic graph models
│   ├── pipeline.py                TracelineEngine facade
│   ├── agent/
│   │   ├── llm.py                 Groq adapter (single provider boundary)
│   │   └── answer.py              Evidence lines and answer checks
│   ├── ingestion/
│   │   └── extractor.py           Chunking, triples, quote gate, graph build
│   ├── retrieval/
│   │   ├── anchoring.py           BM25 + RapidFuzz node index
│   │   ├── graph_search.py        Uniform-cost paths, BFS neighborhoods
│   │   └── router.py              Anchors → path | neighborhood | unknown
│   └── storage/
│       ├── graph_store.py         NetworkX MultiDiGraph wrapper
│       └── loader.py              Validated JSON loader
├── interfaces/
│   ├── dashboard.py               NiceGUI page, controls, state, callbacks
│   └── graph_view.py              PyVis HTML renderer
├── data/demo/
│   ├── case_large.json            60-node Crosscurrent demo case
│   └── viktor.json                Small example graph
├── tests/
│   ├── test_graph_search.py       Search behavior and NetworkX cross-checks
│   └── test_anchoring.py          BM25 / fuzzy anchoring cases
├── docs/                          This VitePress site
├── check.py                       Manual smoke script (requires Groq)
└── pyproject.toml                 Dependencies and import contracts
```

## Responsibilities

| Module | Owns |
| --- | --- |
| `schemas.py` | Validation and field constraints for graph records and search results. |
| `storage/graph_store.py` | In-memory graph operations and edge-ID lookup. |
| `storage/loader.py` | Reading and validating JSON graphs. |
| `ingestion/extractor.py` | Text chunking, triple extraction, quote validation, label merging. |
| `retrieval/anchoring.py` | BM25 indexing and guarded fuzzy anchoring. |
| `retrieval/router.py` | Turning ranked anchors into a query plan. |
| `retrieval/graph_search.py` | Cheapest path and hop neighborhood algorithms. |
| `agent/answer.py` | Evidence line formatting and citation/quote checks. |
| `agent/llm.py` | The only Groq client call. |
| `pipeline.py` | Public facade and the Ask retry loop. |
| `interfaces/dashboard.py` | Page, state, user controls, presentation. |
| `interfaces/graph_view.py` | PyVis document generation and highlight colors. |

## Tests

| File | Covers |
| --- | --- |
| `tests/test_graph_search.py` | Weighted routes, disabled nodes, direction, source equal to target, unknown endpoints, parallel edges, custom costs, randomized comparisons with NetworkX. |
| `tests/test_anchoring.py` | Misspelled entities, two-anchor routes with typos, unrelated text, ambiguous fuzzy matches. |

```sh
uv run --with pytest python -m pytest -q
```

## Import contracts

`pyproject.toml` configures `import-linter`:

1. **Layers:** `traceline.pipeline` → `traceline.agent | ingestion | retrieval` →
   `traceline.storage` → `traceline.schemas`.
2. **Forbidden:** the `traceline` package may not import `interfaces`, `nicegui`, or
   `pyvis`.

```sh
uv run lint-imports
```

`interfaces` is a root package in this repository (not shipped inside `traceline`), so the
dashboard can import core modules while the core stays UI-free.

## Documentation checks

```sh
npm install
npm run docs:build
```

The build fails on broken internal links, which makes it a useful consistency check after
renaming pages.

## Known gaps

These are intentional prototype boundaries, documented so they are not mistaken for
guarantees:

- **In-memory only.** No durable case store, delete API, audit log, access control, or
  concurrent editing.
- **Facade coupling.** The dashboard reads `engine.graph` for rendering and evidence, and
  loads the demo JSON itself because the engine constructor takes a loaded graph.
- **Narrow verification.** Citation/quote checks are string-based and do not validate
  sources or claims.
- **Console script.** `pyproject.toml` declares `traceline = "traceline:main"`, but the
  package does not currently expose `main`. Use the module entry points documented here
  (`python -m interfaces.dashboard`, `python check.py`) instead.
- **Single provider.** Groq is the only implemented LLM backend; `ask()` itself accepts any
  compatible callable.

## Related

- [System overview](../architecture/)
- [Configuration](./configuration)
- [Evidence and limits](../guide/evidence-and-limits)
