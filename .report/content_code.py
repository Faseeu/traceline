"""Sections 4 and 5: what lives where, and how to drive it headless."""
from kit import start

_s, (h1, h2, p, lead, bullets, numbered, quote, note, fig, table, pagebreak) = start()
BLOCKS = _s.blocks


h1("4  The code, file by file")
lead("Twelve Python files, about 1,800 lines, and a little over half of that is the dashboard. The rest is "
     "small enough to read in one sitting, which is deliberate.")
p("The package is arranged in layers and the imports only ever point one way: interface \u2192 pipeline \u2192 agent, "
  "ingestion, retrieval \u2192 storage \u2192 schemas. Search code imports nothing from the interface, and the model "
  "client is passed in rather than imported by the modules that need it. An import-linter contract in "
  "pyproject.toml fails the build if that direction is broken, which is the only reason it is still true.")

h2("4.1  The package, module by module")
table(["File", "What is in it"], [
    ["traceline/schemas.py", "Evidence, Node, Edge and SearchResult. Pydantic models, the only place validation happens."],
    ["traceline/storage/graph_store.py", "GraphStore: nodes and edges by id, a MultiDiGraph for adjacency, and edges_from(node, directed=)."],
    ["traceline/storage/loader.py", "load_graph(path), which reads the JSON demo files into a GraphStore."],
    ["traceline/retrieval/anchoring.py", "tokenize, node_text and NodeIndex. BM25 over label words, then a RapidFuzz pass for typos."],
    ["traceline/retrieval/router.py", "The Route dataclass and route(hits). Three outcomes, no model call."],
    ["traceline/retrieval/graph_search.py", "find_path (uniform-cost) and neighborhood (breadth-first). Cost is 1/confidence by default."],
    ["traceline/agent/answer.py", "collect_facts, neighbourhood_edge_ids, check_answer and the system prompt."],
    ["traceline/agent/llm.py", "groq_complete(system, user). The only function in the repository that opens a socket."],
    ["traceline/ingestion/extractor.py", "split_chunks, extract_triples and ingest: text in, quote-checked graph out."],
    ["traceline/pipeline.py", "TracelineEngine with query, simulate_outage and ask, plus the two result dataclasses."],
    ["interfaces/graph_view.py", "render_graph_html: the pyvis view, as a string."],
    ["interfaces/dashboard.py", "The NiceGUI page, tabs, guided traces and the Ask panel. The only file that knows about a browser."],
], [5.6, 10.6])

h2("4.2  The calls worth knowing")
table(["Call", "Returns", "What it does"], [
    ["load_graph(path)", "GraphStore", "Validates nodes and edges, raises on duplicates"],
    ["find_path(g, a, b, ...)", "SearchResult", "Cheapest route; disabled set and direction are arguments"],
    ["neighborhood(g, a, hops)", "dict[str, int]", "Node id to hop count, breadth-first"],
    ["NodeIndex(g).search(q)", "list[(id, score)]", "Ranked anchors, shared-word filter applied"],
    ["route(hits)", "Route", "path, neighborhood or unknown"],
    ["collect_facts(g, ids)", "list[str]", "One line per edge with every quote"],
    ["check_answer(text, facts)", "list[str]", "Problems found; empty means it passes"],
    ["engine.query(q, ...)", "QueryResult", "Plan plus a path or a neighbourhood"],
    ["engine.simulate_outage(a, b, off)", "SearchResult", "Same search with nodes removed"],
    ["engine.ask(q, llm=...)", "AskResult", "Draft, verified flag and the round log"],
    ["ingest(text, llm)", "GraphStore", "Chunks, triples, quote check, merge"],
], [5.6, 4.2, 6.4])

h2("4.3  Where to start reading")
p("loader.py is the shortest way in: it ends with a __main__ block that loads the four-node demo and prints its "
  "nodes, edges and the evidence on one of them. graph_search.py and anchoring.py have the same, so each file "
  "can be run on its own before the dashboard exists.")
p("After that the order is: schemas, storage, search, anchoring and router, pipeline, and the interface last. "
  "Reading pipeline.py first is tempting and mildly confusing, because everything it does is three lines of "
  "delegation.")

h2("4.4  Four conventions that keep it small")
bullets([
    "Results are frozen dataclasses or pydantic models. Nothing mutates a SearchResult after it is returned.",
    "Failures are reason codes, not exceptions. A missing node returns reason='unknown_node' with found=False, and "
    "the caller decides what to show.",
    "Ids are strings and types are free text, so the domain stays in the data and never in a branch.",
    "The model is a parameter. Every function that needs one takes llm: Callable[[str, str], str], which is why "
    "the tests run in under a second and never touch the network.",
])

h1("5  Using the pipeline without the interface")
lead("Nothing in the core knows what a browser is. The dashboard is one caller; a script, a notebook or a test "
     "is another, and the same three methods serve all of them.")
p("Start with a graph and a pair of node labels. This is the whole path search, with one node removed to force "
  "the second route:")
code = ("from traceline.storage.loader import load_graph\n"
        "from traceline.retrieval.graph_search import find_path\n"
        "\n"
        "graph = load_graph(\"data/demo/case_large.json\")\n"
        "result = find_path(graph, \"Viktor\", \"Account99\",\n"
        "                   disabled=frozenset({\"ShellCorp\"}))\n"
        "\n"
        "result.path_nodes    # ['Viktor', 'BurnerPhone', 'Account99']\n"
        "result.path_edges    # ['e3', 'e4']\n"
        "round(result.total_cost, 3)   # 2.857")
BLOCKS.append(("code", code))
p("When there is no route, nothing raises. result.found is False and result.reason says why: no_route, "
  "source_disabled, target_disabled or unknown_node. That is enough for a script to tell the difference between "
  "a bad name and a genuinely missing link.")
p("The engine wraps the same calls with anchoring and routing in front, so a question goes in instead of two "
  "labels:")
code = ("from traceline.pipeline import TracelineEngine\n"
        "\n"
        "engine = TracelineEngine(graph)\n"
        "out = engine.query(\"Who paid Account99?\", hops=3)\n"
        "\n"
        "out.plan.kind        # 'neighborhood' for this question\n"
        "out.neighbourhood    # {'Account99': 0, ...} node id -> hops")
BLOCKS.append(("code", code))
p("Ask takes the model as an argument, so a fake one is enough to exercise the verification loop. The callable "
  "gets the system prompt and the user message; anything that returns a string works.")
code = ("def fake_llm(system, user):\n"
        "    return ('ShellCorp paid Account99 [e2]. '\n"
        "            'Quote: \"ShellCorp transferred funds to Account99.\"')\n"
        "\n"
        "res = engine.ask(\"How is Viktor connected to Account99?\", llm=fake_llm)\n"
        "res.verified    # True\n"
        "res.log[-1]\n"
        "# 'round 1: plan=path, hops=2, 2 facts, insufficient=False, problems=[]'")
BLOCKS.append(("code", code))
p("Swap fake_llm for traceline.agent.llm.groq_complete and the answers come from the model instead. Ingestion "
  "works the same way: ingest(text, llm=groq_complete) returns a GraphStore built from pasted text, and the "
  "quote check runs before anything is added.")
note("No key needed", "Every call on this page except the two that take a real model runs offline. That is how "
                      "the tests and the five guided traces work.")
