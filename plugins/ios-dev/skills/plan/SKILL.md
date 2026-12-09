---
name: plan
description: "Plans an iOS feature before any code: researches the codebase, writes the spec and a plan of task groups with their tests, has plan-critic check it and the person approve it, and saves it for implement. Use when asked to build, add or change a feature, or for a fix that spans several files, even when the request does not name this skill; not for a one-file fix."
argument-hint: "[feature folder under <output>/specs/, or the task text]"
model: opus
effort: high
---

`<output>` is the project's output folder: the SessionStart hook names it ("ios-dev
output folder for this project"), and `ios-verify output-dir` prints it. The spec,
the plan and the baseline log go there, never into the project.

Work in the main conversation. The owner's approval of this plan is the one
planned gate of the workflow. Name this skill `/ios-dev:plan` to the owner:
the bare `/plan` is Claude Code's own plan-mode command. Started that way it runs on
Opus at high effort; when Claude starts it on its own, the session keeps its model.

The gate is the project's gate command: the one its CLAUDE.md or AGENTS.md names
(the iOS section below names the iOS one).

This skill plans without a shell, but implement needs a shell (the gate, red and green
test runs, commits). Say so in your first message when the session has none. You run the
baseline gate yourself; this skill never asks the person to run the baseline gate by
hand.

## Steps

1. Read `<output>/specs/<feature>/spec.md` (the argument names the folder; with several open
   folders, ask which). With no spec, write one first: ask the owner 1 to 4
   questions with `AskUserQuestion` (only what changes the code or the tests), then
   write `<output>/specs/<KEY>-<slug>/spec.md` with a goal, testable acceptance criteria
   `AC-1`, `AC-2`, ..., out of scope, decisions and assumptions (GitHub Spec Kit's
   layout; the team's tracker instead when it keeps specs there). Either way the
   spec keeps a **Request** section: the ticket's or the owner's original words,
   quoted unchanged, so the reviewer can check the criteria against what was asked,
   and a **Non-functional requirements** section (below).
   Never pass `model` to `ios-dev:plan-critic`, `ios-dev:test-author` or `ios-dev:code-reviewer`: their frontmatter sets it. Before plan mode, note
   `git rev-parse HEAD` as the baseline commit, run `ios-verify checks` and
   `ios-verify hook-check` (every project check at once; whether the pre-commit hook
   passes unstaged) and report every problem with its conf line, then run the
   project's gate on the untouched tree (in the background, as the implement skill
   says), and keep its log as `<output>/verify/baseline.log`. The baseline is yours to run, never the person's: with no
   shell tool, write the spec and the plan and record the Baseline as `not run (no shell)`. When the baseline
   fails and only project checks fail, show the person the conf lines the output
   names (`device_family=`, `check_localization=false`, `development_language=`) to
   choose from; never write a key that relaxes a check without his yes. A setup
   error (exit 78) is his to fix: show its reason and conf line.

   **Rework**: when `implement` hands the task back with `<output>/specs/<feature>/rework.md`,
   this is a revision, not a new plan: read `${CLAUDE_PLUGIN_ROOT}/skills/plan/references/rework.md`
   and follow it, then steps 2 to 7 as for any plan, the critic included.
2. Call `EnterPlanMode`. If plan mode does not become active, ask the owner to switch
   to it (Shift+Tab) and continue once it is on.
3. Read the project's product description first: the one file its AGENTS.md names as
   the entry point (business idea, users, business rules with ids and sources, key
   decisions, where the feature specs live), by default `docs/product.md`, or an
   equivalent the project already keeps (a requirements page): reuse it, never
   duplicate it. Name its **requirements layer**: the current-behaviour spec every
   feature folds its requirements into (requirement ids with sources, such as
   `docs/requirements/*.md`, or the rules section of the product description). Then
   its architecture and user-flow pages when its CLAUDE.md,
   AGENTS.md or `docs/` has them: they hold what the code cannot show. Then research
   with the `Explore` subagent: where the change lives, which types and tests exist,
   which patterns the code already uses. Follow the project's own instructions and
   the architecture it has.

   Then a **collision audit**, read-only, changing no file: list every instruction
   or doc (the project's CLAUDE.md and AGENTS.md, `docs/`, earlier specs and plans,
   decision records) from which a behaviour different from the one this task asks
   for follows. Each row: the source `file:line`, the behaviour it implies, its
   scope, and the decision that confirms it still stands (a decision id, a date, an
   owner line) or "none found". Put the rows in the plan's **Risks**; the owner
   settles each in the plan's **Points to decide** before approval. Nothing found:
   write "no collisions". An unfinished PR chain is a collision too: an earlier
   `plan.md` for the same area whose **PR chain** has a row whose branch
   `gh pr list --state all --head <branch>` does not show as merged; the plan's
   first task finishes that chain or removes its dormant code, whatever this
   plan's size. When `gh` cannot answer, the row is `not available: <reason>`
   for the owner to settle, never guessed.
