"""A tiny block builder so the report modules read like prose."""

from pathlib import Path

FIG = Path(__file__).resolve().parent / "figs"


class Section:
    def __init__(self):
        self.blocks = []

    def h1(self, t):
        self.blocks.append(("h1", t))

    def h2(self, t):
        self.blocks.append(("h2", t))

    def p(self, t):
        self.blocks.append(("p", t))

    def lead(self, t):
        self.blocks.append(("lead", t))

    def bullets(self, items):
        self.blocks.append(("bullets", items))

    def numbered(self, items):
        self.blocks.append(("numbered", items))

    def quote(self, t):
        self.blocks.append(("quote", t))

    def note(self, label, t):
        self.blocks.append(("note", label, t))

    def fig(self, path, caption):
        self.blocks.append(("fig", path, caption))

    def table(self, head, rows, widths):
        self.blocks.append(("table", head, rows, widths))

    def pagebreak(self):
        self.blocks.append(("pagebreak",))


def start():
    s = Section()
    names = ("h1", "h2", "p", "lead", "bullets", "numbered", "quote", "note", "fig", "table", "pagebreak")
    return s, [getattr(s, n) for n in names]
