"""Two-sided robustness verdicts (D-HC-11), computed from the robustness table alone (ROBUSTNESS.csv: one share of draws per claim,
bottleneck rule and spec), never from a new run of the model.

The plan's verdict (robust / in between / fragile over every spec, bottleneck rule and slice) is unchanged and comes first. Beside it:
- robust_false: the claim holds in at most 1 - robust_share of draws under every spec and bottleneck rule (its negation is robust);
  `reading` is the verdict with "robust false" in place of the fragile verdict where that holds.
- per certification scenario: the same rule over the specs run under that scenario (the cert_* specs as conditions; the default
  scenario's set is every other spec, its slices among them; another scenario's set is its own cert_* spec(s), at the default
  structure and lead slice: the only draws the run has under it). The legacy rule (cert_scenario legacy) is no scenario and is in no
  condition.
- the binding specs: for each fragile claim, every spec under which it holds in under fragile_share of draws (lowest bottleneck rule),
  lowest share first.
- the live set: the verdict without the specs superseded on evidence (validation/robustness/spec_classes.csv,
  pipeline.validation.spec_classes). Information beside the gate, never the gate.
- the robust floor of each size cell (measure, quarter, pair): the largest threshold the claim clears as robust, and the smallest it
  clears as robust false (the delay stays at or under it), in each set; and the spec that binds the threshold just above the floor.

Usage: python -m model.verdicts runs/<run> [--out DIR]   (computes from the run's ROBUSTNESS.csv and config.yaml; writes into DIR,
the run's folder by default)
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
CLASSES = ROOT / "validation" / "robustness" / "spec_classes.csv"
VERDICTS, FLOORS = "ROBUSTNESS_VERDICTS.csv", "ROBUSTNESS_FLOORS.csv"
SIZE = re.compile(r"^relative delay \((?P<measure>\w+)\) > (?P<months>[\d.]+) months at (?P<q>\d+)q, (?P<allied>[^,]+), (?P<retaliation>\S+)$")
TOL = 1e-9  # robust false is "at most 1 - robust_share": a share at the bound (0.1 = 100 of 1,000) counts, despite 1 - 0.9 < 0.1 in floats


def rule(lo, hi, robust_share: float, fragile_share: float):
    """The plan's verdict from the smallest and largest share over the specs (model.phase2.robustness reads it from here)."""
    return np.where(lo >= robust_share, "robust", np.where((lo < fragile_share) | ((lo < 0.5) & (hi > 0.5)), "fragile", "in between"))


def robust_false(hi, robust_share: float):
    """Whether a claim's largest share is at most 1 - robust_share (its negation is robust)."""
    return np.asarray(hi) <= 1 - robust_share + TOL


def _reading(verdict, rfalse):
    return np.where(rfalse, "robust false", verdict)


def scenario_of(cfg: dict, specs) -> dict[str, str | None]:
    """The certification scenario each spec runs under: a cert_* variant's own (NL's), else the default model's; the legacy rule
    (cert_scenario legacy) none."""

    def scen(c):
        return c.get("NL") if isinstance(c, dict) else (None if c == "legacy" else c)

    default = scen(cfg["model"].get("cert_scenario", "C-B-fast"))
    out = {}
    for s in specs:
        v = (cfg.get("variants") or {}).get(s) or {}
        out[s] = scen(v["cert_scenario"]) if isinstance(v, dict) and "cert_scenario" in v else default
    return out


def load_classes(path: Path = CLASSES) -> pd.DataFrame:
    """The spec classes table (spec, class), read as text."""
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def _wide(shares: pd.DataFrame) -> pd.DataFrame:
    s = shares[shares.condition == "all draws"] if "condition" in shares.columns else shares
    return s.pivot_table(index="claim", columns=["bottleneck_mode", "spec"], values="share", aggfunc="first", sort=False)


def _set(w: pd.DataFrame, specs, rs: float, fs: float) -> pd.DataFrame:
    cols = [c for c in w.columns if c[1] in set(specs)]
    lo, hi = w[cols].min(axis=1), w[cols].max(axis=1)
    v = rule(lo.to_numpy(), hi.to_numpy(), rs, fs)
    rf = robust_false(hi.to_numpy(), rs)
    return pd.DataFrame(dict(verdict=v, robust_false=rf, reading=_reading(v, rf), min_share=lo.to_numpy(), max_share=hi.to_numpy()), index=w.index)


