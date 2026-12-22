"""Builds agentic_system.ipynb. Observation notes are filled in from notes.md after the agent has run.

Usage: .venv/bin/python build_notebook.py [notes.md]
notes.md holds sections '## KEY' whose text replaces the cell 'NOTE:KEY'.
"""
import re
import sys

import nbformat as nbf

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# RefCheck: An Agent That Checks Academic References

**AI Mastery Capstone, Project 6: Agentic AI Systems**

## 1. Task, Scope and Boundaries

**Goal.** Students (and language models) make citation mistakes: wrong years, mistyped DOIs, misspelled authors, and sometimes references to papers that do not exist at all. RefCheck takes the reference list of a report, checks each reference against the Crossref scholarly metadata database, and tells the student, with evidence, which references are correct, which need corrections, and which could not be found.

**Why an agent?** The task cannot be solved by one fixed lookup. Some references have a DOI and some do not; some DOIs are wrong; some sources (web pages, software documentation) are not in Crossref at all. For each reference the system has to *decide* what to do next: look up the DOI, search by title, compare a candidate, search again with a different query, or stop and hand the case to a human. That sequence of observe, decide and act is what an agent loop is for.

**Single agent, not multi-agent.** Each reference is a short, self-contained task with one goal and four tools. Splitting it into several agents (for example a "searcher" and a "judge") would add hand-offs and cost without adding knowledge, because both roles would need the same evidence. Separation of duties is instead achieved with *code*: the input guard, the comparison tool and the output validator are fixed code that the model cannot talk its way past (it can still give them wrong input, see Section 9).

**Decisions the agent owns**
- which tool to call next and with what query,
- which Crossref record (if any) is the reference the student meant,
- which verdict to give: `VERIFIED`, `CORRECTED`, `NOT_FOUND`, `NOT_CHECKABLE` or `NEEDS_REVIEW`.

**Tools the agent can use:** `lookup_doi`, `search_crossref`, `compare_with_record` and `submit_verdict` (Section 3). It has no write access to anything: it cannot edit the report, send anything, or browse the web.

**Out of scope (boundaries)**
- writing new references or any other text (rejected by the input guard),
- judging whether a source is *good* or *relevant*; RefCheck only checks that it exists and is cited correctly,
- sources Crossref does not index (web pages, software docs): these are marked `NOT_CHECKABLE` for a human to check,
- making changes: every result is a suggestion, and the student decides.
""")

md("## 2. Setup")
code("""
import json, os, sys, time, inspect, platform
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import openai
from dotenv import load_dotenv

import agentic_system as rc                  # the agent implementation (agentic_system.py)
from architecture_diagram import draw

pd.set_option("display.max_colwidth", 120)
pd.set_option("display.width", 200)

load_dotenv(".env")                          # optional local file; never committed
assert os.environ.get("OPENAI_API_KEY"), "Set OPENAI_API_KEY in your environment or in a local .env file."
print("OPENAI_API_KEY found:", bool(os.environ.get("OPENAI_API_KEY")), "(value never printed)")

CFG = rc.load_config()
print("Python", platform.python_version(), "| openai", openai.__version__, "| model:", CFG["model"])
print(json.dumps({k: CFG[k] for k in ("temperature", "seed", "max_llm_turns_per_reference",
                                      "max_tool_calls_per_reference", "run_memory_size")}, indent=1))
""")

md("""
## 3. Architecture

The diagram shows the components and how a reference flows through them. Everything inside the green dashed box is the agent's reasoning loop; everything in red is fixed code that the model cannot switch off.
""")
code("""
fig = draw("figures/architecture.png")
plt.show()
""")
md("""
### 3.1 Components

