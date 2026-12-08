---
name: trace
description: Check the requirement trace of a project, in any stack - every approved requirement id is cited by at least one test, and no test cites an id that is unknown or retired - and tell how to wire the same check into the project's own CI. Use before review or release, when the owner asks whether every requirement has a test, or to set the check up in a project that uses requirement ids.
argument-hint: "[specs folder or requirements file]"
---

The trace answers two questions with evidence: does every approved requirement have
a test, and does every test that cites a requirement cite a live one. It needs
requirement ids; a project without them skips the trace, and the testing skill's
mutants still prove the tests. Read only: this skill changes no file unless the
owner asks to wire the check (step 4).

## 1. Find the ids

- **Approved requirements**: the ids in the project's specs, for example
  `REQ-SYNC-3` in a requirements table or `AC-1` in `<output>/specs/<feature>/spec.md`. Ask
  the project's CLAUDE.md or AGENTS.md where they live and which pattern they use.
  Per-feature `AC-<n>` ids repeat across features, so the trace keys them by
  feature (`<KEY>-AC-<n>` or the spec folder plus the id). The business rule ids
  of the project's product description (by default `docs/product.md`) are approved
  requirements too. A requirement marked retired, removed or superseded is not
  approved.
- **Citations**: the ids that tests cite, in the test name or in a tag or comment
  on the test (`test_REQ_SYNC_3_keepsNewest`, `@Tag("REQ-SYNC-3")`,
  `// REQ-SYNC-3`). Normalize `_` to `-` before comparing.

When the project already has a trace script (in its CI scripts or its gate), run
that and report its output instead of the steps below.

## 2. Compare

Collect both lists with `grep` over the spec files and the test folders, sort each
with `sort -u`, and compare them with `comm`:

- **Uncovered**: approved ids no test cites. Each is a finding for the owner.
- **Orphan**: cited ids that no spec defines (a typo, or a requirement never
  approved). A test must not add a requirement the spec does not have.
- **Stale**: cited ids whose requirement is retired. The test either moves to the
  live requirement that replaced it or goes, by the owner's decision.

A citation proves only that a test names the requirement, not that it checks it:
the code-reviewer's acceptance-criterion trace and the mutants judge that.

## 3. Report

One table, requirement id | test (`file:line`) | state (`covered`, `uncovered`,
`orphan`, `stale`), then the counts (`N/M approved requirements covered`) and the
commands you ran. Never report a pass when the id pattern matched nothing: say
which pattern found no ids.

## 4. Wire it into the project's CI (on the owner's request)

The project owns the check; the plugin ships no script into it. Write a small
script in the project's own CI folder (for example `ci_scripts/spec-trace.sh` or a
test target that reads the specs) in the project's language, which:

1. reads the approved ids and the test citations as in steps 1 and 2;
2. prints the uncovered, orphan and stale ids;
3. exits nonzero when any list is not empty, or when no id was found at all.

Then call it from the project's gate command and from its CI workflow, add a
contract test that feeds it a fixture spec with one uncovered and one orphan id and
expects a failure, and commit it under the project's commit rules.

## iOS

Swift Testing tags (`@Tag`) or the XCTest method name carry the citation
(`test_REQ_SYNC_3_...`). An app wires the script into `ci_scripts/` (the Xcode
Cloud convention) and its GitHub workflow; `ios-verify` does not run it, so name it
among the project's done commands in its CLAUDE.md or AGENTS.md.
