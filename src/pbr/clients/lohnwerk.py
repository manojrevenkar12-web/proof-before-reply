"""Client 2: Lohnwerk payroll. Onboarded on the same platform in week 4."""

from pbr.clients.base import Adapter

ADAPTER = Adapter(
    product="lohnwerk",
    required_fields=lambda r: ["contribution_group"] if r.get("kind") == "employee" and not r.get("contribution_group") else [],
    stand_in=lambda name: {"kind": "employee", "contribution_group": "1111"},
    known_issues=[],  # LW-900 in 2027.1 is not published: engineering does not know it yet
    statement_modules={"bav": "bav"},
)
