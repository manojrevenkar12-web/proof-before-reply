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

## Results ({{split}} weeks)

{{weeks}} weeks of tickets from two clients: Kontora, an accounting product ({{c1}} tickets a week from week 0), and
Lohnwerk, a payroll product ({{c2}} a week from week {{c2_from}}); {{tickets}} tickets in all, 70% in German. Every
design meets the same tickets and the same model slips. {{run_note}}

| Design | Correct | Wrong replies sent (legal / fiscal) | Answered by the agent | Handed to a person | Staff min / ticket | First answer within 1 h | Model € / ticket | Cost / ticket |
|---|---|---|---|---|---|---|---|---|
{{table}}

Cost per ticket counts staff time (€48 an hour), model tokens (cached context at a tenth of the price) and wrong
replies (€60, or €150 when it touches e-invoicing, DATEV, payroll or ELSTER). Weights are in `configs/platform.yml`.

![wrong](docs/charts/wrong.svg)
![staff](docs/charts/staff.svg)
![cost](docs/charts/cost.svg)

What the numbers say:

- **As right as the support team, without its queue.** {{c_l}} correct against {{c_p}} for people alone; {{w_l}} wrong
  replies against {{w_p}}. Staff time falls from {{staff_p}} to {{staff_l}} minutes a ticket ({{staff_cut}} less,
  {{staff_hours_saved}} hours over the period), and {{h1}} of tickets get their answer within the hour.
- **The tenant is the first win.** A help-centre bot gets {{c_r}} right; reading the tenant's version, edition and
  modules lifts the same model to {{c_t}}. Still {{w_t}} wrong replies, so it cannot run alone.
- **The replay is what makes it safe.** Without it the same agent sends {{w_np}} wrong replies. With a replay that
  cannot see the customer's records (a customer without a Leitweg-ID, an employee without a contribution group), a
  sandbox of healthy stand-ins passes broken answers: {{w_nr}} wrong replies.
- **Repair keeps tickets off the queue.** The replay's error (a menu that moved in 12.0, a module that is off, a missing
  record field) goes back to the model with the menu map; {{repaired}} replies were sent only after a repair.
  Without it, {{ho_nr}} tickets end with a person instead of {{handoffs}}.
- **Evaluations decide in euros.** In week {{mc_week}} a cheaper model arrives. Switched on everywhere it saves
  {{saving}} a ticket and sends {{extra_wrong}} more wrong replies. The gate replays each task type's evaluation set
  (tickets resolved before) with both models and accepts the cheaper one only where the saving covers the worst
  plausible extra wrong replies: it accepted {{gate_acc}} of {{gate_n}} task types.
- **The second client is live on day one.** On the shared platform {{c2_l}} of Lohnwerk's tickets in its first four
  weeks were answered by the agent; with a shadow period it was {{c2_sh}}.
- **Cost.** {{cost_l}} per ticket against {{cost_p}} with people alone ({{cost_cut}} less). Prompt caching serves
  {{cache}} of input tokens from cache; model spend is {{model_l}} a ticket.

### Pre-registered claims: {{held}} hold

{{claims}}

### What failed

{{findings}}

### Limits (measured, not hidden)

- **A replay proves steps, not intent.** {{agent_wrong}} wrong replies passed it: a transposed digit in a Leitweg-ID
  that the product accepts, a billing ticket misread as a how-to whose steps happen to run. Nothing in a sandbox can
  catch those; sampling replies for review can.
- **A shadow period costs more than it saves here:** {{shadow_min}} extra staff minutes a ticket and {{w_sh}} wrong
  answers against {{w_l}}, because people get 4% wrong too. A pilot can still be the client's choice.
- **Repair trades a few wrong replies for far fewer hand-offs.** Without it: {{w_nrep}} wrong replies and {{ho_nr}}
  hand-offs; with it: {{w_l}} and {{handoffs}}. A repaired draft passes the replay but can still carry a slip the
  replay cannot see.
- **Some tickets still need people:** real defects (LW-900 in Lohnwerk 2027.1 is unknown to the help centre), features
  outside the edition, and drafts that fail the replay twice.
- **What is simulated:** the two products, their tenants and tickets, the people and the models (Claude-class
  profiles in `configs/world.yml`). The product engines, retrieval, the replay, repair, the gate and the pipeline are
  real code; the `Anthropic` client calls the Messages API with prompt caching, but this study did not.

### By task type (platform)

| Task type | Tickets | By the agent | Correct | Wrong replies |
|---|---|---|---|---|
{{fam_table}}

### The model gate, task type by task type

| Task type | Eval cases | Wrong rate, incumbent → candidate | Reply rate | Saving / ticket | Risk / ticket | Decision |
|---|---|---|---|---|---|---|
{{gate_table}}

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

{{designs}}

## Run it

```bash
pip install -e ".[dev]"
pytest -q                        # engines, retrieval, replay, pipeline, gates, service
pbr dev && pbr claims            # every design over the dev weeks ({{seconds}} s here)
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
