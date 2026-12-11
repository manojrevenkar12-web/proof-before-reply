"""Was what reached the customer right? Procedures are replayed on the customer's real tenant, records included."""

from __future__ import annotations

from pbr.world.products import Sandbox
from pbr.world.tickets import Ticket

LEGAL = {"xrechnung", "datev", "payroll", "elster"}  # a wrong answer here has fiscal or legal consequences


def correct(t: Ticket, a: dict | None) -> bool:
    if not a:
        return False
    kind = a.get("kind")
    if kind != t.kind:
        return False
    if kind == "procedure":
        res = Sandbox.of(t.tenant).run(a.get("steps") or [])
        return bool(res["ok"]) and t.truth["event"] in res["events"]
    if kind == "route":
        return a.get("queue") == t.truth["queue"]
    if kind == "statement":
        return sorted(a.get("facts") or []) == sorted(t.truth["facts"])
    return a.get("issue") == t.truth["issue"]
