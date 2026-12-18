"""rented_us_migration (flag, D-RS-USS-01): migration of the rented compute a remote-access rule removes to US-located sites.

The remote-access IFR (RIN 0694-AK50) has no export hook for data centres in the US (IFR-13). The US-located share
of the offshore rented pool is already outside the rule (inside 1 - scope of nonfab.rented.rule_reach). Under share, a share m of the
leased compute the drawn rule removes re-enters China's stock at US-located sites after a lag L and over a linear ramp R, in the
baseline and every scenario alike (a scenario reads its leased compute from its baseline):

    removed(t)  = max(0, R_nr(t) - rented(t))       R_nr: the same leased pool with no rule (the stream before the rule's cut)
    w(t)        = 0 before rule_step + L; then min(1, (x + dt) / max(R, dt)), x = quarters since the lag ended (R = 0: a step)
    migrated(t) = m x w(t) x removed(t) <= removed(t)

So only what the rule removed migrates (the US-located share already outside the rule is in rented(t)), and nothing migrates where the
rule is not drawn, removes nothing, or before its step. none (default): no migration.

The clock (model.rented_us_migr_clock, D-RS-USS-02 item 3): step, w(t) above, the lag and ramp from the
rule's step (a removal after the ramp migrates at once); increment, each removed increment on its own lag and ramp, as lag and ramp
are defined from removal:
    migrated(t) = clip(m x sum_{s <= t} dR(s) x w(t - s), 0, removed(t)),  dR(s) = removed(s) - removed(s - 1)
(removed held at 0 before the rule's step; w(d) the same shape d steps after the increment's removal; signed increments, so what
retires from the removed pool leaves the migrated part on the same clock), computed as removed(t) - sum_s dR(s)(1 - w(t - s)) so
that w = 1 gives removed exactly.

Rows: nonfab.rented.us_migr.m_<state> (named states zero / quarter / half / cts, D-RS-USS-01a, selected by model.rented_us_migr_m, the pattern of
svc.<table>.setup.p_<slice>: point values, never drawn; and drawn, D-PILZ-MERGE-REMOTE-01: m_drawn is a ranged row, so m is (N,), one
value per draw), nonfab.rented.us_migr.lag_q and nonfab.rented.us_migr.ramp_q (quarters).
Every function here is elementwise over draws, so china.simulate (one draw) and bchina (numpy and kernel paths) share it.
"""

from __future__ import annotations

import numpy as np

MODES = ("none", "share")
STATES = ("zero", "quarter", "half", "cts", "drawn")  # D-RS-USS-01a, 02: 0 / 0.25 / 0.5 / 0.64 (CTS's one-fifth net cut at our rule_reach 0.55);
# drawn (D-PILZ-MERGE-REMOTE-01): nonfab.rented.us_migr.m_drawn, a ranged row drawn per draw (the point states stay as named scenarios)
CLOCKS = ("step", "increment")  # D-RS-USS-02 item 3
PREFIX = "nonfab.rented.us_migr."
ROWS = tuple(f"{PREFIX}m_{s}" for s in STATES) + (f"{PREFIX}lag_q", f"{PREFIX}ramp_q")


def mode(cfg_model) -> str:
    """model.rented_us_migration (none or share), checked."""
    md = (cfg_model or {}).get("rented_us_migration", "none")
    assert md in MODES, f"model.rented_us_migration: {md!r} is not one of {MODES}"
    return md


def on(cfg_model) -> bool:
    """Whether US-site migration is on (mode share)."""
    return mode(cfg_model) == "share"


def state(cfg_model) -> str:
    """model.rented_us_migr_m: the named state whose m row is read (default quarter), checked."""
    st = (cfg_model or {}).get("rented_us_migr_m", "quarter")
    assert st in STATES, f"model.rented_us_migr_m: {st!r} is not one of {STATES}"
    return st


def clock(cfg_model) -> str:
    """model.rented_us_migr_clock (step or increment); the config must set it."""
    assert "rented_us_migr_clock" in (cfg_model or {}), (
        f"model.rented_us_migr_clock is not set: the config must state the clock (one of {CLOCKS}; D-RS-USS-02b, no silent fallback)"
    )
    ck = cfg_model["rented_us_migr_clock"]
    assert ck in CLOCKS, f"model.rented_us_migr_clock: {ck!r} is not one of {CLOCKS}"
    return ck


def _num(p, name):
    v = p.get(name, "") if hasattr(p, "get") else p[name]
    assert not isinstance(v, str), (
        f"{name} is not set (blank until the staged evidence STG-USS-* is ingested and derived; D-RS-USS-01): model.rented_us_migration share cannot run"
    )
    return np.asarray(v, dtype=float)


