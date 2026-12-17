---
title: The demo case
description: Walk the five guided traces in the bundled Crosscurrent case and compare a what-if search.
---

# The demo case

The dashboard loads `data/demo/case_large.json` — a fictional **Crosscurrent** training
case. It contains 60 graph objects and 82 relationships across seven free-text node types.

| Type | Count | Examples |
| --- | ---: | --- |
| Person | 14 | Viktor, Oskar Weiss, Gregor Anand |
| Company | 14 | ShellCorp, Caldera Imports, Northgate Logistics |
| Account | 10 | Account99, Account12, Account07 |
| Location | 8 | Zurich Branch, Rotterdam Warehouse, Cyprus Registry |
| Device | 6 | BurnerPhone, laptops |
| Event | 5 | Flight LX-208, Shipment 2290 |
| Document | 3 | Registry and contract records |

Node types are free strings, not an enum. Nothing in the search depends on the type; it is
display metadata.

## The five guided traces

Each trace is a preset over the bundled graph: it selects two endpoints, optionally
disables a node, and runs a local path search. No API key is used.

<RouteExplorer />

The routes above mirror the `DEMO_MISSIONS` presets in `interfaces/dashboard.py`. The ↺
marker means an undirected search walked that edge against its stored direction — a
property of the record, not an error.

### What each trace demonstrates

| Trace | Route | Evidence | Why it is interesting |
| --- | --- | --- | --- |
| Trace the account | Viktor → ShellCorp → Account99 | `e1`, `e2` | The cheapest route uses ownership and payment edges (cost 2.361). |
| Isolate the transfer | Account12 → Wire Transfer 0412 → Account99 | `e68`, `e69` | Disabling **Zurich Branch** removes the shared-branch route and isolates the wire record. |
| Follow the registry link | ShellCorp → Cyprus Registry → Caldera Imports → Account07 | `e53`–`e55` | Two companies share a registry record, linking a company to an account it does not pay directly. |
| Check shared travel | Viktor → Flight LX-208 → Oskar Weiss | `e81`, `e82` | The flight record is the cheapest connection between the two people; a longer alternate route exists. |
| Follow the shipment | Gregor Anand → Alder Import Export → Shipment 2290 → Rotterdam Warehouse → Northgate Logistics | `e40`–`e42`, `e28` | A four-hop supply-chain route ending on a reverse-traversed ownership edge. |

## Try a what-if search

The point of disabling a node is to ask *“what changes if this record or entity is
unavailable?”* It is a query setting, not an edit.

1. Open **Path explorer** and choose `Viktor` → `Account99`.
2. Run the search. Note the route, its edges, and the total cost.
3. Under **Graph controls**, enable `ShellCorp`.
4. Re-run the search. The cheapest route becomes
   `Viktor → BurnerPhone → Account99` via `e3`, `e4`, at cost 2.857 instead of 2.361.
5. Open the path evidence and compare the quotes behind the two routes.

Because default edge cost is `1 / confidence`, a route can change when a high-confidence
link disappears even if a longer alternative exists. Equal-cost alternatives are not all
returned — the search stops at one cheapest path.

::: tip Compare, don't conclude
Two routes to the same account are two leads to review, not a ranking of suspicion. The
quote behind each edge is the thing to check.
:::

## Bring your own data

There are two entry points:

**Paste text (requires Groq).** Use the **Data source** panel. The ingester splits the
text into chunks of about 700 characters, asks the configured model for
subject–relation–object triples, and keeps a triple only when its quote appears in the
source chunk. Accepted edges retain that quote and chunk ID. This is a first-pass graph
for review, not a verified case file.

**Load JSON.** `load_graph()` validates a JSON document with the same `nodes` and `edges`
shape as the demo. See [Data schemas](../reference/schemas) for fields and validation
rules.

For a useful demo dataset: keep it synthetic or explicitly licensed, attach traceable
quotes to important edges, include at least one alternate route and one dead end, and show
uncertainty instead of presenting a connection as proof.
