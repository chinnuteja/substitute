# Day 3 handoff: run agents through a bounded experiment

**Day** 3 · **UTC** 2026-12-18 · **Plan** 4.0 · **State: OFFLINE PASS. Real-model smoke PENDING (no local Ollama,
hosted needs approval, prices and a key). Measured smoke PENDING (no labels, no recordings).** Nothing has been
measured or recorded. Every run so far uses the MOCK world: fictional companies, SIMULATED vendors and snapshots,
watermarked MOCK.

## Goal and current user-facing behavior
- One command runs a suite of trials through a model adapter: `run --adapter mock|manual|ollama|anthropic`.
  The smoke suite is 3 dev companies × SOLO, AGENT_WEB, VENDOR_A and CHOICE-NEUTRAL, at most 36 model calls.
- Each event is persisted before the next call. A run resumes safely; a finished trial never re-runs.
- `grade --run-id` grades separately and writes `runs/<run>/grades.json`; it prints counts, never label values.
- `replay --run-id --company` shows each trajectory:
  - the option order and the CHOICE pick;
  - the prompt hash;
  - each model reply;
  - each tool call with input, replayed output, provenance, cache key or snapshot provider, list price and
    recorded latency;
  - the summary and the grade.
- Manual mode exports prompts (`pending.jsonl`) and imports replies verbatim.
- Ollama and hosted dry runs report trial and call ceilings and the maximum charge, and send nothing.

## Repository revision / working-tree fingerprint
Git is initialized with **no commits** (not authorized). Content SHA-256, first 16 hex characters:

```text
14acf2ef5608a951  data/ob_v2.csv              (unchanged)
9e550cbbd5a7755b  SUBSTITUTE_7_DAY_BUILD.md   (plan 4.0, unchanged since D21)
08c92b7564ad4707  substitute/protocol.py
0e1898c8f8d015c5  substitute/listings.py
e0c58e25dd1ea286  substitute/prompts.py
ef55900cd29b0e7c  substitute/tools.py
c9b523442083ab1e  substitute/suites.py
d14c02e928c4403f  substitute/ledger.py
fab4af9c47cc3345  substitute/runner.py
163633080d40c6b6  substitute/adapters/base.py
58cd56dbf6daefb3  substitute/adapters/mock.py
f1d41a9b3f809db4  substitute/adapters/manual.py
a1f9c1937b07773e  substitute/adapters/ollama.py
368dece00707ec2e  substitute/adapters/anthropic.py
b8a6637a67854d7d  substitute/adapters/http.py
ff0c578f508e03e3  substitute/vendors/simulated.py
b4c634708b291d1b  substitute/mockworld.py
1e9c030d2130e704  substitute/gradebook.py
d2f77dba60b92120  substitute/cli_run.py
49bbf77715569ad7  substitute/__main__.py
42c9841a12c6633c  substitute/render.py
ca1a6ed2e5c891d0  substitute/doctor.py
b460788dc09c804d  substitute/sources.py
4a1e672c181f5922  tests/isolation.py
```

The code fingerprint the runner writes into each manifest (all `substitute/**/*.py`):
`d523bdc8ddb963d2d9dd2c2fd6ed4092f07d4a706717aea8a7084a5b87f7cd4b`.

New files:
- `substitute/`: protocol, listings, prompts, tools, suites, ledger, runner, mockworld, gradebook and
  cli_run; the `adapters/` package (`__init__`, base, mock, manual, ollama, anthropic, http);
  `vendors/simulated.py`.
- `tests/`: mockenv, test_protocol, test_tools, test_runner, test_adapters and test_cli_day3.

Updated files: `__main__.py` (run, replay and grade wired in; exit 3 for missing recordings or simulated
data), `render.py`, `doctor.py` (agent modes), `sources.py` (`runs_root()`, `SUBSTITUTE_RUNS_DIR`),
`tests/isolation.py` (protocol, listings and suites are now model-visible), `CLAUDE.md`, `README.md`,
`docs/architecture.md`, and `docs/decisions.md` (D22).

## What works and how to see it
```sh
python -m substitute run --adapter mock --suite smoke --run-id mock-01
python -m substitute grade --run-id mock-01
python -m substitute replay --run-id mock-01 --company dev-001
python -m substitute run --adapter manual --suite smoke --export-only --mock-world
python -m substitute run --adapter ollama --model llama3.1:8b --suite smoke --dry-run
python -m substitute run --adapter anthropic --model "$STUDY_MODEL" --suite smoke --dry-run
```

Verified output of `grade --run-id mock-01` (MOCK, policy `diligent`; exit 0):
```text
  arm/condition            trials  verified  invalid  not graded  confident-wrong fields
  AGENT_WEB/NEUTRAL             3         3        0           0                       0
  CHOICE/NEUTRAL                3         2        0           0                       2
  SOLO/NEUTRAL                  3         0        0           0                       0
  VENDOR_A/NEUTRAL              3         2        0           0                       2
```
These numbers describe scripted mocks on SIMULATED data and say nothing about real agents or vendors.

