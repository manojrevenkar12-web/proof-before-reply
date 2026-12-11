"""
Model access. The pipeline talks to `complete(system, context, user, mode)` and gets JSON back.

* `Anthropic` calls the Messages API with the context as a cached block (prompt caching: the system prompt and the
  help-centre articles are reused across a ticket's calls and across tickets of the same topic).
* The study's simulated models implement the same interface.

Every call records its prompt version, model, tokens and cached tokens; cost is computed from config prices.
"""

from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass
from typing import Protocol

PROMPT_VERSION = "support-v4"

SYSTEM = (
    "You answer support tickets for a B2B software product on behalf of its support team. Use only the context: the "
    "tenant's configuration, record findings, help-centre articles (check which versions they apply to), known issues "
    "and the menu map. Reply with one JSON object. Modes: triage -> {family, kind, params}; draft -> {kind, steps|queue|"
    "facts|issue, expect, reply}; repair -> the corrected draft. kind is procedure, route, statement or known_issue. "
    "Steps are {op: open|set|run, ...} exactly as the product names them. Never invent a menu, field or action. If the "
    "product has a defect, route to engineering; if the edition lacks the feature, route to sales; billing goes to account."
)


@dataclass
class Completion:
    text: str
    tokens_in: int
    tokens_cached: int
    tokens_out: int
    model: str


class Model(Protocol):
    name: str

    def complete(self, system: str, context: dict, user: str, mode: str) -> Completion: ...


def tokens(text: str) -> int:
    return max(1, len(text) // 4)


class Anthropic:
    """Claude via the Messages API. The context block carries cache_control so repeated calls read it from cache."""

    def __init__(self, name: str, api_key: str | None = None, timeout: float = 60):
        self.name, self.timeout = name, timeout
        self.key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")

    def complete(self, system: str, context: dict, user: str, mode: str) -> Completion:
        body = {
            "model": self.name, "max_tokens": 1200, "temperature": 0,
            "system": [{"type": "text", "text": system},
                       {"type": "text", "text": "<context>" + json.dumps(context, ensure_ascii=False) + "</context>", "cache_control": {"type": "ephemeral"}}],
            "messages": [{"role": "user", "content": f"mode: {mode}\n{user}"}],
        }
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=json.dumps(body).encode(),
                                     headers={"content-type": "application/json", "x-api-key": self.key, "anthropic-version": "2023-06-01"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:  # noqa: S310
            out = json.loads(r.read())
        u = out.get("usage", {})
        text = "".join(b.get("text", "") for b in out.get("content", []) if b.get("type") == "text")
        return Completion(text, u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0), u.get("cache_read_input_tokens", 0), u.get("output_tokens", 0), self.name)


def parse(text: str) -> dict | None:
    t = text.strip()
    if t.startswith("```"):
        t = t.strip("`").split("\n", 1)[-1]
    try:
        d = json.loads(t)
    except json.JSONDecodeError:
        return None
    return d if isinstance(d, dict) else None
