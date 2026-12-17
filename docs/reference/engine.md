---
title: TracelineEngine API
description: Signatures, parameters, and return types for query, path simulation, and ask.
---

# `TracelineEngine`

`src/traceline/pipeline.py`

The single facade the interface uses for query, path, and answer operations. Construct it
with a loaded graph:

```python
from traceline.pipeline import TracelineEngine
from traceline.storage.loader import load_graph

engine = TracelineEngine(load_graph("data/demo/case_large.json"))
```

The engine builds one `NodeIndex` at construction and reuses it. If you change the graph
afterwards, create a new engine so the index reflects the change.

## Constructor

```python
TracelineEngine(graph: GraphStore)
```

| Attribute | Type | Notes |
| --- | --- | --- |
| `graph` | `GraphStore` | Read-only property. Intended temporarily for rendering and evidence display; routing stays in the engine. |

## `query()`

```python
engine.query(
    question: str,
    *,
    directed: bool = False,
    disabled: frozenset[str] = frozenset(),
    hops: int = 2,
    top_k: int = 5,
) -> QueryResult
```

| Parameter | Meaning |
| --- | --- |
| `question` | Natural-language text used for lexical anchoring. Not rewritten. |
| `directed` | `False` traverses incoming and outgoing edges; `True` follows only edge direction. |
| `disabled` | Node IDs excluded from this query only. The graph is not mutated. |
| `hops` | Neighborhood radius for a one-anchor plan. |
| `top_k` | Maximum anchored nodes returned by the index. |

Returns a frozen `QueryResult`:

| Field | Type | Present when |
| --- | --- | --- |
| `question` | `str` | Always |
| `plan` | `Route` | Always; `kind` is `path`, `neighborhood`, or `unknown` |
| `path` | `SearchResult \| None` | Plan is `path` |
| `neighbourhood` | `dict[str, int] \| None` | Plan is `neighborhood`; maps node ID → hop count |

::: tip Spelling
The field is `neighbourhood` (British spelling), matching the source.
:::

```python
result = engine.query("How is Viktor connected to Account99?")
print(result.plan.kind)              # 'path'
print(result.path.path_nodes)        # ['Viktor', 'ShellCorp', 'Account99']
print(result.path.path_edges)        # ['e1', 'e2']
print(round(result.path.total_cost, 3))  # 2.361
```

## `simulate_outage()`

```python
engine.simulate_outage(
    source: str,
    target: str,
    disabled: frozenset[str],
    *,
    directed: bool = False,
) -> SearchResult
```

Runs `find_path()` directly between two node IDs with selected nodes disabled. Use it for
path-explorer searches and what-if comparisons. It does not perform anchoring or routing.

```python
route = engine.simulate_outage(
    "Viktor",
    "Account99",
    frozenset({"ShellCorp"}),
)
print(route.path_nodes, route.path_edges)  # ['Viktor', 'BurnerPhone', 'Account99'] ['e3', 'e4']
```

See [`SearchResult`](./schemas#searchresult) for reason codes.

## `ask()`

```python
engine.ask(
    question: str,
    llm: Callable[[str, str], str],
    *,
    directed: bool = False,
    disabled: frozenset[str] = frozenset(),
    max_rounds: int = 3,
) -> AskResult
```

`llm` is a `(system, user) -> str` callable. `traceline.agent.llm.groq_complete` is the
bundled implementation; tests and offline experiments can pass a stub.

Returns a frozen `AskResult`:

| Field | Type | Meaning |
| --- | --- | --- |
| `answer` | `str` | The final drafted answer, verified or not. |
| `verified` | `bool` | Whether the draft passed citation and quote checks. |
| `log` | `list[str]` | One line per round: plan, hops, fact count, insufficiency, problems. |
| `last` | `QueryResult` | The final query plan and evidence selection. |

### The retry loop

```text
hops = 2
for round in 1..max_rounds:
    result = query(question, hops=hops, ...)
    if result.path found:      edge_ids = result.path.path_edges
    elif result.neighbourhood: edge_ids = edges inside the neighbourhood
    else:                      return "I can't tell from the graph." (unverified)

    facts = collect_facts(edge_ids)          # at most 30 lines
    answer = llm(SYSTEM, question + evidence)
    problems = check_answer(answer, facts)

    if answer has no "INSUFFICIENT" and problems is empty:
        return verified result
    hops += 1
return unverified result
```

`collect_facts()` renders one line per edge, including confidence and any evidence quotes:

```text
[e1] Viktor -OWNS-> ShellCorp (confidence 0.9) "Viktor owns ShellCorp." (c1)
```

The system prompt instructs the model to use only those lines, cite edge IDs in square
brackets, copy quotes exactly, and answer `INSUFFICIENT` when the evidence is inadequate.

## Related

- [Data schemas](./schemas) — `SearchResult`, `Route`, and graph models.
- [Search and anchoring](../architecture/search) — algorithm details.
- [Evidence and limits](../guide/evidence-and-limits) — what verification covers.
