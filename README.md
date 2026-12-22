# RefCheck: An Agent That Checks Academic References

Project 6 of the AI Mastery Capstone (Agentic AI Systems). RefCheck is a single tool-using agent that checks each reference in a reference list against the Crossref scholarly metadata database. For each one it returns `VERIFIED`, `CORRECTED`, `NOT_FOUND`, `NOT_CHECKABLE` or `NEEDS_REVIEW`, with its evidence and a step-by-step trace. An OpenAI chat model (gpt-4o-mini) plans each step in a ReAct-style loop. Code-level safeguards check its input and its verdict: an input guard, an output validator, step limits, and reference suggestions built by code.

## Files

- `agentic_system.py`: the agent (tools, memory, input guard, reasoning loop, output validator, trace logger)
- `agentic_system.ipynb`: task and scope, architecture, example runs, evaluation, comparison with the model alone, safeguard tests, summary
- `prompts/system_prompt.md`: persona and rules given to the model
- `config.json`: model, temperature, seed, step limits, matching thresholds, Crossref settings
- `test_references.json`: the 15 evaluation cases with expected verdicts
- `architecture_diagram.py` → `figures/architecture.png`: the architecture diagram (`figures/comparison.png` and `figures/evaluation.png` are drawn in the notebook)
- `module_summary.pdf` / `.docx`: the Agentic AI System Design Report (APA 7). `report/` holds its text, the course APA 7 template, and the build script, which fills the template and exports the PDF with Pages on macOS (`.venv/bin/python report/apa_report.py .`)
- `logs/`: JSON-lines traces of every run used in the report, plus `evaluation_results.csv`
- `cache/crossref_cache.json`: saved Crossref replies (public metadata only)
- `build_notebook.py` + `notes.md`: regenerate the notebook's cells. The observation notes in `notes.md` describe the runs saved in `logs/`.
- `requirements.txt`: exact package versions (`pip freeze`)

## External services

- **OpenAI API** (chat completions with function calling). This needs your own key in the `OPENAI_API_KEY` environment variable. The key is never stored in code, config or outputs.
- **Crossref REST API** (https://api.crossref.org). Public, no key needed. You can optionally set `CROSSREF_MAILTO` to join Crossref's "polite" pool.

## How to run

```bash
python3.15 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env        # then put your key after OPENAI_API_KEY= (.env is git-ignored)
.venv/bin/jupyter notebook agentic_system.ipynb
```

Then choose **Kernel → Restart Kernel and Run All Cells**. A full run takes about eight minutes and uses roughly 0.35 million tokens, a few cents with gpt-4o-mini. To check a single reference from the command line:

```bash
.venv/bin/python agentic_system.py "Breiman, L. (2001). Random forests. Machine Learning, 45(1), 5–32."
```

Because the model is called again on every run, a rerun can differ slightly from the saved outputs and logs.
