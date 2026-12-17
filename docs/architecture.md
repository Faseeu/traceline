# Traceline architecture

Traceline is a small evidence-first graph-search system. Its design separates extraction,
search, answer generation, and presentation so that a language model proposes structured
facts, deterministic code handles paths, and UI code presents graph results.

## System shape

```text
                         ┌──────────────────────────┐
                         │ NiceGUI Python dashboard │
                         │ interfaces/dashboard.py  │
                         └────────────┬─────────────┘
                                      │
                ┌─────────────────────┼─────────────────────┐
                │                     │                     │
    load_graph(demo JSON)   ingest(text, groq_complete)  render_graph_html
                │                     │                     │
                └─────────────┬───────┘             PyVis → sandboxed
                              │                       HTML iframe
                    GraphStore in memory
                    nodes / edges / evidence
                              │
                    TracelineEngine facade
                    query / ask / paths
                              │
              NodeIndex · graph_search · answer checks

      groq_complete() ───────────► Groq API, for Ask and ingestion
```

Graph search, path, ingestion, and LLM operations use the public `TracelineEngine`,
`traceline.ingestion.extractor.ingest`, and `traceline.agent.llm.groq_complete` entry
points; the page does not import retrieval algorithms directly. One source-loading
exception remains: the dashboard uses `traceline.storage.loader.load_graph()` to read the
bundled demo JSON because `TracelineEngine` currently accepts an already-loaded graph.
The page also reads `engine.graph` for presentation data and evidence; this is a known
facade boundary, not an alternate search implementation. The retained PyVis renderer
`render_graph_html()` builds presentation HTML; the dashboard embeds it in an iframe
sandboxed with `allow-scripts` and without `allow-same-origin`.

The UI is implemented in Python. It does not include a project-specific React, JSX, or
TypeScript dashboard. PyVis's graph view includes its own browser-side visualization
scripts; those do not implement the dashboard's controls or application state.

## Repository map

```text
src/traceline/
  schemas.py                Pydantic models for graph nodes and edges
  pipeline.py               TracelineEngine: public query, ask, and path facade
  agent/
    llm.py                  Groq adapter and prompt context
    answer.py               Evidence collection and citation / quote checks
  ingestion/
    extractor.py            Chunking, triple extraction, evidence validation
  retrieval/
    anchoring.py            BM25 node indexing and internal fuzzy anchors
    graph_search.py         Shortest paths and hop-based neighborhoods
  storage/
    loader.py               JSON graph loader
interfaces/
  dashboard.py              NiceGUI page, event handlers, and presentation state
  graph_view.py             Shared PyVis graph HTML renderer
```

The dependency boundary enforced by `lint-imports` is `src/traceline` → no UI package.
The `ui` extra supplies NiceGUI and PyVis for `interfaces/`. `TracelineEngine` is the
query-facing facade, while `interfaces/dashboard.py` currently reads `engine.graph` to
show nodes and edges, compute display metrics, render the graph, and show evidence. That
is known presentation-layer coupling; the dashboard does not implement its own routing
algorithm.

## Graph model and evidence

A graph contains typed nodes (for example, `Person`, `Company`, `Account`, `Location`, or
`Event`) and directed edges. An edge has a relation label, a confidence value, and zero
or more evidence records. Evidence can retain a source quote and source chunk ID. The
bundled `data/demo/case_large.json` graph is synthetic demonstration data.

Text ingestion in `traceline.ingestion.extractor.ingest` splits pasted source into chunks,
requests structured triples through the provided LLM callback, and retains an extracted
triple only if its nonempty quote appears in its source chunk after whitespace and
case-normalized comparison. Matching normalized labels merge into one node. Accepted
relationships carry their source quote and chunk ID as edge evidence.

## Query and path behavior

`TracelineEngine` builds its `NodeIndex` once for a graph. `query()` uses BM25 term overlap
to find node candidates and then follows the matching path, neighborhood, or unknown-query
route. `ask()` gathers graph evidence, asks the configured LLM for a response, and runs
basic citation and quote-presence checks against the supplied evidence.

The node index combines BM25 hits with an internal RapidFuzz pass over query terms of at
least four characters, scoring each against indexed node labels with WRatio. A fuzzy
candidate must score at least 80 and lead the runner-up by at least 5 points; ambiguous or
weak matches are skipped. Accepted fuzzy scores are scaled against the current BM25 score
baseline and merged into the same ranked hit list. Matching only influences internal
entity anchoring. The application does not expose suggestions, typeahead, or a corrected
version of the user's query.

Path costs default to `1 / confidence`. Traversal is undirected by default; a query can
request directed traversal. Disabled-node IDs are excluded for that query only. Path
search finds a cheapest weighted route. Neighborhood search counts hops and does not use
confidence as its distance measure. The dashboard delegates these operations to the
engine; its guided traces are presets over the demo graph and local path search.

## LLM boundary and limitations

`traceline.agent.llm.groq_complete` is the provider boundary. It reads `GROQ_API_KEY` from
the server environment and optionally selects `GROQ_MODEL`. Guided traces and graph
queries work without the provider. Ask sends the question and selected graph evidence to
Groq. Pasted-text ingestion sends source chunks for extraction. Operators should only
submit material they are authorized to send to that provider.

The UI's **Verified** label means only that the response passed the current basic
edge-ID and quote-presence checks. It is not source authentication, comprehensive fact
checking, or proof that an alleged relationship is true. The bundled case is fictional
training data, not a claim about actual people or organizations.

The prototype keeps graph and dashboard state in memory; it does not provide durable case
storage, account-level access control, or audit logging. Its PyVis graph is an interactive
relationship map, not a geographic map.

## Run and verify

With Python 3.12+ and `uv` installed:

```sh
uv sync --extra ui
uv run python -m interfaces.dashboard
```

The dashboard binds to `0.0.0.0:8000` by default; `HOST` and `PORT` may be set to override
those defaults. Guided demo traces work without `GROQ_API_KEY`; Ask and pasted-text
ingestion require it.

```sh
uv run --with pytest python -m pytest -q
uv run lint-imports
```

See [Phase 1: graph store and search](phase-1-graph-search.md) for the search and ingestion
contracts and [Phase 2: Python dashboard](phase-2-dashboard.md) for the interface details.
