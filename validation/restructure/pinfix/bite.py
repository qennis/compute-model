"""Bite proofs for D-RS-INT-38: each mutation applied to a file of the worktree, the named tests run, the file restored byte for byte.
Writes PINFIX_BITE.csv: case, mutation, tests, outcome (pytest's summary line), expected FAIL."""

import csv
import subprocess
from pathlib import Path

from pipeline.paths import main_repo, worktrees_dir

W = worktrees_dir() / "fullcheck"
PY = str(main_repo() / ".venv-uv/bin/python")
OUT = Path(__file__).with_name("PINFIX_BITE.csv")


def mut(path, a, b):
    """One mutation: replace a with b in path."""
    return (path, a, b)


T_FW_A = "tests/test_fleet_wear.py::test_anchored_v1_variant_reproduces_the_snapshot_before_the_switch"
T_FW_S = "tests/test_fleet_wear.py::test_shared_variant_reproduces_the_snapshot_before_b4a"
T_SNAP = "tests/test_snapshots.py::test_small_replication_matches_its_snapshot"
T_PIN = "tests/test_snapshots.py::test_pre_0a0b_state_reproduces_the_old_snapshot"
T_EMB = "tests/test_west_perf_embodied2.py::test_the_40_draw_replication_is_unchanged"
T_Q46 = "tests/test_phase7_q4q6.py::test_old_flags_reproduce_the_phase6_china_block_bit_for_bit"
T_IB = [
    "tests/test_import_backtest.py::test_surge_replica_equals_bchina_groups",
    "tests/test_import_backtest.py::test_pullforward_replica_equals_china_and_bchina",
]
T_CC = "tests/test_consumable_cover.py::test_the_switch_its_variant_the_row_and_the_chain"
T_CH = [
    "tests/test_phase8_chain.py::test_every_changed_row_belongs_to_a_step",
    "tests/test_phase8b_chain.py::test_every_changed_row_belongs_to_a_step",
    "tests/test_model.py::test_phase7_chain_starts_from_the_canonical_run",
    "tests/test_dy_magnet_split.py::test_earlier_chain_steps_keep_origin_shares_old_values",
]
PINS = "pipeline/runs/pins.py"
CASES = [
    ("fleet_wear revert pin", [mut("tests/test_fleet_wear.py", ', "--pin", "pre_0a0b"]', "]")], [T_FW_A, T_FW_S]),
    ("pre_0a0b sales 2026 perturbed", [mut(PINS, '"1.2226e+07"', '"1.2227e+07"')], [T_FW_A, T_FW_S, T_PIN]),
    ("pre_0a0b sales 2022 perturbed", [mut(PINS, '"120000"', '"120001"')], [T_FW_A, T_FW_S, T_PIN]),
    ("pre_0a0b 2027 high perturbed", [mut(PINS, '"3.94e+07"', '"3.95e+07"')], [T_FW_A, T_FW_S, T_PIN]),
    ("pre_0a0b fade left at reach", [mut(PINS, 'PRE_0A0B_VARIANT = "fade_form_continuous"', 'PRE_0A0B_VARIANT = "fade_reach"')], [T_FW_A, T_FW_S, T_PIN]),
    (
        "pre_0a0b sales rows not applied",
        [mut(PINS, '        t.loc[row, ["value_low", "value_central", "value_high"]] = vals\n', "        pass\n")],
        [T_FW_A, T_FW_S, T_PIN],
    ),
    (
        "re-take: sales 2026 17M -> 17.0001M",
        [mut("params/west_core.csv", "west_core.sales.2026,west_core,,1.7e+07,", "west_core.sales.2026,west_core,,1.70001e+07,")],
        [T_SNAP, T_EMB],
    ),
    ("re-take: fade_form continuous in toy.yaml", [mut("configs/toy.yaml", "  fade_form: reach\n", "  fade_form: continuous\n")], [T_SNAP, T_EMB]),
    (
        "q4q6 revert pin",
        [mut("tests/test_phase7_q4q6.py", 'variant_cfg(variant_cfg(cfg, "chain7_phase6"), "fade_form_continuous")', 'variant_cfg(cfg, "chain7_phase6")')],
        [T_Q46],
    ),
    (
        "q4q6 old state perturbed (fade_discrete)",
        [mut("tests/test_phase7_q4q6.py", '"chain7_phase6"), "fade_form_continuous")', '"chain7_phase6"), "fade_discrete")')],
        [T_Q46],
    ),
    ("import_backtest revert pin", [mut("tests/test_import_backtest.py", ', "hbm_import_flat", "fade_form_continuous"):', ', "hbm_import_flat"):')], T_IB),
    (
        "import_backtest old state perturbed (fade_discrete)",
        [mut("tests/test_import_backtest.py", '"hbm_import_flat", "fade_form_continuous"):', '"hbm_import_flat", "fade_discrete"):')],
        T_IB,
    ),
    ("consumable_cover named row removed", [mut("tests/test_consumable_cover.py", '[ROW, RESIST, "parts.stocked.cover_months"]', "[ROW, RESIST]")], [T_CC]),
    ("consumable_cover another cover row added", [mut("params/fade_reach.csv", "parts.stocked.litho_share,", "parts.stocked.litho.cover_months,")], [T_CC]),
    ("chain: one registered row dropped", [mut("configs/phase8b_changes.yaml", "  - svc.scanner_q1.repair_down\n", "")], T_CH + [T_CC]),
]


def run(tests):
    """Run the given tests and return pytest's summary line with the failing locations."""
    r = subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=line", "-n", "2", *tests], cwd=W, capture_output=True, text=True)
    where = sorted(
        {l.split(": ")[0].replace(str(W) + "/", "") + ": " + l.split(": ", 1)[1][:80] for l in r.stdout.splitlines() if l.startswith(str(W)) and ": " in l}
    )
    summ = [l for l in r.stdout.splitlines() if " passed" in l or " failed" in l][-1:]
    return [(summ[0] if summ else "?") + (" | " + " / ".join(where) if where else "")]


rows = []
for name, muts, tests in CASES:
    saved = {}
    try:
        for path, a, b in muts:
            p = W / path
            saved.setdefault(p, p.read_bytes())
            s = p.read_text()
            assert s.count(a) == (2 if name == "fleet_wear revert pin" else 1), (name, path, a)
            p.write_text(s.replace(a, b))
        res = run(tests)
    finally:
        for p, b in saved.items():
            p.write_bytes(b)
    rows.append(
        dict(
            case=name,
            mutation="; ".join(f"{p}: {a.strip()!r} -> {b.strip()!r}" for p, a, b in muts),
            tests=" ".join(tests),
            outcome=res[0] if res else "?",
            expected="all FAIL",
        )
    )
    print(name, "|", rows[-1]["outcome"], flush=True)
rows.append(
    dict(
        case="control (no mutation)", mutation="", tests="all of the above", outcome=run(sorted({t for _, _, ts in CASES for t in ts}))[0], expected="all PASS"
    )
)
print(rows[-1]["outcome"])
with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
