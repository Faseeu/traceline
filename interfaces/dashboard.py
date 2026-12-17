"""Python-only NiceGUI dashboard for Traceline."""

from __future__ import annotations

import asyncio
import html as html_lib
import logging
import os
from collections import Counter
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from nicegui import ui

from interfaces.graph_view import render_graph_html
from traceline.agent.llm import groq_complete
from traceline.ingestion.extractor import ingest
from traceline.pipeline import AskResult, QueryResult, TracelineEngine
from traceline.schemas import SearchResult
from traceline.storage.loader import load_graph

logger = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[1]
# `.env` at the repository root is optional; real environment variables win.
load_dotenv(PROJECT_ROOT / ".env", override=False)
DEMO_GRAPH_PATH = PROJECT_ROOT / "data" / "demo" / "case_large.json"
DEMO_GRAPH_LABEL = "Demo graph (data/demo/case_large.json)"

DEMO_MISSIONS = [
    {
        "title": "Trace the account",
        "label": "OWNERSHIP + PAYMENTS",
        "description": "Follow the recorded ownership and payment links from a person to Account99.",
        "source": "Viktor",
        "target": "Account99",
        "disable": [],
    },
    {
        "title": "Isolate Wire Transfer 0412",
        "label": "WHAT-IF · TRANSACTION",
        "description": "Disable the shared Zurich Branch to surface the direct transfer link.",
        "source": "Account12",
        "target": "Account99",
        "disable": ["Zurich Branch"],
    },
    {
        "title": "Follow the registry link",
        "label": "COMPANY NETWORK",
        "description": "Trace from ShellCorp through the Cyprus registry to Account07.",
        "source": "ShellCorp",
        "target": "Account07",
        "disable": [],
    },
    {
        "title": "Check shared travel",
        "label": "TRAVEL RECORD",
        "description": "Inspect the flight record that connects Viktor and Oskar Weiss.",
        "source": "Viktor",
        "target": "Oskar Weiss",
        "disable": [],
    },
    {
        "title": "Follow the shipment",
        "label": "SUPPLY CHAIN",
        "description": "Trace from Gregor Anand through Shipment 2290 to Northgate Logistics.",
        "source": "Gregor Anand",
        "target": "Northgate Logistics",
        "disable": [],
    },
]

TABS = [
    ("overview", "Overview", "dashboard"),
    ("ask", "Ask", "manage_search"),
    ("path", "Path explorer", "route"),
]


def _demo_engine() -> TracelineEngine:
    """Load the bundled demo graph and create its query facade."""
    return TracelineEngine(load_graph(DEMO_GRAPH_PATH))


def _graph_metrics(engine: TracelineEngine) -> dict[str, Any]:
    nodes = engine.graph.nodes()
    edges = engine.graph.edges()
    type_counts = Counter(node.type for node in nodes)
    return {
        "nodes": nodes,
        "node_count": len(nodes),
        "edge_count": len(edges),
        "type_counts": sorted(type_counts.items()),
    }


def _render_query_graph(
    engine: TracelineEngine,
    result: AskResult,
    disabled: frozenset[str],
) -> str:
    """Render an Ask result with its path or neighborhood highlighted."""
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


def _render_picker_graph(
    engine: TracelineEngine,
    path: SearchResult,
    reach: dict[str, int],
    disabled: frozenset[str],
) -> str:
    highlight_nodes = frozenset(path.path_nodes) if path.found else frozenset(reach)
    return render_graph_html(
        engine.graph,
        highlight_nodes=highlight_nodes,
        highlight_edges=frozenset(path.path_edges) if path.found else frozenset(),
        disabled=disabled,
    )


def _path_evidence(engine: TracelineEngine, path: SearchResult) -> list[dict[str, Any]]:
    items = []
    if not path.found:
        return items
    for edge_id in path.path_edges:
        edge = engine.graph.get_edge(edge_id)
        items.append(
            {
                "id": edge.id,
                "relationship": f"{edge.source} —{edge.relation}→ {edge.target}",
                "quotes": [item for item in edge.evidence if item.quote],
            }
        )
    return items


def _graph_iframe(graph_html: str) -> str:
    if not graph_html:
        return (
            '<div class="flex h-[480px] items-center justify-center rounded-xl '
            'bg-slate-50 text-sm text-slate-400">Load or build a graph to explore relationships.</div>'
        )
    escaped_document = html_lib.escape(graph_html, quote=True)
    return (
        '<iframe title="Interactive Traceline relationship graph" '
        'sandbox="allow-scripts" loading="lazy" '
        'class="h-[480px] w-full rounded-xl border border-slate-200 bg-white sm:h-[560px]" '
        f'srcdoc="{escaped_document}"></iframe>'
    )


def _neighborhood_nodes(
    engine: TracelineEngine, result: QueryResult
) -> list[tuple[int, str, str]]:
    reach = result.neighbourhood or {}
    labels = {node.id: node.label for node in engine.graph.nodes()}
    return sorted(
        (
            (distance, labels[node_id], node_id)
            for node_id, distance in reach.items()
            if node_id in labels
        ),
        key=lambda item: (item[0], item[1].casefold()),
    )


