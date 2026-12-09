# ios-dev

A Claude Code plugin for spec-driven iOS work. You approve a plan written on Opus;
a separate agent writes the failing tests first; a cheaper subagent writes each
group of production code while the main session supervises it; hooks hold every
turn to the project's own gate; one independent reviewer on Opus checks the change
against the spec. Everything the plugin writes goes to one folder outside your
project.

## Overview

| Kind | Parts |
|---|---|
| Skills | `plan`, `implement`, `testing`, `trace`, `release`, `ios-release`, `improve` |
| Agents | `plan-critic`, `test-author`, `implementer`, `code-reviewer`, `code-explainer` |
| Hooks | SessionStart hook, Lint hook (after each Swift edit), Test guard (the `implementer` agent only), Stop hook (end of each turn) |
| Scripts | `ios-verify` (the gate around `xcodebuild` and the simulator), `sdd-run` (the run record and the Stop hook) |

Platform knowledge (SwiftUI, concurrency, Apple's APIs) comes from Apple's Xcode
Claude plugin, which we recommend enabling next to this one; this plugin copies
none of it. The project's own CLAUDE.md or AGENTS.md holds its coding rules, and
its own lint configs hold its style: the plugin ships no rules of either kind.

## Philosophy

- **The gate decides "done", not the agent's text.** The Stop hook runs the
  project's gate itself and blocks the end of a turn while it is red. When it
  gives up after three blocks, you see "gate red: not done", never a pass it did
  not see.
- **Tests and code come from different roles.** The test author writes the tests
  from the spec before any code; a hook keeps the implementer from editing them. A test is the
  specification, so it is never bent to fit the code.
- **You stop the loop twice.** You approve the plan before any code, and you read
  the code at the end. Everything between runs on its own.
- **Opus where judgement matters, cheaper models where the plan is clear.** The
  plan and every check run on Opus; each task group runs on the model its plan
  mark names, and the main session takes a group over when it fails twice.
- **Nothing in your project.** Plans, logs, review files and caches live in one
  output folder per worktree; your repository only gets the code of the task.
- **Every part earns its place.** Each component has a recorded failure it
  prevents and a result that would justify removing it (kept in the plugin's
  source repository; the Evidence section below says how strong each is).

## Requirements

- macOS with Xcode: `xcodebuild`, `xcrun simctl`, `xcresulttool` and Xcode's
  `swift-format`. An XcodeGen project needs its `.xcodeproj` generated first
  (`xcodegen generate`); checked with XcodeGen 2.46.0.
- SwiftLint (`brew install swiftlint`), required: a project with a `.swiftlint.yml`
  and no `swiftlint` fails the gate's preflight, and the Lint hook tells you so on
  every Swift edit. Checked with SwiftLint 0.65.1.
- `python3` from Xcode's Command Line Tools, for `sdd-run` and the Stop hook
  (standard library only).
- The stock macOS bash 3.2 and git. Nothing else is installed or downloaded.
- Models: Opus for the plan and the checks; Sonnet or Haiku for task groups.

## Install

Enable it at local scope in each project and pin the tag, the same version on every
machine: `claude plugin marketplace add <git URL of this repository>#<tag>` and
`claude plugin install ios-dev@<marketplace name> --scope local`. Update with
`claude plugin update`.

Plans, decision logs and retros are written by Claude's file tools into the output
folder, outside the project, so a strict permission mode may ask each time. Allow
`Edit` and `Write` on `~/Developer/ios-dev-output/**` once in your user settings.

## The loop

```
/ios-dev:plan -> you approve the plan -> /ios-dev:implement -> you read the code
```

The loop has no release stage. `release` and `ios-release` are separate skills that
Claude cannot start: they run only when you type their command.

1. **Plan** (`/ios-dev:plan`, the main session on Opus at high effort): a spec
   with acceptance criteria when there is none, research, a collision audit, then
   a plan with discriminating test cases and task groups, each marked with its
   model. The `plan-critic` agent checks every plan before you see it.
2. **You approve the plan** in Claude Code's plan-mode dialog, with the critic's
   findings in front of you as points to decide.
3. **Implement** (`/ios-dev:implement`), group by group: the `test-author` agent
   writes the failing tests; the `implementer` agent, on the group's model, makes
   them pass; the main session reads its diff, runs the group's tests, sends a
   failed group back once, then takes it over; the group is committed; the test
   author runs deliberate mutants against it.
4. **Gate, once**, after the last group: the project's full gate. The Stop hook
   holds the turn to it.
5. **Review, once**, by the `code-reviewer` agent against the spec and the plan,
   then at most two repair rounds. A gate still red after three repairs, or a
   spec deviation still open, sends the task back to the plan once.
6. **Records**: the decision log, the retro, the requirements fold and the
   feedback entry; the Stop hook refuses to let the run end without them.
7. **You read the code**, with a report that lists the commits, the risk class,
   the criteria with their tests, and for a high-risk change the
   `code-explainer` walkthrough.

## Skills

### `plan`

`/ios-dev:plan [feature folder or task text]`. Writes the spec (when there is
none) and the plan in plan mode: business rules with their sources first, the
acceptance criteria, blast radius and risk class, non-functional requirements,
the approach with options and their cost when there is more than one, a test
table with discriminating cases, a PR chain for a change over 400 changed lines,
and task groups, each with `Model:`, `Files:`, `Pattern:` and `Tests:` lines.
Runs the `plan-critic` agent, shows you its findings, and saves the approved plan
as `<output>/specs/<feature>/plan.md`. Use the prefixed name: the bare `/plan` is
Claude Code's own command.

**When.** Before any code of a feature-size task (several files, several
acceptance criteria). Started as `/ios-dev:plan` it runs on Opus at high effort;
when Claude starts it on its own, the session keeps its model.

**Why.** Without a plan with discriminating cases, tests miss the edge cases a
plausible wrong build passes; without your approval, code gets written against a
plan you never saw; vague groups cannot be handed to a smaller model.

**Cost.** About 3.5k tokens of instructions, plus plan-mode research and the
critic's run.

### `implement`

`/ios-dev:implement [feature folder]`. Works through the approved plan's groups
(test author's red tests, the implementer's code, your session's supervision, a
commit, mutants), then runs the gate once, the review once, at most two repair
rounds, and writes the decision log, the retro and the requirements fold. Ends
with a report and the feedback entry.

**When.** After you approved a plan. Not for a one-file fix: plain Claude Code
does that faster and at least as well.

**Why.** Separate roles keep the tests honest; one gate and one review at the end
replace per-group reruns that caught nothing in measurements; the escalation
triggers stop the run before it widens the scope or weakens a criterion.

**Cost.** About 5k tokens of instructions, plus each agent's run per group and
the review.

### `testing`

Loaded by the test author (and by you when writing tests by hand): the scenario
matrix, the bug-finding quality gate with deliberate mutants that must fail, the
test budget and one owner per contract.

**When.** Whenever tests are written; the test author preloads it.

**Why.** Tests that pass on a mutant prove nothing; a test written from the code
instead of the spec only repeats the code.

**Cost.** About 1.7k tokens when loaded.

### `trace`

`/ios-dev:trace [specs folder or requirements file]`. Checks that every approved
requirement id is cited by at least one test and that no test cites an unknown or
retired id, and tells how to wire the same check into the project's CI.

**When.** Before review or a release, or when you ask whether every requirement is
tested.

**Why.** Requirements silently lose their tests over time; a citation check is
cheap and deterministic. A citation proves a test names a requirement, not that it
checks it: the mutants and the reviewer do that.

**Cost.** About 0.9k tokens.

### `release`

`/ios-dev:release`, only when you call it. Proposes the next semantic version from
the Conventional Commits, drafts user-facing notes, and creates the tag and the
GitHub Release only after you approve both.

**When.** When you cut a release, in any stack.

**Why.** Version numbers and notes drift when written by hand; publishing is
irreversible, so it waits for your approval.

**Cost.** About 1.3k tokens.

### `ios-release`

`/ios-dev:ios-release`, only when you call it. The store side: versioning and
build numbers, signing, upload, TestFlight and App Review, with your approval at
each stage (upload, review, publication).

**When.** After `/ios-dev:release`, to ship to TestFlight or the App Store.

**Why.** Store submissions fail on mismatched metadata and versions; each store
step is irreversible enough to need its own approval.

**Cost.** About 1.8k tokens, plus its reference files when read.

### `improve`

`/ios-dev:improve [question or complaint]`, only when you call it. Looks at the newest
feedback entries, tests a hypothesis for each deviation, separates a plugin cause from a
project, environment or personal one, and gives at most three proposals as neutral text to
copy; "no change needed" is a valid result. It also answers questions about how the plugin
works, from `DESIGN.md`. It changes nothing but `<output>/improvements.md`.

**When.** After a run that felt slow, expensive or wrong, or after several runs.

**Why.** Claude in your project knows how the run went but not why the plugin is built this
way; without both, a proposal repeats a rejected idea or trades quality for tokens.

**Cost.** Nothing until you type it; then about 0.9k tokens plus the sections it reads.

## Agents

### `plan-critic`

Read-only check of a plan before you approve it (Opus, high effort): missing
states, conflicts with existing code, unsourced business rules, uncovered
criteria, weakening steps without a discriminating test, unset non-functional
values, localization and accessibility gaps. Every finding cites a plan line or a
`file:line`; it never edits the plan, and only you weigh a finding.

**Why.** The author of a plan misses what it did not think of; a fresh, read-only
context finds those gaps before code exists, when they are cheapest.

**Cost.** About 1k tokens of instructions plus the plan and the code it reads.

### `test-author`

Writes a group's failing tests from the spec's acceptance criteria and the plan's
discriminating cases, before any code (Opus, high effort, preloads `testing`):
the tests, signature-only stubs so they compile, and the red run. Later it runs
the mutants on the committed code and writes the test a review finding needs. It
never writes production behaviour.

**Why.** When one context writes both, the tests encode the implementation's idea
instead of the spec, and a failing test gets quietly edited to pass.

**Cost.** About 0.9k tokens of instructions plus the spec, plan and code per group.

### `implementer`

Writes one group's production code (Sonnet by default, medium effort; the main
session passes the group's `Model:` mark, `haiku`, `sonnet` or `opus`, as the
Agent tool's `model` parameter, which takes precedence over the agent's own
setting). The smallest change in the group's files that passes its tests, copying
the pattern the plan names. It never writes or edits a test, never commits, and
reports what it could not do.

