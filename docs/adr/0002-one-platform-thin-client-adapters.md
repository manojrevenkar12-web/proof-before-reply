# 0002: One platform, thin client adapters

## Context

An applied-AI team deploying across a portfolio of software companies cannot fork an agent per client. The clients
differ in products and help centres, but the problems (version drift, record-level causes, defects, editions) repeat.

## Decision

Triage, retrieval, drafting, the replay, repair, gates and the service are shared. A client adapter holds only
client knowledge: required record fields, a stand-in record, known issues, capability modules. Both adapters are about
a dozen lines.

## Consequences

The second client (payroll) went live on the platform in its first week and answered 99% of its tickets in its first
four weeks. A shadow period, measured as an alternative, answered 23% and sent more wrong replies, because people
make mistakes too. The shadow period is now an option a client can ask for, not the default.
