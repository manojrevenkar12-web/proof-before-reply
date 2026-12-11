"""Client 1: Kontora accounting."""

from pbr.clients.base import Adapter

ADAPTER = Adapter(
    product="kontora",
    required_fields=lambda r: ["leitweg_id"] if r.get("public_sector") and not r.get("leitweg_id") else [],
    stand_in=lambda name: {"kind": "customer", "public_sector": True, "leitweg_id": "991-00000-00"},
    known_issues=[{"id": "KI-1203", "versions": ["12.0"], "title": "XRechnung e-mail without PDF attachment",
                   "workaround": "Send via the authority's portal or attach the PDF manually; fix planned in 12.1."}],
    statement_modules={"bank_sync": "bank_sync"},
)
