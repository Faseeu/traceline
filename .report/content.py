"""Text for the Traceline report."""
from pathlib import Path

FIG = Path(__file__).resolve().parent / "figs"

BLOCKS = []


def h1(t):
    BLOCKS.append(("h1", t))


def h2(t):
    BLOCKS.append(("h2", t))


def p(t):
    BLOCKS.append(("p", t))


def lead(t):
    BLOCKS.append(("lead", t))


def bullets(items):
    BLOCKS.append(("bullets", items))


def numbered(items):
    BLOCKS.append(("numbered", items))


def quote(t):
    BLOCKS.append(("quote", t))


def note(label, t):
    BLOCKS.append(("note", label, t))


def fig(path, caption):
    BLOCKS.append(("fig", path, caption))


def table(head, rows, widths):
    BLOCKS.append(("table", head, rows, widths))


def pagebreak():
    BLOCKS.append(("pagebreak",))


# ------------------------------------------------------------------ 1
h1("1  Why this exists")
lead("Retrieval-augmented generation finds text that looks like a question and gives it to a model. "
     "For a single fact that is enough. For \u201chow is Viktor connected to Account99?\u201d it quietly stops working.")
p("The answer to a multi-hop question is a chain: Viktor owns ShellCorp, ShellCorp paid Account99. Two separate "
  "sentences, probably in two separate documents. Similarity search has no reason to return both, and even less "
  "reason to return them in the right order. The model can still guess the connection from the names, which is "
  "worse than failing, because the guess will read like an answer.")
p("There is a second problem that gets less attention. Even when the right chunks arrive, the answer is hard to "
  "check. A model can cite sources that do not support the sentence, or quote something that was never written. "
  "A reader who wants to know whether the answer is sound has to redo the search.")
p("Traceline is a small attempt at both problems. Documents become a graph of entities and relations. A question "
  "is matched to two entities, an actual search follows the links between them, and the model sees only the "
  "evidence on those links. Code then checks the answer against that evidence. If the check fails, the search "
  "widens and the system tries again.")
p("The claim is deliberately narrow. Every edge in an answer traces back to a sentence, and every citation can be "
  "checked without asking anyone to trust the model. Whether the sentence is true is a different question, and "
  "this project does not answer it.")
note("The one rule", "Nothing enters the graph without a quote that can be found in its source chunk. If the quote "
                     "cannot be found, the fact is dropped. Everything else is negotiable; this is not.")
quote("A route is a lead, not a conclusion. The tool shows you the chain and the sentences behind it. What you "
      "do with that is your business.")

# ------------------------------------------------------------------ 2
h1("2  What it does, with one example")
p("The demo graph is fictional. Sixty nodes, eighty-two relationships, seven node types, and a burner phone, "
  "because a case file without a burner phone is not a case file. Types are free text; nothing in the search "
  "branches on them.")
p("Ask how Viktor is connected to Account99 and the system does four things in order. It finds both names in "
  "the question and matches them to nodes. It sees two strong matches and decides that a path search is the "
  "right tool. The search returns Viktor \u2192 ShellCorp \u2192 Account99 through edges e1 and e2, with a cost of "
  "1/0.9 + 1/0.8 = 2.361. Finally it puts the two quotes next to the route, along with the chunk ids.")
p("The route is not the interesting part. The interesting part is what happens when you disable ShellCorp. The "
  "same search now returns Viktor \u2192 BurnerPhone \u2192 Account99 at 2.857, and the quotes behind that route are "
  "different. Two routes, four sentences, and a decision to make that the software cannot make for you.")
p("Everything above runs offline. The bundled graph, the guided traces, path search and neighbourhood search do "
  "not touch the network. Only two features call a model: drafting a free-form answer, and building a graph from "
  "pasted text.")
fig(str(FIG / "flow.png"), "Figure 1. Text goes in through the quote check; questions go in through anchoring and "
                         "search. The two halves meet at evidence.")

