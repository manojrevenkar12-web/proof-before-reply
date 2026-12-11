"""Write the dashboard's data file from results/. The dashboard never computes a number itself."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from pbr.report.readme import LABEL, LEAD, NOTE, ORDER


def export(root: Path) -> None:
    res = root / "results"
    split = "heldout" if (res / "heldout.json").exists() else "dev"
    r = json.loads((res / f"{split}.json").read_text())
    cl = json.loads((res / f"claims-{split}.json").read_text()) if (res / f"claims-{split}.json").exists() else {"claims": [], "held": 0, "total": 0}
    world = yaml.safe_load((root / "configs/world.yml").read_text())
    W = r["weeks_by_design"]
    data = {
        "split": split, "weeks": r["weeks"], "lead": LEAD,
        "clients": {p: {"from": c["live_from_week"], "perWeek": c["tickets_per_week"]} for p, c in world["products"].items()},
        "designs": [{"id": k, "label": LABEL[k], "note": NOTE.get(k, "The platform with this one part changed."), **r["designs"][k]} for k in ORDER],
        "weekly": [{"week": int(wk), **{k: W[k][wk] for k in (LEAD, "people_only", "tenant_aware_bot", "platform_with_shadow")}} for wk in sorted(W[LEAD], key=int)],
        "families": [{"family": f, **v} for f, v in r["families"][LEAD].items()],
        "gate": r["gate"].get(LEAD, []),
        "examples": r["examples"],
        "claims": cl["claims"], "held": cl["held"], "total": cl["total"],
        "derived": r["derived"],
    }
    out = root / "dashboard/public/data/results.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1, default=str) + "\n")
