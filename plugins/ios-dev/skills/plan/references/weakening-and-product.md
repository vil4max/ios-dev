# Weakening steps and the product description (plan)

Read when a task weakens a guarantee, or when the project has no product description.

## Weakening step

A **weakening step** (it removes or moves a check, adds a compatibility
default or fallback, changes error handling, or changes how cached or stored
data is read) is ordered verification-first:
the discriminating test first, then the code change with the old guard still on, then the boundary switch
(the guard removed or relaxed), each its own task. Add the discriminating
test when the plan-critic's audit says `none`. A guard the plan keeps gets a
comment above it stating Rule + Reason + Accepted cost, so a later change does
not simplify it away.

## Product description

when the project has none, propose once a first task
that creates `docs/product.md` from what the research found and points the
project's AGENTS.md to it as a new agent's entry point. It lands only if the
owner approves the plan with it; never create it silently.
