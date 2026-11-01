# Keep The Tracker Current

Read after a meaningful application/profile/workflow change and before reporting
completion. Resolve the existing native tracker and its display/update policy
from the private candidate profile. Do not create a parallel workbook.

## Reconcile By Identity

Use employer + requisition/canonical job URL to find the live record. Row numbers
are temporary navigation hints: sorting and user edits move them. Read current
headers, native table bounds, cell values/formulas and validation before writing.
Preserve user edits; a receipt conflict is a reconciliation item, not permission
to overwrite a later rejection/interview/status change with an older Applied.

After a meaningful result, update the exact matching application row and local
record: status supported by evidence, actual applied date when known, exact CV
reference, next action and evidence pointer. Prepared, waiting, failed and
submitted are different. Never refresh Checked merely because a row was read.
Do not invent dates, replace blank historical dates or normalize unrelated rows.

Persist profile/workflow changes in the same workbook's configured activity tab,
not as fake vacancy rows. Log timestamp of recording, a stable change ID, area,
related record/reference, verified outcome, concise summary and evidence link.
Keep contact/health/identity values in private source files; the activity row can
say which profile/reference changed without copying the PII. A past approval is
not transferable to another action.

## Apply The Saved Display Order

Follow `tracker.order` in the private profile. Sort complete populated application
rows by the configured date column/direction, excluding summaries and headers.
Keep statuses independent of chronology. Unknown dates stay unknown; place them
after dated records. Preserve within-date order unless a supported secondary key
is configured. Sort native ranges rather than rewriting values: keep links,
formulas, validation, chips and formatting attached to their own records.

Do not sort resources/recruiters/queues unless their own policy asks for it.
After sorting, re-find affected records by identity and repair current locator
hints; retain historical receipt locations as historical. Keep new rows inside
the native table and use its existing status options.

## Verify The Output

1. Capture a bounded before snapshot, apply the narrow write/sort, then read back.
2. Compare intended vs actual values, row count and identities; ensure no lost,
   duplicated or split rows and unchanged unrelated statuses. Check table coverage,
   native validation/chips, formulas and record-specific links.
3. For a sort-only operation, the optional read-only helper compares connector
   CellData snapshots and checks descending/ascending dates without changing them:

   ```bash
   python3 scripts/audit_tracker.py before-cells.json after-cells.json --direction DESCENDING
   ```

   It expects bounded snapshots starting at the application's header row, including
   `userEnteredValue,effectiveValue,formattedValue,dataValidation,chipRuns,note,textFormatRuns,hyperlink,userEnteredFormat`.
   It cannot verify undiscovered rows or browser rendering. If relative formulas
   legitimately change on movement, inspect that discrepancy rather than bypassing
   the failed comparison. For status/content changes, verify the explicit delta
   separately; do not expect a sort-only equality test to pass.
4. Inspect each affected tab in external signed-in Chrome. Fix clipping only on
   the affected populated rows/columns; preserve unrelated workbook layout.
5. Record a stable activity change ID only once. Before retrying, search that ID
   and the live role; skip an already verified identical outcome. Do not emit
   duplicate activity rows or claim a write succeeded from the tool response alone.
6. Save current evidence/checkpoint and verify its configured private backup.
   Report a failed output/backup honestly, with the exact remaining step.

## Monitoring Is Reconciliation

On the next authorized run, inspect only changed/pending records and known
output gaps. Compare current source evidence with the existing tracker before a
write. Keep quiet on unchanged state; record and report meaningful changes or a
required decision. This skill does not create a timer, unattended process, new
submission authority or an automatic sync service.
