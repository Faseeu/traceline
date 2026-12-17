---
title: System overview
description: How Traceline is layered, what calls what, and which boundaries are enforced.
---

# System architecture

Traceline separates extraction, search, answer generation, and presentation. A language
model proposes structured facts; deterministic code handles paths; the UI presents graph
results. The core has no dependency on the UI packages.

```mermaid
flowchart TB
    subgraph UI["interfaces/ · NiceGUI"]
        D["dashboard.py<br/>page · state · callbacks"]
        V["graph_view.py<br/>PyVis HTML"]
    end

    subgraph CORE["src/traceline · core"]
        P["pipeline.py<br/>TracelineEngine"]
        A["agent/<br/>llm · answer checks"]
        I["ingestion/<br/>extractor"]
        R["retrieval/<br/>anchoring · graph_search · router"]
        S["storage/<br/>graph_store · loader"]
        M["schemas.py<br/>Pydantic models"]
    end

    G[("Groq API")]
    J[("data/demo/case_large.json")]

    D --> P
    D --> I
    D --> S
    D --> V
    P --> R
    P --> A
    R --> S
    I --> S
    A --> S
    S --> M
    A -.->|"optional"| G
    I -.->|"optional"| G
    J --> S
```

## Layers and the import contract

`pyproject.toml` declares two `import-linter` contracts, checked with `uv run lint-imports`:

1. **Layers:** `pipeline` → `agent | ingestion | retrieval` → `storage` → `schemas`.
   A lower layer may not import a higher one.
2. **Core never imports the UI:** `traceline` may not import `interfaces`, `nicegui`, or
   `pyvis`.

In practice:

| Layer | Responsibility | Examples |
| --- | --- | --- |
| Interface | Page, state, controls, rendering | `interfaces/dashboard.py`, `interfaces/graph_view.py` |
| Pipeline | Public query/ask/path facade | `TracelineEngine` |
| Capabilities | Anchoring, routing, search, extraction, answer checks, Groq adapter | `retrieval/`, `ingestion/`, `agent/` |
| Storage | In-memory graph and JSON loader | `GraphStore`, `load_graph()` |
| Models | Validated data types | `Node`, `Edge`, `Evidence`, `SearchResult` |

## Public entry points

The UI uses three core entry points:

| Entry point | Purpose |
| --- | --- |
| `TracelineEngine` | Query, ask, and path operations for a loaded graph. |
| `traceline.ingestion.extractor.ingest()` | Build a graph from pasted text with an LLM callback. |
| `traceline.agent.llm.groq_complete()` | The single provider boundary. |

The page does not import `NodeIndex`, `find_path()`, or `neighborhood()` directly.

### Two documented boundary exceptions

These are known, intentional-for-now couplings rather than alternate implementations:

- **Loading the demo:** `TracelineEngine` accepts an already-loaded graph, so
  `interfaces/dashboard.py` calls `load_graph()` to read the bundled JSON.
- **Rendering and evidence:** the page reads `engine.graph` for node/edge display, graph
  statistics, PyVis input, and path evidence. Routing still happens inside the engine.

## Repository map

```text
src/traceline/
  schemas.py                 Pydantic models: Node, Edge, Evidence, SearchResult
  pipeline.py                TracelineEngine: query, simulate_outage, ask
  agent/
    llm.py                   Groq adapter — the only provider call
    answer.py                Evidence lines and citation / quote checks
  ingestion/
    extractor.py             Chunking, triple extraction, quote validation, graph build
  retrieval/
    anchoring.py             BM25 node index plus guarded RapidFuzz anchoring
    graph_search.py          Uniform-cost paths and breadth-first neighborhoods
    router.py                Anchors → path | neighborhood | unknown
  storage/
    graph_store.py           NetworkX MultiDiGraph wrapper
    loader.py                Validated JSON loader

interfaces/
  dashboard.py               NiceGUI page, event handlers, presentation state
  graph_view.py              PyVis renderer returning sandboxed HTML

data/demo/                   Fictional demonstration graphs
tests/                       Search and anchoring tests
docs/                        This documentation site
```

## Run and verify

```sh
uv sync --extra ui
uv run python -m interfaces.dashboard

uv run --with pytest python -m pytest -q
uv run lint-imports
```

## Read next

- [Graph model and storage](./graph-model)
- [Search and anchoring](./search)
- [Dashboard](./dashboard)
- [Engine reference](../reference/engine)
