"""First-pass gap list: every place a number enters the model, and whether it is traceable.

A parameter row is traceable when its value can be followed to an extracted claim: a pair-ledger id, a research claim id,
or a sourcing/research table row for the same parameter. Rows that only name a source (a sourcing file, a report) are
"cited, not located"; rows with no reference, or that call themselves placeholders, assumptions or unsourced, are gaps.

Writes docs/audit/gap_list_v0.csv (parameters) and docs/audit/config_numbers.csv (numbers set in configs).
The final, EVPPI-ranked gap list is written later from the evidence database (pipeline.evidence) and docs/history/REORG_STATUS.md.
It reads the canonical run's range audit (runs/<id>/RANGE_AUDIT.csv, pipeline.runs.roles).
"""

from __future__ import annotations

import glob
import re
from pathlib import Path

import pandas as pd
import yaml

from pipeline.runs.roles import current

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "audit"

LEDGER = re.compile(r"\bP[1-4][AS]-\d{3}\b")
CLAIM = re.compile(r"\b(?:W\d-\d{3}|Q\d-(?:[A-Z]{1,2}\d?|\d)-\d{3}|Q\d-R\d-\d{3})\b")
BFILE = re.compile(r"\bB(?:\d{1,2})(?:[a-c])?\b")
QREF = re.compile(r"\b(?:research/)?Q[1-7]\b")
URL = re.compile(r"https?://\S+")
NAMED = re.compile(
    r"\b(CTS|Epoch|SemiAnalysis|USGS|TrendForce|ASML|SMIC|CSIS|BIS|Reuters|IEA|Census|Comtrade|GACC|e-Stat|Comext|10-K|20-F|annual report|filing|prospectus)\b"
)
SELF_GAP = re.compile(
    r"placeholder|unsourced|no source|my assumption|my bracket|my judgement|my reading|my simplification|assumption, grade D|no evidence|not sourced", re.I
)
GRADE_IN_NOTE = re.compile(r"\b[Gg]rade ([A-D])\b")


def param_rows() -> pd.DataFrame:
    """Every row of every params*/ CSV, with the file it came from."""
    frames = []
    for f in sorted(glob.glob(str(ROOT / "params*" / "*.csv"))):
        d = pd.read_csv(f, dtype=str, keep_default_na=False)
        d["file"] = str(Path(f).relative_to(ROOT))
        frames.append(d)
    return pd.concat(frames, ignore_index=True)


def sourcing_index() -> dict[str, list[str]]:
    """parameter name -> sourcing/research table rows that name it ('file:row')."""
    idx: dict[str, list[str]] = {}
    for f in sorted(glob.glob(str(ROOT / "sourcing" / "*.csv"))):
        d = pd.read_csv(f, dtype=str, keep_default_na=False)
        if "parameter" not in d.columns:
            continue
        for i, v in enumerate(d.parameter):
            for name in re.split(r"[;,\s]+", v.strip()):
                if name:
                    idx.setdefault(name, []).append(f"{Path(f).relative_to(ROOT)}:{i + 2}")
    return idx


