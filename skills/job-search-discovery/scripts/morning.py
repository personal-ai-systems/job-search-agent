#!/usr/bin/env python3
"""Plan a host's searches and route its observations. Performs no network I/O."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


TRACKING = {"gclid", "fbclid", "trk", "tracking", "trackingid", "refid"}
FINAL = {"already applied", "applied", "closed", "duplicate", "interview", "not suitable",
         "rejected", "submitted", "submitted verified", "user-reported submitted"}


def words(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.casefold()))


def canonical_url(url):
    parsed = urlsplit(url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Posting URLs must be absolute HTTP(S) links")
    params = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True)
              if not k.casefold().startswith("utm_") and k.casefold() not in TRACKING]
    return urlunsplit((parsed.scheme, parsed.netloc.casefold(), parsed.path.rstrip("/"),
                       urlencode(sorted(params)), ""))


def tracks_from(config):
    tracks = config["tracks"]
    ids = [t["id"] for t in tracks]
    if config["version"] != 1 or not ids or len(set(ids)) != len(ids):
        raise ValueError("An ordered version 1 list of unique tracks is required")
    for track in tracks:
        if not all((track["id"], track["cv"], track["titles"], track["search"])):
            raise ValueError("Track requires ID, CV, title phrases and searches")
        if not all(words(t) for t in track["titles"]):
            raise ValueError("Empty title phrase")
    return tracks


def plan(config, cursors):
    searches = {}
    for track in tracks_from(config):
        for source, query in track["search"].items():
            if not query.strip():
                raise ValueError("Empty search target")
            searches.setdefault((source, query), []).append(track["id"])
    planned = []
    for (source, query), tracks in searches.items():
        key = f"{source}:{'+'.join(tracks)}"
        planned.append(dict(key=key, source=source, query=query, tracks=tracks,
                            cursor=cursors.get(key)))
    return planned


def identities(record):
    ids = [record["id"], *record.get("aliases", [])]
    urls = [record.get("url"), *record.get("urlAliases", [])]
    return {("id", k) for k in ids if k} | {("url", canonical_url(u)) for u in urls if u}


def role_signature(record):
    return words(record.get("employer", "")), words(record.get("title", ""))


def decide(job, known, tracks):
    keys = identities(job)
    matches = [record for record, keys_seen in known if keys & keys_seen]
    title = f" {words(job['title'])} "
    active_tracks = [t for t in tracks if any(f" {words(term)} " in title for term in t["titles"])]
    result = dict(id=job["id"], tracks=[t["id"] for t in active_tracks])
    if len(matches) > 1:
        return dict(result, action="reconcile", reason="conflicting exact matches")
    if matches:
        current = matches[0]
        state = current.get("status", "Lead")
        return dict(result, action="retain" if state.casefold() in FINAL else "continue",
                    matchedId=current["id"], status=state)
    signature = role_signature(job)
    if signature[0] and not job.get("distinctRequisitionVerified"):
        similar = [r["id"] for r, _ in known if role_signature(r) == signature]
        if similar:
            return dict(result, action="reconcile", reason="possible cross-source match",
                        candidateDuplicates=similar)
    if len(active_tracks) != 1:
        return dict(result, action="review", reason="ambiguous or unmatched role family")
    result["cv"] = active_tracks[0]["cv"]
    if job.get("originalVerified") and job.get("fit") in {"eligible", "unsuitable"}:
        action = "prepare" if job["fit"] == "eligible" else "record"
        return dict(result, action=action, reason="host verified original and fit")
    return dict(result, action="review", reason="original or fit needs verification")


def decisions(config, observations, tracker):
    tracks = tracks_from(config)
    known = [(record, identities(record)) for record in tracker]
    for job in observations:
        result = decide(job, known, tracks)
        yield result
        if result["action"] in {"review", "prepare", "record"}:
            known.append((job, identities(job)))


def read_input(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--cursors", type=Path)
    parser.add_argument("--observations", type=Path)
    parser.add_argument("--tracker", type=Path)
    args = parser.parse_args()
    if bool(args.observations) != bool(args.tracker):
        parser.error("--observations and --tracker must be supplied together")
    try:
        config = read_input(args.config)
        payload = {"searches": plan(config, read_input(args.cursors) if args.cursors else {})}
        if args.observations:
            payload["decisions"] = list(decisions(config, read_input(args.observations),
                                                  read_input(args.tracker)))
    except (ValueError, TypeError, KeyError, OSError) as error:
        parser.exit(1, f"Morning workflow could not read its inputs: {error}\n")
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
