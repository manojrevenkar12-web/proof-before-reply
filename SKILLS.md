# SKILLS.md

Repeatable tasks, step by step.

## Onboard a new client

1. Write `pbr/clients/<client>.py`: required record fields per task type, a healthy stand-in record, known issues,
   capability modules. Register it in `pbr/clients/__init__.py` (`ADAPTERS`).
2. Give the platform a way into a sandbox copy of the client's tenant (in the study: a `SPEC` entry in
   `pbr/world/products.py`; at a client: their staging API or a tenant export).
3. Index the client's help centre (`Index` takes any list of articles with product, versions and language).
4. Go live on the shared platform from day one. Watch `GET /v1/queue`: hand-offs with a failed replay show what the
   help centre is missing. Only a client who asks for it gets a shadow period (`onboarding_gate`).

## Change a prompt or a model

1. Bump `PROMPT_VERSION` in `pbr/platform/llm.py` (every trace records it).
2. For a model, add its prices to `configs/platform.yml` and, in the study, a profile in `configs/world.yml`.
3. A cheaper model goes through the model gate per task type: it is taken only where the saving covers the worst
   plausible extra wrong replies (`pbr.sim.run.model_gate`). Never switch it on everywhere.
4. Run `pbr dev && pbr claims` and compare with the committed `results/dev.json` before merging.

## Answer a ticket in the queue

1. `GET /v1/tickets/<id>`: the draft, the replay log and the product's error code are there.
2. A defect (an error no draft can avoid) goes to engineering; a missing article goes to the help-centre team.
3. `POST /v1/queue/<id>/resolve` with the answer. The resolution joins the task type's evaluation set, which the
   model gate replays.

## Run the held-out weeks (once)

1. `pbr claims` must show every claim holding on dev. `pbr lock`.
2. Commit the lock. `pbr heldout`. Commit the results whatever they say, add a line to `docs/HELDOUT_LOG.md`.
3. `pbr readme && pbr export`, rebuild the dashboard, `python scripts/screens.py`, commit.
