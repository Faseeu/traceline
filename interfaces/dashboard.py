"""Chainlit dashboard for graph-backed investigations.

The engine is kept in Chainlit's per-chat user session. The demo file is loaded once
when a chat starts; pasted text replaces it only when the user builds a new graph.
"""

import asyncio
import logging
from pathlib import Path
from typing import Any

import chainlit as cl

from interfaces.graph_view import render_graph_html
from traceline.agent.llm import groq_complete
from traceline.ingestion.extractor import ingest
from traceline.pipeline import TracelineEngine
from traceline.storage.loader import load_graph

logger = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEMO_GRAPH_PATH = PROJECT_ROOT / "data" / "demo" / "case_large.json"
DEMO_GRAPH_LABEL = "Demo graph (data/demo/case_large.json)"


def _demo_engine() -> TracelineEngine:
    """Load the bundled graph and wrap it in the public query facade."""
    return TracelineEngine(load_graph(DEMO_GRAPH_PATH))


def _dashboard_props(
    engine: TracelineEngine,
    *,
    graph_revision: int,
    source_label: str,
    notice: str = "",
) -> dict[str, Any]:
    graph = engine.graph
    nodes = graph.nodes()
    edges = graph.edges()
    return {
        "nodes": [
            {"id": node.id, "label": node.label, "type": node.type} for node in nodes
        ],
        "graphHtml": render_graph_html(graph),
        "graphRevision": graph_revision,
        "graphSource": source_label,
        "graphStats": {"nodes": len(nodes), "edges": len(edges)},
        "answer": "",
        "verified": None,
        "planKind": None,
        "log": [],
        "pickerResult": None,
        "neighborhoodResult": None,
        "notice": notice,
    }


def _active_engine() -> TracelineEngine | None:
    return cl.user_session.get("engine")


def _valid_disabled(engine: TracelineEngine, values: Any) -> frozenset[str]:
    known_ids = {node.id for node in engine.graph.nodes()}
    if not isinstance(values, list):
        return frozenset()
    return frozenset(value for value in values if isinstance(value, str) and value in known_ids)


def _render_query_graph(
    engine: TracelineEngine,
    result: Any,
    disabled: frozenset[str],
) -> str:
    """Highlight exactly the path found, or the returned neighbourhood."""
    last = result.last
    if last.path is not None:
        return render_graph_html(
            engine.graph,
            highlight_nodes=frozenset(last.path.path_nodes),
            highlight_edges=frozenset(last.path.path_edges),
            disabled=disabled,
        )
    if last.neighbourhood:
        return render_graph_html(
            engine.graph,
            highlight_nodes=frozenset(last.neighbourhood),
            disabled=disabled,
        )
    return render_graph_html(engine.graph, disabled=disabled)


async def _update_dashboard(**updates: Any) -> None:
    element = cl.user_session.get("dashboard")
    if element is None:
        return
    element.props.update(updates)
    await element.update()


async def _ask(
    question: str,
    *,
    disabled: frozenset[str],
    directed: bool,
) -> Any:
    engine = _active_engine()
    if engine is None:
        raise RuntimeError("Load a graph before asking a question.")
    if not question.strip():
        raise ValueError("Enter a question first.")

    result = await asyncio.to_thread(
        engine.ask,
        question.strip(),
        groq_complete,
        disabled=disabled,
        directed=directed,
    )
    graph_html = _render_query_graph(engine, result, disabled)
    cl.user_session.set("ask_graph_html", graph_html)
    cl.user_session.set(
        "query_preferences", {"disabled": sorted(disabled), "directed": directed}
    )
    updates = {
        "answer": result.answer,
        "verified": result.verified,
        "planKind": result.last.plan.kind,
        "log": result.log,
        "notice": "",
    }
    if cl.user_session.get("current_tab", "ask") == "ask":
        updates["graphHtml"] = graph_html
    await _update_dashboard(**updates)
    return result


