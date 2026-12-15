"""Hash-pinned source files keep the exact bytes that produced the recorded results (D-RS-RELCLEAN-01a)."""

import hashlib
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PINNED = {
    "library/policies/match_ndaa6040_text.yaml": "da9c0e43b794532469945a29801573f9c2f88ec1dac21308234424b98e75daa1",
    "econ/west_econ/pool_firms.py": "1397b0c9adbf9963712722bb239f18ad8fbe8705559e5fe77240fc12d6a5dfda",
    "econ/west_econ/waterfall_firms.py": "ac809522bad144fd4beae84e7a32311f99e8df199b8384025ea3127c949e7fc0",
    "econ/west_econ/waterfall_v2.py": "38d1447bc7ba208de05a4a0bc1e520df886b4e0c633b96d1219ae3c0befd1213",
    "pipeline/validation/voi.py": "a95200a49f67923f8ec557bbb1768da2d1e112bb7175f7ebf69046991c367c89",
    "pipeline/validation/evppi.py": "75b58c25b8b63f9d595208e4959bd4913fe030f24a911018c317b4b544a0c98f",
    "pipeline/retal/__init__.py": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "pipeline/retal/backtest.py": "f90604a071e4466f6938223196207ee7a5d9295f3c26223c9fd9a3698694d005",
    "pipeline/retal/build_backtest_spec.py": "ffd0091979f038b908d0829efcef503159c3a78c6cbf9f19f3aaf0d530c6d8e0",
    "pipeline/retal/build_backtest_spec_v2.py": "9328b843691f5a81d5c1af1eb260b097ee1e6a7a781dae2d03687873b9ff47e9",
    "pipeline/retal/build_c1_rows.py": "9cfb8c9ad5a249be6523f321ab95c4be2b8b39799f1ea7864996b5687f3b1bf9",
    "pipeline/retal/build_d336_rows.py": "f2bde7ea99c274b0fbcf913fde8cec7b39ec740eb8a6bc4813f55acd0926f830",
    "pipeline/retal/build_dc_rows.py": "0709635a7efed121c694568eaa91352d0ecddfcd752ba5b9856c6da6dc52592b",
    "pipeline/retal/build_kint.py": "ca4f775bc26c91d31e562ead3aafcb159c54cdd5eb7c0e88fe3f32e5caebbdcb",
    "pipeline/retal/decomp.py": "a0ee07b8b6cbacf3c384e6ba6acd95cabf0c0ec649b8837c74812d5d8eb30014",
    "pipeline/retal/devparams.py": "78b17d00d75ff42f52db9c6092370146e006efe266cecfe15b858faa9c41b859",
    "pipeline/retal/dollar.py": "39fce54c07140a4cc033cb7968006d301d20bc368ae2c89f5c2971191abff763",
    "pipeline/retal/draws.py": "cd03d856ecedcbe9929f1d6712aa35f4cfc63cbc3a4e937a4810014b70076a73",
    "pipeline/retal/magnets.py": "9b99577d6ce100fbed5f275d9ddde42c955231226f40cc3d85ef030449a7a603",
    "pipeline/retal/params.py": "ec5a571b64fdffbdcba38f6843403401f3b65dd267c1e80a4c7b342091459a90",
    "pipeline/retal/stockout.py": "6a17145bc201db53cb542a5ff79fb635c87ccd274e32c22cbc00e1c9bc7bd4ba",
    "pipeline/retal/toolrev.py": "4711e814bcf28104ec687f2a315c43dc5871cb1e411b758fc94e01ec4b2c1e53",
    "pipeline/retal/value.py": "d11514ad7226bab9e6daa2505c2b237635528b6b52553b029e3de72a69b27b56",
    "pipeline/retal/variance.py": "d60c464a65e4d7faca8b2a95efe03243519ce1162e4156732af4f1b126411f89",
    "evidence/provenance/hillclimb/rederive/C12M/c12_runner.py": "3732c39094597c34aebd93f860765b42d925dd4983489814bdd813160475ef58",
    "evidence/provenance/hillclimb/rederive/C12M/c2b_runner.py": "a0faceb4ad5dfa3333baf399b65a2e78f033effda685f64475a05ab85af6a93a",
    "evidence/provenance/hillclimb/rederive/C12M/c2_decomp.py": "2a9f208f4a562f082712148d8629d0a89b92fe98d6414af459a8ec3ec7c7cabf",
    "evidence/provenance/hillclimb/rederive/C12M/owner_runner.py": "b89c8e7ed2da4ff79ae2f2fab66bcad198d3674cbe58d67821f5551e52690e84",
    "evidence/provenance/hillclimb/rederive/C12M/domw_runner.py": "12a89a4edb57fd6ce6ff33d3da168d1ab68dd384374a61a052242b2dee3ee70d",
    "evidence/provenance/hillclimb/rederive/C12M/neon_replay.py": "5fc59245883b01df9fd1c48c1de27eeedbacc7d6ced6402350ad21f666be3b4e",
    "evidence/provenance/hillclimb/rederive/DTP/dtp_runner.py": "63f6a95561bab07c6c1fe634c49794dd297cb118c420acb2b9fa3b160fe99e3e",
    "evidence/provenance/hillclimb/rederive/LU/lu_runner.py": "fdb1552d8d7a9b9e975cbbf30d262794b07bfa270af3062d5b81451f600c8fe5",
    "evidence/provenance/hillclimb/rederive/RENTF/rn04_runner.py": "0ce92714517b67138f6e2fe4cb2760aae7bb798ea1e191354b94eebc4acff029",
}


def test_pinned_sources_are_byte_identical():
    for rel, sha in PINNED.items():
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == sha, rel


def test_pinned_sources_are_excluded_from_the_formatter():
    excluded = set(tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["ruff"]["extend-exclude"])
    assert {p for p in PINNED if p.endswith(".py")} <= excluded


def test_west_engine_pins_hold():
    from econ.west_econ import check_pins

    assert check_pins() == []


def test_archived_run_scripts_are_unchanged():
    """The scripts under evidence/provenance/ keep the bytes they ran with (D-RS-RELCLEAN-01c)."""
    for line in (ROOT / "tests" / "pinned_provenance_sha256.txt").read_text().splitlines():
        sha, rel = line.split("  ", 1)
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == sha, rel


def test_configs_keep_their_bytes():
    """configs/ comments are read as data (spec_classes, ti_reports), so the folder keeps its released bytes (D-RS-RELCLEAN-01e)."""
    for line in (ROOT / "tests" / "pinned_configs_sha256.txt").read_text().splitlines():
        sha, rel = line.split("  ", 1)
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == sha, rel
