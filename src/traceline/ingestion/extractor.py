import json
import re
from typing import Callable

from traceline.schemas import Edge, Evidence, Node
from traceline.storage.graph_store import GraphStore

SYSTEM = (
    "Extract facts from the text as a JSON array and output nothing else. "
    'Each item: {"subject": str, "subject_type": str, "relation": str, '
    '"object": str, "object_type": str, "quote": str}. '
    "relation is a short verb phrase like OWNS or PAID. "
    "quote must be copied EXACTLY from the text and must support the fact. "
    "Only include facts the text states. If there are none, output []."
    "subject and object must be named entities (people, companies, accounts, places), "
    "never amounts, dates or numbers. "
)


def split_chunks(text: str, max_chars: int = 700) -> list[str]:
    chunks = []
    for para in re.split(r"\n\s*\n", text):
        para = para.strip()
        while len(para) > max_chars:
            cut = para.rfind(". ", 0, max_chars)
            cut = cut + 1 if cut > 0 else max_chars
            chunks.append(para[:cut].strip())
            para = para[cut:].strip()
        if para:
            chunks.append(para)
    return chunks


def _norm(s: str) -> str:
    return " ".join(s.lower().split())


def extract_triples(chunk: str, llm: Callable[[str, str], str]) -> list[dict]:
    """Ask the model for triples; keep only well-formed ones whose quote is in the chunk."""
    raw = llm(SYSTEM, chunk)
    start, end = raw.find("["), raw.rfind("]")
    if start == -1 or end <= start:
        return []
    try:
        items = json.loads(raw[start:end + 1])
    except json.JSONDecodeError:
        return []
    good = []
    for item in items:
        if not isinstance(item, dict):
            continue
        fields = [item.get(k) for k in ("subject", "relation", "object", "quote")]
        if not all(isinstance(f, str) and f.strip() for f in fields):
            continue
        if _norm(item["quote"]) not in _norm(chunk):   # the safeguard
            continue
        good.append(item)
    return good


def ingest(text: str, llm: Callable[[str, str], str], confidence: float = 0.8) -> GraphStore:
    graph = GraphStore()
    keys: dict[str, str] = {}          # normalised label -> node id (entity merging)
    seen: set[tuple[str, str, str]] = set()
    n_edges = 0

    def node_for(label: str, kind, chunk_id: str) -> str:
        label = label.strip()
        key = _norm(label)
        if key not in keys:
            keys[key] = label
            kind = kind if isinstance(kind, str) and kind.strip() else "entity"
            graph.add_node(Node(id=label, label=label, type=kind, chunk_ids=[chunk_id]))
        return keys[key]

    for i, chunk in enumerate(split_chunks(text), start=1):
        chunk_id = f"c{i}"
        for t in extract_triples(chunk, llm):
            src = node_for(t["subject"], t.get("subject_type"), chunk_id)
            dst = node_for(t["object"], t.get("object_type"), chunk_id)
            rel = "_".join(t["relation"].upper().split())
            if src == dst or (src, rel, dst) in seen:
                continue
            seen.add((src, rel, dst))
            n_edges += 1
            graph.add_edge(Edge(id=f"e{n_edges}", source=src, target=dst, relation=rel,
                                confidence=confidence,
                                evidence=[Evidence(chunk_id=chunk_id, quote=t["quote"].strip())]))
    return graph
