import re

from rank_bm25 import BM25Okapi

from traceline.schemas import Node
from traceline.storage.graph_store import GraphStore


def tokenize(text) -> list[str]:

    # Boundary detection
    pattern = r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+(?:\.\d+)?"

    # Extraction
    tokens = re.findall(pattern, text)

    # Normalization
    normalized = [t.lower() for t in tokens]

    return normalized


def node_text(node: Node) -> str:
    """The text BM25 sees for a node. Label only, for now."""
    return node.label


class NodeIndex:
    """BM25 index over node text. Built once, queried many times."""

    def __init__(self, graph: GraphStore, *, k1: float = 1.5, b: float = 0.75):
        self._ids: list[str] = []
        corpus: list[list[str]] = []
        for node in graph.nodes():
            self._ids.append(node.id)
            corpus.append(tokenize(node_text(node)))
        # BM25Okapi crashes if every document is empty, so skip building it then.
        self._bm25 = BM25Okapi(corpus, k1=k1, b=b) if any(corpus) else None
        self._token_sets = [set(toks) for toks in corpus]

    def search(self, question: str, top_k: int = 5) -> list[tuple[str, float]]:
        """Return up to top_k (node_id, score) pairs, best first.
        A node is a hit only if it shares at least one token with the question."""
        if self._bm25 is None:
            return []
        tokens = tokenize(question)
        if not tokens:
            return []
        wanted = set(tokens)
        scores = self._bm25.get_scores(tokens)
        hits = [
            (node_id, max(float(s), 1e-6))   # floor keeps scores positive for the router
            for node_id, s, toks in zip(self._ids, scores, self._token_sets)
            if wanted & toks
        ]
        hits.sort(key=lambda pair: pair[1], reverse=True)
        return hits[:top_k]

if __name__ == "__main__":
    for t in [
        "ShellCorp",
        "Account99",
        "Account 99",
        "Laptop-X1",
        "Wire Transfer 0412",
        "Flight LX-208",
        "  ?! ",
        "Who owns ShellCorp?",
    ]:
        print(repr(t), tokenize(t))
