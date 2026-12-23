"""Assemble public/traceline-submission.zip: repo minus tests, build scripts, dotfiles."""
import re
import tempfile
import zipfile
from pathlib import Path

from build_docs import build_all

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "public" / "traceline-submission.zip"

SKIP_DIRS = {".git", ".report", "tests", "node_modules", "__pycache__", ".pytest_cache",
             "dist", "build", ".venv", ".mypy_cache", ".ruff_cache"}
SKIP_FILES = {"LICENSE", "traceline-submission.zip", "README.md"}
SKIP_SUFFIXES = {".pyc", ".mdx"}
SKIP_NAMES = {"meta.ts", "blume.config.ts", "package.json"}
SKIP_PATHS = {"public/traceline-report.docx"}

DOCS_SECTION = """## Documentation

Three DOCX volumes in [`docs/`](docs), written from the source:

- [`docs/1-guide.docx`](docs/1-guide.docx): what Traceline is, getting started, the demo case,
  how it works, evidence and limits.
- [`docs/2-architecture.docx`](docs/2-architecture.docx): system overview, graph model, search
  and anchoring, the dashboard.
- [`docs/3-reference.docx`](docs/3-reference.docx): engine API, schemas, configuration, project
  layout.

"""


def zip_readme(text):
    text = text.replace(
        "- **Blume** (MIT, zero-config, Astro-based) for the documentation site in `docs/`, with\n"
        "  local search, dark mode, Mermaid diagrams, and built-in PDF/EPUB export.\n",
        "- **DOCX documentation** in `docs/`: a guide, an architecture volume and a reference\n"
        "  volume, generated from the same sources as the report.\n",
    )
    start = text.index("## Documentation")
    end = text.index("Alongside the site,")
    text = text[:start] + DOCS_SECTION + text[end:]
    text = text.replace("Alongside the site, the repository ships", "The repository also ships")
    text = text.replace("[`public/traceline-report.docx`](public/traceline-report.docx)",
                        "[`traceline-report.docx`](traceline-report.docx)")
    text = text.replace(
        "cp .env.example .env            # then set GROQ_API_KEY (needed only for Ask and pasted-text ingestion)",
        "# create .env at the repo root with GROQ_API_KEY=... (needed only for Ask and pasted-text ingestion)")
    return text


def repo_files():
    for path in sorted(ROOT.rglob("*")):
        rel = path.relative_to(ROOT)
        parts = rel.parts
        if any(part in SKIP_DIRS for part in parts):
            continue
        if any(part.startswith(".") for part in parts):
            continue
        if not path.is_file():
            continue
        if path.name in SKIP_FILES or path.name in SKIP_NAMES:
            continue
        if str(rel).replace("\\", "/") in SKIP_PATHS:
            continue
        if path.suffix in SKIP_SUFFIXES:
            continue
        yield rel


def main():
    temp = Path(tempfile.mkdtemp(prefix="docs-"))
    docs = build_all(temp / "docs")

    readme = zip_readme((ROOT / "README.md").read_text())
    assert "blume" not in readme.lower()

    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for rel in repo_files():
            z.write(ROOT / rel, f"traceline/{rel}")
        for doc in docs:
            z.write(doc, f"traceline/docs/{doc.name}")
        z.write(ROOT / "public" / "traceline-report.docx", "traceline/traceline-report.docx")
        z.writestr("traceline/README.md", readme)

    with zipfile.ZipFile(OUT) as z:
        names = z.namelist()
    print(OUT, OUT.stat().st_size // 1024, "KB", len(names), "files")
    for name in names:
        print(" ", name)


if __name__ == "__main__":
    main()
