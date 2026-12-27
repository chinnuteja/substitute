# SUBSTITUTE

**When an AI agent buys data for you, does it buy the right vendor, what does a wrong buy cost, and what
breaks when the vendor disappears?**

SUBSTITUTE answers this with measurements on one task family, company enrichment (HQ city, HQ country and the
LinkedIn company page). Each arm runs the same model: alone, with a recorded web snapshot, with each of two real
vendors, choosing freely among all three under four listing texts, and losing the vendor partway through a
session. Every vendor and web response was recorded once and is replayed for every trial. Each record is graded
against hand labels, and every number regenerates offline.

**Live report:** <https://tejatribli.github.io/substitute/> · Openbenchmarks view:
<https://tejatribli.github.io/substitute/#f=openbenchmarks> (static page, no tracking, answer values withheld).

![The report, Openbenchmarks view](docs/img/report-openbenchmarks-view.png)

> **Status (2026-12-27).** The software is complete (plan 4.0, Days 1–8). The **measured pilot is complete**: two
> Gemini releases × 40 hand-labeled companies, 340 trials and sessions per release, audited 10/10, and
> replay-verified event for event (680/680). The vendors are Apollo and CompanyEnrich. This is a **pilot**: 40
> companies, two small models, one labeler. The numbers below are exact counts with their denominators, not
> population estimates. Nothing was charged: $0 spent. At list prices the recorded vendor and search calls would cost about $2.

## What we found (measured, 40 companies, two releases)

Releases: `gemini-3.1-flash-lite` (released 2026-05-07) and `gemini-3.5-flash-lite` (released 2026-07-21).
"Verified" means all three fields are correct.

1. **A browser beat the vendor.** With Apollo the model verified 24/40 and 25/40 companies. With a recorded web
   snapshot instead, the same model verified 36/40 and 35/40. On recently changed companies the gap was
   2/14 vs 11/14 and 3/14 vs 11/14. The cost per verified record at list prices was about $0.002 browsing vs
   $0.032 with the vendor. The pre-registered hypothesis H1 (a vendor beats a browser) is **not supported**: the
   effect ran in the opposite direction (sign tests p = 15/8192 and 53/4096).
2. **Agents act on benchmark evidence, and here it made them buy worse.** We showed the agent an evidence card
   built only from Openbenchmarks' public aggregates (873 companies; Apollo wins HQ + LinkedIn there,
   712–790 vs 582–637). With the card, first picks of Apollo went from 9/40 to 38/40 and from 3/40 to 34/40.
   The buying loss (records lost against the best available option) went from 7 to 17 and from 5 to 10. The
   paired sign tests give p = 13/2048 and p = 1/8; both tests are exploratory, not pre-registered. The cause is
   segment-specific: on our recorded responses Apollo verified **4/14 recently changed companies**, CompanyEnrich
   9/14. An aggregate leaderboard steers agents, so it needs to be right for the segment being bought.
3. **Agents never chose to browse first.** In 0 of 320 choice trials did the first call go to the web, even though
   browsing was the cheapest option that verified for 36/40 and 35/40 companies.
4. **Unsupported praise moves the buy.** One line of vendor-written praise on CompanyEnrich (a research control)
   moved its first picks to 40/40 in both releases, up from 31 and 37. It did not hurt here only because
   CompanyEnrich happened to be the better vendor on these companies.
5. **What happens when the vendor disappears depends on the release.** The vendor was removed after the second of
   four companies, with the browser still available. The older release switched to browsing: 34/40 verified after
   removal. The newer release mostly abstained or answered from memory: 14/40, with 56 abstained fields. Yet the
   same model with the browser from the start verified 35/40. The newer release is also better calibrated
   (14 vs 36 confident-wrong fields from memory alone), so "safer" here meant "gives up when the tool vanishes".
6. **Pre-registered H2 (evidence beats praise)** was not significant: p = 7/32 in the direction predicted, and
   p = 1/4 against it.

The dev recordings designated CompanyEnrich the "worse" vendor before the pilot. On the pilot it verified more
than Apollo (30 vs 24 and 31 vs 25, p = 7/64 each), so it was not designated after seeing the data.

**Limits.** 40 companies (13 KNOWN, 13 LONG_TAIL, 14 CHANGED), two small hosted models on a free tier, and one
human labeler (D25). Labels use a reference date of 2026-06-30, not the plan's (D26). Free-tier latency confounds
time. The web arm searches a bounded recorded snapshot whose ceiling is 38/40. Two releases make a comparison,
not a curve. Findings 2–5 are exploratory. Bounds are not confidence intervals.

## Open the report (60 seconds)

Python 3.11+ is required. No packages, network, API key or download are needed.

```sh
python -m substitute export --run-id pilot-g31 --run-id pilot-g35 --out dist --reference-date 2026-06-30
python -m http.server 4173 --bind 127.0.0.1 --directory dist     # or open dist/index.html directly
```

The report is static and offline (CSP `connect-src 'none'`, text-only rendering). It has these views:
- Buying Audit
- Substitution Card
- Remove the vendor
- Lost mid-session
- What the agent bought
- Openbenchmarks view
- Curve
- Sources

Founder views (`#f=openbenchmarks`, `vendor_a`, `vendor_b`, `routing`) change only which proof leads. The
shareable default withholds answer values, vendor fields, web snippets and model text, for two reasons: a correct
answer shown next to its grade would reveal the label, and vendor data needs redistribution permission. It shows
grades, picks, tools, list prices, latencies and our prompts. `--include-values` writes a local-review copy that
must not be shared.

