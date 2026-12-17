# Traceline dashboard

The graph investigation UI is a Chainlit app with a custom React panel. It keeps the
question-and-answer flow, graph, and controls together instead of rendering the graph as
an external page. `interfaces/graph_view.py` remains the PyVis renderer; the Chainlit
custom element hosts its self-contained HTML in a sandboxed iframe.

## Run it

Install the UI extra and start the app from the repository root:

```sh
uv sync --extra ui
export GROQ_API_KEY="…"
uv run python -m chainlit run interfaces/dashboard.py --host 0.0.0.0
```

The bundled demo graph can be browsed without an API key. Asking questions and building
a graph from pasted text call Groq and need `GROQ_API_KEY`. The previous Streamlit run
command is replaced by Chainlit because the dashboard now uses Chainlit.

Check the import boundaries with:

```sh
uv run lint-imports
```

## Dashboard features

- **Ask Traceline**: question box and Ask button; answer verification, reasoning log, and
  graph highlights update together.
- **Data source**: select `Demo graph (data/demo/case_large.json)` or paste source text
  and build a graph. The engine is cached in Chainlit's per-chat user session and is
  replaced only when another graph is loaded or built.
- **Graph controls**: disable one or more nodes and optionally restrict traversal to the
  direction of edges.
- **Relationship map**: path nodes and edge IDs from `AskResult.last.path` are highlighted;
  if the plan returns a neighbourhood, those nodes are highlighted instead.
- **Node picker tab**: the original source/target path finder, path evidence, and hop-based
  neighborhood list remain available through `TracelineEngine.simulate_outage` and
  `TracelineEngine.query`.

The UI uses `TracelineEngine` for questions and path selection, `ingest` for pasted text,
and `groq_complete` for model calls. `load_graph` is used only to read the bundled demo
JSON; no retrieval or graph-search implementation is imported into the dashboard.

## Graph renderer

`interfaces/graph_view.py::render_graph_html` takes a graph plus node/edge ID sets and
returns a self-contained PyVis document. The Chainlit element at
`public/elements/TracelineDashboard.jsx` embeds it in an iframe with scripts enabled but
without same-origin access. It remains the single renderer used by both tabs.
