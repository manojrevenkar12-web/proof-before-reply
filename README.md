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

## Results (dev weeks)

12 weeks of tickets from two clients: Kontora, an accounting product (90 tickets a week from week 0), and
Lohnwerk, a payroll product (70 a week from week 4); 1,640 tickets in all, 70% in German. Every
design meets the same tickets and the same model slips. These are dev seeds, used to build and tune; the held-out seeds have not been run yet.

| Design | Correct | Wrong replies sent (legal / fiscal) | Answered by the agent | Handed to a person | Staff min / ticket | First answer within 1 h | Model € / ticket | Cost / ticket |
|---|---|---|---|---|---|---|---|---|
| Support team only | 95.9% | 68 (25) | 0.0% | 0 | 10.97 | 0.0% | €0.0000 | €12.64 |
| Help-centre bot (RAG) | 35.7% | 1055 (634) | 100.0% | 0 | 0.00 | 100.0% | €0.0134 | €73.40 |
| Tenant-aware bot, no proof | 83.2% | 276 (185) | 100.0% | 0 | 0.00 | 100.0% | €0.0113 | €20.26 |
| Platform without the replay | 91.1% | 146 (55) | 100.0% | 0 | 0.00 | 100.0% | €0.0114 | €8.37 |
| Platform, replay without records | 88.9% | 182 (164) | 98.8% | 20 | 0.09 | 98.8% | €0.0117 | €15.74 |
| Platform without repair | 97.8% | 36 (24) | 92.9% | 116 | 0.55 | 92.9% | €0.0114 | €3.08 |
| Platform, cheaper model everywhere | 97.1% | 47 (29) | 97.4% | 43 | 0.19 | 97.4% | €0.0080 | €3.47 |
| Platform with a shadow period | 97.0% | 49 (23) | 74.8% | 21 | 1.61 | 74.8% | €0.0119 | €4.35 |
| **Platform (all of it)** | 97.9% | 34 (21) | 98.5% | 25 | 0.10 | 98.5% | €0.0119 | €2.49 |

Cost per ticket counts staff time (€48 an hour), model tokens (cached context at a tenth of the price) and wrong
replies (€60, or €150 when it touches e-invoicing, DATEV, payroll or ELSTER). Weights are in `configs/platform.yml`.

![wrong](docs/charts/wrong.svg)
![staff](docs/charts/staff.svg)
![cost](docs/charts/cost.svg)

What the numbers say:

- **As right as the support team, without its queue.** 97.9% correct against 95.9% for people alone; 34 wrong
  replies against 68. Staff time falls from 11.0 to 0.10 minutes a ticket (99.1% less,
  297 hours over the period), and 98.5% of tickets get their answer within the hour.
- **The tenant is the first win.** A help-centre bot gets 35.7% right; reading the tenant's version, edition and
  modules lifts the same model to 83.2%. Still 276 wrong replies, so it cannot run alone.
- **The replay is what makes it safe.** Without it the same agent sends 146 wrong replies. With a replay that
  cannot see the customer's records (a customer without a Leitweg-ID, an employee without a contribution group), a
  sandbox of healthy stand-ins passes broken answers: 182 wrong replies.
- **Repair keeps tickets off the queue.** The replay's error (a menu that moved in 12.0, a module that is off, a missing
  record field) goes back to the model with the menu map; 91 replies were sent only after a repair.
  Without it, 116 tickets end with a person instead of 25.
- **Evaluations decide in euros.** In week 7 a cheaper model arrives. Switched on everywhere it saves
  €0.0039 a ticket and sends 13 more wrong replies. The gate replays each task type's evaluation set
  (tickets resolved before) with both models and accepts the cheaper one only where the saving covers the worst
  plausible extra wrong replies: it accepted 0 of 24 task types.
- **The second client is live on day one.** On the shared platform 98.9% of Lohnwerk's tickets in its first four
  weeks were answered by the agent; with a shadow period it was 22.9%.
- **Cost.** €2.49 per ticket against €12.64 with people alone (80.3% less). Prompt caching serves
  44.7% of input tokens from cache; model spend is €0.0119 a ticket.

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

- **A replay proves steps, not intent.** 33 wrong replies passed it: a transposed digit in a Leitweg-ID
  that the product accepts, a billing ticket misread as a how-to whose steps happen to run. Nothing in a sandbox can
  catch those; sampling replies for review can.
- **A shadow period costs more than it saves here:** 1.50 extra staff minutes a ticket and 49 wrong
  answers against 34, because people get 4% wrong too. A pilot can still be the client's choice.
