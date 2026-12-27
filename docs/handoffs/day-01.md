# Day 1 handoff: a trustworthy decision engine and the evidence gap

**Day** 1 · **UTC** 2026-12-17 · **State: OFFLINE PASS**. Day 1 has no live component, so every gate is offline.

## Goal and current user-facing behavior
A founder can reproduce a surprising purchase decision from public aggregates, offline. They
can also see where aggregates stop being enough: HQ + LinkedIn at 7¢ is UNRESOLVED, and one
yes/no question settles it ("at least 121 more").

## Repository revision / working-tree fingerprint
Git was initialized locally. **No commits** have been made, because commits are not yet
authorized. Content SHA-256, first 16 hex characters:

```text
14acf2ef5608a951  data/ob_v2.csv            (full: 14acf2ef5608a9513db4906aeeeb5dbb9280025992e16f9bcecc5e4dfbff3f5f)
b724195c63f9e4d1  data/witnesses.json
2038c9347e457433  substitute/scoring.py
fb658478f22a06b7  substitute/witnesses.py
b489fc3c35b2d875  substitute/grid.py
29af91c84b23a070  substitute/schema.py
5cbcf0e2e8042efb  substitute/sources.py
86bf23bce13f495a  substitute/__main__.py
4393250e3c51adb9  substitute/doctor.py
ebbf8cfae5710969  substitute/render.py
2854a91353c7a470  tests/bruteforce.py
c6cc277c7dc2ad7b  SUBSTITUTE_7_DAY_BUILD.md  (byte-identical copy of the original .txt brief)
6a6634290dbb785c  runs/grid.json            (generated, ignored)
```
Changed files: everything is new. That covers `substitute/` (9 modules), `tests/` (5 test
modules and bruteforce), `data/`, `docs/`, `CLAUDE.md`, `README.md`, `.gitignore` and
`.gitattributes`.

## What works and how to see it
```sh
python -m substitute explain --case hq-linkedin-07
```

## Gate checklist
| Gate | Status | Evidence |
|---|---|---|
| Snapshot SHA-256 = plan | PASS | test_snapshot.FrozenBytes, doctor |
| 13 unique setups, 2 eligible, 11 excluded, 3 incomplete prices | PASS | test_scoring.SnapshotEligibility |
| HQ+LinkedIn: Apollo 712–790, CE 582–637, lead ≥ 75 | PASS | margin = 75 exactly |
| Employees+LinkedIn: 640–723 vs 760–815, CE leads by ≥ 37 | PASS | margin = 37 |
| HQ+emp+LinkedIn: 562–723 vs 524–637, UNRESOLVED | PASS | |
| Value: SKIP@1, CE@3, UNRESOLVED@7 (A [3285,3831], CE [3219,3604]), Apollo@15 | PASS | |
| Threshold@7: 844¢ premium, ≥121, exact question text, SKIP ruled out, exact division is a tie | PASS | premium_threshold(844,4) = (212, tie) |
| Witnesses@7: W1 730/630 CE by $1.44; W2 780/620 Apollo by $2.76; labeled illustrative | PASS | bins rebuilt into rows and recounted |
| Median cap 99 → NO_ELIGIBLE; 100 → only Apollo | PASS | both objectives |
| Budget 1698 excludes Apollo; 1699 includes | PASS | |
| Bad inputs: empty/duplicate fields, negative costs, malformed numbers, duplicate ids | PASS | library + CLI (exit 2, no traceback) |
| Order invariance (reversed rows) | PASS | 5 decisions, canonical JSON compared |
| Grid 22 Apollo / 67 CE / 6 SKIP / 25 UNRESOLVED; unresolved 15/7/3 | PASS | |
| Grid confirmed by independent brute force | PASS | tests/bruteforce.py, run before scoring.py existed; agrees per scenario |
| Bounds formula = observed min/max for binary masks, cohorts 1–4, fields 1–3 | PASS | test_grid.BoundsFormulaByEnumeration |
| doctor: versions, modes, credential presence without values | PASS | test plants a fake key and checks it never appears |
| Help text on every command | PASS | test_cli.test_help_everywhere |

## Commands actually run
- `python tests/bruteforce.py`, before implementation: exit 0. Output: apollo 22,
  companyenrich 67, SKIP 6, UNRESOLVED 25; hq-employees 15, hq-linkedin 7, hq-industry 3.
