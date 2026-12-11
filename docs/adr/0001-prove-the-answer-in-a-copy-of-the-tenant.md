# 0001: Prove the answer in a copy of the customer's tenant

## Context

Support for DACH accounting and payroll software is mostly how-tos whose right answer depends on the customer's
version, edition, modules, settings and records. A grounded RAG bot is right for the help centre and wrong for the
customer. In the study it gets 35.7% right; reading the tenant lifts the same model to 83.2%, which still sends
hundreds of wrong replies, many on e-invoicing, DATEV and payroll.

## Decision

The model drafts a how-to as executable steps with the event it expects. The platform replays the steps in a sandbox
copy of the tenant and sends the reply only if the event happens. The replay mirrors the tenant's real records (a
replay against healthy stand-ins passes broken answers). The replay's error, in the product's own codes, goes back to
the model with the menu map for up to two repairs; then a person gets the ticket with the evidence.

## Consequences

- Wrong replies fall to the level of the support team while staff time per ticket falls by about 99%.
- The platform needs a sandbox per client: staging tenants or exports. That is the main integration cost.
- A replay proves steps, not intent: a transposed digit the product accepts, or a billing ticket misread as a how-to
  whose steps happen to run, still pass. Measured as a limit claim.
