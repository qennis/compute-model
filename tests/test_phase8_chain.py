"""Phase 8's paired chain of effects (model.p7out with configs/toy.yaml phase8; docs/prompts/TOY_MODEL_PHASE8.md 4.2): every parameter row
that differs from phase 7's canonical run (p6-2c20f5afd7eb) belongs to a step, and the first step (phase 7's model on that run's
parameters) reproduces its lead slice draw for draw."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import p7out, phase2
from model.core import load_params, make_grid
from model.p6out import LEAD, slice_cfg
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    return cfg, load_params(ROOT / cfg["params_dir"]), make_grid(cfg["horizon"])


def test_every_changed_row_belongs_to_a_step(setup):
    cfg, table, _ = setup
    steps, unattributed = p7out.step_tables(table, cfg, "phase8")
    # rows phase 8b adds or moves belong to its changes (configs/phase8b_changes.yaml), not to the phase-8 chain
    later = yaml.safe_load((ROOT / "configs" / "phase8b_changes.yaml").read_text()) if (ROOT / "configs" / "phase8b_changes.yaml").exists() else {}
    later_rows = {r for rs in ((later or {}).get("changes") or {}).values() for r in (rs or [])}
    assert [r for r in unattributed if r not in later_rows] == [], unattributed
    assert [st["step"] for st, _ in steps][:4] == ["phase 7", "Q100", "census rule", "range rule"]


def test_every_new_rule_is_at_its_old_setting_in_the_first_step(setup):
    cfg, _, _ = setup
    first = cfg["variants"][cfg["phase8"]["chain"][0]["variant"]]
    for name in ("sta_old", "stb_old", "svc_old", "fix046_old"):
        assert all(first[k] == v for k, v in cfg["variants"][name].items()), name


@pytest.mark.slow
def test_the_first_step_reproduces_phase_7s_canonical_run(setup):
    cfg, table, grid = setup
    path = ROOT / cfg["phase8"]["reference_run"] / "outputs" / "draws.parquet"
    if not path.exists():
        pytest.skip("the reference run's per-draw outputs are not here (gitignored; pipeline.runs.outputs)")
    steps, _ = p7out.step_tables(table, cfg, "phase8")
    st, t = steps[0]
    pairs = [["M", "TC"], ["M-full", "TC"], ["M-fold", "TCf"]]
    base = slice_cfg(dict(cfg, phase2=dict(cfg[cfg["phase8"]["block"]], report={"chain": pairs}), stochastic=dict(cfg["stochastic"], draws=12)), *LEAD)
    _, _, stack, _ = phase2.ensemble(t, variant_cfg(base, st["variant"]), grid)
    o = pd.read_parquet(path)
    o = o[(o.slice == "p-central_op-defect") & (o.series == "relative_installed") & (o.draw < 12)]
    for a, r in pairs:
        w = o[(o.allied == a) & (o.retaliation == r)].pivot(index="draw", columns="q_since_cut", values="value").sort_index()
        assert np.allclose(stack[a, r]["relative_installed"][:, w.columns.to_numpy()], w.to_numpy(), rtol=0, atol=1e-9), (a, r)