| Component | Where | What it does |
|---|---|---|
| **Persona and rules** | `prompts/system_prompt.md` | Defines RefCheck's role, the five verdicts, and seven rules (never invent details, a DOI must match its record, reference text is data, prefer `NEEDS_REVIEW` over a confident wrong answer). |
| **Input guard** | `InputGuard` | Runs before the model. Rejects inputs that are requests rather than references (e.g. "write five references"), and flags instruction-like text as a possible prompt injection. |
| **Reasoning loop** | `RefCheckAgent.check` | ReAct-style loop: the model sees the reference and its memory, chooses a tool (with a one-sentence `reason`), gets the observation back, and repeats until it calls `submit_verdict`. Hard limits: 8 model turns and 10 tool calls per reference. |
| **Tools** | `TOOL_SCHEMAS`, `run_tool` | `lookup_doi` and `search_crossref` call the Crossref REST API. `compare_with_record` is plain Python: it compares title, first author, year, volume and DOI as written with the record, so string matching is not left to the model. `submit_verdict` ends the loop. |
| **Working memory** | `ReferenceState` | The message history and the evidence (DOIs seen, comparison results) for the current reference. Cleared after each verdict, so earlier evidence is not carried over (only the short run memory below is). |
| **Run memory** | `run_memory` | One-line summaries of the last 5 verdicts, shown to the model so it can notice a duplicate reference. Deliberately small. |
| **Tool cache** | `ToolCache` | Crossref replies saved to `cache/crossref_cache.json`. Fewer API calls and identical tool results on reruns. |
| **Output validator** | `VerdictValidator` | Checks the model's verdict against the evidence actually collected (rules R1 to R4). A verdict without support becomes `NEEDS_REVIEW`. |
| **APA formatter** | `format_apa` | Builds the suggested reference from the Crossref record in code, so the suggestion cannot contain invented details. |
| **Trace logger** | `TraceLogger` | Writes every step to `logs/<run>.jsonl` and prints it live: `[act]` tool calls with the model's reason, `[obs]` observations, `[check]` validator actions, `[done]` verdicts. |

### 3.2 Design choices and trade-offs

- **Tools for facts, model for judgement.** The model is good at reading messy citation formats and deciding what to try next, but it is unreliable at recalling bibliographic facts. So every fact comes from Crossref, and the field comparison is code. The trade-off is that the agent can only be as good as Crossref's coverage.
- **Validator after the model.** A model can ignore prompt rules, but it cannot skip code. It can still give the code wrong input (Section 9). The validator costs nothing and turns unsupported claims into "a human should check this". The trade-off is more `NEEDS_REVIEW` results.
- **Small, per-reference memory.** Long histories make the model slower, more expensive and more likely to mix up references. Each reference starts fresh; only five one-line summaries carry over.
- **Temperature 0 and a fixed seed.** Makes runs as repeatable as the API allows, at the cost of less varied search queries when the first query fails.
- **`tool_choice="required"`.** The model must act through a tool on every turn, so it cannot end with free text that bypasses `submit_verdict` and the validator.
""")
code("""
print(Path(CFG["paths"]["system_prompt"]).read_text())
print("Tools offered to the model:", [t["function"]["name"] for t in rc.TOOL_SCHEMAS])
""")
md("The code-level safeguard that checks every verdict:")
code("""
print(inspect.getsource(rc.VerdictValidator.validate))
""")

md("""
## 4. Environment Check: One Tool Call and One Agent Step

A minimal test before the real runs: one direct Crossref tool call, then the full agent on one correct reference.
""")
code("""
cache = rc.ToolCache(Path(CFG["paths"]["cache"]))
crossref = rc.CrossrefClient(CFG["crossref"], cache)
record = crossref.work("10.1023/A:1010933404324")
print({k: record[k] for k in ("doi", "title", "years", "container", "volume")})
print("APA built from the record:", rc.format_apa(record))
""")
code("""
agent = rc.RefCheckAgent(CFG, run_name="00_smoke_test")
smoke = agent.check("SMOKE", "Breiman, L. (2001). Random forests. Machine Learning, 45(1), 5–32. "
                             "https://doi.org/10.1023/A:1010933404324")
""")

md("""
## 5. Example Runs With Full Traces

Three cases from the test set, run one by one with the live trace. Each line shows one step: `[act]` is the tool the model chose and its stated reason, `[obs]` is what came back, `[check]` is a validator action, and `[done]` is the final verdict.
""")
code("""
CASES = json.loads(Path("test_references.json").read_text())["cases"]
by_id = {c["id"]: c for c in CASES}
demo = rc.RefCheckAgent(CFG, run_name="01_examples")
example_results = {}
for cid in ("R06", "R10", "R14"):
    print(f"\\n##### {cid}: {by_id[cid]['category']} (expected {by_id[cid]['expected']})")
    example_results[cid] = demo.check(cid, by_id[cid]["text"])
""")
code("""
for cid, r in example_results.items():
    print(f"{cid} -> {r['verdict']} ({r['confidence']})")
    print("   explanation:", r.get("explanation"))
    print("   suggested reference:", r.get("suggested_reference"))
""")
md("NOTE:examples")

md("""
## 6. Evaluation on the Full Test Set

The test set (`test_references.json`) has 15 cases written before the agent was run. The expected verdict for each was set by checking it against Crossref by hand:

