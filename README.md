# Traceline

Traceline is a small, evidence-first graph investigation prototype. It turns named
entities and their relationships into an interactive network, helps an analyst follow
connections, and keeps the supporting source quote close to each result.

The included case is fictional training data. Traceline is a demo/research project—not a
production intelligence system and not a tool that proves wrongdoing.

## What it uses

- **Python 3.12+** for the application and graph-search logic.
- **NetworkX `MultiDiGraph`** for the in-memory directed graph. Parallel relationships
  between the same pair of entities are allowed.
- **Pydantic** schemas for nodes, edges, search results, and evidence quotes.
- **BM25 (`rank-bm25`)** ranks candidate graph nodes; **RapidFuzz** adds typo-tolerant
  comparison against graph labels during entity anchoring. BM25 remains lightweight lexical
  matching, not embeddings or a general-purpose language search.
- **Groq API** for optional extraction from pasted text and natural-language answers. The
  model is configurable with `GROQ_MODEL` (default: `openai/gpt-oss-20b`); inference is
  not local.
- **NiceGUI** for the Python-authored web workspace and **PyVis** for the interactive
  graph. Dashboard UI and callbacks are written in Python; guided demo paths work locally
  without Groq.
- **Blume** (MIT, zero-config, Astro-based) for the documentation site in `docs/`, with
  local search, dark mode, Mermaid diagrams, and built-in PDF/EPUB export.
- **uv** for Python dependencies and commands.

The core code lives under `src/traceline`; the Python dashboard and graph renderer live
under `interfaces/`. The NiceGUI page calls the public `TracelineEngine` for query and
path operations. `lint-imports` checks that the core does not depend on UI packages.

Groq is an external API: pasted-text chunks are sent for extraction, and selected graph
evidence is sent when generating a free-form answer. Guided path searches and browsing
stay local. Do not paste sensitive material unless you are authorized to send it to the
configured model provider.

## How it works

1. **Load or build a graph.** The demo loads a JSON file into `GraphStore`. For pasted
   text, the ingester splits text into chunks, asks the configured LLM for subject–relation–
   object triples, and accepts a triple only when its quote can be found in the source
   chunk. Similar labels are merged using normalized text. Each accepted edge retains its
   quote and chunk ID as evidence.
2. **Find the entity anchors.** Traceline tokenizes graph labels and uses BM25 to rank
   nodes; RapidFuzz compares query terms of at least four characters with node labels
   (WRatio score of 80 or higher), skipping near-ties. It only adjusts internal anchors—
   it does not rewrite the question or show suggestions. The router chooses a path,
   neighborhood, or `unknown`.
3. **Trace connections.** Path search uses uniform-cost search. By default, edge cost is
   `1 / confidence`, so a higher-confidence edge costs less. Search can be directed or
   undirected, and selected nodes can be disabled without editing the graph. A separate
   breadth-first search lists nodes within a chosen number of hops.
4. **Answer from evidence.** For a natural-language question, the engine gives Groq the
   selected evidence lines and asks it to cite edge IDs and quote source text. A basic
   validator checks that cited edge IDs and quoted text appear in those lines; for a
   neighborhood-style query the engine can widen the hop radius and try again when the
   answer is insufficient or fails those checks.
5. **Show the work.** The UI renders the graph, highlights the chosen path or neighborhood,
   and displays the answer status and reasoning log. The path explorer also shows path costs,
   nearby nodes, and the evidence quotes attached to path edges.

### What “verified” means here

The green badge means the answer passed Traceline's current citation/quote checks. Those
checks are deliberately simple: they do **not** independently prove every statement in an
answer, validate the underlying source, or establish intent. Treat the graph as a set of
leads to review, not as a final conclusion.

## What problems it is useful for

Traceline is meant to make multi-step connections easier to inspect than reading a pile
of notes or scanning a large relationship table. It can help a user:

- see how two named entities connect through intermediate entities;
- find the nearest related entities around a person, account, company, device, or event;
- compare routes after temporarily disabling a node (a “what if this link/entity is
  unavailable?” exercise);
- inspect which source quote supports a relationship; and
- turn small text collections into a first-pass graph for human review.