- `python -m unittest discover -s tests`, before implementation: 11 tests, 7 failures and
  4 errors (expected: the module did not exist).
- `python -m unittest discover -s tests -v`: **48 tests, OK**, exit 0.
- `python -m substitute doctor`: OK, exit 0. `decide` (accuracy and value --json): exit 0.
  `explain --case hq-linkedin-07`: exit 0. `grid --out runs/grid.json`: exit 0.
- `decide --fields hq,hq` → exit 2, "duplicate field(s): hq". `--budget-cents -1` → exit 2.

### Verified CLI output (excerpt)
```text
$ python -m substitute decide --fields hq,linkedin --ms 200 --budget-cents 1700 --objective accuracy
Eligible (2): apollo, companyenrich
Excluded (11): ...
  apollo          712-790  cost 1699 cents
  companyenrich   582-637  cost 855 cents
WINNER: apollo  (worst case beats every rival's best case by 75 companies)

$ python -m substitute explain --case hq-linkedin-07
UNRESOLVED (intervals overlap). Missing comparison(s):
  apollo [3285, 3831] vs companyenrich [3219, 3604]  (overlap)
Question that settles it: "Did Apollo return at least 121 more companies with both fields correct?"
  Apollo costs 844 cents more. At 7 cents per complete record (844 / 7 = 120 remainder 4) ...
  Field totals allow a difference from 75 to 208, so either answer is possible.
  World 1 ... apollo joint 730 bins [730, 65, 60, 18] net 3411 / companyenrich joint 630 net 3555 -> CompanyEnrich by $1.44
  World 2 ... apollo joint 780 net 3761 / companyenrich joint 620 net 3485 -> Apollo by $2.76

$ python -m substitute grid --out runs/grid.json
Outcomes: companyenrich 67, UNRESOLVED 25, apollo 22, SKIP 6
Unresolved by pair: hq-employees 15, hq-linkedin 7, hq-industry 3
```

## Hashes, runs, models
Snapshot: see above. Truth, protocol, descriptions and prompts do not exist yet (Days 2–4).
No run IDs exist. No models have been used.

## Vendor recordings
None.

## Evidence types
All Day 1 numbers are **derived** from public aggregates. Witness worlds are **illustrative**.
Nothing has been recorded or measured. Remaining authorized spend: vendor $0, inference $0.

## Decisions
See docs/decisions.md D1–D10. The main ones: founded is rejected (871 denominator), touching
bounds are a tie, the curated witnesses live in data/witnesses.json, and there are no commits
without authorization.

## Preflight (2026-12-17)
Python 3.13.5, Git 2.55, Node 24. Playwright is absent and optional. Ollama is absent: no
binary and no loopback server. ANTHROPIC_API_KEY, APOLLO_API_KEY and COMPANYENRICH_API_KEY
are all absent. The live Openbenchmarks V2 page matched the snapshot for Apollo and
CompanyEnrich. The model-only baseline is GPT-6.3 Astra at 49.0%.

## Open decisions for Teja (asked once, not blocking)
1. Ground truth: Option A (the public HF examples, only if ≥ 60 usable rows and the terms
   allow it) or Option B (Teja hand-labels 60 companies, about 3–4 hours).
2. Study vendors: apollo + companyenrich by default. Teja checks each vendor's terms on
   storing responses and publishing results.
3. Models and spend caps: two generations from one provider, or two local Ollama models.
   Default caps are zero.

## Known bugs / blocked
No known bugs. Not run: a fresh read-only skeptical review pass (planned for Day 7 and
recommended at Day 2 start). Witnesses for 3+ fields are not built (documented). Nothing is
blocked for Day 2's offline work.

## Next action
First unfinished item: Day 2 step 1, the `truth template` and `truth validate` commands with
a synthetic valid file and seeded defects, written test-first.
Next command:
```sh
python -m unittest discover -s tests -v
```

## Paste-ready prompt for a fresh session
```text
Continue SUBSTITUTE. Read CLAUDE.md, HANDOFF.md, docs/handoffs/day-01.md and sections 03, 04
and Day 2 of SUBSTITUTE_7_DAY_BUILD.md. Inspect git status and verify the Day 1 checkpoint on
disk (run the tests). Then execute Day 2: truth template/validate/split, graders, label
isolation test, vendor adapter interface, record/replay cache, simulated vendors, and
record --dry-run. Test first, inspect outputs, update the handoff. No paid calls or publishing.
```
