---
title: What is Traceline?
description: An evidence-first graph investigation prototype — what it does, who it is for, and what it is not.
---

# What is Traceline?

Traceline is a small, evidence-first graph investigation prototype. It turns named
entities and the relationships between them into an interactive network, helps an analyst
follow connections, and keeps the supporting source quote close to each result.

It is designed around one idea: **a route is a lead, not a conclusion.** Every edge can
carry the quote that produced it, path search is deterministic, and free-form answers are
checked against the evidence they were given.

::: warning Fictional data
The bundled **Crosscurrent** case is synthetic training data. Traceline is a demo and
research project — not a production intelligence system, and not a tool that proves
wrongdoing.
:::

## What you can do with it

| Task | How it works |
| --- | --- |
| Connect two named entities | Find the cheapest path through the graph, with an optional direction constraint. |
| See what is nearby | Run a breadth-first neighborhood search and inspect nodes within 0–5 hops. |
| Test a what-if | Disable a node for one search and compare the new route with the old one. |
| Check a claim | Open a path and read the quote and chunk ID recorded on each edge. |
| Ask a question | Send a question plus selected evidence to Groq and review the answer, its plan, and its verification status. |
| Build a graph from text | Paste source text; the ingester extracts triples and keeps only those whose quote appears in the source. |

## Who it is for

Traceline is aimed at people who need to inspect multi-step connections — analysts,
researchers, students, and developers exploring graph search — and who want the path
calculation to be inspectable rather than hidden inside a model.

It is a reasonable fit when you want to:

- explain how two entities connect through intermediate records;
- compare alternative routes and see which edge cost changed the outcome;
- keep source quotes attached to relationships during review; or
- prototype a small, local-first investigation workflow.

## What it is not

Traceline does not provide:

- a graph database, durable case storage, access control, or audit logging;
- real-time ingestion or a GIS/map view (the PyVis network is a relationship map);
- embedding/vector search, semantic retrieval, PageRank, or general alias resolution;
- automated fact-checking, source authentication, or proof of intent; or
- a substitute for expert judgment or investigative process.

The LLM is used for **extraction** and **answer drafting**, never for calculating a graph
route. Guided traces and path searches work offline and without an API key.

## Where to read next

<div class="tl-grid">
  <a class="tl-card" href="./getting-started">
    <span class="tl-kicker">First run</span>
    <h3>Getting started</h3>
    <p>Install the UI extra, launch the dashboard, and open your first trace.</p>
  </a>
  <a class="tl-card" href="./demo-case">
    <span class="tl-kicker">Hands-on</span>
    <h3>The demo case</h3>
    <p>Walk the five guided routes and compare a what-if search.</p>
  </a>
  <a class="tl-card" href="../architecture/">
    <span class="tl-kicker">Internals</span>
    <h3>Architecture</h3>
    <p>Data flow, module boundaries, and the search algorithms.</p>
  </a>
</div>
