import re

from rapidfuzz import fuzz, process, utils
from rank_bm25 import BM25Okapi

from traceline.schemas import Node
from traceline.storage.graph_store import GraphStore


def tokenize(text: str) -> list[str]:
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
    """Index node labels for BM25 ranking and RapidFuzz typo-tolerant matching."""

    def __init__(self, graph: GraphStore, *, k1: float = 1.5, b: float = 0.75):
        self._ids: list[str] = []
        self._labels: list[str] = []
        corpus: list[list[str]] = []
        for node in graph.nodes():
            self._ids.append(node.id)
            self._labels.append(node.label)
            corpus.append(tokenize(node_text(node)))
        # BM25Okapi crashes if every document is empty, so skip building it then.
        self._bm25 = BM25Okapi(corpus, k1=k1, b=b) if any(corpus) else None
        self._token_sets = [set(toks) for toks in corpus]

    def search(self, question: str, top_k: int = 5) -> list[tuple[str, float]]:
        """Return the best BM25 and RapidFuzz node matches, highest score first."""
        if self._bm25 is None:
            return []
        tokens = tokenize(question)
        if not tokens:
            return []

        wanted = set(tokens)
        scores = self._bm25.get_scores(tokens)
        hits = {
            node_id: max(float(score), 1e-6)
            for node_id, score, node_tokens in zip(self._ids, scores, self._token_sets)
            if wanted & node_tokens
        }
        baseline = max(1.0, max(hits.values(), default=1.0))
        terms = dict.fromkeys(re.findall(r"[A-Za-z0-9][A-Za-z0-9_-]{3,}", question))
        for term in terms:
            matches = process.extract(
                term,
                self._labels,
                scorer=fuzz.WRatio,
                processor=utils.default_process,
                limit=2,
                score_cutoff=80,
            )
            if not matches or (len(matches) > 1 and matches[0][1] - matches[1][1] < 5):
                continue
            _, score, label_index = matches[0]
            node_id = self._ids[label_index]
            hits[node_id] = max(hits.get(node_id, 0.0), baseline * score / 100)

        return sorted(hits.items(), key=lambda pair: pair[1], reverse=True)[:top_k]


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