# ------------------------------------------------------------------ 3
h1("3  How it works")
p("There are six steps, and only two of them involve a language model. That ratio is intentional.")
h2("3.1  Getting facts into the graph")
p("Text is split on blank lines first, then on sentence boundaries, into chunks of at most about 700 characters. "
  "Each chunk goes to the model with a short instruction: return a JSON array of subject, relation, object and "
  "quote, and copy the quote exactly. The reply is parsed, and each item is checked against the chunk that "
  "produced it. If the quote, normalised for case and whitespace, is not a substring of the chunk, the item is "
  "thrown away.")
p("What survives becomes a node pair and an edge. Labels are the identity, lowercased for matching, so ShellCorp "
  "and shellcorp merge. Edges get confidence 0.8, which is a placeholder rather than a measurement, and the quote "
  "is attached as evidence with its chunk id.")
h2("3.2  Matching the question to nodes")
p("The question is tokenised with the same tokenizer used on node labels, which splits CamelCase and letter-digit "
  "boundaries: ShellCorp becomes shell and corp, Account99 becomes account and 99. BM25 scores every node whose "
  "words overlap the question. A second pass uses RapidFuzz to catch typos, with a cutoff of 80 and a rule that "
  "throws away ambiguous matches where the top two candidates are within five points of each other.")
p("A node counts as a hit if it shares at least one word with the question. That sounds obvious, and it was not "
  "the first thing I wrote. More on that in section 4.")
h2("3.3  Deciding what to search")
p("The router looks at the best score and keeps every hit at or above half of it. Two or more strong hits become "
  "a path plan using the top two. One strong hit becomes a neighbourhood plan. No hits become an unknown plan, "
  "and the system says it cannot tell rather than guessing.")
p("This is a heuristic. A question like \u201cwhat does ShellCorp own?\u201d names one entity, so it gets a "
  "neighbourhood. A question with two names gets a path, even if the asker meant something else entirely. The "
  "reasoning log shows which branch was taken, which is the only reason the shortcut is acceptable.")
h2("3.4  Searching")
p("Paths use uniform-cost search. Each edge costs 1/confidence, so a 0.9 edge costs 1.111 and a 0.7 edge costs "
  "1.429. Uncertain links are expensive, and the search returns the cheapest available route rather than the "
  "shortest one. The goal test happens when a node leaves the queue, not when it is pushed, because the first "
  "time a node is seen is not necessarily its cheapest route.")
p("Neighbourhoods use breadth-first search to a fixed number of hops. Every hop costs one, so the first visit to "
  "a node is its shortest distance and no priority queue is needed. The result is a map of node to hop count, "
  "not a ranked list. Ranking a neighbourhood would need a story about what makes one neighbour more interesting "
  "than another, and I did not have one.")
p("Both searches skip disabled nodes, and both can be restricted to the stored direction. Disabling is a query "
  "setting: the graph is never edited, so the original route is one toggle away.")
h2("3.5  Writing an answer")
p("Ask is optional. When it runs, the engine has already produced a route or a neighbourhood, and the model sees "
  "only the evidence lines from that result. Up to thirty edges, each rendered as an edge id, the two endpoints, "
  "the relation, the confidence and every recorded quote with its chunk id. Nothing else is sent. Not the rest "
  "of the graph, not the raw documents, not the question's history.")
p("The prompt asks for citations in square brackets, exact quotes, and the word INSUFFICIENT when the evidence "
  "does not settle the question. Temperature is zero. That does not make the model correct; it makes it "
  "repeatable.")
h2("3.6  Checking the answer, and trying again")
p("Two checks run on the draft. Every [eN] citation has to appear in the evidence that was sent, and every "
  "quoted string has to appear there too, compared case-insensitively after squeezing whitespace. The checker "
  "returns a list of problems rather than a yes or no, because the list is what goes into the log.")
p("If the draft is INSUFFICIENT or the checks fail, the engine increases the hop count and runs the query again. "
  "That usually means a wider neighbourhood, more edges, and a different set of facts. Three rounds, then it "
  "stops. An answer that never passes is still returned, marked unverified, with the log attached.")
fig(str(FIG / "loop.png"), "Figure 2. The drafting loop. The model writes prose; the checker decides whether the "
                         "citations survive; a failure widens the search instead of asking the model to try harder.")

