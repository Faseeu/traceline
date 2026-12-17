---
title: Dashboard
description: The NiceGUI workspace, its state lifecycle, handlers, and PyVis rendering.
---

# Dashboard

The browser workspace is authored in Python with NiceGUI. Page structure, controls, state,
and callbacks live in `interfaces/dashboard.py`; PyVis supplies the graph rendering.

## Views and controls

| Element | Behavior |
| --- | --- |
| **Overview** | Graph totals, node-type coverage, and five one-click traces for the demo case. |
| **Ask** | Calls `TracelineEngine.ask()`, then shows the answer, verification status, reasoning log, and highlighted route. |
| **Path explorer** | Chooses source/target, runs a route search, adjusts a 0–5-hop neighborhood, and lists path evidence. |
| **Data source** | Reloads `data/demo/case_large.json` or accepts pasted text for ingestion. |
| **Graph controls** | Disables selected nodes for the next query and optionally restricts traversal to edge direction. |

The node-disable list is a set of checkboxes over graph nodes, not a query suggestion or
typeahead UI. Guided traces switch to the path explorer, reset disabled-node selections,
apply the preset's optional disabled node, and run a local `simulate_outage()` search.
They do not call Groq.

## Page state lifecycle

The `@ui.page("/")` handler creates a workspace and a fresh `TracelineEngine` for that
browser page. A local state dictionary holds the engine, graph label, active view, disabled
node IDs, direction setting, question, and latest results.

```mermaid
sequenceDiagram
    participant B as Browser page
    participant D as dashboard.py
    participant E as TracelineEngine
    participant G as GraphStore

    B->>D: open /
    D->>G: load_graph(demo JSON)
    D->>E: TracelineEngine(graph)
    B->>D: click guided trace
    D->>E: simulate_outage(source, target, disabled)
    E-->>D: SearchResult
    D->>G: read nodes / edges / evidence
    D-->>B: highlighted graph + quotes
```

Long-running ingestion and Ask calls run through `asyncio.to_thread()` so the event loop
stays responsive.

| Handler | Work |
| --- | --- |
| `_demo_engine()` | Loads the bundled JSON through `load_graph()` and wraps it in `TracelineEngine`. |
| `load_demo_graph()` | Rebuilds the engine from the demo and resets per-graph UI state. |
| `build_graph()` | Calls `ingest(text, groq_complete)`, creates a new engine, and refreshes state. |
| `ask_question()` | Calls `engine.ask()` with the current direction and disabled-node settings. |
| `run_path_search()` | Calls `engine.simulate_outage()` for the route and `engine.query()` for nearby nodes. |
| `run_mission()` | Applies a guided-trace preset and delegates to `run_path_search()`. |

The dashboard does not import retrieval algorithms directly. It reads `engine.graph` for
display data, statistics, rendering, and evidence — a known facade boundary documented in
the [system overview](./index).

## Graph rendering

`interfaces/graph_view.py::render_graph_html()` builds a directed PyVis network with inline
resources. It accepts `highlight_nodes`, `highlight_edges`, and `disabled` sets and returns
an HTML document.

| Element | Treatment |
| --- | --- |
| Normal node | Blue |
| Highlighted node / edge | Red |
| Disabled node and connected edges | Grey |
| Tooltip | Node type |

A found route highlights its nodes and exact edge IDs, including the chosen edge when
parallel relationships connect the same nodes. A neighborhood result highlights returned
node IDs. Path evidence lists each edge's relation, ID, quote, and chunk ID.

The generated document is embedded in an iframe with `sandbox="allow-scripts"` and
without `allow-same-origin`, so PyVis's browser scripts can run without sharing the
dashboard origin. Those scripts are part of the renderer; application controls remain
Python-authored.

## Related

- [Getting started](../guide/getting-started) — run the dashboard.
- [The demo case](../guide/demo-case) — the five guided traces.
- [Configuration](../reference/configuration) — host, port, and model settings.
