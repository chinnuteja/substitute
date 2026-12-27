# Day 2 handoff: ground truth, graders, isolation, record/replay and the race table

**Day** 2 · **UTC** 2026-12-17 · **Plan** 3.0 · **State: OFFLINE PASS. Labels PENDING (human work), recording
PENDING (no keys, caps zero, decisions 2–3 open).** Nothing has been measured or recorded.

## Goal and current user-facing behavior
- `race` shows the substitution race in public data:
  - every web agent outscores every database (89.2–95.9% against 66.7–88.5%);
  - the most accurate setup is a web agent at 396x Apollo's median latency and 2x its cost.
- Teja can write, validate and split 60 hand labels without ever showing them to the coding agent.
- The vendor and web-snapshot recorders can be planned and priced with `--dry-run`. They cannot send
  anything without explicit flags, positive caps, checked terms and a key in the environment.

## Repository revision / working-tree fingerprint
Git is initialized with **no commits** (not authorized). Content SHA-256, first 16 hex characters:

```text
14acf2ef5608a951  data/ob_v2.csv              (unchanged; full hash in HANDOFF.md)
ef1391b2da827551  SUBSTITUTE_7_DAY_BUILD.md   (plan 3.0, unchanged)
31d5937aa5b081a0  data/setup_types.json
f22537473b4a1b0b  data/study.json             (reference_date null, models [], caps 0)
b968b55d2951009c  data/websnap_queries.json   (query set q1)
d9d48f8f49c657d0  data/hq_aliases.json        (empty, unfrozen)
5c0ec3a8ada1bd92  truth/schema.json
74d23887e0285fa9  substitute/truth.py
2e64280e6a73b4b0  substitute/grading.py
256d12328fa55a85  substitute/race.py
2a8749168a7fe543  substitute/websnap.py
3d7818f6d9212a6b  substitute/roster.py
1cb19532680670cc  substitute/netsafe.py
fe0946ad24954249  substitute/vendors/base.py
15d41be3ea81eaee  substitute/vendors/apollo.py
ad09175e1689be48  substitute/vendors/companyenrich.py
088b8fd02edf58e1  substitute/vendors/cache.py
9cc774d7ffdbed19  substitute/vendors/record.py
33f7f67070df9258  substitute/__main__.py
b178c3ca438d59ce  substitute/render.py
a7f8ba34699bfcce  substitute/doctor.py
dcdf0a7018c9bdd8  tests/isolation.py
```

New files:
- `substitute/`: iso3166, normalize, fsutil, budget, netsafe, roster, truth, grading, race, websnap, and the
  `vendors/` package (6 files).
- `tests/`: synthetic, isolation, test_truth, test_grading, test_isolation, test_vendors, test_websnap,
  test_race, test_cli_day2.
- `data/`: setup_types, study, websnap_queries, hq_aliases.
- `truth/`: README, SOURCE, schema.json, and the generated `labels_template.csv` (gitignored).

Updated files: `__main__.py`, `render.py`, `doctor.py`, `sources.py`, `CLAUDE.md`, `README.md`,
`docs/architecture.md`, and `docs/decisions.md` (D12–D20 appended).

## What works and how to see it
```sh
python -m substitute race
python -m substitute record --vendor apollo --split dev --dry-run
python -m substitute websnap record --split dev --dry-run
python -m substitute truth template            # already written to truth/labels_template.csv
```

Verified output (head of `python -m substitute race`, exit 0):
```text
The substitution race in public data (provenance: derived).
Snapshot openbenchmarks-company-enrichment-v2@2026-12-15  sha256 14acf2ef5608...  N=873
Base: apollo, the fastest database setup with complete published pricing (median latency, then cost, then id).
Multiples are whole parts of the exact ratios in parentheses; <1x means cheaper or faster than the base.

  setup                type       overall  median ms  latency     batch  cost
  firecrawl_agent      web_agent    95.9%      39617     396x    $34.45    2x   (39617/100 ms, 3445/1699 cents)
```

## Gate checklist (plan Day 2 pass conditions)
| Gate | Status | Evidence |
|---|---|---|
| Validator accepts valid synthetic labels and rejects each seeded defect, including CHANGED without a date, one dated before the reference date, and a 21/20/19 imbalance | PASS | test_truth.Validator (19 defect fragments) |
| Splits: same seed gives the same split; a new seed gives a different one; dev 7/7/6 and pilot 13/13/14; no labels in the manifest | PASS | test_truth.Splits |
| `truth/schema.json` says exactly what the validator enforces | PASS | test_truth.PublishedContract |
| Snapshot replay is byte-identical; a URL outside the snapshot returns `not_in_snapshot`; search ranking is deterministic | PASS | test_websnap |
| Isolation: fails when a prompt builder imports the grader, passes on the real code, covers websnap and vendors | PASS | test_isolation, plus a mutation check on a scratch copy (direct import, dynamic import and path string all caught) |
| A simulated vendor or snapshot cannot run outside mock; a replay is byte-identical; a recorded failure replays as a failure | PASS | test_vendors, test_websnap |
| A zero cap sends zero vendor requests and zero search requests (fake transport) | PASS | test_vendors, test_websnap |
| `race`: Firecrawl 396x (39617/100) and 2x (3445/1699); incomplete prices excluded with the reason shown | PASS | test_race, test_cli_day2 |
| Live guards: no `--allow-paid` gives exit 2; zero caps exit 2; unchecked terms exit 2; a missing key exits 4 before any request | PASS | test_cli_day2 |
| If recorded: counts, dates, cache hash, per-vendor dev accuracy by stratum, `answer_reachable` on dev | **NOT RUN** | No labels, no keys, caps zero |

## Commands actually run
- `python -m unittest discover -s tests -v`: **128 tests, OK** (48 from Day 1, 80 from Day 2).
- `python tests/bruteforce.py`: apollo 22, companyenrich 67, SKIP 6, UNRESOLVED 25 (unchanged).
- `python -m substitute doctor --offline`: OK. Credentials absent; labels absent; all caps 0.
- `python -m substitute truth validate --reference-date 2026-11-17`: exit 2, `truth/labels.csv not found`
  (expected; the labels are human work).
- Both `record` dry runs and the `websnap record` dry run: exit 0, 0 calls (caps 0). The websnap price is
  shown as unknown.

## Pending and why
1. **Labels (Option B), human only.** Teja fills `truth/labels.csv` following `truth/README.md`, taking about
   4–5 hours. Two things come first:
   - the reference date (decision 3), which CHANGED depends on;
   - confirming or replacing the proposed LONG_TAIL size rule (D16).
2. **Recording.** Both vendors and the web snapshot. Each needs:
   - labels finished first;
   - a key in the environment;
   - an approved cap;
   - checked terms.

   The web snapshot also needs decision 2 (search provider and its price with a source). Record dev first,
   inspect 5 companies by hand, then record pilot.
3. **Alias table.** It is built from dev labels and dev answers, then frozen before pilot. It is empty and
   unfrozen now, and pilot grading refuses an unfrozen table.
4. **Apollo not-found shape** (D15). Confirm it by hand on the dev recording.
5. **Simulated vendor and snapshot.** They exist as test fixtures (`tests/synthetic.py`), and the guards are
   in the package. Day 3 moves them into the package for mock runs. They stay out of `get_adapter`, so the
   CLI can never pick them for a measured run.

## Next
Day 3 (needs Teja's explicit permission): the tool host, arm builders, the JSON action loop, and mock, manual,
Ollama and hosted adapters. The mock smoke can run on a synthetic roster with simulated vendors and snapshots
before labels exist. A measured smoke needs labels, recordings and model access.
