"""The `parameters` table: every model parameter with its distribution, support, uncertainty class, grade, owner and version.

Built from evidence/tables/parameter_rows.csv, the evaluated derivations (build/derivations_evaluated.csv), the configs'
sampling rules (read with the model's own functions, so the family and copula group are exactly what the ensemble draws),
the evidence grades and each row's change history. Writes build/parameters.csv (loaded into the database by build_db).

Usage: python -m pipeline.evidence.parameters_table
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd
import yaml

from model.core import apply_overrides, common_groups, family, load_params, ranged
from pipeline.derivations import grades

from .units import PARAM_UNITS

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "evidence" / "tables"
CONFIGS = {"main": "configs/toy.yaml", "smic": "configs/smic.yaml", "ymtc": "configs/ymtc.yaml", "lightsrc": "configs/lightsrc.yaml"}
EVENT_DRAW = re.compile(r"(^|\.)(u|\w+_u)$")  # uniform draws compared with a probability: fold.u, allyfold.NL.solo_u, ...


def sampling(context: str) -> dict:
    """name -> (family, copula group or '') for every ranged parameter under a context's config, as model.core.sample draws."""
    cfg = yaml.safe_load(open(ROOT / CONFIGS[context]))
    table = apply_overrides(load_params(cfg["params_dir"] if isinstance(cfg["params_dir"], list) else [cfg["params_dir"]]), cfg.get("overrides"))
    st = cfg.get("stochastic", {})
    r = ranged(table)
    groups = common_groups(table, st.get("common"))
    out = {}
    for name in r:
        fam = family(table, cfg, name, r)
        g = groups.get(name)
        out[name] = (fam, f"{g[0]} ({'up' if g[1] > 0 else 'down'})" if g else "")
    return out


def grade_of(der: pd.Series, ev: dict[str, str], note: str, label: str = "") -> str:
    """The parameter's grade from its derivation (pipeline.derivations.grades, the authoritative grade; decision 11), then the
    verify gate's label as generate reads it (D-RS-GRD-01: a labelled parameter is D; generate.gated_grade)."""
    from pipeline.derivations.generate import gated_grade

    return gated_grade(grades.grade_of(der.method, der.evidence_ids, ev, note, der.get("args", ""), der.get("function", "")), label)


def uncertainty_class(row: pd.Series, der: pd.Series, numeric: bool) -> str:
    """The parameter's uncertainty class: definitional, scenario, structural, aleatory or epistemic."""
    if der.method == "definitional constant":
        return "definitional"
    if der.method == "scenario definition" or row["name"].startswith("svc.scanner_q1.setup.p_"):
        return "scenario"
    if not numeric:
        return "structural"
    if EVENT_DRAW.search(row["name"]):
        return "aleatory"
    return "epistemic"


def owner_of(history: pd.DataFrame, name: str) -> str:
    """The commit subject, id and date of the parameter's last introduction or value change."""
    h = history[history.param == name]
    if h.empty:
        return "unknown"
    last = h[h.event.isin(["introduced", "values changed"])].iloc[-1]
    return f"{last.subject.split(':')[0][:80]} ({last.commit}, {last.date[:10]})"


def main() -> None:
    """Write the parameters table: every parameter row with its values, grade, gate label, class and owner."""
    rows = pd.read_csv(TABLES / "parameter_rows.csv", dtype=str, keep_default_na=False)
    der = pd.read_csv(ROOT / "build" / "derivations_evaluated.csv", dtype=str, keep_default_na=False).set_index("param_id")
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False, usecols=["evidence_id", "grade"])
    egrade = dict(zip(E.evidence_id, E.grade))
    history = pd.read_csv(TABLES / "parameter_history.csv", dtype=str, keep_default_na=False)
    version = (ROOT / "build" / "param_table_version.txt").read_text().strip()
    samp = {ctx: sampling(ctx) for ctx in CONFIGS}
    from pipeline.derivations.generate import gate_labels, load

    _, der0, ctx0 = load()
    labels = gate_labels(der0, ctx0)  # D-RS-GRD-01: the gate's label, as generate.render_grades reads it
    out = []
    for r in rows.itertuples(index=False):
        row = r._asdict()
        d = der.loc[row["param_id"]]
        lo, c, hi = d.value_low, d.value_central, d.value_high
        try:
            float(c)
            numeric = True
        except ValueError:
            numeric = False
        fam, group = samp[row["context"]].get(row["name"], ("fixed", ""))
        if not numeric:
            fam = "categorical"
        unit_expr, kind = (
            PARAM_UNITS.get(row["unit"], ("dimensionless", "unstated")) if row["context"] == "main" or row["unit"] else ("", "override (unit of the main row)")
        )
        out.append(
            dict(
                param_id=row["param_id"],
                name=row["name"],
                context=row["context"],
                file=row["file"],
                row=int(row["row"]),
                block=row["block"],
                description=row["note"],
                unit_text=row["unit"],
                unit=unit_expr,
                unit_kind=kind,
                distribution=fam,
                distribution_args=json.dumps({"low": lo, "central": c, "high": hi}),
                support=(f"[{lo or c}, {hi or c}]" if numeric else "{" + c + "}"),
                copula_group=group,
                uncertainty_class=uncertainty_class(pd.Series(row), d, numeric),
                grade=grade_of(d, egrade, row["note"], labels.get(row["param_id"], "")),
                owner=owner_of(history, row["name"]) if row["context"] == "main" else f"backtest config ({CONFIGS[row['context']]})",
                placeholder=row["placeholder"],
                ledger_id=row["ledger_id"],
                version=version,
            )
        )
    P = pd.DataFrame(out)
    P.to_csv(ROOT / "build" / "parameters.csv", index=False)
    print(len(P), "parameters;", P.distribution.value_counts().to_dict())
    print("classes:", P.uncertainty_class.value_counts().to_dict())
    print("grades:", P.grade.value_counts().to_dict())


if __name__ == "__main__":
    main()
