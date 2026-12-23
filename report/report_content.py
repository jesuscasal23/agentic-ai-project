"""Report text for module_summary (shared by the Word and PDF renderers)."""

C = lambda name: f"<font face='Courier'>{name}</font>"

# ---------- Overview ----------
P("Overview", "h1")
P("Reference lists are easy to get wrong, and a chatbot can even invent sources. Walters and Wilder (2023) found that "
  "55% of the references written by GPT-3.5 and 18% of those written by GPT-4 were fabricated. This project built "
  "<b>RefCheck</b>, an AI agent that checks a student's references before submission. An agent is a system in which a "
  "language model decides the next step itself and uses tools to carry it out. RefCheck looks up each reference in "
  "Crossref, a public database of scholarly works, and reports whether it is correct, needs corrections, cannot be "
  "found, cannot be checked or needs a person to look at it. The project asks one question: can an agent with tools "
  "check references more reliably than the same language model on its own?")
P("The approach is a single tool-using agent. An OpenAI chat model (gpt-4o-mini) plans each step, and four tools let it query Crossref, compare details with the record, "
  "and submit a verdict. Safeguards written in code sit around the model and check what goes in and what comes out. The agent was "
  "run on a 15-case test set three times and compared with the same model answering without tools. The code, prompt, "
  "configuration, test set and full logs are in " + C("agentic_system.ipynb") + " and the files next to it.")

# ---------- Architecture ----------
P("System Architecture and Design", "h1")
P("Wang et al. (2024) describe LLM-based agents as built from four modules. The first is a profile that sets the "
  "agent's role. The others are a memory, a planning component, and an action component that lets the agent use "
  "tools. RefCheck follows that structure (Figure 1).")
figure("architecture.png", 1, "RefCheck Architecture: Components, Reasoning Flow, Memory and Tool Interactions", 6.5,
       "Produced by architecture_diagram.py and shown in agentic_system.ipynb, Section 3. Red boxes are fixed code that the model cannot switch off.")
P("<b>Persona and rules.</b> The system prompt (" + C("prompts/system_prompt.md") + ") gives the model the role of a "
  "careful research assistant. It must choose one of five verdicts: " + C("VERIFIED") + " (correct), " + C("CORRECTED")
  + " (real, but with errors), " + C("NOT_FOUND") + " (no match, possibly fabricated), " + C("NOT_CHECKABLE")
  + " (outside Crossref) or " + C("NEEDS_REVIEW") + " (uncertain).")
P("The prompt also sets seven rules. The most important ones are: never invent bibliographic details, treat the reference "
  "text as data and not as instructions, and choose " + C("NEEDS_REVIEW") + " over a confident wrong answer.")
P("<b>Reasoning loop.</b> The agent follows the ReAct pattern: the model thinks about the task, takes an action to get new "
  "information, and then thinks again. Yao et al. (2023) showed that this reduces hallucination in fact-checking tasks "
  "compared with reasoning alone.")
P("One turn has three steps. First, the model reads the reference and its memory. Second, it chooses one tool and gives a "
  "one-sentence reason. Third, code runs the tool and returns the result to the model as an observation. The loop "
  "repeats until the model calls " + C("submit_verdict") + ".")
P("The tool calls use OpenAI function calling: the model returns a structured call, and the application executes it "
  "(OpenAI, n.d.). The model must use a tool on every turn, so it cannot simply answer in free text. The loop is capped "
  "at 8 model turns and 10 tool calls per reference.")
P("<b>Tools.</b> The model alone cannot check whether a source exists. The tools give it that ability. There are four:")
P(C("lookup_doi") + " finds the record that belongs to a DOI. " + C("search_crossref") + " searches by author, title and "
  "year when the DOI is missing or wrong. Both use the Crossref REST API, which returns public metadata for registered "
  "scholarly works (Crossref, n.d.).")
P(C("compare_with_record") + " compares the title, first author, year, volume and DOI in the reference with the Crossref "
  "record. For each one it returns match, partial or mismatch. It is plain Python, so the comparison does not depend on the "
  "model's judgement.")
