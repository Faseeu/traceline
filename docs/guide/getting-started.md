---
title: Getting started
description: Install Traceline with uv, run the NiceGUI dashboard, and choose your first view.
---

# Getting started

Traceline runs as a local NiceGUI web app. The Python core has no UI dependency; the `ui`
extra adds NiceGUI and PyVis.

## Requirements

- **Python 3.12 or newer** (see `requires-python` in `pyproject.toml`)
- **[uv](https://docs.astral.sh/uv/)** for dependency management
- A modern browser for the dashboard

No API key is needed for the bundled demo, guided traces, path search, or neighborhood
search.

## Install and run

From the repository root:

```sh
uv sync --extra ui
uv run python -m interfaces.dashboard
```

The server binds to `0.0.0.0:8000` by default. Open `http://localhost:8000`, or use your
workspace's forwarded preview URL if you are running remotely.

::: tip Missing UI packages?
`ModuleNotFoundError: No module named 'nicegui'` means the `ui` extra was not installed.
Re-run `uv sync --extra ui` from the repository root.
:::

## Choose a view

The workspace has three views, plus a data-source and graph-control area.

| View | Use it for | Needs Groq? |
| --- | --- | :---: |
| **Overview** | Graph totals, node-type coverage, and five one-click guided traces. | No |
| **Ask** | A natural-language question, the chosen plan, the answer, its status, and the reasoning log. | Yes |
| **Path explorer** | Pick endpoints, run a route search, adjust the neighborhood, and inspect edge evidence. | No |

**Data source** reloads the bundled `data/demo/case_large.json` or accepts pasted text for
graph ingestion. **Graph controls** disable selected nodes for the next search and can
restrict traversal to edge direction. Neither edits the stored graph.

## Optional: enable Groq

Two features call the Groq API: free-form **Ask** and **pasted-text ingestion**. Set the
key in the server environment before launching:

```sh
export GROQ_API_KEY="your-key"        # macOS / Linux
$env:GROQ_API_KEY = "your-key"        # PowerShell
uv run python -m interfaces.dashboard
```

`GROQ_MODEL` is optional and defaults to `openai/gpt-oss-20b`.

::: warning Data leaves your machine
Ask sends the question and selected graph-evidence lines to Groq. Pasted-text ingestion
sends source chunks for extraction. Only submit material you are authorized to send to
the configured provider. See [Evidence and limits](./evidence-and-limits).
:::

## Verify the installation

Run the test suite and the import-boundary check:

```sh
uv run --with pytest python -m pytest -q
uv run lint-imports
```

The tests cover weighted routes, disabled nodes, direction, parallel edges, custom costs,
and anchoring behavior. `lint-imports` enforces that the core never imports the UI.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `No module named 'nicegui'` | Install the extra: `uv sync --extra ui`. |
| Port 8000 already in use | Override it: `PORT=8080 uv run python -m interfaces.dashboard`. |
| Preview URL not reachable | Keep `HOST=0.0.0.0` (the default) and use the platform's forwarded URL. |
| Ask returns a key error | Set `GROQ_API_KEY` in the environment of the server process, then restart. |
| Demo graph missing | Run the command from the repository root so `data/demo/case_large.json` resolves. |

## Next

- Walk through [the demo case](./demo-case) and try a what-if search.
- Read [how it works](./how-it-works) for the pipeline from text to evidence.
- Use the [engine reference](../reference/engine) when calling Traceline from Python.
