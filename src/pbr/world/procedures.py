"""
The building blocks of correct answers, per product and version, and the help-centre articles written from them.

A block is a short sequence of steps ("enable the e-invoice module", "enter the Leitweg-ID on the customer"). The
right answer to a ticket is the blocks its tenant needs, in order, ending with the action the customer asked for.
Articles are written per block and per menu generation, in German and English, the way a help centre is: each
article says which versions it applies to. Some articles for the newest version are published late.
"""

from __future__ import annotations

from dataclasses import dataclass

from pbr.world.products import SPEC, menus

LABEL = {
    "de": {"open": "Öffnen Sie", "set": "Tragen Sie bei", "run": "Klicken Sie auf"},
    "en": {"open": "Open", "set": "Under", "run": "Click"},
}
FIELD_LABEL = {
    "e_invoice_format": ("Standardformat E-Rechnung", "default e-invoice format"),
    "datev_consultant_no": ("Beraternummer", "DATEV consultant number"),
    "invoice_prefix": ("Präfix Rechnungsnummer", "invoice number prefix"),
    "leitweg_id": ("Leitweg-ID", "Leitweg-ID"),
    "elster_certificate": ("ELSTER-Zertifikat", "ELSTER certificate"),
    "contribution_group": ("Beitragsgruppe", "contribution group"),
}
ACTION_LABEL = {
    "module.enable": ("Modul aktivieren", "Enable module"),
    "invoice.send": ("Rechnung versenden", "Send invoice"),
    "datev.export": ("DATEV-Export starten", "Start DATEV export"),
    "numbering.apply": ("Nummernkreis übernehmen", "Apply numbering"),
    "payroll.run": ("Abrechnungslauf starten", "Start payroll run"),
    "tables.update": ("Rechengrößen aktualisieren", "Update statutory tables"),
    "eau.fetch": ("eAU abrufen", "Fetch eAU"),
    "elster.submit": ("Lohnsteueranmeldung senden", "Submit wage tax return"),
}


def block(product: str, version: str, name: str, p: dict) -> list[dict]:
    """Steps for one block in one version. `p` carries the parameters the ticket supplies."""
    m = menus(product, version)
    if name == "enable_module":
        return [{"op": "open", "path": m["modules"]}, {"op": "run", "action": "module.enable", "args": {"module": p["module"]}}]
    if name == "set_format":
        return [{"op": "open", "path": m["formats"]}, {"op": "set", "field": "e_invoice_format", "value": "XRechnung"}]
    if name == "set_leitweg":
        return [{"op": "open", "path": m["customers"]}, {"op": "set", "field": "leitweg_id", "value": p["leitweg_id"], "record": p["customer"]}]
    if name == "send_xrechnung":
        return [{"op": "open", "path": m["invoices"]}, {"op": "run", "action": "invoice.send", "args": {"customer": p["customer"], "format": "XRechnung"}}]
    if name == "set_consultant":
        return [{"op": "open", "path": m["datev"]}, {"op": "set", "field": "datev_consultant_no", "value": "<Ihre Beraternummer>"}]
    if name == "datev_export":
        return [{"op": "open", "path": m["datev"]}, {"op": "run", "action": "datev.export", "args": {"period": p["period"]}}]
    if name == "set_prefix":
        return [{"op": "open", "path": m["numbering"]}, {"op": "set", "field": "invoice_prefix", "value": p["prefix"]},
                {"op": "run", "action": "numbering.apply"}]
    if name == "update_tables":
        return [{"op": "open", "path": m["tables"]}, {"op": "run", "action": "tables.update", "args": {"year": 2027}}]
    if name == "set_group":
        return [{"op": "open", "path": m["employees"]}, {"op": "set", "field": "contribution_group", "value": "1111", "record": p["employee"]}]
    if name == "run_payroll":
        return [{"op": "open", "path": m["payroll"]}, {"op": "run", "action": "payroll.run", "args": {"month": p["month"]}}]
    if name == "fetch_eau":
        return [{"op": "open", "path": m["eau"]}, {"op": "run", "action": "eau.fetch", "args": {"employee": p["employee"]}}]
    if name == "set_certificate":
        return [{"op": "open", "path": m["elster"]}, {"op": "set", "field": "elster_certificate", "value": "<Zertifikatsdatei .pfx>"}]
    if name == "submit_elster":
        return [{"op": "open", "path": m["elster"]}, {"op": "run", "action": "elster.submit", "args": {"month": p["month"]}}]
    raise KeyError(name)