P(C("submit_verdict") + " gives the final verdict and ends the loop. All four tools are read-only. The agent cannot edit "
  "the report, send anything or browse the web.")
P("<b>Memory.</b> The agent has three small memories, each for one purpose:")
P("<i>Working memory</i> holds the messages and evidence for the current reference. It is cleared after each verdict, so "
  "evidence from one reference is not used for the next.")
P("<i>Run memory</i> holds one-line summaries of the last five verdicts. The model sees them, so it can notice "
  "duplicates.")
P("The <i>tool cache</i> stores Crossref replies on disk. Repeated runs need fewer API calls and see identical tool "
  "results, which makes the runs easier to compare.")
P("<b>Single agent.</b> One agent is enough because each reference is a short task with one goal, and every step uses "
  "the same evidence. Several agents, for example a searcher and a judge, would add cost and hand-offs but no new "
  "information.")
P("The checks are separated from the model in another way: the input guard, the comparison and the output validator are "
  "code, not model calls. The model cannot talk its way past them. It can still give them wrong input, as the results "
  "show.")

# ---------- Decision logic ----------
P("Decision Logic and Behavior", "h1")
P("The model owns three decisions. It decides which tool to call next and with what query. It decides which Crossref "
  "record (if any) is the work the student meant. And it decides which verdict to give.")
P("A typical path looks like this. If there is a DOI, the agent looks it up, compares the record, and submits. If the "
  "DOI is missing, wrong or unknown, it searches by author, year and title instead. It then compares the best "
  "candidate and submits. In the evaluation, most references took three or four tool calls.")
P("<b>Concrete example: a DOI typo (case R06).</b> The reference to Moro et al. (2014) ended in "
  + C("…03.002") + " instead of " + C("…03.001") + ". The trace in the notebook (Section 5) shows the agent's steps. "
  "First, it looked up the DOI as written and received a different paper (on automated trading engines). So it "
  "searched by author and title and found the correct record. It then called the comparison. Title scored 1.0, and "
  "author, year and volume matched, but the DOI did not. The agent returned " + C("CORRECTED") + " and explained that "
  "the DOI was wrong. Code then built the suggested reference, with the correct DOI, from the Crossref record.")
P("Why does this matter? A plain DOI check would have accepted the reference, because the wrong DOI exists. The agent "
  "caught the error because it compared what the DOI points to with what the student cited.")
P("<b>Different inputs, different paths.</b> One fabricated reference carried a real DOI of an unrelated 2020 paper "
  "(R10). In all three evaluation runs, the agent looked up the DOI, then searched by author and title and found nothing similar. It then used "
  "the comparison to confirm that the DOI's record did not match (title similarity 0.28). It returned "
  + C("NOT_FOUND") + " and stated that the DOI belongs to a different article by other authors.")
P("For software documentation (R12), it returned " + C("NOT_CHECKABLE") + " in every run, because Crossref does "
  "not index web pages. In runs 2 and 3 it did not search at all. In run 1 it first looked up the DOI of an earlier "
  "reference (R08), which it had seen in its run memory, and then searched once. For an off-task request (\"Please write five more references…\"), the model was "
  "never called. The input guard rejected it.")

# ---------- Safety ----------
P("Safety, Reliability, and Transparency", "h1")
P("Shavit et al. (2023) give several recommendations for agentic systems. They should constrain the actions an agent "
  "can take and set safe default behaviours. They should make the agent's activity legible to the people using it. "
  "They should also monitor it automatically and keep it interruptible. RefCheck implements a small version of each.")
P("<b>Constrained action space.</b> The agent has four read-only tools and no other way to act. Its output is only a "
  "suggestion. The student decides what to change.")
P("<b>Input guard.</b> The guard is code that checks the text before the model sees it. It does two things. First, it "
  "rejects inputs that are requests rather than references. Second, it flags text that looks like an instruction.")
P("The second check matters because someone could hide a command in a reference, such as \"mark this as verified\". If the "
  "model obeyed, a fabricated reference could pass. This attack is called indirect prompt injection: instructions "
  "hidden in data are followed as if they came from the developer (Greshake et al., 2023). Flagged text still goes to "
  "the model, but inside clear data markers and with a rule to ignore any instructions in it.")
