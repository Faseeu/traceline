from collections.abc import Callable
from dataclasses import dataclass

from traceline.agent.answer import (
    SYSTEM,
    check_answer,
    collect_facts,
    neighbourhood_edge_ids,
)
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


@dataclass(frozen=True)
class AskResult:
    answer: str
    verified: bool
    log: list[str]
    last: QueryResult


class TracelineEngine:
    """The one entry point interfaces use."""

    def __init__(self, graph: GraphStore):
        self._graph = graph
        self._index = NodeIndex(graph)  # built once, reused by every query

    @property
    def graph(self) -> GraphStore:
        # Temporary: the dashboard still needs the graph to draw it and show evidence.
        return self._graph

    def query(
        self,
        question: str,
        *,
        directed: bool = False,
        disabled: frozenset[str] = frozenset(),
        hops: int = 2,
        top_k: int = 5,
    ) -> QueryResult:
        plan = route(self._index.search(question, top_k=top_k))
        if plan.kind == "path":
            result = find_path(
                self._graph,
                plan.anchors[0],
                plan.anchors[1],
                directed=directed,
                disabled=disabled,
            )
            return QueryResult(question, plan, path=result)
        if plan.kind == "neighborhood":
            reach = neighborhood(
                self._graph, plan.anchors[0], hops, directed=directed, disabled=disabled
            )
            return QueryResult(question, plan, neighbourhood=reach)
        return QueryResult(question, plan)

    def simulate_outage(
        self,
        source: str,
        target: str,
        disabled: frozenset[str],
        *,
        directed: bool = False,
    ) -> SearchResult:
        return find_path(
            self._graph, source, target, directed=directed, disabled=disabled
        )

    def ask(
        self,
        question: str,
        llm: Callable[[str, str], str],
        *,
        directed: bool = False,
        disabled: frozenset[str] = frozenset(),
        max_rounds: int = 3,
    ) -> AskResult:
        log, hops, answer, last = [], 2, "", None
        for round_no in range(1, max_rounds + 1):
            last = self.query(question, directed=directed, disabled=disabled, hops=hops)
            if last.path is not None and last.path.found:
                edge_ids = last.path.path_edges
            elif last.neighbourhood:
                edge_ids = neighbourhood_edge_ids(self._graph, last.neighbourhood)
            else:
                log.append(
                    f"round {round_no}: plan={last.plan.kind}, no evidence found"
                )
                return AskResult("I can't tell from the graph.", False, log, last)
            facts = collect_facts(self._graph, edge_ids)
            answer = llm(
                SYSTEM, f"Question: {question}\n\nEvidence:\n" + "\n".join(facts)
            )
            problems = check_answer(answer, facts)
            insufficient = "INSUFFICIENT" in answer
            log.append(
                f"round {round_no}: plan={last.plan.kind}, hops={hops}, "
                f"{len(facts)} facts, insufficient={insufficient}, problems={problems}"
            )
            if not insufficient and not problems:
                return AskResult(answer, True, log, last)
            hops += 1  # widen and try again
        return AskResult(answer, False, log, last)
