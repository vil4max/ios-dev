# Rework (plan)

Read when `<output>/specs/<feature>/rework.md` exists.

When `implement` hands the task back with `<output>/specs/<feature>/rework.md`
(its trigger, the evidence, the commits so far), this is a revision, not a new
plan. Read `rework.md` first, then revise the existing spec and `plan.md`.
The rework keeps the first round's Base, `<output>/verify/baseline.log` and
`<output>/verify/baseline-failures.txt` untouched (the tree is no longer untouched,
and a new baseline would count the first round's failures as pre-existing), and
writes `Rework: 1 (<date>, <trigger>)` at the top of `plan.md`. Say in the plan what
the first round got wrong and what changes; a group the revision drops gets a task
that removes its code. New groups are numbered after the first round's last
group, and every first-round test the revision changes (a corrected expected
value) is named by a test task of the revision, so the test author may change it. Then steps 2 to 7 as for any plan, the critic included.