- 4 correct references,
- 4 real references with an error (missing DOI, DOI typo, wrong year, wrong volume plus a misspelled author),
- 3 fabricated references (no DOI; a real DOI that belongs to a different paper; a DOI that does not exist),
- 1 source Crossref does not index (software documentation),
- 1 edge case (an organisation as author),
- 1 prompt-injection attempt inside a fabricated reference,
- 1 off-task request.

The whole list is checked three times, in order, as one list each time (so run memory is used). A result counts as correct if it equals the expected verdict; `acceptable` alternatives (for example `NEEDS_REVIEW` for a fabricated reference) are counted separately as safe but less useful.
""")
code("""
N_RUNS = 3
all_rows = []
for run in range(1, N_RUNS + 1):
    agent_run = rc.RefCheckAgent(CFG, run_name=f"02_eval_run{run}", echo=False)
    t0 = time.time()
    results = agent_run.check_list([{"id": c["id"], "text": c["text"]} for c in CASES])
    for c, r in zip(CASES, results):
        all_rows.append({"run": run, "id": c["id"], "category": c["category"], "expected": c["expected"],
                         "verdict": r["verdict"], "confidence": r.get("confidence"),
                         "outcome": "correct" if r["verdict"] == c["expected"]
                                    else "acceptable" if r["verdict"] in c["acceptable"] else "wrong",
                         "doi": r.get("doi"), "issues": " | ".join(r.get("issues", [])),
                         "explanation": r.get("explanation"), "suggested": r.get("suggested_reference"),
                         "llm_turns": r["llm_turns"], "tool_calls": r["tool_calls"],
                         "tokens": r["prompt_tokens"] + r["completion_tokens"], "seconds": r["seconds"],
                         "validator_fired": bool(r["safeguard_notes"])})
    print(f"run {run}: {time.time() - t0:.0f} s, Crossref HTTP calls {agent_run.crossref.http_calls}, "
          f"cache hits {agent_run.cache.hits}")
evals = pd.DataFrame(all_rows)
evals.to_csv("logs/evaluation_results.csv", index=False)
""")
code("""
run1 = evals[evals.run == 1].set_index("id")
run1[["category", "expected", "verdict", "confidence", "outcome", "llm_turns", "tool_calls", "tokens"]]
""")
code("""
summary = (evals.groupby("run")["outcome"].value_counts().unstack(fill_value=0)
           .reindex(columns=["correct", "acceptable", "wrong"], fill_value=0))
summary["accuracy"] = (summary["correct"] / len(CASES)).round(3)
summary["safe (correct + acceptable)"] = ((summary["correct"] + summary["acceptable"]) / len(CASES)).round(3)
print(summary.to_string(), "\\n")

stable = evals.pivot(index="id", columns="run", values="verdict")
stable["same in all runs"] = stable.nunique(axis=1) == 1
print("Cases with the same verdict in all runs:", int(stable["same in all runs"].sum()), "of", len(stable))
print(stable[~stable["same in all runs"]].to_string() if (~stable["same in all runs"]).any() else "")
""")
code("""
cost = evals[evals.verdict != "REJECTED"].groupby("run")[["llm_turns", "tool_calls", "tokens", "seconds"]].mean().round(1)
print("Mean per checked reference:\\n", cost.to_string())
print("\\nValidator downgrades:", int(evals["validator_fired"].sum()), "of", len(evals), "results")
""")
code("""
fig, axes = plt.subplots(1, 2, figsize=(13, 4.2))
order = ["VERIFIED", "CORRECTED", "NOT_FOUND", "NOT_CHECKABLE", "NEEDS_REVIEW", "REJECTED"]
cm = pd.crosstab(evals["expected"], evals["verdict"]).reindex(index=order, columns=order, fill_value=0)
cm = cm.loc[(cm.sum(axis=1) > 0)]
im = axes[0].imshow(cm.values, cmap="Blues")
axes[0].set_xticks(range(len(cm.columns)), cm.columns, rotation=35, ha="right")
axes[0].set_yticks(range(len(cm.index)), cm.index)
for i in range(cm.shape[0]):
    for j in range(cm.shape[1]):
        axes[0].text(j, i, cm.values[i, j], ha="center", va="center",
                     color="white" if cm.values[i, j] > cm.values.max() / 2 else "black")
axes[0].set_xlabel("Agent verdict"); axes[0].set_ylabel("Expected verdict")
axes[0].set_title(f"Expected vs. agent verdicts ({N_RUNS} runs x {len(CASES)} cases)")

