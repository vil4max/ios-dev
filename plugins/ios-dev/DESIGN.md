# How ios-dev works and why

For a Claude that has only the installed plugin. Nothing loads this file automatically.
Read the index, then only the section you need (the Read tool's `offset` and `limit`).
Where this file and the code differ, the code is right and the difference is a finding.

| Line | Section | Read it to |
|---|---|---|
| 24 | 1. The idea | judge whether a proposal fits the plugin |
| 51 | 2. The cycle | see who does what, on which model, and what it leaves behind |
| 90 | 3. File map | find the code or the record behind a claim |
| 122 | 4. Components | learn why a part exists, how strong its evidence is, what would remove it |
| 169 | 5. Hooks, exit codes, state | explain a block, a release or a refusal |
| 246 | 6. Unplanned rules | judge whether a line in feedback.md is real |
| 275 | 7. Configuration | find out whether a setting already solves it |
| 325 | 8. Tried and rejected | avoid proposing something again |
| 347 | 9. Known gaps | see what is already known to be missing |
| 370 | 10. Economy | work on cost without cutting quality |
| 402 | 11. A good proposal | write one |

Evidence words used below. **Measured**: compared runs, or a count over several runs.
**Observed once**: seen in one real run. **Reasoned**: a design argument, nothing seen yet.

## 1. The idea

An agent writes code well and judges its own work badly. It reports "done" on a red gate,
bends a test to fit the code, widens the task, and cannot see its own blind spots. The
plugin gives each of those judgements to something else: a person, another role, or code.

- **A person approves the plan.** It is the one planned stop before code. The plan holds the
  business rules with their sources, the criteria, the blast radius and the risks, so a wrong
  idea is refused while it is still text. The person also reads the code at the end.
- **Tests first, by a separate author.** The test author works from the spec and never sees an
  implementation idea. The implementer may not touch the tests. Otherwise a test repeats the
  code's idea, or is quietly weakened.
- **Code enforces, prose explains.** An instruction is followed most of the time; an exit code
  is followed every time. What must always hold is a hook or a refusal. What needs judgement
  stays in a skill.
- **Evidence over claims.** "The gate passed" is a recorded exit code bound to a fingerprint of
  the tree. "The test fails without the code" is a saved red log. "Nothing found" needs a
  second search. A timeout is never a pass, and missing data is "not checked", never "fine".
- **Quality is never traded for tokens.** Cost is cut where a measurement showed no value:
  gates after every group, knowledge files nobody opened, a lint of untouched files. A step
  that finds defects stays, even when it is expensive.
- **The project owns its rules.** The plugin ships no coding rules, no lint config and no
  platform knowledge. It writes nothing into the project outside the approved task.

The loop is for feature-size work. On small tickets it was measured to do worse than plain
Claude Code (section 4), so a one-file fix does not use it.

## 2. The cycle

`<output>` is one folder per worktree outside the project; `ios-verify output-dir` prints it.
"Main" is the person's session. Its model is whatever the person chose.

| Step | Who, model | Writes |
|---|---|---|
| Spec: the request quoted unchanged, criteria `AC-n`, non-functional values | Main in `/ios-dev:plan`; Opus, high effort, when the person types the command | `<output>/specs/<feature>/spec.md` |
| `ios-verify checks`, `ios-verify hook-check`, then the baseline: the full gate on the untouched tree | Main | `<output>/verify/baseline.log`, `verify/runs/` |
| Research, collision audit, plan text | Main in plan mode, with the Explore agent | nothing yet |
| Critique of every plan, once | `plan-critic`, Opus, high effort, read-only | findings, copied unchanged into "Points to decide" |
| Approval | the person | `plan.md` with a `Decision:` line per point |
| `sdd-run start <feature>`, task branch, `Base:` line | Main in `/ios-dev:implement` | `<output>/run/run.json` |
| Per group, red: failing tests and signature-only stubs | `test-author`, Opus, high effort | tests, `verify/red-g<N>.log` |
| Per group, green: the smallest change that passes | `implementer`, the group's `Model:` mark (default Sonnet, medium effort) | production code |
| Per group, supervise: read the diff, rerun the tests; one return, then takeover; commit | Main | `Ran:` line in `plan.md`, one commit |
| Per group, mutants: deliberate wrong builds must fail | `test-author` | sharper tests, their own commit; logs in `verify/mutants-g<N>/` |
| Fold the criteria into the project's requirements layer and product description | Main | the project's docs, unless the plan says `none` |
| One full gate, at most three repairs | Main, `sdd-run gate -- ios-verify --base <Base>` | `run/gate.json`, `verify/runs/` |
| Runtime evidence for a visible change | Main | `<output>/review/runtime/` |
| Review against the spec; at most two repair rounds, each with a full gate | `code-reviewer`, Opus, high effort, read-only | findings |
| Decision log, retro with 0 to 3 proposals | Main | `decisions.md`, `retro.md` |
| Map or walkthrough, only for a large or high-risk change | `code-explainer`, Opus, high effort, read-only | `<output>/review/` |
| `sdd-run end`, report, `ios-verify cleanup` | Main | an entry at the top of `<output>/feedback.md` |

Ways out of the cycle:

- **Escalation.** Stop and ask when the change needs something outside the blast radius, reaches
  a high-risk area the plan did not class as high, needs an unlisted dependency or build
  setting, passes only with a weakened criterion, or spends its budget (more groups than
  planned plus one, or more than twice the listed files).
- **Rework.** A gate still red after three repairs, or a spec deviation still open after two
  repair rounds, returns to the plan once per feature, with a new critique and approval.
- **Stop.** `sdd-run stop "<reason>"` ends a run that cannot finish. It is the honest ending,
  not a failure of the tool.

After the loop, when the person asks: `trace` checks that every requirement id is cited by a
test, `release` cuts a version, `ios-release` goes to the store.

## 3. File map

In the plugin:

| Path | What it is |
|---|---|
| `skills/plan/SKILL.md` with `references/` | planning; the references load only on a rework or a weakening step |
| `skills/implement/SKILL.md` with `references/` | the cycle from start to report |
| `skills/testing/SKILL.md` | how to write tests that find bugs; preloaded by the test author |
| `skills/trace/`, `skills/release/`, `skills/ios-release/` | requirement trace, version and notes, store |
| `skills/improve/` | the improvement loop; `scripts/records.py` counts records and checks a text |
| `agents/*.md` | five agents; model, effort and tools are in each frontmatter |
| `bin/ios-verify` | the gate, bash 3.2: checks, lint, build, tests, watchdog, simulators |
| `bin/sdd-run` | the run record, Stop hook, test guard and feedback; Python standard library |
| `hooks/hooks.json` | which event runs which command |
| `README.md` | the person's manual, with the exact rules of every gate stage |

In `<output>`:

| Path | What it is |
|---|---|
| `feedback.md` | one entry per closed run: Unplanned, the log, totals; fixed words and numbers |
| `improvements.md` | what `/ios-dev:improve` proposed, newest first |
| `specs/<feature>/` | spec, plan, decisions, retro, test-edits, rework |
| `verify/runs/<n>-<kind>/run.json` | one test run: kind `full`, `focused` or `ui`, status, tree, HEAD and `clean`, counts, bundles, seconds |
| `verify/*.log` | the last log of each stage; `focused.log` apart from `tests.log` |
| `verify/authored/`, `verify/authored-edits.log` | the tests as their author left them, and every later edit |
| `review/` | the diffs and evidence the reviewer reads |
| `run/` | the state files of section 5 |

Everything except `feedback.md` and `improvements.md` may hold the project's names and code.

## 4. Components

Each row: the failure it prevents; the evidence; what it costs; what would justify removing it.
Instruction sizes are the README's estimates.

Skills:

| Component | Prevents | Evidence | Cost | Remove when |
|---|---|---|---|---|
| `plan` | code before agreement; unsourced business rules; tests that miss the telling case | measured, one run per arm: the version without discriminating cases lost a fallback path | ~3.5k tokens, the baseline gate, one critique | plans without it get the same result on the same feature, five runs per arm |
| `implement` | skipped steps, mixed roles, unbounded repairs | measured: on a feature case +0.13 in score at about 2.4 times the cost; on small tickets 0.71 with the loop against 0.93 without, three runs per arm | ~5k tokens plus the agents | the feature case shows no gain |
| `testing` | tests that also pass on a wrong build | measured: three deliberate mutants each went red; a leaner text lost more than the spread on two cases, five runs | ~1.7k tokens | the same mutants are killed without it |
| `trace` | requirements that lose their tests | reasoned; a citation proves a test names a requirement, not that it checks it | ~0.9k tokens when called | nobody calls it |
| `release`, `ios-release` | versions and store metadata that drift; an irreversible step without a yes | observed once: a shipped release had an incomplete privacy label | 1.3k and 1.8k tokens when called | never for the approvals; the text when unused |
| `improve` | the same friction every run, with nobody able to say why | reasoned | nothing until typed | nobody types it, or no proposal leads to a change |

Agents:

| Component | Prevents | Evidence | Cost | Remove when |
|---|---|---|---|---|
| `plan-critic` | gaps the plan's author did not think of | measured, four runs: 24 findings, none invalid, 8 of them new. An earlier comparison was void: the critic ran in 1 of 15 runs | one Opus agent per plan | its findings stop being new |
| `test-author` | tests shaped by the code | measured in part: red runs caught 2 defects in the agent's own tests. The separate role itself is reasoned | one or two Opus calls per group | a single role gives equal tests, five runs per arm |
| `implementer` | every group on the most expensive model | reasoned; `returns` and `takeover` in feedback.md show whether a mark was too low | one call per group, at most one return | takeovers are common, or the saving is nil |
| `code-reviewer` | the author's blind spots: code that passes the tests and misses the request | measured, one run: round one found an argument the app never passed | one Opus pass, a second on the repairs only | several reviews in a row find nothing `high` or `medium` that was real |
| `code-explainer` | a large diff read in file order, so the path of a criterion is lost | reasoned | one Opus call on large or high-risk changes | the person does not read the result |

Scripts and hooks:

| Component | Prevents | Evidence | Cost | Remove when |
|---|---|---|---|---|
| watchdog in `ios-verify` | an `xcodebuild` that never exits | measured: 1021 tests passed and the process then hung, three times; fixed limits also failed 5 of 8 healthy gates at a load near 67, so limits grow with load (the growth itself is reasoned) | none | never: a hang must not be a pass |
| executed-test count | exit 0 with no test run | reasoned; it is a gate rule | none | never |
| test counts against the baseline | a final gate that ran a smaller suite | observed once: 465 tests in 68 s against a baseline of 1386 in 286 s | one line in `decisions.md` when tests really went away | ten runs with no smaller suite |
| lint of touched files only | forced edits outside the task | measured, one run: a strict lint of an untouched file caused the only medium defect | none | never |
| exit 78, a setup error | a configuration problem told as "red", so code is "repaired" that never built | observed once | none | never |
| `hook-check` | a broken commit hook found at the first commit | observed once: two commits failed late | one hook run | ten runs where it found nothing |
| own simulators, `cleanup` | sessions sharing a device; disk left behind | measured by an audit: 24 orphan simulators, 58.5 GiB; observed once: 18.6 GB left by one run | a first boot per worktree | never |
| Stop hook | "done" on a red gate or on none, also with the Bash tool denied | observed once for the block in a run; the denied-Bash case is reasoned | a gate per turn in which Claude edited Swift | never because it was not hit |
| test guard | an implementer that passes by editing a test | reasoned | one short Python start per Edit or Write | never because it was not hit |
| `sdd-run end` needs a green full gate | a run closed as "ended" with nothing proven | reasoned, from reading the code | none | never |
| lint hook | style errors collected until the gate | reasoned; the gate's lint is measured | up to 40 lines per bad edit | it repeats what the model fixes anyway |
| feedback.md | nobody knowing how the cycle went | observed once: 2.5 hours of a run unaccounted for, and a reviewer on Sonnet because of a session override | none; code writes it | nobody reads it |

The removal rule: compare runs on the same task, model and budget, five per arm, and remove only
when the difference stays inside the spread between reruns. A safety boundary is never removed
because nothing hit it.

## 5. Hooks, exit codes, state

Hooks (`hooks/hooks.json`):

| Event, matcher | Command | Effect |
|---|---|---|
| SessionStart | `ios-verify session-start`, 10 s | prints the output folder in an attached project |
| PreToolUse, `Edit\|Write` | `sdd-run test-guard`, 60 s | refuses an `implementer` edit of a test file |
| SubagentStart and SubagentStop, `ios-dev:implementer` | `sdd-run test-guard`, 60 s | records the tree, then compares the tests; a difference sends the agent back once |
| SubagentStart and SubagentStop, `ios-dev:` | `sdd-run agent-time`, 10 s | a timeline step with the agent's seconds |
| PostToolUse, `Edit\|Write` | `ios-verify lint-hook`, 60 s | records the Swift file for the session in `run/edits.tsv`, lints it; exit 2 returns the lines to Claude |
| Stop | `sdd-run stop-hook`, 1200 s | gates the turn, below |

The Stop hook works in an iOS project, and during a run in any project:

1. A turn that only waits for a subagent or a background gate passes.
2. A green full gate already recorded for this tree: pass.
3. No active run, and no Swift file this session wrote or edited (`run/edits.tsv`) differs from
   the last green tree: pass. In a run any Swift change counts, a shell's included.
4. The tree is the one `sdd-run stop` was called on: pass, with "not done" shown to the person.
5. Otherwise it runs `ios-verify` itself, at most 1080 s. One gate runs at a time; it waits for
   another one and uses that result. A red tree is gated once and its result reused.
6. Red or timed out: the stop is blocked with the end of the log, as `{"decision": "block"}` and
   exit 0 (an exit 2 whose stderr says "No such file" reads as a missing script). After three
   blocks in a row the turn ends, the person sees "gate red: not done", and outside a run the
   session's recorded edits are dropped, so a turn without a new edit is not blocked again.
7. Exit 78: never a block and never green. The person sees the reason and the conf line.
8. In a run it also refuses when the recorded gate is not green on this tree and, once every
   task in the plan is ticked, when a feature record is missing.

`sdd-run end` refuses unless:

- the newest full gate on the current tree exited 0. Two records count: `run/gate.json` (from
  `sdd-run gate` or the Stop hook) and a `full` record in `verify/runs/` (any full `ios-verify`,
  a `gate_command` project included). A focused run or another command never counts in an iOS
  project, nor does a run record that finished inside a gate that exited non-zero (a project
  gate that runs `ios-verify` and then fails). A refusal names the next command to run;
- `decisions.md`, a retro with 0 to 3 proposals and the requirements fold exist;
- the final suite is not smaller than the baseline, or `decisions.md` has the line
  `Test count: <baseline> -> <final>: <why>`. The baseline is the last full record on the Base
  commit with tracked files clean (and no untracked Swift file); a record from before 0.11.3
  matches by the Base tree. The Stop hook does not refuse on the count; it tells the person
  once per tree.

After `sdd-run stop`, `sdd-run end` changes nothing, so the stopped tree is still not gated.

The tree fingerprint is the git tree of every tracked file and every untracked file that is not
ignored. Committing the gated tree does not change it, and neither does a file in `<output>`.
Swift edited while a gate runs makes that gate count for the tree it started on. Its objects
never go to `.git`: blobs to a scratch folder deleted each time, trees to `<output>/tmp/trees`
(the test guard's start snapshot keeps its blobs there too, `IOS_VERIFY_KEEP_BLOBS`).

Exit codes of `ios-verify`:

| Code | Meaning |
|---|---|
| 0 | passed |
| 1 | a check, lint, build or test failed; a failing `gate_command` is 1 whatever its own code |
| 2 | wrong usage |
| 78 | setup error: the gate could not run; the output has `setup error:` and `fix:` lines |
| 124 | stopped at a time limit; never a pass |

State files in `<output>/run/`:

| File | Holds |
|---|---|
| `run.json` | active or stopped, the feature, the start time, the stopped tree |
| `gate.json` | the last recorded gate: exit, tree, command, time; removed by `end` |
| `red-gates.json` | the time windows of the last 50 gates that exited non-zero |
| `edits.tsv` | session id and path of each Swift file Claude wrote or edited, until gated green |
| `green.json` | the last green tree, for the Stop hook |
| `stop-blocks.json` | blocks in a row |
| `events.json` | counters: gate runs and seconds, blocks, review findings |
| `timeline.jsonl` | finished steps: gates, agents, `hook-check`, Stop-hook and test-guard events |
| `transcript.json` | the last transcript path a hook was given, and whether there was another before |
| `agents-open.json`, `tests-missing.json`, `lint-findings.log`, `stop-gate.log` | open agents; the count notice; lint-hook hits; the hook's gate log |

## 6. Unplanned rules

Code computes them when a run closes. They report and never block. A rule without its data is
listed as `not checked`. "Transcript" rules depend on an internal format (section 9).

| Rule | Fires when | Limits |
|---|---|---|
| baseline | no `full` run record on the Base commit with clean tracked files | needs a `Base:` line and at least one full record; a baseline taken with another command, or beside an untracked Swift file, is invisible |
| plan-critic | no critic call in the transcript | checked only when the specs folder was created inside that transcript, so a plan from an earlier session is not judged |
| test-author and implementer | Swift changed since Base and one of them was never called, or the implementer came first | a pure refactor without a test task fires too; moved files count as changes |
| code-reviewer | anything changed since Base and no reviewer call | a run stopped before the review fires, correctly |
| gate after the last Swift change | Swift differs between the newest full gate's tree and now | red gates count as gates here; setup errors do not |
| reviewer models | plan-critic, test-author or code-reviewer ran on a model that is not Opus, or is unknown | a session override of subagent models is the usual cause, not the plugin |
| test counts | fewer tests, more skipped or fewer bundles than the baseline, or no comparison | a `gate_command` run has no counts, so it is always "not compared" |
| red gates | 3 or more in a row in the timeline | direct `ios-verify` runs are not in the timeline |
| agent calls | more than 2 implementer calls per group, or more than 2 reviews | a rework round adds calls for good reason |
| identical tool calls | 10 or more equal calls in a row in one thread | equal input, not equal output: a legitimate watch looks the same |
| silent gaps | more than 900 s before an assistant message, with no tool pending and no person awaited | a sleeping Mac or a service outage looks the same |
| context size | a turn with more than 250000 tokens of context | input plus cache reads and writes; main session and subagents |
| polling | more than 5 `TaskOutput`, `BashOutput` or `sleep` calls | some hosts need one such call to collect a result |
| hook bypass | `commit --no-verify` or `-n`, a `core.hooksPath` change, `HUSKY`, `LEFTHOOK` or `SKIP` set | parsed from the command text; an unreadable command is a "possible" bypass |
| test guard | an implementer edit was refused, or it stopped with tests changed | a production folder named like tests is refused too |
| leftovers | output over the disk limit, folders the plugin did not create, agents still open, a run ended by stop | "ended by stop" is often the right ending |

The log under the block is the timeline, the test runs and the waits over 60 s, merged and cut to
24 lines. It says "transcript: last session only" when the run began in an earlier session.
`unaccounted` time is the total minus baseline, gates and agents: the main session's own work and
the waits for the person are in it.

## 7. Configuration

`ios-verify.conf` in the project root, `key=value` per line. With one container and one scheme no
file is needed. A key that relaxes a check is the person's decision, never Claude's.

| Key | Use it when |
|---|---|
| `gate_command` | the project has its own full gate; `ios-verify` then runs that instead of its own stages, and `--base`, `--all` and `--fix` are refused |
| `scheme` | the container has several schemes |
| `project`, `workspace` | the root has several containers, or the container is not in the root |
| `device`, `os` | the tests need a certain simulator |
| `device_family` | the app is not iPhone only: `1,2`, or `any` to turn the check off |
| `ui_scheme` | there are UI tests; only `ios-verify --ui` runs them |
| `run_args` | `run-sim` should launch the app in a fixture state |
| `require_app_group` | every app and extension must declare an App Group |
| `check_entitlements` | `false` when entitlements are produced outside the project files |
| `check_localization` | `false` when the project localizes another way; also turns off the language check |
| `development_language` | the source language is not English |
| `swiftlint_baseline` | the baseline file has another name or place |
| `xcodebuild_flags` | every run needs an extra argument, such as a test plan |
| `build_cap_seconds`, `unit_cap_seconds`, `ui_cap_seconds` | a healthy build or suite is slower than 10, 5 or 8 minutes; used as given, not scaled by load |
| `requirements_layer` | `none` when the person declined a requirements layer; the plan skill reads it |

Environment variables:

| Variable | Use it when |
|---|---|
| `IOS_DEV_OUTPUT` | the output must live elsewhere; keep it outside the project, or every record changes the tree |
| `IOS_DEV_STOP_GATE_SECONDS` | the Stop hook's gate needs another limit (default 1080, at most 1100) |
| `IOS_DEV_DISK_LIMIT_MB` | the disk line should come earlier or later (default 5120) |
| `IOS_VERIFY_IDLE_SECONDS`, `IOS_VERIFY_GRACE_SECONDS` | the silence limits are wrong for this machine |
| `IOS_VERIFY_BUILD_CAP_SECONDS`, `IOS_VERIFY_UNIT_CAP_SECONDS`, `IOS_VERIFY_UI_CAP_SECONDS`, `IOS_VERIFY_QUERY_CAP_SECONDS`, `IOS_VERIFY_HOOK_CAP_SECONDS` | one cap must change on one machine; they win over the conf |
| `IOS_VERIFY_LOAD_SCALE_MAX` | the load may stretch the limits by more or less than 4 |
| `IOS_VERIFY_DESTINATION` | a fixed device; it is never erased or deleted |
| `IOS_VERIFY_ROOT` | the gate runs in a subfolder |

Common setups:

- A large workspace with many schemes: `workspace`, `scheme`, and the caps after one measured
  run. When a baseline hits a cap, raise the cap; do not shrink the suite.
- A suite longer than the Stop hook's limit: run `sdd-run gate -- ios-verify` in the background.
  The next stop reuses its green result.
- A project script that already builds, lints and tests: `gate_command`. The cost is no test
  counts, so a smaller suite is not noticed.
- Tests that need one simulator model: `device` and `os`, so each worktree still gets its own.
  `IOS_VERIFY_DESTINATION` names one existing device, which sessions then share.

Not settings of this plugin: the main session's model and effort, and Claude Code's own
subagent model override, which can move the Opus agents to another model.

## 8. Tried and rejected

| Idea | Why it went |
|---|---|
| A full gate after every group | 8 gates caught no defect, 5 of them timed out, about 20 minutes of reruns |
| A separate specify stage | one run: 3.06 dollars and 9 minutes, and it prevented nothing; the plan skill writes the spec |
| The loop for small tickets | scored lower than plain Claude Code and added behaviour nobody asked for |
| Test count as a sign of quality | suites of 355, 227, 239 and 57 tests scored 91, 91, 90 and 89 |
| A strict lint of the whole tree | forced an edit outside the task, which became the only medium defect |
| Shipped lint configs and coding rules | the project owns its style; two sources disagree |
| Copied platform knowledge and reference files | no run ever opened them |
| A second plugin as a dependency | uninstalling one disabled the other |
| The built-in `/code-review` as the gate for work with a spec | it sees the diff, not the spec |
| Fixed time limits | healthy gates timed out on a busy machine |
| Plans and logs inside the project | they changed the tree and left files in a repository the plugin does not own |
| Leaving some project folders out of the fingerprint | two scripts had two definitions, and an edit there went unseen |
| A heavier process: hashed approvals, build slots, receipts | one build of the same product: no measurable quality gain, and the time limit was hit at step 14 of 17 |
| A leaner testing skill | fell below the spread on two cases in five runs |

A rejected idea may return with new evidence: another model, another kind of project, or a
number that was not available. Say which.

## 9. Known gaps

- **Failures from before the task keep the gate red.** Tests that already failed in the baseline
  make every later gate exit 1, so a good run can only close with
  `sdd-run stop "only baseline failures: <ids>"`, and the Stop hook blocks until then. Design
  idea: the gate compares its failing ids with the baseline's and returns its own exit code
  for "only baseline failures", which the hook and `end` accept. The risk is a flaky or renamed
  test that hides a regression.
- **`hook-check` does not exercise staged files.** It runs the commit hook with nothing staged.
  A hook that checks staged files can still fail at the first commit.
- **The transcript format is internal to Claude Code.** Token, model, waiting and tool-call
  numbers may become "not available" or "not checked" after an update.
- **A run over several sessions reads only the last transcript.** Earlier paths are not kept.
- **A `gate_command` project has no test counts**, so its suite is never compared.
- **Outside an iOS project any recorded command counts as the gate.** Only the project knows its
  gate, so `sdd-run gate -- true` would pass there.
- **The model of a subagent is seen only afterwards**, in feedback.md. Nothing stops a reviewer
  that a session override moved to another model.
- **The neutral-text check is not proof.** A name that is also a plugin word, or an unknown name
  that opens a sentence, passes. The person reads the text before it leaves.
- **Most evidence is small.** Many rows above rest on one run per arm, and the first run in a
  large existing repository is one run.

## 10. Economy

What a run costs is mostly **turns times context**: every turn sends the whole context again.
Cached input is cheaper, not free. The output and the skills' text are the smaller part.

Where tokens go, in the order to look:

1. The number of main-session turns: waiting in a loop, rereading, many small commands where one
   would do. Look at `polling`, `identical tool calls` and messages per thread.
2. The context per turn: large tool results that stay for the rest of the session, such as a whole
   log, diff or transcript. Look at "Main context per turn" and the result characters that
   `scripts/records.py counts` prints.
3. Repeated work: red gates in a row, implementer returns, a second review round. The cause is
   usually upstream, in the plan or in a test.
4. The model of each thread: an implementer group marked `opus` without a reason.

What helps without touching quality: run a long command in the background and wait for its
notice; send output to a file and read the failing lines; start implement in a fresh session,
because the plan is a file; give a clear group a cheaper `Model:` mark.

What must not be cut to save tokens:

- the person's approval, and the one critique before it;
- the separate test author, its red run, and the mutants;
- the full gate at the end and after each repair round;
- the Opus review against the spec;
- the comparison of the suite with the baseline.

A saving is real only when the result is as good. Compare cost per accepted change, not per run:
one escaped defect costs more than a review. Wall time is another matter. Builds and tests cost
minutes and almost no tokens.

## 11. A good proposal

- It starts from a number in a record, and says which record.
- It names the cause and rules out the others: the plugin, the project, the environment (the
  machine, the network, a Claude Code update or setting) or the person's choice. Only a plugin
  cause is a plugin change. A missing conf key is a setting.
- It says that one run is one observation. Ask for the count over several entries when the
  evidence is one run.
- It prefers, in this order: no change, a setting, a fix in code, a shorter text, a new rule in a
  skill. Every new rule costs tokens in every run, and is followed only most of the time.
- It names the quality it could cost, and the test that would fail before the change and pass
  after it.
- It holds no name, path or code of the project.

The plugin is changed in its own repository, by someone else, from the text the person carries
over. Installed plugin files are replaced by the next update, so an edit there is lost.
