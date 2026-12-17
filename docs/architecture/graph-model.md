---
title: Graph model and storage
description: The Pydantic records, the NetworkX-backed GraphStore, loading JSON, and edge confidence.
---

# Graph model and storage

A graph is an in-memory `networkx.MultiDiGraph` wrapped by `GraphStore`. Nodes and edges
are validated Pydantic models; the store also keeps an edge-ID lookup so parallel edges
between the same pair of nodes remain distinct.

## Records at a glance

```python
class Node(BaseModel):
    id: str
    label: str
    type: str                       # free string, not an enum
    properties: dict[str, Any] = {}
    chunk_ids: list[str] = []

class Edge(BaseModel):
    id: str
    source: str
    target: str
    relation: str                   # free string
    confidence: float = 1.0         # 0 < confidence <= 1
    evidence: list[Evidence] = []
    properties: dict[str, Any] = {}

class Evidence(BaseModel):          # frozen
    chunk_id: str
    quote: str = ""
```

`SearchResult` is the outcome of a path search: whether a route was found, ordered node and
edge IDs, total cost, expanded-node count, and a reason code.

See [Data schemas](../reference/schemas) for every field, validation rule, and reason code.

## `GraphStore`

`src/traceline/storage/graph_store.py`

| Method | Behavior |
| --- | --- |
| `add_node(node)` | Add a node, replacing stored data if the ID already exists. |
| `add_edge(edge)` | Add an edge; raises `ValueError` for a duplicate edge ID or an unknown endpoint. |
| `nodes()` / `edges()` | Return the stored Pydantic models. |
| `has_node(id)` | Check whether a node ID exists. |
| `get_node(id)` / `get_edge(id)` | Retrieve a record; a missing key raises. |
| `edges_from(id, directed=...)` | Return `(edge, neighbour_id)` pairs. With `directed=False`, incoming edges are also returned. |

`add_node` is an upsert; `add_edge` is not. There is no delete API and no persistence:
later additions are lost when the process ends.

### Parallel edges

Because the underlying graph is a `MultiDiGraph`, two relationships may connect the same
pair of nodes. Each is keyed by its edge ID. Path search records the exact edge ID in
`came_from`, so a route can distinguish which of the parallel edges it used.

## Loading JSON

`src/traceline/storage/loader.py`

```python
graph = load_graph("data/demo/case_large.json")
```

`load_graph()` reads UTF-8 JSON, validates each record with the Pydantic models, and adds
all **nodes before edges** (edges require both endpoints to exist). The expected shape:

```json
{
  "nodes": [
    { "id": "Viktor", "label": "Viktor", "type": "person" },
    { "id": "ShellCorp", "label": "ShellCorp", "type": "company" }
  ],
  "edges": [
    {
      "id": "e1",
      "source": "Viktor",
      "target": "ShellCorp",
      "relation": "OWNS",
      "confidence": 0.9,
      "evidence": [{ "chunk_id": "c1", "quote": "Viktor owns ShellCorp." }]
    }
  ]
}
```

The loader does not persist edits or query results.

## Confidence and cost

`Edge.confidence` must satisfy `0 < confidence <= 1`. The default path-cost function is:

```python
def default_cost(edge: Edge) -> float:
    return 1 / edge.confidence
```

So a `0.9` edge costs ~1.111 and a `0.7` edge costs ~1.429. This is a **routing weight**,
not a statistically calibrated probability. Neighborhood search ignores confidence
entirely.

## How evidence gets attached

There are two paths:

- **JSON** supplies whatever evidence the file contains. It is trusted as given.
- **Ingestion** accepts a triple only when its quote appears in the source chunk after
  lowercasing and whitespace normalization, then stores the quote and chunk ID on the
  edge. Normalized labels are merged into one node, and duplicate triples are skipped.

Extracted edges default to `confidence=0.8`. The quote gate prevents wholesale
hallucinated citations; it does not prove the extracted relationship is correct. The full
ingestion sequence is in [How it works](../guide/how-it-works).

## Related

- [Search and anchoring](./search) — how the graph is queried.
- [Data schemas](../reference/schemas) — exact model fields.
- [Project layout](../reference/project-layout) — module responsibilities and checks.
