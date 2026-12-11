"""Run every design over a split and reduce the per-ticket records to the numbers the claims and the README use."""

from __future__ import annotations

import time
from collections import defaultdict

import numpy as np

from pbr.platform.pipeline import Design
from pbr.sim.run import World, run_design


def _candidates(w: World) -> dict[str, list[str]]:
    """Tickets worth replaying in the dashboard, one per kind of trouble, chosen from the tickets before any design runs."""
    out: dict[str, list[str]] = defaultdict(list)
    for wk in range(w.w["weeks"]):
        for t in w.tickets(wk):
            if t.family == "numbering" and t.tenant.version == "12.0" and wk < w.w["kb_late"]["kontora:set_prefix"]:
                out["stale-article"].append(t.id)
            if t.family == "xrechnung" and "leitweg" in t.issues and "KF-E1207" not in t.text:
                out["record-level"].append(t.id)
            if t.family == "payroll" and "employee" in t.issues and "tables" in t.issues:
                out["two-causes"].append(t.id)
            if t.family == "journal_crash":
                out["real-defect"].append(t.id)
            if t.kind == "route" and t.truth["queue"] == "sales":
                out["edition"].append(t.id)
            if t.family == "pdf_missing":
                out["known-issue"].append(t.id)
    return {k: v[:20] for k, v in out.items()}


def summarise(rows: list[dict], platform: dict) -> dict:
    n = len(rows)
    eur = platform["prices"]["eur"]
    staff_min = float(np.mean([r["minutes"] for r in rows]))
    wrong = [r for r in rows if r["wrong_sent"]]
    wrong_eur = sum(eur["wrong_reply_legal"] if r["legal"] else eur["wrong_reply"] for r in wrong) / n
    model_eur = float(np.mean([r["model_eur"] for r in rows]))
    cost = {"staff": staff_min / 60 * eur["staff_hour"], "model": model_eur, "wrong": wrong_eur}
    agent = [r for r in rows if r["path"] == "agent"]
    paths = defaultdict(int)
    for r in rows:
        paths[r["path"]] += 1
    tok_in = sum(r["tokens"] for r in rows) or 1
    c2 = [r for r in rows if r["product"] == "lohnwerk"]
    c2_first = [r for r in c2 if r["week"] < min(x["week"] for x in c2) + 4] if c2 else []
    return {
        "tickets": n,
        "correct": sum(r["correct"] for r in rows) / n,
        "wrong_sent": len(wrong),
        "wrong_legal": sum(r["legal"] for r in wrong),
        "wrong_by_agent": sum(1 for r in agent if not r["correct"]),
        "auto_share": len(agent) / n,
        "handoffs": paths.get("handoff", 0),
        "shadow": paths.get("shadow", 0),
        "staff_min": staff_min,
        "staff_hours": sum(r["minutes"] for r in rows) / 60,
        "model_eur": model_eur,
        "cost": {**cost, "total": sum(cost.values())},
        "within_1h": float(np.mean([r["hours"] <= 1 for r in rows])),
        "proof_caught": sum(1 for r in rows if r.get("proof_failed") or r.get("repairs", 0) > 0),
        "repaired": sum(1 for r in agent if r.get("repairs", 0) > 0),
        "cached_share": sum(r["cached"] for r in rows) / tok_in,
        "client2_first4_auto": float(np.mean([r["path"] == "agent" for r in c2_first])) if c2_first else 0.0,
        "client2_first4_wrong": sum(r["wrong_sent"] for r in c2_first),
        "paths": {k: v / n for k, v in paths.items()},
    }


def by(rows: list[dict], key: str) -> dict:
    g = defaultdict(list)
    for r in rows:
        g[r[key]].append(r)
    return {str(k): {"n": len(v), "correct": float(np.mean([r["correct"] for r in v])), "auto": float(np.mean([r["path"] == "agent" for r in v])),
                     "wrong": sum(r["wrong_sent"] for r in v), "staff_min": float(np.mean([r["minutes"] for r in v]))} for k, v in sorted(g.items())}


def run_split(world: dict, platform: dict, split: str) -> dict:
    t0 = time.time()
    w = World(world, split)
    cands = _candidates(w)
    keep = {t for ids in cands.values() for t in ids}
    lead = platform["lead"]
    designs, families, weeks, products, gates, lives, traces = {}, {}, {}, {}, {}, {}, {}
    for name, spec in platform["designs"].items():
        r = run_design(w, Design(name, **spec), platform, keep if name in (lead, "tenant_aware_bot") else None)
        designs[name] = summarise(r["rows"], platform)
        families[name] = by(r["rows"], "family")
        weeks[name] = by(r["rows"], "week")
        products[name] = by(r["rows"], "product")
        if r["gate"]:
            gates[name] = r["gate"]
        if r["live"]:
            lives[name] = r["live"]
        if r["traces"]:
            traces[name] = r["traces"]
    D = designs
    L = D[lead]
    derived = {
        "staff_cut_vs_people": 1 - L["staff_min"] / D["people_only"]["staff_min"],
        "cost_cut_vs_people": 1 - L["cost"]["total"] / D["people_only"]["cost"]["total"],
        "wrong_ratio_without_proof": D["platform_no_proof"]["wrong_sent"] / max(1, L["wrong_sent"]),
        "wrong_ratio_without_records": D["platform_no_records"]["wrong_sent"] / max(1, L["wrong_sent"]),
        "handoff_ratio_without_repair": D["platform_no_repair"]["handoffs"] / max(1, L["handoffs"]),
        "extra_wrong_ungated_model": D["platform_no_model_gate"]["wrong_sent"] - L["wrong_sent"],
        "saving_ungated_model_eur": L["model_eur"] - D["platform_no_model_gate"]["model_eur"],
        "gate_accepted": sum(g["accept"] for g in gates.get(lead, [])),
        "gate_task_types": len(gates.get(lead, [])),
        "shadow_extra_staff_min": D["platform_with_shadow"]["staff_min"] - L["staff_min"],
    }
    examples = {}
    tr = traces.get(lead, {})
    for kind, ids in sorted(cands.items()):
        bot = traces.get("tenant_aware_bot", {})
        contrast = [i for i in ids if i in tr and i in bot and tr[i]["correct"] and not bot[i]["correct"]]  # display only: a case where the two differ
        replied = [i for i in contrast if tr[i]["status"] == "replied"]
        tid = next((i for i in replied if tr[i]["repairs"] > 0), (replied or contrast or ids)[0])
        t = next(t for wk in range(world["weeks"]) for t in w.tickets(wk) if t.id == tid)
        examples[kind] = {"id": tid, "ticket": {"product": t.tenant.product, "family": t.family, "week": t.week, "lang": t.lang, "text": t.text,
                                                "tenant": t.tenant.config(), "kind": t.kind, "truth": {k: v for k, v in t.truth.items() if k != "blocks"}},
                          **{name: trs.get(tid) for name, trs in traces.items()}}
    return {"split": split, "weeks": world["weeks"], "seconds": round(time.time() - t0, 1), "designs": designs, "families": families,
            "weeks_by_design": weeks, "products": products, "derived": derived, "gate": gates, "live": lives, "examples": examples}
