"""
What the platform may look at and do for a ticket. Everything is read-only against the customer's tenant; the proof
runs in a sandbox copy.

  tenant_config      version, edition, modules, settings (secrets reduced to "set / not set")
  record_findings    records the ticket is about, and records with a missing required field (with the customer's consent)
  menu_map           the menus of the tenant's version (product metadata)
  known_issues       published known issues for the tenant's version
  capability         is a module part of the tenant's edition
  prove              replay a drafted procedure in a sandbox copy of the tenant and check the outcome it promises
"""

from __future__ import annotations

import copy

from pbr.clients import ADAPTERS
from pbr.world.products import SPEC, Sandbox, Tenant, capability, menus


def tenant_config(t: Tenant) -> dict:
    return t.config()


def record_findings(t: Tenant, names: list[str]) -> dict:
    mentioned = {n: {k: v for k, v in r.items() if k in ("public_sector", "leitweg_id", "contribution_group")} for n, r in t.records.items() if n in names}
    missing = [n for n, r in t.records.items() if ADAPTERS[t.product].required_fields(r)]
    return {"mentioned": mentioned, "missing_required_field": missing}


def menu_map(t: Tenant) -> dict:
    return {"version": t.version, "menus": menus(t.product, t.version), "fields": SPEC[t.product]["fields"]}


def known_issues(t: Tenant) -> list[dict]:
    return [k for k in ADAPTERS[t.product].known_issues if t.version in k["versions"]]


def capability_of(t: Tenant, module: str) -> dict:
    return {"module": module, "included": capability(t.product, t.edition, module), "active": module in t.modules}


def synthetic_records(t: Tenant, names: list[str]) -> dict:
    """Without record access the sandbox can only invent healthy stand-ins for the records an answer names."""
    return {n: ADAPTERS[t.product].stand_in(n) for n in names}


def named_records(steps: list[dict]) -> list[str]:
    names = []
    for s in steps:
        for v in [s.get("record"), *((s.get("args") or {}).get(k) for k in ("customer", "employee"))]:
            if isinstance(v, str) and v not in names:
                names.append(v)
    return names


def prove(t: Tenant, steps: list[dict], expect: dict | None, mirror: bool) -> dict:
    """Run the drafted steps in a sandbox copy of the tenant. With `mirror`, the records the answer touches are
    copied too; without it they are healthy stand-ins, so a broken record cannot fail the proof."""
    recs = None if mirror else synthetic_records(t, named_records(steps))
    if mirror:
        recs = copy.deepcopy(t.records)
    sb = Sandbox.of(t, recs)
    res = sb.run(steps)
    happened = bool(expect) and expect in res["events"]
    return {"ok": bool(res["ok"] and happened), "error": res.get("error") or ("" if happened else "the promised outcome did not happen"),
            "code": res.get("code") or ("" if happened else "OUTCOME"), "failed_step": res.get("failed_step"), "log": res["log"]}

