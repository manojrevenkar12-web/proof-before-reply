# 0003: A model change is decided in euros, per task type

## Context

A cheaper model saves a fraction of a cent per ticket. A wrong reply on e-invoicing or payroll costs a customer tens to
hundreds of euros of work or penalties. A tolerance rule ("no more than one point worse") ignores both scales.

## Decision

Every resolved ticket joins its task type's evaluation set. When a candidate model arrives, the gate replays each task
type's set with both models and takes the candidate only where the token saving exceeds the Wilson upper bound of the
extra wrong-reply rate times the cost of a wrong reply in that task type, plus the extra hand-off cost.

## Consequences

In the study the gate accepted none of 24 task types: the saving (about €0.004 a ticket) never covered the risk. On a
model with a real price gap, or on task types where the replay catches every slip, it would. The decision is
reproducible and explained per task type.
