# Rework (implement)

Read on a rework trigger only.

A failed implementation goes back to the plan once, instead of ending in a report.
Triggers:

- the gate is still red after its three repairs (failures beyond
  `baseline-failures.txt`);
- after the second repair round, a `high` or `medium` finding is still open whose
  item is an acceptance criterion, the spec's Request, the reviewer's Method 1, the requirements layer, E1, E6 or E8
  (the spec deviations); other open findings go to the owner in the report.

On a trigger: run `sdd-run stop "rework: <trigger>: <evidence>"`, commit what is
done, and write `<output>/specs/<feature>/rework.md`: the trigger, the evidence (the failing
lines or the findings verbatim), what the plan got wrong as far as the evidence
shows, and the commits so far. Then hand the task back to `/ios-dev:plan`,
which revises the spec and `plan.md` with `Rework: 1` at its top, runs the critic on
the revision and gets the owner's approval. Then this skill starts again: a new
`sdd-run start`, a fresh repair and review budget, and it keeps the first round's
Base, baseline log and baseline failures (the first section says how). The first
round's commits stay; the revised plan removes what it drops with its own task. Its
new groups are numbered after the first round's last group, so no red log is
overwritten. A first-round test the revision changes (a corrected expected value)
is changed by the test author, from a task of the revised plan that names it: never
by you. The authored-test record carries on, so that change is the test author's,
not an edit.

There is at most one rework round per feature: when `plan.md` already carries
`Rework: 1`, a trigger ends the task with
`sdd-run stop "<trigger> after rework: <evidence>"` and a report of the evidence. An escalation trigger above still stops
and asks the owner, rework or not.
