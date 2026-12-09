---
name: implement
description: "Implements an approved plan test first: for each task group, test-author writes failing tests and implementer makes them pass; then runs the full ios-verify gate, has code-reviewer review the whole change once and repairs its findings. Use after plan, for feature-size work; not for a small bug fix or a one-file ticket."
argument-hint: "[feature folder under <output>/specs/]"
---

`<output>` is the project's output folder: the SessionStart hook names it ("ios-dev
output folder for this project"), and `ios-verify output-dir` prints it. Plans,
logs and review files go there, never into the project.

The state of the work is the checklist in `plan.md` (tick a task when it is done)
and git. Never push, tag or merge.

A Stop hook holds the run to the gate: from `sdd-run start` until `sdd-run end` or
`sdd-run stop`, the turn cannot end unless the last full gate run through
`sdd-run gate` exited 0 and no project file changed since (a setup error, exit 78, lets the
turn end, but not the run). Outside a run the hook gates only the Swift files Claude
wrote or edited in the session, so a run is what holds shell-made changes to the gate. `sdd-run` is on
the Bash tool's PATH while the plugin is enabled.

Implement needs a shell tool: the gate, the red and green test runs and the commits
all run through it, in this session and in its subagents. Without one, stop before
`sdd-run start` and say so in one line (turn the shell on for this session, or run
implement where it is on); never ask the person to run the gate or a test for you.

The gate is the project's gate command, the one its CLAUDE.md or AGENTS.md names,
and its focused test command runs one test. The iOS section below names the iOS
ones.

## Running the gate

A full gate can take several minutes, and the Bash tool moves a command to the
background after 2 minutes by default. So:

- Run the full gate with `run_in_background: true`, then wait for it to finish and
  read its output. Never start a second gate while one runs, and never report a
  gate result before it has ended.
- Run focused test runs directly, with `timeout: 600000`.

## Before the first group

1. Run `sdd-run start <feature>`, where `<feature>` is the folder name under
   `<output>/specs/` (the end of the run looks for its records there). If you are on the base branch, create a task branch (`git switch -c <KEY>-<slug>`).
   Write `Base: <git rev-parse HEAD>` at the top of `plan.md`. A run after a rework
   (`Rework: 1` in `plan.md`) keeps the first round's Base: it writes no new `Base:`
   line and takes no new baseline (step 2), so the first round's failures can never
   count as pre-existing.
2. Early preflight, before any build: run `ios-verify checks` (every project check at
   once) and `ios-verify hook-check` (whether the project's pre-commit hook passes with
   nothing staged; its checks on staged files are not exercised, so a commit can still fail) and report every problem together with its conf line or its cause; a
   hook that fails or changes files is the person's to hear about now, not after two
   failed commits. Never pass `model` to `ios-dev:plan-critic`, `ios-dev:test-author` or
   `ios-dev:code-reviewer` (their own frontmatter sets it); only the implementer takes one.
   Then the baseline: reuse `<output>/verify/baseline.log` when the plan's baseline was taken at
   `Base`; otherwise run the full gate on the untouched tree and keep its log as
   `<output>/verify/baseline.log` (run it directly, not through `sdd-run gate`). If tests fail there, write their ids to
   `<output>/verify/baseline-failures.txt` (the owner saw them at the plan gate),
   continue, and never edit, skip or repair them: a later gate whose only failures
   are those ids counts as green for this task. If the baseline fails before its
   tests run (build or project checks), stop and report: never repair code the task
   did not touch. When only project checks fail, show the person the conf lines the
   output names (`device_family=`, `check_localization=false`, `development_language=`)
   to choose from, and wait: never write a key that relaxes a check without his yes.
   A setup error (exit 78) is his to fix: show its reason and conf line.

## Per group

No full gate per group: the full gate runs once, after the last group (measured
per-group gates caught no defect and cost reruns).

Tests and code are written by different roles: the `ios-dev:test-author`
subagent writes the tests, the `ios-dev:implementer` subagent writes each group's
production code, and you supervise: you start them, read their diffs, run the gate
and commit. You never write a test yourself; when one is needed (a red step, a
surviving mutant, a review finding), the test author writes it. You write production
code only when you take a group over (step 2) and in the repairs after the gate and
the review.

