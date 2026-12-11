# AGENTS.md

How to work in this repository, for people and coding agents alike.

## Fast feedback

```bash
pip install -e ".[dev]"
ruff check src tests && pytest -q      # seconds
pbr dev && pbr claims                  # every design over the dev weeks (~1 min)
pbr readme && pbr export               # README, charts, dashboard data
cd dashboard && npm ci && npm test && npm run build
```

## Invariants

1. **The platform never sees the truth.** `pbr.platform` and `pbr.clients` must not import `pbr.world.tickets`,
   `pbr.world.score` or `pbr.sim`. They may use `pbr.world.products`: the product engine and the tenant are what a
   real deployment has too (a sandbox copy of the customer's installation). Only the simulated models read a ticket's
   truth.
2. **Nothing procedural is sent unproved.** A how-to reaches a customer only after its steps replayed to the expected
   event in a sandbox copy of that tenant, with the tenant's real records mirrored in. Facts and known issues are
   checked by tools. Anything that does not pass goes to a person with the draft and the failed replay.
3. **The sandbox never touches the tenant.** `Sandbox.of(tenant)` works on a deep copy; tests guard this.
4. **Secrets do not reach a prompt.** Tool output reduces credentials and identifiers (`*_no`, `*_certificate`) to
   set or not set; record findings name what is missing, never the record's other fields.
5. **Same luck for every design.** Every random draw is keyed (`pbr.lib.keyed`) on seed, ticket and purpose, never on
   call order. A design change changes outcomes, never the dice.
6. **Settings live in config.** The world, the clients and the model profiles in `configs/world.yml`; designs, gates and
   prices in `configs/platform.yml`. No magic numbers in code.
7. **A client is an adapter, not a fork.** Client-specific knowledge (required record fields, stand-ins, known issues,
   capability modules) lives in `pbr/clients/<client>.py`. If an adapter needs more than that, the platform is missing
   a concept: add it to the platform.
8. **Generated files are generated.** `README.md`, `docs/charts/*` and `dashboard/public/data/results.json` come from
   `pbr readme` and `pbr export`. Edit `docs/README.template.md` instead.
9. **Held-out runs once.** `pbr lock` hashes the claims and the dev results; `pbr heldout` refuses if either changed and
   refuses to run twice. A failed claim is reported, never rewritten. Log the run in `docs/HELDOUT_LOG.md`.

## Conventions

- Python 3.11+, numpy and PyYAML in the core; FastAPI only in `pbr.serve`.
- A tool never raises into the pipeline: it returns `{"ok": False, "code": ..., "error": ...}` the model can read.
- Every model call records the prompt version (`PROMPT_VERSION` in `pbr/platform/llm.py`) in the trace.
- Commit messages say what changed and why, in plain words.
