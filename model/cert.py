"""Certification as a reported scenario (phase 8b, section 2; research/Q8/model_handoff.md section 1).

Which limb of S. 4281 sec. 3(c)(2) is filed for an ally is an executive choice the text does not settle, with no base rate, so it is a
switch, reported side by side and never drawn. `model.cert_scenario` gives one scenario per allied supplier country:

    cert_scenario: {NL: C-B-fast, JP: C-B-fast, rest: as_NL}

(a single string sets every ally; `rest` covers the other allied supplier countries the model carries, KR and SG on the HBM bonders,
and `as_NL` makes them follow NL). A scenario's own key `cert_scenario` (every ally) or `cert_scenario:<lever>` overrides the config, so
one ensemble can carry every scenario on the same draws (phase6.cert_report). The scenarios, as the existing machinery of
china.simulate carries them for an allied lever L (the US-tool layer, 3(c)(1), is the US lever and is on in all five):

- C-A: (A) filed. The ally's own controls only (from its own measure, lag:L = ally.cert_q), no US backstop:
  no imposed window before certification (the late_cert keys impose_q:L and deadline_q:L are dropped: (c)(3) binds only after a (B)
  filing) and no US reimposition after the ally eases (reimpose_*:L dropped: (e)(2) follows only an (e)(1) termination or
  modification, so it cannot reach an (A)-certified ally; Q8-R1-099). Its leakage is model.ca_layer's (D-HC-02): own
  (default): the ally keeps its present case-by-case licensing with no policy of denial (the broad reading of "same practical effect",
  counsel Q1), so leak:L reads C-A's own row (CA_LEAK: ally.leakage_ca.NL, .JP; KR and SG follow NL) with no run-off
  (leak_decay_q:L and leak_window_q:L None: B17-034, under licensing the leakage did not run off in eight quarters); mirror (variant
  ca_mirror): the certified mirror rows the scenario carries (ally.leakage.<L>, a mirror of the US rules with a policy
  of denial, running off by model.leak_runoff: after leak_window_q, or with leak_decay_q).
- C-B-fast: (B) filed. The (c)(3) rules on the ally's items, imposed by the United States (imposed:L: the imposed leakage, leak +
  leak_extra x (1 - leak)), from cert.rule_q.fast + t.apa_overlay quarters after the US cut (day 150; the prompt-issuance reading's
  part of t.allied_rule); nothing on the ally's items before (the late_cert keys dropped).
- C-B-slow: as C-B-fast from cert.rule_q.slow + t.apa_overlay (the no-date reading's part of t.allied_rule).
- C-B-partial: as C-B from t.allied_rule + t.apa_overlay (either reading), then (e)(1) "modify": from cert.modify_q quarters after the
  rule the share cert.modify_relief of the lever's cut, goods and servicing, is given back (the ally easing machinery, ease_*:L, with
  no draw: it always happens in this scenario). A scenario that has its own easing for L (the allies' folds) keeps it and gets no
  modification.
- C-none: nothing filed. No allied layer: the lever is off (L: 0), as in M-noNL.
- legacy (variant cert_legacy; phase 8's rule): the scenario's keys as written: the ally certified (aligned) at lag:L, imposed from the
  deadline until then under model.late_cert.

The switch acts on the mirror family only: a lever L that is on and carries `leak:L`. It leaves a lever alone where the scenario fixes
its route itself (`imposed:L`, the ally lens) or names it in `cert_fixed` (a comma list). Every value it reads is a parameter row.

model.kr_sg_imposed (phase 8 question 1): equal (default): the Korean and Singaporean levers have no
imposed-extra row, so imposed and certified leakage are equal for them; jp_copy: they read ally.imposed_extra.KR and .SG, copies of
ally.imposed_extra.JP.

model.resist (D-HC-49): bill (default), Japanese ArF photoresist to covered facilities is an "applicable
item" under the same filing as Japan's tools (S. 4281 3(c)(3)(C), 3(g)(3); SA 6691 6040(b)(3)(A)):
a mirror scenario with Japan's lever on and no JPX key of its own gets JPX with every one of Japan's keys (`follow`), so resist takes
Japan's certification route, timing, leakage, folds and easing. companion (variant resist_companion): resist only in
the companion scenarios that set JPX themselves.

model.leak_rows (block LU): value (default) or units, the basis on which the rows read from the Dutch
1980i licensing record (China-reported Dutch-origin lithography imports after the licence requirement of 7 Sep 2024) are set. units
reads <row>.leak_units in place of each such row: C-A's own NL row (ally.leakage_ca.NL, which KR and SG follow) and the C-B floor
row below. Japan's C-A row is not from that record and is read as it is.

model.imposed_leak_floor (block LU; ADJ-06): off (default) or on. on: on the C-B
route (imposed:L set by this switch), the case where the ally licenses case by case under the US-required rule, as the Netherlands has
licensed the 1980i since September 2024: once the grandfather window has run off, the share of the lever's cut that still reaches
China does not fall below the lever's floor row (china.simulate's floored: at least floor x (1 - the window's share of the step), in
the imposed steps; inside the window the imposed leak governs as before). Rows (FLOOR_ROWS): NL ally.leak_floor_cb.NL (the 1980i
record), JP ally.leak_floor_cb.JP (Japan's own record, as ally.leakage_ca.JP), KR and SG a copy of NL's (as CA_LEAK). JPX (resist)
gets no floor: under ally_leak_scope part it is a part and takes the class row. imposed_leak_floor_scope: all (default) every lever
above, NL the Dutch lever only. imposed_leak_floor_cover: tools (default), the floor reaches tool deliveries only (parts and servicing
keep their class rows under ally_leak_scope part); all, parts and servicing too, floored from the lever's start (they have no window
under that scope): Dutch-style licensing of everything (B17-031-g1), the C-B analogue of C-A's own row. off: no key is set.

`allied_layer(cfg, ally, c_A)` is the interface the servicing reach (block SVC) reads to pick its allied-tool column.
"""