**Authored-test record.** Every test file the test author marks `test` has a
snapshot at `<output>/verify/authored/<path>` (its repository path), the last text the
test author left. Before every test-author call and before every review, **capture**:
for each snapshot, append `diff -u <output>/verify/authored/<path> <path>` to
`<output>/verify/authored-edits.log` (never truncated within the feature), then copy
the current file over its snapshot. When `<path>` is gone (renamed or deleted),
append `diff -u <output>/verify/authored/<path> /dev/null` instead, so the whole removal
is a hunk, and drop the snapshot. You never rename or delete an authored test file:
a rename the project's conventions need is a task for the test author. After every test-author call, copy each file it
marked `test` over its snapshot. So every hunk in the log is an edit made between
two test-author calls, which only you make, and each appears once. Before a review,
capture, then copy the log to `<output>/review/authored-edits.diff`.

1. **Red** (when the group has a test task). Capture, then run the
   `ios-dev:test-author` subagent in mode `red` and wait for it. Give it the
   repository path, the `<output>` path, `spec.md`, `plan.md`, the group number with its test tasks and
   the focused test command, never your implementation ideas. Following the
   `ios-dev:testing` skill's bug-finding quality gate, it writes the failing
   tests from the spec's acceptance criteria and the plan's discriminating cases,
   signature-only stubs so they compile, and the red run of each discriminating case
   and regression test in `<output>/verify/red-g<N>.log` (N is the group number). If it
   reports a criterion it cannot test, stop (an escalation trigger below). Then
   snapshot the files it marked `test` (test files only: stubs are yours to replace)
   under `<output>/verify/authored/`, the snapshots of every group in one tree.
2. **Green, by the implementer.** Run the `ios-dev:implementer` subagent and wait
   for it. Pass the group's `Model:` mark as the `model` parameter of the Agent tool
   call (`haiku`, `sonnet` or `opus`; no mark: `sonnet`): that per-call alias
   comes first in Claude Code's model order, before the agent's own `model: sonnet`.
   Give it the repository path, the `<output>` path, `spec.md`, `plan.md`, the group
   number and the focused test command, never your implementation ideas.

   Then **supervise**: read its report and `git diff` of the group, and run the
   group's `Tests:` with the focused command yourself. The group passes when those
   tests pass, the diff touches only the group's `Files:` (and its stubs), no
   authored test changed, and no `Must not:` line is broken. When it fails,
   send the group back once: a new `ios-dev:implementer` call on the same model with the
   evidence (the failing lines, the diff lines that break a rule). When the second
   round fails too, take the group over: read the implementer's rules in
   `${CLAUDE_PLUGIN_ROOT}/agents/implementer.md`, keep them, and finish the group
   yourself from what it left. Under the group's heading in `plan.md` write
   `Ran: <model>, returns: <0|1>, takeover: <no|yes>`.

   An authored test is the specification: neither of you edits it. Hooks hold the
   implementer to that: its edit of a test file is refused, and it cannot finish while
   a test differs from when it started. When an edit is
   unavoidable, make the smallest one yourself and add an entry to
   `<output>/specs/<feature>/test-edits.md`: the file and test, what changed, and the
   reason; an edit that changes what a test asserts (a test that contradicts the
   spec) cites the spec line it rests on, a mechanical one (a wrong import, a fixture
   the project's setup renames) says so. An edit that weakens an expected value or a
   discriminating case is never allowed: that is an escalation trigger. Where the
   spec is silent, the existing behavior stays and the open question goes to the
   report. A failing pre-existing test is a regression: never edit, skip, disable or
   delete it unless spec.md changes that behavior; then name the test and the
   reason in the report. Tick the group's tasks, then commit the group (the ticks
   included) under the project's commit rules, so the tree is clean.
3. **Mutants.** With the group committed and the tree clean, capture, then run the
   test author again in mode `mutants`: it applies the testing skill's deliberate
   mutants to the committed code, restores each one from git, and sharpens its own
   tests where a mutant survives. Check that `git diff` shows no production file,
   snapshot what it marked `test`, and commit its test changes on their own.

## Project hooks

A commit hook of the project (pre-commit) that fails is the project's own gate on commits:
never `--no-verify`, never a `core.hooksPath` change, never a hook edited or disabled to
get a commit through. Fix the cause when it is within the plan's blast radius (for
example run the build step its tools need), else ask the person and wait. A hook that
fails for an environment reason (its own tools failed to build, a dependency fetch
failed) gets one run again, unchanged, before you ask: retry the same hook once; still
failing, report the cause and wait, never bypass it.

## Escalation triggers

Stop and ask the owner (`sdd-run stop "<trigger>: <evidence>"`, then a report that
names the trigger and the evidence) as soon as one of these holds; never work around
it:

