import re

from traceline.storage.graph_store import GraphStore

SYSTEM = (
    "Answer using ONLY the evidence lines given. Cite edge ids in square brackets, "
    "like [e1]. When you quote, copy the quote exactly inside double quotes. "
    "If the evidence does not answer the question, reply with exactly: INSUFFICIENT"
)


def collect_facts(graph: GraphStore, path_edges: list[str], max_facts: int = 30) -> list[str]:
    """One line per edge, including its evidence quotes."""
    lines = []
    for edge_id in path_edges[:max_facts]:
        e = graph.get_edge(edge_id)
        quotes = "; ".join(f'"{ev.quote}" ({ev.chunk_id})' for ev in e.evidence if ev.quote)
        lines.append(f"[{e.id}] {e.source} -{e.relation}-> {e.target} "
                     f"(confidence {e.confidence}) {quotes}")
    return lines


def neighbourhood_edge_ids(graph: GraphStore, reach: dict[str, int]) -> list[str]:
    """Edges whose both ends are inside the neighbourhood, without duplicates."""
    seen: dict[str, None] = {}
    for node_id in reach:
        for edge, neighbour in graph.edges_from(node_id, directed=False):
            if neighbour in reach:
                seen[edge.id] = None
    return list(seen)


def check_answer(answer: str, facts: list[str]) -> list[str]:
    """Return problems: cited ids or quoted strings that are not in the evidence."""
    evidence = "\n".join(facts)
    problems = []
    for cited in re.findall(r"\[(e\w+)\]", answer):
        if f"[{cited}]" not in evidence:
            problems.append(f"unknown edge id {cited}")
    for quote in re.findall(r'["“”]([^"“”]+)["“”]', answer):
        if quote.lower() not in evidence.lower():
            problems.append(f"quote not in evidence: {quote!r}")
    return problems
