"""The products behave like products; the help centre behaves like a help centre."""

from pbr.platform import tools
from pbr.platform.retrieval import Index
from pbr.world.procedures import block, knowledge_base
from pbr.world.products import Sandbox, Tenant


def kontora(version="12.0", edition="Pro", modules=("e_invoice", "datev_export"), fmt="XRechnung", leitweg="991-1-1"):
    return Tenant("KO-T", "kontora", "Test GmbH", version, edition, set(modules), {"e_invoice_format": fmt, "datev_consultant_no": "1", "invoice_prefix": "RE-"},
                  {"Stadt Leipzig": {"kind": "customer", "public_sector": True, "leitweg_id": leitweg}})


def send(t):
    return block("kontora", t.version, "send_xrechnung", {"customer": "Stadt Leipzig", "leitweg_id": "x"})


def test_preconditions_raise_the_products_own_error_codes():
    assert Sandbox.of(kontora()).run(send(kontora()))["ok"]
    assert Sandbox.of(kontora(modules=())).run(send(kontora()))["code"] == "KF-E1101"
    assert Sandbox.of(kontora(fmt="PDF")).run(send(kontora()))["code"] == "KF-E1110"
    assert Sandbox.of(kontora(leitweg="")).run(send(kontora()))["code"] == "KF-E1207"
    t = kontora(edition="Basic")
    assert Sandbox.of(t).run(send(t))["code"] == "KF-E1102"


def test_a_menu_that_moved_in_12_fails_an_old_article():
    old = block("kontora", "11.4", "set_prefix", {"prefix": "AR-"})
    r = Sandbox.of(kontora("12.0")).run(old)
    assert not r["ok"] and r["code"] == "UI-404" and r["failed_step"] == 0
    assert Sandbox.of(kontora("11.4")).run(old)["ok"]


def test_the_same_error_has_different_causes_only_the_tenant_tells_apart():
    t = Tenant("LW-T", "lohnwerk", "X", "2026.2", "Plus", {"elster", "eau"}, {"rate_table_year": 2026, "elster_certificate": "c"},
               {"Jana Wolf": {"kind": "employee", "contribution_group": "1111"}})
    run = block("lohnwerk", t.version, "run_payroll", {"month": "Januar"})
    assert Sandbox.of(t).run(run)["code"] == "LW-310"
    fixed = block("lohnwerk", t.version, "update_tables", {}) + run
    assert Sandbox.of(t).run(fixed)["ok"]
    t.settings["rate_table_year"] = 2027
    t.records["Jana Wolf"]["contribution_group"] = ""
    assert Sandbox.of(t).run(fixed)["code"] == "LW-310"


def test_the_sandbox_never_touches_the_tenant():
    t = kontora(modules=())
    Sandbox.of(t).run(block("kontora", t.version, "enable_module", {"module": "e_invoice"}))
    assert "e_invoice" not in t.modules


def test_a_proof_without_records_passes_what_the_real_tenant_rejects():
    t = kontora(leitweg="")
    steps = send(t)
    expect = {"event": "invoice_sent", "customer": "Stadt Leipzig", "format": "XRechnung"}
    assert tools.prove(t, steps, expect, mirror=False)["ok"]
    assert tools.prove(t, steps, expect, mirror=True)["code"] == "KF-E1207"


def test_tool_output_reduces_secrets_to_set_or_not():
    cfg = tools.tenant_config(kontora())
    assert cfg["settings"]["datev_consultant_no"] is True and "records" not in cfg


def test_version_filter_drops_stale_articles_and_marks_the_fallback(world):
    ix = Index(knowledge_base(world["kb_late"]))
    q = "Wie ändere ich das Präfix unserer Rechnungsnummern?"
    early = ix.search(q, "kontora", 2, "12.0", "de")
    assert early[0]["block"] == "set_prefix" and early[0]["stale"]
    late = ix.search(q, "kontora", 8, "12.0", "de")
    assert late[0]["block"] == "set_prefix" and not late[0]["stale"] and "12.0" in late[0]["versions"]


def test_every_truth_replays_on_its_own_tenant(W):
    for wk in range(3):
        for t in W.tickets(wk):
            if t.kind == "procedure":
                r = Sandbox.of(t.tenant).run(t.truth["steps"])
                assert r["ok"] and t.truth["event"] in r["events"], t.id
