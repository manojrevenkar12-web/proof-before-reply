"""
Two DACH B2B software products, as executable engines. Each tenant runs one version, one edition and a set of
modules, with its own settings and records. A support answer that gives steps ("open X, set Y, run Z") can be
*executed* here: menus, fields and actions exist only in some versions and editions, and actions check their
preconditions the way the real product would, with the product's own error codes.

  Kontora   accounting for the Mittelstand: e-invoicing (XRechnung), DATEV export, bank sync, numbering
  Lohnwerk  payroll and HR: payroll runs, electronic sick notes (eAU), ELSTER filing, company pensions (bAV)

The menus moved between versions (Kontora 12.0, Lohnwerk 2027.1), which is what makes yesterday's help article
wrong today.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any


def vt(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split("."))


@dataclass
class Tenant:
    id: str
    product: str
    company: str
    version: str
    edition: str
    modules: set[str]
    settings: dict[str, Any]
    records: dict[str, dict[str, Any]]  # name -> record
    lang: str = "de"

    def config(self) -> dict:
        """What a support tool may read: configuration, never record contents."""
        return {"tenant": self.id, "product": self.product, "company": self.company, "version": self.version, "edition": self.edition,
                "modules": sorted(self.modules), "settings": {k: (v is not None and v != "") if k.endswith(("_no", "_certificate")) else v for k, v in self.settings.items()}}


# ------------------------------------------------------------------ the products' surfaces

SPEC: dict[str, dict] = {
    "kontora": {
        "versions": ["11.2", "11.4", "12.0"],
        "editions": ["Basic", "Pro", "Enterprise"],
        "edition_modules": {"Basic": {"datev_export"}, "Pro": {"datev_export", "e_invoice", "bank_sync"},
                            "Enterprise": {"datev_export", "e_invoice", "bank_sync", "multi_company"}},
        "menus": {
            "11": {"modules": "Verwaltung > Module", "formats": "Stammdaten > Formate", "customers": "Stammdaten > Kunden",
                   "datev": "Buchhaltung > DATEV-Export", "numbering": "Einstellungen > Nummernkreise", "invoices": "Belege > Rechnungen"},
            "12": {"modules": "Einstellungen > Module", "formats": "Einstellungen > E-Rechnung", "customers": "Kunden",
                   "datev": "Export > DATEV", "numbering": "Einstellungen > Belege > Nummernkreise", "invoices": "Belege > Rechnungen"},
        },
        "fields": {"e_invoice_format": "formats", "datev_consultant_no": "datev", "invoice_prefix": "numbering", "leitweg_id": "customers"},
    },
    "lohnwerk": {
        "versions": ["2026.1", "2026.2", "2027.1"],
        "editions": ["Start", "Plus", "Konzern"],
        "edition_modules": {"Start": {"elster"}, "Plus": {"elster", "eau", "zeitwirtschaft"}, "Konzern": {"elster", "eau", "zeitwirtschaft", "bav"}},
        "menus": {
            "2026": {"modules": "Verwaltung > Module", "employees": "Personal > Mitarbeiter", "payroll": "Abrechnung > Lauf",
                     "eau": "Meldewesen > eAU", "elster": "Meldewesen > ELSTER", "tables": "Verwaltung > Tabellen"},
            "2027": {"modules": "Einstellungen > Module", "employees": "Mitarbeitende", "payroll": "Abrechnung > Lauf starten",
                     "eau": "Meldungen > eAU abrufen", "elster": "Meldungen > ELSTER", "tables": "Einstellungen > Rechengrößen"},
        },
        "fields": {"elster_certificate": "elster", "contribution_group": "employees"},
    },
}


def menu_family(product: str, version: str) -> str:
    if product == "kontora":
        return "12" if vt(version) >= (12, 0) else "11"
    return "2027" if vt(version) >= (2027, 1) else "2026"


def menus(product: str, version: str) -> dict[str, str]:
    return SPEC[product]["menus"][menu_family(product, version)]


class StepError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code


# ------------------------------------------------------------------ the engine


@dataclass
class Sandbox:
    """An executable copy of a tenant. `run(steps)` returns what happened, step by step."""

    t: Tenant
    here: str = ""
    log: list[dict] = field(default_factory=list)
    events: list[dict] = field(default_factory=list)

    @classmethod
    def of(cls, tenant: Tenant, records: dict | None = None) -> Sandbox:
        t = copy.deepcopy(tenant)
        if records is not None:
            t.records = copy.deepcopy(records)
        return cls(t)

    def run(self, steps: list[dict]) -> dict:
        for i, s in enumerate(steps):
            try:
                self._step(s)
                self.log.append({"step": i, "ok": True, **s})
            except StepError as e:
                self.log.append({"step": i, "ok": False, "code": e.code, "error": str(e), **s})
                return {"ok": False, "failed_step": i, "code": e.code, "error": str(e), "log": self.log, "events": self.events}
            except (KeyError, TypeError, ValueError) as e:
                self.log.append({"step": i, "ok": False, "code": "BAD-STEP", "error": f"malformed step: {e}", **s})
                return {"ok": False, "failed_step": i, "code": "BAD-STEP", "error": f"malformed step: {e}", "log": self.log, "events": self.events}
        return {"ok": True, "log": self.log, "events": self.events}

    # -- primitives

    def _step(self, s: dict) -> None:
        op = s["op"]
        if op == "open":
            if s["path"] not in menus(self.t.product, self.t.version).values():
                raise StepError("UI-404", f"menu '{s['path']}' does not exist in version {self.t.version}")
            self.here = s["path"]
        elif op == "set":
            self._set(s["field"], s["value"], s.get("record"))
        elif op == "run":
            getattr(self, "_" + s["action"].replace(".", "_"))(**(s.get("args") or {}))
        else:
            raise StepError("BAD-STEP", f"unknown op {op}")

    def _need_menu(self, key: str) -> None:
        if self.here != menus(self.t.product, self.t.version)[key]:
            raise StepError("UI-409", f"this action is not available from '{self.here or 'the start page'}'")

    def _set(self, fld: str, value: Any, record: str | None) -> None:
        spec = SPEC[self.t.product]["fields"]
        if fld not in spec:
            raise StepError("UI-404", f"no field '{fld}'")
        self._need_menu(spec[fld])
        if record is not None:
            if record not in self.t.records:
                raise StepError("DATA-404", f"no record '{record}'")
            self.t.records[record][fld] = value
        else:
            self.t.settings[fld] = value

    def _module_enable(self, module: str) -> None:
        self._need_menu("modules")
        allowed = SPEC[self.t.product]["edition_modules"][self.t.edition]
        if module not in allowed:
            code = "KF-E1102" if self.t.product == "kontora" else "LW-120"
            raise StepError(code, f"module {module} is not part of the {self.t.edition} edition")
        self.t.modules.add(module)
        self.events.append({"event": "module_enabled", "module": module})

    # -- Kontora

    def _invoice_send(self, customer: str, format: str = "PDF") -> None:
        self._need_menu("invoices")
        if customer not in self.t.records:
            raise StepError("DATA-404", f"no customer '{customer}'")
        if format in ("XRechnung", "ZUGFeRD"):
            if vt(self.t.version) < (11, 4):
                raise StepError("KF-E1100", "e-invoices need version 11.4 or later")
            if self.t.edition == "Basic":
                raise StepError("KF-E1102", "the Basic edition cannot send e-invoices")
            if "e_invoice" not in self.t.modules:
                raise StepError("KF-E1101", "module E-Rechnung is not active")
            if self.t.settings.get("e_invoice_format") != format:
                raise StepError("KF-E1110", f"default e-invoice format is not {format}")
            if format == "XRechnung" and self.t.records[customer].get("public_sector") and not self.t.records[customer].get("leitweg_id"):
                raise StepError("KF-E1207", "Leitweg-ID is missing on the customer")
        self.events.append({"event": "invoice_sent", "customer": customer, "format": format})

    def _datev_export(self, period: str) -> None:
        self._need_menu("datev")
        if "datev_export" not in self.t.modules or not self.t.settings.get("datev_consultant_no"):
            raise StepError("KF-E2100", "DATEV export failed")  # the product does not say why; the tenant does
        self.events.append({"event": "datev_exported", "period": period})

    def _numbering_apply(self) -> None:
        self._need_menu("numbering")
        self.events.append({"event": "numbering_set", "prefix": self.t.settings.get("invoice_prefix")})

    # -- Lohnwerk

    def _payroll_run(self, month: str) -> None:
        self._need_menu("payroll")
        if self.t.settings.get("rate_table_year", 0) < 2027:
            raise StepError("LW-310", "Beitragsgruppe ungültig")
        for _name, r in self.t.records.items():
            if r.get("kind") == "employee" and not r.get("contribution_group"):
                raise StepError("LW-310", "Beitragsgruppe ungültig")  # same message, different cause
        self.events.append({"event": "payroll_run", "month": month})

    def _tables_update(self, year: int) -> None:
        self._need_menu("tables")
        self.t.settings["rate_table_year"] = year
        self.events.append({"event": "tables_updated", "year": year})

    def _eau_fetch(self, employee: str) -> None:
        self._need_menu("eau")
        if "eau" not in self.t.modules:
            raise StepError("LW-401", "module eAU is not active")
        if employee not in self.t.records:
            raise StepError("DATA-404", f"no employee '{employee}'")
        self.events.append({"event": "eau_fetched", "employee": employee})

    def _journal_export(self, month: str) -> None:
        self._need_menu("payroll")
        if vt(self.t.version) >= (2027, 1):
            raise StepError("LW-900", "internal error while exporting the payroll journal")  # a real defect, no workaround
        self.events.append({"event": "journal_exported", "month": month})

    def _elster_submit(self, month: str) -> None:
        self._need_menu("elster")
        if not self.t.settings.get("elster_certificate"):
            raise StepError("LW-501", "no ELSTER certificate on file")
        self.events.append({"event": "elster_submitted", "month": month})


def capability(product: str, edition: str, module: str) -> bool:
    return module in SPEC[product]["edition_modules"][edition]