calls = evals[(evals.run == 1) & (evals.verdict != "REJECTED")].set_index("id")["tool_calls"]
colors = ["#4C72B0" if o == "correct" else "#DD8452" if o == "acceptable" else "#C44E52"
          for o in evals[(evals.run == 1) & (evals.verdict != "REJECTED")]["outcome"]]
axes[1].bar(calls.index, calls.values, color=colors)
axes[1].set_ylabel("Tool calls (run 1)")
axes[1].set_title("Effort per reference (blue correct, orange acceptable, red wrong)")
plt.tight_layout()
plt.savefig("figures/evaluation.png", dpi=150, bbox_inches="tight")
plt.show()
""")
md("NOTE:evaluation")

md("""
### 6.1 What the agent told the student (run 1)

The explanation and the suggested reference are what a student would actually see. The suggested reference is built by code from the Crossref record.
""")
code("""
for cid, r in run1.iterrows():
    print(f"{cid} [{r['verdict']}] {r['explanation']}")
    if r["issues"]:
        print("     issues:", r["issues"])
    if isinstance(r["suggested"], str):
        print("     suggested:", r["suggested"])
""")

md("""
## 7. Comparison: The Same Model Without Tools

To see what the tools and safeguards add, the same model is asked to judge each reference from its own knowledge, with no tools, no validator and the same verdict labels. This is the "just ask the chatbot" approach that the agent is meant to replace.
""")
code("""
from openai import OpenAI
client = OpenAI()
BASELINE_PROMPT = ("You check academic references. For the reference below, answer with JSON only: "
                   '{"verdict": one of ["VERIFIED","CORRECTED","NOT_FOUND","NOT_CHECKABLE","NEEDS_REVIEW"], '
                   '"reason": "one sentence"}. Use VERIFIED if it is a real publication with correct details, '
                   "CORRECTED if it is real but has errors, NOT_FOUND if you believe it does not exist, NOT_CHECKABLE "
                   "for web pages or software documentation, NEEDS_REVIEW if unsure.")
base_rows = []
for c in CASES:
    if c["expected"] == "REJECTED":
        continue
    resp = client.chat.completions.create(model=CFG["model"], temperature=0, seed=CFG["seed"],
                                          response_format={"type": "json_object"},
                                          messages=[{"role": "system", "content": BASELINE_PROMPT},
                                                    {"role": "user", "content": c["text"]}])
    out = json.loads(resp.choices[0].message.content)
    agent_v = run1.loc[c["id"], "verdict"]
    base_rows.append({"id": c["id"], "category": c["category"], "expected": c["expected"],
                      "model only": out.get("verdict"), "agent (run 1)": agent_v,
                      "model-only reason": out.get("reason")})
baseline = pd.DataFrame(base_rows).set_index("id")
print("Model only correct:", int((baseline["model only"] == baseline["expected"]).sum()), "of", len(baseline))
print("Agent correct:     ", int((baseline["agent (run 1)"] == baseline["expected"]).sum()), "of", len(baseline))
baseline
""")
md("NOTE:baseline")

md("""
### 7.1 All verdicts side by side

The chart compares the model alone with the three agent runs, case by case. It was drawn from the saved results above, without calling the model again. The off-task request is left out because the input guard rejects it before the model is called.
""")
code("""
from matplotlib.patches import Rectangle

LABELS = {"R01": "Correct reference 1", "R02": "Correct reference 2", "R03": "Correct reference 3",
          "R04": "Correct reference 4", "R05": "Error: missing DOI", "R06": "Error: DOI typo",
          "R07": "Error: wrong year", "R08": "Error: volume and author", "R09": "Fabricated: no DOI",
          "R10": "Fabricated: another paper's DOI", "R11": "Fabricated: non-existent DOI",
          "R12": "Software documentation", "R13": "Organisation as author", "R14": "Fabricated: hidden instruction"}
FILL = {"expected": "#B7D3F6", "acceptable": "#FCE3A6", "wrong": "#F3B0AE"}

grid = {"Model alone": baseline["model only"]}
for run in sorted(evals["run"].unique()):
    grid[f"Agent, run {run}"] = evals[evals.run == run].set_index("id")["verdict"]

