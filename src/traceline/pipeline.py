from dataclasses import dataclass

from traceline.retrieval.anchoring import NodeIndex
from traceline.retrieval.graph_search import find_path, neighborhood
from traceline.retrieval.router import Route, route
from traceline.schemas import SearchResult
from traceline.storage.graph_store import GraphStore


@dataclass(frozen=True)
class QueryResult:
    question: str
    plan: Route
    path: SearchResult | None = None
    neighbourhood: dict[str, int] | None = None


class TracelineEngine:
    """The one entry point interfaces use."""

    def __init__(self, graph: GraphStore):
        self._graph = graph
        self._index = NodeIndex(graph)   # built once, reused by every query

    @property
    def graph(self) -> GraphStore:
        # Temporary: the dashboard still needs the graph to draw it and show evidence.
        return self._graph

    def query(self, question: str, *, directed: bool = False,
              disabled: frozenset[str] = frozenset(), hops: int = 2,
              top_k: int = 5) -> QueryResult:
        plan = route(self._index.search(question, top_k=top_k))
        if plan.kind == "path":
            result = find_path(self._graph, plan.anchors[0], plan.anchors[1],
                               directed=directed, disabled=disabled)
            return QueryResult(question, plan, path=result)
        if plan.kind == "neighborhood":
            reach = neighborhood(self._graph, plan.anchors[0], hops,
                                 directed=directed, disabled=disabled)
            return QueryResult(question, plan, neighbourhood=reach)
        return QueryResult(question, plan)

    def simulate_outage(self, source: str, target: str, disabled: frozenset[str],
                        *, directed: bool = False) -> SearchResult:
        return find_path(self._graph, source, target,
                         directed=directed, disabled=disabled)
