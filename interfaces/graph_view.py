from pyvis.network import Network

from traceline.storage.graph_store import GraphStore

DEFAULT_NODE = "#4a90d9"
DEFAULT_EDGE = "#888888"
HIGHLIGHT = "#e63946"


def render_graph_html(
    graph: GraphStore,
    *,
    highlight_nodes: frozenset[str] = frozenset(),
    highlight_edges: frozenset[str] = frozenset(),
) -> str:
    net = Network(
        height="600px",
        width="100%",
        directed=True,
        bgcolor="#ffffff",
        font_color="#222222",
        cdn_resources="in_line",
    )
    nodes = graph.nodes()
    edges = graph.edges()

    for node in nodes:
        color = HIGHLIGHT if node.id in highlight_nodes else DEFAULT_NODE
        # if node.id in highlight_nodes:
        #     net.add_node(
        #         n_id=node.id,
        #         label=node.label,
        #         title=node.type,
        #         color="#e63946",
        #     )
        #     continue
        net.add_node(n_id=node.id, label=node.label, title=node.type, color=color)

    for edge in edges:
        on_path = edge.id in highlight_edges
        # if edge.id in highlight_edges:
        #     net.add_edge(
        #         source=edge.source,
        #         to=edge.target,
        #         label=edge.relation,
        #         title=f"confidence: {edge.confidence}",
        #         color="#e63946",
        #         width=4,
        #     )
        # continue

        net.add_edge(
            source=edge.source,
            to=edge.target,
            label=edge.relation,
            title=f"confidence: {edge.confidence}",
            color=HIGHLIGHT if on_path else DEFAULT_EDGE,
            width=4 if on_path else 1,
        )

    return net.generate_html()


# if __name__ == "__main__":
#     g = load_graph("data/demo/viktor.json")
#     html = render_graph_html(g)
#     Path("graph.html").write_text(html, encoding="utf-8")
#     print(len(html) > 1000)
#     r = find_path(g, "Viktor", "Account99")
#     html = render_graph_html(
#         g,
#         highlight_nodes=frozenset(r.path_nodes),
#         highlight_edges=frozenset(r.path_edges),
#     )
#     Path("graph.html").write_text(html, encoding="utf-8")

#     r2 = find_path(g, "Viktor", "Account99", disabled=frozenset({"ShellCorp"}))
#     html2 = render_graph_html(
#         g,
#         highlight_nodes=frozenset(r2.path_nodes),
#         highlight_edges=frozenset(r2.path_edges),
#     )
#     Path("graph2.html").write_text(html2, encoding="utf-8")
