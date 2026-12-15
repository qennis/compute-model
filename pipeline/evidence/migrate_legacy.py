"""One-off migration of every existing claim into the evidence store.

Inputs (the legacy research record, read-only):
- pair*/ledger_combined.csv, pair*/ledger_advocate.csv, pair*/ledger_skeptic.csv  (adversarial pairs)
- sourcing/*.csv                                                                  (sourcing collections B1-B21)
- research/**/claims.csv                                                          (research questions Q1-Q7)
- TEXT_DIFF.csv, now docs/history/ (read through archive/PATH_MAPPING.csv)        (bill texts side by side)
- research tables that current parameters are computed from (Q1 drift_estimates, Q2 cliff and operating-point sweep)
- trade_data/out/A3_litho_from_NL.csv                                              (trade-derived litho imports)
- trade_data/out/ledger_updates.csv                                                (trade-data ledger rows TD-001..; hand-written, pair schema)

Outputs (the canonical evidence store; the DuckDB database is built from these by pipeline.evidence.build_db):
- evidence/tables/evidence.csv   one row per extracted claim, with the full legacy row verbatim in `legacy_fields` (JSON)
- evidence/tables/sources.csv    one row per cited source (URL, local file or title-only), with CSL JSON
- evidence/tables/legacy_row_map.csv   every legacy row -> the evidence ids it became (proves nothing was dropped)
- evidence/tables/migration_report.json

Wide legacy rows that hold several quantities (fab tables, inflow by quarter, episode tables) become one evidence row per
quantity, all sharing the legacy row. Usage: python -m pipeline.evidence.migrate_legacy
"""

from __future__ import annotations

import csv
import glob
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd

from pipeline.audit.path_mapping import current_path

from .normalize import (
    classify_provenance,
    csl_type,
    domain,
    extract_urls,
    normalize_grade,
    normalize_status,
    normalize_url,
    parse_value,
    source_id_for_title,
    source_id_for_url,
    to_float,
)
from .units import evidence_unit

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evidence" / "tables"
MIGRATION_DATE = "2026-10-16"

EVIDENCE_COLUMNS = [
    "evidence_id",
    "origin",
    "collection",
    "legacy_file",
    "legacy_row",
    "legacy_id",
    "source_id",
    "source_ids_extra",
    "source_title",
    "url",
    "locator",
    "quote",
    "quote_en",
    "item",
    "quantity",
    "value_text",
    "value",
    "low",
    "high",
    "unit_text",
    "unit",
    "unit_valid",
    "uncertainty_type",
    "as_of",
    "grade",
    "grade_text",
    "source_type",
    "provenance",
    "extractor",
    "verifier",
    "verification_status",
    "verifier_notes",
    "derivation",
    "depends_on",
    "notes",
    "legacy_fields",
]
SOURCE_COLUMNS = [
    "source_id",
    "kind",
    "url",
    "url_as_cited",
    "domain",
    "local_path",
    "title",
    "source_type",
    "provenance_type",
    "csl_json",
    "first_cited_by",
    "cited_by_count",
]

LEDGER_ID = re.compile(r"\bP[1-4][AS]-\d{3}\b")
CLAIM_ID = re.compile(r"\b(?:W\d-\d{3}|Q\d-(?:[A-Z]{1,2}\d?|\d)-\d{3}|Q\d-R\d-\d{3})\b")
LOCAL_REF = re.compile(r"\b((?:sourcing|trade_data/out|research|pair\d_[a-z_]+)/[A-Za-z0-9_./\-]+\.(?:pdf|csv|md|txt|xlsx|json))")


def _rel(p: str | Path) -> str:
    return str(Path(p).resolve().relative_to(ROOT))


