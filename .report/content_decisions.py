"""Section 6: the decisions, and what each one costs."""
from kit import start

_s, (h1, h2, p, lead, bullets, numbered, quote, note, fig, table, pagebreak) = start()
BLOCKS = _s.blocks


h1("6  Decisions, and what they cost")
lead("Most of the work was deciding what not to build. These are the choices that shaped the rest of the code, "
     "including the ones that made it slower or dumber.")
h2("6.1  A graph instead of a pile of chunks")
p("Relations are explicit, so a search can follow them and return evidence per link. It also means the course "
  "algorithms apply directly: uniform-cost search, breadth-first search, priority queues. A vector store would "
  "have hidden the interesting part behind a library.")
h2("6.2  Uniform-cost search, because confidence is not free")
p("Edges differ in reliability, so shortest is not best. Costing an edge at 1/confidence makes a shaky link "
  "expensive without pretending that confidence is a probability. The requirement is that costs are "
  "non-negative, which holds because confidence is capped at 1 and floored just above 0. Ties break by insertion "
  "order, using a counter, so repeated runs return the same route.")
h2("6.3  Breadth-first search for neighbourhoods")
p("A neighbourhood has no weights to respect, so BFS is the honest choice. It is also the one place where the "
  "code is short enough to read in one sitting, which is more valuable than it sounds when you are debugging at "
  "midnight.")
h2("6.4  What I did not use")
p("DFS does not give cheapest or shortest paths, so it was out immediately. Bidirectional search saves work on "
  "large graphs; the demo has tens of nodes, so the complexity would buy nothing. A* needs a heuristic that a "
  "generic graph does not provide. All three are reasonable next steps and none of them belongs in this version.")
h2("6.5  BM25 instead of embeddings")
p("Questions tend to name entities directly, and labels are short. Word matching finds Viktor in a question "
  "about Viktor. Embeddings would add a model, a vector store, another download and a new class of failure, for "
  "a problem that had not appeared yet. The rule I set was to add vectors only when BM25 visibly fails, and it "
  "has not failed often enough to justify the weight.")
p("The tokenizer matters more than the ranking function here. Without splitting CamelCase, a label like "
  "ShellCorp is one opaque token, and a question that says \u201cShell Corp\u201d misses it.")
h2("6.6  A rule based on shared words, not on the score sign")
p("The first version kept nodes with a score above zero. In a one-node graph, BM25 gave the only node a score of "
  "zero, and the filter dropped the obvious match. A one-node graph is a trivial test, which is exactly why it was "
  "useful: the bug was in the assumption, not the edge case. A node now counts as a hit if it shares a word with "
  "the question, and the score is used for ordering only.")
p("Routing uses a relative cutoff, half of the best score, because BM25 scores have no fixed scale. They depend "
  "on the corpus, the query length and the number of documents. A threshold of 12 would mean nothing across "
  "datasets. Half of the best score is arbitrary too, but it is arbitrary in a way that survives a change of "
  "corpus.")
h2("6.7  Verification at both ends")
p("Facts are checked when they enter, answers when they leave. The first check is the one that matters most. "
  "Without it, an invented fact would enter the graph with a fabricated quote, and every later answer would "
  "verify cleanly against it. Checking only the answer would give the system a way to be confidently wrong.")
h2("6.8  A router made of a few lines")
p("Path, neighbourhood or unknown is a rule, not a judgement call. An LLM router would be more flexible and "
  "much harder to explain, and it would put a network call in the middle of a search that otherwise runs "
  "offline. If the rule fails often enough, that calculation changes.")
h2("6.9  Dependencies in one direction")
p("The layers run interface \u2192 pipeline \u2192 retrieval, agent and ingestion \u2192 storage \u2192 schemas. Search code is pure "
  "functions with no network access. Only the agent and ingestion modules talk to the model, and the model "
  "client is passed in as an argument, so tests can hand it a fake. An import-linter contract enforces the "
  "direction, which is the only reason the diagram is still true.")
h2("6.10  A domain-agnostic core")
p("Node and relation types are strings, and the domain lives in the data. That is why the same code can run an "
  "investigation demo with disabled-node what-ifs and a corporate ownership demo without a branch on node type.")