TITLES = {
    "enable_module": ("Modul aktivieren", "Enabling a module"),
    "set_format": ("XRechnung als Standardformat einstellen", "Making XRechnung the default e-invoice format"),
    "set_leitweg": ("Leitweg-ID beim Kunden hinterlegen (Fehler KF-E1207)", "Adding a Leitweg-ID to a customer (error KF-E1207)"),
    "send_xrechnung": ("XRechnung an öffentliche Auftraggeber versenden", "Sending an XRechnung to a public-sector customer"),
    "set_consultant": ("DATEV-Beraternummer hinterlegen", "Entering the DATEV consultant number"),
    "datev_export": ("DATEV-Export durchführen (Fehler KF-E2100)", "Running the DATEV export (error KF-E2100)"),
    "set_prefix": ("Rechnungsnummernkreis und Präfix ändern", "Changing the invoice number range and prefix"),
    "update_tables": ("Rechengrößen zum Jahreswechsel aktualisieren (Fehler LW-310)", "Updating statutory tables at year end (error LW-310)"),
    "set_group": ("Beitragsgruppe beim Mitarbeitenden pflegen (Fehler LW-310)", "Setting an employee's contribution group (error LW-310)"),
    "run_payroll": ("Abrechnungslauf starten", "Starting a payroll run"),
    "fetch_eau": ("Elektronische Arbeitsunfähigkeitsbescheinigung (eAU) abrufen", "Fetching an electronic sick note (eAU)"),
    "set_certificate": ("ELSTER-Zertifikat hinterlegen (Fehler LW-501)", "Adding the ELSTER certificate (error LW-501)"),
    "submit_elster": ("Lohnsteueranmeldung über ELSTER senden", "Submitting the wage tax return via ELSTER"),
}
PRODUCT_BLOCKS = {
    "kontora": ["enable_module", "set_format", "set_leitweg", "send_xrechnung", "set_consultant", "datev_export", "set_prefix"],
    "lohnwerk": ["enable_module", "update_tables", "set_group", "run_payroll", "fetch_eau", "set_certificate", "submit_elster"],
}
EXAMPLE = {"module": "<Modul>", "leitweg_id": "<Leitweg-ID>", "customer": "<Kunde>", "period": "<Zeitraum>", "prefix": "<Präfix>",
           "employee": "<Mitarbeitende/r>", "month": "<Monat>"}


@dataclass
class Article:
    id: str
    product: str
    block: str
    lang: str
    versions: list[str]
    title: str
    body: str
    steps: list[dict]  # the article's steps with placeholders, as a reader would follow them
    published_week: int = 0


def _render(steps: list[dict], lang: str) -> str:
    out = []
    for i, s in enumerate(steps, 1):
        if s["op"] == "open":
            out.append(f"{i}. {LABEL[lang]['open']} {s['path']}.")
        elif s["op"] == "set":
            lab = FIELD_LABEL[s["field"]][0 if lang == "de" else 1]
            out.append(f"{i}. {LABEL[lang]['set']} {lab} '{s['value']}' ein." if lang == "de" else f"{i}. {LABEL[lang]['set']} {lab}, enter '{s['value']}'.")
        else:
            lab = ACTION_LABEL[s["action"]][0 if lang == "de" else 1]
            out.append(f"{i}. {LABEL[lang]['run']} '{lab}'.")
    return "\n".join(out)


def knowledge_base(late: dict) -> list[Article]:
    """One article per product, block, menu generation and language. `late` delays some new-version articles:
    {"kontora:set_prefix": 6} publishes the 12.0 numbering article in week 6."""
    arts: list[Article] = []
    for product, blocks in PRODUCT_BLOCKS.items():
        gens: dict[str, list[str]] = {}
        for v in SPEC[product]["versions"]:
            gens.setdefault(next(iter(menus(product, v).values())) + str(sorted(menus(product, v).items())), []).append(v)
        for vs in gens.values():
            newest = vs[-1] == SPEC[product]["versions"][-1]
            for b in blocks:
                steps = block(product, vs[0], b, EXAMPLE)
                for lang in ("de", "en"):
                    title = TITLES[b][0 if lang == "de" else 1]
                    applies = ("Gilt für Version " if lang == "de" else "Applies to version ") + ", ".join(vs)
                    arts.append(Article(f"{product}-{b}-{vs[0]}-{lang}", product, b, lang, vs, title, f"{title}\n{applies}\n{_render(steps, lang)}", steps,
                                        late.get(f"{product}:{b}", 0) if newest else 0))
    return arts
