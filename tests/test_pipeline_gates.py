"""The pipeline proves before it replies; repairs use the replay; the gates decide as documented."""

import pytest

from pbr.platform.pipeline import Design
from pbr.sim.run import World, run_design, run_one, wilson_upper
from pbr.world.score import correct


@pytest.fixture(scope="module")
def short(world, platform):
    w = World({**world, "weeks": 5}, "dev")
    return w, {n: run_design(w, Design(n, **platform["designs"][n]), platform) for n in ("platform", "tenant_aware_bot", "platform_no_proof")}


def test_proved_replies_are_mostly_right_and_bots_are_not(short):
    _, r = short
    rows = r["platform"]["rows"]
    agent = [x for x in rows if x["path"] == "agent"]
    assert sum(x["correct"] for x in agent) / len(agent) > 0.95
    assert sum(x["wrong_sent"] for x in rows) < sum(x["wrong_sent"] for x in r["platform_no_proof"]["rows"]) / 2


def test_designs_see_the_same_tickets(short):
    _, r = short
    assert [x["ticket"] for x in r["platform"]["rows"]] == [x["ticket"] for x in r["tenant_aware_bot"]["rows"]]


def test_a_stale_article_is_repaired_from_the_replay(W, platform):
    d = Design("platform", **platform["designs"]["platform"])
    t = next(t for wk in range(5) for t in W.tickets(wk) if t.family == "numbering" and t.tenant.version == "12.0")
    res = run_one(W, d, platform, t, platform["incumbent"])
    checks = [x for x in res.trace if x["step"] == "check"]
    assert checks[0]["code"] in ("UI-404", "UI-409") and res.status == "replied" and correct(t, res.answer)


def test_a_real_defect_is_routed_not_fixed(W, platform):
    d = Design("platform", **platform["designs"]["platform"])
    for t in [t for wk in range(4, 8) for t in W.tickets(wk) if t.family == "journal_crash"][:5]:
        res = run_one(W, d, platform, t, platform["incumbent"])
        assert res.status == "handed_off" or (res.answer["kind"] == "route" and res.answer["queue"] == "engineering")


def test_wilson_bound_is_conservative_on_small_samples():
    assert wilson_upper(0, 40) > 0.05 and wilson_upper(0, 400) < wilson_upper(0, 40)
    assert 0.2 < wilson_upper(8, 40) < 0.35