# ------------------------------------------------------------------ 4
h1("4  Decisions, and what they cost")
lead("Most of the work was deciding what not to build. These are the choices that shaped the rest of the code, "
     "including the ones that made it slower or dumber.")
h2("4.1  A graph instead of a pile of chunks")
p("Relations are explicit, so a search can follow them and return evidence per link. It also means the course "
  "algorithms apply directly: uniform-cost search, breadth-first search, priority queues. A vector store would "
  "have hidden the interesting part behind a library.")
h2("4.2  Uniform-cost search, because confidence is not free")
p("Edges differ in reliability, so shortest is not best. Costing an edge at 1/confidence makes a shaky link "
  "expensive without pretending that confidence is a probability. The requirement is that costs are "
  "non-negative, which holds because confidence is capped at 1 and floored just above 0. Ties break by insertion "
  "order, using a counter, so repeated runs return the same route.")
h2("4.3  Breadth-first search for neighbourhoods")
p("A neighbourhood has no weights to respect, so BFS is the honest choice. It is also the one place where the "
  "code is short enough to read in one sitting, which is more valuable than it sounds when you are debugging at "
  "midnight.")
h2("4.4  What I did not use")
p("DFS does not give cheapest or shortest paths, so it was out immediately. Bidirectional search saves work on "
  "large graphs; the demo has tens of nodes, so the complexity would buy nothing. A* needs a heuristic that a "
  "generic graph does not provide. All three are reasonable next steps and none of them belongs in this version.")
h2("4.5  BM25 instead of embeddings")
p("Questions tend to name entities directly, and labels are short. Word matching finds Viktor in a question "
  "about Viktor. Embeddings would add a model, a vector store, another download and a new class of failure, for "
  "a problem that had not appeared yet. The rule I set was to add vectors only when BM25 visibly fails, and it "
  "has not failed often enough to justify the weight.")
p("The tokenizer matters more than the ranking function here. Without splitting CamelCase, a label like "
  "ShellCorp is one opaque token, and a question that says \u201cShell Corp\u201d misses it.")
h2("4.6  A rule based on shared words, not on the score sign")
p("The first version kept nodes with a score above zero. In a one-node graph, BM25 gave the only node a score of "
  "zero, and the filter dropped the obvious match. A one-node graph is a silly test, which is exactly why it was "
  "useful: the bug was in the assumption, not the edge case. A node now counts as a hit if it shares a word with "
  "the question, and the score is used for ordering only.")
p("Routing uses a relative cutoff, half of the best score, because BM25 scores have no fixed scale. They depend "
  "on the corpus, the query length and the number of documents. A threshold of 12 would mean nothing across "
  "datasets. Half of the best score is arbitrary too, but it is arbitrary in a way that survives a change of "
  "corpus.")
h2("4.7  Verification at both ends")
p("Facts are checked when they enter, answers when they leave. The first check is the one that matters most. "
  "Without it, an invented fact would enter the graph with a fabricated quote, and every later answer would "
  "verify cleanly against it. Checking only the answer would give the system a way to be confidently wrong.")
h2("4.8  A router made of a few lines")
p("Path, neighbourhood or unknown is a rule, not a judgement call. An LLM router would be more flexible and "
  "much harder to explain, and it would put a network call in the middle of a search that otherwise runs "
  "offline. If the rule fails often enough, that calculation changes.")
h2("4.9  Dependencies in one direction")
p("The layers run interface \u2192 pipeline \u2192 retrieval, agent and ingestion \u2192 storage \u2192 schemas. Search code is pure "
  "functions with no network access. Only the agent and ingestion modules talk to the model, and the model "
  "client is passed in as an argument, so tests can hand it a fake. An import-linter contract enforces the "
  "direction, which is the only reason the diagram is still true.")
h2("4.10  A domain-agnostic core")
p("Node and relation types are strings, and the domain lives in the data. That is why the same code can run an "
  "investigation demo with disabled-node what-ifs and a corporate ownership demo without a branch on node type.")
