"""Shared pytest hooks. RCB-16 (D-RS-RELCLEAN-02e): the run ends with its skips grouped by reason, so the coverage a machine without
the maintainers' data has is stated, not hidden in the dots."""

from __future__ import annotations

from collections import Counter

import pytest


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    skipped = terminalreporter.stats.get("skipped", [])
    if not skipped:
        return
    reasons: Counter[str] = Counter()
    for r in skipped:
        lr = getattr(r, "longrepr", None)
        reason = lr[2] if isinstance(lr, tuple) and len(lr) == 3 else str(lr)
        reasons[reason.removeprefix("Skipped: ")[:140]] += 1
    terminalreporter.write_sep("-", f"skips by reason ({len(skipped)})")
    for reason, n in reasons.most_common():
        terminalreporter.write_line(f"{n:4d}  {reason}")


# Release 1.0.0: tests that need what the release does not ship (README, 'What ships'); each skips and says why.
RELEASE_SKIPS = {
    'tests/test_decision_brief.py::test_the_smic_backtest_is_the_one_made_with_the_run': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_dy_magnet_split.py::test_earlier_chain_steps_keep_origin_shares_old_values': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_forecasts_r2.py::test_the_ensemble_and_quantiles_reproduce_from_the_run': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_forecasts_r3.py::test_the_ensemble_and_quantiles_reproduce_from_the_run': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_fx7.py::test_the_registered_scores_are_ym_s_scoring': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_lever_decomposition.py::test_default_arm_reproduces_the_run': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_lever_decomposition.py::test_the_committed_file_names_the_canonical_run_and_reproduces_it': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_lever_decomposition.py::test_the_reports_read_the_file_only_for_its_run': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_model.py::test_phase7_chain_starts_from_the_canonical_run': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_phase7_q4q6.py::test_old_flags_reproduce_the_phase6_china_block_bit_for_bit': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_phase7_q5.py::test_old_flags_return_p_itself_and_read_no_new_row': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_phase8_chain.py::test_every_changed_row_belongs_to_a_step': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_phase8_sta.py::test_old_settings_reproduce_the_phase7_code': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_phase8_voi.py::test_every_elicitation_target_has_a_question_and_every_question_asks_a_target': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_phase8_voi.py::test_leg_two_on_the_questionnaire_is_within_its_rule_and_in_the_targets_file': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_phase8b_chain.py::test_every_changed_row_belongs_to_a_step': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_phase8b_chain.py::test_the_old_rows_hold_their_old_values_until_their_step': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_rp4.py::test_lever_sentence_does_not_invite_subtraction': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_sb_decomposition.py::test_the_committed_file_names_the_canonical_run': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_snapshots.py::test_canonical_run_is_unchanged': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_grid_figures.py::test_docs_hook_writes_and_links_the_figures': 'needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship',
    'tests/test_retal_backtest.py::test_binding_matches_the_tree_except_registration': "needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship; the frozen spec is bound to the dollar results' manifest and the git history",
    'tests/test_retal_backtest.py::test_spec_regenerates_byte_for_byte': "needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship; the frozen spec is bound to the dollar results' manifest and the git history",
    'tests/test_retal_backtest_v2.py::test_v2_spec_regenerates_and_binding_holds_except_registration': "needs the pre-release single-model run folders (runs/) or their outputs (validation/results/), which release 1.0.0 does not ship; the frozen spec is bound to the dollar results' manifest and the git history",
    'tests/test_kept_ends.py::test_kept_end_current_is_integration_745f9fef': "needs the project's git history (earlier commits), which release 1.0.0 does not ship (one commit)",
    'tests/test_fade_reach.py::test_tier_map_quotes_verbatim_and_config_matches': 'reads third-party captures that release 1.0.0 lists by URL and hash only (raw/MANIFEST_MANIFEST_ONLY.csv)',
    'tests/test_ndaa10321.py::test_captures_match_their_manifest': 'reads third-party captures that release 1.0.0 lists by URL and hash only (raw/MANIFEST_MANIFEST_ONLY.csv)',
    'tests/test_lfp237_block.py::test_captures_intact': 'reads UN Comtrade responses, which release 1.0.0 does not redistribute (raw/COMTRADE_QUERIES.csv)',
    'tests/test_internal_sources.py::test_the_register_covers_every_row_of_the_interview': "reads the private interview's claims files, which release 1.0.0 withholds",
    'tests/test_verify_pass.py::test_no_forged_status_line': "needs the evidence kit's capture store (evidence/evkit/store and raw/sources/*/captures), which release 1.0.0 does not ship",
    'tests/evkit/test_match.py::test_repository_config_points_at_the_tracked_registry_and_index': "needs the evidence kit's capture store (evidence/evkit/store and raw/sources/*/captures), which release 1.0.0 does not ship",
    'tests/test_evidence.py::test_every_legacy_row_is_stored_verbatim': 'compares evidence rows with the claims files verbatim; release 1.0.0 withholds the text of the private-interview and paid-report rows',
}


def pytest_collection_modifyitems(config, items):
    for item in items:
        reason = RELEASE_SKIPS.get(item.nodeid.split("[")[0].split("@")[0])
        if reason:
            item.add_marker(pytest.mark.skip(reason=reason))
