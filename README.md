# proof-before-reply

**Support agents for DACH business software that prove an answer works in the customer's own installation before
they send it.**

In accounting, ERP and payroll software, the right answer to "how do I send an XRechnung?" or "the DATEV export
fails with KF-E2100" depends on the customer's version, edition, modules, settings and records. A help-centre bot
answers with confidence and is wrong for the customer in front of it. This platform reads the tenant, drafts the
answer as executable steps, **replays those steps in a sandbox copy of the customer's tenant**, repairs the draft from
what the replay reports, and only then replies. Anything that does not pass goes to a person with the draft and the
failed replay attached.

It is built the way an applied-AI team would build it across clients: one shared platform (triage, retrieval,
drafting with Claude, the proof, repair, gates, service) and a thin adapter per client. Client 2 goes live on the
platform in the week its engagement starts.

![dashboard](docs/screens/overview.png)

## Results (held-out weeks)

12 weeks of tickets from two clients: Kontora, an accounting product (90 tickets a week from week 0), and
Lohnwerk, a payroll product (70 a week from week 4); 1,640 tickets in all, 70% in German. Every
design meets the same tickets and the same model slips. The held-out seeds were run once, after the claims and the dev results were locked.

| Design | Correct | Wrong replies sent (legal / fiscal) | Answered by the agent | Handed to a person | Staff min / ticket | First answer within 1 h | Model € / ticket | Cost / ticket |
|---|---|---|---|---|---|---|---|---|
| Support team only | 96.6% | 56 (27) | 0.0% | 0 | 10.80 | 0.0% | €0.0000 | €12.17 |
| Help-centre bot (RAG) | 34.5% | 1074 (655) | 100.0% | 0 | 0.00 | 100.0% | €0.0136 | €75.25 |
| Tenant-aware bot, no proof | 82.4% | 288 (189) | 100.0% | 0 | 0.00 | 100.0% | €0.0111 | €20.92 |
| Platform without the replay | 90.7% | 153 (54) | 100.0% | 0 | 0.00 | 100.0% | €0.0113 | €8.57 |
| Platform, replay without records | 88.6% | 187 (166) | 98.8% | 20 | 0.07 | 98.8% | €0.0116 | €16.02 |
| Platform without repair | 98.0% | 32 (18) | 92.5% | 123 | 0.54 | 92.5% | €0.0113 | €2.60 |
| Platform, cheaper model everywhere | 96.3% | 61 (28) | 97.8% | 36 | 0.14 | 97.8% | €0.0079 | €3.88 |
| Platform with a shadow period | 97.8% | 36 (16) | 66.2% | 12 | 2.08 | 66.2% | €0.0118 | €3.87 |
| **Platform (all of it)** | 97.9% | 35 (18) | 98.6% | 23 | 0.08 | 98.6% | €0.0118 | €2.35 |

Cost per ticket counts staff time (€48 an hour), model tokens (cached context at a tenth of the price) and wrong
replies (€60, or €150 when it touches e-invoicing, DATEV, payroll or ELSTER). Weights are in `configs/platform.yml`.

![wrong](docs/charts/wrong.svg)
![staff](docs/charts/staff.svg)
![cost](docs/charts/cost.svg)

What the numbers say:

- **As right as the support team, without its queue.** 97.9% correct against 96.6% for people alone; 35 wrong
  replies against 56. Staff time falls from 10.8 to 0.08 minutes a ticket (99.2% less,
  293 hours over the period), and 98.6% of tickets get their answer within the hour.
- **The tenant is the first win.** A help-centre bot gets 34.5% right; reading the tenant's version, edition and
  modules lifts the same model to 82.4%. Still 288 wrong replies, so it cannot run alone.
- **The replay is what makes it safe.** Without it the same agent sends 153 wrong replies. With a replay that
  cannot see the customer's records (a customer without a Leitweg-ID, an employee without a contribution group), a
  sandbox of healthy stand-ins passes broken answers: 187 wrong replies.
- **Repair keeps tickets off the queue.** The replay's error (a menu that moved in 12.0, a module that is off, a missing
  record field) goes back to the model with the menu map; 100 replies were sent only after a repair.
  Without it, 123 tickets end with a person instead of 23.
- **Evaluations decide in euros.** In week 7 a cheaper model arrives. Switched on everywhere it saves
  €0.0039 a ticket and sends 26 more wrong replies. The gate replays each task type's evaluation set
  (tickets resolved before) with both models and accepts the cheaper one only where the saving covers the worst
  plausible extra wrong replies: it accepted 0 of 24 task types.
- **The second client is live on day one.** On the shared platform 98.6% of Lohnwerk's tickets in its first four
  weeks were answered by the agent; with a shadow period it was 41.8%.
- **Cost.** €2.35 per ticket against €12.17 with people alone (80.7% less). Prompt caching serves
  44.6% of input tokens from cache; model spend is €0.0118 a ticket.

### Pre-registered claims: 11 of 11 hold

