# Ground-truth provenance

| Item | Value |
|---|---|
| Option | B, hand-labeled by Teja (Option A was evaluated and rejected; docs/decisions.md D12) |
| Status | **PENDING**: no labels exist yet |
| Rows | 60 planned: 20 KNOWN, 20 LONG_TAIL, 20 CHANGED |
| Reference date | PENDING (decision 3: public release date of the earliest study model) |
| Labeled before recording | required; no vendor or web snapshot has been recorded |
| Labels file | `truth/labels.csv` (gitignored, never exported, read only by the grader) |
| Labels SHA-256 | recorded in the split manifest (`runs/study/split.json`) once validated |

Labels are human-only: no model proposed, drafted or checked any label. Each field carries two distinct
source URLs in the labels file. The protocol is in `truth/README.md`; the column contract is
`truth/schema.json`.

Update this file when the labels are validated (date, row count, labels SHA-256, reference date).
