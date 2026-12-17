---
title: Configuration
description: Environment variables, commands, ports, dependencies, and where data is sent.
---

# Configuration

Traceline is configured through environment variables and installed with `uv`. There is no
configuration file and no settings module.

## Environment variables

| Variable | Read by | Default | Purpose |
| --- | --- | --- | --- |
| `GROQ_API_KEY` | `agent/llm.py`, dashboard guards | unset | Required for **Ask** and pasted-text ingestion. |
| `GROQ_MODEL` | `agent/llm.py` | `openai/gpt-oss-20b` | Model used for extraction and answers. |
| `HOST` | dashboard entry point | `0.0.0.0` | Bind address for the NiceGUI server. |
| `PORT` | dashboard entry point | `8000` | Bind port. |
| `DOCS_BASE` | documentation build | `/` locally, `/<repo>/` on GitHub Actions | Base path for the docs site. |

`GROQ_API_KEY` is read when a request is made, not at startup. The dashboard checks for it
before calling Groq and shows a notice instead of raising; calling `groq_complete()`
directly without the key raises `KeyError`.

::: tip Export the key in the server environment
The dashboard reads `os.environ` directly. It does **not** load a `.env` file (only the
standalone `check.py` script does). Export the variables in the shell or provide them
through your process manager before launching.
:::

## Commands

Run these from the repository root.

| Command | Purpose |
| --- | --- |
| `uv sync --extra ui` | Install the Python dependencies plus NiceGUI and PyVis. |
| `uv run python -m interfaces.dashboard` | Start the dashboard. |
| `uv run --with pytest python -m pytest -q` | Run the test suite. |
| `uv run lint-imports` | Check the layering and core/UI import contracts. |
| `uv run python check.py` | Manual end-to-end smoke script for ingestion, Ask, and answer checks (requires Groq). |

### Documentation site

The docs are built with VitePress. Node.js 20+ and npm are required for this part only.

| Command | Purpose |
| --- | --- |
| `npm install` | Install the docs toolchain. |
| `npm run docs:dev` | Start the docs dev server on `0.0.0.0:5173`. |
| `npm run docs:build` | Build static output to `docs/.vitepress/dist`. |
| `npm run docs:preview` | Preview the production build locally. |

`npm run docs:build` uses `/` as the base path unless `GITHUB_REPOSITORY` is set (for
example, in GitHub Actions) or `DOCS_BASE` is provided explicitly.

## Binding and remote workspaces

The dashboard binds to all interfaces by default so a container or remote workspace can
forward the port. Override it only if you need to:

```sh
HOST=127.0.0.1 PORT=8080 uv run python -m interfaces.dashboard
```

In a hosted workspace, open the platform's forwarded URL for port 8000 rather than
`localhost`, which resolves inside the sandbox.

## Dependencies

| Group | Packages | Used for |
| --- | --- | --- |
| Core | `groq`, `networkx`, `pydantic`, `python-dotenv`, `rank-bm25`, `rapidfuzz` | Extraction, graph storage, schemas, anchoring |
| `ui` extra | `nicegui`, `pyvis` | Dashboard and graph rendering |
| Dev | `import-linter` | Import-boundary checks |
| Docs | `vitepress`, `mermaid`, `vitepress-plugin-mermaid` | Static documentation site |

The core package must not import `interfaces`, `nicegui`, or `pyvis`; `lint-imports`
enforces this.

## Data handling summary

| Feature | External call |
| --- | --- |
| Demo loading, guided traces, path/neighborhood search, browsing | None |
| Ask | Question + selected evidence lines → Groq |
| Paste text → graph | Source chunks → Groq |

See [Evidence and limits](../guide/evidence-and-limits) for the full boundary table.

## Related

- [Getting started](../guide/getting-started)
- [Project layout and checks](./project-layout)
- [System overview](../architecture/)
