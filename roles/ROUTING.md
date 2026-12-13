# Routing: which tier does what

| Tier | Agent | Use for | Never for |
|---|---|---|---|
| 1 | `worker-haiku` | lookups, tagging, extraction, formatting, log scanning, status checks | decisions, text for people, anything irreversible |
| 2 | `worker-sonnet` | routine multi-step work: drafts, analysis, normal code edits and tests | ambiguous or high-stakes calls |
| 3 | `worker-opus` | planning, hard debugging, decisions, verifying other workers | bulk reading or mechanical steps (send those down) |

## Escalation
- A worker that cannot finish correctly replies with one line: `ESCALATE: <reason>`.
- The caller re-sends the task one tier up with that reason. Nobody skips a tier without a reason.
- A task that failed its gate twice, or errored twice, goes up one tier.

## Floors
- Text people will read (reports, replies, release notes) starts at tier 2.
- Changes to rules, permissions, credentials handling or anything irreversible start at tier 3.
- Verifying a worker's output is done by a tier at least as high as the worker's.

## Headless roles
`leanmesh run-role <role>` runs one capped, headless call for a role card in `roles/cards/` (model, token cap,
timeout, max turns and tool list come from the `roles` section of the config). Roles write only their output file.
