---
task: {{task}}
lane: {{lane}}
phase: frame
change_type: {{change_type}}
base: {{base}}
created: {{created}}
impact: .agents/receipts/{{task}}/impact.md
failing_test:
check:
verification: .agents/receipts/{{task}}/verification.md
review: .agents/receipts/{{task}}/review.md
interrogate: .agents/receipts/{{task}}/interrogate.md
trail: .agents/receipts/{{task}}/decisions.tsv
---

# {{task}}

- Owner:
- Branch or checkout:

## Intent

Describe the requested outcome and who needs it.

## Scope

List the affected files or behavior and any work excluded from this change.

## Done when

State the observable result and the command or interaction that proves it.

## Next action

Name the current state and the single next action.
