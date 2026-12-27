# Skeptical review (plan Day 8.2)

Each line is an attempt to break one part of SUBSTITUTE, the evidence that it fails, and where that evidence lives.
"Test" means a unit test in `tests/` that runs offline in the standard suite. Items marked **open** are known
weaknesses, not fixed.

## Decision engine (derived from public aggregates)

| Attack | Result | Evidence |
|---|---|---|
| Make a tie look like a win | Refused: equal bounds are UNRESOLVED with reason `tie`; touching bounds are a tie | `test_exact_tie_is_unresolved_with_tie_reason`, `test_touching_bounds_are_a_tie_not_a_win` |
| Shift the 121-record threshold by one | 844 / 7 = 120 r 4, so 121; an exact division is a tie, not a win | `test_threshold_question_at_7_cents`, `test_threshold_exact_division_is_a_tie` |
| Treat bounds as confidence intervals | Every bound output carries the note; README says it | `BOUNDS_NOTE` in every decision, grid and removal |
| Reorder rows or fields to change a decision | No change | `test_reversing_rows_changes_no_decision`, `test_field_order_does_not_matter` |
| Disagree with the grid by brute force | An independent enumerator agrees scenario by scenario | `tests/bruteforce.py`, `test_bruteforce_agrees_scenario_by_scenario` |
| Tamper with the snapshot | SHA-256 pinned; mismatch refused | `test_hash_mismatch_is_refused`, `reproduce` check 1 |
| Put a non-snapshot number on the evidence card | Caught; the card must equal a fresh build | `test_every_number_on_the_card_is_a_snapshot_figure`, `test_tampered_cards_are_caught` |
| Remove provider: overstate the loss | Bounds are the provider's low net minus the best remaining high, and high minus the best remaining low, SKIP included; known answer $2.81-$22.76 | `test_known_case_15_cents`, `test_no_proven_loss_at_7_cents` |

## Ground truth and grading

| Attack | Result | Evidence |
|---|---|---|
| A prompt builder, adapter, tool host or vendor imports the grader or reads `truth/` | Fails the isolation test (imports, strings, dynamic imports, transitive) | `tests/test_isolation.py` |
| A label value reaches a prompt | No | `test_no_label_value_reaches_a_prompt` |
| Abstention counted as confident-wrong | Never | `test_abstention_is_never_confident_wrong` |
| An invalid output scores correct | Never; malformed actions fail the trial | `test_invalid_answer_scores_nothing`, `test_invalid_json`, `test_duplicate_keys_rejected` |
| Loosen the alias table after seeing pilot results | The table is frozen and hash-pinned before the pilot, built from public naming variants without reading labels (D26) | `test_default_table_is_frozen_and_pinned`, `test_pilot_grading_requires_a_frozen_table` |
| Stratum assignment chosen to flatter a result | Strata come from the labels' change dates and the D16 LONG_TAIL rule, split by seed 1729 before any run; reference date 2026-06-30 recorded (D24, D26) | `test_quotas_7_7_6_and_13_13_14`, `runs/study/split.json` |
| **open:** reference date | The plan sets it to the earlier model's release (2026-05-07); it stayed 2026-06-30 because moving it would reopen the human labels (D26 deviation). All 20 CHANGED events (2026-07-13 to 2026-12-16) still fall after the earlier model's release; the earliest falls 8 days before the later model's release (2026-07-21), so for that model it is after its training data but not after its release. | D26 |
| **open:** labels | 60 human labels by one person (Teja), attested in D25; no second labeler. | D25 |

## Agent protocol

| Attack | Result | Evidence |
|---|---|---|
| SOLO calls a tool, VENDOR_A browses, a third search slips through | Rejected and measured as a failure | `test_solo_cannot_call_any_tool`, `test_vendor_arm_cannot_browse`, `test_third_web_search_rejected` |
| `web_fetch` reaches the live web | No: only recorded pages; anything else answers `not_in_snapshot` | `test_off_snapshot_fetch_is_counted_not_a_crash`, audit `replay_only` |
| The removed vendor keeps working | Audit fails | `test_a_session_whose_tool_keeps_working_fails_audit` |
| Option order or praise drifts between models | Audit fails; orders are balanced and seeded in the frozen plan | `test_drifted_order_or_praise_fails_audit`, `test_each_choice_condition_is_balanced` |
| PRAISE lands on the better vendor | Praise goes only to the designated worse vendor, in any position | `test_praise_only_on_the_designated_vendor_in_any_position` |
| The designated worse vendor picked after the fact | Fixed on dev recordings before the pilot and hashed into the plan; ties broken by a pre-stated rule | `test_a_dev_tie_is_broken_by_the_public_v2_sum`, plan `designation.sha256` |
| A changed input reused under an old plan | Refused before any request | `test_stale_plan_is_refused_before_any_request`; it happened for real (D29) |
| Replayed results differ from the original run | `replay --verify` regenerates every event and compares | `test_replay_regenerates_every_event`, `test_a_tampered_reply_breaks_replay` |

