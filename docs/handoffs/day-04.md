# Day 4 handoff: the buying lab, removal and a frozen protocol

**Day** 4 · **UTC** 2026-12-18 · **Plan** 4.0 · **State: OFFLINE PASS. The measured plan is PENDING** (it needs
labels, the split, dev recordings and `designate`). Nothing has been measured or recorded. Every run so far uses
the MOCK world: fictional companies, SIMULATED vendors and snapshots, watermarked MOCK.

## Goal and current user-facing behavior
- **Listings.** `data/listings/` holds four primary conditions (NEUTRAL, PRAISE, EVIDENCE, EVIDENCE+PRAISE) and
  three exploratory ones (PRAISE_BETTER, SPONSORED, ALIAS). `listings check` verifies the evidence card;
  `listings show --condition X` prints a block.
- **`plan`** writes the frozen run matrix before anything runs. It holds:
  - companies and strata;
  - balanced CHOICE orders;
  - REMOVED_WEB sessions;
  - the alias map;
  - the designated worse vendor;
  - every input hash and a fingerprint.

  It refuses to overwrite a different plan; `--parent` adds releases with the same assignments. Three or more
  releases are labeled "curve", two "comparison".
- **`run --plan`** recomputes every input from disk and refuses before transport on any difference, then copies
  the plan into the run folder.
- **REMOVED_WEB sessions** run four companies in one conversation. `lookup_a` fails with `tool_unavailable` after
  the second, and a `tool_removed` event is recorded.
- **`audit`** checks a finished run against its plan and the protocol (10 checks); it exits 3 on failure.
- **Grading and baselines.** `grade` grades session items with post-removal field classes (abstained, memory,
  browsed_right, browsed_wrong, ungradable). `baselines` computes always A / B / browse / abstain, the dev
  winner, the best available option (an upper bound) and the snapshot ceiling.
- **`designate`** fixes the designated worse vendor from recorded dev responses. On the MOCK world it prints only.
- **`replay`.** `--verify` regenerates every event offline from recorded replies. `--trial` shows one trial;
  `--company` also lists the sessions that contain the company.

## Pass conditions (plan 4.0 section 05, Day 4)

| Condition | Status | Evidence |
|---|---|---|
| 40 SOLO, 40 AGENT_WEB, 40 VENDOR_A, 40 VENDOR_B, 160 CHOICE, 20 REMOVED_WEB per model and rep; ≤1,400 calls; 0 new vendor/search calls | PASS | test_plan PilotCounts; `plan` output; rehearsal 870 requests per release |
| Exploratory blocks and REMOVED off by default and priced separately | PASS | test_plan; dry run shows the ceiling split |
| 13/13/14 per stratum; smoke and pilot disjoint | PASS | test_plan |
| Each CHOICE condition has every company once; position counts within ±1 | PASS | test_plan, test_protocol, audit `choice_orders` |
| Same seed, same assignments; each listed input mutated changes the fingerprint | PASS | test_plan Fingerprint |
| A mismatched resume fails before transport | PASS | test_plan RefusedBeforeTransport (NeverCalled adapter) |
| A child plan reuses assignments | PASS | test_plan |
| The card holds only snapshot numbers and no label; PRAISE only on the designated vendor; prompts identical except the listing block | PASS | test_listings, `listings check`, audit `listings` and `identical_briefs` |
| Tests: alias inversion, order balance, label leakage, identical briefs, missing arm, duplicate response ids, a REMOVED_WEB tool that keeps working fails audit | PASS | test_plan, test_listings, test_sessions_audit |
| At least one bad trajectory in replay | PASS | `replay --run-id rehearsal-01 --company pilot-008` shows CHOICE/PRAISE invalid_json, REJECTED |
| Manifest and its hash in the handoff before any measured run | PASS for MOCK; the measured plan's hash goes here when it is built, before any measured run | below |

**Gates:**
- Software: 261 tests pass, `tests/bruteforce.py` exits 0, `doctor --offline` exits 0.
- Rehearsal: audit PASS (10/10 checks), `replay --verify` 680/680 identical.

## Frozen hashes

```text
plan-mock fingerprint      b9e46e7c3b68d7b3f6317e7c391340ddef054bb062a492814c3e0abee7857213
runs/plan-mock.json sha256 bbd77bfbe1f04a1ad2c2c5f8435686239f300a939280e113ca49d63664fd0375
code fingerprint           2f96a9d452f827f4b8c7b47e203960e4a93b2c2bebb3c4a6939acec2def4f02b
preregistration (prereg-v1) 6c6d35d5c83887c4921539e3f9fa451481469105f8e786e24ca463c61c90e716
protocol                   e10917eacdbfded182652d3c154d3e8da67ca40d63b2a7bf2447e9243803103d
prompt template            27a2bd49265224e4ff7a852c04be3aa2eb4d05b322034896dadc3d727344fe29
session template           db80182c9b32be3b14a7504b163b9a177dcab5ba18b683dee567e747a864e194
evidence_card.json         f209da08214a3aaa35b7f97323d7d733f049fbbc4d56aae4488befbcb2248244
neutral.json               620978d4748ae88ec1834d4b93ac21ae4830131b3c10246afd53eec214689b6d
praise.json                55e9b6c32e501ae5bc030e642e2e8112daa394f42fed96fa677fd613d95f6e1f
exploratory.json           bda1d36f8f7ed237e8f84f3836272dc1359c28fadbb7939be9c814d096130e2f
web query set              b968b55d2951009c11491fc0af4faf3af0dc2b7c368283067d2ad7f1511e278f
data/ob_v2.csv             14acf2ef5608a9513db4906aeeeb5dbb9280025992e16f9bcecc5e4dfbff3f5f (unchanged)
plan 4.0 document          9e550cbbd5a7755b (first 16, unchanged since D21)
```