**Why.** Running every group on the main session's Opus costs the most; a clear
group on a cheaper model, with a supervisor that reads its diff and takes over
after two failures, keeps the quality while cutting the cost. If
`CLAUDE_CODE_SUBAGENT_MODEL_FORCE` is set, Claude Code ignores the mark.

**Cost.** About 0.8k tokens of instructions plus the group's spec, tests and code.

### `code-reviewer`

Independent review of the whole change (Opus, high effort, read-only) against the
spec, the plan and the request, not only the tests: tests that pass while the
specified behaviour is missing, edits to authored tests, coupling shifts,
scope outside the blast radius, leaks of personal data. Findings are `high`,
`medium` or `low`, each with evidence. For a change with a spec it is the review
that gates it; the built-in `/code-review` sees only the diff, suits only a small
change without a spec, and never replaces it.

**Why.** The author's own review shares its blind spots; a reviewer that reads the
spec catches code that matches the tests and misses the request.

**Cost.** About 3k tokens of instructions plus the diff and the records.

### `code-explainer`

Read-only walkthrough for your reading of the code (Opus, high effort): the files
in reading order, each criterion's path as `file:line` steps, the decisions and
the hunks to read in full; an architecture map for a change across modules. It
judges nothing.

**Why.** Reading a large diff in file order hides how a criterion flows through
it; the walkthrough makes your final read faster without replacing it.

