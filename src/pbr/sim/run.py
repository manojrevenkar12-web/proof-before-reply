"""
Run one design over the weeks. Clients start their engagement in their configured week; with the onboarding gate a
task type (product, family, language) runs in shadow until its evaluation set says it is ready; when the cheaper
model arrives, the model gate decides per task type whether it may take over.
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np

from pbr.lib.keyed import tag, uniform
from pbr.platform.pipeline import Design, Meter, Pipeline, Result
from pbr.platform.retrieval import Index
from pbr.sim.model import SimModel
from pbr.world.procedures import knowledge_base
from pbr.world.score import LEGAL, correct
from pbr.world.tickets import Ticket, tenants, week_tickets


class World:
    def __init__(self, world: dict, split: str):
        self.w, self.split, self.seed = world, split, world["seeds"][split]
        self.tenants = tenants(world, split)
        self.index = Index(knowledge_base(world["kb_late"]))
        self._weeks: dict[int, list[Ticket]] = {}

    def tickets(self, week: int) -> list[Ticket]:
        if week not in self._weeks:
            self._weeks[week] = week_tickets(self.w, self.split, week, self.tenants)
        return self._weeks[week]

    def u(self, *k) -> float:
        return float(uniform(tag(self.seed, *k), np.zeros(1))[0])


def ALL_SLICES(w: World) -> list[str]:  # noqa: N802
    from pbr.world.tickets import FAMILIES

    return [f"{p}/{f}/{lang}" for p in FAMILIES for f in FAMILIES[p] for lang in ("de", "en")]


def slice_of(t: Ticket) -> str:
    return f"{t.tenant.product}/{t.family}/{t.lang}"


def run_one(w: World, d: Design, platform: dict, t: Ticket, model: str, meter: Meter | None = None) -> Result:
    m = SimModel(model, w.w["models"][model], t, w.seed)
    meter = meter or Meter(platform["prices"]["models"])
    return Pipeline(d, m, w.index, platform["prices"]["models"]).run(t.tenant, t.text, t.week, meter)


def human(w: World, t: Ticket, assisted: bool, cfg: dict) -> dict:
    ppl = w.w["people"]
    minutes = ppl["minutes"][t.kind] + (ppl["engineering_minutes"] if t.kind == "route" and t.truth["queue"] == "engineering" else 0)
    if assisted:
        minutes *= ppl["assisted_factor"]
    ok = w.u(t.id, "human") < ppl["correct"]
    return {"minutes": minutes, "correct": ok, "hours": ppl["first_response_hours"] * (0.5 + w.u(t.id, "queue"))}


def run_design(w: World, d: Design, platform: dict, keep: set[str] | None = None) -> dict:
    gate = platform["onboarding"]
    mc = platform["model_change"]
    shadow: dict[str, list[dict]] = defaultdict(list)
    live: dict[str, int] = {}  # slice -> week it went live
    resolved: dict[str, list[Ticket]] = defaultdict(list)  # the evaluation set: tickets a person (or a proved reply) resolved
    cheap: dict[str, bool] = {}
    gate_log: list[dict] = []
    rows, traces = [], {}
    for week in range(w.w["weeks"]):
        if d.agent and week == mc["week"] and d.model_gate != "never":
            cheap = model_gate(w, d, platform, resolved, gate_log) if d.model_gate == "gated" else {sl: True for sl in ALL_SLICES(w)}
        for t in w.tickets(week):
            sl = slice_of(t)
            model = mc["candidate"] if (d.agent and week >= mc["week"] and cheap.get(sl, False)) else platform["incumbent"]
            meter = Meter(platform["prices"]["models"])
            row = {"ticket": t.id, "week": week, "product": t.tenant.product, "family": t.family, "lang": t.lang, "kind": t.kind, "slice": sl,
                   "legal": t.family in LEGAL, "model": model if d.agent else "people"}
            res = None
            if not d.agent:
                h = human(w, t, False, platform)
                row.update(path="person", correct=h["correct"], wrong_sent=not h["correct"], minutes=h["minutes"], hours=h["hours"])
            else:
                res = run_one(w, d, platform, t, model, meter)
                is_live = not d.onboarding_gate or sl in live
                if is_live and res.status == "replied":
                    ok = correct(t, res.answer)
                    row.update(path="agent", correct=ok, wrong_sent=not ok, minutes=0.0, hours=meter.seconds / 3600)
                    resolved[sl].append(t) if ok else None
                else:
                    h = human(w, t, res.answer is not None, platform)
                    row.update(path="shadow" if not is_live else "handoff", correct=h["correct"], wrong_sent=not h["correct"], minutes=h["minutes"], hours=h["hours"])
                    if h["correct"]:
                        resolved[sl].append(t)
                    if not is_live:
                        shadow[sl].append({"replied": res.status == "replied", "right": res.status == "replied" and correct(t, res.answer)})
                        s = shadow[sl]
                        replied = [x for x in s if x["replied"]]
                        if len(s) >= gate["min_cases"] and replied and sum(x["right"] for x in replied) / len(replied) >= gate["min_precision"]:
                            live[sl] = week + 1
                row.update(repairs=res.repairs, proof_failed=bool(res.proof and not res.proof.get("ok")), status=res.status)
            row.update(model_eur=meter.eur, calls=meter.calls, tokens=meter.tokens_in + meter.tokens_out, cached=meter.tokens_cached)
            rows.append(row)
            if keep is not None and t.id in keep and res is not None:
                traces[t.id] = {"status": res.status, "path": row["path"], "correct": row["correct"], "repairs": res.repairs, "answer": res.answer,
                                "trace": res.trace, "why": res.why, "eur": round(meter.eur, 5)}
    return {"rows": rows, "live": live, "gate": gate_log, "traces": traces}


def wilson_upper(k: int, n: int, z: float = 1.64) -> float:
    if n == 0:
        return 1.0
    ph = k / n
    return (ph + z * z / (2 * n) + z * ((ph * (1 - ph) + z * z / (4 * n)) / n) ** 0.5) / (1 + z * z / n)


def model_gate(w: World, d: Design, platform: dict, resolved: dict, log: list) -> dict:
    """Replay each task type's evaluation set with the incumbent and the candidate, and decide in money: the candidate
    takes a task type only if its saving per ticket covers the worst plausible extra wrong replies (upper confidence
    bound) and extra hand-offs."""
    mc, eur, out = platform["model_change"], platform["prices"]["eur"], {}
    ppl = w.w["people"]
    for sl, ts in sorted(resolved.items()):
        sample = ts[-mc["eval_cases"] :]
        res = {}
        for m in (platform["incumbent"], mc["candidate"]):
            rs = [run_one(w, d, platform, t, m) for t in sample]
            rep = [(t, r) for t, r in zip(sample, rs) if r.status == "replied"]
            res[m] = {"reply": len(rep) / max(1, len(sample)), "wrong_n": sum(not correct(t, r.answer) for t, r in rep),
                      "eur": float(np.mean([r.meter.eur for r in rs])) if rs else 0.0}
        inc, cand = res[platform["incumbent"]], res[mc["candidate"]]
        n = len(sample)
        fam = sl.split("/")[1]
        wrong_cost = eur["wrong_reply_legal"] if fam in LEGAL else eur["wrong_reply"]
        kind = sample[0].kind if sample else "procedure"
        handoff_cost = ppl["minutes"][kind] * ppl["assisted_factor"] * eur["staff_hour"] / 60
        extra_wrong = max(0.0, wilson_upper(cand["wrong_n"], n) - inc["wrong_n"] / max(1, n))
        risk = extra_wrong * wrong_cost + max(0.0, inc["reply"] - cand["reply"]) * handoff_cost
        saving = inc["eur"] - cand["eur"]
        ok = n >= mc["min_cases"] and saving > risk
        out[sl] = ok
        log.append({"slice": sl, "n": n, "accept": ok, "saving_eur": saving, "risk_eur": risk,
                    "incumbent": {"reply": inc["reply"], "wrong": inc["wrong_n"] / max(1, n), "eur": inc["eur"]},
                    "candidate": {"reply": cand["reply"], "wrong": cand["wrong_n"] / max(1, n), "eur": cand["eur"]}})
    return out