- the change needs a file, module, stored format or contract outside the plan's
  blast radius, or one the plan says it must not touch;
- the change reaches persisted data, money, security, permissions or a public
  contract while the plan's risk class is `normal`;
- it needs a new dependency, an architecture change or an Xcode project or build
  setting change that the plan does not list;
- a test passes only if a spec scenario, an acceptance criterion or a discriminating
  case's expected value is weakened, narrowed or deleted: never edit the spec or the
  plan to make a test pass;
- the budget is spent: more task groups than the plan's plus one, or edits to more
  than twice the files the plan lists.

## Rework

A failed implementation goes back to the plan once. Triggers: the gate is still red after
its three repairs (failures beyond `baseline-failures.txt`); or, after the second repair
round, a `high` or `medium` finding is still open whose item is an acceptance criterion, the
spec's Request, the reviewer's Method 1, the requirements layer, E1, E6 or E8 (the spec
deviations). On a trigger, and only then, read
`${CLAUDE_PLUGIN_ROOT}/skills/implement/references/rework.md` and follow it; it ends the run
with `sdd-run stop "rework: ..."` and writes `<output>/specs/<feature>/rework.md`.
At most one rework round per feature.

## After the last group

First fold the feature into the requirements layer the plan names
(`Requirements layer:` in `plan.md`): each acceptance criterion as a current-behaviour
requirement with an id and its source (the spec line), changed requirements edited
in place and retired ones marked retired, so the layer describes what the product
does now. Then update the project's product description (by default
`docs/product.md`) with the feature's business rules, their ids and sources, and its
decisions. Both are small project diffs, so they come before the gate, in
their own commit, and the review sees them. `sdd-run end` and the Stop hook refuse
while the layer is unchanged since Base, unless the plan says `none`.