def rows(p, cfg_model):
    """(m, lag_q, ramp_q) of this run: m the named state's point value (never drawn), or under state drawn the row's per-draw value
    (D-PILZ-MERGE-REMOTE-01); lag and ramp as drawn (scalars or (N,))."""
    m = _num(p, f"{PREFIX}m_{state(cfg_model)}")
    lag, ramp = _num(p, f"{PREFIX}lag_q"), _num(p, f"{PREFIX}ramp_q")
    assert np.all((m >= 0) & (m <= 1)), f"{PREFIX}m_{state(cfg_model)} must lie in [0, 1], got {m}"
    assert np.all(lag >= 0) and np.all(ramp >= 0), "nonfab.rented.us_migr.lag_q and ramp_q must be >= 0"
    return m, lag, ramp


def weight(T, rule_step, lag_q, ramp_q, dt):
    """w(t): the share of the removed compute that has migrated by step t (before m). rule_step: a step or (N,) steps (T: the rule
    never takes effect, so 0 throughout). Returns (T,) for scalars, (N, T) for per-draw inputs."""
    t = np.arange(T)
    rs = np.asarray(rule_step)
    lag, ramp = np.asarray(lag_q, dtype=float), np.asarray(ramp_q, dtype=float)
    if rs.ndim or lag.ndim or ramp.ndim:
        rs, lag, ramp = (np.asarray(a)[..., None] if np.ndim(a) else a for a in (rs, lag, ramp))
    x = (t - rs) * dt - lag  # quarters since the lag ended, at the start of step t
    with np.errstate(invalid="ignore"):
        w = np.clip((x + dt) / np.maximum(ramp, dt), 0.0, 1.0)
    return np.where((t >= rs) & (x >= 0), w, 0.0)


def counterfactual(init, adds_dt, T, drain, step, total):
    """R_nr(t): the leased pool with no rule, read where the model reads its own pool (the start of step t, before this step's drain,
    retirement and additions), from the same starting pool `init` and the additions `adds_dt` (..., T) (w x the stream before the
    rule's cut x start x dt), with the engine's own operators: step(P, a) retires the pool and adds a; total(P) its sum per draw."""
    P = np.array(init, dtype=float, copy=True)
    R = None
    drain_on = not (np.ndim(drain) == 0 and drain == 1.0)
    for t in range(T):
        r = total(P)
        if R is None:
            R = np.zeros(np.shape(r) + (T,))
        R[..., t] = r
        if drain_on:
            P = P * (drain[:, None] if np.ndim(P) == 2 and np.ndim(drain) == 1 else drain)
        P = step(P, adds_dt[..., t])
    return R


def migrate(rented, R_nr, w, m):
    """migrated(t) = m x w(t) x removed(t), removed = max(0, R_nr - rented). Asserts 0 <= migrated <= removed at every step."""
    removed = np.maximum(np.asarray(R_nr, dtype=float) - np.asarray(rented, dtype=float), 0.0)
    m = np.asarray(m, dtype=float)
    mig = (m[..., None] if m.ndim else m) * w * removed
    assert np.all(mig >= 0) and np.all(mig <= removed), "US-site migration above what the rule removed (D-RS-USS-01 guard)"
    return mig, removed


def migrated(rented, R_nr, T, rule_step, lag_q, ramp_q, dt, m, clk):
    """The migrated compute (..., T) under the clock clk (D-RS-USS-02 item 3): step, migrate(rented, R_nr, weight(...), m); increment,
    each increment of removed compute on its own lag and ramp (the module's docstring). Elementwise over draws, the same operations in
    the same order for one draw (T,) and a batch (N, T), so china.simulate and bchina agree bit for bit."""
    assert clk in CLOCKS, f"model.rented_us_migr_clock: {clk!r} is not one of {CLOCKS}"
    if clk == "step":
        return migrate(rented, R_nr, weight(T, rule_step, lag_q, ramp_q, dt), m)[0]
    removed = np.maximum(np.asarray(R_nr, dtype=float) - np.asarray(rented, dtype=float), 0.0)
    rs = np.asarray(rule_step)
    removed = np.where(np.arange(T) >= (rs[..., None] if rs.ndim else rs), removed, 0.0)  # nothing is removed before the step
    dR = np.diff(removed, axis=-1, prepend=0.0)
    k = weight(T, 0, lag_q, ramp_q, dt)  # w(d): d steps after an increment's removal; (T,) or (N, T)
    acc = removed.copy()
    for d in np.flatnonzero(np.any(np.reshape(k, (-1, T)) < 1.0, axis=0)):
        kd = k[..., d : d + 1] if k.ndim == 2 else k[d]
        acc[..., d:] -= dR[..., : T - d] * (1.0 - kd)
    m = np.asarray(m, dtype=float)
    mig = np.clip((m[..., None] if m.ndim else m) * acc, 0.0, removed)
    assert np.all(mig >= 0) and np.all(mig <= removed), "US-site migration above what the rule removed (D-RS-USS-01 guard)"
    return mig
