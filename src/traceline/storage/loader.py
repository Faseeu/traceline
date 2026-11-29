import json
from pathlib import Path

from traceline.schemas import Edge, Node
from traceline.storage.graph_store import GraphStore


def load_graph(path: str | Path) -> GraphStore:
    str_data = Path(path).read_text(encoding="utf-8")
    json_data = json.loads(str_data)

    graph = GraphStore()
    for node in json_data["nodes"]:
        n = Node.model_validate(node)
        graph.add_node(n)

    for edge in json_data["edges"]:
        e = Edge.model_validate(edge)
        graph.add_edge(e)

    return graph


if __name__ == "__main__":
    g = load_graph("data/demo/viktor.json")
    print(g.has_node("Viktor"), g.has_node("Nobody"))
    print(g.get_edge("e1").evidence)
    print([n.id for n in g.nodes()])
    print([e.id for e in g.edges()])
    print(len(g.nodes()), len(g.edges()))