- ✅ **as_right_as_people_for_a_fraction_of_the_time**: The platform answers at least as many tickets correctly as the support team alone, with under 5% of its staff minutes per ticket.
- ✅ **proof_is_what_makes_replies_safe**: Without the replay in the customer's tenant, the same agent sends at least three times as many wrong replies.
- ✅ **a_proof_without_records_is_false_comfort**: Proving in a sandbox without the customer's records lets record-level mistakes through; wrong replies rise at least threefold.
- ✅ **the_tenant_beats_the_help_centre**: Knowing the tenant's version, edition and modules raises a plain agent's correct answers by at least 30 points over a help-centre bot.
- ✅ **repair_keeps_tickets_off_the_queue**: Without feeding the failed replay back to the model, at least three times as many tickets end with a person.
- ✅ **the_model_gate_decides_in_euros**: Switching to the cheaper model everywhere saves under one cent a ticket and sends at least 8 more wrong replies; the gate, deciding in euros, keeps the incumbent on all but at most two task types.
- ✅ **the_second_client_is_live_on_day_one**: On the shared platform the second client's tickets are at least 90% answered by the agent in its first four weeks, against at most half with a shadow period.
- ✅ **cheaper_per_ticket_than_people**: Counting staff time, model tokens and the cost of wrong replies, a ticket costs at least 60% less than with people alone.
- ✅ **limit_proof_checks_steps_not_intent**: Limit: a replay proves the steps work, not that they answer the question; at least 15 wrong replies passed it (a transposed digit, a misread request).
- ✅ **limit_shadow_mode_costs_more_than_it_saves**: Limit: a shadow period before go-live costs at least a staff minute per ticket and does not reduce wrong answers, because people err too.
- ✅ **limit_some_tickets_still_need_people**: Limit: at least 1% of tickets still end with a person (defects, editions, failed proofs).

### What failed

- Every claim held.

### Limits (measured, not hidden)

- **A replay proves steps, not intent.** 35 wrong replies passed it: a transposed digit in a Leitweg-ID
  that the product accepts, a billing ticket misread as a how-to whose steps happen to run. Nothing in a sandbox can
  catch those; sampling replies for review can.
- **A shadow period costs more than it saves here:** 1.99 extra staff minutes a ticket and 36 wrong
  answers against 35, because people get 4% wrong too. A pilot can still be the client's choice.
- **Repair trades a few wrong replies for far fewer hand-offs.** Without it: 32 wrong replies and 123
  hand-offs; with it: 35 and 23. A repaired draft passes the replay but can still carry a slip the
  replay cannot see.
- **Some tickets still need people:** real defects (LW-900 in Lohnwerk 2027.1 is unknown to the help centre), features
  outside the edition, and drafts that fail the replay twice.
- **What is simulated:** the two products, their tenants and tickets, the people and the models (Claude-class
  profiles in `configs/world.yml`). The product engines, retrieval, the replay, repair, the gate and the pipeline are
  real code; the `Anthropic` client calls the Messages API with prompt caching, but this study did not.

### By task type (platform)

| Task type | Tickets | By the agent | Correct | Wrong replies |
|---|---|---|---|---|
| bank sync | 131 | 100.0% | 100.0% | 0 |
| bav | 55 | 100.0% | 100.0% | 0 |
| billing | 199 | 99.5% | 98.0% | 4 |
| datev | 215 | 99.5% | 95.3% | 10 |
| eau | 120 | 96.7% | 98.3% | 2 |
| elster | 96 | 100.0% | 100.0% | 0 |
| journal crash | 76 | 100.0% | 100.0% | 0 |
| numbering | 178 | 96.6% | 94.9% | 9 |
| payroll | 140 | 99.3% | 99.3% | 1 |
| pdf missing | 124 | 97.6% | 98.4% | 2 |
| xrechnung | 306 | 97.7% | 97.7% | 7 |

### The model gate, task type by task type