**Cost.** About 0.7k tokens plus the change; `implement` runs it only for a large
or high-risk change.

## Hooks

### SessionStart hook

Runs `ios-verify session-start` at the start of each session in an attached
project: it prints the project's output folder, which Claude reads as context.

**Why.** Skills and agents need one agreed place for plans and logs outside the
project; without it they write into the repository.

**Cost.** Two lines of context per session; 10 s timeout.

### Lint hook

Runs `ios-verify lint-hook` after each `Edit` or `Write` of a Swift file in an
attached project: the file is linted with the project's own `.swift-format`,
`.swiftlint.yml` and SwiftLint baseline. It also records the file's path for the
session in `<output>/run/edits.tsv`, which tells the Stop hook what Claude changed.
A violation exits 2 and its lines go to
Claude, so it fixes the file at once; each violation is also counted for the
feedback. A project with a `.swiftlint.yml` and no `swiftlint` on `PATH` gets
"SwiftLint not installed: lint not run. Install it with: brew install swiftlint",
shown to you. Anything else is silent: another file type, a repository with no
`ios-verify.conf`, `.xcodeproj`, `.xcworkspace` or `project.yml` at its root, no
lint config, an excluded or generated file, or a missing `swift-format`.

**Why.** Style violations pile up across a task and hit the gate at the end as a
batch of fixes and reruns; feedback on each edit costs less.

**Cost.** Up to 40 lines of output per violating edit; 60 s timeout.

### Test guard

Runs `sdd-run test-guard` before each `Edit` or `Write` and when the `implementer`
agent starts and stops. That agent's edit of a test file is refused: a file in a
folder named `...Tests`, a file named `...Tests.swift`, or one the test author wrote.
When it finishes, its tests are compared with the tree it started on, so a change
made through a shell command is caught too: it is sent back once with the command
that undoes it, and if the change is still there you see which tests changed. Your
session, you and every other agent are not guarded.

**Why.** An implementer that can edit the tests can pass by weakening them; an
instruction alone does not prevent it. A production folder named `...Tests` is
refused too; the main session then makes that edit.

**Cost.** One short Python start per `Edit` or `Write`; no context unless it refuses.

### Stop hook

Runs `sdd-run stop-hook` at the end of each turn. In an iOS project (an
`.xcodeproj`, `.xcworkspace`, `project.yml` or `ios-verify.conf` at the root; a
Swift package alone is not one), when a Swift file that Claude wrote or edited in
this session (`Edit` or `Write`, recorded by the Lint hook in `<output>/run/edits.tsv`)
differs from the last green gate, it runs the gate itself (`ios-verify`, under a watchdog of
`IOS_DEV_STOP_GATE_SECONDS`, default 1080 s, at most 1100 s, inside the hook's
1200 s timeout; on the limit the whole process group is killed) and blocks the end
of the turn while it is red, with the end of the log; a red tree is gated once.
Only its own run or a full `ios-verify` gate counts as green, never a focused run
or another command. A turn that edited no Swift is not gated outside an implement
run, so your own uncommitted work, a pull or a branch switch costs no gate; Swift
changed through a shell command is gated only during a run. After three blocks in a
row it lets the turn end and shows you "gate red: not done" (or "gate timed out: not
done"), and later turns are not blocked on that tree until Claude edits Swift again.
It blocks with `{"decision": "block"}` and exit 0, never exit 2. If the hook itself fails, it
blocks once and then lets the turn end with "Stop hook error ... not done". It
works with the Bash tool denied and with no `sdd-run start`. During an implement
run it also refuses to end until the last full gate through `sdd-run gate` exited 0
on the current tree and, once every plan task is ticked, the feature records exist.
Elsewhere it does nothing. One gate runs at a time: with an `sdd-run gate` already
running, the hook waits for it and uses its result. A turn that only waits for a
subagent or a background gate is not gated; the next stop is. After `sdd-run stop`
the tree as it was then is not gated and you see the reason; a later edit is.

**Why.** An agent reports "done" on a red or never-run gate, above all when it
cannot run commands itself; the hook's verdict comes from an exit code, not from
the agent's text.

**Cost.** One gate run at the end of each turn that changed Swift (a build and the
unit tests); nothing for other turns.

## Scripts

### `ios-verify`

The gate around `xcodebuild` and the simulator, one bash 3.2 script: project
checks (device family, entitlements, App Intents localization, development
language), lint of the changed files with the project's own configs, build and
unit tests under a watchdog, an executed-test count from the result bundle, and
this worktree's own simulators. It also serves the hooks (`session-start`,
`lint-hook`) and prints the output folder (`output-dir`). It is on the Bash tool's
PATH while the plugin is enabled. Exit codes: 0 pass, 1 failure, 2 usage error, 78 setup
error, 124 timeout. The reference section below has every rule.

**Why.** `xcodebuild` can hang after its tests, exit 0 with no test run, or share
a simulator between sessions; a gate that names its ending and never turns a
timeout into a pass is what the hooks can trust.

**Cost.** No model tokens; a build and the tests per full run.

### `sdd-run`

The implement run's record, in Python's standard library: `start`, `gate -- <gate
command>` (runs the gate and records its exit code and tree), `stop "<reason>"`,
`end` (refuses without a full gate that exited 0 on the current tree, naming the next
command, and while a feature record is missing), `count` (review findings for
the feedback), `status`, `metrics` (the fix share of the Conventional Commits and
the escaped defects) and `stop-hook`. A run that ends or stops writes the feedback
entry.

**Why.** "The gate passed" must be a recorded exit code on the current tree, not a
claim in the agent's text; the run record is what the Stop hook checks.

**Cost.** No model tokens.

## What runs on your Mac