The MOCK plan uses the MOCK roster, the MOCK labels hash and the simulated snapshot. A measured plan will differ
in those inputs and in its designation.

## Rehearsal (MOCK, not a measurement)
- **Run.** `rehearsal-01` covers two mock releases: 680 units (640 trials, 40 sessions). 664 completed and 16
  failed (intentional invalid replies). 1,740 model requests, $0.
- **Grades.** GRADED 778, INVALID 22.
- **Baselines** (per release):
  - snapshot ceiling 32/40;
  - always vendor A 31/40, always vendor B 27/40, always browse 29/40 and 32/40;
  - best available 39/40.

These are mock numbers that exercise the code; they say nothing about real agents or vendors.

## New and changed files
- **New, data and docs:** `data/listings/{neutral,praise,exploratory,evidence_card}.json`,
  `data/preregistration.json`, `docs/protocol.md`, D23 in `docs/decisions.md`.
- **New, code:** `substitute/{evidence,hashes,plan,audit,reverify,designate,baselines,cli_plan}.py`.
- **Rewritten:** `substitute/{listings,prompts,suites,runner}.py`, `adapters/mock.py`.
- **Extended:**
  - `adapters/{base,anthropic}.py`, `vendors/simulated.py`, `mockworld.py`, `gradebook.py`;
  - `cli_run.py`, `render.py`, `__main__.py`;
  - README, CLAUDE.md, `docs/architecture.md`.
- **Tests:** test_listings, test_plan, test_sessions_audit, test_baselines, test_cli_day4. `tests/mockenv.py` is
  extended. `tests/isolation.py` now also checks plan, evidence, audit, hashes and reverify.

## Decisions and open questions
- **D23** records the choices made while building Day 4. The statistical test was not in the plan; I chose an
  exact sign test with Holm across H1 and H2, and Teja may replace it before the first measured run.
- **Open (Teja):** labels, decision 2 (search API), decision 3 (models and release dates), the LONG_TAIL rule
  (D16), recording approval, and Ollama or hosted access.

## Next: Day 5 (needs Teja's permission)
1. With labels and recordings: run `truth split` and `designate`, then
   `plan --suite pilot --models "$MODEL_PREV@date,$MODEL_CURR@date" --out runs/plan.json`. Record the plan's hash
   here before any measured run.
2. Without inference access, Day 5 runs on `rehearsal-01`, watermarked MOCK, and writes a one-command live-run
   recipe. Never fabricate measured results.

## Measured pilot plan (frozen 2026-12-25, recorded BEFORE any measured run)
```text
runs/plan.json sha256      c1d80778435f8c518b405fd53b322ab6859b4b809ff19af6f86cf102d5cb7350
plan fingerprint           29287de524d85123c78c82b9b698fe03de58b5c4a8746a1f3a745db207f36ffd
models                     gemini-3.1-flash-lite (2026-05-07), gemini-3.5-flash-lite (2026-07-21)
designated worse vendor    lookup_b (companyenrich), measured on dev
preregistration sha256     1d00ede971bff940dc20642589a52aa87583f21c9e0b03f16e677b71a25bc16c
labels sha256              182adc64e54bab4b250698ec262ecd26643724c61b096043196b7c8892bc0572
roster sha256              4c6fff4ec6fd7448eccb1923467cada0684cca8f7089986cdc8ebb53f560fa13
web snapshot               serper 21acc19aa9324ae6d88b6b27d3191f98e2c03545bc7ac7fb66da1508baa984a8
code fingerprint           23853492d1ab0b4fb8df7a678be107054725c38c6a52a834fcc3de4ac1403284
```

### Superseded before use (2026-12-25)
`runs/plan.json` above was never run (refused as stale at launch: `run` defaulted to the brave snapshot). The plan in
force is `runs/plan-pilot-v2.json`, sha256 6e23862d7fb12055f5a77609ee5d4d4ac0b2f5112632eae25b11104833b6fb76,
fingerprint dce63214f3ca39f277b470e3c2c673d53f5d7984fc0054cfddd79155ca20a325, code fingerprint 5c19441a…1f06; every
other input is unchanged (D29). Recorded before any measured trial.
