import { useEffect, useState } from "react";
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  CircleHelp,
  Database,
  FileText,
  GitBranch,
  LoaderCircle,
  Network,
  Route,
  Search,
  ShieldCheck,
  Sparkles,
  Upload,
  XCircle,
} from "lucide-react";

const inputClass =
  "w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-cyan-500 focus:ring-2 focus:ring-cyan-100";
const selectClass = `${inputClass} cursor-pointer`;

export default function TracelineDashboard() {
  const [tab, setTab] = useState("ask");
  const [source, setSource] = useState("demo");
  const [text, setText] = useState("");
  const [question, setQuestion] = useState("");
  const [disabled, setDisabled] = useState([]);
  const [directed, setDirected] = useState(false);
  const [nodeFilter, setNodeFilter] = useState("");
  const [pickerSource, setPickerSource] = useState("");
  const [pickerTarget, setPickerTarget] = useState("");
  const [hops, setHops] = useState(2);
  const [busy, setBusy] = useState("");
  const [localNotice, setLocalNotice] = useState("");

  const nodes = props.nodes || [];
  const stats = props.graphStats || { nodes: 0, edges: 0 };
  const log = props.log || [];
  const visibleNodes = nodes.filter((node) =>
    `${node.label} ${node.type}`.toLowerCase().includes(nodeFilter.toLowerCase())
  );
  const neighborhoodNodes = props.neighborhoodResult?.nodes || [];
  const neighborhoodLayers = neighborhoodNodes.reduce((layers, node) => {
    if (!layers[node.hops]) layers[node.hops] = [];
    layers[node.hops].push(node);
    return layers;
  }, {});
  const graphHtml = props.graphHtml;

  useEffect(() => {
    const ids = (props.nodes || []).map((node) => node.id);
    setPickerSource(ids[0] || "");
    setPickerTarget(ids[ids.length - 1] || ids[0] || "");
    setHops(2);
    setDisabled([]);
    setNodeFilter("");
    setQuestion("");
  }, [props.graphRevision]);

  const runAction = async (name, payload) => {
    if (busy) return;
    setLocalNotice("");
    setBusy(name);
    try {
      await callAction({ name, payload });
    } catch (error) {
      setLocalNotice(error?.message || "That action couldn't be completed.");
    } finally {
      setBusy("");
    }
  };

  const switchDashboardTab = async (nextTab) => {
    setTab(nextTab);
    setLocalNotice("");
    try {
      await callAction({ name: "switch_dashboard_tab", payload: { tab: nextTab } });
    } catch (error) {
      setLocalNotice(error?.message || "That view couldn't be restored.");
    }
  };

  const changeSource = (value) => {
    setSource(value);
    setLocalNotice("");
    if (value === "demo") {
      runAction("load_demo_graph", {});
    }
  };

  const toggleDisabled = (id) => {
    setDisabled((current) =>
      current.includes(id) ? current.filter((item) => item !== id) : [...current, id]
    );
  };

  const selectedNodes = nodes.filter((node) => disabled.includes(node.id));
  const unknownPlan = props.planKind === "unknown";
  const hasAnswer = Boolean(props.answer);
  const answerBadge =
    props.verified === true ? (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800">
        <ShieldCheck className="h-3.5 w-3.5" /> Verified
      </span>
    ) : props.verified === false ? (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800">
        <CircleHelp className="h-3.5 w-3.5" /> Not verified
      </span>
    ) : null;

  const runQuestion = () =>
    runAction("ask_question", { question, disabled, directed });
  const runPicker = () =>
    runAction("node_picker_search", {
      source: pickerSource,
      target: pickerTarget,
      hops,
      disabled,
      directed,
    });

  return (
    <div className="mx-auto w-full max-w-7xl overflow-hidden rounded-2xl border border-slate-200 bg-slate-50 text-slate-900 shadow-xl shadow-slate-950/10">
      <header className="relative overflow-hidden bg-slate-950 px-5 py-5 text-white sm:px-7">
        <div className="pointer-events-none absolute -right-10 -top-28 h-64 w-64 rounded-full bg-cyan-400/15 blur-3xl" />
        <div className="relative flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-cyan-300/20 bg-cyan-300/10 text-cyan-200">
              <Network className="h-6 w-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-lg font-semibold tracking-[0.16em]">TRACELINE</h1>
                <span className="rounded-full border border-slate-700 bg-slate-900 px-2 py-0.5 text-[10px] font-medium uppercase tracking-wider text-slate-300">
                  Evidence workspace
                </span>
              </div>
              <p className="mt-1 text-sm text-slate-400">
                Follow relationships. Verify every answer against the graph.
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2 rounded-full border border-slate-700 bg-slate-900/80 px-3 py-2 text-xs text-slate-300">
            <span className="h-2 w-2 rounded-full bg-emerald-400 shadow-[0_0_12px_rgba(52,211,153,0.75)]" />
            {stats.nodes || 0} nodes <span className="text-slate-600">/</span>{" "}
            {stats.edges || 0} edges
          </div>
        </div>
        <div className="relative mt-5 flex gap-2 border-b border-slate-800">
          <button
            type="button"
            onClick={() => switchDashboardTab("ask")}
            className={`inline-flex items-center gap-2 border-b-2 px-3 pb-3 text-sm font-medium transition ${
              tab === "ask"
                ? "border-cyan-400 text-white"
                : "border-transparent text-slate-400 hover:text-slate-200"
            }`}
            aria-pressed={tab === "ask"}
          >
            <Sparkles className="h-4 w-4" /> Ask Traceline
          </button>
          <button
            type="button"
            onClick={() => switchDashboardTab("picker")}
            className={`inline-flex items-center gap-2 border-b-2 px-3 pb-3 text-sm font-medium transition ${
              tab === "picker"
                ? "border-cyan-400 text-white"
                : "border-transparent text-slate-400 hover:text-slate-200"
            }`}
            aria-pressed={tab === "picker"}
          >
            <Route className="h-4 w-4" /> Node picker
          </button>
        </div>
      </header>

      <div className="grid grid-cols-1 gap-5 p-4 sm:p-6 xl:grid-cols-[330px_minmax(0,1fr)]">
        <aside className="space-y-4">
          <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="mb-3 flex items-center gap-2">
              <Database className="h-4 w-4 text-cyan-700" />
              <h2 className="text-sm font-semibold text-slate-800">Data source</h2>
            </div>
            <label className="mb-1.5 block text-xs font-medium text-slate-500" htmlFor="source-select">
              Choose a graph
            </label>
            <select
              id="source-select"
              className={selectClass}
              value={source}
              onChange={(event) => changeSource(event.target.value)}
              disabled={Boolean(busy)}
            >
              <option value="demo">Demo graph (data/demo/case_large.json)</option>
              <option value="paste">Paste text</option>
            </select>
            <p className="mt-2 text-xs leading-5 text-slate-500">
              Loaded: <span className="font-medium text-slate-700">{props.graphSource || "No graph"}</span>
            </p>
            {source === "paste" && (
              <div className="mt-4 space-y-3">
                <label className="block text-xs font-medium text-slate-600" htmlFor="source-text">
                  Source text
                </label>
                <textarea
                  id="source-text"
                  className={`${inputClass} min-h-32 resize-y`}
                  placeholder="Paste notes, reports, or other text containing entities and relationships…"
                  value={text}
                  onChange={(event) => setText(event.target.value)}
                  disabled={Boolean(busy)}
                />
                <button
                  type="button"
                  onClick={() => runAction("build_graph", { text })}
                  disabled={Boolean(busy) || !text.trim()}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-cyan-700 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-cyan-800 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {busy === "build_graph" ? (
                    <LoaderCircle className="h-4 w-4 animate-spin" />
                  ) : (
                    <Upload className="h-4 w-4" />
                  )}
                  {busy === "build_graph" ? "Building graph…" : "Build graph"}
                </button>
              </div>
            )}
          </section>

          {tab === "ask" ? (
            <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="mb-3 flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-cyan-700" />
                <h2 className="text-sm font-semibold text-slate-800">Ask a question</h2>
              </div>
              <label className="mb-1.5 block text-xs font-medium text-slate-500" htmlFor="question">
                What do you want to trace?
              </label>
              <textarea
                id="question"
                className={`${inputClass} min-h-24 resize-y`}
                placeholder="How is Viktor connected to Account99?"
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                onKeyDown={(event) => {
                  if ((event.metaKey || event.ctrlKey) && event.key === "Enter") runQuestion();
                }}
                disabled={Boolean(busy)}
              />
              <button
                type="button"
                onClick={runQuestion}
                disabled={Boolean(busy) || !question.trim()}
                className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-lg bg-slate-950 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {busy === "ask_question" ? (
                  <LoaderCircle className="h-4 w-4 animate-spin" />
                ) : (
                  <Search className="h-4 w-4" />
                )}
                {busy === "ask_question" ? "Tracing evidence…" : "Ask"}
                {busy !== "ask_question" && <ArrowRight className="h-4 w-4" />}
              </button>
              <p className="mt-2 text-[11px] text-slate-400">Tip: press Ctrl/⌘ + Enter to ask.</p>
            </section>
          ) : (
            <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <div className="mb-3 flex items-center gap-2">
                <GitBranch className="h-4 w-4 text-cyan-700" />
                <h2 className="text-sm font-semibold text-slate-800">Find a path</h2>
              </div>
              <label className="mb-1.5 block text-xs font-medium text-slate-500" htmlFor="picker-source">
                From
              </label>
              <select
                id="picker-source"
                className={selectClass}
                value={pickerSource}
                onChange={(event) => setPickerSource(event.target.value)}
                disabled={!nodes.length || Boolean(busy)}
              >
                {nodes.map((node) => (
                  <option key={node.id} value={node.id}>{node.label}</option>
                ))}
              </select>
              <label className="mb-1.5 mt-3 block text-xs font-medium text-slate-500" htmlFor="picker-target">
                To
              </label>
              <select
                id="picker-target"
                className={selectClass}
                value={pickerTarget}
                onChange={(event) => setPickerTarget(event.target.value)}
                disabled={!nodes.length || Boolean(busy)}
              >
                {nodes.map((node) => (
                  <option key={node.id} value={node.id}>{node.label}</option>
                ))}
              </select>
              <div className="mt-4">
                <label className="flex items-center justify-between text-xs font-medium text-slate-500" htmlFor="neighborhood-hops">
                  <span>Neighborhood size</span><span className="rounded-full bg-slate-100 px-2 py-0.5 text-slate-700">{hops} hops</span>
                </label>
                <input
                  id="neighborhood-hops"
                  type="range"
                  min="0"
                  max="5"
                  step="1"
                  value={hops}
                  onChange={(event) => setHops(Number(event.target.value))}
                  className="mt-2 w-full accent-cyan-700"
                />
              </div>
              <button
                type="button"
                onClick={runPicker}
                disabled={Boolean(busy) || !pickerSource || !pickerTarget}
                className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-lg bg-slate-950 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {busy === "node_picker_search" ? (
                  <LoaderCircle className="h-4 w-4 animate-spin" />
                ) : (
                  <Route className="h-4 w-4" />
                )}
                {busy === "node_picker_search" ? "Searching…" : "Find path & explore"}
              </button>
            </section>
          )}

          <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="mb-3 flex items-center justify-between gap-2">
              <div>
                <h2 className="text-sm font-semibold text-slate-800">Graph controls</h2>
                <p className="mt-0.5 text-xs text-slate-500">Adjust the search without changing the source graph.</p>
              </div>
              <span className="rounded-full bg-slate-100 px-2 py-1 text-xs font-medium text-slate-600">
                {disabled.length} disabled
              </span>
            </div>
            <label className="mb-1.5 block text-xs font-medium text-slate-500" htmlFor="node-filter">
              Disable nodes
            </label>
            <div className="relative mb-2">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                id="node-filter"
                className={`${inputClass} py-2 pl-9`}
                placeholder="Filter nodes…"
                value={nodeFilter}
                onChange={(event) => setNodeFilter(event.target.value)}
              />
            </div>
            <div className="max-h-40 overflow-y-auto rounded-lg border border-slate-200 bg-slate-50 p-1.5">
              {visibleNodes.length ? visibleNodes.map((node) => (
                <label
                  key={node.id}
                  className="flex cursor-pointer items-start gap-2 rounded-md px-2 py-1.5 text-sm hover:bg-white"
                >
                  <input
                    type="checkbox"
                    className="mt-0.5 h-4 w-4 rounded border-slate-300 accent-cyan-700"
                    checked={disabled.includes(node.id)}
                    onChange={() => toggleDisabled(node.id)}
                  />
                  <span className="min-w-0 flex-1 truncate text-slate-700" title={node.label}>{node.label}</span>
                  <span className="shrink-0 text-[10px] uppercase tracking-wide text-slate-400">{node.type}</span>
                </label>
              )) : (
                <p className="px-2 py-3 text-center text-xs text-slate-400">No matching nodes</p>
              )}
            </div>
            {selectedNodes.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {selectedNodes.slice(0, 4).map((node) => (
                  <button
                    key={node.id}
                    type="button"
                    onClick={() => toggleDisabled(node.id)}
                    className="inline-flex max-w-full items-center gap-1 rounded-full border border-rose-200 bg-rose-50 px-2 py-1 text-[11px] text-rose-700 hover:bg-rose-100"
                    title={`Enable ${node.label}`}
                  >
                    <span className="truncate">{node.label}</span><XCircle className="h-3 w-3 shrink-0" />
                  </button>
                ))}
                {selectedNodes.length > 4 && (
                  <span className="self-center text-[11px] text-slate-500">+{selectedNodes.length - 4} more</span>
                )}
              </div>
            )}
            <label className="mt-4 flex cursor-pointer items-start gap-2.5 border-t border-slate-100 pt-3">
              <input
                type="checkbox"
                className="mt-0.5 h-4 w-4 rounded border-slate-300 accent-cyan-700"
                checked={directed}
                onChange={(event) => setDirected(event.target.checked)}
              />
              <span>
                <span className="block text-sm font-medium text-slate-700">Follow edge direction only</span>
                <span className="mt-0.5 block text-xs text-slate-500">Otherwise, relationships can be followed either way.</span>
              </span>
            </label>
          </section>

          {(props.notice || localNotice) && (
            <div className="rounded-xl border border-cyan-100 bg-cyan-50 px-4 py-3 text-xs leading-5 text-cyan-900">
              {localNotice || props.notice}
            </div>
          )}
        </aside>

        <main className="min-w-0 space-y-4">
          {tab === "ask" ? (
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.12em] text-cyan-800">
                    <Activity className="h-4 w-4" /> Trace result
                  </div>
                  <h2 className="mt-2 text-lg font-semibold text-slate-900">Evidence-backed answer</h2>
                </div>
                {unknownPlan ? (
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800">
                    <CircleHelp className="h-3.5 w-3.5" /> No matching entity found
                  </span>
                ) : answerBadge}
              </div>
              <div className="mt-4 min-h-20 rounded-xl bg-slate-50 p-4 text-sm leading-7 text-slate-700">
                {hasAnswer ? (
                  <p className="whitespace-pre-wrap">{props.answer}</p>
                ) : (
                  <p className="text-slate-400">Ask a question to see a verified trace and its supporting evidence.</p>
                )}
              </div>
            </section>
          ) : (
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.12em] text-cyan-800">
                    <GitBranch className="h-4 w-4" /> Node picker
                  </div>
                  <h2 className="mt-2 text-lg font-semibold text-slate-900">Shortest available route</h2>
                </div>
                {props.pickerResult?.found ? (
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Path found
                  </span>
                ) : props.pickerResult ? (
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800">
                    <CircleHelp className="h-3.5 w-3.5" /> No path
                  </span>
                ) : null}
              </div>
              <div className="mt-4 min-h-20 rounded-xl bg-slate-50 p-4 text-sm leading-7 text-slate-700">
                {props.pickerResult ? (
                  props.pickerResult.found ? (
                    <>
                      <p className="break-words font-medium">{(props.pickerResult.nodes || []).join(" → ")}</p>
                      <p className="mt-1 text-xs text-slate-500">Total path cost: {Number(props.pickerResult.cost).toFixed(2)}</p>
                    </>
                  ) : (
                    <p className="text-slate-600">No route found: {props.pickerResult.reason}</p>
                  )
                ) : (
                  <p className="text-slate-400">Choose a source and target, then find a path.</p>
                )}
              </div>
            </section>
          )}

          {tab === "picker" && props.neighborhoodResult && (
            <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
              <div className="mb-3 flex items-start justify-between gap-3">
                <div>
                  <h2 className="text-sm font-semibold text-slate-800">Neighborhood around {props.neighborhoodResult.anchor}</h2>
                  <p className="mt-1 text-xs text-slate-500">Nodes reachable within {props.neighborhoodResult.hops} hops.</p>
                </div>
                <span className="rounded-full bg-slate-100 px-2 py-1 text-[11px] font-medium text-slate-600">
                  {neighborhoodNodes.length} nodes
                </span>
              </div>
              {Object.keys(neighborhoodLayers).length ? (
                <div className="space-y-2">
                  {Object.keys(neighborhoodLayers).sort((a, b) => Number(a) - Number(b)).map((level) => (
                    <div key={level} className="flex gap-3 rounded-lg bg-slate-50 px-3 py-2.5">
                      <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-white text-[11px] font-semibold text-cyan-800 shadow-sm">{level}</span>
                      <div className="flex flex-wrap gap-1.5">
                        {neighborhoodLayers[level].map((node) => (
                          <span key={node.id} className="rounded-md border border-slate-200 bg-white px-2 py-1 text-xs text-slate-700" title={node.id}>{node.label}</span>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="rounded-lg bg-slate-50 px-3 py-3 text-xs text-slate-500">No nodes are reachable from this source with the current settings.</p>
              )}
            </section>
          )}

          <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-4 py-3 sm:px-5">
              <div className="flex items-center gap-2">
                <Network className="h-4 w-4 text-cyan-700" />
                <div>
                  <h2 className="text-sm font-semibold text-slate-800">Relationship map</h2>
                  <p className="text-xs text-slate-500">{props.graphSource || "No graph loaded"}</p>
                </div>
              </div>
              <div className="flex items-center gap-3 text-[11px] text-slate-500">
                <span className="inline-flex items-center gap-1.5"><i className="h-2.5 w-2.5 rounded-full bg-[#4a90d9]" /> Entity</span>
                <span className="inline-flex items-center gap-1.5"><i className="h-2.5 w-2.5 rounded-full bg-[#e63946]" /> Trace</span>
                <span className="inline-flex items-center gap-1.5"><i className="h-2.5 w-2.5 rounded-full bg-[#cccccc]" /> Disabled</span>
              </div>
            </div>
            <div className="bg-white p-2 sm:p-3">
              {graphHtml ? (
                <iframe
                  key={`${props.graphRevision}-${tab}-${graphHtml.length}`}
                  title="Interactive Traceline relationship graph"
                  srcDoc={graphHtml}
                  sandbox="allow-scripts"
                  className="h-[480px] w-full rounded-lg border border-slate-100 bg-white sm:h-[560px]"
                  loading="lazy"
                />
              ) : (
                <div className="flex h-[480px] items-center justify-center rounded-lg bg-slate-50 text-sm text-slate-400">
                  Load or build a graph to explore relationships.
                </div>
              )}
            </div>
          </section>

          {tab === "picker" && props.pickerResult?.found && (
            <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
              <div className="mb-3 flex items-center gap-2">
                <FileText className="h-4 w-4 text-cyan-700" />
                <h2 className="text-sm font-semibold text-slate-800">Evidence along the path</h2>
              </div>
              {props.pickerResult.evidence?.length ? (
                <ol className="space-y-3">
                  {props.pickerResult.evidence.map((item) => (
                    <li key={item.id} className="rounded-lg bg-slate-50 p-3">
                      <p className="text-xs font-semibold text-slate-700">{item.relationship} <span className="font-normal text-slate-400">[{item.id}]</span></p>
                      {item.quotes?.length ? (
                        <ul className="mt-2 space-y-2">
                          {item.quotes.map((quote, index) => (
                            <li key={`${item.id}-${index}`} className="border-l-2 border-cyan-300 pl-3 text-xs leading-5 text-slate-600">
                              <p>“{quote.quote}”</p>
                              <p className="mt-0.5 text-[10px] text-slate-400">Source: {quote.chunkId}</p>
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <p className="mt-2 text-xs text-slate-400">No evidence recorded for this edge.</p>
                      )}
                    </li>
                  ))}
                </ol>
              ) : (
                <p className="text-xs text-slate-400">No evidence was recorded along this path.</p>
              )}
            </section>
          )}

          {tab === "ask" ? (
            <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
              <div className="mb-3 flex items-center gap-2">
                <Activity className="h-4 w-4 text-cyan-700" />
                <h2 className="text-sm font-semibold text-slate-800">Reasoning log</h2>
                <span className="ml-auto rounded-full bg-slate-100 px-2 py-1 text-[11px] font-medium text-slate-500">{log.length} rounds</span>
              </div>
              {log.length ? (
                <ol className="space-y-2">
                  {log.map((entry, index) => (
                    <li key={`${index}-${entry}`} className="flex gap-3 rounded-lg bg-slate-50 px-3 py-2.5 text-xs leading-5 text-slate-600">
                      <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-white text-[10px] font-semibold text-cyan-800 shadow-sm">{index + 1}</span>
                      <span className="break-words">{entry}</span>
                    </li>
                  ))}
                </ol>
              ) : (
                <p className="text-xs text-slate-400">Each query round will appear here.</p>
              )}
            </section>
          ) : (
            <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
              <div className="flex items-center gap-2 text-xs text-slate-500">
                <FileText className="h-4 w-4 text-cyan-700" />
                Select nodes to disable or switch to directed-only traversal, then run another path search.
              </div>
            </section>
          )}
        </main>
      </div>
    </div>
  );
}
