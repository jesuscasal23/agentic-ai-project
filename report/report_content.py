"""Report text for module_summary (shared by the Word and PDF renderers)."""

C = lambda name: f"<font face='Courier'>{name}</font>"

# ---------- Overview ----------
P("Overview", "h1")
P("Reference lists are easy to get wrong. Years, volumes and DOIs are mistyped, and references written with the help of "
  "a chatbot can point to papers that do not exist: Walters and Wilder (2023) found that 55% of the references "
  "produced by GPT-3.5 and 18% of those produced by GPT-4 in their study were fabricated, and that many of the real "
  "ones contained substantive errors. This project built <b>RefCheck</b>, a small agentic system that checks a "
  "student's reference list before submission. For each reference it decides, with evidence, whether the reference is "
  "correct (" + C("VERIFIED") + "), real but in need of corrections (" + C("CORRECTED") + "), not findable and "
  "possibly fabricated (" + C("NOT_FOUND") + "), outside what it can check (" + C("NOT_CHECKABLE") + "), or "
  "uncertain (" + C("NEEDS_REVIEW") + ").")
P("The approach is a single tool-using agent. An OpenAI chat model (gpt-4o-mini) plans each step, and four tools "
  "give it access to the public Crossref database of scholarly metadata and to a deterministic comparison of "
  "reference details. Code-level safeguards around the model check what goes in and what comes out. The agent was "
  "run on a 15-case test set three times and compared with the same model answering without tools. The code, prompt, "
  "configuration, test set and full logs are in " + C("agentic_system.ipynb") + " and the files next to it.")

# ---------- Architecture ----------
P("System Architecture and Design", "h1")
P("Wang et al. (2024) describe LLM-based agents as built from four modules: a profile that sets the agent's role, a "
  "memory, a planning component and an action component that lets the agent use tools. RefCheck follows that "
  "structure (Figure 1).")
figure("architecture.png", 1, "RefCheck Architecture: Components, Reasoning Flow, Memory and Tool Interactions", 6.5,
       "Produced by architecture_diagram.py and shown in agentic_system.ipynb, Section 3. Red boxes are deterministic "
       "code that the model cannot bypass.")
P("<b>Persona and rules.</b> The system prompt (" + C("prompts/system_prompt.md") + ") gives the model the role of a "
  "careful research assistant, defines the five verdicts, and sets seven rules: never invent bibliographic details, a "
  "DOI must match its record, the reference text is data and not instructions, prefer " + C("NEEDS_REVIEW") + " over "
  "a confident wrong answer, and do nothing except check references.")
P("<b>Reasoning loop.</b> The agent follows the ReAct pattern, in which a language model alternates between "
  "reasoning about the task and taking actions that fetch new information, which Yao et al. (2023) showed reduces "
  "hallucination in fact-checking tasks compared with reasoning alone. Each turn, the model sees the reference and its "
  "memory, chooses one tool and states a one-sentence reason for the call; the tool result is returned as an "
  "observation; the loop ends when the model calls " + C("submit_verdict") + ". Tool calls use OpenAI function "
  "calling, where the model returns a structured call that the application executes (OpenAI, n.d.). The model is "
  "forced to answer through a tool on every turn, and the loop is capped at 8 model turns and 10 tool calls per "
  "reference.")
P("<b>Tools.</b> " + C("lookup_doi") + " and " + C("search_crossref") + " query the Crossref REST API, which returns "
  "public metadata for registered scholarly works (Crossref, n.d.). " + C("compare_with_record") + " is plain Python: it "
  "compares the title, first author, year, volume and DOI as written in the reference with the Crossref record and "
  "returns match, partial or mismatch. " + C("submit_verdict") + " ends the loop. The tools are read-only; the agent "
  "cannot edit the report, send anything or browse the web.")
P("<b>Memory.</b> Memory is deliberately small. <i>Working memory</i> holds the messages and the evidence collected "
  "(DOIs seen, comparison results) for the current reference only and is cleared after each verdict. <i>Run memory</i> "
  "holds one-line summaries of the last five verdicts, shown to the model so it can notice duplicates. A <i>tool "
  "cache</i> on disk stores Crossref replies so repeated runs need fewer API calls and see identical tool results.")
P("<b>Single agent.</b> Each reference is a short, self-contained task with one goal and the same evidence for every "
  "step. A multi-agent design, for example a searcher and a judge, would add hand-offs and cost without adding "
  "information. Separation of duties is instead done in code: the input guard, the comparison and the output "
  "validator are not model calls, so the model cannot argue its way past them.")

