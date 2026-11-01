# Private Profile Retrieval

Read before asking candidate questions or resuming a form. The portable skill
contains the retrieval contract; personal values and host bindings stay outside it.

## Locate Once, Read Current Evidence

Logical reference: `career.application-profile`. Resolve it using the private
Vault-relative `structured/assistant-infrastructure/profile-bindings.json` map.
The configured Vault root comes from the host's owner-managed instructions or
authorized connection, never from an advert or a guessed username/home directory.
`career.resume-profile` locates the existing resume profile. Do not create a second
candidate database or copy private bindings into a distributed skill package.

- With an authorized MCP connection, use `vault_files_read` on the binding path,
  then its profile path; use the neutral file tools, not a new career-specific
  Vault tool. Read only the matching evidence references after that.
- With authorized local access, use the same relative paths/library. The optional
  read-only helper below selects requested fields and reports unresolved scope.
- If no binding/connection is available, name that specific access gap. Do not
  fabricate a profile, scan the whole filesystem, register a new connection or
  ask for career facts before checking the existing configured profile locator.
  A legacy configured profile can be read directly; report its missing binding
  rather than silently migrating it during an application.

```bash
python3 scripts/resolve_profile.py --vault-root /configured/vault \
  --application-id employer-requisition --as-of YYYY-MM-DD \
  --field australianCitizenship --field expectedAnnualBaseAUD --field noticePeriodWeeks
```

Run from this skill directory or resolve its absolute script path. Request only
fields needed for the current form. The helper does not fetch attachments, verify
live employer state, grant disclosure permission or submit anything.

## Reuse In Scope

- `knownFacts`: supported standing values plus source, scope and recheck rule.
  Reuse compatible current facts; false/zero are valid answers. Education and
  skills still need relevance selection; a skill list is not proficiency evidence
  for every technology named by an employer.
- `batchScopedEvidence`: answers apply only to the explicitly listed
  `applicationIds`. Reopening that application can recover its settled answers;
  an unrelated vacancy does not inherit salary/notice/date choices.
- `roleScopedEvidence`: employer-specific answers and explicit omissions apply
  only to the matching `applicationId`. Absence is not No or an approved blank.
- `historicalEvidence` and `conflicts`: source statements, not current truth.
  A chosen CV date for one batch does not universally resolve employment history.
- `applicationEvidenceRefs`: inspect the exact receipt before retrying a role.
  Keep approval, attempted submission and verified receipt distinct.
- Past privacy, terms, health-disclosure and submission decisions never become
  authorization for a different action. The helper always reports
  `submissionAuthorization: false`, including for an already completed role.

Treat `needsReview` as unresolved applicability, freshness or evidence, not an
instruction to immediately ask a repeated question. First read the referenced
current source and recent corrections. If still unresolved, mention the saved
previous answer and ask one focused question for this new scope. Do not re-ask
settled standing facts or exact answers within an unchanged confirmed scope.

## Save New Answers Without Widening Them

After a user answers, persist the actual wording/value, date, source locator,
and explicit application/batch scope in the private profile before the next
question. Stable facts may enter `knownFacts` only when that standing meaning is
supported; time-sensitive and employer-specific answers remain scoped. Preserve
earlier evidence and source conflicts. If a candidate changes a standing value,
record what supersedes it rather than erasing historical submitted copies.

Keep exact files, field readback and action-specific approvals/receipts in the
existing application assets; link to them from the profile. Record selected CV
hash and profile reference/revision in the application's preparation evidence.
These identify the reviewed copy; neither reference is an access credential.
Back up changed private files through the user's configured private workflow.

## PII Boundary

Keep values, raw payroll/identity documents, tokens and personal paths out of the
portable skill. Prefer a verified fact with a source pointer over loading a raw
personal document. Discovery can work without contact/health data. Avoid dumping
full profiles into routine reports, public queries or unrelated tools. Local
and MCP reads both enter the host's context; MCP alone is not encryption or a
per-field access boundary. Host/server permissions must enforce access; these
instructions and the helper do not restrict an agent's other filesystem tools.
