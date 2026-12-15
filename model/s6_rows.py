"""Which West rows each retaliation case reads, under the default (model.retal_rows v1) and variant retal_v2 (D323, S6 wiring; for
FINAL). For the cases TCB, TAI, TAI-n and TAI-n-narrow: every West input the case's text cuts (after the case keys are attached,
core.v4_text, and a named case's scope, core.named_scope), the depth it cuts at, and the stock and rerouting rows the West block reads
for that input (west.<j>.stock_own under model.west_stock own where the input has one, else west.<j>.stock_months; west.<j>.reroute;
a v4 channel's .v4 twin where it is read in the row's place; under v2, where west.retal_v2 maps it, "<row> at <v2 row>'s values": the
row keeps its own draw, re-ranged to the v2 row's low | central | high), plus the tool gate's and the named buyers' rows where the case reads them.

Usage (repo root): python -m model.s6_rows [--out build/s6/west_case_rows.csv]
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import yaml

from . import phase2
from .core import depth_rows, load_params, named_scope, retal_mapped, v4_cfg, v4_text, v4_twin_set
from .scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
CASES = ("TCB", "TAI", "TAI-n", "TAI-n-narrow")
COLUMNS = ["case", "version", "west_input", "depth", "stock_row", "reroute_row", "other_rows"]


def case_rows(cfg: dict, case: str, version: str = "v1", params=()) -> list[dict]:
    """The rows of the table for one case under one version (v1: the configuration as given; v2: variant retal_v2 on it); `params`:
    the parameter tables' row names (for the inputs with a stock_own row)."""
    c = variant_cfg(cfg, "retal_v2") if version == "v2" else cfg
    _, ret, _ = phase2.specs(dict(c, phase2=c["phase6"]))
    text = ret[case]
    scoped = v4_cfg(c, text)
    cz = named_scope(scoped, depth_rows(scoped, v4_text(scoped, text)))
    spec = scoped["west"].get("sites_p3") if scoped["model"].get("west_inputs", "p2") == "p3" else None
    spec = spec or scoped["west"]["sites"]
    m = scoped["model"]
    inputs = list(spec["site"]) + [j for v in spec["sources"].values() for j in v]
    inputs += [j for k, v in spec.get("source_inputs", {}).items() if m.get(f"west_{k}_inputs") for j in v]
    inputs += [j for v in spec.get("hardware", {}).values() for j in v] if m.get("west_hardware") else []
    mapped = retal_mapped(c) if m.get("retal_rows", "v1") == "v2" else {}
    stock_own = m.get("west_stock", "common") == "own"
    twins = dict(v4_twin_set(scoped))  # the v4 channels' .v4 twins, read in their rows' place

    def read(row):
        return f"{row} at {mapped[row]}'s values" if row in mapped else twins.get(row) or row

    rows = []
    for j in dict.fromkeys(inputs):
        if not cz.get(j):
            continue
        stock = f"west.{j}.stock_months"
        if stock_own and f"west.{j}.stock_own" in params:  # west_stock own: an input built to order reads its own stock row
            stock = f"west.{j}.stock_own"
        reroute = f"west.{j}.reroute"
        other = []
        if "target" in cz:
            row = "named_share" if cz["target"] == "named" else "named_share.narrow"
            other.append(f"west.{j}.{row}" if f"west.{j}.{row}" in params else f"west.{row}")
        rows.append(dict(case=case, version=version, west_input=j, depth=cz[j], stock_row=read(stock), reroute_row=read(reroute), other_rows="; ".join(other)))
    if cz.get("fabtool") and m.get("west_tool_gate", "off") in ("on", True):
        fab = [
            "west.fabtool.china_share",
            "west.fabtool.k",
            "west.fabtool.lag_q",
            "west.fabtool.cap_share",
            "west.fabtool.reroute_q",
            "west.fabtool.soften_full_q",
        ]
        rows.append(
            dict(
                case=case,
                version=version,
                west_input="fabtool (tool gate)",
                depth=cz["fabtool"],
                stock_row=read("west.fabtool.stock_months"),
                reroute_row=read("west.fabtool.reroute"),
                other_rows="; ".join(fab),
            )
        )
    return rows


def table(cfg: dict, params=()) -> list[dict]:
    """The rows of every case under both versions (v1, v2)."""
    return [r for case in CASES for v in ("v1", "v2") for r in case_rows(cfg, case, v, set(params))]


def main(argv: list[str] | None = None) -> int:
    """Write the case-rows table to --out."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default=str(ROOT / "configs/toy.yaml"))
    ap.add_argument("--out", default=str(ROOT / "build/s6/west_case_rows.csv"))
    a = ap.parse_args(argv)
    cfg = yaml.safe_load(open(a.config))
    rows = table(cfg, load_params(ROOT / cfg["params_dir"]).index)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