@cl.on_chat_start
async def on_chat_start() -> None:
    try:
        engine = await asyncio.to_thread(_demo_engine)
    except Exception:
        logger.exception("Unable to load the Traceline demo graph")
        await cl.Message(
            content="I couldn't load the demo graph. Check that the repository's data/demo files are present."
        ).send()
        return

    graph_revision = 1
    cl.user_session.set("engine", engine)
    cl.user_session.set("graph_revision", graph_revision)
    cl.user_session.set("query_preferences", {"disabled": [], "directed": False})
    cl.user_session.set("current_tab", "ask")

    props = _dashboard_props(
        engine,
        graph_revision=graph_revision,
        source_label=DEMO_GRAPH_LABEL,
        notice="Questions and pasted-text ingestion use GROQ_API_KEY.",
    )
    cl.user_session.set("ask_graph_html", props["graphHtml"])
    cl.user_session.set("picker_graph_html", props["graphHtml"])
    dashboard = cl.CustomElement(
        name="TracelineDashboard",
        props=props,
        display="inline",
    )
    cl.user_session.set("dashboard", dashboard)
    await cl.Message(
        content="Your graph workspace is ready.",
        elements=[dashboard],
    ).send()


@cl.action_callback("load_demo_graph")
async def load_demo_graph(_action: Any) -> None:
    try:
        engine = await asyncio.to_thread(_demo_engine)
        graph_revision = cl.user_session.get("graph_revision", 0) + 1
        cl.user_session.set("engine", engine)
        cl.user_session.set("graph_revision", graph_revision)
        cl.user_session.set("query_preferences", {"disabled": [], "directed": False})
        props = _dashboard_props(
            engine,
            graph_revision=graph_revision,
            source_label=DEMO_GRAPH_LABEL,
            notice="Demo graph loaded.",
        )
        cl.user_session.set("ask_graph_html", props["graphHtml"])
        cl.user_session.set("picker_graph_html", props["graphHtml"])
        await _update_dashboard(**props)
    except Exception:
        logger.exception("Unable to reload the Traceline demo graph")
        await _update_dashboard(notice="Couldn't load the demo graph. Check the server logs.")


@cl.action_callback("build_graph")
async def build_graph(action: Any) -> None:
    text = (action.payload or {}).get("text", "")
    if not isinstance(text, str) or not text.strip():
        await _update_dashboard(notice="Paste some source text before building a graph.")
        return

    try:
        graph = await asyncio.to_thread(ingest, text.strip(), groq_complete)
        engine = TracelineEngine(graph)
        graph_revision = cl.user_session.get("graph_revision", 0) + 1
        cl.user_session.set("engine", engine)
        cl.user_session.set("graph_revision", graph_revision)
        cl.user_session.set("query_preferences", {"disabled": [], "directed": False})
        node_count = len(engine.graph.nodes())
        notice = (
            f"Graph built with {node_count} nodes."
            if node_count
            else "No entities were found in that text. Try adding names and relationships."
        )
        props = _dashboard_props(
            engine,
            graph_revision=graph_revision,
            source_label="Pasted text",
            notice=notice,
        )
        cl.user_session.set("ask_graph_html", props["graphHtml"])
        cl.user_session.set("picker_graph_html", props["graphHtml"])
        await _update_dashboard(**props)
    except Exception:
        logger.exception("Unable to ingest pasted text")
        await _update_dashboard(
            notice="Couldn't build the graph. Check GROQ_API_KEY and the server logs."
        )


@cl.action_callback("ask_question")
async def ask_question(action: Any) -> None:
    payload = action.payload or {}
    engine = _active_engine()
    if engine is None:
        await _update_dashboard(notice="Load a graph before asking a question.")
        return
    disabled = _valid_disabled(engine, payload.get("disabled"))
    directed = bool(payload.get("directed", False))
    try:
        await _ask(
            str(payload.get("question", "")), disabled=disabled, directed=directed
        )
    except ValueError as exc:
        await _update_dashboard(notice=str(exc))
    except Exception:
        logger.exception("Unable to answer a Traceline question")
        await _update_dashboard(
            notice="Couldn't answer the question. Check GROQ_API_KEY and the server logs."
        )