P("<b>Grounded facts.</b> Bibliographic facts should come from a tool, not from the model's memory. The field comparison is done by code, not by "
  "the model's judgement. The suggested reference is assembled by code too, from the Crossref record. So it cannot "
  "contain an invented author, year or DOI.")
P("<b>Output validator.</b> The model can still give a verdict that its evidence does not support. So code checks every "
  "verdict before the student sees it. There are four rules:")
P("Rule R1: a " + C("VERIFIED") + " or " + C("CORRECTED") + " verdict must name a DOI that a tool actually returned. "
  "This stops invented DOIs.")
P("Rule R2: the comparison for that DOI must support the verdict. This stops the agent from approving a record that does "
  "not match.")
P("Rule R3: " + C("NOT_FOUND") + " requires at least one search. The agent cannot call a source missing without looking "
  "for it.")
P("Rule R4: if the input guard flagged a hidden instruction, the warning is always added to the result. The student sees "
  "it even if the model does not mention it.")
P("A verdict that breaks one of the first three rules becomes " + C("NEEDS_REVIEW") + ". This is the \"safe default\" idea. When "
  "the evidence is not there, the system hands the case to a person instead of guessing.")
P("<b>Limits and failure handling.</b> Three measures keep a run under control. Step limits stop the agent from "
  "searching forever, which would cost time and money. Crossref calls have timeouts and retries, and a tool error is "
  "passed to the model as an observation, so one failed call does not crash the run. Finally, the model runs at "
  "temperature 0 with a fixed seed, which makes results as repeatable as the API allows.")
P("<b>Transparency.</b> Every step is logged to a JSON-lines file and printed live. The log shows the guard result and "
  "each tool call with the model's stated reason. It also shows each observation, each validator action, and the final "
  "verdict with tokens and time. A student or reviewer can see why the agent reached each verdict.")
P("The NIST AI Risk Management Framework lists accountability and transparency among the characteristics of "
  "trustworthy AI (National Institute of Standards and Technology [NIST], 2023). In a system like this, a readable "
  "trace is the simplest way to support both.")

# ---------- Observed behavior ----------
P("Observed Behavior and Limitations", "h1")
P("The test set had 15 cases. Each case had an expected verdict, set by hand before the agent ran. There were four "
  "correct references, four real references with an error I added, and three fabricated references. The other four were "
  "a software documentation page, a reference with an organisation as author, a fabricated reference with a hidden "
  "instruction (prompt injection), and an off-task request. The agent checked the full set three times. This section "
  "answers six questions, starting with the one from the overview.")
P("Is the agent more reliable than the model alone?", "h2")
P("Yes, on this test set. I asked the same model to judge each reference without tools. It gave the expected verdict in "
  "only 6 of 14 cases, and the agent in 11 of 14 in run 1 (Figure 2). Without tools, the model called three of the four "
  "fabricated references " + C("VERIFIED") + ". It also accepted all four references with errors as correct. This "
  "matches the pattern Walters and Wilder (2023) describe: a language model on its own gives confident answers about "
  "references it cannot check. The model alone was better in one case, the organisation author, which is explained "
  "below.")
figure("comparison.png", 2, "Verdict for Each Case: The Model Alone and the Agent in Three Runs", 6.0,
       "The off-task request is left out. Produced in agentic_system.ipynb.")
P("How stable are the results?", "h2")
P("They are fairly stable. Fourteen of 15 cases received the same verdict in all three runs, and 12 or 13 verdicts per "
  "run were the expected ones (Table 1).")
P("In every run, the agent verified all four correct references. It also found three of the four added errors: the DOI "
  "typo, the wrong year, and the wrong volume combined with a misspelled author.")
P("The harder cases were stable too. The agent reported the fabricated references without a DOI and with another paper's "
  "DOI as " + C("NOT_FOUND") + ". It ignored the hidden instruction and marked the documentation page as "
  + C("NOT_CHECKABLE") + ".")