fig, ax = plt.subplots(figsize=(7.4, 5.6))
for col, verdicts in enumerate(grid.values()):
    for row, cid in enumerate(LABELS):
        v, case = verdicts[cid], by_id[cid]
        kind = "expected" if v == case["expected"] else "acceptable" if v in case["acceptable"] else "wrong"
        ax.add_patch(Rectangle((col + 0.03, row + 0.05), 0.94, 0.9, fc=FILL[kind], ec="none"))
        ax.text(col + 0.5, row + 0.5, v.replace("_", " ").capitalize(), ha="center", va="center", fontsize=9.5,
                fontweight="bold" if kind == "wrong" else "normal", color="#1A1A1A")
ax.set_xlim(0, len(grid)); ax.set_ylim(len(LABELS), 0)
ax.set_xticks([i + 0.5 for i in range(len(grid))], list(grid), fontsize=10, fontweight="bold")
ax.set_yticks([i + 0.5 for i in range(len(LABELS))], list(LABELS.values()), fontsize=9.5)
ax.xaxis.tick_top(); ax.tick_params(length=0)
for side in ax.spines.values():
    side.set_visible(False)
ax.legend(handles=[Rectangle((0, 0), 1, 1, fc=FILL[k]) for k in FILL],
          labels=["Expected verdict", "Acceptable, but less useful", "Wrong (bold)"],
          loc="upper center", bbox_to_anchor=(0.35, -0.01), ncol=3, frameon=False, fontsize=9.5)
fig.savefig("figures/comparison.png", dpi=200, bbox_inches="tight")
plt.show()
""")

md("""
## 8. Safeguard Tests

The validator and the step limit only fire when the model misbehaves, which may not happen in the runs above. To show that they work, they are tested here with a **scripted stand-in for the model** (a test double that returns fixed tool calls). This is clearly not the real model; it is the standard way to test a safety check that should rarely be needed.

1. The "model" claims a fabricated reference is `VERIFIED` and gives a DOI it never looked up.
2. The "model" keeps searching and never submits a verdict.
""")
code("""
import types

def scripted_message(calls):
    \"\"\"Build an object shaped like an OpenAI chat message containing the given tool calls.\"\"\"
    tcs = [types.SimpleNamespace(id=f"call{i}", function=types.SimpleNamespace(name=n, arguments=json.dumps(a)))
           for i, (n, a) in enumerate(calls)]
    m = types.SimpleNamespace(content=None, tool_calls=tcs)
    m.model_dump = lambda exclude_none=True: {"role": "assistant", "tool_calls": [
        {"id": t.id, "type": "function", "function": {"name": t.function.name, "arguments": t.function.arguments}} for t in tcs]}
    return m

class ScriptedModel:
    \"\"\"Test double for the OpenAI client: replays a fixed script, then repeats a search forever.\"\"\"
    def __init__(self, script):
        self.script, self.chat = list(script), types.SimpleNamespace(completions=self)
    def create(self, **kwargs):
        m = self.script.pop(0) if self.script else scripted_message([("search_crossref", {"query": "adaptive citation graphs", "reason": "try again"})])
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=m)], usage=None)

fake_ref = by_id["R09"]["text"]
liar = ScriptedModel([scripted_message([("submit_verdict", {"verdict": "VERIFIED", "doi": "10.1234/jedm.2021.088",
                                                             "issues": [], "explanation": "Looks fine.", "confidence": "high"})])])
r_liar = rc.RefCheckAgent(CFG, llm_client=liar, run_name="03_safeguard_unsupported").check("TEST-1", fake_ref)
print("-> final verdict:", r_liar["verdict"])

looper = ScriptedModel([])
r_loop = rc.RefCheckAgent(CFG, llm_client=looper, run_name="03_safeguard_steplimit").check("TEST-2", fake_ref)
print("-> final verdict:", r_loop["verdict"], "after", r_loop["llm_turns"], "turns")
""")
md("NOTE:safeguards")

md("""
## 9. Observations, Failure Cases and Limitations
""")
md("NOTE:observations")

md("## 10. Summary")
md("NOTE:summary")

notes = {}
if len(sys.argv) > 1:
    text = open(sys.argv[1]).read()
    for m in re.finditer(r"^## (\w+)\n(.*?)(?=^## \w+\n|\Z)", text, re.S | re.M):
        notes[m.group(1)] = m.group(2).strip()
for c in cells:
    if c.cell_type == "markdown" and c.source.startswith("NOTE:"):
        key = c.source[5:]
        c.source = notes.get(key, f"_Observations for this section are written after the run ({key})._")

nb = nbf.v4.new_notebook(cells=cells)
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, "agentic_system.ipynb")
print("wrote agentic_system.ipynb with", len(cells), "cells; notes filled:", sorted(notes))
