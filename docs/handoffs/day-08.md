# Days 5-8 handoff (2026-12-25 to 2026-12-27)

Days 5-8 ran together under Teja's autonomous mandate of 2026-12-25 (D26). This note consolidates them.

## Day 5: measured pilot (gates: PASS)
- Plan `runs/plan-pilot-v2.json` (fingerprint dce63214…a325) replaced `runs/plan.json` before any trial (D29).
- `pilot-g35` (gemini-3.5-flash-lite): 340/340 completed, one daily-quota stop, resumed.
- `pilot-g31` (gemini-3.1-flash-lite): 335 completed and 5 failed, over two quota stops, resumed.
  The scheduled resume died with the session, so the run was resumed by hand on 2026-12-27.
- Both runs: audit PASS 10/10, graded (`--reference-date 2026-06-30`), baselines written, and `replay --verify`
  340/340 identical.
- Spend: $0 charged. The Gemini free tier covered 800 and 801 requests.

## Day 6: analysis (gates: PASS)
- `analyze --run-id pilot-g31 --run-id pilot-g35 --reference-date 2026-06-30 --out runs/pilot-summary.json`.
- `tests/recount.py` recounts the headline from grade verdicts with no `substitute` imports. It matches every
  count and exact p value (docs/skeptical-review.md, Measured runs).
- Provider removal from the comparison (`card.py`) reproduces the known answer: $2.81–$22.76 at hq-linkedin-15.

## Day 7: report (gates: PASS)
- `export --run-id pilot-g31 --run-id pilot-g35 --out dist --reference-date 2026-06-30` writes the measured report.
- The shareable default withholds answer values, vendor fields, web snippets and model text (D31.2). A leak scan
  found 0 key values, 0 local paths, 0 truth paths and 0 answer values.
- Checked in headless Chrome at 1440 px and 390 px. The console is clean. Founder deep links work
  (`#f=openbenchmarks&m=…`).
- Fixed: the evidence-recovery shape mismatch, the curve chart's negative range, and KPI overflow.

## Day 8: packaging (gates: PASS)
- `__main__.py` dispatches `cli_plan.COMMANDS` (export and reproduce wired, D31.3).
- `reproduce --offline --out dist-repro --verify-run pilot-g31 --verify-run pilot-g35 --reference-date 2026-06-30`:
  22/22 PASS.
- README rewritten with the findings, limits, the 60-second report, check-it-yourself steps and attribution.
  Screenshot: `docs/img/report-openbenchmarks-view.png`.
- Full suite: 293 tests OK. `tests/bruteforce.py` exit 0. `doctor --offline` ok.

## Never run / not done
- Nothing was published, pushed, committed or sent to anyone. Git has no commits.
- No paid inference and no frontier model. The web arm is a recorded snapshot, not live browsing.
- `--include-values` exports are local review only.

## First follow-up
Teja decides whether and how to share `dist/` (zip: `share/SUBSTITUTE-report.zip`). The next experiment is in the
README: put a benchmark page with joint-field and freshness columns in the EVIDENCE condition, freeze a new plan,
and rerun.
