"""Sections 5 to 8 and the appendix."""

EXTRA = [
    ("h1", "7  How it was built"),
    ("lead", "Four phases, each one ending with something that ran. The order mattered more than the schedule did."),
    ("p", "Phase one was the graph store and the two searches. At the end I could load the demo JSON, ask for a "
          "route between two names, and print the cost. The first version of the store used a plain DiGraph, "
          "which quietly collapsed two relationships between the same pair of nodes. Switching to a MultiDiGraph "
          "and keying edges by id fixed it, and taught me to write the duplicate-id check before writing the "
          "loader."),
    ("p", "Phase two was the dashboard. The interface forced a clean split between state and logic: the engine "
          "takes a question and returns a result, and the page only renders it. That split is why the same engine "
          "can be driven from a test with no browser. It also exposed how often I wanted to disable a node mid "
          "investigation, which became the what-if control. The proposal said Streamlit; the dashboard is "
          "NiceGUI, because the state handling behind a two-column layout was less work there than fighting "
          "the rerun model. The change is noted here only because the proposal named the other framework."),
    ("p", "Phase three was the part with the model: anchoring, routing, facts, drafting and the checker. This is "
          "where most of the debugging happened, and where the BM25 bug in section 6 showed up. The retry loop "
          "came last, after a run where the model correctly said INSUFFICIENT and the system had nothing to do "
          "about it."),
    ("p", "Phase four was ingestion from text. Chunking, the JSON prompt, the quote check and label merging. It "
          "was built after the verification loop, which is the right order: I already knew what a failure looked "
          "like, so the quote check was not an afterthought."),
    ("p", "Some things were cut on purpose. Embedding-based matching, aliases and entity resolution, contradiction "
          "detection, Personalized PageRank for ranking large neighbourhoods, a second model as a critic, and a "
          "public benchmark run. Each one has a reason to exist and none of them had a failing test behind it "
          "yet. Time was the other reason."),

    ("h1", "8  Evaluation"),
    ("p", "The checks in this section are functional rather than comparative: unit tests for the search and for "
          "anchoring, five end-to-end traces, and targeted tests of the verification loop. A scored comparison "
          "against a retrieval baseline needs a labelled question set, and that is the next piece of work rather "
          "than something this version contains."),
    ("p", "The five guided traces are the closest thing to an end-to-end test. Each one pins two endpoints, an "
          "optional disabled node, and the route the current graph should produce. The costs in the table come "
          "from running the search, not from arithmetic done by hand."),
    ("table", ["Trace", "Disabled", "Route", "Edges", "Cost"], [
        ["Viktor \u2192 Account99", "none", "Viktor \u2192 ShellCorp \u2192 Account99", "e1, e2", "2.361"],
        ["Account12 \u2192 Account99", "Zurich Branch", "Account12 \u2192 Wire Transfer 0412 \u2192 Account99", "e68, e69", "2.500"],
        ["ShellCorp \u2192 Account07", "none", "ShellCorp \u2192 Cyprus Registry \u2192 Caldera Imports \u2192 Account07", "e53\u2013e55", "4.028"],
        ["Viktor \u2192 Oskar Weiss", "none", "Viktor \u2192 Flight LX-208 \u2192 Oskar Weiss", "e81, e82", "3.095"],
        ["Gregor Anand \u2192 Northgate Logistics", "none", "Gregor Anand \u2192 Alder Import Export \u2192 Shipment 2290 \u2192 Rotterdam Warehouse \u2192 Northgate Logistics", "e40\u2013e42, e28", "4.649"],
    ], [3.2, 2.4, 7.2, 2.0, 1.4]),
    ("p", "The search tests are mostly about the cases that are easy to get wrong: a disabled endpoint "
          "returns a reason rather than an empty path, an unknown node does the same, directed and undirected "
          "searches disagree on the same graph, parallel edges pick the cheaper one, and a stale queue entry is "
          "not counted as an expansion. There is also a test that runs thirty random graphs through both my "
          "search and NetworkX's Dijkstra and compares the costs."),
    ("p", "The anchoring tests use typos rather than clean names, which is closer to what people type. Vikotr "
          "has to find Viktor, Vikotr Accoun98 has to plan a path, bananasphinx has to find nothing, and a graph "
          "containing both Viktor and Vikter has to return nothing for Vikotr, because picking one of them would "
          "be worse than admitting the match is unclear."),
    ("p", "Verification was tested by hand, with a fake model that returns a known answer. An answer citing an "
          "edge id that was not in the facts is rejected. An answer that paraphrases inside quotation marks is "
          "rejected. An answer containing INSUFFICIENT triggers the retry instead of being displayed. The log "
          "shows the reason each time, which is how I knew the checker was running at all."),
    ("p", "For Ask itself, a set of demo questions was run against the real model and read through by hand. "
          "They are not scored here, and a different model version would produce different prose; the value of "
          "the check was watching the verifier accept some drafts and reject others."),
    ("note", "Scope of these checks", "Everything above shows that the machinery behaves as specified: the "
                                      "search finds the route the design predicts, and the verifier rejects the "
                                      "drafts it is built to reject. Answer accuracy against a baseline is a "
                                      "different measurement, and it is listed under future work."),

    ("h1", "9  Limitations and scope"),
    ("p", "The system is careful about its evidence and simple about language, and both of those are visible in "
          "the same demo. The list below is what that costs."),
    ("bullets", [
        "Verification is mechanical. It checks that the cited ids and quotes exist in the evidence; it does not "
        "check that the source is genuine or that the sentence supports the relation it was attached to.",
        "Entity merging is exact-match on the label. Viktor and Viktor Marlow are two nodes, and nothing will "
        "tell you that they are the same person.",
        "Confidence on ingested edges is a fixed 0.8. It keeps uncertain links expensive, but it is not yet "
        "estimated from the text, so two extracted facts are weighted the same however clear the sentence is.",
        "BM25 misses paraphrases. If the question and the label share no word, anchoring finds nothing, however "
        "obvious the connection is to a human reader.",
        "The router only looks at the top two matches, and their order comes from scores rather than from the "
        "grammar of the question. \u201cWho owns Viktor?\u201d and \u201cWhat does Viktor own?\u201d route the same way.",
        "Amounts and dates live inside quotes. They are not structured fields, so you cannot filter or aggregate "
        "on them.",
        "The tokenizer handles ASCII letters only. Names with accents or non-Latin scripts will not split the way "
        "the rest of the system expects.",
        "A failed path is retried unchanged. The loop increases the neighbourhood size, which does nothing for a "
        "path plan with no route.",
        "Extraction is one model call per chunk with no retry and no repair, so a malformed JSON reply loses "
        "the chunk quietly. A repair pass is the obvious fix.",
    ]),
    ("note", "What verified covers", "The badge is a claim about the evidence, not about the world: every cited "
                                     "edge id and every quoted string appears in the evidence that produced the "
                                     "draft. The dashboard prints that definition next to the badge, and the "
                                     "report uses the word the same way."),

    ("h1", "10  What I would do next"),
    ("p", "The order below is the order I would actually work in, which is not the same as the order of "
          "interestingness."),
    ("numbered", [
        "A small labelled set of multi-hop questions over one ingested document, so the next change can be "
        "measured instead of argued about.",
        "Alias and entity resolution, so that one person is one node and the merge step stops depending on an "
        "exact label match.",
        "Embedding-based anchoring behind the same NodeIndex interface, switched on only when BM25 returns "
        "nothing, so the deterministic path stays the default.",
        "A critic pass that checks whether each quote actually supports the relation it was attached to. The "
        "mechanical checks are necessary and not sufficient; this is the honest next step, and it is also the "
        "hardest one.",
        "Bidirectional search and PageRank-style ranking, if the graphs ever grow past a few hundred nodes. Not "
        "before.",
    ]),
    ("p", "One thing I would not change is the shape of the output. A route, its cost, and a quote per edge is a "
          "better answer to a connection question than a paragraph, even when the paragraph is correct. The prose "
          "is a convenience. The chain is the answer."),

    ("h1", "Appendix: running it"),
    ("p", "The dashboard is a NiceGUI app. Python 3.12 or newer, uv for dependencies, and no key unless you want "
          "Ask or pasted-text ingestion."),
    ("code", "uv sync --extra ui\nuv run python -m interfaces.dashboard\n# http://localhost:8000"),
    ("p", "Both searches and all five guided traces work offline. For Ask, put GROQ_API_KEY in a .env file at the "
          "repository root or export it in the server environment. GROQ_MODEL is optional and defaults to "
          "openai/gpt-oss-20b. HOST and PORT exist if 0.0.0.0:8000 is not what you want."),
    ("p", "If the key badge stays amber after a restart, the process is not seeing the variable. The Test key "
          "button reports the actual error from the provider, which is usually more specific than anything the "
          "UI could guess."),
]