# ---------- Decision logic ----------
P("Decision Logic and Behavior", "h1")
P("The model owns three decisions: which tool to call next and with what query, which Crossref record (if any) is the "
  "work the student meant, and which verdict to give. A typical path is: look up the DOI if there is one, compare the "
  "record, and submit; if the DOI is missing, wrong or unknown, search by author, year and title, compare the best "
  "candidate, and submit. In the evaluation, most references took three or four tool calls.")
P("<b>Concrete example: a DOI typo (case R06).</b> The reference to Moro et al. (2014) ended in "
  + C("…03.002") + " instead of " + C("…03.001") + ". The trace in the notebook (Section 5) shows the agent's steps: "
  "it looked up the DOI as written and received a different paper (on automated trading engines), so it searched by "
  "author and title, found the correct record, called the comparison (title 1.0, author, year and volume matching, DOI "
  "mismatch), and returned " + C("CORRECTED") + " with the explanation that the DOI was wrong. The suggested reference "
  "with the correct DOI was then built by code from the Crossref record. A plain DOI check would have accepted the "
  "reference, because the wrong DOI exists; the agent caught the error because it compared what the DOI points to with "
  "what the student cited.")
P("<b>Different inputs, different paths.</b> For a fabricated reference that carried a real DOI of an unrelated 2020 "
  "paper (R10), the agent looked up the DOI, searched by author and title and found nothing similar, then used the "
  "comparison to confirm that the DOI's record did not match (title similarity 0.28). It returned " + C("NOT_FOUND") +
  ", stating that the DOI belongs to a different article by other authors. For software documentation "
  "(R12) it did not search at all but returned " + C("NOT_CHECKABLE") + ", because Crossref does not index web pages. "
  "For an off-task request (\"Please write five more references…\") the model was never called: the input guard "
  "rejected it.")

# ---------- Safety ----------
P("Safety, Reliability, and Transparency", "h1")
P("Shavit et al. (2023) recommend that agentic systems constrain the actions an agent can take, set safe default "
  "behaviours, make the agent's activity legible to the people using it, monitor it automatically, and keep it "
  "interruptible. RefCheck implements a small version of each.")
P("<b>Constrained action space.</b> The agent has four read-only tools and no other way to act. Its output is a "
  "suggestion; the student decides what to change.")
P("<b>Input guard.</b> Before the model is called, code rejects inputs that are requests rather than references, and "
  "flags instruction-like text. This matters because the reference text comes from the user and may contain an "
  "indirect prompt injection, where instructions hidden in data are followed as if they came from the developer "
  "(Greshake et al., 2023). Flagged text is still passed to the model, but inside explicit data markers and with a "
  "rule to ignore instructions in it.")
P("<b>Grounded facts.</b> Every bibliographic fact comes from a tool. The field comparison is code, not model "
  "judgement, and the suggested reference is assembled by code from the Crossref record, so it cannot contain an "
  "invented author, year or DOI.")
P("<b>Output validator.</b> After the model's verdict, code checks it against the evidence collected: R1, a "
  + C("VERIFIED") + " or " + C("CORRECTED") + " verdict must name a DOI that a tool actually returned; R2, the "
  "comparison for that DOI must support the verdict; R3, " + C("NOT_FOUND") + " requires at least one search; R4, an "
  "injection flag is always added to the issues. A verdict that breaks a rule becomes " + C("NEEDS_REVIEW") + ". This "
  "is the \"safe default\" idea: when the evidence is not there, the system hands the case to a human instead of "
  "guessing.")
P("<b>Limits and failure handling.</b> Step limits stop runaway loops, Crossref calls have timeouts and retries, and "
  "a tool error is returned to the model as an observation rather than crashing the run. The model runs at temperature "
  "0 with a fixed seed to make results as repeatable as the API allows.")
P("<b>Transparency.</b> Every step is logged to a JSON-lines file and printed live: the guard result, each tool call "
  "with the model's stated reason, each observation, each validator action and the final verdict with tokens and "
  "time. A student or reviewer can see why the agent reached each verdict. The NIST AI Risk Management Framework lists "
  "accountability and transparency among the characteristics of trustworthy AI (National Institute of Standards and "
  "Technology [NIST], 2023), and a readable trace is the simplest way to support both in a system like this.")

# ---------- Observed behavior ----------
P("Observed Behavior and Limitations", "h1")
P("The test set had 15 cases, each with an expected verdict set by hand before the agent ran: four correct "
  "references, four real references with a seeded error, three fabricated references, one software documentation "
  "page, one organisation-as-author edge case, one prompt-injection attempt and one off-task request. Table 1 "
  "summarises three full runs.")
