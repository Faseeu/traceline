# Phase 1: graph store and search

## 1. What Phase 1 delivers

An in-memory knowledge graph (`GraphStore`) and two pure search functions on it:
`find_path` (cheapest path between two nodes, using uniform-cost search) and
`neighborhood` (all nodes within k hops, using BFS). There is no LLM, UI or vector
database in this phase.

Run the check script (it builds a four-node example graph and prints results):

    uv run python -m traceline.retrieval.graph_search

## 2. Data model (`src/traceline/schemas.py`)

**Evidence**: where a fact came from (frozen).
- `chunk_id`: id of the source text chunk
- `quote`: the supporting quote (default empty)

**Node**
- `id`: unique id
- `label`: display name
- `type`: free-text type (the domain lives in data, not in code)
- `properties`: free dict for extra data
- `chunk_ids`: source chunks the node came from

**Edge**
- `id`: unique id
- `source`, `target`: node ids
- `relation`: free-text relation name (e.g. `OWNS`)
- `confidence`: in (0, 1], default 1.0
- `evidence`: list of `Evidence`
- `properties`: free dict

**SearchResult**
- `found`: whether a path exists
- `path_nodes`: node ids from source to target
- `path_edges`: edge ids, one fewer than `path_nodes`
- `total_cost`: sum of edge costs along the path
- `nodes_expanded`: how many nodes the search expanded
- `reason`: one of `ok`, `no_route`, `source_disabled`, `target_disabled`, `unknown_node`

## 3. GraphStore API (`src/traceline/storage/graph_store.py`)

Storage is a `networkx.MultiDiGraph` (parallel edges allowed, keyed by edge id) plus a
dict of edges by id.

- `add_node(node)`: add or replace a node.
- `has_node(node_id)`: whether the node exists.
- `get_node(node_id)`: return the `Node`.
- `add_edge(edge)`: add an edge; raises `ValueError` on a duplicate edge id or an unknown
  source/target. It checks before changing anything.
- `get_edge(edge_id)`: return the `Edge`.
- `edges_from(node_id, *, directed)`: list of `(edge, neighbour_id)` pairs. With
  `directed=False` it also includes incoming edges, and the neighbour is then the edge's
  source.

## 4. How `find_path` works

`find_path` is uniform-cost search (UCS). It always expands the cheapest unexpanded node
first, using a heap.

- **Heap entry:** `(cost, counter, node)`. `cost` is the cheapest cost found so far to
  reach `node`. `counter` is a number that goes up by 1 on every push. It breaks ties:
  if two entries have the same cost, Python compares the counter and never reaches the
  node. This also keeps results deterministic.
- **`best`:** the cheapest known cost to each node. New nodes default to infinity, so the
  first route found is always accepted. A route is stored (in `best`, `came_from` and the
  heap) only if it is strictly cheaper (`<`). An equal-cost route is not an improvement.
- **`came_from`:** for each node, the previous node and the edge id used to reach it. Edge
  ids are stored so parallel edges can be told apart.
- **Seed:** `best[source] = 0` before the loop. In an undirected search, edges lead back
  to the source. Without the seed, the route back would look like an improvement and the
  source would be expanded again.
- **Goal test on pop, not on push.** The first route pushed to a node may not be the
  cheapest. For example S→B costs 4, but S→A→B costs 3. The heap pops the lowest cost
  first, so when a node is popped, no cheaper route to it can still appear.
- **Stale entries.** When a cheaper route to a node is found, its old, more expensive
  entry stays in the heap, because a heap cannot cheaply remove items. When it is
  popped, `cost > best[node]` is true and it is skipped. The check is `>`, not `>=`,
  because the live entry has cost equal to `best` and must be kept. Skipped entries are
  not counted in `nodes_expanded`.
- **Rebuilding the path.** At the goal, start at the target and follow `came_from` back
  to the source, collecting nodes and edge ids. That order is target to source, so both
  lists are reversed. For source == target nothing is walked: the path is `[source]`
  with no edges.
- **Why costs must not be negative.** UCS assumes that adding an edge never makes a route
  cheaper. That is why a node's cost is final when it is popped. A negative edge breaks
  this: a node could be popped as final and then reached more cheaply later. In an
  undirected graph, one negative edge could also be walked back and forth to lower the
  cost forever. This is why `confidence` must be greater than 0.

