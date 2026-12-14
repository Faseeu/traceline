from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Route:
    kind: Literal["path", "neighborhood", "unknown"]
    anchors: list[str]


def route(hits: list[tuple[str, float]], ratio: float = 0.5) -> Route:
    if not hits:
        return Route("unknown", [])
    cutoff = ratio * hits[0][1]
    strong = [node_id for node_id, score in hits if score >= cutoff]
    if len(strong) >= 2:
        return Route("path", strong[:2])
    return Route("neighborhood", strong[:1])