It is not yet a replacement for a graph database, a GIS/map, a case-management system,
real-time ingestion, access-control/audit infrastructure, or expert judgment.

## Demo in the UI

The **Overview** view presents a synthetic network exercise with 60 graph objects and
82 relationships across people, companies, accounts, devices, locations, events, and
documents. It includes guided one-click traces such as:

- **Viktor → Account99** — the cheapest route uses ownership/payment edges; disable ShellCorp and rerun to compare the burner-phone route;
- **Account12 → Account99** — temporarily disable Zurich Branch to isolate the direct `Wire Transfer 0412` path;
- **ShellCorp → Account07** — follow the shared registry and company/account links;
- **Viktor → Oskar Weiss** — inspect the shared `Flight LX-208` record; and
- **Gregor Anand → Northgate Logistics** — follow contract/shipment/warehouse links.

Each guided trace uses local graph search and does not need an API key. Open a result to
see the highlighted path and the quotes recorded on its edges. The **Ask** view uses Groq
for a free-form evidence-backed response; **Path explorer** lets you choose endpoints and
adjust the neighborhood size.

Other examples worth building next are:

1. a tiny 4–6-node example to teach paths, direction, confidence, and disabled-node
   scenarios;
2. a synthetic cyber-incident graph connecting people, accounts, devices, IPs, and
   alerts;
3. a supply-chain disruption graph connecting suppliers, shipments, facilities, and
   contracts; or
4. a procurement/conflict-of-interest graph with clear source documents and competing
   explanations.

For a good demo, keep the dataset synthetic or explicitly licensed, attach traceable
quotes to important edges, include at least one alternate route and one dead end, and
show uncertainty instead of presenting a connection as proof.

## Run it

From the repository root:

```sh
uv sync --extra ui
cp .env.example .env            # then set GROQ_API_KEY (needed only for Ask and pasted-text ingestion)
uv run python -m interfaces.dashboard
```

`uv` is the shortest route. With pip, the steps are a virtual environment plus the `ui`
extra:

```sh
python3 -m venv .venv
source .venv/bin/activate           # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -e ".[ui]"
python -m interfaces.dashboard
```

On Windows, create the environment with `py -3.12 -m venv .venv`, activate with
`.\venv\Scripts\activate.bat` in Command Prompt, and copy the env file with `copy`
instead of `cp`. `python --version` must report 3.12 or newer.

Open the local URL printed by NiceGUI (by default `http://localhost:8000`; in a remote
workspace, use the platform's forwarded preview URL). The guided case and graph browsing
work without `GROQ_API_KEY`; asking a natural-language question or building from pasted
text calls Groq. Set `HOST` or `PORT` only if you need to override the defaults (`0.0.0.0`
and `8000`).

## Tests and architecture check

```sh
uv run --with pytest python -m pytest -q
uv run lint-imports
```

## Documentation

The documentation is a [Blume](https://useblume.dev) site in [`docs/`](docs), organised
into three sections:

- **Guide** — what Traceline is, getting started, the demo case, how it works, evidence and
  limits;
- **Architecture** — system overview, graph model and storage, search and anchoring, the
  dashboard; and
- **Reference** — the `TracelineEngine` API, data schemas, configuration, and project
  layout.

Run it locally (Node.js 22.23+):

```sh
npm install
npm run dev
```

The dev server prints the local URL (by default `http://localhost:4321`). Build static
output with `npm run build`; the result lands in `dist/`.

Every page has an **Export** action for PDF and EPUB. The hidden
[project guide](docs/project-guide.mdx) collects all pages into one document for a single
PDF; open it and choose **Export → Export to PDF**.

Alongside the site, the repository ships [`public/traceline-report.docx`](public/traceline-report.docx):
a course report written from the source. Motivation, the six steps, the design decisions and
what they cost, the build phases, and an honest account of what was tested and what was not.
Two original figures and the five traced routes, with the costs the search actually returns.

The same folder holds `public/traceline-submission.zip`, the whole repository in one
archive: `src/`, `interfaces/`, `data/`, `docs/` (as three DOCX volumes), `public/`, the
packaging files, this README and the report. Tests, the report build scripts, caches,
dotfiles and the licence are left out.
