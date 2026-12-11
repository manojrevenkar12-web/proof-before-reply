"""What a client engagement has to provide. Everything else (triage, retrieval, drafting, the proof, repair, gates,
the service) is the shared platform. Two adapters exist; the second one is how long onboarding a client takes."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Adapter:
    product: str
    required_fields: Callable[[dict], list[str]]  # fields a record must have for the product to work
    stand_in: Callable[[str], dict]  # a healthy synthetic record, for proofs without record access
    known_issues: list[dict]  # from the client's release notes
    statement_modules: dict[str, str]  # task type -> module a capability question is about
