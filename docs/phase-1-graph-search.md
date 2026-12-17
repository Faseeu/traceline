# Phase 1: graph store and search

Phase 1 established the in-memory graph model and deterministic graph-search primitives.
This page explains those foundations and then documents the query-anchoring layer now
built on top of them. The graph-search functions remain usable without a dashboard, an LLM,
or a network connection.

## 1. Data model

The models live in `src/traceline/schemas.py`.

| Model | Fields and purpose |
|---|---|
| `Evidence` | Frozen record containing a source `chunk_id` and supporting `quote`. |
| `Node` | `id`, display `label`, free-text `type`, optional `properties`, and `chunk_ids`. |
| `Edge` | `id`, `source`, `target`, free-text `relation`, `confidence`, `evidence`, and `properties`. |
| `SearchResult` | Whether a path was found, node and edge IDs in order, total cost, expanded-node count, and a reason code. |

`Edge.confidence` must satisfy `0 < confidence <= 1`. The default path-cost function is
`1 / confidence`, so higher-confidence edges have lower cost. This is a routing weight;
it is not a statistically calibrated probability.

## 2. `GraphStore`

`src/traceline/storage/graph_store.py` wraps a NetworkX `MultiDiGraph`. The graph is
in-memory and allows parallel edges between the same nodes; each edge is keyed by its
edge ID.

| Method | Behavior |
|---|---|
| `add_node(node)` | Add a node, replacing the stored node data if its ID already exists. |
| `add_edge(edge)` | Add an edge; raises `ValueError` for a duplicate edge ID or an unknown endpoint. |
| `nodes()` / `edges()` | Return the stored node and edge models. |
| `has_node(id)`, `get_node(id)`, `get_edge(id)` | Check or retrieve graph records by ID. |
| `edges_from(id, directed=...)` | Return `(edge, neighbour_id)` pairs. With `directed=False`, incoming edges are also traversable. |

`src/traceline/storage/loader.py::load_graph()` reads JSON, validates each record with
Pydantic, and adds nodes before edges. It does not persist later edits or query results.

## 3. Cheapest path: `find_path`

`src/traceline/retrieval/graph_search.py::find_path()` is uniform-cost search. A min-heap
expands the lowest-cost frontier first. Each heap entry includes a monotonic counter so
ties do not require Python to compare node IDs and remain deterministic for a fixed graph
insertion order.

- `best[node]` stores the lowest cost found so far; a route is recorded only when it is
  strictly cheaper than the current best.
- `came_from[node]` stores the previous node and the exact edge ID, so parallel edges are
  distinguishable when the path is reconstructed.
- The goal is accepted when popped from the heap, not when first discovered.
- Older, more expensive heap entries are skipped when popped; they do not increment
  `nodes_expanded`.
- Search stops with one cheapest path. Equal-cost alternatives are not all returned.
- `source == target` returns a one-node path with no edges and zero cost.

Arguments:

- `directed=False` allows movement along outgoing and incoming relationships. Set it to
  `True` to follow only edge direction.
- `disabled` is a set of node IDs excluded from this search; it does not mutate the graph.
- `cost_fn` can supply another edge-cost function. It must return non-negative costs; this
  requirement is not checked by the implementation.

An unknown endpoint returns `reason="unknown_node"`. Disabled endpoints return
`source_disabled` or `target_disabled`; a disconnected search returns `no_route`.

## 4. Hop neighborhood: `neighborhood`

`neighborhood(graph, source, k, ...)` uses breadth-first search and returns
`{node_id: hop_count}`. Every edge counts as one hop, regardless of confidence. The source
is included at hop zero. A node at exactly `k` hops is included but not expanded. The
function returns an empty dictionary for a negative `k`, unknown source, or disabled
source; these cases are not distinguished in its return value.

As with path search, `directed` controls whether incoming edges can be traversed and
`disabled` excludes nodes without changing the graph.

## 5. Current query anchoring and routing