1. **Gate, once.** Run the full gate as `sdd-run gate -- <gate command>` (it
   passes the exit code through and records it), then every other done command the project's
   CLAUDE.md or AGENTS.md lists. Fix what it names and run it again. After a failed
   gate allow at most three repairs, each starting from new evidence (the failing
   lines, not a guess); after the third the task goes to **Rework** (below).
   When the only failures are the ids in `baseline-failures.txt`, the gate counts as
   green for the task but exits nonzero: end with
   `sdd-run stop "only baseline failures: <ids>"`. A timeout is not a
   pass: read the log it names. Commit the repairs.

   When a failure repeats or its cause is unclear, debug before you edit: reproduce
   it with one command (the focused test or the stage's command); state one
   hypothesis for the cause; run the check that would refute it; record the result
   (hypothesis, command, output) in the gate notes. Edit only after a hypothesis
   survives its check. The third failed repair still ends the repairs, as above.
2. Save the change: `mkdir -p <output>/review`, then
   `git diff <Base> > <output>/review/change.diff`. If the file is empty, stop: there
   is nothing to review. Then list the pre-existing test files the change
   modified, deleted or renamed:
   `git diff --diff-filter=MDR --name-status <Base> -- '*Test*' '*test*' '*spec*' > <output>/review/test-edits.txt`
   (a rename shows its old and new path; widen the patterns to the project's test
   folders). Give the file to the reviewer and copy it into the report. Then capture
   (see **Authored-test record**) and copy `<output>/verify/authored-edits.log` to
   `<output>/review/authored-edits.diff` (empty when no authored test changed). Every
   hunk in it needs its entry in `<output>/specs/<feature>/test-edits.md`. Rebuild it the same
   way before every review round, the repair rounds included.
3. **Runtime evidence**, when the change is user-visible: a UI or end-to-end test
   run when the project has one, else a screenshot or a captured response per
   user-visible criterion and the app's log, in `<output>/review/runtime/`. A step that
   cannot run is `not run: <reason>`, never a pass. Give `<output>/review/runtime/` to
   the reviewer.
4. **Review, once.** Run the `ios-dev:code-reviewer` subagent (that exact
   name: other plugins have a `code-reviewer` too) and wait for its result before
   doing anything else. Every later full gate (repair rounds) also runs through
   `sdd-run gate`. Give it every path its own `Input` section lists (it holds the list). Note the commit it reviewed:
   `git rev-parse HEAD`. For a change with `<output>/specs/<feature>/` this reviewer is the
   review that gates it; the built-in `/code-review` sees only the diff, suits
   only a small change without a spec, and never replaces it.
   After each review pass, the repair pass included, count its findings for the
   run's feedback: `sdd-run count review-high <n>`, `sdd-run count review-medium <n>`
   and `sdd-run count review-low <n>`.
5. **Repairs, at most two rounds.** With no `high` or `medium` finding, go on to
   step 6. Otherwise repair every `high` and `medium` finding: where a finding is a
   behavior, the test author writes its failing test first (mode `repair`, captured
   before and snapshotted after like any call), then you fix the code; run
   the full gate again, commit. Save only the repairs,
   `git diff <the commit noted in step 4> > <output>/review/repair.diff`, rebuild
   `authored-edits.diff`, and run the
   reviewer once more with `repair.diff`, `authored-edits.diff`, `test-edits.md`,
   the first round's findings (verbatim),
   `spec.md`, `plan.md`, the new gate log and `baseline-failures.txt` when it
   exists; not the whole change again. Wait for it. A second repair round fixes
   what that pass still names as `high` or `medium`, with the full gate run again;
   there is no third review. A spec-deviation finding still open after it sends the
   task to **Rework**; other findings still open go to the owner in the report.
6. Append the `low` findings to `## Review lows` in `plan.md`. Do not fix them
   unless the owner asks.
7. **Decision log**: write `<output>/specs/<feature>/decisions.md`, one entry per decision
   the implementation made (the plan's approach and every deviation):
   `## D-<n> <decision>`, then the alternatives weighed, the code fact it relies on
   (`file:line`), and the rollback point (the commit before it, or "revert <commit>").
   It goes into the PR description as it is.
8. **Retro**: run `sdd-run metrics --since <Base>` and `sdd-run metrics`, and write
   `<output>/specs/<feature>/retro.md`: `## Metrics` (both outputs, unchanged), `## Inputs`,
   `## What happened` (gate failures, review findings, escalations, in a few lines)
   and `## Proposals`.

   `## Inputs`: `none requested` by default. Only when the person asks the retro to draw on
   PR review history or session transcripts, read
   `${CLAUDE_PLUGIN_ROOT}/skills/implement/references/retro-inputs.md` and follow it.

   `## Proposals`: 0 to 3 rule changes, each `- R-<n> <the change>`, where it goes
   (the skill, agent, check or project file) and the evidence (this feature, the
   review comments, the transcript hits). When several comments or hits share a
   cause, the proposal names that root cause (no written standard, docs or code
   that teach the rejected pattern, a missing check) and fixes it, not each comment.
   A rejected pattern that a deterministic check can catch (a lint rule, a test, a
   script) is proposed as that check, starting from a baseline of the existing
   violations so that only new ones fail. The owner decides each; add
   `- Decision: accepted` or `declined` under it only from his answer.
   With nothing worth proposing write `- None: <why>`: an empty section is missing.
   Never apply a proposal yourself.

9. **Architecture map and walkthrough**. The map is only for a large change: one
   that touches more than one module, or adds at least one new coupling from the reviewer's
   `Coupling shifts:` (a small change that adds one still counts as large);
   a change inside one module with no coupling shift gets no map. For a large change, or a `high` risk
   class, run the `ios-dev:code-explainer` subagent with the repository path, the `<output>` path,
   `spec.md`, `plan.md`, `decisions.md` and `<output>/review/change.diff`, asking for the
   map when the change is large. Save the map as `<output>/review/architecture.md`
   and, for `high` risk, the whole answer as `<output>/review/walkthrough.md`. Copy the
   reviewer's `Coupling shifts:` into the report for the owner either way.

`sdd-run end` needs a full gate that exited 0 on the current tree; when it refuses, run the
command it names. A commit, or a file written under `<output>`, leaves the gate valid.
`sdd-run end` and the Stop hook (once the gate passed) refuse while
`decisions.md`, a retro with 0 to 3 proposals or the requirements fold is missing.
`sdd-run end` also refuses while the last full gate ran fewer tests, more skipped tests or
fewer test bundles than the baseline (`ios-verify` records the counts; the verdict is "tests
missing: not done") and `decisions.md` has no line `Test count: <baseline> -> <final>: <why>`
(the diff removed or moved those tests: say which; or the person confirmed the smaller
suite); the Stop hook only tells the person that verdict, once per tree, and does not block.
With no baseline count, or one read from the log, the report says "test count not compared";
`sdd-run stop` still ends a run that failed, and `sdd-run end` after it changes nothing.

## Escaped defects

When the owner reports a defect that the gate and the review both missed, add it to
the project's `docs/escaped-defects.md` (create the file with that task's first
entry) as one entry: an id `ED-<n>`, what the owner saw, the check that would have
caught it, and its severity. The `code-reviewer` applies every entry as check H1.
Never add an entry the owner did not report or confirm.

## Report

Report, in this order: the commit range (`<Base>..HEAD`), the plan path, and the
paths of `decisions.md` and `retro.md` with the retro's proposals for the owner to
decide; the
plan's risk class and blast radius, with the files the diff touched outside it (none,
or listed); for `high` the full diff must be read, for `normal` the owner decides how
much to read; with a PR chain in the plan, the PR chain: each PR's groups,
door type, its commits, actual changed lines and whether its full read is
mandatory, in the order the PRs are to be opened and merged; a table
of acceptance criterion | logic `file:line` | test | runtime evidence or `not run`;
the files in reading order, one line each; deviations from the plan and decisions
you made alone; the pre-existing test files edited (`test-edits.txt`), the authored-test edits
with their reasons (`authored-edits.diff`, `test-edits.md`), the rework round when
there was one (`rework.md`), and the
baseline failures left untouched (`baseline-failures.txt`); the last gate command
and its exit code; the review rounds, verdicts and open findings, with "review
model: requested opus, actual not verified" unless the reviewer stated it; the
lows; anything you could not run, as `not run: <reason>`. The owner's remaining
gate is reading the code and checking the logic against the task. Run `sdd-run end`
just before you send the report, unless the run was stopped. `sdd-run end` and `sdd-run stop` add the run's
dated entry at the top of `<output>/feedback.md` (guard events and each group's
`Ran:` marks, counts only, no code, names or paths); end the report with its path.

Report rules:
- Every figure in the report (test counts, criteria covered, files touched, exit
  codes) comes from a command run in this session, never from memory or an estimate.
- A "nothing found" claim (no callers, no other uses, no collisions) needs a second
  search with different terms, and the report names both.
- A large artifact (a gate log, a diff, a transcript) enters the context through a
  tool that summarizes it (`grep`, `tail`, `wc`, a counting script); read the whole
  only where the summary points.

## iOS

With the `ios-dev` plugin enabled and the project attached to it (an
`ios-verify.conf` at the root, or one `.xcworkspace` there, or no workspace and one
`.xcodeproj`):

- The full gate is `sdd-run gate -- ios-verify --base <Base>` (project checks, lint of the changed
  files with the project's configs, build, tests); with a `gate_command` in
  `ios-verify.conf` it is `sdd-run gate -- ios-verify`, with no `--base` (refused
  there, exit 2). Exit 124 is a timeout.
- The focused run is `ios-verify --only-testing <Target/Type/test>` (Swift Testing:
  the name with `()`). Only a run whose `tests` stage ran and failed is a red run;
  keep it with `cp <output>/verify/focused.log <output>/verify/red-g<N>.log` (a focused
  run writes its own log and bundle, never over the full gate's). The gate log for the
  reviewer is `<output>/verify/tests.log`. Every test run also leaves its counts in
  `<output>/verify/runs/<n>-<kind>/run.json`.
- Test files: `git diff --diff-filter=MDR --name-status <Base> -- '*Tests*'`.
- Runtime evidence, when the change touches a view, Info.plist, an entitlement, a
  widget or a permission request: `ios-verify --ui` once when the project has a
  `ui_scheme`; otherwise `ios-verify run-sim` (it launches with the conf's
  `run_args`), the UDID from `ios-verify destination run`, one
  `xcrun simctl io <udid> screenshot <output>/review/runtime/AC-<n>.png` per
  user-visible criterion, the same screen again after
  `xcrun simctl ui <udid> appearance dark` (`AC-<n>-dark.png`) and after
  `xcrun simctl ui <udid> content_size accessibility-extra-extra-extra-large`
  (`AC-<n>-xxxl.png`), then `appearance light` and `content_size large` to reset, and
  `xcrun simctl spawn <udid> log show --last 10m --predicate 'subsystem == "<bundle id>"' > <output>/review/runtime/app.log`.
  Driving the app through Xcode's MCP tools follows the simulator guide in the
  `ios-dev` README.
- An extra `xcodebuild` run of your own (another scheme) passes
  `-derivedDataPath "$(ios-verify output-dir)/verify/DerivedData"`, the folder
  `ios-verify cleanup` removes; never a path of your own.
- When the task ends (after the report, or after `sdd-run stop`), run
  `ios-verify cleanup`: it deletes this worktree's simulators, DerivedData
  and result bundles; the logs and snapshots in `<output>/verify/` stay. A
  later gate in the same worktree recreates them.
