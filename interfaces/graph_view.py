from pathlib import Path

from pyvis.network import Network

from traceline.storage.graph_store import GraphStore
from traceline.storage.loader import load_graph


def render_graph_html(graph: GraphStore) -> str:
    net = Network(height="600px", width="100%", directed=True, cdn_resources="in_line")
    nodes = graph.nodes()
    edges = graph.edges()

    for node in nodes:
        net.add_node(n_id=node.id, label=node.label, title=node.type)

    for edge in edges:
        net.add_edge(
            source=edge.source,
            to=edge.target,
            label=edge.relation,
            title=f"confidence: {edge.confidence}",
        )

    return net.generate_html()


if __name__ == "__main__":
    g = load_graph("data/demo/viktor.json")
    html = render_graph_html(g)
    Path("graph.html").write_text(html, encoding="utf-8")
    print(len(html) > 1000)
