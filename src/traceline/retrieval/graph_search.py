import heapq as hq
from collections import deque
from collections.abc import Callable
from itertools import count

from traceline.schemas import Edge, SearchResult
from traceline.storage.graph_store import GraphStore


def default_cost(edge: Edge) -> float:  # 1 / confidence
    return 1 / edge.confidence

# WHAT MAGIC IS THIS
# I FORGOT AFTER A FEW DAYS😕
def find_path(
    graph: GraphStore,
    source: str,
    target: str,
    *,
    directed: bool = False,
    disabled: frozenset[str] = frozenset(),
    cost_fn: Callable[[Edge], float] = default_cost,
) -> SearchResult:

    # CHECKS

    if not graph.has_node(source) or not graph.has_node(target):
        return SearchResult(found=False, reason="unknown_node")

    if source in disabled:
        return SearchResult(found=False, reason="source_disabled")

    if target in disabled:
        return SearchResult(found=False, reason="target_disabled")

    # DATA HOLDERS
    heap = []
    best = {}
    came_from = {}
    nodes_expanded = 0
    counter = count()

    best[source] = 0
    heap_item = (best[source], next(counter), source)
    hq.heappush(heap, heap_item)

    # Actual search of the nodes
    while heap:
        cost, _, node = hq.heappop(heap)
        if (
            cost > best[node]
        ):  # If cost is greater then wat was stored then it is skipped
            continue
        nodes_expanded += 1

        if node == target:  # If we found the target
            path_nodes = []
            path_edges = []
            path_nodes.append(target)

            while node != source:
                current_node, cur_edge = came_from[node]
                path_edges.append(cur_edge)
                path_nodes.append(current_node)
                node = current_node

            # We reverse the orders cuz we entered the nodes and edges in reverse before
            return SearchResult(
                found=True,
                path_edges=path_edges[::-1],
                path_nodes=path_nodes[::-1],
                total_cost=cost,
                nodes_expanded=nodes_expanded,
            )

        # This literally returns list[(edge, neighbour)]
        items = graph.edges_from(node, directed=directed)

        for n in items:
            edge, neighbour = n
            if neighbour in disabled:
                # If we find that a node in our nodes close
                # to current one is disabled and we cant pass through it
                # so we skip it
                continue
            new_cost = cost + cost_fn(edge)

            # Default unvisited nodes to inf so the first path is always accepted.
            # Update best cost, path history, and heap only if a cheaper route is found.
            if new_cost < best.get(neighbour, float("inf")):
                # If the previous condition is true we assign a value
                best[neighbour] = new_cost
                # We store it so we can know which nodes are connected
                # to our current one
                came_from[neighbour] = (node, edge.id)

                item = (new_cost, next(counter), neighbour)
                hq.heappush(heap, item)

    return SearchResult(found=False, reason="no_route", nodes_expanded=nodes_expanded)


def neighborhood(
    graph: GraphStore,
    source: str,
    k: int,
    *,
    directed: bool = False,
    disabled: frozenset[str] = frozenset(),
) -> dict[str, int]:  # node_id -> hops from source
    # CHECKS
    hops = {}
    if k < 0:
        return {}
    if not graph.has_node(source):
        return {}
    if source in disabled:
        return {}
    # Source is added because we start from here
    hops[source] = 0
    queue = deque([source])
    while queue:
        node = queue.popleft()
        if hops[node] == k:
            continue

        items = graph.edges_from(node, directed=directed)

        for n in items:
            _, neighbour = n # _ means the edge here. Its useless here
            if neighbour in disabled:
                continue
            if neighbour in hops:
                continue

            # We added the current nodes hops plus one because
            # that is the amount of hops that was needed to get
            # to this node aand we added it to the back of the queue
            # as we do in dry runs of BFS
            hops[neighbour] = hops[node] + 1
            queue.append(neighbour)

    return hops


if __name__ == "__main__":
    from traceline.schemas import Node

    g = GraphStore()
    for n in ["Viktor", "ShellCorp", "BurnerPhone", "Account99"]:
        g.add_node(Node(id=n, label=n, type="thing"))
    g.add_edge(
        Edge(
            id="e1",
            source="Viktor",
            target="ShellCorp",
            relation="OWNS",
            confidence=0.9,
        )
    )
    g.add_edge(
        Edge(
            id="e2",
            source="ShellCorp",
            target="Account99",
            relation="PAID",
            confidence=0.8,
        )
    )
    g.add_edge(
        Edge(
            id="e3",
            source="Viktor",
            target="BurnerPhone",
            relation="USES",
            confidence=0.7,
        )
    )
    g.add_edge(
        Edge(
            id="e4",
            source="BurnerPhone",
            target="Account99",
            relation="CALLED",
            confidence=0.7,
        )
    )

    print(find_path(g, "Viktor", "Account99"))
    print(find_path(g, "Viktor", "Account99", disabled=frozenset({"ShellCorp"})))
    print(
        find_path(
            g, "Viktor", "Account99", disabled=frozenset({"ShellCorp", "BurnerPhone"})
        )
    )
    print(find_path(g, "Viktor", "Viktor"))
    # print(neighborhood(g, "Viktor", 0))
    # print(neighborhood(g, "Viktor", 1))
    # print(neighborhood(g, "Viktor", 2))
    # print(neighborhood(g, "Viktor", 2, disabled=frozenset({"ShellCorp"})))
    # print(neighborhood(g, "Account99", 2, directed=True))

    # print(neighborhood(g, "Account99", 1))

    print(find_path(g, "Account99", "Viktor"))
    print(find_path(g, "Account99", "Viktor", directed=True))
