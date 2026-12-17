---
title: Search and anchoring
description: BM25 and RapidFuzz anchoring, the route plan, uniform-cost path search, and hop neighborhoods.
---

# Search and anchoring

The query layer turns a question into graph nodes, a plan, and then a deterministic result.
No model is involved in this page's algorithms.

```mermaid
flowchart LR
    Q["Question"] --> T["tokenize()"]
    T --> B["BM25 scores"]
    T --> F["RapidFuzz WRatio<br/>terms ≥ 4 chars"]
    B --> M["Merged ranked hits"]
    F --> M
    M --> R["route()"]
    R --> P["path"]
    R --> N["neighborhood"]
    R --> U["unknown"]
```

## 1. Tokenization

`tokenize()` in `src/traceline/retrieval/anchoring.py` splits CamelCase, words, and numbers,
then lowercases:

| Input | Tokens |
| --- | --- |
| `ShellCorp` | `shell`, `corp` |
| `Account 99` | `account`, `99` |
| `Wire Transfer 0412` | `wire`, `transfer`, `0412` |

Only node **labels** are indexed; `properties` are not searched.

## 2. `NodeIndex`

An engine builds one index per graph and reuses it for every query.

**BM25.** Labels are indexed with `BM25Okapi` (`k1=1.5`, `b=0.75`). A node is a BM25 hit
only when at least one query token overlaps its label tokens; scores are floored at
`1e-6` so a positive score survives.

**Fuzzy pass.** Distinct query terms of at least four characters (extracted with
`[A-Za-z0-9][A-Za-z0-9_-]{3,}`) are compared against all labels using RapidFuzz `WRatio`
with default processing. A candidate is accepted only when:

- its score is **at least 80**; and
- it leads the runner-up by **at least 5 points** (otherwise it is ambiguous and skipped).

The accepted score is scaled against the BM25 baseline and merged into the same hit list:
`baseline * score / 100`. Results are sorted by score and truncated to `top_k` (default 5).

The fuzzy pass helps internal anchoring only. It does not rewrite the question, display a
suggestion, or guarantee alias resolution. A name that is semantically the same but
lexically unrelated will not match.

## 3. Plan selection

`route()` marks a hit as **strong** when its score is at least 50% of the best hit:

| Strong anchors | Plan | Result |
| --- | --- | --- |
| 2 or more | `path` | Search between the top two anchors. |
| 1 | `neighborhood` | Breadth-first search around that anchor. |
| 0 | `unknown` | No search; the answer path reports no evidence. |

## 4. Path search

`find_path()` in `src/traceline/retrieval/graph_search.py` is uniform-cost search.

```python
find_path(
    graph,
    source,
    target,
    *,
    directed=False,
    disabled=frozenset(),
    cost_fn=default_cost,   # 1 / confidence
) -> SearchResult
```

Behavior worth knowing:

- A min-heap expands the lowest-cost frontier first. Heap entries include a monotonic
  counter, so ties never compare node IDs and remain deterministic for a fixed insertion
  order.
- `best[node]` holds the lowest known cost. A route is recorded only when strictly cheaper
  than the current best.
- `came_from[node]` stores `(previous_node, edge_id)`, preserving which parallel edge was
  used.
- The target is accepted when popped, not when first discovered.
- Stale, more expensive heap entries are skipped and do not increment `nodes_expanded`.
- Search stops at **one** cheapest path. Equal-cost alternatives are not all returned.
- `source == target` returns a one-node path with no edges and cost `0.0`.
- With `directed=False`, both outgoing and incoming edges are traversable; each direction
  still uses the same stored edge cost.

If the graph has `V` nodes and `E` traversable edge ends, the heap loop is
`O((V + E) log V)`.

### Result reasons

| Situation | `reason` |
| --- | --- |
| Route found | `ok` |
| Endpoint not in the graph | `unknown_node` |
| Source node is disabled | `source_disabled` |
| Target node is disabled | `target_disabled` |
| No route under these constraints | `no_route` |

A custom `cost_fn` must return non-negative costs; the implementation does not check this
precondition.

## 5. Neighborhood search

`neighborhood(graph, source, k, *, directed=False, disabled=frozenset())` uses breadth-first
search and returns `{node_id: hop_count}`.

- Every edge counts as one hop, regardless of confidence.
- The source is included at hop `0`.
- Nodes at exactly `k` hops are included but not expanded.
- A negative `k`, an unknown source, or a disabled source returns an empty dictionary;
  those cases are not distinguished in the result.
- Disabled nodes are skipped as neighbours and never enqueued.

## 6. Worked example

The module-level example builds this small graph:

| Edge | Relationship | Confidence | Default cost |
| --- | --- | ---: | ---: |
| `e1` | Viktor → ShellCorp (`OWNS`) | 0.9 | 1.111… |
| `e2` | ShellCorp → Account99 (`PAID`) | 0.8 | 1.25 |
| `e3` | Viktor → BurnerPhone (`USES`) | 0.7 | 1.429… |
| `e4` | BurnerPhone → Account99 (`CALLED`) | 0.7 | 1.429… |

| Call | Result | Cost |
| --- | --- | ---: |
| Viktor → Account99 | Viktor, ShellCorp, Account99 (`e1`, `e2`) | 2.361 |
| … with ShellCorp disabled | Viktor, BurnerPhone, Account99 (`e3`, `e4`) | 2.857 |
| … with ShellCorp and BurnerPhone disabled | `no_route` | — |
| Viktor → Viktor | Viktor, no edges | 0.0 |
| Account99 → Viktor, undirected | Account99, ShellCorp, Viktor (`e2`, `e1`) | 2.361 |
| Account99 → Viktor, directed | `no_route` | — |

## 7. Tests

`tests/test_graph_search.py` covers weighted routes, disabled nodes, direction,
`source == target`, unknown endpoints, parallel edges, custom costs, and randomized
comparisons against NetworkX. `tests/test_anchoring.py` covers a misspelled entity, a
two-anchor route with typos, unrelated text, and ambiguous fuzzy matches.

```sh
uv run --with pytest python -m pytest -q
```

## Related

- [TracelineEngine API](../reference/engine)
- [Graph model and storage](./graph-model)
- [How it works](../guide/how-it-works)