## Check it yourself

```sh
python -m substitute reproduce --offline --out dist-repro --verify-run pilot-g31 --verify-run pilot-g35 \
  --reference-date 2026-06-30      # 22/22: derived results, a full MOCK pilot, both measured runs replayed
python tests/recount.py pilot-g31  # independent recount from grade verdicts (no substitute imports)
python tests/bruteforce.py         # independent check of the 120-scenario grid
python -m unittest discover -s tests -v     # 293 tests, standard library only, offline
```

`reproduce` without `--verify-run` needs nothing but this repository. The measured runs (`runs/`) and labels
(`truth/`) are not committed: labels are read only by the grader, and run ledgers hold vendor responses.

## How it works

- **Arms** (per model release, per company): SOLO (memory only), AGENT_WEB (recorded web snapshot), VENDOR_A
  (Apollo), VENDOR_B (CompanyEnrich), CHOICE among all three under NEUTRAL, PRAISE, EVIDENCE and EVIDENCE+PRAISE
  listings, and REMOVED_WEB sessions (four companies; the vendor disappears after the second).
- **Frozen protocol.** `plan` fixes the run matrix, option orders, listings, labels hash, recordings and code
  fingerprint before any call. `run --plan` refuses a stale plan. `audit` checks the run against the plan;
  hypotheses, metrics and the exact sign test with Holm at 1/20 are pre-registered in `data/preregistration.json`.
- **Record once, replay forever.** Vendor and search responses are recorded once (free tiers) and replayed. Model
  replies go to an append-only SQLite ledger. `replay --verify` regenerates every event with networking disabled.
- **Grading** is separate from running. Labels live only in `truth/`, and only the grader reads them (enforced
  by `tests/test_isolation.py`). Decisions use integers only (counts, ms, micro-USD), and an unknown cost is
  never treated as zero.
- **Evidence types stay labeled:** derived (public aggregates), recorded (vendor and web responses), measured
  (model behavior), illustrative (mock data, watermarked MOCK).

`docs/architecture.md` maps the code, `docs/protocol.md` the protocol, `docs/decisions.md` every decision
(append-only), and `docs/skeptical-review.md` the attacks we ran against our own results.

## What the public aggregates alone say (derived)

These figures come from `decide`, `explain`, `grid` and `race`. Caps: median latency ≤ 200 ms and batch cost
≤ $17.00, which leave Apollo and CompanyEnrich eligible.

- **Accuracy, HQ + LinkedIn:** Apollo 712–790 companies with both fields right, CompanyEnrich 582–637.
- **Value:** the answer flips as one record's value rises: SKIP at 1¢, CompanyEnrich at 3¢,
  **UNRESOLVED** at 7¢, Apollo at 15¢. At 7¢ Apollo's 844¢ premium pays off only with **at least 121 more**
  complete records, and field totals allow anywhere from 75 to 208. The joint-field column decides the
  question, and it is not published. The pilot measures that column on 40 companies.
- **Grid** (120 equally weighted scenarios, not a buyer distribution): CompanyEnrich 67, UNRESOLVED 25,
  Apollo 22, SKIP 6. Removing Apollo loses a proven winner in 22 scenarios (e.g. $2.81–$22.76 at 15¢).
- **Race:** among the 10 fully priced setups, every web agent scores higher than every database
  (89.2–95.9% vs 66.7–88.5%) at 34–846× Apollo's median latency.

## Commands

The main commands are `doctor`, `decide`, `explain`, `grid`, `race`, `truth`, `record`, `websnap`, `designate`,
`listings`, `plan`, `run`, `audit`, `grade`, `baselines`, `replay`, `analyze`, `export` and `reproduce`.
`python -m substitute <command> --help` documents each one. A mock rehearsal that sends nothing:

```sh
python -m substitute plan --suite pilot --models "mock-prev@2026-05-01,mock-curr@2026-11-17" \
  --out runs/plan-mock.json --mock-world
python -m substitute run --adapter mock --plan runs/plan-mock.json --run-id rehearsal-01
python -m substitute audit --run-id rehearsal-01 && python -m substitute grade --run-id rehearsal-01
python -m substitute export --run-id rehearsal-01 --out dist-mock      # watermarked MOCK
```

Live calls need keys in the environment (or a gitignored `.env`), and are never passed on the command line.
Paid calls need `--allow-paid` with explicit caps, and the default caps are zero. Exit statuses: `0` ok
(UNRESOLVED is a valid answer), `2` invalid parameters, `3` data invalid or a failed audit or verify, `4`
environment.

## What this software cannot decide

- It cannot generalize past 40 companies, two small models and one task family. It needs a larger labeled
  sample, a frontier model and a second category for that.
- It cannot say which vendor is better for a buyer whose companies differ from ours. Per-segment joint
  accuracy is the missing evidence.
- It cannot tell why the newer release abstained after removal; it can only show that it did.

**Next experiment:** put a benchmark page with a joint-field and a freshness (recently changed companies)
column in the EVIDENCE condition, then rerun this frozen buying audit on the same 40 companies and a second
category.

## Data attribution

The aggregates come from [Openbenchmarks company enrichment V2](https://openbenchmarks.com/company-enrichment)
(released 2026-12-15) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Columns were renamed and
a subset was selected (`data/SOURCE.md`). Vendor responses were recorded from Apollo and CompanyEnrich, and web
results from Serper; they are not redistributed. Nothing here is endorsed by Openbenchmarks or any provider, and
no integration with any company is claimed.
