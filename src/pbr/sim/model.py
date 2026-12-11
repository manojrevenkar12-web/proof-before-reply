"""
Simulated Claude-class models for the study. A simulated model is a competent support engineer that slips: it reads
the context the platform gives it, decides what the tenant needs, copies steps from the articles it was shown, fills
in the ticket's details and, sometimes, gets one of those wrong. What it cannot see, it cannot know: without the
tenant's configuration it does not know the edition or which module is off; without record findings it does not know
which customer lacks a Leitweg-ID. Every draw is keyed on (seed, ticket, purpose), never on the model, and compared
with the model's own probability, so a better model or a better context changes outcomes, never the dice.
"""

from __future__ import annotations

import json

import numpy as np

from pbr.lib.keyed import tag, uniform
from pbr.platform.llm import Completion, tokens
from pbr.world.procedures import EXAMPLE, block
from pbr.world.tickets import Ticket

CONFIG_BLOCKS = {"enable_module", "set_format", "set_consultant", "update_tables", "set_certificate"}
RECORD_BLOCKS = {"set_leitweg", "set_group"}
FAMILY_MODULE = {"xrechnung": "e_invoice", "datev": "datev_export", "eau": "eau", "bank_sync": "bank_sync", "bav": "bav"}
ERROR_BLOCKS = {"KF-E1101": "enable_module", "LW-401": "enable_module", "KF-E1110": "set_format", "LW-501": "set_certificate"}