- **Some tickets still need people:** real defects (LW-900 in Lohnwerk 2027.1 is unknown to the help centre), features
  outside the edition, and drafts that fail the replay twice.
- **What is simulated:** the two products, their tenants and tickets, the people and the models (Claude-class
  profiles in `configs/world.yml`). The product engines, retrieval, the replay, repair, the gate and the pipeline are
  real code; the `Anthropic` client calls the Messages API with prompt caching, but this study did not.

### By task type (platform)

| Task type | Tickets | By the agent | Correct | Wrong replies |
|---|---|---|---|---|
| bank sync | 154 | 99.4% | 99.4% | 1 |
| bav | 62 | 100.0% | 100.0% | 0 |
| billing | 203 | 99.5% | 98.0% | 4 |
| datev | 220 | 99.5% | 97.3% | 6 |
| eau | 127 | 98.4% | 97.6% | 3 |
| elster | 100 | 100.0% | 95.0% | 5 |
| journal crash | 71 | 98.6% | 100.0% | 0 |
| numbering | 164 | 95.7% | 97.6% | 4 |
| payroll | 141 | 99.3% | 97.2% | 4 |
| pdf missing | 136 | 94.9% | 99.3% | 1 |
| xrechnung | 262 | 98.5% | 97.7% | 6 |

### The model gate, task type by task type

| Task type | Eval cases | Wrong rate, incumbent → candidate | Reply rate | Saving / ticket | Risk / ticket | Decision |
|---|---|---|---|---|---|---|
| `kontora/bank_sync/de` | 40 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0053 | €3.78 | keep the incumbent |
| `kontora/bank_sync/en` | 23 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0054 | €6.28 | keep the incumbent |
| `kontora/billing/de` | 40 | 0.00 → 0.00 | 1.00 → 0.97 | €0.0052 | €3.84 | keep the incumbent |
| `kontora/billing/en` | 28 | 0.00 → 0.00 | 0.96 → 0.96 | €0.0056 | €5.26 | keep the incumbent |
| `kontora/datev/de` | 40 | 0.00 → 0.03 | 1.00 → 0.97 | €0.0104 | €15.78 | keep the incumbent |
| `kontora/datev/en` | 38 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0104 | €9.92 | keep the incumbent |
| `kontora/numbering/de` | 40 | 0.00 → 0.20 | 0.93 → 0.93 | €0.0113 | €19.26 | keep the incumbent |
| `kontora/numbering/en` | 19 | 0.00 → 0.00 | 0.89 → 0.84 | €0.0113 | €7.74 | keep the incumbent |
| `kontora/pdf_missing/de` | 40 | 0.00 → 0.00 | 0.85 → 0.80 | €0.0063 | €4.00 | keep the incumbent |
| `kontora/pdf_missing/en` | 29 | 0.00 → 0.00 | 1.00 → 0.97 | €0.0052 | €5.24 | keep the incumbent |
| `kontora/xrechnung/de` | 40 | 0.00 → 0.00 | 0.97 → 0.88 | €0.0091 | €9.67 | keep the incumbent |
| `kontora/xrechnung/en` | 40 | 0.00 → 0.00 | 0.95 → 0.95 | €0.0091 | €9.45 | keep the incumbent |
| `lohnwerk/bav/de` | 16 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0052 | €8.63 | keep the incumbent |
| `lohnwerk/bav/en` | 2 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0052 | €34.41 | keep the incumbent |
| `lohnwerk/billing/de` | 21 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0052 | €6.81 | keep the incumbent |
| `lohnwerk/billing/en` | 5 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0052 | €20.99 | keep the incumbent |
| `lohnwerk/eau/de` | 37 | 0.00 → 0.03 | 0.95 → 0.84 | €0.0101 | €7.34 | keep the incumbent |
| `lohnwerk/eau/en` | 9 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0091 | €13.81 | keep the incumbent |
| `lohnwerk/elster/de` | 29 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0099 | €12.73 | keep the incumbent |
| `lohnwerk/elster/en` | 9 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0098 | €34.51 | keep the incumbent |
| `lohnwerk/journal_crash/de` | 19 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0059 | €7.44 | keep the incumbent |
| `lohnwerk/journal_crash/en` | 6 | 0.00 → 0.00 | 0.83 → 0.83 | €0.0067 | €18.57 | keep the incumbent |
| `lohnwerk/payroll/de` | 40 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0100 | €9.45 | keep the incumbent |
| `lohnwerk/payroll/en` | 7 | 0.00 → 0.00 | 1.00 → 1.00 | €0.0100 | €41.64 | keep the incumbent |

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
pbr dev && pbr claims            # every design over the dev weeks (7.1 s here)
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
