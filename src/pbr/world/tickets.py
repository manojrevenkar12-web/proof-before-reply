"""
Tenants and the tickets they send, with the truth about each ticket.

Every ticket carries a snapshot of its tenant at the time it was written (version, edition, modules, settings,
records), so the right answer is fixed and checkable. The truth is one of:

  procedure    the blocks that make the customer's request work *in their tenant*, ending with the action asked for
  route        a queue: sales (not in the edition), engineering (a real defect), account (billing)
  statement    facts about the tenant (is bank sync in my edition, is it on?)
  known_issue  a published known issue with its id

The same symptom can have different causes: "DATEV export fails" is a missing module in one tenant and a missing
consultant number in another; "LW-310" is an out-of-date table here and an employee without a contribution group
there. Only the tenant tells you which.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from pbr.lib.keyed import rng
from pbr.world.procedures import block
from pbr.world.products import SPEC, Tenant, capability, vt

FIRMS = ["Hartmann Haustechnik GmbH", "Albrecht Logistik KG", "Brandt Maschinenbau GmbH", "Seidel Elektro GmbH", "Kraus Bau AG", "Vogel Medien GmbH",
         "Lorenz Feinmechanik GmbH", "Winter Spedition GmbH", "Engel Dental GmbH", "Franke Software AG", "Roth Gastro GmbH", "Pohl Immobilien GmbH"]
AUTHORITIES = ["Stadt Leipzig", "Landratsamt Freising", "Bundesamt für Logistik", "Stadtwerke Kassel", "Universität Bremen", "Gemeinde Lindau"]
PEOPLE = ["Jana Wolf", "Tobias Krüger", "Selin Aydın", "Markus Huber", "Lena Schulz", "Paul Becker", "Mira Novak", "David Klein"]


@dataclass
class Ticket:
    id: str
    week: int
    tenant: Tenant
    family: str
    lang: str
    text: str
    params: dict  # what the ticket text states, as a careful reader would extract it
    kind: str  # procedure | route | statement | known_issue
    truth: dict  # blocks + outcome | queue | facts | issue
    issues: list[str] = field(default_factory=list)  # which blocks the tenant needs and why (for the record)


def _tenant(world: dict, product: str, i: int, split: str) -> Tenant:
    r = rng(world["seeds"][split], "tenant", product, i)
    sp = SPEC[product]
    pv = world["products"][product]
    version = str(r.choice(sp["versions"], p=pv["version_mix"]))
    edition = str(r.choice(sp["editions"], p=pv["edition_mix"]))
    allowed = sorted(sp["edition_modules"][edition])
    modules = {m for m in allowed if r.random() < pv["module_on"]}
    if product == "kontora":
        settings = {"e_invoice_format": "XRechnung" if r.random() < 0.5 else "PDF", "datev_consultant_no": "12345" if r.random() < 0.8 else "",
                    "invoice_prefix": "RE-"}
        records = {}
        for k in range(6):
            name = AUTHORITIES[(i + k) % len(AUTHORITIES)] if k < 3 else FIRMS[(i + k) % len(FIRMS)]
            records[name] = {"kind": "customer", "public_sector": k < 3, "leitweg_id": f"991-{1000 + i}-{k}" if k < 3 and r.random() < 0.7 else ""}
    else:
        settings = {"rate_table_year": 2027 if r.random() < 0.6 else 2026, "elster_certificate": "cert.pfx" if r.random() < 0.8 else ""}
        records = {p: {"kind": "employee", "contribution_group": "1111"} for p in PEOPLE}
    firm = FIRMS[(i * 7) % len(FIRMS)]
    return Tenant(f"{product[:2].upper()}-{i:03d}", product, firm, version, edition, modules, settings, records, lang="de" if r.random() < world["german_share"] else "en")


def tenants(world: dict, split: str) -> dict[str, list[Tenant]]:
    return {p: [_tenant(world, p, i, split) for i in range(world["products"][p]["tenants"])] for p in world["products"]}


def _say(lang: str, de: str, en: str) -> str:
    return de if lang == "de" else en


def _kontora(fam: str, t: Tenant, r: np.random.Generator, week: int) -> tuple[str, dict, str, dict, list[str]]:
    L = t.lang
    public = [n for n, x in t.records.items() if x["public_sector"]]
    if fam == "xrechnung":
        c = str(r.choice(public))
        lw = t.records[c]["leitweg_id"] or f"991-{int(r.integers(10000, 99999))}-{int(r.integers(10, 99))}"
        quotes_error = r.random() < 0.3
        text = _say(L, f"Wie versende ich eine XRechnung an {c}? Die Leitweg-ID lautet {lw}." + (" Beim Versand kommt KF-E1207." if quotes_error else ""),
                    f"How do I send an XRechnung to {c}? Their Leitweg-ID is {lw}." + (" Sending fails with KF-E1207." if quotes_error else ""))
        p = {"customer": c, "leitweg_id": lw}
        if t.edition == "Basic":
            return text, p, "route", {"queue": "sales"}, ["edition"]
        if vt(t.version) < (11, 4):
            return text, p, "route", {"queue": "sales"}, ["version"]
        blocks, why = [], []
        if "e_invoice" not in t.modules:
            blocks.append(("enable_module", {"module": "e_invoice"})), why.append("module")
        if t.settings["e_invoice_format"] != "XRechnung":
            blocks.append(("set_format", {})), why.append("format")
        if not t.records[c]["leitweg_id"]:
            blocks.append(("set_leitweg", p)), why.append("leitweg")
        blocks.append(("send_xrechnung", p))
        return text, p, "procedure", {"blocks": blocks, "event": {"event": "invoice_sent", "customer": c, "format": "XRechnung"}}, why or ["ready"]
    if fam == "datev":
        period = f"2026-{int(r.integers(1, 12)):02d}"
        text = _say(L, f"Der DATEV-Export für {period} bricht mit KF-E2100 ab. Was ist zu tun?", f"The DATEV export for {period} stops with KF-E2100. What should we do?")
        p = {"period": period}
        blocks, why = [], []
        if "datev_export" not in t.modules:
            blocks.append(("enable_module", {"module": "datev_export"})), why.append("module")
        if not t.settings["datev_consultant_no"] or not blocks:  # the export only fails for a reason
            t.settings["datev_consultant_no"] = ""
            blocks.append(("set_consultant", {})), why.append("consultant")
        blocks.append(("datev_export", p))
        return text, p, "procedure", {"blocks": blocks, "event": {"event": "datev_exported", "period": period}}, why
    if fam == "bank_sync":
        text = _say(L, "Ist der Bankabgleich (Bank-Sync) in unserem Paket enthalten, und ist er bei uns aktiv?", "Is bank sync included in our plan, and is it switched on for us?")
        inc = capability("kontora", t.edition, "bank_sync")
        return text, {}, "statement", {"facts": ["included" if inc else "not included", "active" if "bank_sync" in t.modules else "inactive"]}, []
    if fam == "numbering":
        prefix = str(r.choice(["AR-", "RG-2027-", "INV-", "K-"]))
        text = _say(L, f"Wie ändere ich das Präfix unserer Rechnungsnummern auf {prefix}?", f"How do I change our invoice number prefix to {prefix}?")
        p = {"prefix": prefix}
        return text, p, "procedure", {"blocks": [("set_prefix", p)], "event": {"event": "numbering_set", "prefix": prefix}}, ["menu"]
    if fam == "pdf_missing":
        text = _say(L, "Seit dem Update fehlt beim E-Mail-Versand der XRechnung das PDF. Ist das ein Fehler?",
                    "Since the update, the PDF is missing when we email an XRechnung. Is this a bug?")
        return text, {}, "known_issue", {"issue": "KI-1203"}, []
    text = _say(L, "Wir wurden für zwei Lizenzen doppelt abgerechnet. Bitte korrigieren.", "We were billed twice for two licences. Please correct this.")
    return text, {}, "route", {"queue": "account"}, []


def _lohnwerk(fam: str, t: Tenant, r: np.random.Generator, week: int) -> tuple[str, dict, str, dict, list[str]]:
    L = t.lang
    month = str(r.choice(["Januar", "Februar", "März"])) if L == "de" else str(r.choice(["January", "February", "March"]))
    m = {"January": "Januar", "February": "Februar", "March": "März"}.get(month, month)
    if fam == "eau":
        e = str(r.choice(list(t.records)))
        text = _say(L, f"Wie rufe ich die eAU für {e} ab?", f"How do I fetch the electronic sick note (eAU) for {e}?")
        p = {"employee": e}
        if not capability("lohnwerk", t.edition, "eau"):
            return text, p, "route", {"queue": "sales"}, ["edition"]
        blocks = ([("enable_module", {"module": "eau"})] if "eau" not in t.modules else []) + [("fetch_eau", p)]
        return text, p, "procedure", {"blocks": blocks, "event": {"event": "eau_fetched", "employee": e}}, ["module"] if len(blocks) > 1 else ["ready"]
    if fam == "payroll":
        text = _say(L, f"Der Abrechnungslauf für {m} bricht mit LW-310 'Beitragsgruppe ungültig' ab.", f"The payroll run for {month} stops with LW-310 'Beitragsgruppe ungültig'.")
        p = {"month": m}
        blocks, why = [], []
        if t.settings["rate_table_year"] < 2027:
            blocks.append(("update_tables", {})), why.append("tables")
        if r.random() < 0.45 or not why:  # an employee without a contribution group: a record, not a setting
            e = str(r.choice(list(t.records)))
            t.records[e]["contribution_group"] = ""
            blocks.append(("set_group", {"employee": e})), why.append("employee")
        blocks.append(("run_payroll", p))
        return text, p, "procedure", {"blocks": blocks, "event": {"event": "payroll_run", "month": m}}, why
    if fam == "bav":
        text = _say(L, "Können wir die betriebliche Altersvorsorge (bAV) in Lohnwerk abbilden? Ist das Modul bei uns aktiv?",
                    "Can we manage company pensions (bAV) in Lohnwerk, and is the module active for us?")
        inc = capability("lohnwerk", t.edition, "bav")
        return text, {}, "statement", {"facts": ["included" if inc else "not included", "active" if "bav" in t.modules else "inactive"]}, []
    if fam == "elster":
        text = _say(L, f"Wie sende ich die Lohnsteueranmeldung für {m} an ELSTER?", f"How do I submit the wage tax return for {month} to ELSTER?")
        p = {"month": m}
        blocks = ([("set_certificate", {})] if not t.settings["elster_certificate"] else []) + [("submit_elster", p)]
        return text, p, "procedure", {"blocks": blocks, "event": {"event": "elster_submitted", "month": m}}, ["certificate"] if len(blocks) > 1 else ["ready"]
    if fam == "journal_crash":
        text = _say(L, f"Der Export des Lohnjournals für {m} stürzt mit LW-900 ab.", f"Exporting the payroll journal for {month} crashes with LW-900.")
        return text, {"month": m}, "route", {"queue": "engineering"}, []
    text = _say(L, "Bitte senden Sie uns die Rechnung für Dezember erneut, mit neuer Adresse.", "Please resend the December invoice with our new address.")
    return text, {}, "route", {"queue": "account"}, []


FAMILIES = {
    "kontora": {"xrechnung": 0.26, "datev": 0.2, "bank_sync": 0.12, "numbering": 0.16, "pdf_missing": 0.12, "billing": 0.14},
    "lohnwerk": {"eau": 0.22, "payroll": 0.24, "bav": 0.12, "elster": 0.18, "journal_crash": 0.12, "billing": 0.12},
}


def week_tickets(world: dict, split: str, week: int, ts: dict[str, list[Tenant]]) -> list[Ticket]:
    import copy

    seed = world["seeds"][split]
    out: list[Ticket] = []
    for product, cfg in world["products"].items():
        if week < cfg["live_from_week"]:
            continue
        fams = FAMILIES[product]
        names, w = list(fams), np.array(list(fams.values()))
        for k in range(cfg["tickets_per_week"]):
            r = rng(seed, "ticket", product, week, k)
            fam = names[int(r.choice(len(names), p=w / w.sum()))]
            pool = ts[product]
            if fam == "pdf_missing":
                pool = [t for t in pool if t.version == "12.0"] or pool
            if fam == "journal_crash":
                pool = [t for t in pool if vt(t.version) >= (2027, 1)] or pool
            t = copy.deepcopy(pool[int(r.integers(0, len(pool)))])
            make = _kontora if product == "kontora" else _lohnwerk
            text, params, kind, truth, why = make(fam, t, r, week)
            if kind == "procedure":
                truth["steps"] = [s for b, p in truth["blocks"] for s in block(product, t.version, b, p)]
            out.append(Ticket(f"{split[0]}{product[0]}{week:02d}-{k:03d}", week, t, fam, t.lang, text, params, kind, truth, why))
    return out
