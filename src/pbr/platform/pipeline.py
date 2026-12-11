"""
The support pipeline for one ticket: triage, gather context, draft, prove, repair, and either reply or hand the
ticket to a person with the draft and the evidence attached.

  triage     what kind of ticket (procedure, route, statement, known issue) and the parameters it states
  context    tenant configuration, record findings, version-filtered articles, known issues, the menu map
  draft      the answer as executable steps, a queue, facts or a known-issue id, plus the outcome it promises
  check      procedures are replayed in a sandbox copy of the tenant; facts are checked against the capability
             tool; known issues against the release notes; routes are accepted
  repair     the replay's error goes back to the model with the menu map (at most `max_repairs` times)
  hand-off   anything that does not pass goes to a person, who starts from the draft and the failed replay

The pipeline sees the ticket text and the tools. It never sees the right answer.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from pbr.platform import tools
from pbr.platform.llm import PROMPT_VERSION, SYSTEM, Completion, Model, parse
from pbr.platform.retrieval import Index
from pbr.world.products import Tenant


@dataclass(frozen=True)
class Design:
    name: str
    agent: bool = True  # False: people answer everything
    tenant_aware: bool = True  # tenant config, version filter, known issues, menu map
    records: bool = True  # record findings and mirrored records in the proof
    prove: bool = True
    repair: bool = True
    checks: bool = True  # facts and known issues checked by tools
    onboarding_gate: bool = True  # a task type goes live only after its shadow evals pass
    model_gate: str = "gated"  # gated | switch | never: what happens when the cheaper model arrives
    caching: bool = True
    max_repairs: int = 2


@dataclass
class Meter:
    prices: dict
    calls: int = 0
    tokens_in: int = 0
    tokens_cached: int = 0
    tokens_out: int = 0
    eur: float = 0.0
    seconds: float = 0.0
    by_model: dict = field(default_factory=dict)

    def add(self, c: Completion, caching: bool) -> None:
        p = self.prices[c.model]
        cached = c.tokens_cached if caching else 0
        self.calls += 1
        self.tokens_in += c.tokens_in
        self.tokens_cached += cached
        self.tokens_out += c.tokens_out
        self.eur += ((c.tokens_in - cached) * p["in"] + cached * p["cached"] + c.tokens_out * p["out"]) / 1e6
        self.seconds += p["latency_s"] + c.tokens_out / p["tps"]
        self.by_model[c.model] = self.by_model.get(c.model, 0) + 1


@dataclass
class Result:
    status: str  # replied | handed_off
    answer: dict | None  # what was sent (replied) or drafted (handed_off)
    proof: dict | None
    repairs: int
    trace: list[dict]
    meter: Meter
    why: str = ""


class Pipeline:
    def __init__(self, d: Design, model: Model, index: Index, prices: dict):
        self.d, self.m, self.ix, self.prices = d, model, index, prices

    def _call(self, ctx: dict, user: str, mode: str, meter: Meter, trace: list) -> dict | None:
        c = self.m.complete(SYSTEM, ctx, user, mode)
        meter.add(c, self.d.caching)
        out = parse(c.text)
        trace.append({"step": mode, "model": c.model, "prompt": PROMPT_VERSION, "out": out if out is not None else c.text[:200]})
        return out

    def context(self, t: Tenant, text: str, params: dict, week: int) -> dict:
        ctx: dict = {"product": t.product, "week": week}
        version = t.version if self.d.tenant_aware else None
        if self.d.tenant_aware:
            ctx["tenant"] = tools.tenant_config(t)
            ctx["known_issues"] = tools.known_issues(t)
            ctx["menu_map"] = tools.menu_map(t)
        if self.d.records:
            ctx["records"] = tools.record_findings(t, [v for v in params.values() if isinstance(v, str)])
        arts = self.ix.search(text, t.product, week, version, t.lang, k=4)
        ctx["articles"] = [{k: a[k] for k in ("id", "block", "title", "versions", "stale", "steps")} for a in arts]
        ctx["article_index"] = sorted({a["block"] for a in arts})
        return ctx

    def articles_for(self, t: Tenant, blocks: list[str], week: int) -> dict:
        """The help-centre article the platform would open for each block the draft needs."""
        version = t.version if self.d.tenant_aware else None
        out = {}
        for b in blocks:
            hits = [h for h in self.ix.search(b.replace("_", " "), t.product, week, version, t.lang, k=8) if h["block"] == b]
            if hits:
                out[b] = [{k: h[k] for k in ("id", "versions", "stale", "steps")} for h in hits[:2]]
        return out

    def check(self, t: Tenant, a: dict) -> dict:
        kind = a.get("kind")
        if kind == "procedure":
            if not self.d.prove:
                return {"ok": True, "unchecked": True}
            return tools.prove(t, a.get("steps") or [], a.get("expect"), self.d.records)
        if kind == "statement" and self.d.checks and self.d.tenant_aware:
            module = a.get("module")
            if not module:
                return {"ok": False, "code": "CHECK", "error": "statement names no module"}
            cap = tools.capability_of(t, module)
            want = ["included" if cap["included"] else "not included", "active" if cap["active"] else "inactive"]
            return {"ok": sorted(a.get("facts") or []) == sorted(want), "code": "CHECK", "error": f"capability says {want}", "expected": want}
        if kind == "known_issue" and self.d.checks and self.d.tenant_aware:
            ok = any(k["id"] == a.get("issue") for k in tools.known_issues(t))
            return {"ok": ok, "code": "CHECK", "error": "" if ok else "no such known issue for this version"}
        return {"ok": kind in ("route", "procedure", "statement", "known_issue"), "unchecked": True}

    def run(self, t: Tenant, text: str, week: int, meter: Meter) -> Result:
        trace: list[dict] = []
        tri = self._call({"product": t.product}, text, "triage", meter, trace) or {}
        params = tri.get("params") or {}
        ctx = self.context(t, text, params, week)
        draft = self._call(ctx, text, "draft", meter, trace)
        if draft and draft.get("needs"):  # the model asked for the articles of the blocks it decided it needs
            ctx["articles_for_blocks"] = self.articles_for(t, draft["needs"], week)
            draft = self._call(ctx, text, "draft", meter, trace)
        if not draft:
            return Result("handed_off", None, None, 0, trace, meter, "no usable draft")
        res, repairs = self.check(t, draft), 0
        trace.append({"step": "check", "ok": res["ok"], "code": res.get("code", ""), "error": res.get("error", ""), "unchecked": bool(res.get("unchecked"))})
        while not res["ok"] and self.d.repair and repairs < self.d.max_repairs:
            repairs += 1
            ctx_r = {**ctx, "previous_draft": draft, "check_failed": {k: res.get(k) for k in ("code", "error", "failed_step", "expected")}}
            if self.d.tenant_aware:
                ctx_r["menu_map"] = tools.menu_map(t)
            fixed = self._call(ctx_r, text, "repair", meter, trace)
            if not fixed:
                break
            draft = fixed
            res = self.check(t, draft)
            trace.append({"step": "check", "ok": res["ok"], "code": res.get("code", ""), "error": res.get("error", ""), "unchecked": bool(res.get("unchecked"))})
        if res["ok"]:
            return Result("replied", draft, res, repairs, trace, meter)
        return Result("handed_off", draft, res, repairs, trace, meter, res.get("error", ""))

