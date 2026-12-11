"""
The support service.

  POST /v1/tickets             answer a ticket; body {"demo": {"split", "week", "index"}} runs a demo ticket with the
                               study's simulated model; {"backend": "anthropic", "tenant": "<id>", "text": "..."} drafts
                               with Claude (ANTHROPIC_API_KEY, PBR_MODEL) against the demo tenants
  GET  /v1/tickets/{id}        status (replied | handed_off), the reply or the draft, the replay log, cost
  GET  /v1/queue               tickets waiting for a person, with the draft and the failed replay
  POST /v1/queue/{id}/resolve  a person's resolution; it joins the evaluation set of its task type
  GET  /v1/evals               evaluation-set size per task type (what the model gate replays)
  GET  /healthz /readyz /metrics
"""

from __future__ import annotations

import logging
import os
import time
import uuid
from collections import defaultdict
from pathlib import Path
from typing import Literal

import yaml
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, generate_latest
from pydantic import BaseModel, Field

from pbr.platform.llm import PROMPT_VERSION, Anthropic
from pbr.platform.pipeline import Design, Meter, Pipeline
from pbr.sim.run import World, run_one, slice_of
from pbr.world.score import correct

ROOT = Path(__file__).resolve().parents[3]
CONF = Path(os.environ.get("PBR_CONFIG", ROOT / "configs"))
WORLD = yaml.safe_load((CONF / "world.yml").read_text())
PLATFORM = yaml.safe_load((CONF / "platform.yml").read_text())
DESIGN = Design(PLATFORM["lead"], **PLATFORM["designs"][PLATFORM["lead"]])

TICKETS = Counter("pbr_tickets_total", "Tickets answered", ["status"])
REPAIRS = Counter("pbr_repairs_total", "Drafts repaired after a failed replay")
EUR = Counter("pbr_model_eur_total", "Model spend in EUR")

log = logging.getLogger("pbr")
app = FastAPI(title="proof-before-reply", version="1.0.0")
worlds: dict[str, World] = {}
tickets: dict[str, dict] = {}
evals: dict[str, list[str]] = defaultdict(list)


class Demo(BaseModel):
    split: Literal["dev", "heldout"] = "dev"
    week: int = Field(3, ge=0, le=11)
    index: int = Field(0, ge=0, le=159)


class TicketIn(BaseModel):
    backend: Literal["simulated", "anthropic"] = "simulated"
    demo: Demo | None = None
    tenant: str | None = Field(None, max_length=16)
    text: str | None = Field(None, max_length=4000)


class Resolution(BaseModel):
    answer: str = Field(..., min_length=1, max_length=4000)
    actor: str = Field(..., min_length=1, max_length=80)


def world(split: str) -> World:
    if split not in worlds:
        worlds[split] = World(WORLD, split)
    return worlds[split]


@app.middleware("http")
async def trace_id(request: Request, call_next):
    tid = request.headers.get("x-trace-id") or uuid.uuid4().hex[:16]
    t0 = time.perf_counter()
    resp = await call_next(request)
    resp.headers["x-trace-id"] = tid
    log.info('{"trace": "%s", "path": "%s", "status": %d, "ms": %.1f}', tid, request.url.path, resp.status_code, (time.perf_counter() - t0) * 1000)
    return resp


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.get("/readyz")
def readyz():
    return {"ok": True, "design": DESIGN.name, "prompt": PROMPT_VERSION}


@app.post("/v1/tickets", status_code=201)
def answer(body: TicketIn):
    meter = Meter(PLATFORM["prices"]["models"])
    if body.backend == "simulated":
        d = body.demo or Demo()
        w = world(d.split)
        ts = w.tickets(d.week)
        if d.index >= len(ts):
            raise HTTPException(422, f"week {d.week} has {len(ts)} tickets")
        t = ts[d.index]
        res = run_one(w, DESIGN, PLATFORM, t, PLATFORM["incumbent"], meter)
        tenant, text, sl = t.tenant, t.text, slice_of(t)
        right = correct(t, res.answer) if res.status == "replied" else None
    else:
        if not (body.tenant and body.text):
            raise HTTPException(422, "tenant and text are required for the anthropic backend")
        w = world("dev")
        tenant = next((x for ts in w.tenants.values() for x in ts if x.id == body.tenant), None)
        if tenant is None:
            raise HTTPException(404, "no such tenant")
        model = Anthropic(os.environ.get("PBR_MODEL", "claude-sonnet-4-5"))
        PLATFORM["prices"]["models"].setdefault(model.name, PLATFORM["prices"]["models"][PLATFORM["incumbent"]])
        res = Pipeline(DESIGN, model, w.index, PLATFORM["prices"]["models"]).run(tenant, body.text, 11, meter)
        text, sl, right = body.text, f"{tenant.product}/unknown/{tenant.lang}", None
    tid = uuid.uuid4().hex[:12]
    tickets[tid] = {"id": tid, "tenant": tenant.id, "product": tenant.product, "version": tenant.version, "text": text, "slice": sl,
                    "status": res.status, "answer": res.answer, "repairs": res.repairs, "why": res.why, "trace": res.trace,
                    "cost": {"eur": round(meter.eur, 6), "calls": meter.calls, "tokens": meter.tokens_in + meter.tokens_out, "cached": meter.tokens_cached,
                             "seconds": round(meter.seconds, 2)}, "resolution": None, **({"correct": right} if right is not None else {})}
    TICKETS.labels(res.status).inc()
    REPAIRS.inc(res.repairs)
    EUR.inc(meter.eur)
    return {k: v for k, v in tickets[tid].items() if k != "trace"}


@app.get("/v1/tickets/{tid}")
def get_ticket(tid: str):
    if tid not in tickets:
        raise HTTPException(404, "no such ticket")
    return tickets[tid]


@app.get("/v1/queue")
def queue():
    return [{k: v for k, v in t.items() if k != "trace"} for t in tickets.values() if t["status"] == "handed_off" and t["resolution"] is None]


@app.post("/v1/queue/{tid}/resolve")
def resolve(tid: str, r: Resolution):
    t = tickets.get(tid)
    if t is None:
        raise HTTPException(404, "no such ticket")
    if t["status"] != "handed_off":
        raise HTTPException(409, "this ticket was answered by the agent")
    if t["resolution"] is not None:
        raise HTTPException(409, "already resolved")
    t["resolution"] = r.model_dump()
    evals[t["slice"]].append(tid)
    return {"id": tid, "slice": t["slice"], "eval_cases": len(evals[t["slice"]])}


@app.get("/v1/evals")
def eval_sets():
    return {k: len(v) for k, v in sorted(evals.items())}


@app.get("/metrics")
def metrics():
    return PlainTextResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)
