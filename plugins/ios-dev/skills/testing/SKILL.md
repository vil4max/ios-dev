---
name: testing
description: "Writes, extends or reviews business-logic tests (view models, services, repositories, async code) so that they catch bugs, not merely pass. Use to add tests, raise coverage, review test quality or fix flaky async tests; implement's test author uses it for the red step. Not for UI screenshot tests or driving a device."
---

# Testing

## Mission

Write tests that find bugs, not tests that merely pass.

Do not begin by mirroring the implementation line by line. First model the observable behavior, state space, failure modes, and concurrency risks of the system under test.

A feature (acceptance) test stays at the component's own API: the non-private types and
methods its callers use. It does not reach private or `fileprivate` state, internal helpers
no caller uses, or swizzling and reflection. A `@testable import` of the app target itself
is fine; a unit test inside its own module may reach in. Use the test framework the project
already uses, and report production-code testability problems instead of testing around them.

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

Prune existing tests only when the owner asks, and have a session or agent that did not delete them review every deletion.

## iOS

Keep the test target's framework, XCTest or Swift Testing; for a new target prefer
Swift Testing when the deployment target and toolchain allow, and XCTest for UI and
performance tests. XCTest method names follow
`test_<methodOrBehavior>_<scenario>_<expectedResult>`. Adding `@MainActor` to a type
alone needs no concurrency test. Never use `Task.sleep`, `Thread.sleep` or
`asyncAfter` to order a race. Focused runs go through `ios-verify --only-testing`
when the `ios-dev` plugin is enabled.
