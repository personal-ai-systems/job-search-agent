# Host-driven morning search

Run `python3 skills/job-search-discovery/scripts/morning.py --config examples/workspace/morning-tracks.json` to see an example. Keep real configuration and outputs outside the checkout.

Each version 1 track has an ordered ID, a private CV variant ID, title phrases and a mapping of source IDs to URLs or connector queries. Identical searches are planned once with each applicable track attached. The host uses access it already has. For every search it records checked, partial or blocked, the evidence and the next search position. Pass a private JSON object with `--cursors` to resume from the returned search keys. Store a page/result marker or the last processed message ID. Do not store a login token.

After reading the live tracker and receipts, pass JSON arrays as `--observations` and `--tracker`. Supply `id`, `employer`, `title`, `url` when available and tracker `status`. Exact `aliases` and `urlAliases` are optional. Set `originalVerified: true` with `fit: "eligible"` or `"unsuitable"` only after the host reads the employer original and verifies geography and fit. Set `distinctRequisitionVerified: true` only when original requisition evidence resolves a possible duplicate. Employer and title alone never overwrite an existing record.

Keep every suited item in the existing queue with the selected CV and a next step. A preparation result does not authorize attaching or sending a file. Verify the CV separately and apply the host's normal form and submission checks. This helper performs no API calls, browser actions or submission and requires no particular scheduler or model.