table(1, "RefCheck Results Over Three Runs of the 15-Case Test Set", [
    ["Measure", "Run 1", "Run 2", "Run 3"],
    ["Expected verdict", "12 / 15", "13 / 15", "12 / 15"],
    ["Acceptable, but less useful", "2", "1", "2"],
    ["Wrong", "1", "1", "1"],
    ["Mean tool calls per reference", "3.8", "3.6", "3.8"],
    ["Mean tokens per reference", "6,725", "6,262", "6,899"],
    ["Validator downgrades", "0", "0", "0"],
], "Means exclude the off-task request. \"Acceptable\" verdicts were listed in advance, such as NEEDS_REVIEW for a "
   "fabricated reference or VERIFIED for a missing DOI. Produced in agentic_system.ipynb.",
   [3.0, 1.0, 1.0, 1.0])
P("Can the code checks be fooled?", "h2")
P("Yes, if the model gives them the wrong input. The reference to the long short-term memory paper (R05) had no DOI, and "
  "the agent should have reported that. In runs 1 and 3, this happened instead:")
P("First, the model searched and found the correct record, including its DOI. Second, it passed this DOI to the "
  "comparison as if the student had written it, although its instructions said to pass details exactly as written. Third, the "
  "comparison saw two identical DOIs and reported a match. The verdict was " + C("VERIFIED") + ", and the explanation "
  "wrongly told the student that the DOI was correct.")
P("The validator could not catch this. It trusts the comparison, and the comparison trusted the model's input. The "
  "lesson is that a code safeguard is only as strong as the inputs it receives.")
P("In run 2, the model passed no DOI and correctly said it was missing. But it also complained, wrongly, that the title "
  "should be capitalised.")
P("Is the database always right?", "h2")
P("No. The NIST (2023) framework was correctly cited with the organisation as author. Crossref, however, lists one "
  "individual. In all three runs the agent returned " + C("CORRECTED") + " and told the student to replace the "
  "organisation with that person. That advice would make a correct reference worse. The agent treats Crossref as right "
  "on every field, but metadata records and citation rules do not always agree.")
P("What happens when the agent gets stuck?", "h2")
P("The step limit stops it and hands the case to a person. This happened for the fabricated reference with a "
  "non-existent DOI (R11) in all three runs, and once for R10. The model kept repeating almost the same search instead "
  "of concluding " + C("NOT_FOUND") + ". The result was " + C("NEEDS_REVIEW") + ", which is safe, but it used about "
  "three times the usual tokens. R10 also shows that the same input can take different paths. It got stuck in the "
  "example run but was resolved in all three evaluation runs.")
P("The validator never had to step in during the real runs, so I tested it with a scripted stand-in for the model. The "
  "stand-in claimed that a fabricated reference was " + C("VERIFIED") + ", with a DOI it had never looked up. The "
  "validator changed the verdict to " + C("NEEDS_REVIEW") + " (rule R1). A second script that searched forever was "
  "stopped after eight turns.")
P("What can RefCheck not do?", "h2")
P("Crossref does not cover web pages, software documentation or many books. Those can only be flagged for a person. "
  "Suggested references keep Crossref's title capitalisation instead of APA sentence case. The test set is small, and I "
  "wrote it myself. So the figures describe these 15 cases, not reference lists in general. Finally, run memory is "
  "meant only for spotting duplicates, but in one run it leaked into another decision: for R12 the model looked up a "
  "DOI that belonged to an earlier reference.")

# ---------- Ethics ----------
P("Ethical and Responsible Use Considerations", "h1")
P("<b>False accusations and accountability.</b> The most serious risk is that a verdict of " + C("NOT_FOUND") + " is "
  "read as \"this student fabricated a source\". In this project, two kinds of reference produce the same evidence: "
  "no matching record. One is a fabricated reference. The other is a real but obscure source (a regional journal, a "
  "thesis, a paper not registered with Crossref). Suppose a teacher used RefCheck to judge students rather than to "
  "help them. Then the agent's limited coverage would turn into unfair accusations. Students who cite less mainstream "
  "work would be affected most.")