def main() -> None:
    """Write the first-pass gap list and the config numbers (docs/audit/)."""
    OUT.mkdir(parents=True, exist_ok=True)
    P = param_rows()
    ledger_ids = set()
    for f in glob.glob(str(ROOT / "pair*" / "ledger_*.csv")):
        ledger_ids |= set(pd.read_csv(f, dtype=str, keep_default_na=False).id)
    claim_ids = set()
    for f in glob.glob(str(ROOT / "research" / "**" / "claims.csv"), recursive=True):
        claim_ids |= set(pd.read_csv(f, dtype=str, keep_default_na=False).claim_id)
    sidx = sourcing_index()
    audit = pd.read_csv(ROOT / "runs" / current("canonical") / "RANGE_AUDIT.csv", dtype=str, keep_default_na=False).set_index("param")
    mo_path = ROOT / "runs" / "20261015-162419" / "p6_morris.csv"
    rank = {}
    if mo_path.exists():
        mo = pd.read_csv(mo_path)
        rank = mo.groupby("param").mu_star.max().rank(ascending=False, method="min").astype(int).to_dict()
    rows = []
    for r in P.itertuples(index=False):
        text = f"{r.ledger_id} {r.note}"
        led = sorted(set(LEDGER.findall(text)))
        led_ok = [i for i in led if i in ledger_ids]
        trade = [x.strip() for x in r.ledger_id.split(";") if x.strip().startswith("trade:")]
        claims = sorted(set(CLAIM.findall(text)))
        claims_ok = [c for c in claims if c in claim_ids]
        bfiles = sorted(set(BFILE.findall(r.note)) - {"B1"} | ({"B1"} if re.search(r"\bB1\b(?!\d)", r.note) else set()))
        qrefs = sorted(set(q.replace("research/", "") for q in QREF.findall(r.note)))
        table_rows = sidx.get(r.param, [])
        named = sorted(set(NAMED.findall(r.note)))
        urls = URL.findall(r.note)
        self_gap = bool(SELF_GAP.search(r.note))
        grades = GRADE_IN_NOTE.findall(r.note)
        try:
            float(r.value_central)
            numeric = True
        except ValueError:
            numeric = False
        varied = audit.loc[r.param, "varied"] == "True" if r.param in audit.index else False
        if led_ok or claims_ok or trade:
            status = "traceable: claim or ledger id"
        elif table_rows:
            status = "traceable: sourcing table row for this parameter"
        elif bfiles or qrefs or urls:
            status = "cited, not located (sourcing file or research question named, no row-level link)"
        elif named:
            status = "cited, not located (source named only)"
        else:
            status = "gap: no source reference"
        if self_gap and not status.startswith("traceable"):
            status = (
                "gap: self-declared placeholder or assumption"
                if not (bfiles or qrefs or urls or named)
                else status + "; self-declared placeholder or assumption"
            )
        rows.append(
            dict(
                param=r.param,
                file=r.file,
                block=r.block,
                numeric=numeric,
                varied=varied,
                low=r.value_low,
                central=r.value_central,
                high=r.value_high,
                unit=r.unit,
                placeholder=r.placeholder,
                audit_grade=audit.loc[r.param, "evidence_grade"] if r.param in audit.index else "",
                grades_in_note="/".join(grades),
                ledger_ids="; ".join(led_ok),
                missing_ledger_ids="; ".join(sorted(set(led) - set(led_ok))),
                trade_refs="; ".join(trade),
                claim_ids="; ".join(claims_ok),
                sourcing_table_rows="; ".join(table_rows[:5]),
                sourcing_files_cited="; ".join(bfiles),
                research_cited="; ".join(qrefs),
                named_sources="; ".join(named),
                urls=len(urls),
                self_declared_gap=self_gap,
                traceability=status,
                morris_rank_p6=rank.get(r.param, ""),
            )
        )
    g = pd.DataFrame(rows)
    g.to_csv(OUT / "gap_list_v0.csv", index=False)
    print(g.groupby(["traceability"]).size().sort_values(ascending=False).to_string())
    print("varied only:")
    print(g[g.varied].groupby("traceability").size().sort_values(ascending=False).to_string())
    config_numbers()


def _walk(node, path, out):
    if isinstance(node, dict):
        for k, v in node.items():
            _walk(v, path + [str(k)], out)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            _walk(v, path + [str(i)], out)
    elif isinstance(node, (int, float)) and not isinstance(node, bool):
        out.append((".".join(path), node))


def config_numbers() -> None:
    """Every number written in a config, classified (scenario definition, override of a parameter, numerical setting, threshold)."""
    rows = []
    for f in sorted(glob.glob(str(ROOT / "configs" / "*.yaml"))):
        cfg = yaml.safe_load(open(f))
        found: list = []
        _walk(cfg, [], found)
        for key, v in found:
            top = key.split(".")[0]
            if top == "overrides":
                kind = "parameter override set in the config (backtest replay)"
            elif top in ("scenarios", "phase2", "phase4", "phase5", "phase6") and any(s in key for s in (".allied.", ".retaliation.")):
                kind = "scenario definition (lever setting from the bill text or a stress case)"
            elif top in ("morris", "sobol", "stochastic", "stress", "regime_maps") or key.endswith(("draws", "seed", "workers")):
                kind = "numerical setting (sampling, sensitivity, seeds)"
            elif top == "robustness" or key.split(".")[-1] in ("robust_share", "fragile_share", "material_delta", "retaliation_tolerance"):
                kind = "analysis threshold (belongs to the analysis plan)"
            elif top in ("phase2", "phase4", "phase5", "phase6", "outputs") and any(
                s in key for s in ("months", "claim_quarters", "sobol_quarters", "metric_quarters", "attribution_draws")
            ):
                kind = "reporting grid (belongs to the analysis plan)"
            elif top == "model":
                kind = "model setting (numerical or structural constant)"
            elif top == "horizon":
                kind = "horizon"
            else:
                kind = "other"
            rows.append(dict(config=str(Path(f).relative_to(ROOT)), key=key, value=v, kind=kind))
    d = pd.DataFrame(rows)
    d.to_csv(OUT / "config_numbers.csv", index=False)
    print(d.groupby(["config", "kind"]).size().to_string())


if __name__ == "__main__":
    main()