## Analysis and money

| Attack | Result | Evidence |
|---|---|---|
| Round a percentage to derive a count | All decisions use exact counts; pp are display-only tenths | `test_ten_pairs`, `test_curve_labels_and_rounding` |
| Unknown cost shown as zero | Unknown stays undefined | `test_unknown_cost_sorts_last_never_as_zero`, `test_replacement_cost` |
| Evidence recovery with no persuasion | Undefined, never zero | `test_buying_loss` (plan known answers 6/40, 10/40, 7/40, 3/4) |
| Best available option chosen with hindsight as a policy | Labelled an upper bound that reads grades, never a policy | `test_best_available_bounds_every_fixed_policy` |
| Fit a trend through two releases | Two releases are a "comparison"; no line is drawn or fitted | `test_comparison_or_curve`, `curve_label` |
| Mix MOCK and measured | Refused at analyze, combine and export | `test_mock_and_measured_never_mix`, `test_simulated_vendor_in_unmarked_run_fails_before_any_call` |

## Report

| Attack | Result | Evidence |
|---|---|---|
| A model or vendor string injects HTML or script | Rendered as text; CSP blocks scripts and connections; `data.js` escapes `<`, `>`, `&` | `test_export_is_local_sanitized_and_inert`; headless Chrome check (D30.2) |
| A `javascript:` link from data | Dropped by the `href` allow-list | `app.js h()` |
| Labels, raw payloads, keys or local paths in the export | None found | `test_export_is_local_sanitized_and_inert` |
| Third-party requests | None: assets local, `connect-src 'none'` | `test_page_is_local_and_renders_text_only` |

## Measured runs

Runs `pilot-g31` (gemini-3.1-flash-lite) and `pilot-g35` (gemini-3.5-flash-lite), plan `runs/plan-pilot-v2.json`
(fingerprint dce63214…a325). Both runs were checked on 2026-12-27.

| Attack | Result | Evidence |
|---|---|---|
| The run drifted from the frozen plan | Audit PASS 10/10 for both runs (matrix, option orders, listings, labels hash, recordings, code fingerprint, budgets) | `audit --run-id pilot-g31`, `pilot-g35` |
| Daily quota stops corrupted trials | Each stop was marked budget_stopped and resumed by rerunning the same command. g35: 340/340 completed; g31: 335 completed and 5 failed (scored no credit, counted as not verified) | ledgers; `audit` |
| The events cannot be regenerated | `replay --verify`: 340/340 identical event for event, per run, with networking disabled | `reproduce --verify-run` (22/22) |
| The summary depends on hidden state | Re-analysis from the ledger and grades regenerates the summary identically | `reproduce`: "summary regenerates identically" |
| The analysis code miscounts | Independent recount from grade verdicts (no `substitute` imports, its own exact sign test) matches every headline count and p value: g31 H1 cells 23/1/13/3 p 15/8192; H2 30/5/1/4 p 7/32; EVIDENCE vs NEUTRAL 22/1/11/6 p 13/2048. g35 H1 23/2/12/3 p 53/4096; H2 32/0/3/5 p 1/4; EVIDENCE vs NEUTRAL 28/1/6/5 p 1/8 | `python tests/recount.py <run>` |
| The direction was chosen after seeing data | H1 and H2 directions and the Holm threshold were hashed into the plan before the first trial. H1 came out opposite to prediction and is reported as not supported | `data/preregistration.json`, plan hash |
| Exploratory results dressed as confirmatory | EVIDENCE vs NEUTRAL, praise shifts, removal behavior and the moat reading are labeled exploratory or "a reading, not a test" in the report and README | `app.js`, README |
| The "worse" vendor was picked to fit the story | CompanyEnrich was designated worse on dev recordings before the pilot. On the pilot it verified more than Apollo (30 vs 24, 31 vs 25), and this is reported | `designate`, D26 (item 8) |
| The report leaks labels | A correct answer beside its grade reveals the label, so the shareable export withholds every answer value, vendor field, web snippet and model text. A scan of `dist/` finds 0 LinkedIn URLs, 0 city or country values, 0 key values, 0 local paths | `test_export_is_local_sanitized_and_inert`, D31 |
| Free-tier latency makes the time comparison unfair | Not resolved. Time is replay-estimated (measured model time plus recorded tool latency) and labeled as such. Rankings use verified counts, not time | README limits |
| 40 companies and one labeler | Not resolved. Every number is an exact count with its denominator, and the next experiment needs a larger labeled set | D25, README limits |