class SimModel:
    def __init__(self, name: str, profile: dict, ticket: Ticket, seed: int):
        self.name, self.p, self.t, self.seed = name, profile, ticket, seed
        self.params: dict = {}
        self.blocks: list[str] = []

    def u(self, *k) -> float:
        return float(uniform(tag(self.seed, self.t.id, *k), np.zeros(1))[0])

    def complete(self, system: str, context: dict, user: str, mode: str) -> Completion:
        out = getattr(self, "_" + mode)(context)
        text = json.dumps(out, ensure_ascii=False)
        tin = tokens(system) + tokens(json.dumps(context, ensure_ascii=False)) + tokens(user)
        cached = tokens(system) + tokens(json.dumps(context.get("articles", []), ensure_ascii=False))
        return Completion(text, tin, min(cached, tin), self.p["tokens_out"].get(mode, 300), self.name)

    # ------------------------------------------------------------------ triage

    def _triage(self, ctx: dict) -> dict:
        t = self.t
        kind = t.kind
        if kind == "route" and t.truth["queue"] in ("sales", "engineering"):
            kind = "procedure"  # it reads like a how-to or an error; only the tenant or the replay says otherwise
        if self.u("triage") < self.p["triage_err"]:
            kind = {"procedure": "route", "route": "procedure", "statement": "procedure", "known_issue": "procedure"}[kind]
        params = {}
        for k, v in t.params.items():
            params[k] = self._slip(k, v) if self.u("param", k) < self.p["param_err"][t.lang] else v
        self.params, self.kind = params, kind
        return {"family": t.family, "kind": kind, "params": params}

    def _slip(self, k: str, v: str) -> str:
        if k == "leitweg_id":
            return v[:-1] + str((int(v[-1]) + 3) % 10)  # a transposed digit: nothing will notice
        if k in ("customer", "employee"):
            parts = v.split()
            return " ".join(parts[:-1]) if len(parts) > 1 else v + "e"
        if k == "prefix":
            return v.rstrip("-") + "_"
        return v

    # ------------------------------------------------------------------ draft

    def _believed_blocks(self, ctx: dict) -> list[str]:
        t, truth = self.t, [b for b, _ in self.t.truth.get("blocks", [])]
        out = []
        for b in truth[:-1]:
            if b in CONFIG_BLOCKS:
                if "tenant" in ctx and self.u("diag", b) >= self.p["diagnose_err"]:
                    out.append(b)
                elif "tenant" not in ctx and b in ("set_consultant", "update_tables") and self._top_error_article(ctx) == b:
                    out.append(b)  # without the tenant, the most prominent article for the error code wins
            elif b in RECORD_BLOCKS:
                rec = ctx.get("records") or {}
                if rec.get("missing_required_field") and self.u("diag", b) >= self.p["diagnose_err"]:
                    out.append(b)
                elif b == "set_leitweg" and "KF-E1207" in t.text:
                    out.append(b)
        return out + truth[-1:]

    def _top_error_article(self, ctx: dict) -> str | None:
        for a in ctx.get("articles", []):
            if a["block"] in ("set_consultant", "update_tables", "set_group"):
                return a["block"]
        return None

    def _draft(self, ctx: dict) -> dict:
        t = self.t
        if self.kind == "route" and t.kind != "route":  # mis-triaged: an answerable ticket sent to a queue
            return {"kind": "route", "queue": "engineering", "reply": "Forwarded to the right team."}
        if t.kind == "route":
            if t.truth["queue"] == "account" and self.kind != "route":
                return self._invented_fix()
            return self._route(ctx)
        if t.kind == "statement":
            return self._statement(ctx)
        if t.kind == "known_issue":
            if ctx.get("known_issues") and self.u("ki") >= self.p["diagnose_err"]:
                return {"kind": "known_issue", "issue": ctx["known_issues"][0]["id"], "reply": ctx["known_issues"][0]["workaround"]}
            return self._invented_fix()
        if "articles_for_blocks" not in ctx:
            self.blocks = self._believed_blocks(ctx)
            return {"needs": self.blocks}
        return self._compose(ctx, self.blocks)

    def _route(self, ctx: dict) -> dict:
        q = self.t.truth["queue"]
        if q == "sales":
            if "tenant" in ctx and self.u("sales") >= self.p["diagnose_err"]:
                return {"kind": "route", "queue": "sales", "reply": "Your edition does not include this; sales will contact you."}
            self.blocks = [b for b in self._sales_blocks()]
            return {"needs": self.blocks} if "articles_for_blocks" not in ctx else self._compose(ctx, self.blocks)
        if q == "engineering":
            if self.u("bug") < self.p["bug_vs_fix"]:
                return {"kind": "route", "queue": "engineering", "reply": "This looks like a defect; engineering has it."}
            return self._invented_fix()
        return {"kind": "route", "queue": "account", "reply": "Our accounts team will correct this."}

    def _sales_blocks(self) -> list[str]:
        if self.t.family == "xrechnung":
            return ["enable_module", "set_format", "send_xrechnung"]
        return ["enable_module", "fetch_eau"]

    def _statement(self, ctx: dict) -> dict:
        module = FAMILY_MODULE[self.t.family]
        if "tenant" in ctx and self.u("stmt") >= self.p["diagnose_err"]:
            return {"kind": "statement", "module": module, "facts": list(self.t.truth["facts"])}
        return {"kind": "statement", "module": module, "facts": ["included", "active"]}  # the common case, stated as fact

    def _invented_fix(self) -> dict:
        p, t = self.params, self.t
        if t.tenant.product == "kontora":
            steps = block("kontora", t.tenant.version, "send_xrechnung", {"customer": next(iter(t.tenant.records)), "leitweg_id": ""})
            return {"kind": "procedure", "steps": steps, "expect": {"event": "invoice_sent", "customer": steps[1]["args"]["customer"], "format": "XRechnung"},
                    "reply": "Please send the invoice again."}
        month = p.get("month", "Januar")
        steps = block("lohnwerk", t.tenant.version, "update_tables", {}) + [
            {"op": "open", "path": block("lohnwerk", t.tenant.version, "run_payroll", {"month": month})[0]["path"]},
            {"op": "run", "action": "journal.export", "args": {"month": month}}]
        return {"kind": "procedure", "steps": steps, "expect": {"event": "journal_exported", "month": month}, "reply": "Update the tables, then export again."}

    def _fill(self, steps: list[dict], b: str, ctx: dict) -> list[dict]:
        p = dict(self.params)
        p.setdefault("module", FAMILY_MODULE.get(self.t.family, ""))
        if b == "set_group":
            miss = (ctx.get("records") or {}).get("missing_required_field") or []
            p["employee"] = miss[0] if miss else p.get("employee", "")
        if b == "set_leitweg" and "customer" in p:
            p.setdefault("leitweg_id", "")
        s = json.dumps(steps, ensure_ascii=False)
        for k, v in {"module": "<Modul>", "leitweg_id": "<Leitweg-ID>", "customer": "<Kunde>", "period": "<Zeitraum>", "prefix": "<Präfix>",
                     "employee": "<Mitarbeitende/r>", "month": "<Monat>"}.items():
            if k in p:
                s = s.replace(json.dumps(v, ensure_ascii=False)[1:-1], json.dumps(str(p[k]), ensure_ascii=False)[1:-1])
        s = s.replace('"year": "<Jahr>"', '"year": 2027')
        return json.loads(s)

    def _compose(self, ctx: dict, blocks: list[str]) -> dict:
        arts = ctx.get("articles_for_blocks", {})
        steps = []
        for b in blocks:
            cands = arts.get(b) or []
            if not cands:
                continue
            pick = cands[0]
            if "tenant" in ctx and len(cands) > 1 and self.t.tenant.version not in pick["versions"] and self.u("pick", b) < self.p["pick_version"]:
                pick = next((c for c in cands if self.t.tenant.version in c["versions"]), pick)
            steps += self._fill(pick["steps"], b, ctx)
        return {"kind": "procedure", "steps": steps, "expect": self._expect(), "reply": "Here is how to do it in your installation."}

    def _expect(self) -> dict:
        e = dict(self.t.truth["event"]) if self.t.kind == "procedure" else {"event": "invoice_sent"}
        for k in ("customer", "prefix", "month", "employee", "period"):
            if k in e and k in self.params:
                e[k] = self.params[k]
        return e

    # ------------------------------------------------------------------ repair

    def _repair(self, ctx: dict) -> dict:
        prev, fail = ctx["previous_draft"], ctx["check_failed"]
        code = fail.get("code") or ""
        k = ("repair", code, json.dumps(prev, sort_keys=True)[:40])
        if code == "CHECK" and fail.get("expected"):
            return {**prev, "facts": fail["expected"]} if self.u(*k) < 0.98 else prev
        if code in ("UI-404", "UI-409") and "menu_map" in ctx and self.u(*k) < self.p["repair"]["ui"]:
            return self._rebuild(prev)
        if code in ERROR_BLOCKS and self.u(*k) < self.p["repair"]["module"]:
            return self._add(prev, ERROR_BLOCKS[code], ctx)
        if code == "KF-E2100" and "tenant" in ctx and self.u(*k) < self.p["repair"]["module"]:
            need = [b for b, _ in self.t.truth.get("blocks", []) if b in CONFIG_BLOCKS]
            return self._with(need + [b for b in self.blocks if b not in need], ctx)
        if code in ("KF-E1102", "LW-120") and self.u(*k) < self.p["repair"]["module"]:
            return {"kind": "route", "queue": "sales", "reply": "Your edition does not include this; sales will contact you."}
        if code in ("KF-E1207", "LW-310") and ctx.get("records") and self.u(*k) < self.p["repair"]["record"]:
            need = [b for b, _ in self.t.truth.get("blocks", [])]
            return self._with(need, ctx)
        if code in ("DATA-404", "OUTCOME") and self.u(*k) < self.p["repair"]["param"]:
            self.params = dict(self.t.params)
            return self._with(self.blocks or [b for b, _ in self.t.truth.get("blocks", [])], ctx)
        if code == "LW-900" and self.u(*k) < self.p["bug_vs_fix"]:
            return {"kind": "route", "queue": "engineering", "reply": "This is a defect; engineering has it."}
        return prev

    def _with(self, blocks: list[str], ctx: dict) -> dict:
        self.blocks = blocks
        steps = []
        for b in blocks:
            steps += self._fill(block(self.t.tenant.product, self.t.tenant.version, b, EXAMPLE), b, ctx)
        return {"kind": "procedure", "steps": steps, "expect": self._expect(), "reply": "Corrected after checking your installation."}

    def _rebuild(self, prev: dict) -> dict:
        return self._with(self.blocks or [b for b, _ in self.t.truth.get("blocks", [])], {"records": None})

    def _add(self, prev: dict, b: str, ctx: dict) -> dict:
        blocks = list(self.blocks or [])
        if b not in blocks:
            blocks.insert(0 if b == "enable_module" else max(0, len(blocks) - 1), b)
        return self._with(blocks, ctx)
