---
name: testing
description: >
  Write, extend or review business-logic tests in any stack (view models, services,
  repositories, async code): tests that find bugs, not tests that merely pass.
  Use for the red step of implement (its test author), to add tests, improve coverage, review test
  quality or diagnose flaky async tests. Not for UI screenshot tests or driving a
  device.
---

# Testing

## Mission

Write tests that find bugs, not tests that merely pass.

Do not begin by mirroring the implementation line by line. First model the observable behavior, state space, failure modes, and concurrency risks of the system under test.

## Workflow

1. Identify the public observable behavior of the SUT.
   A feature (acceptance) test stays at the component's own API: the non-private
   types and methods its callers use. It does not reach private or `fileprivate`
   state, internal helpers no caller uses, or swizzling and reflection. A
   `@testable import` of the app target itself is fine; a unit test inside its own
   module may reach in.
2. Identify dependencies and controllable test seams.
3. Build a scenario matrix before writing tests (below).
4. Weigh scenarios against the five categories as a risk prompt, not a required tally.
5. Identify likely bugs and race conditions.
6. Use the test framework the project already uses.
7. Implement deterministic test doubles.
8. Write behavior-focused tests.
9. Check whether each test would fail for a plausible production bug.
10. Report uncovered risks or production-code testability problems.

## Scenario matrix

Use these categories as a prompt for thinking, not a required count. Size tests by risk, not a tally: one behavior
test per acceptance criterion and per discriminating case; a bug fix gets a test
that reproduces the defect, seen failing first. A behavior change usually needs one
to three tests; races, persistence and money justify more. Test each rule once, at
the layer that owns it, and put inputs that only change data into rows of one
parameterized test. Write expected values as literals taken from the spec or the
product rule, never recomputed with the production code's own logic. Test only
behavior the spec states: a test for behavior the spec does not ask for pins a
guess and pushes the code beyond the spec, which counts as a defect.

1. **Happy paths** — semantically distinct success branches, not cosmetic input duplicates.
2. **Error cases** — every distinct error the SUT can observe, transform, or expose.
3. **Edge cases** — domain boundaries (empty, nil, zero, duplicates, stale cache).
4. **State transitions** — view models and services as state machines; illegal or repeated transitions.
5. **Concurrency** — simultaneous calls, cancellation, stale responses, out-of-order completion.

A change that alters ordering, cancellation or shared mutable state carries a
concurrency test from category 5.

A test must be able to fail: see every new test fail on broken code at least
once before it passes. For a bug fix that failure is the reproduction.

## Project conventions first

Before writing a test, read the project's test conventions in its CLAUDE.md or
AGENTS.md and one or two existing tests next to the code under change. Match
their framework, structure, naming of the system under test, and test doubles.
Reuse the project's existing doubles before writing a new one; when the project
generates doubles with a command, run that command instead of writing them by
hand. Test behavior through the type's internal or public API; never make a
member less private only to test it. Never silently migrate an existing suite to
another framework.

## Test structure and naming

Use Given / When / Then or Arrange / Act / Assert as internal structure. Follow the
project convention when established; otherwise name a test by behavior, scenario
and expected result, for example
`load_whenSecondRequestFinishesFirst_keepsNewestResult`.

## Test doubles

Isolate external or nondeterministic dependencies through explicit test seams, preferably interface-based injection when appropriate.

- **Stub** — returns configured values
- **Spy** — records calls and arguments
- **Fake** — simplified working implementation

Do not mock pure value types or deterministic collaborators without reason. Do not require an interface solely to satisfy a template if an injected function is the better seam.

## Async and concurrency tests

- Prefer structured async APIs and explicit synchronization.
- Never use sleeps or arbitrary delays to make a race "probably happen".
- Control completion order with continuations, gates, actors, channels, or purpose-built doubles.
- For ordered event sequences, collect events deterministically and assert the sequence.
- Test cancellation as behavior when cancellation can change state.
- For last-request-wins logic, explicitly complete requests out of order.

## Bug-finding quality gate

Before finalizing each test, ask:

1. Which plausible production bug does this test catch?
2. Would the test still pass if the implementation were subtly wrong?
3. Is the assertion about observable behavior or an implementation detail?
4. Is async ordering deterministic?
5. Does another test already cover the same semantic branch? If deleting this
   test would let nothing ship broken, do not write it.
6. Is a missing test exposing a production-code testability problem?
7. Would the test survive a refactor that keeps the behavior? A test that breaks
   when code moves without changing a user-visible result tests the code's shape.
   Stub collaborators freely, but assert a call only when it is an effect the user
   would notice.

Answer question 2 with deliberate mutants, not by reading: once the tests are
green, make one plausible wrong change at a time in the production code for each
discriminating case (drop the fallback, let the older result win, skip the guard
that refuses a command, re-add instead of overwrite), run the focused tests, and
see them fail; then restore the code exactly (`git diff` shows nothing of the
mutant). A mutant the tests survive means a missing or weak test: add or sharpen
it and run the mutant again. In an implement run the test author does this, never
the implementer: the person who wrote the code does not sharpen the tests that
judge it. Name each mutant and the test that caught it in the
report.

Do not generate coverage-padding tests whose only purpose is executing lines.

Tests are fast, independent, repeatable, self-validating and written with the code.

## Pruning an existing suite

Only when the owner asks to clean up tests. Work one module at a time, one commit
per module. Delete a test that fails questions 1, 5 or 7 above: it duplicates
another test, restates the code, or mirrors production logic in a double. A weak
test that is the only one covering a path is rewritten, not deleted. Measure
coverage per function before and after; every function whose coverage drops gets
a reason in the report or a new test, and the mutants run only where coverage
dropped. The pruning is reviewed by a session or agent that did not delete the
tests (the `ios-dev:code-reviewer` agent), never graded by the author.

## Output contract

For generation tasks, provide or implement:

1. Scenario matrix / identified risks
2. Tests
3. Test doubles/helpers required
4. Uncovered risks or testability blockers

5. The mutants run and the test that caught each

For direct code edits, perform scenario analysis internally; keep prose concise.

## iOS

Keep the test target's framework, XCTest or Swift Testing; for a new target prefer
Swift Testing when the deployment target and toolchain allow, and XCTest for UI and
performance tests. XCTest method names follow
`test_<methodOrBehavior>_<scenario>_<expectedResult>`. Adding `@MainActor` to a type
alone needs no concurrency test. Never use `Task.sleep`, `Thread.sleep` or
`asyncAfter` to order a race. Focused runs go through `ios-verify --only-testing`
when the `ios-dev` plugin is enabled.