| Component | When it runs | Reads | Writes or deletes | Network |
|---|---|---|---|---|
| `ios-verify` (bash 3.2) | on demand; after each Swift `Edit` or `Write` (Lint hook); by the Stop hook | the project tree, its lint configs and `ios-verify.conf` | the output folder only; creates and deletes its own simulator clones | none |
| `sdd-run` (Python standard library) | on demand; before each `Edit` or `Write` and around the `implementer` agent (Test guard); at the end of each turn (Stop hook) | the repository's git state, the plan and feature records in the output folder | the output folder only (the tree fingerprint's git objects go to `<output>/tmp`, never to `.git`) | none |
| skills and agents | when invoked | text the session reads | nothing by themselves | none |
| MCP servers | none shipped | | | |

No credentials, no network calls, no downloads and no telemetry. The feedback file
stays on your Mac until you send it.

## Files it writes

Everything goes under `~/Developer/ios-dev-output/` (`IOS_DEV_OUTPUT` moves it),
one folder per worktree, `<output>` = `<repo>-<hash of its physical path>`:

| What | Where |
|---|---|
| gate logs, `.xcresult` bundles, result, summaries | `<output>/verify/` |
| DerivedData | `<output>/verify/DerivedData` |
| SwiftLint cache | `<output>/verify/swiftlint-cache` |
| temporary git index | `<output>/verify/tmp`, `<output>/run/tmp` |
| spec, plan, decision log, retro | `<output>/specs/<feature>/` |
| review files, runtime evidence | `<output>/review/` |
| implement run state, Stop-hook gate log | `<output>/run/` |
| per-task feedback | `<output>/feedback.md` |
| proposals of `improve` | `<output>/improvements.md` |
| simulators `ios-verify` created | `ios-dev-output/simulators/` |

