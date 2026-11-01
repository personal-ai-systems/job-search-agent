#!/usr/bin/env python3
"""Read a private profile and select requested answers by application scope.

This is a read-only context helper, not an authorization or submission service.
MCP-only clients can apply the same rules to authorized file-tool responses.
"""
import argparse
import hashlib
import json
from datetime import date
from pathlib import Path

BINDINGS = "structured/assistant-infrastructure/profile-bindings.json"
PROFILE_REF = "career.application-profile"


def within(root, relative):
    candidate = Path(relative)
    if candidate.is_absolute():
        raise ValueError("Expected a Vault-relative path")
    resolved = (root / candidate).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError("Path escapes the configured Vault")
    return resolved


def select_context(profile, fields, application_id, as_of):
    """Keep scoped history visible without silently turning it into an answer."""
    answers, review = {}, []
    scoped = list(profile.get("roleScopedEvidence", []))
    scoped += profile.get("batchScopedEvidence", [])
    facts = profile.get("knownFacts", [])
    for key in dict.fromkeys(fields):
        if key in profile.get("consentFields", []):
            review.append({"key": key, "reason": "fresh-action-approval-required"})
            continue
        matching, previous = [], []
        for entry in scoped:
            if key not in entry.get("answers", {}):
                continue
            value = entry["answers"][key]
            item = {"value": value, "source": entry.get("source"),
                    "scope": entry.get("scope"), "date": entry.get("date")}
            ids = entry.get("applicationIds", [])
            applies = application_id and (entry.get("applicationId") == application_id
                                         or application_id in ids)
            if applies and item["date"] and date.fromisoformat(item["date"]) <= as_of:
                matching.append(item)
            else:
                previous.append(item)
        # Require reconciliation rather than silently choosing among conflicts.
        distinct = {json.dumps(x["value"], sort_keys=True) for x in matching}
        if len(distinct) > 1:
            review.append({"key": key, "reason": "conflicting-scoped-answers",
                           "previousAnswers": matching})
            continue
        if matching:
            answers[key] = {**matching[-1], "classification": "application-scoped"}
            continue
        conflicts = [c for c in profile.get("conflicts", []) if key in c.get("keys", [])]
        if conflicts:
            review.append({"key": key, "reason": "source-conflict", "conflicts": conflicts})
            continue
        known = [f for f in facts if f.get("key") == key]
        values = {json.dumps(f.get("value"), sort_keys=True) for f in known}
        if len(values) > 1:
            review.append({"key": key, "reason": "conflicting-standing-facts"})
        elif known:
            fact = known[-1]
            if fact.get("validUntil") and date.fromisoformat(fact["validUntil"]) < as_of:
                review.append({"key": key, "reason": "expired-fact", "source": fact.get("source")})
            elif fact.get("status", "current") != "current":
                review.append({"key": key, "reason": "noncurrent-fact", "source": fact.get("source")})
            else:
                answers[key] = {"value": fact.get("value"), "source": fact.get("source"),
                                "scope": fact.get("scope"), "recheck": fact.get("recheck"),
                                "classification": "standing"}
        elif previous:
            review.append({"key": key, "reason": "outside-confirmed-scope",
                           "previousAnswers": previous})
        else:
            review.append({"key": key, "reason": "not-recorded"})
    return {"answers": answers, "needsReview": review,
            "submissionAuthorization": False,
            "applicationEvidenceRefs": [r for r in profile.get("applicationEvidenceRefs", [])
                                        if r.get("applicationId") == application_id]}


def load_context(vault_root, fields, application_id, as_of, profile_ref=PROFILE_REF):
    root = Path(vault_root).resolve(strict=True)
    bindings = json.loads(within(root, BINDINGS).read_text())
    if bindings.get("version") != 1:
        raise ValueError("Unsupported private binding version")
    ref = bindings.get("profiles", {}).get(profile_ref)
    if not ref or not ref.get("path"):
        raise ValueError("Profile reference is not bound on this host")
    path = within(root, ref["path"])
    raw = path.read_bytes()
    profile = json.loads(raw)
    if profile.get("profileRef") != profile_ref or profile.get("version") != 2:
        raise ValueError("Profile identity/version does not match the binding")
    result = select_context(profile, fields, application_id, as_of)
    return {"profileRef": profile_ref, "profilePath": ref["path"],
            "profileSha256": hashlib.sha256(raw).hexdigest(),
            "applicationId": application_id, "asOf": as_of.isoformat(), **result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault-root", required=True)
    parser.add_argument("--application-id")
    parser.add_argument("--field", action="append", required=True, dest="fields")
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    args = parser.parse_args()
    try:
        result = load_context(args.vault_root, args.fields, args.application_id, args.as_of)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        # Do not dump profile contents, tokens or a traceback into logs.
        parser.exit(2, "Cannot resolve private profile: " + str(exc) + "\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
