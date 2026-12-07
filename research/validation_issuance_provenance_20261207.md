# Issuance provenance and promotion audit — 2026-12-07

Inspected train.py blob 80663f2a05985f7ff66060af15965de61ca53668. Five reproducible source assertions passed: {"valid_time_split":true,"nominal_lead":true,"no_issuance_column":true,"test_selection":true,"seamless":true}.

The paired table is joined on valid time and carries nominal previous_day lead, not an explicit issuance timestamp. The gfs_seamless model identifier is not proof of a single native GFS grid/cycle. No exact issuance can be reconstructed from this table alone. The valid-time chronological split is not sufficient to establish operational availability at forecast issue time.

Synthetic boundary test (7/7): assuming exact nominal day offsets only, the first test valid hour on June 1 has nominal issuance in May for all seven leads: [{"lead":1,"nominal_issue":"2026-05-31T00:00:00.000Z"},{"lead":2,"nominal_issue":"2026-05-30T00:00:00.000Z"},{"lead":3,"nominal_issue":"2026-05-29T00:00:00.000Z"},{"lead":4,"nominal_issue":"2026-05-28T00:00:00.000Z"},{"lead":5,"nominal_issue":"2026-05-27T00:00:00.000Z"},{"lead":6,"nominal_issue":"2026-05-26T00:00:00.000Z"},{"lead":7,"nominal_issue":"2026-05-25T00:00:00.000Z"}]. This is an illustration, not actual issuance evidence. A model selected using validation observations through May 31 may not have been available at those nominal issue times. Require an issue-time cutoff or conservative embargo with documented archive semantics before claiming operational skill.

The selected flag also depends on test MAE beating raw GFS; treat the test as a promotion gate, not an untouched final evaluation after promotion. Require a separate prospective evaluation before operational claims.

Ledger: owner validation — obtain provider issuance semantics and paired predictions; AI owner — review issue-time embargo and prospective evaluation without retraining until coordinated; integration — preserve existing artifacts. Days 8–10 retrieval not advanced. No model changes. No actual issuance proof or skill approval.
