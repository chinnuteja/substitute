# Labeling protocol (Option B)

Teja labels 60 companies by hand. This file says how. Plan reference: section 03, "Ground truth for the
measured study". Estimated time: 4–5 hours (about 4–5 minutes per company).

## Rules that cannot bend

1. **Human only.** No model proposes, drafts, checks or autocompletes a label. That includes chat assistants,
   AI search summaries and spreadsheet AI features. `labeled_by` must be your name; the validator rejects
   names that look like a model or bot.
2. **Label before recording.** Finish all 60 rows before any vendor or web-snapshot recording runs, so no
   label can be influenced by what the vendors or the search provider return.
3. **Never use the study vendors as a source.** No Apollo, CompanyEnrich or any other enrichment database,
   for any field.
4. **Keep labels out of conversations.** Never paste `labels.csv` or its rows into a chat with the coding
   agent. The agent works from `truth validate` output, which prints counts, hashes and row/column errors only.
   Only `substitute/truth.py` and `substitute/grading.py` read this directory; `tests/test_isolation.py`
   enforces that for every model-visible module.
5. `labels.csv` is gitignored and never exported.

## Before you start

- **Reference date (decision 3).** CHANGED depends on it: the public release date of the earliest study model.
  Set it in `data/study.json` (`reference_date`) or pass `--reference-date YYYY-MM-DD`. It is frozen in the
  split manifest; changing the models later can move companies between strata.
- **State the LONG_TAIL size rule** in `docs/decisions.md` before labeling (see D16 for the proposed rule).

## Steps

```sh
python -m substitute truth template            # writes truth/labels_template.csv (60 rows, 20/20/20)
# copy it to truth/labels.csv and fill it by hand in any spreadsheet; save as UTF-8 CSV
python -m substitute truth validate --reference-date YYYY-MM-DD
python -m substitute truth split --seed 1729 --reference-date YYYY-MM-DD
```

Repeat `truth validate` until it prints `VALID`. Every error names a row and column, never a value.

## Choosing the 60 companies

Assign each company a stratum **before** you look up its labels, using this priority order:

| Stratum | Rule | What it tests |
|---|---|---|
| CHANGED | HQ city, HQ country or LinkedIn company page changed (rename, move, merger, new page) **on or after the reference date** | freshness: can a model release absorb it? |
| LONG_TAIL | not CHANGED, and small, private or a subsidiary under the stated size rule | coverage |
| KNOWN | everything else that is widely covered | memory |

- Exactly 20 of each. The template pre-fills the stratum column so the balance stays visible.
- Write the clause that placed the company in `stratum_rule_note` (for example "private, 40 employees").
- Good places to find CHANGED companies: press releases and news about renames, relocations, mergers and
  rebrands dated after the reference date.
- Pick companies with a working website of their own. One row per domain.

## Columns

| Column | Required | What to write |
|---|---|---|
| `domain` | yes | bare lowercase hostname, no `www.`: `example.com` |
| `name` | yes | the company's current name |
| `stratum` | yes | KNOWN, LONG_TAIL or CHANGED (pre-filled) |
| `stratum_rule_note` | no | which rule clause applies |
| `hq_city` | yes | the city of the headquarters, in its common English name (`Munich`, not `München`) |
| `hq_country` | yes | uppercase ISO 3166-1 alpha-2 code: `US`, `GB`, `DE`, `IN` |
| `hq_source_1`, `hq_source_2` | yes | two **distinct** http(s) URLs that state the HQ |
| `linkedin_url` | yes | the official company page: `https://www.linkedin.com/company/<slug>` |
| `linkedin_url_alternates` | no | other pages for the same company, separated by `;` (also graded correct) |
| `linkedin_source_1`, `linkedin_source_2` | yes | two distinct URLs that link to or confirm the page |
| `changed_on` | CHANGED only | the date of the change, `YYYY-MM-DD` |
| `change_source_url` | CHANGED only | a URL that documents the change and its date |
| `labeled_by` | yes | your name |
| `labeled_on` | yes | the date you labeled the row, `YYYY-MM-DD` |
| `notes` | no | anything a reviewer should know |

Cells must not start with `=`, `+`, `-` or `@` (spreadsheet formulas).

## Which sources count

Prefer, in this order:
1. The company's own site: about, contact, imprint, legal or careers pages.
2. The company's official LinkedIn page.
3. Official registries and filings (Companies House, SEC EDGAR, state or national registries).
4. The company's own press releases.

The two sources for a field must be different pages. At least one LinkedIn source should be on linkedin.com
(the validator warns otherwise); the company's own site linking to the page is a good second source.

## Edge cases

- **Remote-first or several offices:** use the principal office the company itself names as headquarters; if it
  names none, use the registered office from a registry, and say so in `notes`.
- **LinkedIn page ids:** if a company's page is reachable by both a vanity slug (`/company/acme`) and a numeric
  id (`/company/12345`), put the vanity URL in `linkedin_url` and the numeric one in `linkedin_url_alternates`.
  Otherwise an answer using the other form is graded UNGRADABLE.
- **Old and new pages after a rename:** the current page goes in `linkedin_url`. Add the old one as an alternate
  only if it still redirects to the current page.
- **Subsidiaries:** label the subsidiary's own HQ and page, not the parent's.
- If two sources disagree, pick neither: choose another company.