def sets(specs, scenarios: dict, classes: pd.DataFrame | None) -> dict[str, list[str]]:
    """The spec sets the verdicts are read over: full, each certification scenario (default first), live."""
    out = {"full": list(specs)}
    default = scenarios.get("default")
    if default:
        for sc in [default] + sorted({v for v in scenarios.values() if v and v != default}):
            out[sc] = [s for s in specs if scenarios.get(s) == sc]
    if classes is not None:
        gone = set(classes.loc[classes["class"] == "superseded on evidence", "spec"])
        out["live"] = [s for s in specs if s not in gone]
    return out


def verdicts(
    shares: pd.DataFrame, robust_share: float, fragile_share: float, scenarios: dict | None = None, classes: pd.DataFrame | None = None
) -> pd.DataFrame:
    """One row per claim: the full-set verdict first, then robust_false and the reading, the binding specs, each scenario's reading
    and smallest share, and the live set's."""
    w = _wide(shares)
    specs = list(dict.fromkeys(c[1] for c in w.columns))
    scenarios = scenarios or {s: None for s in specs}
    if classes is not None:
        missing = sorted(set(specs) - set(classes.spec))
        if missing:
            raise ValueError(f"specs not classified in {CLASSES.name}: {missing}")
    groups = sets(specs, scenarios, classes)
    full = _set(w, specs, robust_share, fragile_share)
    out = full.copy()
    by_spec = w.T.groupby(level="spec", sort=False).min().T  # each spec's lowest bottleneck rule
    below = by_spec.lt(fragile_share)
    binding, n_binding = [], []
    for claim, row in by_spec.iterrows():
        if full.at[claim, "verdict"] != "fragile":
            binding.append("")
            n_binding.append(0)
            continue
        b = row[below.loc[claim]].sort_values(kind="stable")
        binding.append("; ".join(f"{s} ({v:.2f})" for s, v in b.items()))
        n_binding.append(len(b))
    out["binding_specs"] = binding
    out["n_binding"] = n_binding
    out["fragile_at_default"] = below["default"].to_numpy() if "default" in below.columns else False
    for name, members in groups.items():
        if name == "full" or not members:
            continue
        g = _set(w, members, robust_share, fragile_share)
        out[f"verdict_{name}"] = g.verdict
        out[f"robust_false_{name}"] = g.robust_false
        out[f"reading_{name}"] = g.reading
        out[f"min_share_{name}"] = g.min_share
    return out.reset_index()


def floors(table: pd.DataFrame, shares: pd.DataFrame, headline_pairs=(), measure: str = "installed", robust_share: float | None = None) -> pd.DataFrame:
    """The robust floor and robust-false ceiling of each size cell, in each set read by verdicts(), with the specs binding the
    threshold above the floor (full set: up to three specs, lowest share first, each with its smallest share over the bottleneck
    rules; only specs whose share is under robust_share, the ones that keep that threshold from being robust (FIX-069); every
    spec's three lowest where robust_share is None)."""
    size = table.claim.str.extract(SIZE)
    t = pd.concat([table, size], axis=1).dropna(subset=["months"]).astype({"months": float, "q": int})
    names = ["full"] + [c[len("reading_") :] for c in table.columns if c.startswith("reading_")]
    w = _wide(shares)
    by_spec = w.T.groupby(level="spec", sort=False).min().T
    heads = {tuple(p) for p in headline_pairs}
    rows = []
    for (ms, a, r, k), g in t.groupby(["measure", "allied", "retaliation", "q"], sort=False):
        g = g.sort_values("months")
        row = dict(measure=ms, allied=a, retaliation=r, q_since_cut=k, headline=(a, r) in heads and ms == measure)
        for n in names:
            rd = g["reading" if n == "full" else f"reading_{n}"]
            rob, rf = g.months[rd == "robust"], g.months[rd == "robust false"]
            row[f"floor_{n}"] = rob.max() if len(rob) else np.nan
            row[f"ceiling_{n}"] = rf.min() if len(rf) else np.nan
        above = g[g.months > (row["floor_full"] if row["floor_full"] == row["floor_full"] else -np.inf)]
        if len(above):
            x = above.iloc[0]
            s = by_spec.loc[x.claim].sort_values(kind="stable")
            if robust_share is not None:
                s = s[s < robust_share]
            row.update(next_threshold=x.months, binding_above="; ".join(f"{sp} ({v:.2f})" for sp, v in s.head(3).items()))
        else:
            row.update(next_threshold=np.nan, binding_above="")
        rows.append(row)
    return pd.DataFrame(rows)