4. Write the plan. **Language**: every section is written in English and is
   followed by the same text in the owner's second language, complete, not a summary:
   every fact, path, number and decision appears in both. The second language is the
   one the owner's instructions set for chat with him (his CLAUDE.md or the project's
   AGENTS.md); none set: English only, and English set means English only too. Code,
   paths, ids and quoted text stay as they are in both.
   - **Business rules**, first in the plan so the owner reads them before the rest:
     each rule the code will rely on (a price, a limit, an order, a rounding), with
     its source (a spec line, the ticket, an owner decision, existing code) and its
     id in the product description when it has one. Ask the owner, before plan
     mode, only about rules with no source; never fill one in.
   - **Product description**: when the project has none, read
     `${CLAUDE_PLUGIN_ROOT}/skills/plan/references/weakening-and-product.md`; never create
     it silently.
   - **Requirements layer**, one line at the top of the plan:
     `Requirements layer: <path>` (a file or folder). `implement` folds the
     feature's criteria into it, and `sdd-run end` refuses while it is unchanged
     since Base. With no layer, propose once a task that creates one (requirement
     ids, each with its source, the current behaviour only); if the owner declines,
     write `Requirements layer: none (owner declined, <date>)` and, with his yes, a
     task that adds `requirements_layer=none` to `ios-verify.conf`. When the conf
     already says `requirements_layer=none`, write the `none` line and never propose
     a layer again.
   - **Acceptance criteria and blast radius**, at the start of the plan: the
     acceptance criteria of the spec, and the blast radius: the modules, files and
     stored formats or contracts the change may touch, and what it must not touch.
     Add a risk class, `high` when it reaches persisted data, money, security,
     permissions or a public contract, else `normal`.
   - **Non-functional requirements**, in the spec and in the plan, one line each for
     performance, offline behaviour, privacy, battery, accessibility: the value the
     spec, the ticket, an owner decision or the existing code sets (with its source),
     or `not set: ask the owner`. Never invent a value: an unset one goes to the
     owner before approval, and implement builds nothing for it.
   - **Baseline**: the commit and the gate result of step 1. When it is red, list
     the failing test ids (or the failing stage): the owner sees them here, and
     implement leaves them untouched.
   - **Approach**: one short paragraph; reuse existing types before adding new ones.
     Every technical decision cites the code fact it relies on: a `file:line` and
     what it shows (an existing helper, a convention, a stored format), or
     `new: no existing code (searched: <terms>)`. A decision with neither is a guess.
     When the task has more than one reasonable approach, give 2 or 3 options in
     neutral order, each with its cost (blast radius, effort, risk) and its strongest
     counterargument, then the pick last, labelled "agent's lean"; the owner decides
     at the plan gate. With one obvious approach write "one approach: <why>" and skip
     the options.
   - **Files and types**: new and changed, and where each piece of domain logic
     lives (a shared module, not one entry point, when a second target needs the
     same rule). No duplicates: search for existing logic first (name the terms); reuse it,
     or extract one shared core both call, named here with its file; never plan a copy.
   - **Tests**: a table, one row per acceptance criterion: the test that proves it
     and its **discriminating cases**, the inputs that separate a correct build
     from a plausible wrong one (a fallback path, a newer result that must win, a
     refused command that must not trigger a side effect). Expected values are
     literals or come from the spec. An ordered sequence (refresh, throttle,
     retry) is one test with one injected clock, not several.

     | AC | Test | Discriminating cases |
     |---|---|---|
     | AC-1 | `<test name>` | `<input>` → `<expected>` |
   - **PR chain**, only for a large change: an estimate over 400 changed lines (added
     plus deleted, tests included), within the 200 to 400 lines per review past which
     reviewers find fewer defects. Split it into a chain of PRs, one row each: the
     branch name its PR will use, the groups it holds (a group never spans two PRs),
     its estimated changed lines, its door type, and whether the owner's full read is
     mandatory. Every PR but the last is a two-way door: safe to merge and to revert,
     and `main` works after it with the feature flag off. The last PR is the one-way
     door when the change has one (a data migration, an external service, a security
     exposure), and the feature flag that turns the feature on lands there. The flag
     only gates the new feature: a mechanism the plan replaces is removed in that
     last PR, never left reachable after the chain. The full read is mandatory for
     the one-way door and for every PR that carries a `high`-class part, whatever its
     door; the chain never lifts it. The chain never relaxes an approval rule either:
     where the project's or the owner's instructions require his approval for a PR or
     a merge (a work repository, for example), every PR in the chain needs it. A
     chain stopped or reverted partway leaves the flag off; the collision audit of
     the following plan for that area finds it.
   - **Risks**: concurrency and races, cancellation, lifecycle, test-host side
     effects (a unit-test run must not start live services), localization.
   - **Tasks**: the checklist `implement` works through. Groups of tasks, each group
     ending green and in one commit; a behavior change is a test task followed by its
     implementation task, in that order. Every acceptance criterion is named by at
     least one test task. A task never adds a requirement the spec does not have.
     Each implementation task carries a `Must not:` line with its explicit
     prohibitions: what it must leave untouched (outside the blast radius), and no
     fallback: when the plan replaces a mechanism, a task removes the old one in the
     same change, and nothing keeps it reachable (an else branch to the old path, a
     flag, a retry through it).

     A **weakening step** (it removes or moves a check, adds a default or fallback,
     changes error handling or how stored data is read) is ordered verification-first:
     read `${CLAUDE_PLUGIN_ROOT}/skills/plan/references/weakening-and-product.md`.

     Each group is written so that a smaller model can implement it from the
     group alone, and carries four lines under its heading:
     - `Model: <haiku|sonnet|opus>`, the model of the `implementer` that writes its
       production code: `haiku` for mechanical work with a clear pattern (a rename,
       a move, wiring that copies an existing call site); `sonnet` for logic, the
       default `sonnet` when unsure; `opus` for a `high`-class part, concurrency or
       a stored format. The owner sees every mark at the plan gate and may raise one.
     - `Files: <paths>`, every file the group's implementation touches.
     - `Pattern: <file:line>`, the existing code to copy, or
       `new: no existing code (searched: <terms>)`.
     - `Tests: <test names>`, the tests that must pass when the group is done.

     ```
     ## Group 1: <outcome>
     Model: <haiku|sonnet|opus>
     Files: <source files>
     Pattern: <file:line of the code to copy>
     Tests: <test names>
     - [ ] T001 Test: <test name> proves AC-1. Files: <test file>
     - [ ] T002 Implement: <what>. Files: <source files>
       Must not: <prohibitions>
     ## Review lows
     (filled by implement)
     ```