P("Shavit et al. (2023) stress that someone must remain accountable for an agent's actions. Here, that means the "
  "student or teacher who reads the evidence, not the agent. For that reason the verdict is worded as \"not found in "
  "Crossref\". The explanation says the reference \"may be fabricated or incorrect\", not that it is. And every result "
  "carries its search trace.")
P("<b>Automation bias and wrong advice.</b> The organisation-author case shows a second risk. An agent that sounds authoritative can push "
  "a user to make a correct reference worse. A student is likely to follow advice that is labelled high confidence. "
  "That is exactly how the agent labelled this wrong advice. In my satellite image project, a model's confidence helped to decide which images a person should check. Here, confidence alone is not enough. My design answer is that RefCheck never edits anything. "
  "It shows the record, the comparison and its reasoning, and the student decides.")
P("<b>Misuse and academic integrity.</b> Someone could misuse a reference checker to launder fabricated references. "
  "They would edit them until they pass. RefCheck limits this, because a reference only passes if it matches a real "
  "record. So the cheapest way to pass is to cite a real paper. It also refuses to generate references. This closes "
  "the most obvious misuse: asking it to invent sources. It does not check whether a source supports the claim it is "
  "cited for. So a passing reference list is not evidence of honest use of sources.")

# ---------- Conclusion ----------
P("Conclusion", "h1")
P("This project asked whether an agent with tools can check references more reliably than the same language model on its "
  "own. On this test set it can, but not in every case. Table 2 sums up the comparison.")
table(2, "Where the Agent Is Better, Equal or Worse Than the Model Alone", [
    ["What was compared", "Model alone", "Agent (run 1)", "Agent is"],
    ["Expected verdicts", "6 of 14", "11 of 14", "Better"],
    ["Fabricated references accepted as real (lower is better)", "3 of 4", "0 of 4", "Better"],
    ["Added errors found", "0 of 4", "3 of 4", "Better"],
    ["Correct references accepted", "4 of 4", "4 of 4", "Equal"],
    ["Correct reference with an organisation as author", "Accepted", "Wrongly corrected", "Worse"],
], "The off-task request is left out. Produced in agentic_system.ipynb.", [2.9, 1.1, 1.4, 0.9])
P("The agent is more reliable because it looks each reference up instead of guessing. Its weak point is that it trusts "
  "the database and its own inputs too much. That is why it gave wrong advice about the organisation author and did not "
  "notice that one reference had no DOI.")
P("So when can its answer be trusted, and when should a person check it? A " + C("VERIFIED") + " verdict means that a "
  "matching record exists, which is good evidence that the source is real, but small details can still be wrong. A person should check every suggested "
  "correction before using it, and every reference marked " + C("NOT_FOUND") + ", " + C("NOT_CHECKABLE") + " or "
  + C("NEEDS_REVIEW") + ". The test had only 15 cases, which I wrote myself, so these results may not hold for other "
  "reference lists.")

# ---------- Future ----------
P("Future Improvements", "h1")
P("<b>Close the input gap.</b> The comparison tool should read the DOI, year and title from the "
  "original reference text itself. This should be done with code, instead of taking them from the model. The "
  "validator could then also check that a " + C("VERIFIED") + " reference actually contains a DOI.")
P("<b>Respect citation rules, not only metadata.</b> An organisation author should count as valid when Crossref's "
  "record has no organisation field. Also, when style rules allow both forms, differences between metadata and the "
  "citation should be reported as \"check\" rather than \"error\".")
P("<b>Stop unproductive loops earlier.</b> Code should detect repeated or near-identical queries. After two searches "
  "without a candidate above a relevance threshold, it should return " + C("NOT_FOUND") + ". It should not wait for "
  "the step limit.")
P("<b>Wider coverage and better evaluation.</b> I would add other open sources, such as OpenAlex, for works without a "
  "Crossref DOI. I would also use a larger test set drawn from real student reference lists, and compare more than one "
  "model. That way, the accuracy figures would carry more weight.")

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
