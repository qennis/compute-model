"""The search ledger: an append-only record of how evidence was looked for, not only what was found.

Why: a hill-climb that searches until a range narrows will find narrowing evidence. The defence is to pre-register
the search and log every result, including the ones that widen or contradict, so the selection can be audited.

Records (JSON lines, one file per parameter campaign, never rewritten):
  plan      - written BEFORE any query runs: parameter, current range, what evidence would narrow / widen it,
              the queries and source classes to try, the stopping rule. Hashed; the hash is quoted by every later record.
  query     - each query issued: engine/connector, text, time, number of results
  result    - each result looked at: url, title, disposition (captured | irrelevant | duplicate | blocked | paywalled |
              not-a-source), and if captured, the capture_id
  packet    - each claim packet filed, with its gate result and direction (narrows / widens / shifts / confirms)
  resolution - a person's resolution of a needs-human verdict (evkit resolve), with the hash of its resolutions.jsonl line
  note      - context that is not a claim (a mechanism, a definition hint); never moves a range
  supersede - a later verdict or resolution replacing earlier ones for the same packet (the earlier lines are kept)
  stop      - why the campaign stopped (budget, saturation: N consecutive queries with no new source, or the plan's rule)
Audit metrics computed from the ledger (Ledger.audit): queries (and unplanned ones), results seen and captured, packets by
direction, whether widening packets were filed at the rate widening results were seen, queries per packet, zero-hit queries
per parameter, and the pre-registration check.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path


def default_registry() -> Path:
    """EVKIT_PLAN_REGISTRY (in MATCH: the tracked evidence/evkit/plans.jsonl, set from evkit.toml), else ~/.evkit/plans.jsonl.
    Read when used, not at import, so that the configuration can set it."""
    return Path(os.environ.get("EVKIT_PLAN_REGISTRY", str(Path.home() / ".evkit" / "plans.jsonl")))


def registry_lookup(plan_hash: str, registry: Path | None = None, campaign: str | None = None) -> dict | None:
    """The plan registry lives outside every campaign directory (commit it, or copy it off the machine): a plan that is
    not in it, or was registered after the campaign's first query, was not pre-registered."""
    registry = Path(registry) if registry else default_registry()
    if not registry.exists():
        return None
    rows = [json.loads(line) for line in registry.read_text().splitlines() if line.strip()]
    regs = [r for r in rows if r.get("type", "plan") == "plan"]
    for r in regs:
        if r["plan_hash"] == plan_hash and (campaign is None or r["campaign"] == campaign):
            return r
    # a re-key (appended, never edited): an existing registration filed under a wrong campaign key (a bare name resolved against
    # the working directory) points to the right one. The registration keeps its own time; the re-key records its own and why.
    if campaign is not None:
        for k in (r for r in rows if r.get("type") == "rekey" and r["plan_hash"] == plan_hash and r["to"] == campaign):
            orig = next((r for r in regs if r["plan_hash"] == plan_hash and r["campaign"] == k["from"]), None)
            if orig is not None:
                return {**orig, "campaign": campaign, "rekeyed": {"from": k["from"], "t": k["t"], "reason": k["reason"]}}
    return None


def rekey(plan_hash: str, old: str, new: str, reason: str, registry: Path | None = None) -> dict:
    """Append a re-key of an existing registration from campaign key `old` to `new` (once per plan; never a new registration)."""
    registry = Path(registry) if registry else default_registry()
    rows = [json.loads(line) for line in registry.read_text().splitlines() if line.strip()] if registry.exists() else []
    if not any(r.get("type", "plan") == "plan" and r["plan_hash"] == plan_hash and r["campaign"] == old for r in rows):
        raise ValueError(f"no registration of plan {plan_hash} under campaign key {old!r}")
    if any(r.get("type") == "rekey" and r["plan_hash"] == plan_hash for r in rows):
        raise ValueError(f"plan {plan_hash} was re-keyed already")
    if not reason.strip():
        raise ValueError("a re-key needs its reason")
    rec = {"type": "rekey", "plan_hash": plan_hash, "from": old, "to": new, "t": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "reason": reason}
    with open(registry, "a") as f:
        f.write(json.dumps(rec) + "\n")
    return rec


