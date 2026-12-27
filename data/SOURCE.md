# data/ob_v2.csv: provenance

| Item | Value |
|---|---|
| Upstream | Openbenchmarks, company enrichment V2 tables: https://openbenchmarks.com/company-enrichment |
| Release | Version 2, released 2026-12-15 (page changelog "2026-12-15 V2"; table measured 2026-12-12) |
| Licence | Creative Commons BY 4.0: https://creativecommons.org/licenses/by/4.0/ |
| Terms | https://openbenchmarks.com/legal/terms (page dated 2026-12-17) |
| Cohort | N = 873 private companies; founding year checked for 871 |
| File SHA-256 | `14acf2ef5608a9513db4906aeeeb5dbb9280025992e16f9bcecc5e4dfbff3f5f` (UTF-8, no BOM, LF, one trailing newline) |
| Extracted | 2026-12-17 from SUBSTITUTE_7_DAY_BUILD.md section 03, verbatim |

## Attribution

Aggregates from Openbenchmarks company enrichment V2, licensed CC BY 4.0. Source:
https://openbenchmarks.com/company-enrichment. This is not an endorsement by Openbenchmarks
or by any provider. Per the terms, provider scores are not presented as endorsements by the
providers, and the scores are not claimed to measure anything beyond the published methodology.

## Modifications

- A compact selection of columns, renamed: `id`, `median_ms`, `batch_cents` (total published
  list-price cost for the cohort, in US cents), `partial_price` (1 = incomplete published
  price), `overall_pct`, and correct-field counts `hq`, `industry`, `employees`, `founded`,
  `linkedin`.
- Setup names lowercased to ids (for example, "Apollo Enrichment" became `apollo`).
- The 873 per-company answer rows are private and unavailable. They are not reconstructed,
  and nothing here implies we have them.

## Spot check against the live page (2026-12-17)

The live V2 page agrees with the snapshot for the two default study vendors:
Apollo HQ 795/873, LinkedIn 790/873, median 100 ms, cost $16.99; CompanyEnrich HQ 637/873,
LinkedIn 818/873, median 183 ms, cost $8.55. The live page labels the cost column per setup.
It does not itself say "total for the cohort". We follow the plan's definition (§03).

## Model-only baseline (context only, not a study arm)

Read from the live page on 2026-12-17: "With no search, GPT-6.3 Astra gets 49.0% of checked
fields right on the same 873 companies, from its own knowledge." The page states the
baseline is not ranked on the board, and gives no per-field scores. Model: **GPT-6.3 Astra**.
Score: **49.0%** of checked fields.

## If the live board changes

Keep this file and its hash. Version any new snapshot as a separate file with its own hash
and its own SOURCE entry.
