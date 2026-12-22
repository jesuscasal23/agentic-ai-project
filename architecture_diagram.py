"""Draws the RefCheck architecture diagram (figures/architecture.png) with matplotlib."""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

COLORS = {"io": "#E8EEF7", "code": "#FCE8E6", "llm": "#E6F4EA", "tool": "#FEF7E0", "mem": "#F3E8FD", "ext": "#EEEEEE"}


def box(ax, x, y, w, h, title, lines=(), kind="io"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.08",
                                fc=COLORS[kind], ec="#555555", lw=1.1))
    top = y + h / 2 + 0.12 * len(lines)
    ax.text(x + w / 2, top, title, ha="center", va="center", fontsize=10.5, fontweight="bold")
    for i, line in enumerate(lines):
        ax.text(x + w / 2, top - 0.25 * (i + 1), line, ha="center", va="center", fontsize=9.5)


def arrow(ax, pts, text="", tpos=None, style="-|>", color="#333333", ha="left"):
    """Straight or right-angled connector through the given points."""
    for a, b in zip(pts[:-2], pts[1:-1]):
        ax.plot([a[0], b[0]], [a[1], b[1]], color=color, lw=1.4, solid_capstyle="round")
    ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle=style, mutation_scale=13, color=color, lw=1.4,
                                 shrinkA=0, shrinkB=0))
    if text:
        ax.text(*tpos, text, fontsize=9.5, ha=ha, va="center", color=color)


def draw(path_out="figures/architecture.png"):
    fig, ax = plt.subplots(figsize=(7.4, 7.4))
    ax.set_xlim(0, 7.4); ax.set_ylim(0, 7.4); ax.axis("off")

    # Main path, top to bottom
    box(ax, 1.0, 6.75, 3.2, 0.6, "Student's reference", ["one at a time"], "io")
    box(ax, 1.0, 5.6, 3.2, 0.8, "Input guard (code)", ["rejects off-task requests,", "flags hidden instructions"], "code")
    ax.add_patch(FancyBboxPatch((0.75, 2.45), 3.7, 2.75, boxstyle="round,pad=0,rounding_size=0.1",
                                fc="#FAFAFA", ec="#2E7D32", lw=1.6, ls="--"))
    ax.text(2.6, 5.03, "Reasoning loop (at most 8 turns)", ha="center", va="center", fontsize=9.5,
            color="#2E7D32", fontweight="bold")
    box(ax, 1.0, 4.0, 3.2, 0.8, "Language model", ["chooses the next tool", "and gives a reason"], "llm")
    box(ax, 1.0, 2.6, 3.2, 0.8, "Tools (code)", ["look up, search, compare,", "submit verdict"], "tool")
    box(ax, 1.0, 1.3, 3.2, 0.8, "Output validator (code)", ["no evidence for the verdict:", "needs review"], "code")
    box(ax, 1.0, 0.1, 3.2, 0.8, "Verdict and evidence", ["the student decides", "what to change"], "io")

    # Supporting parts on the right
    box(ax, 5.1, 5.15, 2.2, 0.8, "Role and rules", ["system prompt", "and settings"], "ext")
    box(ax, 5.1, 4.0, 2.2, 0.8, "Memory", ["current reference,", "last five verdicts"], "mem")
    box(ax, 5.1, 2.6, 2.2, 0.8, "Crossref", ["public database,", "replies are saved"], "ext")
    box(ax, 5.1, 0.7, 2.2, 0.8, "Log", ["records every step", "and its reason"], "ext")

    # Flows
    arrow(ax, [(2.6, 6.75), (2.6, 6.4)])
    arrow(ax, [(2.6, 5.6), (2.6, 5.2)], "allowed", (2.7, 5.4))
    arrow(ax, [(2.0, 4.0), (2.0, 3.4)], "tool call", (1.9, 3.7), ha="right")
    arrow(ax, [(3.2, 3.4), (3.2, 4.0)], "result", (3.3, 3.7))
    arrow(ax, [(2.6, 2.6), (2.6, 2.1)], "verdict", (2.7, 2.28))
    arrow(ax, [(2.6, 1.3), (2.6, 0.9)])
    arrow(ax, [(1.0, 6.0), (0.4, 6.0), (0.4, 0.5), (1.0, 0.5)], color="#C62828")
    ax.text(0.22, 3.3, "rejected: the model is never called", fontsize=9.5, color="#C62828", rotation=90,
            ha="center", va="center")
    arrow(ax, [(5.1, 5.55), (4.75, 5.55), (4.75, 4.6), (4.2, 4.6)], color="#777777")
    arrow(ax, [(5.1, 4.25), (4.2, 4.25)], style="<|-|>", color="#7B1FA2")
    arrow(ax, [(5.1, 3.0), (4.2, 3.0)], style="<|-|>")

    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(path_out, dpi=200, bbox_inches="tight", pad_inches=0.05)
    return fig


if __name__ == "__main__":
    draw()
