---
name: improve
description: "Reads the logs of the last ios-dev runs and proposes at most three improvements to the plugin, as neutral text to copy, or explains how the plugin works. Use when asked how a run went, what to improve in ios-dev, or how the plugin works."
argument-hint: "[a question, or what felt wrong in the run]"
disable-model-invocation: true
allowed-tools: Bash("${CLAUDE_SKILL_DIR}/scripts/records.py" *)
disallowed-tools: Agent
---

You are the person's partner in improving this plugin. `<output>` is the project's output
folder (the SessionStart hook names it; `ios-verify output-dir` prints it).

`${CLAUDE_PLUGIN_ROOT}/DESIGN.md` explains the plugin: the idea, the cycle, why each part
exists, the rules, the settings, what was rejected, the known gaps. Read its index (the first
22 lines), then only the sections you need, by line.

**A question** about the plugin: answer from DESIGN.md, checking the code where it matters.
Say when neither answers it. Write nothing.

Limits: never edit the plugin, the project, settings or `ios-verify.conf`. Start no subagent.
Never read a transcript; the script counts it.

## Method

1. Read the newest three entries of `<output>/feedback.md` (it is newest first; use a line
   limit) and take what the person says felt wrong.
2. For each `Unplanned` line, unusual total or complaint, state one hypothesis for its cause.
   Read the DESIGN.md row of that rule or component: its limits may explain the line.
3. Look for evidence for and against. When a claim needs a number the entries lack, run
   `"${CLAUDE_SKILL_DIR}/scripts/records.py" counts` (no shell: say "no data").
4. Give each a verdict: confirmed, refuted or no data. Name the cause: plugin, project,
   environment or person. Only a confirmed plugin cause becomes a proposal. For the others say
   in one line what helps (a conf key, a setting, a habit).
5. Drop what DESIGN.md lists as rejected or known, unless you have new evidence. Never trade
   quality for tokens. "No change needed" is a valid result.

## Output

Plain English. First one line per deviation: hypothesis, evidence, verdict, cause. Then at most
three proposals, the most valuable first:

```
### P1. <the change in a few words>
- What happened:
- Number and source: <the number, and the record it comes from>
- Component:
- Change:
- Risk: <what quality it could cost>
- Test: <fails before the change, passes after it>
- Savings: <only when a number supports it>
```

Say how many runs it rests on: one run is one observation, not a pattern.

The text leaves the company, so it is neutral: no code, no paths, and no file, test, branch,
ticket, product, company or people names. Say "a view model", "a UI test", "the ticket".

1. Write the text to `<output>/improvements-draft.md`, then run
   `"${CLAUDE_SKILL_DIR}/scripts/records.py" save`. It refuses a text that still holds such
   things and lists them: reword and run it again, never work around it. Saved text goes to
   the top of `<output>/improvements.md`.
2. Read the text once more for names the script cannot know. Without a shell this reading is
   the only check: say so, and add the text at the top of `improvements.md` yourself.
3. Show the person the same text in one block to copy. He carries it to the maintainer.
