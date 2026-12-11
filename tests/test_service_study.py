"""The service answers, queues and records resolutions; the study discipline holds."""

import json

from fastapi.testclient import TestClient

from pbr.serve import app as svc
from pbr.study.claims import evaluate
from pbr.study.reproduce import check

c = TestClient(svc.app)


def test_health_and_metrics():
    assert c.get("/healthz").json()["ok"] and c.get("/readyz").json()["design"] == "platform"
    assert c.get("/metrics").status_code == 200


def test_a_demo_ticket_is_answered_with_its_replay_and_cost():
    r = c.post("/v1/tickets", json={"demo": {"week": 3, "index": 0}})
    assert r.status_code == 201
    t = c.get(f"/v1/tickets/{r.json()['id']}").json()
    assert t["status"] in ("replied", "handed_off") and t["cost"]["calls"] >= 2 and any(s["step"] == "draft" for s in t["trace"])


def test_handed_off_tickets_queue_and_resolutions_join_the_eval_set(W):
    idx = next(i for i, t in enumerate(W.tickets(5)) if t.family == "journal_crash")
    ids = []
    for _ in range(1):
        r = c.post("/v1/tickets", json={"demo": {"week": 5, "index": idx}}).json()
        ids.append(r["id"])
    queued = [q for q in c.get("/v1/queue").json() if q["id"] in ids]
    if queued:
        out = c.post(f"/v1/queue/{queued[0]['id']}/resolve", json={"answer": "Escalated to engineering as LW-900.", "actor": "support"})
        assert out.status_code == 200 and out.json()["eval_cases"] >= 1
        assert c.post(f"/v1/queue/{queued[0]['id']}/resolve", json={"answer": "again", "actor": "support"}).status_code == 409
    else:
        t = c.get(f"/v1/tickets/{ids[0]}").json()
        assert t["answer"]["queue"] == "engineering"


def test_bad_requests_are_refused():
    assert c.post("/v1/tickets", json={"backend": "anthropic"}).status_code == 422
    assert c.post("/v1/tickets", json={"demo": {"week": 40}}).status_code == 422
    assert c.get("/v1/tickets/nope").status_code == 404


def test_claims_are_all_or_nothing_and_reproduction_allows_float_noise_only():
    claims = [{"id": "a", "text": "", "checks": [{"path": "x.y", "op": ">=", "value": 1}]}]
    assert evaluate({"x": {"y": 1}}, claims)[0]["holds"] and not evaluate({"x": {"y": 0}}, claims)[0]["holds"]
    a = {"d": {"w": 5, "c": 0.9}, "seconds": 1}
    assert check(a, json.loads(json.dumps(a)) | {"seconds": 3}, [], {"rel": 0.02, "abs": 0.002})["ok"]
    assert not check(a, {"d": {"w": 6, "c": 0.9}}, [], {"rel": 0.02, "abs": 0.002})["ok"]


def test_heldout_refuses_without_a_matching_lock(tmp_path, monkeypatch):
    from pbr import cli

    monkeypatch.setattr(cli, "RES", tmp_path)
    assert cli.main(["heldout"]) == 1
    (tmp_path / "dev.json").write_text("{}")
    (tmp_path / "heldout.lock").write_text(json.dumps({"claims": "0", "dev": "0"}))
    assert cli.main(["heldout"]) == 1