@ui.page("/")
def dashboard_page() -> None:
    """Build one NiceGUI workspace per browser session."""
    ui.page_title("Traceline · Evidence workspace")
    ui.colors(
        primary="#0f172a",
        secondary="#0e7490",
        accent="#0891b2",
        positive="#059669",
        negative="#be123c",
        warning="#b45309",
        info="#0e7490",
    )
    ui.add_css(
        """
        body { background: #f8fafc; }
        .q-card { box-shadow: none; }
        .traceline-card { border: 1px solid #e2e8f0; border-radius: 16px; }
        .traceline-subtle { color: #64748b; }
        """,
        shared=True,
    )

    try:
        engine = _demo_engine()
    except Exception:
        logger.exception("Unable to load the Traceline demo graph")
        with ui.column().classes("mx-auto max-w-2xl p-8"):
            ui.icon("error_outline").classes("text-4xl text-rose-700")
            ui.label("The demo graph could not be loaded.").classes("text-xl font-semibold")
            ui.label("Check that data/demo/case_large.json is present, then reload the page.")
        return

    metrics = _graph_metrics(engine)
    node_ids = [node.id for node in metrics["nodes"]]
    state: dict[str, Any] = {
        "engine": engine,
        "graph_source": DEMO_GRAPH_LABEL,
        "source_mode": "demo",
        "source_text": "",
        "graph_html": render_graph_html(engine.graph),
        "metrics": metrics,
        "tab": "overview",
        "disabled": set(),
        "directed": False,
        "question": "",
        "ask_result": None,
        "path_result": None,
        "neighborhood_result": None,
        "picker_source": node_ids[0] if node_ids else "",
        "picker_target": node_ids[-1] if node_ids else "",
        "hops": 2,
        "notice": "",
        "busy": False,
    }

    def refresh_workspace() -> None:
        workspace.refresh()

    def replace_graph(new_engine: TracelineEngine, source_label: str, notice: str) -> None:
        new_metrics = _graph_metrics(new_engine)
        ids = [node.id for node in new_metrics["nodes"]]
        state.update(
            {
                "engine": new_engine,
                "graph_source": source_label,
                "metrics": new_metrics,
                "graph_html": render_graph_html(new_engine.graph),
                "disabled": set(),
                "directed": False,
                "ask_result": None,
                "path_result": None,
                "neighborhood_result": None,
                "picker_source": ids[0] if ids else "",
                "picker_target": ids[-1] if ids else "",
                "hops": 2,
                "notice": notice,
            }
        )

    def set_tab(tab: str) -> None:
        state["tab"] = tab
        state["notice"] = ""
        refresh_workspace()

    def update_disabled(node_id: str, enabled: bool, count_label: Any) -> None:
        if enabled:
            state["disabled"].add(node_id)
        else:
            state["disabled"].discard(node_id)
        count_label.set_text(f"{len(state['disabled'])} disabled")

    async def select_source(event: Any) -> None:
        mode = event.value
        state["source_mode"] = mode
        state["notice"] = ""
        if mode == "demo":
            await load_demo_graph()
        else:
            refresh_workspace()

    async def load_demo_graph() -> None:
        state["busy"] = True
        state["notice"] = "Loading the demo graph…"
        refresh_workspace()
        try:
            new_engine = await asyncio.to_thread(_demo_engine)
            state["source_mode"] = "demo"
            replace_graph(new_engine, DEMO_GRAPH_LABEL, "Demo graph loaded.")
        except Exception:
            logger.exception("Unable to reload the Traceline demo graph")
            state["notice"] = "Couldn't load the demo graph. Check the server logs."
        finally:
            state["busy"] = False
            refresh_workspace()

    async def build_graph() -> None:
        text = state["source_text"].strip()
        if not text:
            state["notice"] = "Paste source text before building a graph."
            refresh_workspace()
            return
        if not os.environ.get("GROQ_API_KEY"):
            state["notice"] = "Set GROQ_API_KEY in .env or the server environment to build a graph from text."
            refresh_workspace()
            return

        state["busy"] = True
        state["notice"] = "Extracting graph records with Groq…"
        refresh_workspace()
        try:
            graph = await asyncio.to_thread(ingest, text, groq_complete)
            new_engine = TracelineEngine(graph)
            node_count = len(new_engine.graph.nodes())
            notice = (
                f"Graph built with {node_count} nodes."
                if node_count
                else "No entities were found. Try source text with named entities and relationships."
            )
            state["source_mode"] = "paste"
            replace_graph(new_engine, "Pasted text", notice)
        except Exception as exc:
            logger.exception("Unable to ingest pasted text")
            state["notice"] = f"Graph build failed: {type(exc).__name__}: {str(exc)[:300]}"
        finally:
            state["busy"] = False
            refresh_workspace()

    async def ask_question() -> None:
        question = state["question"].strip()
        if not question:
            state["notice"] = "Enter a question first."
            refresh_workspace()
            return
        if not os.environ.get("GROQ_API_KEY"):
            state["notice"] = "Set GROQ_API_KEY in .env or the server environment to use Ask."
            refresh_workspace()
            return

        state["busy"] = True
        state["notice"] = "Tracing the graph and checking evidence…"
        refresh_workspace()
        try:
            result = await asyncio.to_thread(
                state["engine"].ask,
                question,
                groq_complete,
                disabled=frozenset(state["disabled"]),
                directed=state["directed"],
            )
            state["ask_result"] = result
            state["graph_html"] = _render_query_graph(
                state["engine"], result, frozenset(state["disabled"])
            )
            state["notice"] = ""
        except Exception as exc:
            logger.exception("Unable to answer a Traceline question")
            state["notice"] = f"Ask failed: {type(exc).__name__}: {str(exc)[:300]}"
        finally:
            state["busy"] = False
            refresh_workspace()

    async def test_groq_key() -> None:
        state["busy"] = True
        state["notice"] = "Testing the Groq key…"
        refresh_workspace()
        try:
            reply = await asyncio.to_thread(groq_complete, "Reply with exactly: OK", "ping")
            state["notice"] = f"Groq key works — model replied {reply.strip()[:60]!r}."
        except Exception as exc:
            logger.exception("Groq key test failed")
            state["notice"] = f"Groq key failed: {type(exc).__name__}: {str(exc)[:300]}"
        finally:
            state["busy"] = False
            refresh_workspace()

    async def run_path_search(
        source: str | None = None,
        target: str | None = None,
        hops: int | None = None,
    ) -> None:
        source_id = source if source is not None else state["picker_source"]
        target_id = target if target is not None else state["picker_target"]
        hop_count = state["hops"] if hops is None else hops
        valid_ids = {node.id for node in state["metrics"]["nodes"]}
        if source_id not in valid_ids or target_id not in valid_ids:
            state["notice"] = "Choose a valid source and target node."
            refresh_workspace()
            return

        state["picker_source"] = source_id
        state["picker_target"] = target_id
        state["hops"] = max(0, min(5, int(hop_count)))
        disabled = frozenset(state["disabled"])
        state["busy"] = True
        state["notice"] = "Searching paths and nearby nodes…"
        refresh_workspace()
        try:
            path, neighborhood = await asyncio.gather(
                asyncio.to_thread(
                    state["engine"].simulate_outage,
                    source_id,
                    target_id,
                    disabled,
                    directed=state["directed"],
                ),
                asyncio.to_thread(
                    state["engine"].query,
                    source_id,
                    directed=state["directed"],
                    disabled=disabled,
                    hops=state["hops"],
                    top_k=1,
                ),
            )
            reach = neighborhood.neighbourhood or {}
            state["path_result"] = path
            state["neighborhood_result"] = neighborhood
            state["graph_html"] = _render_picker_graph(
                state["engine"], path, reach, disabled
            )
            state["notice"] = ""
        except Exception:
            logger.exception("Unable to run the path explorer")
            state["notice"] = "Couldn't search the graph. Check the server logs."
        finally:
            state["busy"] = False
            refresh_workspace()

    async def run_mission(mission: dict[str, Any]) -> None:
        known_ids = {node.id for node in state["metrics"]["nodes"]}
        if (
            mission["source"] not in known_ids
            or mission["target"] not in known_ids
            or any(node_id not in known_ids for node_id in mission["disable"])
        ):
            state["notice"] = "Load the demo graph to run this guided trace."
            refresh_workspace()
            return
        state["tab"] = "path"
        state["disabled"] = set(mission["disable"])
        state["directed"] = False
        await run_path_search(mission["source"], mission["target"], hops=2)

    @ui.refreshable
    def workspace() -> None:
        metrics = state["metrics"]
        nodes = metrics["nodes"]
        with ui.column().classes("mx-auto w-full max-w-[1440px] gap-0 px-4 py-5 sm:px-6"):
            with ui.row().classes("w-full items-center justify-between gap-4 border-b border-slate-200 pb-4"):
                with ui.row().classes("min-w-0 items-center gap-3"):
                    with ui.element("div").classes(
                        "grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-slate-900"
                    ):
                        ui.icon("hub").classes("text-xl text-white")
                    with ui.column().classes("min-w-0 gap-0"):
                        with ui.row().classes("flex-wrap items-center gap-2"):
                            ui.label("Traceline").classes("text-base font-semibold tracking-tight text-slate-950")
                            ui.label("Evidence workspace").classes(
                                "rounded-full border border-slate-200 bg-white px-2 py-0.5 text-[10px] font-medium text-slate-500"
                            )
                        ui.label("Follow relationships. Review the evidence behind every link.").classes(
                            "text-xs text-slate-500"
                        )
                with ui.row().classes("items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-2"):
                    ui.icon("circle").classes("text-[9px] text-emerald-600")
                    ui.label(f"{metrics['node_count']} nodes · {metrics['edge_count']} edges").classes(
                        "text-xs font-medium text-slate-600"
                    )

            if state["notice"]:
                with ui.card().classes(
                    "mt-4 w-full border border-cyan-100 bg-cyan-50 px-4 py-2 shadow-none"
                ):
                    with ui.row().classes("items-center gap-2"):
                        if state["busy"]:
                            ui.spinner(size="sm", color="secondary")
                        ui.label(state["notice"]).classes("text-xs leading-5 text-cyan-950")

            with ui.row().classes("w-full flex-wrap items-start gap-4 pt-4"):
                with ui.column().classes("w-full shrink-0 gap-3 lg:w-80"):
                    with ui.card().classes("traceline-card w-full bg-white p-4"):
                        with ui.row().classes("mb-3 items-center gap-2"):
                            ui.icon("database").classes("text-lg text-cyan-800")
                            ui.label("Data source").classes("text-sm font-semibold text-slate-900")
                        ui.select(
                            {
                                "demo": "Demo graph (case_large.json)",
                                "paste": "Paste source text",
                            },
                            value=state["source_mode"],
                            label="Choose a graph",
                            on_change=select_source,
                        ).classes("w-full")
                        ui.label(f"Loaded: {state['graph_source']}").classes(
                            "mt-2 break-words text-xs leading-5 text-slate-500"
                        )
                        if state["source_mode"] == "paste":
                            ui.textarea(
                                "Source text",
                                value=state["source_text"],
                                placeholder="Paste notes, reports, or other text containing named entities and relationships…",
                                on_change=lambda event: state.update(source_text=event.value or ""),
                            ).props("autogrow outlined").classes("mt-3 w-full")
                            build_button = ui.button(
                                "Build graph",
                                icon="upload_file",
                                on_click=build_graph,
                                color="secondary",
                            ).props("no-caps unelevated").classes("mt-2 w-full rounded-lg")
                            if state["busy"]:
                                build_button.disable()

                    with ui.card().classes("traceline-card w-full bg-white p-4"):
                        with ui.row().classes("items-center justify-between gap-2"):
                            with ui.column().classes("gap-0"):
                                ui.label("Graph controls").classes("text-sm font-semibold text-slate-900")
                                ui.label("These settings affect searches, not the source graph.").classes(
                                    "mt-0.5 text-[11px] leading-4 text-slate-500"
                                )
                            disabled_count = ui.label(f"{len(state['disabled'])} disabled").classes(
                                "rounded-full bg-slate-100 px-2 py-1 text-[11px] font-medium text-slate-600"
                            )
                        with ui.expansion("Nodes to disable", icon="block").classes("mt-3 w-full"):
                            if nodes:
                                with ui.scroll_area().classes("h-64 w-full"):
                                    with ui.column().classes("w-full gap-0.5"):
                                        for node in nodes:
                                            checkbox = ui.checkbox(
                                                f"{node.label} · {node.type}",
                                                value=node.id in state["disabled"],
                                                on_change=lambda event, node_id=node.id: update_disabled(
                                                    node_id, bool(event.value), disabled_count
                                                ),
                                            ).classes("w-full text-xs")
                                            if state["busy"]:
                                                checkbox.disable()
                            else:
                                ui.label("No nodes are loaded.").classes("py-2 text-xs text-slate-400")
                        ui.checkbox(
                            "Follow edge direction only",
                            value=state["directed"],
                            on_change=lambda event: state.update(directed=bool(event.value)),
                        ).classes("mt-3 text-sm text-slate-700")

                    with ui.card().classes("traceline-card w-full bg-white p-4"):
                        with ui.row().classes("mb-2 items-center gap-2"):
                            ui.icon("shield").classes("text-lg text-cyan-800")
                            ui.label("Evidence first").classes("text-sm font-semibold text-slate-900")
                        ui.label(
                            "A verified answer passed citation and quote checks; it is not proof that a source is true or that wrongdoing occurred."
                        ).classes("text-xs leading-5 text-slate-600")

                with ui.column().classes("min-w-0 flex-1 gap-4"):
                    with ui.row().classes("w-full flex-wrap items-center gap-1 rounded-xl border border-slate-200 bg-white p-1"):
                        for tab_id, label, icon in TABS:
                            button = ui.button(
                                label,
                                icon=icon,
                                on_click=lambda value=tab_id: set_tab(value),
                                color="primary" if state["tab"] == tab_id else None,
                            ).props("no-caps")
                            if state["tab"] == tab_id:
                                button.props("unelevated").classes("rounded-lg")
                            else:
                                button.props("flat").classes("rounded-lg text-slate-600")
                            if state["busy"]:
                                button.disable()

                    if state["tab"] == "overview":
                        with ui.card().classes("traceline-card w-full bg-white p-5 sm:p-6"):
                            with ui.row().classes("flex-wrap items-center gap-2"):
                                case_label = (
                                    "Training case · TR-0412"
                                    if state["graph_source"] == DEMO_GRAPH_LABEL
                                    else "Loaded graph"
                                )
                                ui.label(case_label).classes(
                                    "rounded-full border border-cyan-100 bg-cyan-50 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wide text-cyan-900"
                                )
                                if state["graph_source"] == DEMO_GRAPH_LABEL:
                                    ui.label("Synthetic data").classes(
                                        "rounded-full border border-amber-200 bg-amber-50 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wide text-amber-800"
                                    )
                            title = (
                                "Crosscurrent network exercise"
                                if state["graph_source"] == DEMO_GRAPH_LABEL
                                else "Explore the loaded network"
                            )
                            ui.label(title).classes(
                                "mt-4 text-2xl font-semibold tracking-tight text-slate-950 sm:text-3xl"
                            )
                            copy = (
                                "Explore how payment records, company registrations, shared devices, travel, and shipment documents connect. Each edge is a source-backed lead to inspect—not proof of wrongdoing."
                                if state["graph_source"] == DEMO_GRAPH_LABEL
                                else "Inspect relationships in the loaded graph, follow paths between entities, and review the evidence attached to each link."
                            )
                            ui.label(copy).classes("mt-2 max-w-3xl text-sm leading-6 text-slate-600")
                            with ui.element("div").classes("mt-5 grid w-full grid-cols-2 gap-2 sm:grid-cols-4"):
                                stats = [
                                    (metrics["node_count"], "graph objects"),
                                    (metrics["edge_count"], "recorded links"),
                                    (len(metrics["type_counts"]), "object types"),
                                    (
                                        len(DEMO_MISSIONS)
                                        if state["graph_source"] == DEMO_GRAPH_LABEL
                                        else "Ready",
                                        "guided traces"
                                        if state["graph_source"] == DEMO_GRAPH_LABEL
                                        else "loaded source",
                                    ),
                                ]
                                for value, label in stats:
                                    with ui.column().classes(
                                        "gap-0 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2.5"
                                    ):
                                        ui.label(str(value)).classes(
                                            "text-lg font-semibold tabular-nums text-slate-900"
                                        )
                                        ui.label(label).classes("text-[11px] text-slate-500")

                        with ui.card().classes("traceline-card w-full bg-white p-4 sm:p-5"):
                            with ui.row().classes("w-full flex-wrap items-end justify-between gap-3"):
                                with ui.column().classes("gap-1"):
                                    with ui.row().classes("items-center gap-2"):
                                        ui.icon("route").classes("text-lg text-cyan-800")
                                        ui.label("Guided investigations").classes(
                                            "text-xs font-semibold uppercase tracking-widest text-cyan-900"
                                        )
                                    ui.label("Pick a lead. Follow the evidence.").classes(
                                        "text-lg font-semibold text-slate-900"
                                    )
                                ui.label("One-click traces run locally without an LLM key.").classes(
                                    "text-xs text-slate-500"
                                )

                            if state["graph_source"] == DEMO_GRAPH_LABEL:
                                with ui.element("div").classes(
                                    "mt-4 grid w-full grid-cols-1 gap-3 md:grid-cols-2"
                                ):
                                    known_ids = {node.id for node in nodes}
                                    for index, mission in enumerate(DEMO_MISSIONS, start=1):
                                        ready = (
                                            mission["source"] in known_ids
                                            and mission["target"] in known_ids
                                            and all(item in known_ids for item in mission["disable"])
                                        )
                                        with ui.card().classes(
                                            "flex h-full flex-col rounded-xl border border-slate-200 bg-slate-50 p-4 shadow-none transition hover:border-cyan-200 hover:bg-white"
                                        ):
                                            with ui.row().classes("w-full items-center justify-between gap-2"):
                                                ui.label(mission["label"]).classes(
                                                    "text-[10px] font-semibold tracking-widest text-cyan-900"
                                                )
                                                ui.label(f"{index:02d}").classes(
                                                    "grid h-6 w-6 place-items-center rounded-full bg-white text-[10px] font-semibold text-slate-500"
                                                )
                                            ui.label(mission["title"]).classes(
                                                "mt-2 text-sm font-semibold text-slate-900"
                                            )
                                            ui.label(mission["description"]).classes(
                                                "mt-1 min-h-10 text-xs leading-5 text-slate-500"
                                            )
                                            with ui.row().classes(
                                                "mt-3 w-full items-center gap-2 rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-xs text-slate-700"
                                            ):
                                                ui.label(mission["source"]).classes("truncate font-medium")
                                                ui.icon("arrow_forward").classes(
                                                    "shrink-0 text-sm text-cyan-800"
                                                )
                                                ui.label(mission["target"]).classes("truncate font-medium")
                                            if mission["disable"]:
                                                ui.label(
                                                    "What-if: disable " + ", ".join(mission["disable"])
                                                ).classes("mt-2 text-[10px] font-medium text-amber-800")
                                            run_button = ui.button(
                                                "Run trace" if ready else "Reload demo graph to run",
                                                icon="route",
                                                on_click=lambda item=mission: run_mission(item),
                                                color="primary",
                                            ).props("no-caps unelevated").classes(
                                                "mt-auto w-full rounded-lg"
                                            )
                                            if state["busy"] or not ready:
                                                run_button.disable()
                            else:
                                ui.label(
                                    "Preset traces are designed for the bundled fictional case. Use the path explorer or Ask tools for this graph."
                                ).classes(
                                    "mt-4 rounded-xl border border-dashed border-slate-300 bg-slate-50 p-4 text-xs leading-5 text-slate-600"
                                )

                        with ui.card().classes("traceline-card w-full bg-white p-4 sm:p-5"):
                            with ui.row().classes("mb-4 w-full flex-wrap items-center justify-between gap-2"):
                                with ui.column().classes("gap-1"):
                                    ui.label("What’s in the graph").classes(
                                        "text-sm font-semibold text-slate-900"
                                    )
                                    ui.label("Coverage by node type in the loaded source.").classes(
                                        "text-xs text-slate-500"
                                    )
                                ui.label(f"{metrics['node_count']} total").classes(
                                    "rounded-full bg-slate-100 px-2.5 py-1 text-[11px] text-slate-600"
                                )
                            if metrics["type_counts"]:
                                max_count = max(count for _, count in metrics["type_counts"])
                                with ui.element("div").classes(
                                    "grid w-full grid-cols-1 gap-x-6 gap-y-3 sm:grid-cols-2"
                                ):
                                    for kind, count in metrics["type_counts"]:
                                        with ui.column().classes("gap-1"):
                                            with ui.row().classes(
                                                "w-full items-center justify-between text-xs"
                                            ):
                                                ui.label(kind.title()).classes("text-slate-600")
                                                ui.label(str(count)).classes(
                                                    "font-medium text-slate-800"
                                                )
                                            with ui.element("div").classes(
                                                "h-1.5 w-full overflow-hidden rounded-full bg-slate-100"
                                            ):
                                                ui.element("div").style(
                                                    f"width: {count / max_count * 100:.1f}%"
                                                ).classes("h-full rounded-full bg-cyan-700")
                            else:
                                ui.label("No graph objects are loaded yet.").classes(
                                    "text-xs text-slate-400"
                                )

                    elif state["tab"] == "ask":
                        with ui.card().classes("traceline-card w-full bg-white p-5 sm:p-6"):
                            with ui.row().classes("w-full flex-wrap items-start justify-between gap-3"):
                                with ui.column().classes("gap-1"):
                                    with ui.row().classes("items-center gap-2"):
                                        ui.icon("manage_search").classes("text-lg text-cyan-800")
                                        ui.label("Ask Traceline").classes(
                                            "text-xs font-semibold uppercase tracking-widest text-cyan-900"
                                        )
                                    ui.label("Ask about a connection in the graph.").classes(
                                        "text-lg font-semibold text-slate-900"
                                    )
                                if os.environ.get("GROQ_API_KEY"):
                                    ui.label("Groq key detected").classes(
                                        "rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-[11px] font-medium text-emerald-800"
                                    )
                                    ui.button("Test key", icon="bolt", on_click=test_groq_key).props(
                                        "flat dense no-caps size=sm"
                                    ).classes("text-xs text-cyan-800")
                                else:
                                    ui.label("Requires GROQ_API_KEY.").classes(
                                        "rounded-full border border-amber-200 bg-amber-50 px-2.5 py-1 text-[11px] font-medium text-amber-800"
                                    )
                            ui.textarea(
                                "Question",
                                value=state["question"],
                                placeholder="How is Viktor connected to Account99?",
                                on_change=lambda event: state.update(question=event.value or ""),
                            ).props("autogrow outlined").classes("mt-4 w-full")
                            ask_button = ui.button(
                                "Ask",
                                icon="search",
                                on_click=ask_question,
                                color="primary",
                            ).props("no-caps unelevated").classes("mt-3 rounded-lg px-5")
                            if state["busy"] or not state["question"].strip():
                                ask_button.disable()
                            ui.label("Tip: Ctrl/⌘ + Enter is not required; use the button to run a query.").classes(
                                "mt-2 text-[11px] text-slate-400"
                            )

                        result = state["ask_result"]
                        if result:
                            with ui.card().classes("traceline-card w-full bg-white p-4 sm:p-5"):
                                with ui.row().classes(
                                    "w-full flex-wrap items-center justify-between gap-3"
                                ):
                                    with ui.column().classes("gap-1"):
                                        ui.label("Evidence-backed answer").classes(
                                            "text-sm font-semibold text-slate-900"
                                        )
                                        ui.label(f"Plan: {result.last.plan.kind}").classes(
                                            "text-xs text-slate-500"
                                        )
                                    if result.verified:
                                        ui.label("Verified · citations checked").classes(
                                            "rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800"
                                        )
                                    else:
                                        ui.label("Not verified").classes(
                                            "rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800"
                                        )
                                ui.label(result.answer).classes(
                                    "mt-4 w-full whitespace-pre-wrap rounded-xl bg-slate-50 p-4 text-sm leading-7 text-slate-700"
                                )
                                with ui.row().classes("mt-3 flex-wrap gap-2"):
                                    ui.label("Check the source quotes before drawing a conclusion.").classes(
                                        "text-xs text-slate-500"
                                    )
                            with ui.card().classes("traceline-card w-full bg-white p-4 sm:p-5"):
                                with ui.row().classes("mb-3 items-center gap-2"):
                                    ui.icon("timeline").classes("text-lg text-cyan-800")
                                    ui.label("Reasoning log").classes(
                                        "text-sm font-semibold text-slate-900"
                                    )
                                    ui.label(f"{len(result.log)} rounds").classes(
                                        "ml-auto rounded-full bg-slate-100 px-2 py-1 text-[11px] text-slate-600"
                                    )
                                if result.log:
                                    with ui.column().classes("w-full gap-2"):
                                        for index, entry in enumerate(result.log, start=1):
                                            with ui.row().classes(
                                                "w-full items-start gap-3 rounded-lg bg-slate-50 px-3 py-2.5"
                                            ):
                                                ui.label(str(index)).classes(
                                                    "grid h-5 w-5 shrink-0 place-items-center rounded-full bg-white text-[10px] font-semibold text-cyan-900"
                                                )
                                                ui.label(entry).classes(
                                                    "min-w-0 text-xs leading-5 text-slate-600"
                                                )
                                else:
                                    ui.label("No model rounds were needed for this result.").classes(
                                        "text-xs text-slate-400"
                                    )
                        else:
                            with ui.card().classes(
                                "traceline-card w-full bg-white p-4 text-sm text-slate-500"
                            ):
                                ui.label(
                                    "Ask a question to see the plan, answer status, and reasoning log."
                                )

                    else:
                        with ui.card().classes("traceline-card w-full bg-white p-5 sm:p-6"):
                            with ui.row().classes("items-start justify-between gap-3"):
                                with ui.column().classes("gap-1"):
                                    with ui.row().classes("items-center gap-2"):
                                        ui.icon("route").classes("text-lg text-cyan-800")
                                        ui.label("Path explorer").classes(
                                            "text-xs font-semibold uppercase tracking-widest text-cyan-900"
                                        )
                                    ui.label("Find the least-cost available route.").classes(
                                        "text-lg font-semibold text-slate-900"
                                    )
                                ui.label("Local graph search · no LLM key required").classes(
                                    "text-xs text-slate-500"
                                )
                            with ui.row().classes("mt-4 w-full flex-wrap items-center gap-3"):
                                id_to_label = {node.id: node.label for node in nodes}
                                source_select = ui.select(
                                    id_to_label,
                                    value=state["picker_source"] or None,
                                    label="From",
                                    on_change=lambda event: state.update(
                                        picker_source=event.value or ""
                                    ),
                                ).classes("min-w-56 flex-1")
                                target_select = ui.select(
                                    id_to_label,
                                    value=state["picker_target"] or None,
                                    label="To",
                                    on_change=lambda event: state.update(
                                        picker_target=event.value or ""
                                    ),
                                ).classes("min-w-56 flex-1")
                                if not nodes or state["busy"]:
                                    source_select.disable()
                                    target_select.disable()
                            with ui.row().classes("mt-4 w-full items-center gap-3"):
                                hops_label = ui.label(f"Neighborhood size: {state['hops']} hops").classes(
                                    "w-48 shrink-0 text-xs font-medium text-slate-600"
                                )
                                ui.slider(
                                    min=0,
                                    max=5,
                                    step=1,
                                    value=state["hops"],
                                    on_change=lambda event: (
                                        state.update(hops=int(event.value or 0)),
                                        hops_label.set_text(
                                            f"Neighborhood size: {int(event.value or 0)} hops"
                                        ),
                                    ),
                                ).classes("min-w-0 flex-1")
                            run_button = ui.button(
                                "Find path & explore",
                                icon="route",
                                on_click=run_path_search,
                                color="primary",
                            ).props("no-caps unelevated").classes("mt-4 rounded-lg px-5")
                            if state["busy"] or not state["picker_source"] or not state["picker_target"]:
                                run_button.disable()

                        path = state["path_result"]
                        neighborhood = state["neighborhood_result"]
                        if path is not None:
                            with ui.card().classes("traceline-card w-full bg-white p-4 sm:p-5"):
                                with ui.row().classes(
                                    "w-full flex-wrap items-center justify-between gap-3"
                                ):
                                    ui.label("Route result").classes(
                                        "text-sm font-semibold text-slate-900"
                                    )
                                    if path.found:
                                        ui.label("Path found").classes(
                                            "rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800"
                                        )
                                    else:
                                        ui.label("No path").classes(
                                            "rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800"
                                        )
                                if path.found:
                                    ui.label(" → ".join(path.path_nodes)).classes(
                                        "mt-3 break-words rounded-lg bg-slate-50 p-3 text-sm font-medium leading-6 text-slate-800"
                                    )
                                    ui.label(f"Total path cost: {path.total_cost:.2f}").classes(
                                        "mt-2 text-xs text-slate-500"
                                    )
                                else:
                                    ui.label(f"No route found ({path.reason}).").classes(
                                        "mt-3 text-sm text-slate-600"
                                    )

                        if neighborhood is not None:
                            with ui.card().classes("traceline-card w-full bg-white p-4 sm:p-5"):
                                with ui.row().classes(
                                    "mb-3 w-full flex-wrap items-start justify-between gap-3"
                                ):
                                    with ui.column().classes("gap-1"):
                                        ui.label(
                                            f"Neighborhood around {neighborhood.plan.anchors[0] if neighborhood.plan.anchors else state['picker_source']}"
                                        ).classes("text-sm font-semibold text-slate-900")
                                        ui.label(
                                            f"Nodes reachable within {state['hops']} hops."
                                        ).classes("text-xs text-slate-500")
                                    reach_items = _neighborhood_nodes(state["engine"], neighborhood)
                                    ui.label(f"{len(reach_items)} nodes").classes(
                                        "rounded-full bg-slate-100 px-2 py-1 text-[11px] font-medium text-slate-600"
                                    )
                                if reach_items:
                                    with ui.column().classes("w-full gap-2"):
                                        for distance, label, node_id in reach_items:
                                            with ui.row().classes(
                                                "w-full items-center gap-3 rounded-lg bg-slate-50 px-3 py-2"
                                            ):
                                                ui.label(str(distance)).classes(
                                                    "grid h-6 w-6 shrink-0 place-items-center rounded-full bg-white text-[11px] font-semibold text-cyan-900"
                                                )
                                                ui.label(label).classes(
                                                    "min-w-0 flex-1 truncate text-xs text-slate-700"
                                                )
                                                ui.label(node_id).classes(
                                                    "max-w-48 truncate text-[10px] text-slate-400"
                                                )
                                else:
                                    ui.label(
                                        "No nodes are reachable from this source with the current settings."
                                    ).classes("rounded-lg bg-slate-50 p-3 text-xs text-slate-500")

                        if path is not None and path.found:
                            evidence = _path_evidence(state["engine"], path)
                            with ui.card().classes("traceline-card w-full bg-white p-4 sm:p-5"):
                                with ui.row().classes("mb-3 items-center gap-2"):
                                    ui.icon("description").classes("text-lg text-cyan-800")
                                    ui.label("Evidence along the path").classes(
                                        "text-sm font-semibold text-slate-900"
                                    )
                                if evidence:
                                    with ui.column().classes("w-full gap-3"):
                                        for item in evidence:
                                            with ui.card().classes(
                                                "w-full rounded-lg border border-slate-200 bg-slate-50 p-3 shadow-none"
                                            ):
                                                ui.label(
                                                    f"{item['relationship']} [{item['id']}]"
                                                ).classes("text-xs font-semibold text-slate-700")
                                                if item["quotes"]:
                                                    for quote in item["quotes"]:
                                                        with ui.element("div").classes(
                                                            "mt-2 border-l-2 border-cyan-300 pl-3"
                                                        ):
                                                            ui.label(f"“{quote.quote}”").classes(
                                                                "text-xs leading-5 text-slate-600"
                                                            )
                                                            ui.label(f"Source: {quote.chunk_id}").classes(
                                                                "mt-1 text-[10px] text-slate-400"
                                                            )
                                                else:
                                                    ui.label("No evidence recorded for this edge.").classes(
                                                        "mt-2 text-xs text-slate-400"
                                                    )
                                else:
                                    ui.label("No edge evidence was recorded along this path.").classes(
                                        "text-xs text-slate-400"
                                    )

                    with ui.card().classes("traceline-card w-full overflow-hidden bg-white p-0"):
                        with ui.row().classes(
                            "w-full flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-4 py-3 sm:px-5"
                        ):
                            with ui.row().classes("items-center gap-2"):
                                ui.icon("hub").classes("text-lg text-cyan-800")
                                with ui.column().classes("gap-0"):
                                    ui.label("Relationship map").classes(
                                        "text-sm font-semibold text-slate-900"
                                    )
                                    ui.label(state["graph_source"]).classes(
                                        "text-xs text-slate-500"
                                    )
                            with ui.row().classes("flex-wrap items-center gap-3 text-[11px] text-slate-500"):
                                for color, label in (
                                    ("#4a90d9", "Entity"),
                                    ("#e63946", "Trace"),
                                    ("#cccccc", "Disabled"),
                                ):
                                    with ui.row().classes("items-center gap-1.5"):
                                        ui.element("i").style(
                                            f"background-color: {color}"
                                        ).classes("h-2.5 w-2.5 rounded-full")
                                        ui.label(label)
                        ui.html(_graph_iframe(state["graph_html"]), sanitize=False).classes(
                            "w-full p-2 sm:p-3"
                        )

            with ui.row().classes(
                "w-full justify-center border-t border-slate-200 pt-4 text-center text-[11px] leading-5 text-slate-500"
            ):
                ui.label(
                    "Crosscurrent is fictional training data. A graph connection is a lead to inspect, not proof of wrongdoing."
                )

    workspace()


def main() -> None:
    """Run the NiceGUI dashboard on all interfaces for local or proxied access."""
    ui.run(
        host=os.environ.get("HOST", "0.0.0.0"),
        port=int(os.environ.get("PORT", "8000")),
        title="Traceline",
        dark=False,
        reload=False,
        show=False,
        show_welcome_message=True,
    )


if __name__ in {"__main__", "__mp_main__"}:
    main()
