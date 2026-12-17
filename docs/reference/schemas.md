---
title: Data schemas
description: Field-by-field reference for Node, Edge, Evidence, SearchResult, and query results.
---

# Data schemas

`src/traceline/schemas.py` defines the graph records with Pydantic v2. `Node.type` and
`Edge.relation` are free strings, not enums.

## `Evidence`

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `chunk_id` | `str` | required | Source chunk identifier. |
| `quote` | `str` | `""` | Supporting text; may be empty. |

The model is frozen (immutable). One edge may hold multiple evidence records.

## `Node`

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `id` | `str` | required | Unique graph key. |
| `label` | `str` | required | Display name; the only field BM25 indexes. |
| `type` | `str` | required | Free text, e.g. `person`, `company`, `account`. |
| `properties` | `dict[str, Any]` | `{}` | Arbitrary metadata; not searched. |
| `chunk_ids` | `list[str]` | `[]` | Chunk IDs supplied with the node; ingestion records the chunk where the label first appeared. |

## `Edge`

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `id` | `str` | required | Unique edge key; preserved on the chosen path. |
| `source` | `str` | required | Must reference an existing node when added. |
| `target` | `str` | required | Must reference an existing node when added. |
| `relation` | `str` | required | Free text such as `OWNS` or `PAID`. |
| `confidence` | `float` | `1.0` | Constrained to `0 < confidence <= 1`. |
| `evidence` | `list[Evidence]` | `[]` | Quotes and chunk IDs. |
| `properties` | `dict[str, Any]` | `{}` | Arbitrary metadata. |

The confidence constraint exists because default path cost is `1 / confidence`; a zero
would divide by zero. It is still a routing weight, not a calibrated probability.

## `SearchResult`

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `found` | `bool` | required | Whether a route was found. |
| `path_nodes` | `list[str]` | `[]` | Ordered node IDs. |
| `path_edges` | `list[str]` | `[]` | Ordered edge IDs, one per hop. |
| `total_cost` | `float` | `0.0` | Sum of edge costs. |
| `nodes_expanded` | `int` | `0` | Valid heap pops during search. |
| `reason` | literal | `"ok"` | See below. |

| `reason` | Meaning |
| --- | --- |
| `ok` | A route was found. |
| `no_route` | The graph is connected but no route survives the constraints. |
| `source_disabled` | The source node was disabled for this search. |
| `target_disabled` | The target node was disabled. |
| `unknown_node` | Source or target is not in the graph. |

## Query and answer results

These frozen dataclasses live in `src/traceline/pipeline.py`.

| Type | Fields |
| --- | --- |
| `Route` | `kind: Literal["path", "neighborhood", "unknown"]`, `anchors: list[str]` |
| `QueryResult` | `question: str`, `plan: Route`, `path: SearchResult \| None`, `neighbourhood: dict[str, int] \| None` |
| `AskResult` | `answer: str`, `verified: bool`, `log: list[str]`, `last: QueryResult` |

## JSON shape

`load_graph()` expects a document with `nodes` and `edges` arrays:

```json
{
  "nodes": [
    {
      "id": "Viktor",
      "label": "Viktor",
      "type": "person",
      "properties": {},
      "chunk_ids": ["c1"]
    },
    {
      "id": "ShellCorp",
      "label": "ShellCorp",
      "type": "company",
      "properties": {},
      "chunk_ids": ["c1"]
    }
  ],
  "edges": [
    {
      "id": "e1",
      "source": "Viktor",
      "target": "ShellCorp",
      "relation": "OWNS",
      "confidence": 0.9,
      "evidence": [
        { "chunk_id": "c1", "quote": "Viktor owns ShellCorp." }
      ],
      "properties": {}
    }
  ]
}
```

Nodes are added before edges, so an edge may reference any node in the same document.
Unknown keys are ignored by Pydantic's default configuration. Invalid types or a
confidence outside `(0, 1]` raise a validation error.

## Related

- [Graph model and storage](../architecture/graph-model)
- [TracelineEngine API](./engine)
- [Project layout and checks](./project-layout)
