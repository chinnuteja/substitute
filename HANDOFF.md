# HANDOFF: current checkpoint

**Updated** 2026-12-27 (IST) · **Plan 4.0 (eight days; D21)** · **Days 1-8: PASS** · details in
`docs/handoffs/day-08.md` (Days 5-8) and earlier day notes.

| | Status |
|---|---|
| **Software** | Complete. 293 tests OK, `tests/bruteforce.py` exit 0, `doctor --offline` ok, `reproduce` 22/22 PASS |
| **Measured study** | Pilot complete: 2 Gemini releases × 40 companies, audited 10/10, replay-verified 680/680, independently recounted |
| **Share-readiness** | Public (D32): repo github.com/TejaTribli/substitute, live report tejatribli.github.io/substitute (values withheld), zip `share/SUBSTITUTE-report.zip`. Outreach is sent by Teja |

## Mandate
On 2026-12-25 Teja handed over every remaining judgment ("finish this as perfect as possible", auto mode) with
four free-tier keys in `.env` (Apollo free plan, CompanyEnrich, Serper, Gemini). Constraints: no Claude API spend,
free tiers only, Apollo paid spend at most about $1-2. Never publish, push or contact anyone (D26). On 2026-12-27
Teja asked for everything pending to be finished until the product is ready to send.

## State
- **Repository.** Committed and pushed to github.com/TejaTribli/substitute (public, `main`); report on `gh-pages` (D32).
- **Snapshot SHA-256:** 14acf2ef5608a9513db4906aeeeb5dbb9280025992e16f9bcecc5e4dfbff3f5f.
- **Labels (D25):** human-labeled, VALID, sha256 182adc64…0572, 60 rows (dev 20, pilot 40), reference date
  2026-06-30 (D26).
- **Recordings (D26):** Apollo and CompanyEnrich on all 60 companies; Serper web snapshot on dev and pilot.
- **Spend:** $0 charged anywhere. List-price equivalents of the recordings: Apollo $1.167720, CompanyEnrich
  $0.587640, Serper $0.24. Gemini free tier: 801 (g31) and 800 (g35) requests.
- **Plan in force (now closed):** `runs/plan-pilot-v2.json`, fingerprint dce63214…a325. `__main__.py` changed after
  the pilot (D31.3), so `run --plan` on it refuses as stale, as intended. A new measured run needs a new plan.

## Results (runs/pilot-summary.json; README "What we found")
- H1 (vendor beats browser) **not supported, opposite direction**: VENDOR_A 24/40 vs AGENT_WEB 36/40 (g31,
  p 15/8192); 25/40 vs 35/40 (g35, p 53/4096). CHANGED: 2/14 vs 11/14 and 3/14 vs 11/14.
- H2 (evidence beats praise) not significant: g31 +4 (p 7/32); g35 −3 (p 1/4).
- Exploratory: the evidence card from Openbenchmarks' aggregates moved first picks to Apollo (9→38, 3→34) and
  raised the buying loss (7→17, p 13/2048; 5→10, p 1/8). Apollo verified 4/14 CHANGED vs CompanyEnrich 9/14. The web
  was never the first pick (0/320). PRAISE moved picks to CompanyEnrich 40/40 in both releases. After vendor removal:
  g31 34/40 verified (browsed), g35 14/40 (56 abstained fields).

## Where things are
- Report: `dist/` (shareable), `share/SUBSTITUTE-report.zip` (the same, zipped), `dist-repro/` (MOCK, from
  reproduce), `dist-mock/` (MOCK rehearsal).
- Write-ups: `README.md`, `docs/skeptical-review.md`, `docs/decisions.md` (D29-D31), `docs/architecture.md`,
  `docs/protocol.md`.
- Regenerate: `python -m substitute export --run-id pilot-g31 --run-id pilot-g35 --out dist --reference-date 2026-06-30`.

## Known issues and limits
- 40 companies, two small models, one labeler (D25), reference-date deviation (D26), free-tier latency confound,
  bounded web snapshot (ceiling 38/40), and a comparison of two releases, not a curve.
- g31 has 5 failed trials (scored no credit, counted as not verified).
- Grade and baselines on measured runs need `--reference-date 2026-06-30` explicitly.

## Never run
- Paid inference, any frontier model, or live browsing; any outreach (only Teja sends messages).

## First follow-up
Teja sends the founder message. The next experiment (README): put a benchmark page with joint-field and
freshness columns in the EVIDENCE condition, freeze a new plan, and rerun on the same 40 companies plus a second
category.
