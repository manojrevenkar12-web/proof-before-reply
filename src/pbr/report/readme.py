"""Generate README.md and docs/charts/*.svg from results/. Edit docs/README.template.md, never README.md."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

ORDER = ["people_only", "rag_bot", "tenant_aware_bot", "platform_no_proof", "platform_no_records", "platform_no_repair",
         "platform_no_model_gate", "platform_with_shadow", "platform"]
LABEL = {
    "people_only": "Support team only",
    "rag_bot": "Help-centre bot (RAG)",
    "tenant_aware_bot": "Tenant-aware bot, no proof",
    "platform_no_proof": "Platform without the replay",
    "platform_no_records": "Platform, replay without records",
    "platform_no_repair": "Platform without repair",
    "platform_no_model_gate": "Platform, cheaper model everywhere",
    "platform_with_shadow": "Platform with a shadow period",
    "platform": "Platform (all of it)",
}
NOTE = {
    "people_only": "every ticket answered by a support agent (96% right, 13 minutes for a how-to).",
    "rag_bot": "retrieval over the help centre and an answer; no tenant, no checks.",
    "tenant_aware_bot": "reads the tenant's version, edition and modules and filters articles by version; sends what it drafts.",
    "platform": "tenant-aware, record-aware, every procedure replayed in a sandbox copy of the tenant, two repair rounds, facts and known "
                "issues checked by tools, hand-off with the evidence, prompt caching, and a model gate that decides in euros.",
}
LEAD = "platform"
INK, MUTED, HI, BASE = "#1b1a17", "#66625a", "#0f6b5a", "#d9d4c7"


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def bars(rows, title: str, fmt, w=780, x0=280) -> str:
    h = 46 + 30 * len(rows)
    maxv = max(abs(v) for _, v, _ in rows) * 1.18 or 1
    body = f'<text x="16" y="26" font-size="15" font-weight="600" fill="{INK}">{_esc(title)}</text>'
    for k, (label, v, hi) in enumerate(rows):
        y = 44 + 30 * k
        bw = (w - x0 - 110) * max(v, 0) / maxv
        body += f'<text x="{x0 - 10}" y="{y + 15}" font-size="13" text-anchor="end" fill="{INK if hi else MUTED}" font-weight="{600 if hi else 400}">{_esc(label)}</text>'
        body += f'<rect x="{x0}" y="{y + 3}" width="{max(bw, 1):.1f}" height="18" rx="3" fill="{HI if hi else BASE}"/>'
        body += f'<text x="{x0 + bw + 8:.1f}" y="{y + 16}" font-size="13" fill="{INK}">{fmt(v)}</text>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{_esc(title)}" '
            f'font-family="Inter, Helvetica, Arial, sans-serif"><rect width="{w}" height="{h}" fill="#ffffff"/>{body}</svg>\n')


def pct(v: float) -> str:
    return f"{100 * v:.1f}%"


def eur(v: float) -> str:
    return f"€{v:,.2f}"


def render(root: Path) -> None:
    res = root / "results"
    split = "heldout" if (res / "heldout.json").exists() else "dev"
    r = json.loads((res / f"{split}.json").read_text())
    cl = json.loads((res / f"claims-{split}.json").read_text()) if (res / f"claims-{split}.json").exists() else None
    world = yaml.safe_load((root / "configs/world.yml").read_text())
    platform = yaml.safe_load((root / "configs/platform.yml").read_text())
    D, X = r["designs"], r["derived"]
    L, P = D[LEAD], D["people_only"]
    charts = root / "docs/charts"
    charts.mkdir(parents=True, exist_ok=True)
    (charts / "wrong.svg").write_text(bars([(LABEL[k], D[k]["wrong_sent"], k == LEAD) for k in ORDER], f"Wrong answers that reached a customer ({D[LEAD]['tickets']:,} tickets)", lambda v: f"{v:,.0f}"))
    (charts / "staff.svg").write_text(bars([(LABEL[k], D[k]["staff_min"], k == LEAD) for k in ORDER], "Staff minutes per ticket", lambda v: f"{v:.2f}"))
    (charts / "cost.svg").write_text(bars([(LABEL[k], D[k]["cost"]["total"], k == LEAD) for k in ORDER], "Cost per ticket: staff, model and wrong replies", eur))

    def row(k: str) -> str:
        x = D[k]
        name = f"**{LABEL[k]}**" if k == LEAD else LABEL[k]
        return (f"| {name} | {pct(x['correct'])} | {x['wrong_sent']} ({x['wrong_legal']}) | {pct(x['auto_share'])} | {x['handoffs']} | {x['staff_min']:.2f} | "
                f"{pct(x['within_1h'])} | €{x['model_eur']:.4f} | {eur(x['cost']['total'])} |")

    gate = r["gate"].get(LEAD, [])
    gate_rows = "\n".join(f"| `{g['slice']}` | {g['n']} | {g['incumbent']['wrong']:.2f} → {g['candidate']['wrong']:.2f} | {g['incumbent']['reply']:.2f} → {g['candidate']['reply']:.2f} | "
                          f"€{g['saving_eur']:.4f} | {eur(g['risk_eur'])} | {'take the cheaper model' if g['accept'] else 'keep the incumbent'} |" for g in gate)
    fam = r["families"][LEAD]
    fam_rows = "\n".join(f"| {f.replace('_', ' ')} | {v['n']} | {pct(v['auto'])} | {pct(v['correct'])} | {v['wrong']} |" for f, v in fam.items())
    findings = "- Every claim held." if not cl else ("\n".join(f"- ❌ **{x['id']}**: " + "; ".join(f"`{c['path']}` was {c['lhs']} against {c['op']} {c['rhs']}" for c in x["checks"] if not c["ok"])
                                                              for x in cl["claims"] if not x["holds"]) or "- Every claim held.")
    vals = {
        "split": "held-out" if split == "heldout" else "dev",
        "run_note": ("The held-out seeds were run once, after the claims and the dev results were locked." if split == "heldout"
                     else "These are dev seeds, used to build and tune; the held-out seeds have not been run yet."),
        "weeks": r["weeks"], "tickets": f"{L['tickets']:,}",
        "c1": world["products"]["kontora"]["tickets_per_week"], "c2": world["products"]["lohnwerk"]["tickets_per_week"], "c2_from": world["products"]["lohnwerk"]["live_from_week"],
        "table": "\n".join(row(k) for k in ORDER),
        "claims": "\n".join(f"- {'✅' if x['holds'] else '❌'} **{x['id']}**: {x['text']}" for x in cl["claims"]) if cl else "Not evaluated yet.",
        "held": f"{cl['held']} of {cl['total']}" if cl else "–",
        "findings": findings,
        "designs": "\n".join(f"- **{LABEL[k]}**: {NOTE.get(k, 'the platform with this one part changed.')}" for k in ORDER),
        "c_l": pct(L["correct"]), "c_p": pct(P["correct"]), "c_t": pct(D["tenant_aware_bot"]["correct"]), "c_r": pct(D["rag_bot"]["correct"]),
        "w_l": L["wrong_sent"], "w_p": P["wrong_sent"], "w_np": D["platform_no_proof"]["wrong_sent"], "w_nr": D["platform_no_records"]["wrong_sent"],
        "w_t": D["tenant_aware_bot"]["wrong_sent"], "w_ng": D["platform_no_model_gate"]["wrong_sent"], "w_sh": D["platform_with_shadow"]["wrong_sent"],
        "staff_l": f"{L['staff_min']:.2f}", "staff_p": f"{P['staff_min']:.1f}", "staff_cut": pct(X["staff_cut_vs_people"]),
        "staff_hours_saved": f"{P['staff_hours'] - L['staff_hours']:,.0f}",
        "cost_l": eur(L["cost"]["total"]), "cost_p": eur(P["cost"]["total"]), "cost_cut": pct(X["cost_cut_vs_people"]),
        "auto": pct(L["auto_share"]), "h1": pct(L["within_1h"]), "handoffs": L["handoffs"], "ho_nr": D["platform_no_repair"]["handoffs"], "w_nrep": D["platform_no_repair"]["wrong_sent"],
        "repaired": L["repaired"], "agent_wrong": L["wrong_by_agent"], "cache": pct(L["cached_share"]), "model_l": f"€{L['model_eur']:.4f}",
        "saving": f"€{X['saving_ungated_model_eur']:.4f}", "extra_wrong": X["extra_wrong_ungated_model"], "gate_acc": X["gate_accepted"], "gate_n": X["gate_task_types"],
        "c2_l": pct(L["client2_first4_auto"]), "c2_sh": pct(D["platform_with_shadow"]["client2_first4_auto"]), "shadow_min": f"{X['shadow_extra_staff_min']:.2f}",
        "gate_table": gate_rows or "| – | – | – | – | – | – | – |",
        "fam_table": fam_rows,
        "mc_week": platform["model_change"]["week"],
        "seconds": r["seconds"],
    }
    text = (root / "docs/README.template.md").read_text()
    for k, v in vals.items():
        text = text.replace("{{" + k + "}}", str(v))
    (root / "README.md").write_text(text)
