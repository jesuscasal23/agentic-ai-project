"""Draws the RefCheck architecture diagram (figures/architecture.png) with matplotlib."""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

COLORS = {"io": "#E8EEF7", "guard": "#FCE8E6", "llm": "#E6F4EA", "tool": "#FEF7E0", "mem": "#F3E8FD",
          "ext": "#EEEEEE", "log": "#FFFFFF"}


def box(ax, x, y, w, h, title, lines=(), kind="io", dashed=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=COLORS[kind], ec="#555555", lw=1.2, ls="--" if dashed else "-"))
    ax.text(x + w / 2, y + h - 0.17, title, ha="center", va="top", fontsize=10.5, fontweight="bold")
    for i, line in enumerate(lines):
        ax.text(x + w / 2, y + h - 0.47 - i * 0.24, line, ha="center", va="top", fontsize=8.6)


def arrow(ax, a, b, text="", style="-|>", color="#333333", rad=0.0, dashed=False, tx=0, ty=0):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=13, color=color, lw=1.3,
                                 connectionstyle=f"arc3,rad={rad}", ls="--" if dashed else "-"))
    if text:
        ax.text((a[0] + b[0]) / 2 + tx, (a[1] + b[1]) / 2 + ty, text, fontsize=8, ha="center", va="center",
                color=color, bbox=dict(fc="white", ec="none", pad=0.6))


def path(ax, pts, color="#333333", text="", tpos=None, dashed=False):
    """Orthogonal connector through the given points, with an arrow head at the end."""
    xs, ys = zip(*pts)
    ax.plot(xs[:-1] + (xs[-1],), ys[:-1] + (ys[-1],), color=color, lw=1.3, ls="--" if dashed else "-")
    ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=13, color=color, lw=1.3))
    if text:
        ax.text(*tpos, text, fontsize=8, ha="center", va="center", color=color, bbox=dict(fc="white", ec="none", pad=0.6))


def draw(path_out="figures/architecture.png"):
    fig, ax = plt.subplots(figsize=(13, 9))
    ax.set_xlim(0, 13); ax.set_ylim(0, 9); ax.axis("off")

    # Left column
    box(ax, 0.2, 7.0, 2.6, 1.3, "Student input", ["one reference at a time", "(list from a report)"], "io")
    box(ax, 0.2, 4.6, 2.6, 1.9, "Input guard (code)", ["rejects off-task requests", "flags prompt-injection text", "wraps input as untrusted", "data"], "guard")
    box(ax, 0.2, 2.55, 2.6, 1.6, "Config + prompt", ["config.json: model, limits,", "match thresholds", "system_prompt.md: persona"], "ext")

    # Reasoning loop
    ax.add_patch(FancyBboxPatch((3.35, 2.55), 5.0, 5.75, boxstyle="round,pad=0.02,rounding_size=0.1",
                                fc="#FAFAFA", ec="#2E7D32", lw=1.6, ls="--"))
    ax.text(5.85, 8.12, "ReAct-style reasoning loop (max 8 model turns / 10 tool calls)", ha="center",
            fontsize=9.5, color="#2E7D32", fontweight="bold")
    box(ax, 3.7, 5.9, 4.3, 1.75, "LLM: RefCheck persona", ["OpenAI chat model with function calling", "reads reference + memory, plans next step,",
                                                          "chooses a tool and states a reason"], "llm")
    box(ax, 3.7, 2.8, 4.3, 2.55, "Tools", ["lookup_doi(doi)  ->  Crossref record", "search_crossref(query)  ->  5 candidates",
                                          "compare_with_record(...)  ->  field check", "      (deterministic code, no LLM)",
                                          "submit_verdict(...)  ->  ends the loop"], "tool")
    arrow(ax, (5.2, 5.9), (5.2, 5.35), "tool call + reason", tx=-0.95)
    arrow(ax, (6.5, 5.35), (6.5, 5.9), "observation", tx=0.75)

    # Memory under the loop
    box(ax, 3.35, 0.25, 2.4, 1.95, "Working memory", ["messages + evidence", "(DOIs seen, comparisons)", "for the current reference;", "cleared after each verdict"], "mem")
    box(ax, 5.95, 0.25, 2.4, 1.95, "Run memory", ["last 5 verdicts as", "one-line summaries,", "shown to the LLM", "(spot duplicates)"], "mem")
    arrow(ax, (4.55, 2.2), (4.55, 2.55), style="<|-|>", color="#7B1FA2")
    arrow(ax, (7.15, 2.2), (7.15, 2.55), style="<|-|>", color="#7B1FA2")

    # Right column
    box(ax, 9.0, 7.6, 3.8, 1.15, "Verdict + evidence to student", ["APA suggestion built by code from the record;", "the student decides what to change"], "io")
    box(ax, 9.0, 5.35, 3.8, 2.0, "Output validator (code)", ["R1 DOI must come from a tool", "R2 verdict must match comparison",
                                                            "R3 NOT_FOUND needs a search", "R4 adds injection flag; break -> NEEDS_REVIEW"], "guard")
    box(ax, 9.0, 3.9, 3.8, 1.2, "Crossref REST API", ["external: public scholarly metadata", "(timeouts, 2 retries)"], "ext")
    box(ax, 9.0, 2.45, 3.8, 1.2, "Tool cache (disk)", ["cache/crossref_cache.json", "saved replies: fewer calls, stable reruns"], "mem")
    box(ax, 9.0, 0.25, 3.8, 1.95, "Trace logger", ["logs/<run>.jsonl: guard result, each", "tool call + reason, observation,",
                                                  "validator action, verdict, tokens, time"], "log", dashed=True)

    # Flows
    arrow(ax, (1.5, 7.0), (1.5, 6.5))
    arrow(ax, (2.8, 5.9), (3.7, 6.5), "allowed", ty=0.17, tx=-0.12)
    path(ax, [(2.8, 6.3), (3.05, 6.3), (3.05, 8.6), (8.8, 8.6), (8.8, 8.2), (9.0, 8.2)], color="#C62828")
    ax.text(6.2, 8.6, "rejected input -> verdict REJECTED (the model is never called)", fontsize=8, color="#C62828",
            ha="center", va="center", bbox=dict(fc="white", ec="none", pad=0.6))
    path(ax, [(2.8, 3.35), (3.2, 3.35), (3.2, 6.1), (3.7, 6.1)], color="#777777", dashed=True)
    arrow(ax, (8.0, 4.65), (9.0, 4.65), "query", ty=0.18)
    arrow(ax, (9.0, 4.2), (8.0, 4.2), "record", ty=-0.18)
    arrow(ax, (10.9, 3.9), (10.9, 3.65), style="<|-|>", color="#7B1FA2")
    path(ax, [(8.0, 3.1), (8.65, 3.1), (8.65, 6.35), (9.0, 6.35)], text="submit_verdict", tpos=(8.65, 5.75))
    arrow(ax, (10.9, 7.35), (10.9, 7.6))
    path(ax, [(8.35, 1.25), (9.0, 1.25)], color="#777777", dashed=True)
    ax.text(8.68, 1.5, "all steps", fontsize=7.5, color="#777777", ha="center")

    plt.tight_layout()
    fig.savefig(path_out, dpi=160, bbox_inches="tight")
    return fig


if __name__ == "__main__":
    draw()
