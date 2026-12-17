---
title: How it works
description: The path from source text to a graph, a route, and a checked answer.
---

# How it works

Traceline separates four concerns: **extraction** turns text into structured facts,
**storage** holds a graph, **search** is deterministic, and **answer generation** is
optional and checked. The model never chooses a route.

```mermaid
flowchart LR
    A["Demo JSON"] --> C["GraphStore<br/>nodes · edges · evidence"]
    B["Pasted text"] --> D["ingest()<br/>chunk → extract → validate"]
    D --> C
    C --> E["TracelineEngine<br/>NodeIndex + router"]
    E --> F["find_path()<br/>uniform-cost search"]
    E --> G["neighborhood()<br/>breadth-first"]
    F --> H["Evidence lines"]
    G --> H
    H --> I["Groq answer<br/>(optional)"]
    I --> J["Citation / quote checks"]

    classDef local fill:#0f2f2c,stroke:#2dd4bf,color:#d7fffa
    classDef remote fill:#2a2113,stroke:#fbbf24,color:#ffefce
    class A,B,C,D,E,F,G,H,J local
    class I remote
```

Everything in teal is local and deterministic. Only the answer draft (and pasted-text
extraction) leaves the machine.

## 1. Build or load a graph

**Bundled JSON.** `load_graph()` reads the file, validates each record with Pydantic, adds
nodes first, then edges. The graph is an in-memory NetworkX `MultiDiGraph`; parallel
relationships between the same pair of nodes are allowed and distinguished by edge ID.

**Pasted text.** Ingestion runs in four steps:

| Step | Behavior |
| --- | --- |
| Chunk | Split on blank lines, then at sentence boundaries, into chunks of at most ~700 characters. |
| Extract | Ask the configured LLM for a JSON array of subject, relation, object, types, and an exact quote. |
| Validate | Keep a triple only when its non-empty quote appears in the source chunk, compared case-insensitively with normalized whitespace. |
| Store | Merge nodes by normalized label, skip self-links and duplicate triples, and attach the quote plus chunk ID to each accepted edge. |

Extracted edges receive a default confidence of `0.8`. The quote check is a useful
safeguard against unsupported extraction; it is not source authentication and does not
prove that the extracted relationship is semantically correct.

## 2. Find the entity anchors

Each engine builds one `NodeIndex` per graph and reuses it.

1. Labels are tokenized (including CamelCase splits such as `ShellCorp` → `shell`, `corp`)
   and indexed with BM25.
2. A BM25 hit requires at least one overlapping token.
3. Query terms of four or more characters are also compared to node labels with RapidFuzz
   `WRatio`. A fuzzy candidate must score **≥ 80** and lead the runner-up by **≥ 5
   points**; otherwise it is skipped as ambiguous.
4. Accepted fuzzy scores are scaled against the BM25 baseline and merged into the ranked
   hit list.

Matching only influences **internal anchoring**. Traceline does not rewrite the question,
show suggestions, or expose a typeahead.

## 3. Choose a plan

`route()` treats a score at least half of the best score as a *strong* hit:

- **two or more** strong hits → a `path` plan between the top two anchors;
- **one** strong hit → a `neighborhood` plan around it;
- **none** → an `unknown` plan.

```mermaid
flowchart TD
    Q["Question"] --> I["NodeIndex.search()"]
    I --> R{"Strong anchors<br/>(score ≥ 50% of best)"}
    R -->|"2 or more"| P["find_path()"]
    R -->|"1"| N["neighborhood()"]
    R -->|"0"| U["unknown"]
```

## 4. Search the graph

Path search is **uniform-cost search** with a min-heap. The default cost of an edge is
`1 / confidence`, so a higher-confidence edge is cheaper.

- Traversal is undirected by default; `directed=True` follows only edge direction.
- A `disabled` set excludes nodes for that query without mutating the graph.
- The goal is accepted when it is popped from the heap, and older expensive heap entries
  are skipped.
- A custom `cost_fn` can replace the default cost.

Neighborhood search is breadth-first and counts hops, ignoring confidence. The source is
included at hop zero. The dashboard exposes 0–5 hops.

Read [Search and anchoring](../architecture/search) for the algorithm details and a worked
example.

## 5. Answer from evidence

For **Ask**, the engine selects evidence and gives the model only those lines:

```text
[e1] Viktor -OWNS-> ShellCorp (confidence 0.9) "Viktor Marlow owns Halden Trading." (c1)
```

The model is instructed to answer from that evidence, cite edge IDs in square brackets,
copy quotes exactly, and reply `INSUFFICIENT` when the evidence does not answer the
question. The engine then checks the draft:

- every cited `[e…]` ID must appear in the supplied lines;
- every quoted string must appear in those lines (case-insensitive).

If the answer is insufficient or fails a check, the engine increments the hop radius
(which affects a neighborhood plan) and tries again, for up to **three rounds**. If no route or evidence is found, it
returns “I can't tell from the graph.” rather than guessing.

::: warning The checks are narrow
A passing answer is marked **Verified**, but the checks do not validate the source, every
statement in the answer, or intent. See [Evidence and limits](./evidence-and-limits).
:::

## Where to go deeper

- [Graph model and storage](../architecture/graph-model) — schemas, `GraphStore`, ingestion.
- [Search and anchoring](../architecture/search) — BM25, RapidFuzz, path search, worked example.
- [Dashboard](../architecture/dashboard) — views, state lifecycle, and rendering.
- [Configuration](../reference/configuration) — environment variables and commands.
