"""evkit command line: the tools a research agent calls during a campaign.

Campaign layout (one directory per campaign, append-only files):
  campaigns/<id>/ledger.jsonl     plan, queries, results, packets, stop          (evkit.ledger)
  campaigns/<id>/packets.jsonl    claim packets as filed by researchers          (evkit.claims.ClaimPacket)
  campaigns/<id>/gates.jsonl      mechanical gate result per packet              (evkit.claims.verify_packet)
  campaigns/<id>/verdicts.jsonl   verifier verdict per packet: status, grade, independence_key, primary, notes
  campaigns/<id>/verify/resolutions.jsonl  a person's ruling on a needs-human verdict (evkit resolve); never edits verdicts;
                                  the ledger records each one with its line's hash, and propose reads only those (D-HC-23)
  campaigns/<id>/proposals.csv    range-rule proposal per parameter              (evkit.hillclimb.range_rule)
  campaigns/<id>/claims.csv       accepted claims in the project's claims_template schema -> pipeline ingest

Commands:
  evkit targets  --gap docs/gap_list.csv [--exclude-block reallocation] [--yields yields.json]
  evkit plan     <campaign> <plan.json>                 register the plan (once; before any query)
  evkit rekey    <campaign> --from-key K --reason R      move a plan registration filed under a wrong campaign key
  evkit query    <campaign> <qid> <engine> <text> <n> [--unplanned]
  evkit result   <campaign> <qid> <url> <disposition> [--title T] [--capture C] [--note N]
  evkit capture  <url> [--browser] [--robots-override REASON]    -> prints capture id
  evkit import-warc <warc> --tier T --tool "warcprox 2.13.1"     -> one capture per response record
  evkit gate     <campaign>                             gate every packet not yet gated
  evkit verdict  <campaign> <verdict.json>              record a verifier verdict (signed when EVKIT_VERIFIER_KEY is set)
  evkit propose  <campaign> --params-dir params/ [--tables evidence/tables]   range rule per parameter (with each parameter's
                                                        existing evidence when tables are given) + claims.csv
  evkit resolve  <campaign> <packet_hash> --status accepted|rejected --grade A-D [--mapping-expr E --mapped-low X
                 --mapped-high Y] [--refiles H] --by lead --reason R   a person's ruling on a needs-human verdict
                                                        (verify/resolutions.jsonl and the ledger; propose then treats it like
                                                        a verdict); --refiles needs EVKIT_VERIFIER_KEY (the verdict answered is signed)
  evkit record-resolutions <campaign> --reason R      record in the ledger the resolutions made before it recorded them (once each)
  evkit audit    <campaign>                             ledger metrics and direction balance
  evkit preflight <params.json> --corpus DIR            researchability and corpus coverage (counts only; pre-plan)
  evkit search   <campaign> corpus "<regex>" --corpus DIR --index CSV --params ids   logged search with snippets
  evkit search   <campaign> data "<regex>" --params ids    the project's data files (evkit.toml data_corpus), header with each hit
  evkit show     <campaign> <source_id> "<regex>" [--corpus DIR]                     passages of a logged hit (D- ids: data lines)
  evkit dispose  <campaign> items.jsonl                 batch dispositions (with direction_seen)
  evkit note     <campaign> --param P --capture C --text T [--query Q]              context that is not a claim
  evkit lint     <packets.jsonl>                        schema + numbers-in-quote before capture
  evkit blind    <campaign> --params-dir DIR            the verifier's folder (<campaign>/verify/)
  evkit close    <campaign> --block B --yields Y --share-before x --share-after y --hours h
  evkit stop     <campaign> "<reason>"
  evkit search   <campaign> cnki|wanfang "<terms>" --params ids   one thesis-database query through the owner's profile
  evkit theses   login|run|fulltext|add-term|status ...            CNKI / Wanfang thesis campaigns (connectors/theses.py)
  evkit sample   <campaigns...> --frac 0.1              accepted claims to re-verify
Configuration: evkit.toml (store path, plan registry, user agent with contact address, per-host spacing). Keys only from env.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tomllib
from pathlib import Path
from typing import Any

import pandas as pd

from .blind import write_blind
from .capture import HttpFetcher, Politeness, Store, captures_from_warc
from .claims import ClaimPacket, ledger_checks, packet_sha, verify_packet
from .hillclimb import (
    CLAIM_KINDS,
    BlockYield,
    GradedClaim,
    Verdict,
    independence_groups,
    mapped_bounds,
    range_rule,
    select_campaigns,
    source_key,
    to_claims_rows,
)
from .ledger import Ledger

# The placeholder User-Agent, used until evkit.toml sets one with a contact address: no live request is made with it.
PLACEHOLDER_UA = "MATCH-research/0.1 (contact: TO-BE-CONFIRMED)"


def load_config(path: str | None) -> dict:
    """evkit.toml (or --config). Relative paths in it (store, plan_registry) are relative to the file's directory. The plan
    registry is exported as EVKIT_PLAN_REGISTRY unless the environment already sets it."""
    p = Path(path or "evkit.toml")
    cfg = tomllib.loads(p.read_text()) if p.exists() else {}
    base = p.resolve().parent
    cfg.setdefault("store", "evidence_store")
    cfg["store"] = str(base / cfg["store"])
    cfg.setdefault("user_agent", PLACEHOLDER_UA)
    cfg.setdefault("default_gap_s", 3.0)
    cfg.setdefault("host_gaps", {"www.sec.gov": 0.5, "efts.sec.gov": 0.5})
    cfg["data_corpus"] = [str(base / d) for d in cfg.get("data_corpus", [])]
    cfg["base"] = str(base)
    if cfg.get("evidence_tables"):
        cfg["evidence_tables"] = str(base / cfg["evidence_tables"])
    if cfg.get("plan_registry"):
        cfg["plan_registry"] = str(base / cfg["plan_registry"])
        os.environ.setdefault("EVKIT_PLAN_REGISTRY", cfg["plan_registry"])
    return cfg


CHALLENGE = re.compile(r"(?i)captcha|cf-chl|challenge-platform|access denied|are you a robot|verify you are human|request access")


def refused(store: Store, cap) -> bool:
    """A refusal of an automated client: HTTP 401/403/429, or a small page that is a bot challenge."""
    if cap.http_status in (401, 403, 429):
        return True
    return cap.payload_bytes < 60_000 and bool(CHALLENGE.search(store.payload(cap)[:60_000].decode("utf-8", "replace")))


def live_user_agent(cfg: dict) -> str:
    """The User-Agent for a request to a website; refused while it is the placeholder (no contact address confirmed)."""
    ua = cfg["user_agent"]
    if "TO-BE-CONFIRMED" in ua:
        raise SystemExit(
            "evkit.toml's user_agent is still the placeholder: Quinn must confirm the contact address before any "
            "live request (manual captures, corpus and data searches work without it)"
        )
    return ua


def jl_read(p: Path) -> list[dict]:
    """The records of a JSON-lines file (empty when it does not exist)."""
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def jl_append(p: Path, rec: dict) -> None:
    """Append one record to a JSON-lines file."""
    with open(p, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def param_table(params_dir: Path) -> pd.DataFrame:
    """The parameter table of a params directory, indexed by param id (first row wins)."""
    frames = [pd.read_csv(f, dtype=str, keep_default_na=False) for f in sorted(Path(params_dir).glob("*.csv"))]
    t = pd.concat([f for f in frames if "param" in f.columns], ignore_index=True)
    return t.drop_duplicates("param").set_index("param")


def gate_one(raw: dict, records: list[dict], prereg: str, dup: bool, store: Store, raw_root: str | None) -> dict:
    """The full gate for one packet as filed: ids, pre-registration (G0), capture resolution, then G1-G6. Used by
    `gate` (which records the result) and by `propose` (which recomputes it and never trusts gates.jsonl)."""
    h = packet_sha(raw)
    pid = raw.get("packet_id", "?")
    g = {"packet_id": pid, "packet_sha": h, "passed": False, "checks": {}, "capture_id": raw.get("capture_id", "")}
    if dup:
        g["checks"]["ids"] = f"fail: packet_id {pid} appears more than once; give each filing its own id"
        return g
    if prereg:
        g["checks"]["G0"] = f"fail: {prereg}"
        return g
    try:
        p = ClaimPacket(**raw)
        g0 = ledger_checks(p, records)
        cid = p.capture_id
        if g0.startswith("pass") and cid.startswith("SRC:"):
            if not raw_root:
                g0 = "fail: corpus source id needs --raw-root to resolve to its archived capture"
            else:
                from .project import import_raw_source

                ok = [c for c in import_raw_source(store, Path(raw_root), cid[4:]) if (c.http_status or 200) < 400]
                if len(ok) != 1:
                    g0 = f"fail: source {cid[4:]} has {len(ok)} usable captures; name the one you read ({[c.capture_id for c in ok]})"
                else:
                    cid = ok[0].capture_id
        if not g0.startswith("pass"):
            g["checks"]["G0"] = g0
            return g
        res = verify_packet(p.model_copy(update={"capture_id": cid}), store).model_dump()
        g.update(res, packet_sha=h, capture_id=cid)
        g["checks"] = {"G0": g0, **res["checks"]}
    except Exception as exc:  # noqa: BLE001  malformed packet: record, do not crash the campaign
        g["checks"]["schema"] = f"fail: {exc}"
    return g


def _campaign_state(camp: Path) -> tuple[Ledger, list[dict], str, list[dict], dict[str, int]]:
    led = Ledger(camp / "ledger.jsonl")
    records = led.records()
    prereg = led.preregistered() if led.plan_hash else "no plan registered"
    raws = jl_read(camp / "packets.jsonl")
    counts: dict[str, int] = {}
    for raw in raws:
        counts[raw.get("packet_id", "?")] = counts.get(raw.get("packet_id", "?"), 0) + 1
    return led, records, prereg, raws, counts


def cmd_gate(camp: Path, store: Store, raw_root: str | None, regate: bool = False) -> None:
    """Gate every logged packet of a campaign not yet gated (or, with regate, those whose last gating failed)."""
    gates_path = camp / "gates.jsonl"
    led, records, prereg, raws, counts = _campaign_state(camp)
    # a gate record counts as done only if the ledger recorded that gating (a forged gates.jsonl line would otherwise be
    # skipped as 'already gated' and reach the verifier marked passed)
    logged = {r.get("packet_sha") for r in records if r["type"] == "packet"}
    done = {g.get("packet_sha") for g in jl_read(gates_path)} & logged
    if regate:  # gate again a packet whose LAST logged gating failed (e.g. a registration fixed by `rekey`); appended, never edited
        last: dict[str | None, bool] = {}
        for r in records:
            if r["type"] == "packet":
                last[r.get("packet_sha")] = bool(r.get("gate_passed"))
        done = {h for h in done if last.get(h)}
    n = 0
    for raw in raws:
        if packet_sha(raw) in done:
            continue
        g = gate_one(raw, records, prereg, counts[raw.get("packet_id", "?")] > 1, store, raw_root)
        jl_append(gates_path, g)
        if led.plan_hash:
            led.packet(g["packet_id"], g["capture_id"], raw.get("direction", "unclear"), g["passed"], g["checks"], g["packet_sha"])
        n += 1
        print(("PASS " if g["passed"] else "FAIL ") + g["packet_id"], json.dumps(g["checks"], ensure_ascii=False))
    print(f"gated {n}")


VERDICT_KEY_ENV = "EVKIT_VERIFIER_KEY"
VERDICT_SUMMARY = ("status", "grade", "kind", "mapping_expr", "mapped_low", "mapped_high")  # what a supersede record names


def verdict_sig(v: dict, key: str) -> str:
    """HMAC-SHA256 signature of a verdict record (every field except sig)."""
    import hmac

    body = json.dumps({k: v[k] for k in sorted(v) if k != "sig"}, sort_keys=True, ensure_ascii=False).encode()
    return hmac.new(key.encode(), body, "sha256").hexdigest()


def _verdicts(camp: Path, key: str, problems: list[str]) -> dict[str, dict]:
    """The verifier's verdicts by packet hash; with a key, only verdicts signed with it count."""
    out: dict[str, dict] = {}
    for vrec in jl_read(camp / "verify" / "verdicts.jsonl"):
        try:
            if key and vrec.get("sig") != verdict_sig(vrec, key):
                raise ValueError("unsigned or wrongly signed verdict")
            out[Verdict(**{k: x for k, x in vrec.items() if k != "sig"}).packet_sha] = vrec
        except Exception as exc:  # noqa: BLE001
            problems.append(f"verdict {vrec.get('packet_id')}: {exc}")
    return out


