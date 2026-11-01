#!/usr/bin/env python3
"""Verify a sort-only native Sheets CellData readback; never writes to a tracker."""
import argparse
from collections import Counter
import json


def populated(row):
    return any("userEnteredValue" in c and c["userEnteredValue"] for c in row.get("values", []))


def signature(row, width):
    cells = row.get("values", [])[:width]
    return json.dumps(cells + [{}] * (width - len(cells)), sort_keys=True)


def audit(before, after, direction="DESCENDING", date_column=0, width=12):
    findings, results = [], []
    targets = {s["properties"]["sheetId"]: s for s in after.get("sheets", [])}
    for old in before.get("sheets", []):
        props = old["properties"]
        title, sid = props["title"], props["sheetId"]
        current = targets.pop(sid, None)
        if current is None:
            findings.append({"sheet": title, "reason": "missing-sheet"})
            continue
        # The caller must capture one bounded block beginning at the header.
        blocks, new_blocks = old.get("data", []), current.get("data", [])
        if len(blocks) != 1 or len(new_blocks) != 1:
            findings.append({"sheet": title, "reason": "expected-one-bounded-block"})
            continue
        b, a = blocks[0], new_blocks[0]
        if b.get("startRow", 0) != a.get("startRow", 0) or b.get("startColumn", 0) != a.get("startColumn", 0):
            findings.append({"sheet": title, "reason": "different-snapshot-range"})
            continue
        old_rows, rows = b.get("rowData", []), a.get("rowData", [])
        if not old_rows or not rows:
            findings.append({"sheet": title, "reason": "missing-header"})
            continue
        if signature(old_rows[0], width) != signature(rows[0], width):
            findings.append({"sheet": title, "reason": "header-changed"})
        old_records = [r for r in old_rows[1:] if populated(r)]
        records = [r for r in rows[1:] if populated(r)]
        preserved = Counter(signature(r, width) for r in old_records) == Counter(signature(r, width) for r in records)
        if not preserved:
            findings.append({"sheet": title, "reason": "record-payload-changed-or-lost"})
        dates, blank_seen = [], False
        for row in records:
            cells = row.get("values", [])
            cell = cells[date_column] if len(cells) > date_column else {}
            value = cell.get("effectiveValue", cell.get("userEnteredValue", {}))
            number = value.get("numberValue")
            if number is None:
                if value:
                    findings.append({"sheet": title, "reason": "untyped-date"})
                blank_seen = True
            else:
                if blank_seen:
                    findings.append({"sheet": title, "reason": "dated-record-after-undated"})
                dates.append(number)
        expected = sorted(dates, reverse=direction == "DESCENDING")
        ordered = dates == expected
        if not ordered:
            findings.append({"sheet": title, "reason": "date-order-mismatch"})
        results.append({"sheet": title, "records": len(records),
                        "payloadPreserved": preserved, "dateOrderValid": ordered})
    if targets:
        findings.append({"reason": "unexpected-sheet-in-readback"})
    if not results:
        findings.append({"reason": "no-verified-records"})
    return {"valid": not findings, "sheets": results, "findings": findings,
            "limitation": "Checks supplied sort-only snapshots; not a live API/browser or an unattended monitor."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--direction", choices=["ASCENDING", "DESCENDING"], default="DESCENDING")
    args = parser.parse_args()
    with open(args.before) as f:
        before = json.load(f)
    with open(args.after) as f:
        after = json.load(f)
    result = audit(before, after, args.direction)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["valid"] else 2)


if __name__ == "__main__":
    main()
