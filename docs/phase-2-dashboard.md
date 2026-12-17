# Phase 2: Python dashboard

Phase 2 adds a browser-based investigation workspace authored in Python with NiceGUI.
The page, controls, state, and callbacks live in Python; PyVis remains the graph renderer
through `interfaces/graph_view.py::render_graph_html()`.

## 1. Run the app

Requirements: Python 3.12+ and `uv`.

```sh
uv sync --extra ui
uv run python -m interfaces.dashboard
```

The server binds to `0.0.0.0:8000` by default. Override with `HOST` and `PORT` if needed.
The bundled synthetic graph, graph map, and guided traces work without an API key. Set
`GROQ_API_KEY` in the server environment before using **Ask** or building a graph from
pasted text. `GROQ_MODEL` is optional; the code default is `openai/gpt-oss-20b`.

## 2. Workspace views and controls

The NiceGUI page is implemented in `interfaces/dashboard.py`. The UI has three views:

| View or control | Behavior |
|---|---|
| **Overview** | Shows graph totals, node-type coverage, and five one-click traces for the fictional Crosscurrent case. |
| **Ask** | Sends a natural-language question to `TracelineEngine.ask()` and displays the answer, verification status, and reasoning log. |
| **Path explorer** | Selects source and target nodes, runs a route search, adjusts a 0–5-hop neighborhood, and shows path evidence. |
| **Data source** | Reloads `data/demo/case_large.json` or accepts pasted source text for graph ingestion. |
| **Graph controls** | Disables selected nodes for a query and optionally restricts traversal to edge direction. These settings do not edit the graph. |

The node-disable section lists graph nodes with checkboxes. It is not a query suggestion or
typeahead UI. The dashboard does not call RapidFuzz in the browser: typo-tolerant matching
runs only inside the core `NodeIndex`, where it contributes internal entity anchors. It
does not rewrite a question or display suggested labels.

The five guided traces are fixed to the bundled demo graph. A preset switches to the path
explorer, resets previous disabled-node selections, applies the preset's optional disabled
node, and runs a local path search. These traces do not call Groq.

## 3. Python page and state lifecycle

The `@ui.page("/")` handler creates a NiceGUI workspace and a fresh
`TracelineEngine` for that browser page. Its local state dictionary keeps the engine,
current graph label, selected view, disabled node IDs, direction setting, question, and
latest results. UI event handlers are Python functions; long-running ingestion and Ask
calls use `asyncio.to_thread()` so the event loop remains responsive.

| Python handler | Work performed |
|---|---|
| `_demo_engine()` | Loads the bundled JSON through `load_graph()` and wraps it in `TracelineEngine`. |
| `load_demo_graph()` | Rebuilds the engine from the demo and resets per-graph UI state. |
| `build_graph()` | Calls `ingest(text, groq_complete)`, creates a new engine, and refreshes graph state. |
| `ask_question()` | Calls `engine.ask()` with the user's direction and disabled-node settings. |
| `run_path_search()` | Calls `engine.simulate_outage()` for the path and `engine.query()` for nearby nodes. |
| `run_mission()` | Applies a guided-trace preset and delegates to `run_path_search()`. |

The dashboard delegates query and path algorithms to `TracelineEngine`; it does not import
`NodeIndex`, `find_path()`, or `neighborhood()` directly. For the bundled demo, `_demo_engine()`
uses `traceline.storage.loader.load_graph()` because the engine constructor requires an
already-loaded graph; pasted text instead uses the approved `ingest()` API. The page also
reads `engine.graph` for node/edge display data, graph statistics, PyVis rendering, and path
evidence. These are the current loader/facade boundaries, not a second graph-search
implementation.

## 4. Graph rendering

`interfaces/graph_view.py::render_graph_html()` is retained as the single renderer. It
builds a directed PyVis graph with inline resources and accepts node/edge highlight sets
and a disabled-node set. The Python dashboard embeds that generated document in an iframe
with `sandbox="allow-scripts"` and without `allow-same-origin`.

- Normal nodes are blue; selected trace nodes and edges are red; disabled nodes and
  connected edges are greyed out.
- A found route highlights its nodes and exact edge IDs, including the chosen edge when
  multiple relationships connect the same nodes.
- A neighborhood result highlights the returned node IDs.
- Path evidence shows each edge relation and ID, plus any stored quote and source chunk ID.

The graph's interactive scripts are part of the existing PyVis renderer. Application
controls and callbacks remain Python-authored in `interfaces/dashboard.py`.

## 5. Groq and data handling

`groq_complete()` in `src/traceline/agent/llm.py` is the only Groq client call. It reads
`GROQ_API_KEY` from the server environment and uses `GROQ_MODEL` when present. Graph
loading, guided traces, path search, and neighborhood search are local.

Pasted source chunks are sent to Groq for extraction. For Ask, the question and selected
graph-evidence lines are sent to Groq to generate an answer. Only submit material you are
authorized to send to that provider. The bundled Crosscurrent case is fictional training
data; its relationships are not claims about real people or organizations.

The **Verified** status means the response passed the application's current edge-ID and
quote-presence checks. Those checks do not verify source authenticity, independently
validate every statement, or establish wrongdoing.

## 6. Checks and known limits

Run the tests and architecture check from the repository root:

```sh
uv run --with pytest python -m pytest -q
uv run lint-imports
```

The graph and UI state are in memory for the active browser page; this prototype does not
provide durable case storage, account-level access control, or audit logging. The PyVis
view is a relationship map, not a geographic map. Free-form Ask and pasted-text ingestion
depend on Groq and are not local inference.