def _read(path: str | Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def _row_json(row: dict) -> str:
    return json.dumps(row, ensure_ascii=False, sort_keys=False)


class Sources:
    """Collects sources as evidence rows cite them; ids are content-derived so they are stable across re-runs."""

    def __init__(self) -> None:
        self.rows: dict[str, dict] = {}
        self.titles: dict[str, Counter] = {}
        self.types: dict[str, Counter] = {}

    def _add(self, sid: str, base: dict, evidence_id: str, title: str, source_type: str) -> str:
        if sid not in self.rows:
            self.rows[sid] = dict(base, source_id=sid, first_cited_by=evidence_id, cited_by_count=0)
            self.titles[sid], self.types[sid] = Counter(), Counter()
        self.rows[sid]["cited_by_count"] += 1
        if title:
            self.titles[sid][title.strip()] += 1
        if source_type:
            self.types[sid][source_type.strip()] += 1
        return sid

    def url(self, u: str, evidence_id: str, title: str = "", source_type: str = "") -> str:
        n = normalize_url(u)
        return self._add(source_id_for_url(u), dict(kind="url", url=n, url_as_cited=u, domain=domain(n), local_path=""), evidence_id, title, source_type)

    def local(self, path: str, evidence_id: str, title: str = "") -> str:
        sid = "L-" + hashlib.sha1(path.encode()).hexdigest()[:10]
        return self._add(sid, dict(kind="local", url="", url_as_cited="", domain="", local_path=path), evidence_id, title or path, "local file")

    def title(self, t: str, evidence_id: str, source_type: str = "") -> str:
        return self._add(source_id_for_title(t), dict(kind="title", url="", url_as_cited="", domain="", local_path=""), evidence_id, t, source_type)

    def finish(self) -> pd.DataFrame:
        out = []
        for sid, r in sorted(self.rows.items()):
            title = self.titles[sid].most_common(1)[0][0] if self.titles[sid] else ""
            stype = self.types[sid].most_common(1)[0][0] if self.types[sid] else ""
            prov = classify_provenance("", stype, r["url"])
            csl = {"id": sid, "type": csl_type(stype), "title": title or r["url"] or r["local_path"]}
            if r["url"]:
                csl["URL"] = r["url"]
            if r["domain"]:
                csl["publisher"] = r["domain"]
            out.append(dict(r, title=title, source_type=stype, provenance_type=prov, csl_json=json.dumps(csl, ensure_ascii=False)))
        return pd.DataFrame(out, columns=SOURCE_COLUMNS)


def _cite(src: Sources, evidence_id: str, fields: list[str], title: str, source_type: str, primary_url: str = "") -> tuple[str, list[str], list[str]]:
    """Sources cited in the given text fields: (primary source id, other source ids, evidence ids cited as sources)."""
    ids: list[str] = []
    if primary_url:
        for u in extract_urls(primary_url) or [primary_url.strip()]:
            if u.startswith("http"):
                ids.append(src.url(u, evidence_id, title, source_type))
    for text in fields:
        for u in extract_urls(text):
            sid = src.url(u, evidence_id, title if not ids else "", source_type)
            if sid not in ids:
                ids.append(sid)
        for path in LOCAL_REF.findall(text or ""):
            sid = src.local(path, evidence_id)
            if sid not in ids:
                ids.append(sid)
    deps = sorted(set(LEDGER_ID.findall(" ".join(fields)) + CLAIM_ID.findall(" ".join(fields))))
    if not ids:
        t = (title or "").strip() or next((f.strip() for f in fields if f and f.strip()), "")
        if t and not re.fullmatch(r"(own (engineering )?reasoning.*|derived|derivation|n/a|none|-)", t, re.I):
            ids.append(src.title(t[:300], evidence_id, source_type))
    return (ids[0] if ids else ""), ids[1:], deps


def _record(**kw) -> dict:
    r: dict[str, Any] = {c: "" for c in EVIDENCE_COLUMNS}
    r.update({k: ("" if v is None else v) for k, v in kw.items()})
    unit, valid = evidence_unit(r["unit_text"])
    r["unit"], r["unit_valid"] = unit, valid
    if r["value"] == "" and r["low"] == "" and r["high"] == "" and r["value_text"]:
        v, lo, hi = parse_value(r["value_text"])
        r["value"], r["low"], r["high"] = (v if v is not None else ""), (lo if lo is not None else ""), (hi if hi is not None else "")
    return r


# --- pair ledgers -------------------------------------------------------------------------------------------------------


def pair_ledgers(src: Sources, rowmap: list) -> list[dict]:
    """Evidence rows from the adversarial pairs' ledgers (combined, advocate and skeptic)."""
    out = []
    for comb in sorted(glob.glob(str(ROOT / "pair*" / "ledger_combined.csv"))):
        pair = Path(comb).parent.name
        d = _read(comb)
        seen = {}
        for i, row in enumerate(d.to_dict("records"), start=2):
            eid = row["id"]
            ev = _pair_record(src, row, pair, _rel(comb), i, eid)
            out.append(ev)
            seen[eid] = row
            rowmap.append((_rel(comb), i, eid, "migrated"))
        for side in ("advocate", "skeptic"):
            f = Path(comb).with_name(f"ledger_{side}.csv")
            for i, row in enumerate(_read(f).to_dict("records"), start=2):
                eid = row["id"]
                if eid in seen:
                    same = all(str(seen[eid].get(k, "")) == str(v) for k, v in row.items())
                    if same:
                        rowmap.append((_rel(f), i, eid, "duplicate of the combined ledger's row"))
                        continue
                    vid = f"{eid}~{side}"
                    ev = _pair_record(src, row, pair, _rel(f), i, vid, side=side)
                    ev["verification_status"] = "superseded (side-ledger version; the combined ledger's row is current)"
                    out.append(ev)
                    rowmap.append((_rel(f), i, vid, "side-ledger version differing from the combined ledger"))
                else:
                    ev = _pair_record(src, row, pair, _rel(f), i, eid, side=side)
                    out.append(ev)
                    rowmap.append((_rel(f), i, eid, "only in the side ledger (retracted or dropped from combined)"))
    return out


def _pair_record(src: Sources, row: dict, pair: str, file: str, line: int, eid: str, side: str = "") -> dict:
    sid, extra, deps = _cite(src, eid, [row.get("url", "")], row.get("source_title", ""), row.get("source_type", ""), row.get("url", ""))
    return _record(
        evidence_id=eid,
        origin="pair ledger",
        collection=pair,
        legacy_file=file,
        legacy_row=line,
        legacy_id=row["id"],
        source_id=sid,
        source_ids_extra=";".join(extra),
        source_title=row.get("source_title", ""),
        url=row.get("url", ""),
        item=row.get("item", ""),
        quantity=row.get("parameter", ""),
        value_text=row.get("value", ""),
        unit_text=row.get("unit", ""),
        uncertainty_type="",
        as_of=row.get("as_of", ""),
        grade=normalize_grade(row.get("quality", "")),
        grade_text=row.get("quality", ""),
        source_type=row.get("source_type", ""),
        provenance=classify_provenance("", row.get("source_type", ""), row.get("url", "")),
        extractor=f"{pair} {row.get('side', '') or side}".strip(),
        verifier=f"{pair} opponent (debate rounds)",
        verification_status=normalize_status(row.get("status", "")),
        depends_on=";".join(d for d in deps if d != row["id"]),
        notes=row.get("notes", "") + (f" [helps: {row['helps']}]" if row.get("helps") else ""),
        legacy_fields=_row_json(row),
    )


def trade_ledger(src: Sources, rowmap: list) -> list[dict]:
    """trade_data/out/ledger_updates.csv: ledger rows written from the trade pull (TD-xxx), in the pair-ledger schema."""
    f = ROOT / "trade_data" / "out" / "ledger_updates.csv"
    out = []
    for i, row in enumerate(_read(f).to_dict("records"), start=2):
        ev = _pair_record(src, row, "trade_data", _rel(f), i, row["id"])
        ev.update(origin="trade-data ledger", collection="TD", extractor="trade-data session 2026-10-08", verifier="")
        out.append(ev)
        rowmap.append((_rel(f), i, row["id"], "migrated"))
    return out


# --- sourcing tables ------------------------------------------------------------------------------------------------------

STANDARD = ["parameter", "low", "central", "high", "source", "date", "grade", "notes"]

# Wide tables: (quantity name, value column or (low, central, high) columns, unit text)
WIDE: dict[str, list[tuple[str, Any, str]]] = {
    "B13b_subsystems": [
        ("drift_q", ("drift_q_low", "drift_q_central", "drift_q_high"), "1/quarter"),
        ("china_recal", ("china_recal_low", "china_recal_central", "china_recal_high"), "share"),
        ("recal_interval_q", "recal_interval_q", "quarter"),
        ("node_sensitivity", "node_sensitivity", ""),
        ("needs_oem", "needs_oem", ""),
    ],
    "B14_fabs": [
        ("immersion scanners", ("immersion_low", "immersion_central", "immersion_high"), "systems"),
        ("wafer capacity", "wafer_capacity_kwpm", "k wafers/month (12-inch)"),
        ("dry scanners", "dry_scanners", "systems"),
        ("etch tools", "etch_tools", "systems"),
        ("AI share of capacity", ("ai_share_low", "ai_share_central", "ai_share_high"), "share"),
        ("class", "class", ""),
        ("foreign-owned and pre-existing", "foreign_preexisting", ""),
    ],
    "B18_smic_backtest": [
        ("advanced wafers", ("adv_wafers_kwpm_low", "adv_wafers_kwpm_central", "adv_wafers_kwpm_high"), "k wafers/month (12-inch)"),
        ("AI chips", ("ai_chips_m_low", "ai_chips_m_central", "ai_chips_m_high"), "million chips"),
        ("node in volume", "node_in_volume", ""),
        ("control events", "control_events", ""),
    ],
    "B20_inflow": [
        (k, (f"{k}_low", f"{k}_central", f"{k}_high"), u)
        for k, u in (
            ("smic_adv_kwpm", "k wafers/month (12-inch)"),
            ("smic_new_scanners", "systems"),
            ("smic_diverted_scanners", "systems"),
            ("huawei_fab_scanners", "systems"),
            ("cxmt_scanners", "systems"),
            ("ai_subfleet_imports", "systems"),
        )
    ]
    + [("etch events", "etch_events", "")],
    "B21_tools": [("tool count", "count", "systems"), ("domestic substitute", "domestic substitute", ""), ("vendor", "vendor", "")],
    "B3_episodes": [
        (k, k, "")
        for k in (
            "depth_pct",
            "duration_months_to_trough",
            "duration_months_to_recovery",
            "reroute_share",
            "price_response",
            "what_ended_or_softened_it",
            "us_or_allied_concession_coincided",
            "level",
        )
    ],
    "B17_episode": [
        (k, k, "")
        for k in (
            "depth_pct",
            "duration_months_to_trough",
            "duration_months_to_recovery",
            "reroute_share",
            "price_response",
            "what_ended_or_softened_it",
            "us_or_allied_concession_coincided",
            "level",
        )
    ],
    "B19_episodes": [
        (k, k, "")
        for k in ("lag_days_from_pressure", "lag_days_from_us_concession", "us_concession_coincided", "given_back", "kept", "stated_reason", "ally_easing_step")
    ],
    "B7_limits": [(k, k, "") for k in ("could_bind_2_3y", "import_dependence", "touched_by_controls", "mechanism", "reason")],
    "B1": [
        (k, k, "")
        for k in (
            "servicing_policy",
            "servicing_conditionality",
            "tools_covered",
            "scope_facility_vs_countrywide",
            "deadlines_and_waivers",
            "sunset",
            "de_minimis_us_content_rule",
            "chips_or_cloud_covered",
        )
    ],
}
ROW_LABEL = {
    "B13b_subsystems": ("tool", "subsystem"),
    "B14_fabs": ("fab",),
    "B18_smic_backtest": ("year",),
    "B20_inflow": ("quarter",),
    "B21_tools": ("fab", "tool type"),
    "B3_episodes": ("episode", "input"),
    "B17_episode": ("episode",),
    "B19_episodes": ("episode", "ally"),
    "B7_limits": ("candidate",),
    "B1": ("text",),
}


def sourcing(src: Sources, rowmap: list, param_units: dict[str, str]) -> list[dict]:
    """Evidence rows from the sourcing tables (sourcing/*.csv), standard and wide layouts."""
    out = []
    for f in sorted(glob.glob(str(ROOT / "sourcing" / "*.csv"))):
        name = Path(f).stem
        d = _read(f)
        mcoll = re.match(r"(B\d+[a-c]?)", name)
        assert mcoll, name
        coll = mcoll.group(1)
        for i, row in enumerate(d.to_dict("records"), start=2):
            src_text = row.get("source", "") or row.get("source_url", "") or row.get("anchor", "")
            if list(d.columns) == STANDARD:
                eid = f"{name}-{i - 1:03d}"
                sid, extra, deps = _cite(src, eid, [src_text, row.get("notes", "")], src_text[:300], "")
                out.append(
                    _record(
                        evidence_id=eid,
                        origin="sourcing table",
                        collection=coll,
                        legacy_file=_rel(f),
                        legacy_row=i,
                        legacy_id="",
                        source_id=sid,
                        source_ids_extra=";".join(extra),
                        source_title=src_text[:500],
                        url=next(iter(extract_urls(src_text)), ""),
                        quantity=row["parameter"],
                        value=to_float(row["central"]) if to_float(row["central"]) is not None else "",
                        low=to_float(row["low"]) if to_float(row["low"]) is not None else "",
                        high=to_float(row["high"]) if to_float(row["high"]) is not None else "",
                        value_text="|".join(x for x in (row["low"], row["central"], row["high"])),
                        unit_text=param_units.get(row["parameter"], ""),
                        uncertainty_type="stated range" if row["low"] or row["high"] else "point",
                        as_of=row["date"],
                        grade=normalize_grade(row["grade"]),
                        grade_text=row["grade"],
                        provenance=classify_provenance("", "", next(iter(extract_urls(src_text)), "")),
                        extractor=f"sourcing subagent {coll}",
                        verifier="",
                        verification_status="unverified",
                        depends_on=";".join(deps),
                        notes=row["notes"] + (" [unit taken from the model parameter of the same name]" if row["parameter"] in param_units else ""),
                        legacy_fields=_row_json(row),
                    )
                )
                rowmap.append((_rel(f), i, eid, "migrated"))
                continue
            spec = WIDE.get(name)
            if spec is None:
                raise ValueError(f"no migration rule for {f}")
            label = " / ".join(row.get(k, "") for k in ROW_LABEL[name])
            made = []
            for j, (q, cols, unit) in enumerate(spec, start=1):
                if isinstance(cols, tuple):
                    vals = [row.get(c, "") for c in cols]
                    if not any(vals):
                        continue
                    lo, mid, hi = (to_float(v) for v in vals)
                    value_text, kw = (
                        "|".join(vals),
                        dict(value=mid if mid is not None else "", low=lo if lo is not None else "", high=hi if hi is not None else ""),
                    )
                else:
                    value_text, kw = row.get(cols, ""), {}
                    if not value_text:
                        continue
                eid = f"{name}-{i - 1:03d}.{j}"
                sid, extra, deps = _cite(src, eid, [src_text, row.get("notes", "")], src_text[:300], "")
                out.append(
                    _record(
                        evidence_id=eid,
                        origin="sourcing table",
                        collection=coll,
                        legacy_file=_rel(f),
                        legacy_row=i,
                        legacy_id="",
                        source_id=sid,
                        source_ids_extra=";".join(extra),
                        source_title=src_text[:500],
                        url=next(iter(extract_urls(src_text)), ""),
                        item=label,
                        quantity=q,
                        value_text=value_text,
                        unit_text=unit,
                        uncertainty_type="stated range" if isinstance(cols, tuple) else ("qualitative" if not unit else "point"),
                        as_of=row.get("date", "")
                        or row.get("quarter", "")
                        or row.get("year", "")
                        or row.get("start_date", "")
                        or row.get("version_and_date", ""),
                        grade=normalize_grade(row.get("grade", "")),
                        grade_text=row.get("grade", ""),
                        provenance=classify_provenance("", "", next(iter(extract_urls(src_text)), "")),
                        extractor=f"sourcing subagent {coll}",
                        verifier="",
                        verification_status="unverified",
                        depends_on=";".join(deps),
                        notes=row.get("notes", ""),
                        legacy_fields=_row_json(row),
                        **kw,
                    )
                )
                made.append(eid)
            rowmap.append((_rel(f), i, ";".join(made) or "(no quantity filled)", "migrated (one evidence row per quantity)"))
    return out


# --- research claims ---------------------------------------------------------------------------------------------------


def research_claims(src: Sources, rowmap: list) -> list[dict]:
    """Evidence rows from the research workstreams' claims files (research/**/claims.csv)."""
    out = []
    for f in sorted(glob.glob(str(ROOT / "research" / "**" / "claims.csv"), recursive=True)):
        mq = re.search(r"research/(?:Q\d/)?(Q\d)/claims\.csv$", f)
        assert mq, f
        q = mq.group(1)
        d = _read(f)
        for i, row in enumerate(d.to_dict("records"), start=2):
            eid = row["claim_id"]
            sid, extra, deps = _cite(
                src, eid, [row.get("url", ""), row.get("source_title", "")], row.get("source_title", ""), row.get("source_type", ""), row.get("url", "")
            )
            team = " ".join(x for x in (row.get("workstream", ""), row.get("team", ""), row.get("round", "")) if x)
            item = " / ".join(
                x
                for x in (
                    row.get("subsystem", ""),
                    row.get("topic", ""),
                    row.get("node", ""),
                    row.get("fab_id", ""),
                    row.get("tool_type", ""),
                    row.get("subject", ""),
                    row.get("chip_model", ""),
                    row.get("stream", ""),
                )
                if x
            )
            out.append(
                _record(
                    evidence_id=eid,
                    origin="research claim",
                    collection=q,
                    legacy_file=_rel(f),
                    legacy_row=i,
                    legacy_id=eid,
                    source_id=sid,
                    source_ids_extra=";".join(extra),
                    source_title=row.get("source_title", ""),
                    url=row.get("url", ""),
                    locator=row.get("page_or_figure", ""),
                    quote=row.get("quote", ""),
                    quote_en=row.get("quote_en", ""),
                    item=item,
                    quantity=row.get("quantity", ""),
                    value_text=row.get("value", ""),
                    value=to_float(row.get("value", "")) if to_float(row.get("value", "")) is not None else "",
                    low=to_float(row.get("low", "")) if to_float(row.get("low", "")) is not None else "",
                    high=to_float(row.get("high", "")) if to_float(row.get("high", "")) is not None else "",
                    unit_text=row.get("unit", ""),
                    uncertainty_type=row.get("uncertainty_type", ""),
                    as_of=row.get("as_of", "") or row.get("date", ""),
                    grade=normalize_grade(row.get("grade", "")),
                    grade_text=row.get("grade", ""),
                    source_type=row.get("source_type", ""),
                    provenance=classify_provenance(row.get("provenance", ""), row.get("source_type", ""), row.get("url", "")),
                    extractor=f"{q} researcher {team}".strip(),
                    verifier=f"{q} verifier",
                    verification_status=normalize_status(row.get("verifier_status", "")),
                    verifier_notes=row.get("verifier_notes", ""),
                    derivation=row.get("derivation", ""),
                    depends_on=";".join(sorted(set(deps + CLAIM_ID.findall(row.get("depends_on", ""))) - {eid})),
                    notes="",
                    legacy_fields=_row_json(row),
                )
            )
            rowmap.append((_rel(f), i, eid, "migrated"))
    return out


# --- TEXT_DIFF.csv ---------------------------------------------------------------------------------------------------------


def text_diff(src: Sources, rowmap: list) -> list[dict]:
    """Evidence rows from TEXT_DIFF.csv, one per bill-text aspect."""
    f = "TEXT_DIFF.csv"  # its path at the migration (the evidence rows' legacy_file); now under docs/history/
    d = _read(current_path(f))
    aspects = [c for c in d.columns if f"{c}__model_parameter" in d.columns]
    out = []
    for i, row in enumerate(d.to_dict("records"), start=2):
        made = []
        for j, a in enumerate(aspects, start=1):
            eid = f"TEXT_DIFF-{i - 1:03d}.{j}"
            sid, extra, deps = _cite(src, eid, [row.get("source_url", "")], row["text"], "bill text")
            out.append(
                _record(
                    evidence_id=eid,
                    origin="bill text comparison",
                    collection="TEXT_DIFF",
                    legacy_file=f,
                    legacy_row=i,
                    source_id=sid,
                    source_ids_extra=";".join(extra),
                    source_title=row["text"],
                    url=next(iter(extract_urls(row.get("source_url", ""))), ""),
                    item=row["text"],
                    quantity=a,
                    value_text=row[a],
                    uncertainty_type="qualitative",
                    as_of=row.get("version_and_date", ""),
                    grade="A",
                    grade_text="A (primary text read in full, B1)",
                    source_type="bill text",
                    provenance="official",
                    extractor="phase-2 sourcing subagent B1",
                    verifier="",
                    verification_status="unverified",
                    notes=f"model parameter: {row[a + '__model_parameter']}",
                    legacy_fields=_row_json(row),
                )
            )
            made.append(eid)
        rowmap.append((f, i, ";".join(made), "migrated (one evidence row per aspect)"))
    return out


# --- derived research and trade tables that current parameters are computed from --------------------------------------------

DERIVED_TABLES = [
    # (path, id prefix, row label column(s), origin note)
    ("research/Q1/drift_estimates.csv", "Q1-DRIFT", ("subsystem",), "Q1 synthesis table: drift by scanner subsystem (from the Q1 claims it cites)"),
    ("research/Q2/curves/cliff.csv", "Q2-CLIFF", ("node",), "Q2 yield-curve model output: D50 and beta by node and channel, P10/P50/P90"),
    (
        "research/Q2/curves/operating_point_sweep.csv",
        "Q2-OPSWEEP",
        ("node", "OPO_nm"),
        "Q2 yield-curve model output: overlay D50 against SMIC's operating point",
    ),
    (
        "trade_data/out/A3_litho_from_NL.csv",
        "TRADE-A3",
        ("year",),
        "trade_data/scripts/analysis.py output: Dutch-origin litho exports to China by year, implied immersion tools",
    ),
]


def derived_tables(src: Sources, rowmap: list) -> list[dict]:
    """Evidence rows from the derived research and trade tables that parameters are computed from."""
    out = []
    for path, prefix, label_cols, what in DERIVED_TABLES:
        f = ROOT / path
        d = _read(f)
        sid = src.local(path, f"{prefix}-001", what)
        for i, row in enumerate(d.to_dict("records"), start=2):
            eid = f"{prefix}-{i - 1:03d}"
            label = " / ".join(row[c] for c in label_cols)
            cited = sorted(set(CLAIM_ID.findall(" ".join(row.values()))))
            out.append(
                _record(
                    evidence_id=eid,
                    origin="derived table row",
                    collection=prefix.split("-")[0],
                    legacy_file=path,
                    legacy_row=i,
                    source_id=sid,
                    source_title=what,
                    item=label,
                    quantity="table row (all columns in legacy_fields)",
                    uncertainty_type="derived",
                    grade=normalize_grade(row.get("grade", "")),
                    grade_text=row.get("grade", ""),
                    source_type="derived table",
                    provenance="independent",
                    extractor=what.split(":")[0],
                    verification_status="derived (reproducible from the cited claims or raw data)",
                    depends_on=";".join(cited),
                    notes=what,
                    legacy_fields=_row_json(row),
                )
            )
            rowmap.append((path, i, eid, "migrated (derived table row)"))
            if i == 2:
                src.rows[sid]["cited_by_count"] += len(d) - 1
    return out


def param_unit_index() -> dict[str, str]:
    """Each parameter's unit, from every params*/ file."""
    units = {}
    for f in glob.glob(str(ROOT / "params*" / "*.csv")):
        d = _read(f)
        units.update(dict(zip(d.param, d.unit)))
    return units


def main() -> None:
    """Migrate the legacy ledgers and tables into the evidence and sources tables, with the row map."""
    OUT.mkdir(parents=True, exist_ok=True)
    src = Sources()
    rowmap: list[tuple] = []
    ev = (
        pair_ledgers(src, rowmap)
        + trade_ledger(src, rowmap)
        + sourcing(src, rowmap, param_unit_index())
        + research_claims(src, rowmap)
        + text_diff(src, rowmap)
        + derived_tables(src, rowmap)
    )
    E = pd.DataFrame(ev, columns=EVIDENCE_COLUMNS)
    dup = E.evidence_id[E.evidence_id.duplicated()].tolist()
    assert not dup, f"duplicate evidence ids: {dup[:10]}"
    S = src.finish()
    E.to_csv(OUT / "evidence.csv", index=False, quoting=csv.QUOTE_NONNUMERIC)
    S.to_csv(OUT / "sources.csv", index=False, quoting=csv.QUOTE_NONNUMERIC)
    M = pd.DataFrame(rowmap, columns=["legacy_file", "legacy_row", "evidence_ids", "how"])
    M.to_csv(OUT / "legacy_row_map.csv", index=False)
    report = dict(
        migration_date=MIGRATION_DATE,
        evidence_rows=len(E),
        sources=len(S),
        legacy_rows=len(M),
        evidence_by_origin=E.origin.value_counts().to_dict(),
        evidence_by_collection=E.collection.value_counts().to_dict(),
        legacy_rows_by_how=M.how.value_counts().to_dict(),
        sources_by_kind=S.kind.value_counts().to_dict(),
        evidence_with_quote=int((E.quote != "").sum()),
        evidence_with_valid_unit=int(E.unit_valid.sum()),
        evidence_without_source=int((E.source_id == "").sum()),
    )
    (OUT / "migration_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))
    print(json.dumps(report, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