## 5. How `neighborhood` works

`neighborhood` is breadth-first search (BFS). It returns `{node_id: hops}` for every node
within `k` hops of the source.

- **Why BFS, not UCS:** the question is "how many hops", and every edge counts as 1,
  whatever its confidence. BFS visits nodes in rings (1 hop, then 2 hops, and so on), so
  the first time it reaches a node is already the fewest hops. Nothing is ever improved
  later, so it needs no heap, no `best` and no stale entries. The `hops` dict does the
  work of both the result and the "already seen" check.
- **Queue:** a `deque` (`popleft()` is fast). A neighbour is recorded in `hops` (current
  hops + 1) when it is added to the back of the queue, not when it is popped. That way a
  node reached from two places is queued only once.
- **The `k` limit:** a node at exactly `k` hops stays in the result but is not expanded,
  because its neighbours would be at `k + 1`.
- **Skips:** disabled nodes are never entered. An unknown source, a disabled source or
  `k < 0` returns `{}`.

## 6. Design decisions

- **Cost is a function, not a stored field.** `default_cost(edge) = 1 / confidence`, so a
  more confident edge is cheaper. `find_path` takes a `cost_fn`, so another cost rule can
  be used without changing the data or the graph.
- **`disabled` is a search argument.** Disabling a node (for example in an outage
  simulation) changes one query, not the graph. Nothing needs to be undone afterwards,
  and the same graph can serve different scenarios.
- **`directed` is a search argument.** `False` follows edges in both directions, which is
  usually what an investigation or a retrieval question needs. `True` follows them only
  forward.
- **Edge ids in paths.** Paths hold edge ids, not just node names, so two parallel edges
  between the same nodes can be told apart. The full edge (with its evidence) is one
  `get_edge` call away.
- **Search is pure.** The functions only read the graph. No network calls, no state kept
  between calls.
- **`confidence` must be greater than 0.** This keeps `1 / confidence` finite and every
  cost positive, which uniform-cost search requires.

## 7. Verified results

Example graph: Viktor, ShellCorp, BurnerPhone, Account99.
- e1 Viktor→ShellCorp OWNS 0.9 (cost 1.11)
- e2 ShellCorp→Account99 PAID 0.8 (cost 1.25)
- e3 Viktor→BurnerPhone USES 0.7 (cost 1.43)
- e4 BurnerPhone→Account99 CALLED 0.7 (cost 1.43)

`find_path`:

| Call | Result | Cost | Expanded |
|---|---|---|---|
| Viktor → Account99 | Viktor, ShellCorp, Account99 (e1, e2) | 2.361 | 4 |
| same, ShellCorp disabled | Viktor, BurnerPhone, Account99 (e3, e4) | 2.857 | 3 |
| same, ShellCorp and BurnerPhone disabled | `no_route` | 0 | 1 |
| Viktor → Viktor | Viktor (no edges) | 0.0 | 1 |
| Account99 → Viktor, undirected | Account99, ShellCorp, Viktor (e2, e1) | 2.361 | 4 |
| Account99 → Viktor, `directed=True` | `no_route` | 0 | 1 |

`neighborhood`:

| Call | Result |
|---|---|
| Viktor, k=0 | Viktor 0 |
| Viktor, k=1 | Viktor 0, ShellCorp 1, BurnerPhone 1 |
| Viktor, k=2 | the above plus Account99 2 |
| Viktor, k=2, ShellCorp disabled | Viktor 0, BurnerPhone 1, Account99 2 |
| Account99, k=2, `directed=True` | Account99 0 |
| Account99, k=1, undirected | Account99 0, ShellCorp 1, BurnerPhone 1 |

## 8. Known limits

- `find_path` returns one cheapest path. If two paths tie, the first one found wins.
- `cost_fn` must never return a negative number. This is not checked.
- `neighborhood` ignores confidence; every edge counts as one hop.
- `neighborhood` returns `{}` for an unknown source, a disabled source and a negative `k`;
  it cannot tell these cases apart (`find_path` can, through `reason`).
- The graph lives in memory only: no saving or loading, and no removing nodes or edges.
- No automated test suite yet, only the check script.
- No ranking by importance (PageRank), no text search, no LLM. These come in later phases.