The query layer is in `src/traceline/retrieval/anchoring.py` and `router.py`. A
`TracelineEngine` builds one `NodeIndex` per graph and reuses it for queries.

1. `NodeIndex` tokenizes graph labels and indexes the tokens with BM25. Matching requires
   at least one overlapping token for a BM25 hit.
2. It also compares query terms of at least four characters against node labels with
   RapidFuzz WRatio. The current score cutoff is 80. If the best two label matches are
   less than five points apart, that fuzzy candidate is skipped as ambiguous.
3. Fuzzy scores are scaled against the BM25 score baseline and merged into the same
   ranked hit list. The index returns the top `k` node IDs and scores.
4. `route()` defines a strong hit as a score at least half of the best score. Two or more
   strong hits select a `path` plan; one selects `neighborhood`; no hits select `unknown`.

This is internal anchoring only. The question text is not rewritten and the UI does not
show a RapidFuzz suggestion list or typeahead. Matching is label-based—not vector search,
semantic retrieval, or general alias resolution.

## 6. Query facade

`src/traceline/pipeline.py::TracelineEngine` combines the index, router, and graph-search
functions:

- `query(question, ...)` returns a `QueryResult` containing the question, route plan, and
  either a path result or a neighborhood map.
- `simulate_outage(source, target, disabled, ...)` runs path search with selected nodes
  disabled.
- `ask(question, llm, ...)` obtains graph evidence and requests an answer through the
  supplied LLM callback. It does not make the deterministic path-search functions depend
  on Groq.

The dashboard calls this facade for query and path operations. Graph serialization and
some display/evidence lookups currently use the engine's temporary `graph` property; see
[Phase 2](phase-2-dashboard.md) and the [architecture guide](architecture.md).

## 7. Worked path example

The small graph in `find_path()`'s module example contains these relationships:

| Edge | Relationship | Confidence | Default cost |
|---|---|---:|---:|
| `e1` | Viktor → ShellCorp (`OWNS`) | 0.9 | 1.111… |
| `e2` | ShellCorp → Account99 (`PAID`) | 0.8 | 1.25 |
| `e3` | Viktor → BurnerPhone (`USES`) | 0.7 | 1.429… |
| `e4` | BurnerPhone → Account99 (`CALLED`) | 0.7 | 1.429… |

| Call | Result | Cost |
|---|---|---:|
| Viktor → Account99 | Viktor, ShellCorp, Account99 (`e1`, `e2`) | 2.361 |
| Same, ShellCorp disabled | Viktor, BurnerPhone, Account99 (`e3`, `e4`) | 2.857 |
| Same, ShellCorp and BurnerPhone disabled | `no_route` | — |
| Viktor → Viktor | Viktor, no edges | 0.0 |
| Account99 → Viktor, undirected | Account99, ShellCorp, Viktor (`e2`, `e1`) | 2.361 |
| Account99 → Viktor, directed | `no_route` | — |

## 8. Tests

`tests/test_graph_search.py` covers weighted routes, disabled nodes, direction, source equal
to target, unknown endpoints, parallel edges, custom costs, and randomized comparisons
against NetworkX. `tests/test_anchoring.py` covers a misspelled entity, a two-anchor route
with typos, unrelated text, and ambiguous fuzzy matches.

Run the suite from the repository root (Python 3.12+):

```sh
uv run --with pytest python -m pytest -q
```

## 9. Scope and limits

- Graph search uses positive edge weights and returns one cheapest path, not all paths.
- Neighborhood search counts hops and ignores confidence.
- The graph is in memory; there is no graph database, delete API, or durable case store.
- Node anchoring uses BM25 plus typo-tolerant label matching. There is no PageRank,
  embedding/vector search, or semantic reasoning in the index.
- `find_path()` and `neighborhood()` are deterministic local algorithms. LLM calls belong
  to the higher-level `TracelineEngine.ask()` and ingestion flow, not these functions.