def compute(shares: pd.DataFrame, cfg: dict, classes: pd.DataFrame | None = None, block: str = "phase6") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Both tables from a robustness table and the run's config (the block's report.headline pairs mark the headline cells)."""
    rc = cfg["robustness"]
    specs = list(dict.fromkeys(shares.spec))
    classes = load_classes() if classes is None else classes
    v = verdicts(shares, rc["robust_share"], rc["fragile_share"], scenario_of(cfg, specs), classes)
    heads = (cfg.get(block) or {}).get("report", {}).get("headline", [])
    return v, floors(v, shares, heads, rc.get("measure", "installed"), rc["robust_share"])


def from_run(run_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The run's own tables where its pipeline wrote them, else computed from its ROBUSTNESS.csv and config.yaml."""
    run_dir = Path(run_dir)
    if (run_dir / VERDICTS).exists() and (run_dir / FLOORS).exists():
        v, f = pd.read_csv(run_dir / VERDICTS), pd.read_csv(run_dir / FLOORS)
        return v, rebind(v, f, run_dir)
    cfg = yaml.safe_load((run_dir / "config.yaml").read_text())
    return compute(pd.read_csv(run_dir / "ROBUSTNESS.csv"), cfg)


def rebind(v: pd.DataFrame, f: pd.DataFrame, run_dir: Path) -> pd.DataFrame:
    """A stored floors table from a run before FIX-069 may list the three lowest specs above the floor even where they clear the robust
    line; its binding_above is re-derived from the run's ROBUSTNESS.csv with the filter, on the exact shares (a printed 0.90 can be
    under 0.9). Every other column is the stored one. Unchanged where the run lacks ROBUSTNESS.csv or config.yaml."""
    if not (run_dir / "ROBUSTNESS.csv").exists() or not (run_dir / "config.yaml").exists():
        return f
    cfg = yaml.safe_load((run_dir / "config.yaml").read_text())
    rc = cfg["robustness"]
    shares = pd.read_csv(run_dir / "ROBUSTNESS.csv", usecols=["claim", "condition", "bottleneck_mode", "spec", "share"])
    new = floors(v, shares, measure=rc.get("measure", "installed"), robust_share=rc["robust_share"])
    key = ["measure", "allied", "retaliation", "q_since_cut"]
    if len(new) != len(f) or not (new[key].astype(str).to_numpy() == f[key].astype(str).to_numpy()).all():
        raise ValueError(f"{run_dir}: the stored floors table does not match its verdicts")
    return f.assign(binding_above=new.binding_above.fillna("").to_numpy())


def write(shares: pd.DataFrame, cfg: dict, out: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute both tables and write them into `out`."""
    v, f = compute(shares, cfg)
    v.to_csv(Path(out) / VERDICTS, index=False)
    f.to_csv(Path(out) / FLOORS, index=False)
    return v, f


def main(argv: list[str] | None = None) -> None:
    """Compute and write a run's verdict and floor tables (command line)."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run", type=Path)
    ap.add_argument("--out", type=Path, help="directory to write into (the run's folder by default)")
    a = ap.parse_args(argv)
    cfg = yaml.safe_load((a.run / "config.yaml").read_text())
    v, _ = write(pd.read_csv(a.run / "ROBUSTNESS.csv"), cfg, a.out or a.run)
    print(v.reading.value_counts().to_string())


if __name__ == "__main__":
    main()