@cl.action_callback("node_picker_search")
async def node_picker_search(action: Any) -> None:
    engine = _active_engine()
    if engine is None:
        await _update_dashboard(notice="Load a graph before searching for a path.")
        return

    payload = action.payload or {}
    source = payload.get("source")
    target = payload.get("target")
    valid_ids = {node.id for node in engine.graph.nodes()}
    if source not in valid_ids or target not in valid_ids:
        await _update_dashboard(notice="Choose a valid source and target node.")
        return

    try:
        hops = max(0, min(5, int(payload.get("hops", 2))))
    except (TypeError, ValueError):
        hops = 2
    disabled = _valid_disabled(engine, payload.get("disabled"))
    directed = bool(payload.get("directed", False))
    try:
        path, neighbourhood = await asyncio.gather(
            asyncio.to_thread(
                engine.simulate_outage,
                source,
                target,
                disabled,
                directed=directed,
            ),
            asyncio.to_thread(
                engine.query,
                source,
                directed=directed,
                disabled=disabled,
                hops=hops,
                top_k=1,
            ),
        )
        reach = neighbourhood.neighbourhood or {}
        labels = {node.id: node.label for node in engine.graph.nodes()}
        neighborhood_nodes = [
            {"id": node_id, "label": labels[node_id], "hops": distance}
            for node_id, distance in sorted(
                reach.items(), key=lambda item: (item[1], labels[item[0]].casefold())
            )
        ]
        path_evidence = []
        if path.found:
            for edge_id in path.path_edges:
                edge = engine.graph.get_edge(edge_id)
                path_evidence.append(
                    {
                        "id": edge.id,
                        "relationship": f"{edge.source} —{edge.relation}→ {edge.target}",
                        "quotes": [
                            {"quote": item.quote, "chunkId": item.chunk_id}
                            for item in edge.evidence
                            if item.quote
                        ],
                    }
                )

        highlight_nodes = (
            frozenset(path.path_nodes) if path.found else frozenset(reach)
        )
        graph_html = render_graph_html(
            engine.graph,
            highlight_nodes=highlight_nodes,
            highlight_edges=frozenset(path.path_edges) if path.found else frozenset(),
            disabled=disabled,
        )
        cl.user_session.set("picker_graph_html", graph_html)
        updates = {
            "pickerResult": {
                "found": path.found,
                "nodes": path.path_nodes,
                "reason": path.reason,
                "cost": path.total_cost,
                "evidence": path_evidence,
            },
            "neighborhoodResult": {
                "anchor": neighbourhood.plan.anchors[0]
                if neighbourhood.plan.anchors
                else source,
                "hops": hops,
                "nodes": neighborhood_nodes,
            },
            "notice": "",
        }
        if cl.user_session.get("current_tab") == "picker":
            updates["graphHtml"] = graph_html
        await _update_dashboard(**updates)
    except Exception:
        logger.exception("Unable to run the node-picker search")
        await _update_dashboard(notice="Couldn't search the graph. Check the server logs.")


@cl.action_callback("switch_dashboard_tab")
async def switch_dashboard_tab(action: Any) -> None:
    tab = (action.payload or {}).get("tab")
    if tab not in {"ask", "picker"}:
        return
    cl.user_session.set("current_tab", tab)
    key = "ask_graph_html" if tab == "ask" else "picker_graph_html"
    graph_html = cl.user_session.get(key)
    if graph_html:
        await _update_dashboard(graphHtml=graph_html)


@cl.on_message
async def on_message(message: cl.Message) -> None:
    """Also accept questions in Chainlit's standard chat composer."""
    engine = _active_engine()
    if engine is None:
        await cl.Message(content="Load a graph before asking a question.").send()
        return
    preferences = cl.user_session.get("query_preferences", {})
    disabled = _valid_disabled(engine, preferences.get("disabled", []))
    directed = bool(preferences.get("directed", False))
    try:
        result = await _ask(message.content, disabled=disabled, directed=directed)
        await cl.Message(content=result.answer).send()
    except ValueError as exc:
        await cl.Message(content=str(exc)).send()
    except Exception:
        logger.exception("Unable to answer a chat-composer question")
        await cl.Message(
            content="Couldn't answer the question. Check GROQ_API_KEY and the server logs."
        ).send()