| Task type | Eval cases | Wrong rate, incumbent → candidate | Reply rate | Saving / ticket | Risk / ticket | Decision |
|---|---|---|---|---|---|---|
| `kontora/bank_sync/de` | 40 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0053 | €3.78 | keep the incumbent |
| `kontora/bank_sync/en` | 24 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0053 | €6.05 | keep the incumbent |
| `kontora/billing/de` | 40 | 0.00 → 0.03 | 1.00 → 1.00 | €0.0052 | €6.25 | keep the incumbent |
| `kontora/billing/en` | 17 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0053 | €8.20 | keep the incumbent |
| `kontora/datev/de` | 40 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0104 | €9.45 | keep the incumbent |
| `kontora/datev/en` | 20 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0102 | €17.78 | keep the incumbent |
| `kontora/numbering/de` | 40 | 0.00 → 0.15 | 0.93 → 0.88 | €0.0116 | €16.15 | keep the incumbent |
| `kontora/numbering/en` | 26 | 0.00 → 0.08 | 0.96 → 0.96 | €0.0115 | €12.44 | keep the incumbent |
| `kontora/pdf_missing/de` | 40 | 0.00 → 0.05 | 1.00 → 1.00 | €0.0053 | €8.40 | keep the incumbent |
| `kontora/pdf_missing/en` | 22 | 0.00 → 0.00 | 0.86 → 0.86 | €0.0063 | €6.54 | keep the incumbent |
| `kontora/xrechnung/de` | 40 | 0.00 → 0.03 | 0.97 → 0.93 | €0.0079 | €15.75 | keep the incumbent |
| `kontora/xrechnung/en` | 39 | 0.00 → 0.00 | 0.97 → 0.95 | €0.0090 | €9.73 | keep the incumbent |
| `lohnwerk/bav/de` | 16 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0052 | €8.63 | keep the incumbent |
| `lohnwerk/bav/en` | 5 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0052 | €20.99 | keep the incumbent |
| `lohnwerk/billing/de` | 19 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0052 | €7.44 | keep the incumbent |
| `lohnwerk/billing/en` | 12 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0052 | €10.99 | keep the incumbent |
| `lohnwerk/eau/de` | 40 | 0.00 → 0.00 | 0.93 → 0.85 | €0.0093 | €4.21 | keep the incumbent |
| `lohnwerk/eau/en` | 8 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0099 | €15.10 | keep the incumbent |
| `lohnwerk/elster/de` | 23 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0098 | €15.70 | keep the incumbent |
| `lohnwerk/elster/en` | 10 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0098 | €31.79 | keep the incumbent |
| `lohnwerk/journal_crash/de` | 18 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0052 | €7.80 | keep the incumbent |
| `lohnwerk/journal_crash/en` | 7 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0057 | €16.65 | keep the incumbent |
| `lohnwerk/payroll/de` | 36 | 0.00 → 0.00 | 0.97 → 0.94 | €0.0102 | €10.59 | keep the incumbent |
| `lohnwerk/payroll/en` | 15 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0100 | €22.81 | keep the incumbent |

## How it works

![cases](docs/screens/cases.png)

```
ticket ─► triage (Claude) ─► context: tenant config · record findings · version-filtered articles · known issues
                                     │
                                     ▼
                          draft as executable steps ─► replay in a sandbox copy of the tenant
                                     ▲                        │ passes: reply in seconds
                                     │ error + menu map       │ fails:
                                     └──── repair (≤2) ◄──────┘
                                                              │ still fails: person, with draft + failed replay
facts ─► capability tool          known issue ─► release notes          route ─► sales · engineering · account
```

- **Shared platform** (`src/pbr/platform`): retrieval (BM25 + trigram embeddings, German-aware, version filter with a
  stale-article fallback), tools (tenant config, record findings, menu map, known issues, capability, the replay),
  the pipeline, the Claude client with prompt caching, and prompt versions in every trace.
- **Client adapters** (`src/pbr/clients`): a dozen lines each: required record fields, a healthy stand-in record,
  known issues, the modules capability questions are about.
- **Product engines** (`src/pbr/world/products.py`): Kontora and Lohnwerk as executable software with versions,
  editions, modules, menus that moved, and the products' own error codes.
- **Gates**: the model gate decides per task type in euros from the evaluation set of resolved tickets; an optional
  shadow gate holds a task type back until its drafts are right often enough.

## The designs

- **Support team only**: every ticket answered by a support agent (96% right, 13 minutes for a how-to).
- **Help-centre bot (RAG)**: retrieval over the help centre and an answer; no tenant, no checks.
- **Tenant-aware bot, no proof**: reads the tenant's version, edition and modules and filters articles by version; sends what it drafts.
- **Platform without the replay**: the platform with this one part changed.
- **Platform, replay without records**: the platform with this one part changed.
- **Platform without repair**: the platform with this one part changed.
- **Platform, cheaper model everywhere**: the platform with this one part changed.
- **Platform with a shadow period**: the platform with this one part changed.
- **Platform (all of it)**: tenant-aware, record-aware, every procedure replayed in a sandbox copy of the tenant, two repair rounds, facts and known issues checked by tools, hand-off with the evidence, prompt caching, and a model gate that decides in euros.

## Run it

```bash
pip install -e ".[dev]"
pytest -q                        # engines, retrieval, replay, pipeline, gates, service
pbr dev && pbr claims            # every design over the dev weeks (7.6 s here)
pbr readme && pbr export         # regenerate this README, the charts and the dashboard data
pbr serve                        # the service on :8080
cd dashboard && npm ci && npm run dev
```

```bash
curl -s localhost:8080/v1/tickets -H 'content-type: application/json' -d '{"demo": {"week": 3, "index": 7}}'
curl -s localhost:8080/v1/tickets/<id>              # status, reply or hand-off, the replay log, cost
curl -s localhost:8080/v1/queue                     # tickets waiting for a person, with the draft and the evidence
```

With `ANTHROPIC_API_KEY` set and `{"backend": "anthropic", ...}` the same pipeline drafts with Claude.

## Study discipline

Claims live in `configs/claims.yml` and were locked (`results/heldout.lock`) before the held-out seeds were run once
(`docs/HELDOUT_LOG.md`). A failed claim is reported, not rewritten. CI reruns the dev weeks and checks that numbers
and verdicts reproduce and that this README is generated, not edited.