from __future__ import annotations

SCENARIOS = ("C-A", "C-B-fast", "C-B-slow", "C-B-partial", "C-none")
LEGACY = "legacy"
BOUNDING = ("C-B-fast", "C-A")  # model_handoff.md section 1: the two bounding cases if the model needs a single run
ALLIES = ("NL", "JP", "KR", "SG", "JPX")  # the allied levers the switch acts on (JPX, Japanese resist, follows JP: FOLLOW)
FOLLOW = {"JPX": "JP"}  # a lever whose certification scenario is another's (model.resist bill)
REST = ("KR", "SG")  # the rest of the allies (3(g)(2): any non-concern country producing covered SME)
RULE_Q = {"C-B-fast": "cert.rule_q.fast", "C-B-slow": "cert.rule_q.slow", "C-B-partial": "t.allied_rule"}  # quarters after day 150
APA = "t.apa_overlay"  # added to every (c)(3) rule's date: the APA overlay (contested: counsel Q6)
# model.bill_text (D-HC-50, block NDA): a text with its own dates. SA 6691 sec. 6040 makes the (c)(2) rules due with the certification
# (+30-day deferral, 90-day waiver), so C-B-fast and C-B-partial read its own row; C-B-slow (S. 4281's no-date reading) is late issuance
# under it; (h) applies ECRA 1762, so no APA overlay. A text not listed reads S. 4281's rows.
RULE_Q_TEXT = {"SA6691": {"C-B-fast": "cert.rule_q.fast.SA6691", "C-B-partial": "cert.rule_q.fast.SA6691", "C-B-slow": "cert.rule_q.slow"}}
APA_TEXT = {"SA6691": "t.apa_overlay.SA6691"}
CA_LEAK = {
    "NL": "ally.leakage_ca.NL",
    "JP": "ally.leakage_ca.JP",
    "KR": "ally.leakage_ca.NL",
    "SG": "ally.leakage_ca.NL",
    "JPX": "ally.leakage_ca.JP",
}  # C-A own
FLOOR_ROWS = {
    "NL": "ally.leak_floor_cb.NL",
    "JP": "ally.leak_floor_cb.JP",
    "KR": "ally.leak_floor_cb.NL",
    "SG": "ally.leak_floor_cb.NL",
}  # model.imposed_leak_floor (block LU): KR and SG copy NL's row, as CA_LEAK does
UNITS_ROWS = ("ally.leakage_ca.NL", "ally.leak_floor_cb.NL")  # model.leak_rows units: the 1980i record's rows, read as <row>.leak_units
LAYER = {"C-A": "C-A", "C-B-fast": "C-B", "C-B-slow": "C-B", "C-B-partial": "C-B", "C-none": "C-none", LEGACY: LEGACY}