class Ledger:
    """A campaign's append-only JSON-lines ledger, tied to its registered plan."""

    def __init__(self, path: Path, registry: Path | None = None):
        self.registry = Path(registry) if registry else default_registry()
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.plan_hash = self._existing_plan_hash()

    def campaign_key(self) -> str:
        """The campaign's directory relative to the registry's: the same in every checkout of the repository (MATCH tracks the
        registry), and no machine's absolute path in a committed file."""
        return os.path.relpath(self.path.parent.resolve(), self.registry.resolve().parent)

    def _existing_plan_hash(self) -> str:
        if not self.path.exists():
            return ""
        for line in self.path.read_text().splitlines():
            r = json.loads(line)
            if r["type"] == "plan":
                return r["plan_hash"]
        return ""

    def _append(self, rec: dict) -> dict:
        rec = {"t": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), **rec}
        if rec["type"] != "plan":
            if not self.plan_hash:
                raise RuntimeError("no plan registered: write the plan before any query (pre-registration)")
            rec["plan_hash"] = self.plan_hash
        with open(self.path, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec

    def plan(
        self,
        parameter: str,
        current: dict,
        narrows_if: str,
        widens_if: str,
        queries: list[str],
        source_classes: list[str],
        stop_rule: str,
        point_margins: dict[str, float] | None = None,
    ) -> str:
        """point_margins: for each parameter where point evidence is expected, the relative half-width the range rule
        will put around a point - fixed here, before any evidence is seen (a margin chosen at propose time would be a
        post-hoc narrowing knob)."""
        for k, m in (point_margins or {}).items():
            if not 0 < float(m) < 1:
                raise ValueError(f"point margin for {k} must be between 0 and 1")
        if self.plan_hash:
            raise RuntimeError("plan already registered for this campaign; start a new campaign file to change it")
        if not [x for x in str(parameter).replace(";", ",").split(",") if x.strip()]:
            raise ValueError("a plan must name its parameters")
        # queries: "engine: text" strings or {"engine", "text"} objects; stored as strings (anything else is refused here,
        # not later in search, when the plan can no longer be changed)
        norm_q = []
        for q in queries:
            if isinstance(q, dict) and {"engine", "text"} <= set(q):
                norm_q.append(f"{q['engine']}: {q['text']}")
            elif isinstance(q, str) and ":" in q:
                norm_q.append(q)
            else:
                raise ValueError(f"plan query must be 'engine: text' or {{'engine','text'}}: {q!r}")
        queries = norm_q
        body = {
            "parameter": parameter,
            "current": current,
            "narrows_if": narrows_if,
            "widens_if": widens_if,
            "queries": queries,
            "source_classes": source_classes,
            "stop_rule": stop_rule,
            "point_margins": point_margins or {},
        }
        h = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:16]
        rec = self._append({"type": "plan", "plan_hash": h, **body})
        self.plan_hash = h
        self.registry.parent.mkdir(parents=True, exist_ok=True)
        with open(self.registry, "a") as f:
            f.write(json.dumps({"plan_hash": h, "campaign": self.campaign_key(), "t": rec["t"], "parameter": parameter}) + "\n")
        return h

    def preregistered(self) -> str:
        """'' if the plan record hashes to its stated hash, that hash is in the external registry FOR THIS campaign, and
        it was registered no later than the first query (so a copied hash does not pass)."""
        plan = next((r for r in self.records() if r["type"] == "plan"), None)
        if not plan:
            return "no plan"
        body = {k: plan.get(k) for k in ("parameter", "current", "narrows_if", "widens_if", "queries", "source_classes", "stop_rule", "point_margins")}
        if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:16] != plan["plan_hash"]:
            return "the plan record does not hash to its plan_hash (edited or forged)"
        reg = registry_lookup(self.plan_hash, self.registry, self.campaign_key())
        if not reg:
            return "plan is not in the external plan registry for this campaign"
        first_q = next((r["t"] for r in self.records() if r["type"] == "query"), None)
        if first_q and reg["t"] > first_q:
            return "plan was registered after the first query"
        return ""

    def query(self, qid: str, engine: str, text: str, n_results: int, planned: bool, params: list[str] | None = None) -> dict:
        """params: the parameters this query was for, so a zero-hit search is a recorded negative result for them."""
        return self._append(
            {"type": "query", "query_id": qid, "engine": engine, "text": text, "n_results": n_results, "planned": planned, "params": params or []}
        )

    def result(self, qid: str, url: str, title: str, disposition: str, capture_id: str = "", note: str = "", direction_seen: str = "") -> dict:
        """direction_seen: for a document opened and judged relevant, which way its evidence points (narrows / widens /
        shifts / confirms / unclear), recorded whether or not a packet is filed - the audit compares it with what was
        filed (DESIGN 3.7)."""
        assert direction_seen in ("", "narrows", "widens", "shifts", "confirms", "unclear", "none")
        assert disposition in ("seen", "captured", "pending-capture", "irrelevant", "duplicate", "blocked", "paywalled", "not-a-source")
        return self._append(
            {
                "type": "result",
                "query_id": qid,
                "url": url,
                "title": title,
                "disposition": disposition,
                "capture_id": capture_id,
                "note": note,
                "direction_seen": direction_seen,
            }
        )

    def packet(self, packet_id: str, capture_id: str, direction: str, gate_passed: bool, gate: dict, packet_sha: str = "") -> dict:
        return self._append(
            {
                "type": "packet",
                "packet_id": packet_id,
                "packet_sha": packet_sha,
                "capture_id": capture_id,
                "direction": direction,
                "gate_passed": gate_passed,
                "gate": gate,
            }
        )

    def note(self, param: str, capture_id: str, text: str, query_id: str = "") -> dict:
        """Relevant context that cannot be a claim packet (no number that maps, a mechanism, a definition hint).
        Notes feed definition cards and the verifier; they never move a range."""
        return self._append({"type": "note", "parameter": param, "capture_id": capture_id, "text": text, "query_id": query_id})

    def resolution(
        self,
        packet_id: str,
        packet_sha: str,
        resolution_sha: str,
        status: str,
        grade: str,
        by: str,
        reason: str,
        answers_verdict: str,
        refiles: str = "",
        backfilled: str = "",
    ) -> dict:
        """A person's resolution of a needs-human verdict (evkit resolve; D-HC-23): the ledger records it with the hash of its
        line in verify/resolutions.jsonl, so propose reads a resolution only if the ledger has it unchanged, and refuses a second one
        for the same packet. backfilled: why the record was written after the resolution (a resolution made before the ledger
        recorded them)."""
        if any(r["type"] == "resolution" and r.get("packet_sha") == packet_sha for r in self.records()):
            raise ValueError(f"packet {packet_sha} already has a resolution in the ledger (one per packet)")
        rec = {
            "type": "resolution",
            "packet_id": packet_id,
            "packet_sha": packet_sha,
            "resolution_sha": resolution_sha,
            "status": status,
            "grade": grade,
            "by": by,
            "reason": reason,
            "answers_verdict": answers_verdict,
            "refiles": refiles,
        }
        if backfilled:
            rec["backfilled"] = backfilled
        return self._append(rec)

    def supersede(self, what: str, packet_id: str, packet_sha: str, replaced: list[dict], new: dict) -> dict:
        """A later record that replaces earlier ones for the same packet (propose keeps the last verdict per packet, so a
        second verdict must not replace the first silently). replaced: one entry per earlier record (its line
        number in its file, the hash of the line, its status / grade / mapping); new: the same for the replacing record. The
        earlier lines stay where they are: the file and the ledger are append-only."""
        return self._append({"type": "supersede", "what": what, "packet_id": packet_id, "packet_sha": packet_sha, "replaced": replaced, "new": new})

    def stop(self, reason: str) -> dict:
        return self._append({"type": "stop", "reason": reason})

    def records(self) -> list[dict]:
        return [json.loads(x) for x in self.path.read_text().splitlines()] if self.path.exists() else []

    def audit(self) -> dict:
        r = self.records()
        q = [x for x in r if x["type"] == "query"]
        res = [x for x in r if x["type"] == "result"]
        pk = list({x["packet_id"]: x for x in r if x["type"] == "packet"}.values())  # latest gate result per packet
        seen_dirs: dict[str, int] = {}
        for x in res:
            if x.get("direction_seen"):
                seen_dirs[x["direction_seen"]] = seen_dirs.get(x["direction_seen"], 0) + 1
        dirs: dict[str, int] = {}
        for x in pk:
            dirs[x["direction"]] = dirs.get(x["direction"], 0) + 1
        return {
            "queries": len(q),
            "unplanned_queries": sum(not x["planned"] for x in q),
            "results": len(res),
            "seen": sum(x["disposition"] == "seen" for x in res),
            # unique captures (one capture logged under several queries is one), beside the result count; only results
            # whose disposition is "captured" (seen, irrelevant and blocked results carry ids too)
            "captured": len({x["capture_id"] for x in res if x["disposition"] == "captured" and x.get("capture_id")}),
            "captured_results": sum(x["disposition"] == "captured" for x in res),
            "packets": len(pk),
            "packets_passed": sum(x["gate_passed"] for x in pk),
            "by_direction": dirs,
            "queries_per_packet": round(len(q) / len(pk), 2) if pk else None,
            "direction_seen": seen_dirs,
            "widen_filed_vs_seen": (round(dirs.get("widens", 0) / seen_dirs["widens"], 2) if seen_dirs.get("widens") else None),
            "preregistered": self.preregistered() or "yes",
            "zero_hit_queries_by_param": self._zero_hits(q),
            "notes": sum(x["type"] == "note" for x in r),
        }

    @staticmethod
    def _zero_hits(queries: list[dict]) -> dict:
        out: dict[str, int] = {}
        for x in queries:
            if x.get("n_results") == 0:
                for p in x.get("params") or ["(unspecified)"]:
                    out[p] = out.get(p, 0) + 1
        return out
