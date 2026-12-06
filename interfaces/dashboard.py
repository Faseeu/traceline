# THIS FILE IS MOSTLY STREAMLIT GLUE SO ITS NOT MUCH OF AN ISSUE

from collections import defaultdict

import streamlit as st
import streamlit.components.v1 as components

from interfaces.graph_view import render_graph_html
from traceline.retrieval.graph_search import find_path, neighborhood
from traceline.storage.graph_store import GraphStore
from traceline.storage.loader import load_graph


@st.cache_resource
def get_graph() -> GraphStore:
    return load_graph("data/demo/case_large.json")


st.set_page_config(page_title="Traceline", layout="wide")
st.title("Traceline")

g = get_graph()
node_ids = [n.id for n in g.nodes()]


st.sidebar.header("Search")
source = st.sidebar.selectbox("From", node_ids, index=0)
target = st.sidebar.selectbox("To", node_ids, index=len(node_ids) - 1)
directed = st.sidebar.checkbox("Follow edge direction only", value=False)
disabled_list = st.sidebar.multiselect("Disable nodes", node_ids)
disabled_nodes = frozenset(disabled_list)
k = st.sidebar.slider("Neighbourhood size (hops)", 0, 5, 2)
result = find_path(g, source, target, directed=directed, disabled=disabled_nodes)

if result.found:
    st.success(" → ".join(result.path_nodes) + f"   (cost {result.total_cost:.2f})")
else:
    st.warning(f"No path found: {result.reason}")


# st.write(len(g.edges()))
html_string = render_graph_html(
    g,
    highlight_nodes=frozenset(result.path_nodes),
    highlight_edges=frozenset(result.path_edges),
    disabled=disabled_nodes,
)
components.html(html_string, height=650)
if result.found and result.path_edges:
    st.subheader("Evidence along the path")

    for edge_id in result.path_edges:
        edge = g.get_edge(edge_id)
        title = f"{edge.source}--{edge.relation}-->{edge.target} (confidence : {edge.confidence})"
        with st.expander(title, expanded=True):
            if edge.evidence:
                for ev in edge.evidence:
                    st.markdown(f"> {ev.quote}")
                    st.caption(f"source: {ev.chunk_id}")
            else:
                st.caption("No evidence recorded for this edge.")
# ---- neighbourhood ----
st.subheader(f"Nodes within {k} hops of {source}")
hops_by_node = neighborhood(g, source, k, directed=directed, disabled=disabled_nodes)

if hops_by_node:
    nodes_at_hop = defaultdict(list)
    for node_id, hops in hops_by_node.items():
        nodes_at_hop[hops].append(node_id)

    for hops in sorted(nodes_at_hop):
        st.markdown(f"**{hops}:** " + ", ".join(nodes_at_hop[hops]))
else:
    st.info("Nothing to show (the start node is disabled or unknown).")