def rule_rows(cfg, s) -> str:
    """The (c)(3) (S. 4281) or (c)(2) (SA 6691) rules' date for C-B scenario s under model.bill_text: '<rule row>+<APA row>'."""
    text = cfg["model"].get("bill_text", "S4281")
    return f"{RULE_Q_TEXT.get(text, RULE_Q)[s]}+{APA_TEXT.get(text, APA)}"


def setting(cfg) -> dict:
    """model.cert_scenario as a mapping {NL, JP, rest}; legacy where the config has no switch (the backtests, older configs)."""
    s = cfg["model"].get("cert_scenario", LEGACY)
    if isinstance(s, str):
        return {"NL": s, "JP": s, "rest": s}
    return {"NL": s.get("NL", LEGACY), "JP": s.get("JP", LEGACY), "rest": s.get("rest", "as_NL")}


def scenario_of(cfg, ally, c_A=None) -> str:
    """The certification scenario for an ally ("NL", "JP", "KR", "SG"): the scenario's own key, else the config's."""
    c_A = c_A or {}
    if ally in FOLLOW and f"cert_scenario:{ally}" not in c_A:
        return scenario_of(cfg, FOLLOW[ally], c_A)
    if f"cert_scenario:{ally}" in c_A:
        s = c_A[f"cert_scenario:{ally}"]
    elif "cert_scenario" in c_A:
        s = c_A["cert_scenario"]
    else:
        m = setting(cfg)
        s = m[ally] if ally in ("NL", "JP") else m["rest"]
        if s == "as_NL":
            s = m["NL"]
    if s not in SCENARIOS and s != LEGACY:
        raise ValueError(f"model.cert_scenario: {ally}: unknown scenario {s!r} (one of {', '.join(SCENARIOS)}, as_NL for rest, or {LEGACY})")
    return s


def allied_layer(cfg, ally, c_A=None) -> dict:
    """Which legal layer applies to the ally's tools: layer "C-B" (the (c)(3) rules after a (B) filing), "C-A" (the ally's own
    controls), "C-none" (none) or "legacy" (phase 8's rule: certified aligned, imposed from the deadline until then); rule_q, when the
    (c)(3) layer takes effect, as the scenario key lag:<lever> gives it (parameter rows summed: quarters after the US cut; None outside
    C-B); partial, whether it is later scaled back by an (e)(1) modification (C-B-partial; the modification already scales the lever's
    servicing cut, ease_service); scenario, the scenario's name."""
    s = scenario_of(cfg, ally, c_A)
    return {"scenario": s, "layer": LAYER[s], "rule_q": rule_rows(cfg, s) if s in RULE_Q else None, "partial": s == "C-B-partial"}


def ca_layer(cfg) -> str:
    """model.ca_layer: own (C-A reads its own rows) or mirror (the certified mirror rows); mirror where the config has no key (configs
    written before the setting, which ran the mirror rows)."""
    s = cfg["model"].get("ca_layer", "mirror")
    if s not in ("own", "mirror"):
        raise ValueError(f"model.ca_layer: unknown setting {s!r} (own or mirror)")
    return s


def leak_rows(cfg) -> str:
    """model.leak_rows: value (default) or units (block LU)."""
    s = cfg["model"].get("leak_rows", "value")
    if s not in ("value", "units"):
        raise ValueError(f"model.leak_rows: unknown setting {s!r} (value or units)")
    return s


def row_of(cfg, row: str) -> str:
    """A row as model.leak_rows reads it: <row>.leak_units under units for the rows set on the 1980i record, else the row."""
    return f"{row}.leak_units" if row in UNITS_ROWS and leak_rows(cfg) == "units" else row


def floor_setting(cfg) -> str:
    """model.imposed_leak_floor as a string (YAML reads a bare off / on as a boolean)."""
    s = cfg["model"].get("imposed_leak_floor", "off")
    return ("on" if s else "off") if isinstance(s, bool) else s


def leak_floor(cfg, lever) -> str | None:
    """model.imposed_leak_floor (block LU): the floor row a C-B lever reads, or None (off, outside the scope, or no row: JPX)."""
    s = floor_setting(cfg)
    if s not in ("off", "on"):
        raise ValueError(f"model.imposed_leak_floor: unknown setting {s!r} (off or on)")
    scope = cfg["model"].get("imposed_leak_floor_scope", "all")
    if scope not in ("all", "NL"):
        raise ValueError(f"model.imposed_leak_floor_scope: unknown setting {scope!r} (all or NL)")
    if s == "off" or lever not in FLOOR_ROWS or (scope == "NL" and lever != "NL"):
        return None
    return row_of(cfg, FLOOR_ROWS[lever])


