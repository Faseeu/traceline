from traceline.retrieval.anchoring import NodeIndex
from traceline.retrieval.router import route
from traceline.schemas import Node
from traceline.storage.graph_store import GraphStore


def node_index() -> NodeIndex:
    graph = GraphStore()
    graph.add_node(Node(id="viktor", label="Viktor", type="person"))
    graph.add_node(Node(id="account99", label="Account99", type="account"))
    graph.add_node(Node(id="shellcorp", label="ShellCorp", type="company"))
    return NodeIndex(graph)


def test_fuzzy_match_resolves_a_misspelled_node():
    hits = node_index().search("Vikotr")

    assert hits[0][0] == "viktor"
    assert hits[0][1] >= 0.8


def test_fuzzy_matches_can_anchor_a_two_node_question():
    plan = route(node_index().search("Vikotr Accoun98"))

    assert plan.kind == "path"
    assert set(plan.anchors) == {"viktor", "account99"}


def test_unrelated_text_does_not_create_a_fuzzy_anchor():
    assert node_index().search("bananasphinx") == []


def test_ambiguous_typo_does_not_choose_between_similar_labels():
    graph = GraphStore()
    graph.add_node(Node(id="viktor", label="Viktor", type="person"))
    graph.add_node(Node(id="vikter", label="Vikter", type="person"))

    assert NodeIndex(graph).search("Vikotr") == []