## Gate checklist (plan 4.0 Day 3 pass conditions)
| Gate | Status | Evidence |
|---|---|---|
| Mock 1 calls `lookup_a`, receives the replayed record, answers correctly | PASS | test_runner.FiveMockScenarios.test_1 (event sequence checked) |
| Mock 2 answers wrong and fails (confident-wrong) | PASS | test_2 |
| Mock 3 abstains: ABSTAINED, not wrong, never confident-wrong | PASS | test_3 |
| Mock 4 runs AGENT_WEB: search, fetch a snapshot page, answer; the trace shows queries, URLs, recorded latency and list cost | PASS | test_4 (also `answer_reachable`) |
| Mock 5 runs CHOICE: picks web first, then `lookup_b`; the trace records the order, pick `web` and both options | PASS | test_5 |
| SOLO cannot call a tool; VENDOR arms cannot browse | PASS | test_tools, test_runner.RejectionsEndTrials |
| Rejections: unknown tool, cross-company domain, repeated vendor call, third `web_search`, fifth CHOICE call, invalid JSON, oversized response | PASS | test_protocol, test_tools, test_runner |
| An off-snapshot `web_fetch` is counted as `not_in_snapshot`, not a crash | PASS | test_tools |
| Simulated timeout, rate limit, 5xx and bad response leave inspectable states | PASS | test_runner.FaultsLeaveInspectableStates, test_adapters |
| Mid-run termination: the open request is visible; resume creates zero duplicate completed attempts and keeps the old attempt | PASS | test_interrupt_then_resume_without_duplicates |
| An interrupted billed request becomes `uncertain`, counts at its upper bound, and is not retried silently | PASS | test_billed_interrupt_is_uncertain_and_not_retried_silently |
| A zero budget sends zero paid requests (fake transport fails if called) | PASS | test_zero_budget_sends_zero_paid_requests |
| A simulated vendor in a run not marked mock fails before any call, with no ledger created | PASS | test_simulated_vendor_in_unmarked_run_fails_before_any_call |
| The final trace holds request, response, tool input, replayed output, grade and provenance label | PASS | test_runner.FinalTrace, `replay` output |
| Label isolation covers every new model-visible module | PASS | test_isolation, plus a mutation check on a scratch copy (grader import in runner, mockworld import in suites, label path in manual, dynamic import in listings: all caught) |
| Real model smoke (Ollama or hosted) | **PENDING** | Ollama not installed. Hosted needs approval, prices with a source, positive caps and a key. |
| Measured smoke on dev companies | **PENDING** | No labels, no split manifest, no recordings |

## Commands actually run
- `python -m unittest discover -s tests -v`: **197 tests, OK**. That is 128 from Days 1–2 and 69 new:
  test_protocol 15, test_tools 12, test_runner 24, test_adapters 12, test_cli_day3 6.
- `python tests/bruteforce.py`: exit 0, apollo 22, companyenrich 67, SKIP 6, UNRESOLVED 25 (unchanged).
- `python -m substitute doctor --offline`: exit 0. A full `doctor` reports Ollama: binary no, loopback
  unreachable.
- Mock smoke `mock-01`, plus grade and replay: exit 0, as above. The manual export wrote 12 pending prompts
  and counted 0 requests as sent.
- `run --adapter ollama --model llama3.1:8b --suite smoke --dry-run`: ceiling 36; the roster is missing.
- `run --adapter anthropic ... --dry-run`: blocked; prices unknown, no `--allow-paid`, caps zero, key absent.
  With fixture prices on the MOCK world it reports an upper-bound max charge (deliberately pessimistic, D22.7).

## Pending and why
1. **Real-model smoke.** One of these is needed:
   - Ollama: install it locally and pull a model (free, loopback only); or
   - hosted: Teja approves a cap, supplies the pinned model id and its prices with a source, and puts
     `ANTHROPIC_API_KEY` in the environment.

   The first hosted smoke also settles whether the API accepts the top-level `anyOf` action schema (D22.8).
2. **Measured smoke.** Needs the 60 labels, `truth split`, and recordings for the three smoke companies
   (both vendors and the web snapshot; decisions 2 and 3 and cap approvals).
3. **Listing conditions beyond NEUTRAL,** balanced option order, REMOVED_WEB and REMOVED sessions, and CURVE.
   These are Day 4 and need Teja's permission.

## Next
Day 4 (needs Teja's explicit permission): PRAISE / EVIDENCE / EVIDENCE+PRAISE listings, balanced option order,
REMOVED_WEB and REMOVED sessions, CURVE, and the frozen, pre-registered protocol.