def floor_cover(cfg) -> str:
    """model.imposed_leak_floor_cover: tools (default) or all (block LU)."""
    s = cfg["model"].get("imposed_leak_floor_cover", "tools")
    if s not in ("tools", "all"):
        raise ValueError(f"model.imposed_leak_floor_cover: unknown setting {s!r} (tools or all)")
    return s


def _switched(c_A, lever):
    fixed = [x for x in str(c_A.get("cert_fixed", "")).split(",") if x]
    return bool(c_A.get(lever)) and f"leak:{lever}" in c_A and not c_A.get(f"imposed:{lever}") and lever not in fixed


def resist(cfg) -> str:
    """model.resist: bill or companion; companion where the config has no key (configs written before D-HC-49)."""
    s = cfg["model"].get("resist", "companion")
    if s not in ("bill", "companion"):
        raise ValueError(f"model.resist: unknown setting {s!r} (bill or companion)")
    return s


def follow(c_A, cfg):
    """model.resist bill: a mirror scenario (Japan's lever on, with leak:JP) that has no JPX key of its own carries JPX as a copy of
    Japan's lever and every key of it (<key>:JP -> <key>:JPX; cert_fixed naming JP names JPX too). Returns c_A itself otherwise."""
    if resist(cfg) != "bill" or "JPX" in c_A or not c_A.get("JP") or "leak:JP" not in c_A:
        return c_A
    out = dict(c_A)
    for k, v in c_A.items():
        if isinstance(k, str) and k.endswith(":JP"):
            out[k[:-3] + ":JPX"] = v
    out["JPX"] = c_A["JP"]
    fixed = [x for x in str(c_A.get("cert_fixed", "")).split(",") if x]
    if "JP" in fixed:
        out["cert_fixed"] = ",".join(fixed + ["JPX"])
    return out


def apply(c_A, cfg):
    """The scenario's keys under the certification switch (and model.kr_sg_imposed, model.resist), for china.simulate and
    bchina.simulate alike. Returns c_A itself where nothing changes (legacy and the default kr_sg_imposed)."""
    c_A = follow(c_A, cfg)
    out = None
    if cfg["model"].get("kr_sg_imposed", "equal") == "jp_copy":
        for L in REST:
            if f"leak:{L}" in c_A and f"leak_extra:{L}" not in c_A:
                out = dict(c_A) if out is None else out
                out[f"leak_extra:{L}"] = f"ally.imposed_extra.{L}"
    src = c_A if out is None else out
    for L in ALLIES:
        if not _switched(src, L) or (L in FOLLOW and resist(cfg) != "bill"):  # the companions' JPX keeps its own keys
            continue
        s = scenario_of(cfg, L, src)
        if s == LEGACY:
            continue
        out = dict(src) if out is None else out
        for k in (f"impose_q:{L}", f"deadline_q:{L}"):
            out.pop(k, None)
        if s == "C-A":  # (e)(2) reimposition follows only an (e)(1) termination or modification: none after (A)
            for k in (f"reimpose_q:{L}", f"reimpose_u:{L}", f"reimpose_prob:{L}"):
                out.pop(k, None)
            if ca_layer(cfg) == "own":  # case-by-case licensing kept: C-A's own leakage, no run-off
                out[f"leak:{L}"] = row_of(cfg, CA_LEAK[L])
                out[f"leak_decay_q:{L}"] = None
                out[f"leak_window_q:{L}"] = None  # model.leak_runoff step (D-HC-13): no window either
        if s == "C-none":
            out[L] = 0
        elif s != "C-A":
            out[f"imposed:{L}"] = True
            out[f"lag:{L}"] = rule_rows(cfg, s)
            if leak_floor(cfg, L) is not None:  # model.imposed_leak_floor on (block LU): case-by-case licensing after the window
                out[f"leak_floor:{L}"] = leak_floor(cfg, L)
                if floor_cover(cfg) == "all":
                    out[f"leak_floor_cover:{L}"] = "all"
            if s == "C-B-partial" and f"ease_q:{L}" not in out:
                out[f"ease_q:{L}"] = f"{rule_rows(cfg, s)}+cert.modify_q"
                out[f"ease_goods:{L}"] = "cert.modify_relief"
                out[f"ease_service:{L}"] = "cert.modify_relief"
        src = out
    return c_A if out is None else out
