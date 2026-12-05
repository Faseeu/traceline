# Phase 2: dashboard

## 1. What Phase 2 delivers

A Streamlit page on top of the Phase 1 core. You pick a start and end node and see the
cheapest path highlighted on an interactive graph. You can switch nodes off (the
kill-switch) and watch the route change. Below the graph are the evidence quotes for each
edge on the path, and a list of nodes within k hops of the start node.

Run it:

    uv sync --extra ui
    uv run python -m streamlit run interfaces/dashboard.py

Check the architecture rules:

    uv run lint-imports

## 2. Files

- `data/demo/viktor.json`: fictional demo graph (4 nodes, 4 edges, with evidence quotes).
- `src/traceline/storage/loader.py`: `load_graph(path)` reads JSON into a `GraphStore`.
- `src/traceline/storage/graph_store.py`: gained `nodes()` and `edges()`, which return new lists.
- `interfaces/graph_view.py`: `render_graph_html(...)` turns a graph into HTML (PyVis).
- `interfaces/dashboard.py`: the Streamlit page.
- `pyproject.toml`: the `ui` optional extra (streamlit, pyvis) and the import-linter contracts.

## 3. Data file format

    {"nodes": [{"id", "label", "type"}],
     "edges": [{"id", "source", "target", "relation", "confidence",
                "evidence": [{"chunk_id", "quote"}]}]}

`load_graph` validates every entry with the Pydantic models, so a bad confidence or a
missing field fails at load time. It adds all nodes first, because `add_edge` rejects
unknown endpoints.

## 4. How the dashboard works

Streamlit reruns the whole script on every widget change. Each run does this, in order:

1. `get_graph()` returns the graph. `@st.cache_resource` loads the JSON only on the first
   run and reuses the same `GraphStore` afterwards.
2. The sidebar widgets return the current values: source, target, directed, a set of
   disabled nodes, and k.
3. `find_path(...)` runs with those values. A green box shows the path and its cost, or a
   yellow box shows the `reason` when there is no path.
4. `render_graph_html(...)` draws the graph. It receives the path's node ids, the path's
   edge ids and the disabled set. It never runs a search itself.
5. For each edge id in the path, `get_edge` gives the full edge, and its evidence is shown.
6. `neighborhood(...)` runs with the same `directed` and `disabled` values, so the list
   agrees with the path and the picture. The result is grouped by hop count and shown
   one line per hop.

## 5. How the drawing decides colours

`render_graph_html` is a pure function: graph and sets in, HTML string out.

- A node is grey if it is disabled, red if it is on the path, otherwise blue. Disabled is
  checked first.
- An edge is grey if either end is disabled, because the search cannot use it. Otherwise
  it is red and thick if its id is on the path, and grey-default if not.
- Paths are highlighted by edge id, not by endpoints. Colouring an edge because both ends
  are on the path would also colour parallel or shortcut edges the search never used.
- Every colour is set explicitly and the canvas has its own white background. PyVis's
  default edge colour was invisible inside Streamlit's dark theme.

## 6. Design decisions

- **The UI lives only in `interfaces/`.** `traceline` never imports streamlit or pyvis,
  and `lint-imports` enforces it.
- **The drawing returns a string.** It can be tested without a browser and reused in any
  other UI.
- **The kill-switch is not a graph change.** The disabled set is passed to `find_path`,
  `neighborhood` and the drawing, so nothing needs to be undone.
- **The same arguments go to every view.** Path, picture and list all receive `directed`
  and `disabled`, so they cannot disagree.
- **Evidence is looked up by edge id.** `SearchResult` holds ids only. The page fetches
  the full edge when it needs the quotes.
- **Optional extra.** `uv add --optional ui streamlit pyvis` keeps the heavy UI
  dependencies (pyarrow, pandas and others) out of the core install.

## 7. Verified behaviour

Viktor graph, dashboard:

| Action | Result |
|---|---|
| Viktor → Account99 | Red path via ShellCorp, cost 2.36, two evidence boxes |
| Disable ShellCorp | ShellCorp, OWNS, PAID grey; red route via BurnerPhone, cost 2.86 |
| Disable ShellCorp and BurnerPhone | All edges grey, `no_route` warning, no evidence section |
| Disable the start node | `source_disabled` warning, "nothing to show" in the list |
| Account99 → Viktor, undirected | Path found, PAID evidence first, real edge direction shown |
| Account99 → Viktor, directed only | `no_route` |
| Same node for From and To | Path of one node, no evidence section |
| Viktor, k=2 | 0: Viktor; 1: ShellCorp, BurnerPhone; 2: Account99 |

Architecture check: `uv run lint-imports` reports both contracts kept. Adding
`import streamlit` to `retrieval/graph_search.py` breaks the second contract.

## 8. Known limits

- The dashboard imports `GraphStore`, `find_path` and `neighborhood` directly. This is a
  temporary exception to the "interfaces use only the engine facade" rule. The facade
  arrives in Phase 3 and the page will switch to it.
- It loads one fixed demo file. There is no upload or ingestion yet.
- `@st.cache_resource` keeps the first loaded graph, so editing the JSON needs a
  restart or "Clear cache".
- The neighbourhood is a text list, not highlighted on the drawing.
- Only the cheapest single path is shown.
- `__init__.py` files exist so import-linter can see the packages.
- No automated tests yet, only manual checks.
- No text question box: you pick nodes by name. Mapping a question to nodes is Phase 3.