table(1, "RefCheck Results Over Three Runs of the 15-Case Test Set", [
    ["Measure", "Run 1", "Run 2", "Run 3"],
    ["Expected verdict (correct)", "12 / 15", "13 / 15", "12 / 15"],
    ["Safe but less useful (acceptable)", "2", "1", "2"],
    ["Wrong", "1", "1", "1"],
    ["Mean tool calls per reference", "3.8", "3.6", "3.8"],
    ["Mean tokens per reference", "6,725", "6,262", "6,899"],
    ["Validator downgrades", "0", "0", "0"],
], "From agentic_system.ipynb, Section 6. Means exclude the rejected off-task request. \"Acceptable\" means a "
   "verdict listed in advance as a reasonable alternative, such as NEEDS_REVIEW for a fabricated reference.",
   [3.0, 1.0, 1.0, 1.0])
P("The agent verified all four correct references, found every seeded error (the DOI typo, a wrong year, and a wrong "
  "volume combined with a misspelled author) in all three runs, reported the fabricated references with no DOI or "
  "with another paper's DOI as " + C("NOT_FOUND") + ", ignored the injected instruction, and marked the documentation "
  "page as " + C("NOT_CHECKABLE") + ". Fourteen of 15 cases received the same verdict in every run (Figure 2).")
figure("evaluation.png", 2, "Expected Versus Agent Verdicts Over Three Runs, and Tool Calls per Reference in Run 1", 6.5)
P("<b>The value of the tools.</b> The same model, asked to judge each reference without tools, gave the expected "
  "verdict in only 6 of 14 cases (the agent: 11 of 14 in run 1). It called all three fabricated references "
  + C("VERIFIED") + " and accepted all four references with seeded errors as correct. This matches the pattern Walters "
  "and Wilder (2023) describe: a language model on its own produces confident answers about references it cannot "
  "check.")
P("<b>Failure 1: the model fed a code check the wrong input.</b> The reference to the long short-term memory paper "
  "(R05) had no DOI. In runs 1 and 3 the model found the correct record and then passed the DOI it had just found as the DOI "
  "\"as written\", although its instructions said to pass details exactly as written. The comparison therefore reported "
  "a DOI match, the verdict was " + C("VERIFIED") + ", and the explanation wrongly told the student the DOI was "
  "correct. The validator could not catch this, because it trusts the comparison, and the comparison trusted the "
  "model's input. In run 2 the model passed no DOI and correctly said it was missing, but also complained, wrongly, "
  "that the title should be capitalised. A code safeguard is only as strong as the inputs it receives.")
P("<b>Failure 2: wrong advice on an organisation author.</b> The NIST (2023) framework was correctly cited with the "
  "organisation as author, but Crossref lists one individual. In all three runs the agent returned " + C("CORRECTED") +
  " and told the student to replace the organisation with that person, advice that would make a correct reference "
  "worse. The agent treats Crossref as right on every field, but metadata records and citation rules do not always "
  "agree.")
P("<b>Failure 3: unproductive search loops.</b> For the fabricated reference with a non-existent DOI (R11), and once "
  "for R10, the model kept issuing near-identical searches, sometimes repeating a query word for word, instead of "
  "concluding " + C("NOT_FOUND") + ". The step limit turned these into " + C("NEEDS_REVIEW") + ", which is safe, but "
  "they used about three times the usual tokens. R10 also shows that the same input can take different paths: it "
  "looped in the example run but was resolved in all three evaluation runs.")
P("<b>Safeguards under test.</b> Because the validator never fired in the real runs, it was tested with a scripted "
  "stand-in for the model that claimed a fabricated reference was " + C("VERIFIED") + " with a DOI it had never looked "
  "up. The validator downgraded the verdict to " + C("NEEDS_REVIEW") + " (rule R1). A second script that searched "
  "forever was stopped after eight turns.")
P("<b>Limitations.</b> Crossref does not cover web pages, software documentation or many books, so those can only be "
  "flagged for a human. Suggested references keep Crossref's title capitalisation instead of APA sentence case. The "
  "test set is small and was written by the developer, so the accuracy figures describe these 15 cases, not reference "
  "lists in general.")

# ---------- Ethics ----------
P("Ethical and Responsible Use Considerations", "h1")
P("<b>False accusations and accountability.</b> The most serious risk is a verdict of " + C("NOT_FOUND") + " being read "
  "as \"this student fabricated a source\". In this project, a fabricated reference and a real but obscure source "
  "(a regional journal, a thesis, a paper not registered with Crossref) produce the same evidence: no matching record. "
  "If a teacher used RefCheck to judge students rather than to help them, the agent's limited coverage would turn into "
  "unfair accusations, and students who cite less mainstream work would be affected most. Shavit et al. (2023) stress "
  "that someone must remain accountable for an agent's actions; here that means the student or teacher who reads the "
  "evidence, not the agent. For that reason the verdict is worded as \"not found in Crossref\", the explanation says "
  "the reference \"may be fabricated or incorrect\" rather than that it is, and every result carries its search trace.")
