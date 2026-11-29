from pathlib import Path

from pyvis.network import Network

from traceline.retrieval.graph_search import find_path
from traceline.storage.graph_store import GraphStore
from traceline.storage.loader import load_graph


def render_graph_html(
    graph: GraphStore,
    *,
    highlight_nodes: frozenset[str] = frozenset(),
    highlight_edges: frozenset[str] = frozenset(),
) -> str:
    net = Network(height="600px", width="100%", directed=True, cdn_resources="in_line")
    nodes = graph.nodes()
    edges = graph.edges()

    for node in nodes:
        if node.id in highlight_nodes:
            net.add_node(
                n_id=node.id,
                label=node.label,
                title=node.type,
                color="#e63946",
            )
            continue
        net.add_node(n_id=node.id, label=node.label, title=node.type)

    for edge in edges:
        if edge.id in highlight_edges:
            net.add_edge(
                source=edge.source,
                to=edge.target,
                label=edge.relation,
                title=f"confidence: {edge.confidence}",
                color="#e63946",
                width=4,
            )
        continue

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
    r = find_path(g, "Viktor", "Account99")
    html = render_graph_html(
        g,
        highlight_nodes=frozenset(r.path_nodes),
        highlight_edges=frozenset(r.path_edges),
    )
    Path("graph.html").write_text(html, encoding="utf-8")

    r2 = find_path(g, "Viktor", "Account99", disabled=frozenset({"ShellCorp"}))
    html2 = render_graph_html(
        g,
        highlight_nodes=frozenset(r2.path_nodes),
        highlight_edges=frozenset(r2.path_edges),
    )
    Path("graph2.html").write_text(html2, encoding="utf-8")