5. Run the `ios-dev:plan-critic` agent on every plan, a revised plan
   included: it is mandatory, and the owner's approval never replaces the critic
   (in an autonomous mode the critic is what stands in for his review of the plan).
   Run it once per plan, in a fresh context and in the
   foreground, and wait for its result: no step below, and no question to the owner
   about the plan, comes before the critic has answered. Give it only
   the repository path, the `<output>` path, the spec path and the plan file path (or the plan text with
   numbered lines), never your reasoning; for a bilingual plan pass the whole file and
   tell it to review the English text, so its `plan:<line>` citations match the file
   the owner reads. Drop any finding without a cited plan line
   or `file:line`. Where a finding's cited source settles it (a spec line, existing
   code), revise the plan and say so. End the plan with **Points to decide**: every
   finding, unchanged, with your proposed answer or "owner decides"; mark one you
   already fixed in the plan as `fixed in the plan`. The critic never edits the plan;
   with no findings, write "none". Only the owner weighs a finding.
6. Ask the owner once, in one message, for his answer per point (accepted or
   declined, the fixed ones too). Show every finding with its context so he decides
   without opening a file: what the plan says, the cited plan line
   or `file:line` with the few lines that matter, what goes wrong if it is ignored,
   and your proposed answer. Then call `ExitPlanMode` and wait for his decision in the
   approval dialog.
7. After approval write the approved text to `<output>/specs/<feature>/plan.md`. Under each
   item of **Points to decide** add one line with the owner's answer as he gave it:
   `- Decision: accepted`, `- Decision: declined`, or `- Decision: not answered` only
   when he skipped the point; never guess. One unambiguous yes to the plan as shown (the
   approval dialog, or a plain "yes") settles every point shown with your recommendation:
   write `- Decision: accepted with the whole plan` (or `declined with the whole plan`
   when the recommendation was to decline). A point he did not see, or with no
   recommendation stays `- Decision: not answered`. A mixed or unclear answer is asked
   again, point by point. Next stage: `/ios-dev:implement`.

## iOS

With the `ios-dev` plugin enabled and the project attached to it (an
`ios-verify.conf` at the root, or one `.xcworkspace` there, or no workspace and one
`.xcodeproj`), the baseline gate is `ios-verify --base HEAD`, so lint sees no file
outside the task; when `ios-verify.conf` names `gate_command`, it is plain
`ios-verify`, because the project's own gate replaces the plugin's lint and `--base`
is refused there. Add to **Risks** device family and entitlement changes, and to
**Tests** the user-visible conventions the acceptance criteria touch: String Catalog
entries, Dynamic Type, VoiceOver labels, the design system's colours.
