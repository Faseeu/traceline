from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(__file__).resolve().parent / "figs"
OUT.mkdir(exist_ok=True)

INK = "#1A1A1A"
MUTED = "#5B6670"
TEAL = "#0F4C4C"
TEAL_L = "#E6F0EF"
AMBER = "#B45309"
AMBER_L = "#FBF1E4"


def box(ax, x, y, w, h, title, sub="", fc="#FFFFFF", ec=TEAL):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.012",
                                linewidth=0.9, edgecolor=ec, facecolor=fc))
    ax.text(x + w / 2, y + h / 2 + (0.022 if sub else 0), title, ha="center", va="center",
            fontsize=7.4, color=INK, weight="medium")
    if sub:
        ax.text(x + w / 2, y + h / 2 - 0.030, sub, ha="center", va="center",
                fontsize=5.7, color=MUTED)


def arrow(ax, x1, y1, x2, y2, color=MUTED, ls="-"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=7,
                                 linewidth=0.8, color=color, linestyle=ls))


def flow():
    fig, ax = plt.subplots(figsize=(7.4, 2.55), dpi=280)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.012, 0.94, "INGESTION", fontsize=6.4, color=TEAL, weight="bold")
    ax.plot([0.012, 0.16], [0.915, 0.915], color=TEAL, lw=0.7)
    y = 0.77
    box(ax, 0.012, y, 0.13, 0.11, "Text", "notes, reports")
    box(ax, 0.175, y, 0.14, 0.11, "Chunks", "≤ 700 chars")
    box(ax, 0.348, y, 0.16, 0.11, "Model", "JSON triples")
    box(ax, 0.541, y, 0.16, 0.11, "Quote check", "is it in the chunk?")
    box(ax, 0.734, y, 0.15, 0.11, "Graph", "nodes, edges", fc=TEAL_L)
    for x1, x2 in ((0.142, 0.173), (0.315, 0.346), (0.508, 0.539), (0.701, 0.732)):
        arrow(ax, x1, y + 0.055, x2, y + 0.055)

    ax.text(0.012, 0.56, "QUESTION TIME", fontsize=6.4, color=TEAL, weight="bold")
    ax.plot([0.012, 0.16], [0.535, 0.535], color=TEAL, lw=0.7)
    y2 = 0.37
    box(ax, 0.012, y2, 0.14, 0.12, "Question", "free text")
    box(ax, 0.185, y2, 0.16, 0.12, "Anchors", "BM25 + fuzzy")
    box(ax, 0.378, y2, 0.14, 0.12, "Router", "path or neighbours")
    box(ax, 0.551, y2, 0.15, 0.12, "Search", "UCS or BFS")
    box(ax, 0.734, y2, 0.15, 0.12, "Evidence", "edges + quotes", fc=AMBER_L, ec=AMBER)
    for x1, x2 in ((0.152, 0.183), (0.345, 0.376), (0.518, 0.549), (0.701, 0.732)):
        arrow(ax, x1, y2 + 0.06, x2, y2 + 0.06)

    ax.text(0.012, 0.24, "Evidence goes into the answer draft. A checker, not the model, decides whether it ships.",
            fontsize=6.2, color=MUTED)
    ax.text(0.012, 0.025, "The demo graph, five guided traces and path search all run offline. Only the model calls need a key.",
            fontsize=6.2, color=MUTED)
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(str(OUT / "flow.png"), facecolor="white")
    plt.close(fig)


def loop():
    fig, ax = plt.subplots(figsize=(7.2, 1.9), dpi=280)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    y = 0.40
    box(ax, 0.02, y, 0.16, 0.30, "Collect facts", "≤ 30 edges")
    box(ax, 0.22, y, 0.16, 0.30, "Model draft", "cites [e2]")
    box(ax, 0.42, y, 0.19, 0.30, "Check", "ids + quotes")
    box(ax, 0.65, y, 0.15, 0.30, "Verified", "pass", fc=TEAL_L)
    arrow(ax, 0.181, 0.55, 0.219, 0.55)
    arrow(ax, 0.381, 0.55, 0.419, 0.55)
    arrow(ax, 0.611, 0.55, 0.649, 0.55)
    box(ax, 0.22, 0.04, 0.39, 0.22, "Widen the search: hops + 1, up to 3 rounds", "", fc=AMBER_L, ec=AMBER)
    arrow(ax, 0.515, 0.39, 0.455, 0.27, color=AMBER, ls=(0, (3, 2)))
    ax.add_patch(FancyArrowPatch((0.218, 0.15), (0.095, 0.395), arrowstyle="-|>",
                                 mutation_scale=7, linewidth=0.8, color=AMBER,
                                 linestyle=(0, (3, 2)), connectionstyle="arc3,rad=0.28"))
    ax.text(0.105, 0.255, "retry", fontsize=5.8, color=AMBER)
    ax.text(0.03, 0.12, "No evidence at all:\n\u201cI can\u2019t tell from the graph.\u201d", fontsize=6.2, color=MUTED)
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(str(OUT / "loop.png"), facecolor="white")
    plt.close(fig)


flow()
loop()
print("figures written")
