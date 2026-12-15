FADE ELICITATION PROTOCOL: DRAFT (CONVENTIONS.md section 2 (c); note 197; D-RS-RULE-01, D-RS-RULE-03)

STATUS: DRAFT for main and Quinn to review. NOT hashed, NOT registered through pipeline/evkit/ledger.py plan(), and nobody has
been contacted. Under section 2 (c) 5 the protocol counts only once it is committed and hashed before first contact; registration
happens only when main and Quinn say so (note 199). Until then no answer may be collected under it, and no value changes.

WHAT IT IS FOR
The service-fade rows that rest on our own judgement (eligible under section 2 (b) in the frozen snapshot
validation/restructure/rule/ELIGIBILITY_SNAPSHOT.csv, anchor 43c09fd6), first svc.scanner_q1.setup.p_low / p_central / p_high
(eligible through the self-authored B13b_subsystems-015.2-c1), and observables that bear on the section 4 question D-RS-RULE-02
(fade as drift vs spares-runout hard-downs), which this protocol only records and never decides.

FILES (each is part of the pre-registration when it is registered)
  slate_template.csv   the slate (left blank in this draft, note 200): one row per expert slot, class, selection reasons, first-hand basis, independence keys (kept
                       private: keys only, never names, in the committed copy), stance recorded before eliciting, prior contact.
  questions.yaml       the questions: observables practitioners see (never model constructs), units, basis, which row each maps
                       to or that it is recorded only.
  script.txt           the blind script read to every expert, word for word: no project value, no position, no other answer.
  pipeline/derivations/fade_map.py
                       the mapping code (moved there from this directory so that it is tested and importable; D-RS-RULE-03b):
                       the real parameter ids, the incumbent slice values the width floor reads, the bounds (0-1), the maps
                       (F5: p = 1 - share, ends reversed; F1: per tool-year / 4) and the seed-scoring rule (seed_hit, seed_hits).
                       No free judgement: every map is a fixed transformation; an observable with no fixed map is recorded and
                       never mapped. methods.elicited_slice applies it to the p slices.
  seeds.csv            seven seed questions with sourced answers: S1-S5 (D-RS-RULE-03e, note 204) and S6-S7 (Gigaphoton,
                       D-RS-RULE-03i, note 208). The interviewer ASKS five: S1, S2, S4, S5, S6. S3 (AT/XT time between random
                       failures, 113 d; not sealed until its page and quote are confirmed at capture) and S7 (Gigaphoton chamber
                       swap, 8 h) are backups, used only to replace an asked seed that cannot be sealed. Every seed is captured
                       and sealed before registration. 3-5 asked seeds are REQUIRED; the code refuses (caps at D) any other
                       count. Seeds are used only for the 1.5x stretch, never as weights.
  protocol.yaml        the pooling rule, the width floor, the grade, the slices rule, the counterfactual statement, the
                       deadline and the registration steps.

HOW IT IS REGISTERED (only when main and Quinn say so)
  1. Freeze the files above: fill the slate (Quinn's introductions; Lithos may be one member only, flagged
     prior_contact, note 197); source and seal 3-5 seed answers; set the deadline; check fade_map.INCUMBENT equals the slice rows.
  2. Commit them; record their sha256 in protocol.yaml registration.files.
  3. Ledger(<campaign>).plan(parameter="svc.scanner_q1.setup.p;svc.scanner_q1.setup.p_low;svc.scanner_q1.setup.p_central;svc.scanner_q1.setup.p_high",
     current=<the incumbent values at the time>, narrows_if=<protocol.yaml pooling>, widens_if=<protocol.yaml widen_only>,
     queries=["elicitation: <question ids>"], source_classes=["oem", "servicer", "fab"], stop_rule=<protocol.yaml deadline>);
     the plan hash is the prereg_sha of every row of evidence/tables/elicitations.csv. The parameter must name the slice set
     svc.scanner_q1.setup.p (fade_map.SLICE_SET), the id elicited_slice looks up; the three rows are named alongside it.
  4. Only then: first contact. Answers go to evidence/tables/elicitations.csv, one row per answer, with contacted_at and
     answered_at (UTC, with zone), on the question's basis (F5 as the share restored), question_id naming the question and map_fn its registered map
     (fade_map.QUESTIONS; a recorded-only question, e.g. F7, is never pooled).
  5. The derivations: pipeline.derivations.methods:elicited_slice for svc.scanner_q1.setup.p_low / p_central / p_high (each
     a point value; p_one untouched), elicited_pool for single rows (pipeline/derivations/elicitation.py implements the rule).