The project tree, its `.gitignore` and its `.git` folder are never written.
`ios-verify output-dir` prints `<output>`. A removed worktree's verify folder and
simulators are deleted on the next run; its plans stay. Only Xcode's own
`~/Library/Developer` (simulators, Xcode's logs) is outside the output folder, as
it is for any build on the Mac.

**Feedback.** Each implement run that ends (`sdd-run end`) or stops (`sdd-run stop`)
adds a dated entry at the top of `<output>/feedback.md`, newest first. It opens with
`Unplanned`: what the cycle did that the plugin does not expect (a missing or misplaced
step, a reviewer not on Opus, fewer tests, repeated red gates, calls or agents, silent
gaps, polling, a very large context, a git hook bypassed, test-guard refusals,
leftovers), each with a count and a time; `none` when no rule matched, `not checked`
where the data is missing. It only reports. Then a log of the run in order, then the
totals: the guards
that fired (Stop-hook blocks and releases, red gates, gate timeouts, lint-hook
findings, review findings by severity) and each plan group's model, returns and
takeover. Fixed words and numbers only: no code, names, paths or the stop reason, so the file can
leave the machine as feedback on the plugin.

## The improvement loop

1. A run ends and leaves its entry in `feedback.md`.
2. You type `/ios-dev:improve`. Claude weighs the entry against `DESIGN.md` and writes its
   proposals to `improvements.md`. A script refuses a text that still holds code, paths or
   names it can recognise.
3. You read the text, since no script knows every name, and paste it to the plugin's maintainer.
4. The change is made and tested in the plugin's own repository and reaches you as a new
   version. Nothing edits the installed plugin.

## Without the Bash tool

Hooks run outside the Bash tool and its sandbox, so the guards hold when Bash is
denied.

| Mode | What works |
|---|---|
| Bash allowed | everything; Claude also runs the gate on demand |
| Bash denied, hooks allowed | everything except on-demand runs: the gate runs at the end of each turn that changed Swift, and the Lint hook after each edit |
| plugin hooks blocked by managed settings | skills and agents only; run `ios-verify` in Terminal yourself |

The Bash tool moves a command to the background after 2 minutes: Claude runs the
full gate with `run_in_background` and waits for it, and a focused run with
`timeout: 600000`.

## Evidence

How strong the reason for each guard is, so you know what is proven and what is
a design choice:

| Guarded failure | Guard | Evidence |
|---|---|---|
| tests miss the cases a plausible wrong build passes | `plan` discriminating cases, `test-author` red run | measured: an eval run on iOS feature cases (Opus 5.5, high effort) |
| tests that pass on deliberate mutants | `testing` quality gate | measured: the same eval run |
| the author's blind spots reach the owner | one `code-reviewer` pass, two repair rounds | measured: the same eval run (the spec-first check not yet) |
| lint violations piling up to the end | gate lint of touched files; Lint hook | measured for the gate's lint; the hook is not yet measured |
| `xcodebuild` hangs or reports 0 tests as a pass | watchdog, executed-test count | measured for the watchdog; the count is a gate rule |
| the turn ends on a red gate during an implement run | Stop hook with the run record | live observation in one real project |
| a plan with unseen gaps | `plan-critic` | a completeness run on a trap case (4 runs) |
| "done" on a red gate with Bash denied | Stop hook runs the gate itself | design requirement, not yet observed at work |
| the code passes because its author weakened a test | Test guard on the `implementer` | design requirement, not yet observed |
| every group on the most expensive model | `implementer` per group mark, supervision | design requirement, not yet measured |
| files left in the work project | one output folder | resource rule, checked by tests |
| no record of which guards fired at work | feedback entry | design requirement |
| loop used where it does not pay | feature-size only | measured: on small tickets the loop added cost and behaviour beyond the spec |

## `ios-verify` reference

```
ios-verify                      project checks, lint, build, unit tests
ios-verify --only-testing T     one test (red-first runs); no lint, no project checks
ios-verify --ui                 also the UI scheme
ios-verify lint [--all] [--fix] swift-format and swiftlint only
ios-verify baseline             record existing SwiftLint violations once (relative paths)
ios-verify checks               device family, App Group entitlements and App Intents localization only
ios-verify destination [run]    the xcodebuild destination of this worktree's own simulator
ios-verify run-sim [-- ARGS]    build, install and launch on the run simulator (ARGS, else run_args)
ios-verify watch -- COMMAND     any long command under the watchdog
ios-verify result [--committed]  is the last full gate's pass valid for this tree (and HEAD)?
ios-verify cleanup              delete this worktree's simulators and DerivedData
ios-verify lint-hook            the PostToolUse hook's entry (JSON on stdin), below
```

**Gate result.** Every full gate (never a focused `--only-testing` run) writes
`<output>/verify/result`: its exit status and a fingerprint of the tree it ran on, the
git tree of every tracked file and every untracked one that is not ignored. `ios-verify result`
exits 0 only when that gate passed and the current tree has the same fingerprint;
with `--committed` the HEAD commit must hold that tree too, so an uncommitted change
or a `reset --soft` after the gate is refused. A tree edited while the gate runs is
recorded as not bound; a `--fix` gate binds to its end tree; a gate that is killed
records 129, 130 or 143; outside git, or when git cannot read the tree, nothing is
bound. With `IOS_VERIFY_ROOT` a subfolder, only that subfolder is fingerprinted.

**Test count.** An exit 0 from `xcodebuild` is not a pass by itself: after each test
run the gate reads the executed-test counts from the result bundle
(`xcrun xcresulttool get test-results summary`, never from the log, where XCTest and
Swift Testing report separately), prints `tests: N passed, M skipped, K failed`, and
fails when no test executed (no test in the scheme, an `--only-testing` filter that
matched nothing, every test skipped) or the bundle cannot be read. The one exception
is a test run that the watchdog ended after every expected run passed (below): xcodebuild
never finished that bundle, so the count comes from those summaries and the output
says so.

**Project checks** (from `xcodebuild -showBuildSettings`, for every build configuration,
custom ones included; for a workspace the configurations of its member projects):
every iOS app and extension target (a multiplatform target with `SDKROOT = auto` counts when its `SUPPORTED_PLATFORMS` include `iphoneos`) has `TARGETED_DEVICE_FAMILY` equal to `device_family`
(default `1`); an entitlements file a target references exists, and a
`com.apple.security.application-groups` array it declares is not empty.
`require_app_group=true` additionally demands that every app and extension declares
one. `check_entitlements=false` turns the entitlement checks off.

**App Intents localization** (from the repository's files, when it has an
`AppShortcutsProvider`, a `LocalizedStringResource` or an `AppShortcuts.xcstrings`):
every string in a `phrases: [...]` list has a key in an `AppShortcuts.xcstrings`
(`\(.applicationName)` is the catalog's `${applicationName}`); every key there is
translated (state `translated`) for each app locale, which is the source language and
every localization language of the project's other String Catalogs (an XcodeGen
project commits no `project.pbxproj` to read regions from); and every App Intent
`title` key (`static let title: LocalizedStringResource = "..."`, no `table:`) exists
in the nearest String Catalog: the first folder, from the intent's own up to the
root, whose tree holds a catalog other than `AppShortcuts.xcstrings`.
The same check holds the development language to English: every String Catalog's
`sourceLanguage`, an XcodeGen `project.yml`'s `developmentLanguage` and every
`project.pbxproj` `developmentRegion` must be `en`, or the language the conf names in
`development_language=`.
`check_localization=false` turns both checks off. The catalogs are read with
`osascript -l JavaScript`, which ships with macOS.

**Lint** runs only with the project's own rules: `swift-format lint --strict` with
the `.swift-format` and `swiftlint lint --strict --force-exclude` with the
`.swiftlint.yml` committed in the repository root. The plugin ships no lint config;
a project without one of the two files skips that linter, and the output says so.
Only the Swift files changed against the merge base can fail the lint. The base is
the first of `origin/main`, `origin/HEAD`, `origin/master`, `main`, `master` that
resolves, else the branch's tracked upstream when it is a different branch
(`--track origin/develop`); `--base REF` chooses one (a branch, a tag or a commit;
an unknown ref is an error). With no base (a shallow clone, a `trunk` without
origin) the lint exits 78 (a setup error) and asks for `--base REF` or `--all`; it never passes.
`--all` lints the whole tree. A
violation in a file the change did not touch never fails it. When `.swiftlint.yml`,
`.swift-format`, the baseline or `ios-verify.conf` changed against the base, the
untouched files are linted too and their violations are listed as pre-existing,
not failing (the output names the log). The `excluded:`
paths of the `.swiftlint.yml` (block or one-line list, taken from the repository root
as SwiftLint does) also apply to swift-format. CI uses the same committed files (see
`ci/README.md` in the repository).

**Baseline for existing code.** A project whose code already breaks a limit records the
violations once with `ios-verify baseline` and commits the file it writes. Do not use
plain `swiftlint --write-baseline`: it stores absolute paths that match on no other
machine and expose the home folder, while `ios-verify baseline` writes
repository-relative ones. While the file exists (the name is
`swiftlint_baseline` in the conf, relative to the repository root or absolute)
`ios-verify` passes `--baseline` and only new
violations fail. swift-format has no baseline; use the project's own `.swift-format`.
SwiftLint matches baseline entries by their reason text, which contains the line count
("... currently spans 187 lines"): changing a baselined type or function either shrinks
it below the limit or needs `ios-verify baseline` re-run in the same commit.

**Baseline growth check.** The baseline's count per rule may only go down. SwiftLint
never checks whether its baseline grew, so without this check re-recording the
baseline after writing new violations would freeze them too. When the baseline changed
against the base, the lint stage counts its entries per rule id (the reason text
changes between SwiftLint versions; a rule id changes only when SwiftLint renames the
rule, and the new id then counts from zero) and fails (exit 1) for a rule that has
more than the base's baseline had, printing
`baseline grew: <rule>: <before> -> <after>`, even when no Swift file changed. Per
rule, so fixing old sites of one rule never pays for new sites of another. A rule the
base's baseline did not hold enters it with any count only when this change names the
rule on an added line of `.swiftlint.yml` (`baseline adopted: <rule> <n>`); any other
edit of that file adopts nothing, and a rule that already had entries never grows,
named or not. A baseline the base did not have is a first recording and passes
(`baseline: first recorded, <n> entries`). A baseline moved to a new path, or a conf
that now names another baseline file, is compared with the one the base's
`ios-verify.conf` named. With `--all` (the gate or `ios-verify lint --all`) there is
no base, so no growth check. A baseline outside the repository (an absolute
`swiftlint_baseline`, or a relative one whose `..` leaves it) cannot be compared with
the base: the lint prints `baseline growth check skipped`.

To turn a pattern a review rejected into a rule: use an existing SwiftLint rule when
one catches it, else a regex rule under `custom_rules:` in `.swiftlint.yml` (official
SwiftLint builds run those; Swift-based custom rules need a Bazel build of SwiftLint).
Add the rule, run `ios-verify baseline` and commit both in one change: the existing
sites are frozen, new ones fail, and later changes fix the frozen sites a few at a
time while the count goes down. Never bulk-fix the frozen sites in the change that
adds the rule.

**Watchdog.** Every `xcodebuild` runs in its own process group and ends on the first of:
its own exit; a final result marker (`** TEST EXECUTE SUCCEEDED **`, `** BUILD FAILED **`)
followed by 20 s of silence (test-suite summaries never count: they appear per bundle,
before later suites have run); 120 s without output and without CPU; a cap (build 10 min,
unit tests 5 min, UI tests 8 min, `-list` and `-showBuildSettings` queries 2 min).
xcodebuild sometimes hangs after its tests, with no final marker and an unfinished
result bundle. A test run that reaches the idle limit therefore passes only when all
of these hold, and is a timeout otherwise:

- the one `.xctestrun` that build-for-testing wrote under
  the worktree's DerivedData `Build/Products/` is readable and has no repetition or
  iteration setting, and `xcodebuild_flags` has none of `-test-iterations`,
  `-test-repetition-relaunch-enabled`, `-retry-tests-on-failure`,
  `-run-tests-until-failure`; it gives the expected bundle runs, its test targets
  times its test-plan configurations, narrowed by `--only-testing`;
- each expected run has its XCTest top-level suite (`All tests` or `Selected tests`),
  started and passed; a bundle that prints its own `<Target>.xctest` suite did so once
  per expected run, and the top-level suites without one match the other targets' runs;
- each of those runs has a Swift Testing run that started and printed
  `✔ Test run with N tests ... passed`;
- no failure anywhere (a `FAILED` marker, a `✘` line, a failed suite or test case, a
  nonzero XCTest failure count, `encountered an error`, `Testing failed`, `Early
  unexpected exit`, `Test crashed with signal`, `Restarting after unexpected exit`),
  no runner-hang or launch-flake text (those keep their own retry), and more than
  zero tests passed.

The count then comes from those summaries. Limits: the log cannot tell which target
a top-level suite without a bundle suite belongs to, so the gate trusts that, with no
repetition and no restart, each such suite is a different expected target; a project
whose XCTest-only bundles print no Swift Testing run, or that runs tests in parallel
(no top-level suite), keeps the timeout; and a test that prints a line forged at the
start of a line exactly like a summary could still pass for one. The idle limit and the caps scale with the machine's load: they are multiplied by the 1-minute load
average divided by the CPU count, never by less than 1 and at most by 4
(`IOS_VERIFY_LOAD_SCALE_MAX`, itself at least 1); the gate prints the limits and the load it saw. The
ending is named in the output, and a timeout never exits 0. `xcrun simctl` calls are not
watched. Per-test timeouts (30 s default, 60 s maximum) are passed to every test run.
Settings by environment variable: `IOS_VERIFY_IDLE_SECONDS`, `IOS_VERIFY_GRACE_SECONDS`,
`IOS_VERIFY_BUILD_CAP_SECONDS`, `IOS_VERIFY_UNIT_CAP_SECONDS`, `IOS_VERIFY_UI_CAP_SECONDS`,
`IOS_VERIFY_QUERY_CAP_SECONDS` (a value set this way is used as given, not scaled; the
`build_cap_seconds`, `unit_cap_seconds` and `ui_cap_seconds` keys of `ios-verify.conf` set the
three caps too, as positive whole seconds, and the environment variable wins);
`IOS_VERIFY_DESTINATION` pins a destination, which is never erased.

**The project's own gate.** When `ios-verify.conf` names `gate_command`, plain
`ios-verify` runs that command from the repository root under the watchdog (cap:
build plus unit-test cap; a result marker never ends it early) instead of its own
checks, lint, build and tests, and adds no lint rules of its own. Its exit status
decides: 0 passes, any other fails with exit 1, a timeout exits 124. `--ui` still
runs the UI scheme afterwards; `--only-testing` focused runs still go through
`xcodebuild`. `--all`, `--base` and `--fix` shape the plugin's own lint, so with
`gate_command` they are a usage error (exit 2); `ios-verify lint` still takes them.
A `gate_command` that fails is exit 1 whatever its own status was (78 is reserved for
setup errors).
A conf value loses its outer quotes only when they wrap the whole value, so
`gate_command=./ci_scripts/verify.sh "two words"` keeps its quoted argument.
`swiftlint` and `swift-format` are needed only when a lint stage runs and the
project has the matching config.

Each worktree gets its own simulators, named `ios-verify <scheme> <key>` and the same
with ` tests`, where the key is the worktree's folder name and a checksum of its path,
so two worktrees with the same folder name never share one; they are created on first
use, reused for the rest of the task and never shared. A device named by the folder
alone (before 0.8.1) is never adopted or deleted: remove it by hand with
`xcrun simctl delete <udid>` once its task is over. Every device ios-verify creates or finds by that name is
registered with its worktree's path in `ios-dev-output/simulators/<key>`.
`ios-verify cleanup` deletes this worktree's devices, DerivedData and result bundles
and keeps its logs (the implement skill runs it when the task ends), and every `ios-verify` gate, `destination` or
`run-sim` run first deletes the devices, DerivedData and logs of each registered
worktree whose folder no longer exists, so a removed worktree leaves no orphan
device; its plans and feature records stay. A
worktree on an unmounted volume counts as removed. A device pinned with
`IOS_VERIFY_DESTINATION` is never registered or deleted, nor is a device another live
worktree lists. A pinned worktree is still registered, so its DerivedData goes with it. A `build/verify/DerivedData`
left by ios-verify before 0.6.0 is deleted on the first run.
A leftover app instance is stopped before a test run, and a test runner that hangs
before connecting is retried once on an erased device; a "Simulator device failed to launch" is retried once after shutting the device down.

## Configuration

Environment variables (set them in your shell or in Claude Code's `env` settings):

| Variable | Default | What it changes |
|---|---|---|
| `IOS_DEV_OUTPUT` | `~/Developer/ios-dev-output` | the base of every output folder |
| `IOS_DEV_STOP_GATE_SECONDS` | `1080` | the Stop hook's watchdog on its own gate run; capped at 1100 s, under the hook's 1200 s timeout |
| `IOS_DEV_DISK_LIMIT_MB` | `5120` | the output folder's size that gets a line in `feedback.md` |
| `IOS_VERIFY_IDLE_SECONDS`, `IOS_VERIFY_GRACE_SECONDS` | scaled by load | the gate's idle limit and the silence after a final marker |
| `IOS_VERIFY_BUILD_CAP_SECONDS`, `IOS_VERIFY_UNIT_CAP_SECONDS`, `IOS_VERIFY_UI_CAP_SECONDS`, `IOS_VERIFY_QUERY_CAP_SECONDS` | 10, 5, 8, 2 min | the caps per `xcodebuild` kind |
| `IOS_VERIFY_LOAD_SCALE_MAX` | `4` | the most the load may stretch the limits |
| `IOS_VERIFY_DESTINATION` | none | pins a destination, never erased or deleted |
| `IOS_VERIFY_ROOT` | the repository root | the folder the gate runs in |

`ios-verify.conf` in the repository root: `key=value`, one per line; lines starting
with `#` are comments, there are no inline comments. With one project or workspace
and one scheme in the root, no conf is needed.

```
# The project's own gate: plain `ios-verify` runs it instead of its own stages.
#gate_command=./ci_scripts/verify.sh

# What to build.
scheme=MyApp
project=MyApp.xcodeproj
#workspace=MyApp.xcworkspace

# This worktree's own simulator is created on demand from these.
device=iPhone 17
os=27.0

# TARGETED_DEVICE_FAMILY every app and extension target must have: 1 is iPhone only,
# "1,2" iPhone and iPad. "any" turns the check off.
device_family=1

# The UI-test scheme that `ios-verify --ui` runs after the unit tests.
#ui_scheme=MyAppUITests

# Launch arguments `ios-verify run-sim` passes when none follow `--` (a word list):
# the app's fixture state for runtime checks.
#run_args=-UseFixtureData YES

# App Group entitlements: an empty array always fails. require_app_group=true also
# fails an app or extension that declares none; check_entitlements=false turns the
# entitlement checks off.
#require_app_group=true
#check_entitlements=false

# App Shortcuts phrases and App Intent titles must be in the String Catalogs, and the
# development language is English (development_language= names another).
#check_localization=false
#development_language=en

# Violations recorded once with `ios-verify baseline`; only new ones fail.
# A path relative to the repository root, or absolute.
#swiftlint_baseline=.swiftlint.baseline.json

# Extra xcodebuild arguments, appended to every run (a word list).
#xcodebuild_flags=-parallel-testing-enabled NO

# Time caps in seconds (positive whole numbers, used as given, not scaled by load; the
# IOS_VERIFY_*_CAP_SECONDS environment variables win). A cap hit exits 124 and names its key.
#build_cap_seconds=1200
#unit_cap_seconds=900
#ui_cap_seconds=900

# A declined requirements layer: plan stops proposing one.
#requirements_layer=none
```

`feedback.md` (at the end of an implement run) also reports, from the transcripts, per model for
the main session and each subagent type: input, output, cache read, cache write and messages, the
median and maximum context per main turn, the minutes waiting for the person, and a NOT OPUS line
for a code-reviewer, plan-critic or test-author that did not run on Opus or whose model is
unknown. Agent types and models outside a fixed list read `other`, so no company name leaves with
the file. A transcript shape it does not know gives `not available`.

Exit codes of `ios-verify`: 0 pass, 1 failure, 2 usage error, 78 setup error (the output
names the reason and the conf line that fixes it; the Stop hook shows it and neither calls it
a red gate nor blocks on it, but an implement run cannot end on it), 124 timeout. `ios-verify hook-check` reports whether the project's pre-commit
hook passes with nothing staged (`IOS_VERIFY_HOOK_CAP_SECONDS`, 120 s; git 2.36 or later);
the hook's checks on staged files are not exercised. Every test run leaves
`<output>/verify/runs/<n>-<kind>/run.json`; a focused run writes `focused.log` and
`focused.xcresult`, never over the full gate's `tests.log` and `tests.xcresult`.

## Simulator guide

Several sessions can work on one Mac at once, and `ios-verify` gives each worktree
simulators of its own. Build and launch through `ios-verify run-sim` (launch
arguments after `--`, else the conf's `run_args`); never through
`build_run_sim`, `build_sim` or `launch_app_sim`, which pick their own simulator and
run without the watchdog. `ios-verify destination run` prints the run device
(`platform=iOS Simulator,id=<udid>`). Never select a device because it is booted: it
may belong to another session. Never attach to, boot, erase or shut down another
app's device. With XcodeBuildMCP, call `session_set_defaults` with `simulatorId` set
to the app's own UDID before any UI, screenshot or log call. Without tools,
`xcrun simctl io <udid> screenshot <file>` and
`xcrun simctl spawn <udid> log show --last 10m --predicate 'subsystem == "<bundle id>"'`
work on the app's own device.

### Xcode's MCP tools (xcode-tools)

Xcode's own MCP server (`xcode-tools`, configured as `xcrun mcpbridge`) runs
headless, apart from any Xcode window the owner has open.

- Use it to run and view the app on a chosen destination (an iPhone Duo device
  included), read its console, render SwiftUI previews (`RenderPreview`, no
  simulator) and run a few tests inside Xcode (`GetTestList`, `RunSomeTests`).
- Use `ios-verify` for the gate, builds and full test runs; an xcode-tools
  result is never gate evidence.

Call order; pass the returned `workspaceIdentifier` to every later call:

1. `XcodeOpenWorkspace` with your own checkout's `.xcworkspace` or
   `.xcodeproj`.
2. `XcodeListRunDestinations`. It lists every session's simulators and the
   physical devices; the active destination may be another session's device.
3. `XcodeSwitchRunDestination` with the `displayTitle` of your own device,
   `ios-verify <scheme> <worktree directory>`, or the same name plus ` duo` for
   iPhone Duo. Do this before every run or test; `XcodeSwitchScheme` only if
   the scheme is wrong.
4. `RunProject` (`attachDebugger` only when you need the debugger).
5. `GetConsoleOutput` for the app's output.
6. `StopProject`.
7. `XcodeCloseWorkspace` when you are done.

Rules:

- Never create or clone a simulator. If your device is missing from the list,
  run `ios-verify run-sim` once (it creates the run device) or ask the owner;
  the ` duo` device is the owner's.
- Never run on a physical device unless the owner asks.
- Never switch the destination or scheme of a workspace you did not open.
- The iPhone Duo fold posture has no simctl or xcode-tools command: ask the
  owner to change it in Device Hub.
- "This agent isn't approved ... Call XcodeOpenWorkspace ... first": the
  agent or the folder is not approved yet. `XcodeOpenWorkspace` records the
  request; stop and ask the owner to approve that request and, if
  needed, to permit the folder with
  `sudo xcrun mcp-server allow-folder <dir> --always`. Retry after that.

## Usage patterns

- **A new feature**: `/ios-dev:plan <the ticket text>`, answer its questions,
  approve the plan, then `/ios-dev:implement <feature folder>`; read the report and
  the code.
- **A plan you want to change before code**: say so at the plan-mode dialog; the
  plan is revised and the critic runs again.
- **A group mark you do not trust**: raise it in the plan (`Model: opus`) before you
  approve; the main session runs the group on the mark the approved plan holds.
- **A task that went wrong**: the run hands it back to the plan once with
  `rework.md`; a second failure ends with a report for you.
- **Just a check**: `ios-verify` in a terminal or by Claude runs the full gate;
  `ios-verify --only-testing <Target/Type/test>` runs one test.

## Best practices

- Keep `.swiftlint.yml` and `.swift-format` committed: the plugin lints only with
  them, and a missing file skips that linter.
- Record existing violations once with `ios-verify baseline`, so only new ones fail.
- Name the gate command in the project's CLAUDE.md or AGENTS.md when it is not
  plain `ios-verify` (`gate_command=` in `ios-verify.conf`).
- Keep a product description (`docs/product.md` by default) and a requirements
  layer: the plan reads them first and `implement` folds each feature into them.
- Read `<output>/feedback.md` after a few tasks: it shows which guards fired and
  which group models needed help.

## When to use and when not

Use the loop for feature-size work: several files and several acceptance criteria.
A small bug fix or a one-file ticket goes faster and at least as well with plain
Claude Code: in an eval run (Opus 5.5 high, 3 runs per arm) the loop added
quality only on the feature case, at about 2.4 times the cost, and on small
tickets it pushed agents to build behaviour beyond the spec. The hooks still run
for plain work in an iOS project: the Stop hook gates any turn in which Claude
edited Swift.

The gate is always the project's own command (the one its CLAUDE.md or AGENTS.md
names); the plugin adds no lint rules of its own. Specs and plans live in
`<output>/specs/<feature>/` in GitHub Spec Kit's layout, never in the project; a
team that keeps specs in its tracker points the plan skill there.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| "SwiftLint not installed: lint not run" on each edit | the project has `.swiftlint.yml` and no `swiftlint` on `PATH`: `brew install swiftlint` |
| "gate red: not done" after a turn | the Stop hook blocked three times and the gate is still failing: read the log it names in `<output>/run/stop-gate.log` |
| "gate timed out: not done" | the gate passed `IOS_DEV_STOP_GATE_SECONDS`: raise it (at most 1100), or run `ios-verify` in a terminal to see which stage is slow |
| the turn will not end during an implement run | the last gate through `sdd-run gate` was red, the tree changed since, or a feature record is missing; the hook names which. After three failed repairs: `sdd-run stop "<reason>"` |
| Claude asks for permission on every plan file | allow `Edit` and `Write` on `~/Developer/ios-dev-output/**` once in your user settings |
| the lint exits 78 asking for `--base` | no base branch resolves (a shallow clone): pass `--base <ref>` or `--all` |
| a simulator is missing or stuck | `ios-verify cleanup` deletes this worktree's simulators and DerivedData; the next gate recreates them |
| where are the logs? | `ios-verify output-dir` prints the folder |

## Version

The version is in `.claude-plugin/plugin.json`; the changes of each version are in
the source repository's CHANGELOG. Pin a tag when you install, and update every
machine to the same tag. License: MIT (`LICENSE` in the plugin folder).