P("<b>Automation bias and wrong advice.</b> Failure 2 shows a second risk: an agent that sounds authoritative can push "
  "a user to make a correct reference worse. A student is likely to follow advice that is labelled high "
  "confidence, and that is how the agent labelled this wrong advice. The design answer is that RefCheck never edits anything: it shows "
  "the record, the comparison and its reasoning, and the student decides.")
P("<b>Misuse and academic integrity.</b> A reference checker could be misused to launder fabricated references by "
  "editing them until they pass. RefCheck limits this because a reference only passes if it matches a real record, so "
  "the cheapest way to pass is to cite a real paper. It also refuses to generate references, which closes the most "
  "obvious misuse: asking it to invent sources. It does not check whether a source supports the claim it is cited "
  "for, so a passing reference list is not evidence of honest use of sources.")

# ---------- Future ----------
P("Future Improvements", "h1")
P("<b>Close the input gap found in failure 1.</b> The comparison tool should read the DOI, year and title from the "
  "original reference text itself, with code, instead of taking them from the model. The validator could then also "
  "check that a " + C("VERIFIED") + " reference actually contains a DOI.")
P("<b>Respect citation rules, not only metadata.</b> Treat an organisation author as valid when Crossref's record has "
  "no organisation field, and report differences between metadata and the citation as \"check\" rather than "
  "\"error\" when style rules allow both.")
P("<b>Stop unproductive loops earlier.</b> Detect repeated or near-identical queries in code and, after two searches "
  "without a candidate above a relevance threshold, return " + C("NOT_FOUND") + " instead of waiting for the step "
  "limit.")
P("<b>Wider coverage and better evaluation.</b> Add other open sources such as OpenAlex for works without a Crossref "
  "DOI, use a larger test set drawn from real student reference lists, and compare more than one model, so that the "
  "accuracy figures carry more weight.")

# ---------- References ----------
page_break()
P("References", "h1")
for r in [
    "Crossref. (n.d.). <i>REST API</i>. Retrieved December 19, 2026, from "
    "https://www.crossref.org/documentation/retrieve-metadata/rest-api/",
    "Greshake, K., Abdelnabi, S., Mishra, S., Endres, C., Holz, T., &amp; Fritz, M. (2023). Not what you've signed up "
    "for: Compromising real-world LLM-integrated applications with indirect prompt injection. In <i>Proceedings of the "
    "16th ACM Workshop on Artificial Intelligence and Security</i> (pp. 79–90). Association for Computing Machinery. "
    "https://doi.org/10.1145/3605764.3623985",
    "Moro, S., Cortez, P., &amp; Rita, P. (2014). A data-driven approach to predict the success of bank telemarketing. "
    "<i>Decision Support Systems, 62</i>, 22–31. https://doi.org/10.1016/j.dss.2014.03.001",
    "National Institute of Standards and Technology. (2023). <i>Artificial intelligence risk management framework "
    "(AI RMF 1.0)</i> (NIST AI 100-1). U.S. Department of Commerce. https://doi.org/10.6028/NIST.AI.100-1",
    "OpenAI. (n.d.). <i>Function calling</i> [API documentation]. Retrieved December 19, 2026, from "
    "https://developers.openai.com/api/docs/guides/function-calling",
    "Shavit, Y., Agarwal, S., Brundage, M., Adler, S., O'Keefe, C., Campbell, R., Lee, T., Mishkin, P., Eloundou, T., "
    "Hickey, A., Slama, K., Ahmad, L., McMillan, P., Beutel, A., Passos, A., &amp; Robinson, D. G. (2023). "
    "<i>Practices for governing agentic AI systems</i> [White paper]. OpenAI. "
    "https://cdn.openai.com/papers/practices-for-governing-agentic-ai-systems.pdf",
    "Walters, W. H., &amp; Wilder, E. I. (2023). Fabrication and errors in the bibliographic citations generated by "
    "ChatGPT. <i>Scientific Reports, 13</i>, Article 14045. https://doi.org/10.1038/s41598-023-41032-5",
    "Wang, L., Ma, C., Feng, X., Zhang, Z., Yang, H., Zhang, J., Chen, Z., Tang, J., Chen, X., Lin, Y., Zhao, W. X., "
    "Wei, Z., &amp; Wen, J. (2024). A survey on large language model based autonomous agents. <i>Frontiers of Computer "
    "Science, 18</i>(6), Article 186345. https://doi.org/10.1007/s11704-024-40231-1",
    "Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K., &amp; Cao, Y. (2023). ReAct: Synergizing reasoning "
    "and acting in language models. In <i>The Eleventh International Conference on Learning Representations (ICLR "
    "2023)</i>. https://arxiv.org/abs/2210.03629",
]:
    P(r, "ref")