def resolution_sha(res: dict) -> str:
    """The hash of a resolutions.jsonl line, as the ledger records it (D-HC-23)."""
    import hashlib

    return hashlib.sha256(json.dumps(res, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20]


def _resolution_base(res: dict, verdicts: dict[str, dict], raws_by_sha: dict[str, dict], key: str = "") -> dict:
    """The verifier's needs-human verdict a lead resolution answers: the packet's own, or (for a packet re-filed against a better
    source on the verifier's advice) the re-filed packet's, which then must target the same parameter, must carry the verifier's
    signature (so `key` must be given: `verdicts` then holds only verdicts signed with it; D-HC-23), and the new packet must
    have no verdict of its own. Raises ValueError when the resolution has no needs-human verdict to answer."""
    h, refiles = res["packet_sha"], res.get("refiles", "")
    if h not in raws_by_sha:
        raise ValueError(f"no packet with hash {h} in packets.jsonl")
    own = verdicts.get(h)
    if refiles:
        if not key:
            raise ValueError(
                f"--refiles {refiles}: the re-filed packet's needs-human verdict must be signed, and without {VERDICT_KEY_ENV} its signature cannot be checked"
            )
        if own:
            raise ValueError(f"packet {h} has its own verdict ({own['status']}); --refiles is only for a packet the verifier has not seen")
        if refiles not in raws_by_sha:
            raise ValueError(f"--refiles {refiles}: no such packet in packets.jsonl")
        if raws_by_sha[refiles].get("target_parameter") != raws_by_sha[h].get("target_parameter"):
            raise ValueError(f"--refiles {refiles}: the re-filed packet targets another parameter")
        base = verdicts.get(refiles)
        what = f"re-filed packet {refiles}"
    else:
        base = own
        what = f"packet {h}"
    if not base:
        raise ValueError(f"{what} has no verifier verdict: only a needs-human verdict can be resolved by the lead")
    if base["status"] != "needs-human":
        raise ValueError(f"{what}'s verdict is {base['status']}, not needs-human: the lead resolves only needs-human verdicts")
    return base


def resolved_verdict(res: dict, base: dict, packet: dict) -> dict:
    """The verdict propose uses for a lead-resolved packet: the verifier's needs-human verdict with the lead's status, grade and
    mapping, and notes that say a person, not the verifier, accepted it. Unsigned (it is not the verifier's)."""
    v = {k: x for k, x in base.items() if k != "sig"}
    v.update(
        packet_id=packet.get("packet_id", "?"),
        packet_sha=res["packet_sha"],
        status=res["status"],
        grade=res["grade"],
        primary=bool(res.get("primary", False)),
        mapping_expr=res.get("mapping_expr", ""),
        mapped_low=res.get("mapped_low"),
        mapped_high=res.get("mapped_high"),
        matched_independent_copy=False,
    )
    for k in ("source_title", "source_date", "independence_key", "kind"):  # kind: the lead's call, else the verifier's
        if res.get(k):
            v[k] = res[k]
    refiled = f" (re-filed from packet {res['refiles']}, which the verifier marked needs-human)" if res.get("refiles") else ""
    v["notes"] = (
        f"needs-human (blind verifier), {res['status']} by the {res['by']}{refiled}: {res['reason']} || blind verifier's notes: {base.get('notes', '')}"
    )
    return v


def cmd_resolve(
    camp: Path,
    packet_hash: str,
    status: str,
    grade: str,
    by: str,
    reason: str,
    mapping_expr: str = "",
    mapped_low: float | None = None,
    mapped_high: float | None = None,
    refiles: str = "",
    primary: bool = False,
    source_title: str = "",
    source_date: str = "",
    independence_key: str = "",
    kind: str = "",
) -> dict:
    """A person's resolution of a needs-human verdict, appended to <campaign>/verify/resolutions.jsonl and recorded in the ledger with
    the line's hash (D-HC-23). verdicts.jsonl is never touched. Refused for a packet whose verdict is not needs-human, for a
    packet already resolved (in the file or the ledger), for a campaign with no registered plan, for --refiles without the
    verifier's key, and (accepted) when the mapping does not reproduce the stated bounds from the packet's gated numbers."""
    import os
    from datetime import UTC, datetime

    if not reason.strip() or not by.strip():
        raise SystemExit("resolve needs --by and a --reason")
    led = Ledger(camp / "ledger.jsonl")
    if not led.plan_hash:
        raise SystemExit("resolution refused: the campaign has no registered plan, so the ledger cannot record it")
    problems: list[str] = []
    key = os.environ.get(VERDICT_KEY_ENV, "")
    verdicts = _verdicts(camp, key, problems)
    raws_by_sha = {packet_sha(r): r for r in jl_read(camp / "packets.jsonl")}
    res = {
        "packet_sha": packet_hash,
        "status": status,
        "grade": grade,
        "mapping_expr": mapping_expr,
        "mapped_low": mapped_low,
        "mapped_high": mapped_high,
        "primary": primary,
        "refiles": refiles,
        "source_title": source_title,
        "source_date": source_date,
        "independence_key": independence_key,
        "by": by,
        "reason": reason,
    }
    if kind:
        res["kind"] = kind  # only when given, so a resolution without --kind keeps the verifier's
    rpath = camp / "verify" / "resolutions.jsonl"
    if any(r.get("packet_sha") == packet_hash for r in jl_read(rpath)) or any(
        r["type"] == "resolution" and r.get("packet_sha") == packet_hash for r in led.records()
    ):
        raise SystemExit(f"packet {packet_hash} is already resolved (resolutions are append-only; one per packet)")
    try:
        base = _resolution_base(res, verdicts, raws_by_sha, key)
        v = resolved_verdict(res, base, raws_by_sha[packet_hash])
        Verdict(**v)
        if status == "accepted":
            mapped_bounds(raws_by_sha[packet_hash], Verdict(**v))
    except ValueError as exc:
        raise SystemExit(f"resolution refused: {exc}") from None
    rec = {
        "t": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "packet_id": raws_by_sha[packet_hash].get("packet_id", "?"),
        **res,
        "answers_verdict": base["packet_sha"],
    }
    rpath.parent.mkdir(exist_ok=True)
    led.resolution(rec["packet_id"], packet_hash, resolution_sha(rec), status, grade, by, reason, base["packet_sha"], refiles)
    jl_append(rpath, rec)
    return rec


def cmd_record_resolutions(camp: Path, reason: str) -> list[dict]:
    """Record in the ledger each resolutions.jsonl line it does not yet record (resolutions made before `evkit resolve` logged them;
    D-HC-23), marked backfilled with the reason. A packet with more than one line is refused (one resolution per packet);
    a line whose packet the ledger records with another hash is refused (the line changed after it was recorded)."""
    if not reason.strip():
        raise SystemExit("record-resolutions needs a --reason")
    led = Ledger(camp / "ledger.jsonl")
    if not led.plan_hash:
        raise SystemExit("the campaign has no registered plan")
    lines = jl_read(camp / "verify" / "resolutions.jsonl")
    shas = [str(r.get("packet_sha", "")) for r in lines]
    dup = sorted({h for h in shas if shas.count(h) > 1})
    if dup:
        raise SystemExit(f"more than one resolution for packet(s) {dup}: one per packet")
    have = {r.get("packet_sha"): r for r in led.records() if r["type"] == "resolution"}
    out = []
    for r in lines:
        h = str(r.get("packet_sha", ""))
        if h in have:
            if have[h].get("resolution_sha") != resolution_sha(r):
                raise SystemExit(f"resolution of packet {h} differs from the line the ledger recorded")
            continue
        out.append(
            led.resolution(
                r.get("packet_id", "?"),
                h,
                resolution_sha(r),
                r.get("status", ""),
                r.get("grade", ""),
                r.get("by", ""),
                r.get("reason", ""),
                r.get("answers_verdict", ""),
                r.get("refiles", ""),
                backfilled=reason,
            )
        )
    return out


def cmd_propose(camp: Path, store: Store, params_dir: Path, raw_root: str | None, tables: Path | None = None) -> None:
    """Rebuild everything from the packets, the ledger and the verdicts: every packet is re-gated in full (G0-G6), the
    capture comes from the packet, independence from the record, the point margin from the pre-registered plan.
    If EVKIT_VERIFIER_KEY is set, only verdicts signed with it (by `evkit verdict` in the verifier's environment)
    count (otherwise every file propose relies on could be written by the researcher).
    `tables`: the project's evidence tables; each parameter's derivation evidence then goes into the range rule as `existing`
    (pipeline.evkit.existing). Without them the rule sees the campaign's new claims only, and every proposal says so."""
    import os

    led, records, prereg, raws, counts = _campaign_state(camp)
    plan = next((r for r in records if r["type"] == "plan"), {})
    margins = plan.get("point_margins") or {}
    key = os.environ.get(VERDICT_KEY_ENV, "")
    problems: list[str] = []
    verdicts = _verdicts(camp, key, problems)
    # a person's resolution of a needs-human verdict (evkit resolve) stands in for it; the base verdict must itself be a signed
    # needs-human verdict, so a resolution can never overturn an accepted or rejected verdict. Only a resolution the ledger records
    # with this line's hash counts, and only one per packet (D-HC-23)
    raws_by_sha = {packet_sha(r): r for r in raws}
    signed = dict(verdicts)
    in_ledger = {r.get("packet_sha"): r.get("resolution_sha") for r in records if r["type"] == "resolution"}
    seen_res: set[str] = set()
    for res in jl_read(camp / "verify" / "resolutions.jsonl"):
        try:
            if res.get("packet_sha") in seen_res:
                raise ValueError("a second resolution of the same packet (one per packet; the first stands)")
            seen_res.add(str(res.get("packet_sha", "")))
            if in_ledger.get(res.get("packet_sha")) != resolution_sha(res):
                raise ValueError("not recorded in the ledger (or changed since it was recorded)")
            base = _resolution_base(res, signed, raws_by_sha, key)
            if res["status"] == "accepted":
                verdicts[res["packet_sha"]] = resolved_verdict(res, base, raws_by_sha[res["packet_sha"]])
        except Exception as exc:  # noqa: BLE001
            problems.append(f"resolution {res.get('packet_id')}: {exc}")
    pt = param_table(params_dir)
    if tables is not None:
        from .existing import existing_claims

        der = pd.read_csv(tables / "derivations.csv", dtype=str, keep_default_na=False)
        ev = pd.read_csv(tables / "evidence.csv", dtype=str, keep_default_na=False)
    by_param: dict[str, list[GradedClaim]] = {}
    gates: dict[str, dict] = {}
    for raw in raws:
        h = packet_sha(raw)
        vraw = verdicts.get(h)
        if not vraw or vraw["status"] != "accepted":
            continue
        g = gate_one(raw, records, prereg, counts[raw.get("packet_id", "?")] > 1, store, raw_root)
        gates[h] = g
        pid = raw.get("packet_id", "?")
        if not g["passed"]:
            problems.append(f"{pid}: fails the gate on recomputation {g['checks']}")
            continue
        v = Verdict(**{k: x for k, x in vraw.items() if k != "sig"})
        if g.get("quote_status") == "fuzzy" and v.grade == "A":
            problems.append(f"{pid}: grade A on a fuzzily matched quote (max B until re-filed verbatim)")
            continue
        if v.primary and raw.get("relays"):
            problems.append(f"{pid}: a relayed number cannot be a primary record")
            continue
        cap = store.load(g["capture_id"])
        if cap.tier in ("manual", "import") and v.grade == "A" and not v.matched_independent_copy:
            problems.append(f"{pid}: grade A on a {cap.tier} capture without an independently fetched copy")
            continue
        try:
            lo, hi = mapped_bounds(raw, v)
            key = source_key(cap.final_url or cap.url, raw.get("relays", ""))
            # further keys of the same producer, which can only merge sources: the verifier's named original, and the payload
            # hash, so the same bytes are one document whatever URL they were filed under (a manual copy under a mirror URL is
            # not a second source); a relay is keyed to its original alone, as the relayed name passed G5
            aliases = tuple(
                x
                for x in ("name:" + v.independence_key if v.independence_key.strip() else "", "" if key.startswith("relay:") else "sha:" + cap.payload_sha256)
                if x
            )
            by_param.setdefault(raw["target_parameter"], []).append(GradedClaim(pid, v.grade, lo, hi, key, v.primary, aliases, v.kind))
        except Exception as exc:  # noqa: BLE001  one bad verdict must not abort the run
            problems.append(f"{pid}: {exc}")
    rows: list[dict[str, Any]] = []
    for param, claims in by_param.items():
        if param not in pt.index:
            rows.append({"param": param, "action": "unknown parameter"})
            continue
        r = pt.loc[param]
        m = margins.get(param)
        old: list[GradedClaim] = []
        if tables is None:
            loaded = "no: the range rule saw this campaign's new claims only (pass --tables to load the derivation's evidence)"
        else:
            old, unused = existing_claims(param, float(r.value_low), float(r.value_high), tables, der, ev)
            loaded = (
                "yes: "
                + (";".join(c.claim_id.removeprefix("existing:") for c in old) or "none on the parameter's scale")
                + ("; not used: " + " / ".join(unused) if unused else "")
            )
        try:
            prop = range_rule(float(r.value_low), float(r.value_central), float(r.value_high), claims, existing=old, point_margin=m)
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{param}: {exc}")
            continue
        rows.append(
            {
                "param": param,
                "before": f"{r.value_low} | {r.value_central} | {r.value_high}",
                "after": f"{prop.low:g} | {prop.mode:g} | {prop.high:g}",
                "action": prop.action,
                "basis": ";".join(prop.basis),
                "independent_sources": len(set(independence_groups(claims).values())),
                "point_margin": "" if m is None else m,
                "conflicts": " / ".join(prop.conflicts),
                "note": prop.note,
                "existing_evidence_loaded": loaded,
            }
        )
    pd.DataFrame(rows).to_csv(camp / "proposals.csv", index=False)
    caps = {g["capture_id"]: store.load(g["capture_id"]).__dict__ for g in gates.values() if g.get("passed") and store.has(g["capture_id"])}
    to_claims_rows(raws, gates, verdicts, caps).to_csv(camp / "claims.csv", index=False)
    print(pd.DataFrame(rows).to_string())
    for x in problems:
        print("REFUSED:", x)


def current_values(pt) -> dict[str, list[float]]:
    """Each parameter's numeric low / central / high, the values the blind view redacts. A text value (MATCH's switch rows, e.g. a
    country code) is no range and is left out."""

    def num(x) -> float | None:
        try:
            return float(x)
        except (TypeError, ValueError):
            return None

    return {p: [v for v in map(num, (r.value_low, r.value_central, r.value_high)) if v is not None] for p, r in pt.iterrows()}


def main(argv: list[str] | None = None) -> int:
    """The evkit command line."""
    ap = argparse.ArgumentParser(prog="evkit")
    ap.add_argument("--config")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("targets")
    s.add_argument("--gap", required=True)
    s.add_argument("--exclude-block", action="append", default=[])
    s.add_argument("--yields")
    s.add_argument("--cards-dir", help="definition cards (<param>.md); a flagged parameter with a card counts in full")
    s = sub.add_parser("plan")
    s.add_argument("campaign")
    s.add_argument("plan_json")
    s = sub.add_parser("rekey", help="(lead) point a plan registration filed under a wrong campaign key to the right one")
    s.add_argument("campaign")
    s.add_argument("--from-key", required=True)
    s.add_argument("--reason", required=True)
    s = sub.add_parser("query")
    s.add_argument("campaign")
    s.add_argument("qid")
    s.add_argument("engine")
    s.add_argument("text")
    s.add_argument("n", type=int)
    s.add_argument("--params", default="")
    s = sub.add_parser("result")
    s.add_argument("campaign")
    s.add_argument("qid")
    s.add_argument("url")
    s.add_argument("disposition")
    s.add_argument("--title", default="")
    s.add_argument("--capture", default="")
    s.add_argument("--note", default="")
    s = sub.add_parser("capture")
    s.add_argument("url")
    s.add_argument("--browser", action="store_true")
    s.add_argument("--robots-override", default="")
    s.add_argument("--unblock", action="store_true", help="go straight to the unblock tier (evkit.toml [unblock])")
    s.add_argument("--no-unblock", action="store_true", help="no automatic fallback to the unblock tier after a refusal")
    s.add_argument("--manual", help="a local file obtained by hand; the URL is recorded as claimed, tier 'manual'")
    s.add_argument("--note", default="")
    s.add_argument("--campaign", help="log the capture as a 'captured' result of --query in this campaign")
    s.add_argument("--query", default="")
    s = sub.add_parser("verdict", help="(verifier) append a validated, optionally signed verdict to <campaign>/verify/verdicts.jsonl")
    s.add_argument("campaign")
    s.add_argument("verdict_json")
    s = sub.add_parser("resolve", help="(a person) resolve a needs-human verdict: appended to <campaign>/verify/resolutions.jsonl")
    s.add_argument("campaign")
    s.add_argument("packet_hash")
    s.add_argument("--status", required=True, choices=["accepted", "rejected"])
    s.add_argument("--grade", required=True, choices=list("ABCD"))
    s.add_argument("--mapping-expr", default="")
    s.add_argument("--mapped-low", type=float)
    s.add_argument("--mapped-high", type=float)
    s.add_argument("--by", required=True)
    s.add_argument("--reason", required=True)
    s.add_argument("--refiles", default="", help="hash of the needs-human packet this packet re-files against a better source")
    s.add_argument("--primary", action="store_true")
    s.add_argument("--source-title", default="")
    s.add_argument("--source-date", default="")
    s.add_argument("--independence-key", default="")
    s.add_argument(
        "--kind",
        default="",
        choices=["", *CLAIM_KINDS],
        help="what the claim says about the parameter (docs/evkit/VERIFIER.md); default: the verifier's kind, else point",
    )
    s = sub.add_parser("record-resolutions", help="record in the ledger the resolutions made before it recorded them")
    s.add_argument("campaign")
    s.add_argument("--reason", required=True)
    s = sub.add_parser("import-warc")
    s.add_argument("warc")
    s.add_argument("--tier", default="http")
    s.add_argument("--tool", required=True)
    s = sub.add_parser("gate")
    s.add_argument("campaign")
    s.add_argument("--raw-root", help="project root: resolve SRC:<source_id> by importing its archived WARC")
    s.add_argument("--regate", action="store_true", help="gate again packets whose last logged gating failed")
    s = sub.add_parser("propose")
    s.add_argument("campaign")
    s.add_argument("--params-dir", required=True)
    s.add_argument(
        "--tables",
        help="the project's evidence tables (derivations.csv, evidence.csv): each parameter's existing evidence "
        "enters the range rule (default in MATCH: evidence/tables beside evkit.toml)",
    )
    s.add_argument("--new-claims-only", action="store_true", help="do not load existing evidence (the proposal says so)")
    s.add_argument("--raw-root", help="project root, to resolve SRC:<source_id> captures (as for gate)")
    s = sub.add_parser("audit")
    s.add_argument("campaign")
    s = sub.add_parser("sample")
    s.add_argument("campaigns", nargs="+")
    s.add_argument("--frac", type=float, default=0.1)
    s.add_argument("--seed", type=int, default=0)
    s = sub.add_parser("preflight")
    s.add_argument("params_json", help='{"param": {"definition": "...", "keywords": ["regex"]}}')
    s.add_argument("--corpus")
    s = sub.add_parser("search")
    s.add_argument("campaign")
    s.add_argument("engine")
    s.add_argument("query")
    s.add_argument("--corpus")
    s.add_argument("--index")
    s.add_argument("--params", default="", help="comma-separated parameters this query is for")
    s = sub.add_parser("show")
    s.add_argument("campaign")
    s.add_argument("source_id")
    s.add_argument("pattern")
    s.add_argument("--corpus")
    s = sub.add_parser("note")
    s.add_argument("campaign")
    s.add_argument("--param", required=True)
    s.add_argument("--capture", required=True)
    s.add_argument("--text", required=True)
    s.add_argument("--query", default="")
    s = sub.add_parser("stop")
    s.add_argument("campaign")
    s.add_argument("reason")
    s = sub.add_parser("dispose")
    s.add_argument("campaign")
    s.add_argument("items_jsonl")
    s = sub.add_parser("lint")
    s.add_argument("packets_jsonl")
    s = sub.add_parser("blind")
    s.add_argument("campaign")
    s.add_argument("--params-dir", required=True)
    s.add_argument("--cards-dir", default="docs/evkit/cards", help="definition cards; redacted copies go to <campaign>/verify/cards/")
    s = sub.add_parser("close")
    s.add_argument("campaign")
    s.add_argument("--block", required=True)
    s.add_argument("--yields", required=True)
    s.add_argument("--share-before", type=float, required=True, help="judgement share weighted by value of information, before")
    s.add_argument("--share-after", type=float, required=True)
    s.add_argument("--hours", type=float, required=True)
    from .connectors.theses import add_cli as _theses_cli

    _theses_cli(sub)
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    store = Store(Path(cfg["store"]))

    if a.cmd == "targets":
        y = BlockYield.load(Path(a.yields)) if a.yields else None
        df = select_campaigns(Path(a.gap), y, exclude_blocks=tuple(a.exclude_block), cards_dir=Path(a.cards_dir) if a.cards_dir else None)
        print(df.to_string())
    elif a.cmd == "plan":
        if not Path(a.campaign).is_dir():  # a bare name would file the plan under a wrong campaign key
            raise SystemExit(f"no campaign folder {a.campaign!r}: give the campaign's folder path (e.g. evidence/evkit/campaigns/<c>)")
        body = json.loads(Path(a.plan_json).read_text())
        h = Ledger(Path(a.campaign) / "ledger.jsonl").plan(**body)
        print(h)
    elif a.cmd == "rekey":
        from .ledger import rekey

        led = Ledger(Path(a.campaign) / "ledger.jsonl")
        print(json.dumps(rekey(led.plan_hash, a.from_key, led.campaign_key(), a.reason, led.registry)))
    elif a.cmd == "query":
        # planned is computed exactly as `search` does, never self-declared
        from .research import is_planned

        led = Ledger(Path(a.campaign) / "ledger.jsonl")
        led.query(a.qid, a.engine, a.text, a.n, is_planned(led, a.text), [x.strip() for x in a.params.split(",") if x.strip()])
    elif a.cmd == "result":
        Ledger(Path(a.campaign) / "ledger.jsonl").result(a.qid, a.url, a.title, a.disposition, a.capture, a.note)
    elif a.cmd == "capture":
        if a.manual:
            from .capture import manual_capture

            cap = manual_capture(store, Path(a.manual), a.url, a.note or "manual capture")
        else:
            ua = live_user_agent(cfg)
            f = HttpFetcher(store, ua, Politeness(ua, cfg["default_gap_s"], cfg["host_gaps"]), accept_encoding=cfg.get("accept_encoding"))
            from .unblock import allowed, unblock_capture

            if a.unblock:
                cap = unblock_capture(f, cfg, a.url, a.robots_override)
            elif a.browser:
                from .browser import browser_capture

                robots = f._robots_gate(a.url, "browser", a.robots_override)
                cap = browser_capture(store, a.url, ua, robots, proxy=cfg.get("warcprox"))
            else:
                cap = f.fetch(a.url, robots_override=a.robots_override, retries=1)
            if not a.unblock and not a.no_unblock and refused(store, cap) and allowed(cfg, a.url):
                print(json.dumps({"refused": cap.capture_id, "status": cap.http_status, "fallback": "unblock"}))
                cap = unblock_capture(f, cfg, a.url, a.robots_override)
        print(
            json.dumps(
                {
                    "capture_id": cap.capture_id,
                    "status": cap.http_status,
                    "bytes": cap.payload_bytes,
                    "content_type": cap.content_type,
                    "robots": cap.robots,
                    "tier": cap.tier,
                }
            )
        )
        if a.campaign:
            if not a.query:
                raise SystemExit("--campaign needs --query (the logged query that found this document)")
            Ledger(Path(a.campaign) / "ledger.jsonl").result(a.query, cap.url_as_given or cap.url, "", "captured", cap.capture_id, f"tier {cap.tier}")
    elif a.cmd == "verdict":
        import os

        v = json.loads(Path(a.verdict_json).read_text())
        vv = Verdict(**{k: x for k, x in v.items() if k != "sig"})  # validate before writing
        # the mapping is checked now by the rule propose applies (mapped_bounds -> claims.safe_eval: unit factors
        # only, every input used), so a verdict ingest would refuse is refused here, with the same message
        raw = next((r for r in jl_read(Path(a.campaign) / "packets.jsonl") if packet_sha(r) == vv.packet_sha), None)
        if raw is None:  # a verdict must name a filed packet
            raise SystemExit(f"verdict refused: packet_sha {vv.packet_sha} is not a packet of {a.campaign}")
        try:
            if vv.status == "accepted":
                mapped_bounds(raw, vv)
            elif vv.mapping_expr:
                from .claims import safe_eval

                safe_eval(vv.mapping_expr, {"x": 1.0})
        except Exception as exc:  # noqa: BLE001  as propose: any failure (SyntaxError, ZeroDivisionError) refuses, writes nothing
            raise SystemExit(f"verdict refused: {type(exc).__name__ + ': ' if not isinstance(exc, ValueError) else ''}{exc}") from None
        key = os.environ.get(VERDICT_KEY_ENV, "")
        if key:
            v["sig"] = verdict_sig(v, key)
        vdir = Path(a.campaign) / "verify"
        vdir.mkdir(exist_ok=True)
        # propose keeps the last verdict per packet, so a later verdict replaces an earlier one; the ledger
        # records the replacement (naming each replaced line) before the new line is appended, and the earlier lines are kept
        earlier = [(i, r) for i, r in enumerate(jl_read(vdir / "verdicts.jsonl"), 1) if r.get("packet_sha") == v["packet_sha"]]
        if earlier:
            summary = lambda n, r: {"line": n, "line_sha": resolution_sha(r), **{k: r.get(k) for k in VERDICT_SUMMARY}}  # noqa: E731
            Ledger(Path(a.campaign) / "ledger.jsonl").supersede(
                "verdict", v["packet_id"], v["packet_sha"], [summary(n, r) for n, r in earlier], summary(len(jl_read(vdir / "verdicts.jsonl")) + 1, v)
            )
            print(
                f"supersedes {len(earlier)} earlier verdict(s) of {v['packet_id']} (line(s) "
                f"{', '.join(str(n) for n, _ in earlier)} of verify/verdicts.jsonl, kept); recorded in the ledger"
            )
        jl_append(vdir / "verdicts.jsonl", v)
        print("recorded" + (" (signed)" if key else " (unsigned: set EVKIT_VERIFIER_KEY in the verifier's environment only)"))
    elif a.cmd == "resolve":
        rec = cmd_resolve(
            Path(a.campaign),
            a.packet_hash,
            a.status,
            a.grade,
            a.by,
            a.reason,
            a.mapping_expr,
            a.mapped_low,
            a.mapped_high,
            a.refiles,
            a.primary,
            a.source_title,
            a.source_date,
            a.independence_key,
            a.kind,
        )
        print(json.dumps(rec, ensure_ascii=False))
    elif a.cmd == "record-resolutions":
        for rec in cmd_record_resolutions(Path(a.campaign), a.reason):
            print("recorded", rec["packet_id"], rec["packet_sha"])
    elif a.cmd == "import-warc":
        # an imported WARC's origin is not something evkit observed: every capture from it is tier "import" and
        # flagged like a manual capture, whatever --tier says
        for c in captures_from_warc(store, Path(a.warc), "import", f"{a.tool} (declared tier {a.tier})"):
            print(c.capture_id, c.http_status, c.url)
    elif a.cmd == "gate":
        cmd_gate(Path(a.campaign), store, a.raw_root, a.regate)
    elif a.cmd == "propose":
        tables = None if a.new_claims_only else Path(a.tables) if a.tables else cfg.get("evidence_tables")
        cmd_propose(Path(a.campaign), store, Path(a.params_dir), a.raw_root, Path(tables) if tables else None)
    elif a.cmd == "preflight":
        from .research import preflight

        for pf in preflight(
            json.loads(Path(a.params_json).read_text()), Path(a.corpus) if a.corpus else None, [Path(d) for d in cfg["data_corpus"]], Path(cfg["base"])
        ):
            print(json.dumps(pf, ensure_ascii=False))
    elif a.cmd == "search" and a.engine in ("cnki", "wanfang"):
        from .connectors.theses import cli_search

        return cli_search(Path(a.campaign), a.engine, a.query, [x.strip() for x in a.params.split(",") if x.strip()], cfg, store)
    elif a.cmd == "theses":
        from .connectors.theses import dispatch

        return dispatch(a, cfg, store)
    elif a.cmd == "search":
        from .research import search

        data = [Path(a.corpus)] if a.engine == "data" and a.corpus else [Path(d) for d in cfg["data_corpus"]]
        for hit in search(
            Path(a.campaign),
            a.engine,
            a.query,
            Path(a.corpus) if a.corpus and a.engine != "data" else None,
            Path(a.index) if a.index else None,
            params=[x.strip() for x in a.params.split(",") if x.strip()],
            user_agent="" if a.engine in ("corpus", "data") else live_user_agent(cfg),
            data_roots=data,
            data_base=Path(cfg["base"]),
        ):
            print(json.dumps({k: hit[k] for k in ("query_id", "source_id", "matches", "url", "title", "path", "snippets") if k in hit}, ensure_ascii=False))
    elif a.cmd == "show":
        from .research import show

        for i, passage in enumerate(
            show(
                Path(a.campaign),
                a.source_id,
                a.pattern,
                Path(a.corpus) if a.corpus else None,
                data_roots=[Path(d) for d in cfg["data_corpus"]],
                data_base=Path(cfg["base"]),
            )
        ):
            print(f"--- passage {i + 1}\n{passage}")
    elif a.cmd == "note":
        Ledger(Path(a.campaign) / "ledger.jsonl").note(a.param, a.capture, a.text, a.query)
    elif a.cmd == "stop":
        Ledger(Path(a.campaign) / "ledger.jsonl").stop(a.reason)
    elif a.cmd == "dispose":
        from .research import disposition_batch

        disposition_batch(Path(a.campaign), jl_read(Path(a.items_jsonl)))
    elif a.cmd == "lint":
        from .research import lint

        bad = 0
        for p in jl_read(Path(a.packets_jsonl)):
            probs = lint(p)
            bad += bool(probs)
            print(("OK   " if not probs else "FIX  ") + p.get("packet_id", "?"), "; ".join(probs))
        return 1 if bad else 0
    elif a.cmd == "blind":
        pt = param_table(Path(a.params_dir))
        cur = current_values(pt)
        print(write_blind(Path(a.campaign), cur))
        if a.cards_dir and Path(a.cards_dir).is_dir():
            from .blind import write_cards

            done, missing = write_cards(Path(a.campaign), Path(a.cards_dir), cur)
            print("redacted cards:", ", ".join(done) or "none")
            if missing:
                print("no card (the verifier gets none):", ", ".join(missing))
    elif a.cmd == "close":
        y = BlockYield.load(Path(a.yields))
        y.record(a.block, (a.share_before - a.share_after) / max(a.hours, 0.1))
        y.save(Path(a.yields))
        Ledger(Path(a.campaign) / "ledger.jsonl").stop(f"closed: judgement share {a.share_before} -> {a.share_after} in {a.hours} h")
    elif a.cmd == "sample":
        # docs/evkit/DESIGN.md 3.7: a random share of ACCEPTED claims across campaigns, for re-verification by a fresh agent
        import random

        acc = []
        for c in a.campaigns:
            for v in jl_read(Path(c) / "verify" / "verdicts.jsonl"):
                if v.get("status") == "accepted":
                    acc.append({"campaign": c, "packet_id": v["packet_id"], "packet_sha": v.get("packet_sha")})
        rng = random.Random(a.seed)
        k = max(1, round(len(acc) * a.frac)) if acc else 0
        for x in rng.sample(acc, k):
            print(json.dumps(x))
    elif a.cmd == "audit":
        print(json.dumps(Ledger(Path(a.campaign) / "ledger.jsonl").audit(), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
