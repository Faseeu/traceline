---
layout: home

hero:
  name: Traceline
  text: Follow the route. Review the evidence.
  tagline: An evidence-first graph investigation prototype. Turn entities and their relationships into a network you can trace, test with what-if questions, and check against source quotes.
  image:
    src: /hero-graph.svg
    alt: A highlighted route passing through a small relationship graph
  actions:
    - theme: brand
      text: Get started
      link: /guide/getting-started
    - theme: alt
      text: Explore the demo
      link: /guide/demo-case

features:
  - icon: 🧭
    title: Deterministic routing
    details: Uniform-cost search over a NetworkX graph. Same graph, same question, same route — no model in the loop.
  - icon: 🔍
    title: Forgiving entity matching
    details: BM25 ranks candidate nodes; a guarded RapidFuzz pass catches typos in entity names without rewriting the question.
  - icon: 🗂️
    title: Evidence on every edge
    details: Accepted relationships keep their source quote and chunk ID, so a route can be read back to the text that produced it.
  - icon: 🛡️
    title: Citation checks
    details: Answers must cite supplied edge IDs and quote supplied evidence. The checker is deliberately simple — and documented as such.
  - icon: 🧪
    title: What-if searches
    details: Disable a node, compare the new cheapest route, then restore it. The graph itself is never edited.
  - icon: 🐍
    title: Python core, Python UI
    details: Pydantic schemas, NetworkX storage, and a NiceGUI workspace. The docs cover the boundaries and the known gaps.
---

<div class="tl-eyebrow">The bundled case</div>

<div class="tl-stats">
  <div class="tl-stat"><span class="value">60</span><span class="label">graph nodes</span></div>
  <div class="tl-stat"><span class="value">82</span><span class="label">relationships</span></div>
  <div class="tl-stat"><span class="value">7</span><span class="label">node types</span></div>
  <div class="tl-stat"><span class="value">5</span><span class="label">guided traces</span></div>
</div>

Synthetic training data. A connection is a lead to inspect, not proof.

<div class="tl-section">

## The investigation loop

<div class="tl-steps">
  <div class="tl-step">
    <div>
      <h3>Match the entities</h3>
      <p>A BM25 index ranks graph labels against the question. Fuzzy matching only helps internal anchoring — it never edits what you asked.</p>
    </div>
  </div>
  <div class="tl-step">
    <div>
      <h3>Trace a route</h3>
      <p>Two strong anchors ask for a path; one asks for a neighborhood. Path cost defaults to <code>1 / confidence</code>, so stronger links are cheaper.</p>
    </div>
  </div>
  <div class="tl-step">
    <div>
      <h3>Review the evidence</h3>
      <p>Every accepted edge can carry a quote and chunk ID. The UI shows the path, its costs, and the exact evidence behind each step.</p>
    </div>
  </div>
</div>

</div>

<div class="tl-section">

## Run it locally

Requires **Python 3.12+** and **[uv](https://docs.astral.sh/uv/)**. Guided traces need no API key.

```sh
git clone https://github.com/Faseeu/traceline.git
cd traceline
uv sync --extra ui
uv run python -m interfaces.dashboard
```

Open `http://localhost:8000`. Only **Ask** and pasted-text ingestion call Groq.

</div>

<div class="tl-section">

## What “verified” means

::: warning Read this before quoting a result
The green **Verified** badge means the answer passed two basic checks: every cited edge ID
exists in the evidence lines, and every quoted string appears in them. It is **not** source
authentication, a fact-check of each sentence, or proof that wrongdoing occurred.
[Read the full evidence contract →](/guide/evidence-and-limits)
:::

</div>

<div class="tl-section">

## Find your way around

<div class="tl-grid">
  <a class="tl-card" href="./guide/getting-started">
    <span class="tl-kicker">Guide</span>
    <h3>Install and run</h3>
    <p>Set up the dashboard, learn the three views, and try the five guided traces.</p>
  </a>
  <a class="tl-card" href="./architecture/">
    <span class="tl-kicker">Architecture</span>
    <h3>How the system fits together</h3>
    <p>Data flow, module boundaries, search algorithms, and the dashboard lifecycle.</p>
  </a>
  <a class="tl-card" href="./reference/engine">
    <span class="tl-kicker">Reference</span>
    <h3>APIs and configuration</h3>
    <p>Engine methods, schemas, reason codes, environment variables, and checks.</p>
  </a>
  <a class="tl-card" href="./guide/how-it-works">
    <span class="tl-kicker">Concepts</span>
    <h3>From text to graph</h3>
    <p>Chunking, triple extraction, quote validation, anchoring, and answer checks.</p>
  </a>
</div>

</div>
