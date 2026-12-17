---
title: Evidence and limits
description: What the Verified badge checks, what it does not check, and where data crosses the network boundary.
---

# Evidence and limits

Traceline is built to keep a route inspectable. That does not make a route true. This page
states exactly what the app checks and where its guarantees stop.

## What “Verified” checks

When Ask produces an answer, `check_answer()` compares the draft against the evidence lines
that were sent to the model. It reports two kinds of problem:

| Check | Rule |
| --- | --- |
| Cited edge IDs | Every `[e…]` citation in the answer must appear in the supplied evidence lines. |
| Quoted strings | Every double-quoted string must appear in the evidence, compared case-insensitively. |

The engine also treats the literal token `INSUFFICIENT` as a failed attempt. On failure it
widens the neighborhood by one hop and retries, up to three rounds. A passing answer gets
the green **Verified** badge; a failing one remains unverified, with the problems recorded
in the reasoning log.

::: warning What “Verified” does not mean
It does **not** mean the source is authentic, every sentence is factually correct, the
quote supports the full claim, the relationship is legally meaningful, or that wrongdoing
occurred. It means the answer stayed inside the evidence it was given.
:::

## How an edge earns its quote

For pasted-text ingestion, a triple is accepted only if its quote appears in the source
chunk after lowercasing and whitespace normalization. That blocks a model from inventing
citations wholesale, but it cannot detect a real quote used to support a wrong
interpretation.

JSON-loaded edges can carry any evidence the file supplies. The bundled demo is synthetic;
its quotes are illustrative, not real source documents.

## Data boundary

| Action | Data sent | Destination | Works offline? |
| --- | --- | --- | :---: |
| Load demo JSON | Nothing leaves the process | Local | Yes |
| Guided traces | Nothing | Local | Yes |
| Path / neighborhood search | Nothing | Local | Yes |
| Browse graph and evidence | Nothing | Local | Yes |
| **Ask** | Question + selected evidence lines | Groq API | No |
| **Paste text → graph** | Source chunks | Groq API | No |

Groq is an external service; inference is not local. `GROQ_API_KEY` is read from the server
environment, and `GROQ_MODEL` selects the model (default `openai/gpt-oss-20b`).

Only submit material you are authorized to send to the configured provider. Do not paste
sensitive or regulated data into a demo deployment without that authorization.

## Known limitations

**Search**

- Returns one cheapest path, not every path or every equal-cost alternative.
- Uses positive edge weights only; a custom `cost_fn` must return non-negative values, and
  the implementation does not check that precondition.
- Neighborhood search counts hops and ignores confidence.
- Anchoring is lexical: BM25 plus fuzzy label matching. It is not embedding/vector search,
  semantic retrieval, PageRank, or general alias resolution.

**Data and state**

- The graph lives in memory; there is no graph database, delete API, durable case store,
  or query history.
- Dashboard state is per browser page.
- No account-level access control, audit logging, or multi-user collaboration.
- The PyVis view is a relationship map, not a geographic map.

**Evidence**

- Citation and quote checks are string-based and deliberately simple.
- No source authentication, deduplication of source reliability, or claim-level fact
  checking.
- Confidence is a routing weight, not a calibrated probability.

**Interface**

- The dashboard reads `engine.graph` to render and display evidence; this is a known
  presentation-layer coupling, not a second search implementation.
- The UI is authored in Python. Only the PyVis renderer ships browser-side visualization
  scripts.

## Responsible demo use

If you reuse the UI or dataset for a demo:

- keep the data synthetic or explicitly licensed;
- attach traceable quotes to important edges;
- include an alternate route and a dead end so cost and direction matter;
- show uncertainty rather than presenting a connection as proof; and
- label the output as leads for review, not findings.

## Related

- [How it works](./how-it-works) — the full pipeline.
- [Search and anchoring](../architecture/search) — algorithm-level limits.
- [Configuration](../reference/configuration) — environment variables and commands.
