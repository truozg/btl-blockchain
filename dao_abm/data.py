"""Verify archived responses and construct historical voter cohorts without look-ahead."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re

import pandas as pd

SECOND_PER_DAY = 86400
VOTER = re.compile(r"0x[0-9a-fA-F]{40}")


def read_raw(directory):
    complete = json.loads((directory / "complete.json").read_text())
    proposals, votes = [], []
    manifest = directory / "requests.jsonl"
    for line in manifest.read_text().splitlines():
        record = json.loads(line)
        name = record["response_file"]
        if record["error"] or record["http_status"] != "200" or not name:
            raise ValueError("An unsuccessful request appears in the complete run")
        if Path(name).name != name:
            raise ValueError("Unsafe response path in manifest")
        raw = (directory / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != record["response_sha256"]:
            raise ValueError(f"Raw checksum mismatch: {name}")
        data = json.loads(raw)["data"]
        for field, output in (("proposals", proposals), ("votes", votes)):
            output.extend({**row, "source_response": name} for row in data.get(field, []))
    if len(proposals) != complete["proposal_count"]:
        raise ValueError("Proposal count differs from collection metadata")
    return complete, proposals, votes


def clean(space, raw_proposals, raw_votes):
    proposals, votes, issues = {}, defaultdict(dict), Counter()
    raw_counts = Counter()
    duplicate_addresses = set()
    seen_vote_ids = set()
    for proposal in raw_proposals:
        pid = proposal["id"]
        if (pid in proposals or proposal["state"] != "closed" or
            (proposal.get("space") or {}).get("id") != space or
            type(proposal["start"]) is not int or type(proposal["end"]) is not int or
            proposal["start"] >= proposal["end"]):
            raise ValueError(f"Invalid or duplicate proposal {pid}")
        proposals[pid] = proposal
    for vote in raw_votes:
        pid = (vote.get("proposal") or {}).get("id")
        if pid not in proposals or (vote.get("space") or {}).get("id") != space:
            raise ValueError("Vote references an unknown proposal or space")
        raw_counts[pid] += 1
        if vote["id"] in seen_vote_ids:
            raise ValueError("Repeated vote ID across response pages")
        seen_vote_ids.add(vote["id"])
        address = vote.get("voter")
        timestamp = vote.get("created")
        proposal = proposals[pid]
        if not isinstance(address, str) or not VOTER.fullmatch(address) or type(timestamp) is not int:
            raise ValueError(f"Missing or invalid voter or timestamp in {pid}")
        if timestamp == proposal["end"]:
            issues["exactly_at_deadline_excluded"] += 1
        elif not proposal["start"] <= timestamp < proposal["end"]:
            issues["out_of_window_excluded"] += 1
        else:
            address = address.lower()
            if address in votes[pid]:
                duplicate_addresses.add(pid)
                issues["additional_rows_for_same_address"] += 1
            previous = votes[pid].get(address)
            if previous is None or (timestamp, vote["id"]) > (previous["created"], previous["id"]):
                votes[pid][address] = {**vote, "voter": address}
            if vote.get("choice") is None:
                issues["missing_choice"] += 1
            if vote.get("vp") is None:
                issues["missing_vp"] += 1
    unmatched = sorted(
        pid for pid, proposal in proposals.items()
        if type(proposal.get("votes")) is not int or proposal["votes"] != raw_counts[pid]
    )
    if unmatched or duplicate_addresses:
        raise ValueError(
            f"Investigate unmatched vote counts {unmatched[:10]} or duplicate addresses "
            f"{sorted(duplicate_addresses)[:10]} before calibration"
        )
    return proposals, votes, dict(issues)


def prepare_cohorts(proposals, votes, cohort_lower, cohort_upper, days):
    """Use completed proposals and votes strictly preceding each target's start."""
    by_end = sorted(proposals.values(), key=lambda row: row["end"])
    targets = sorted(
        (p for p in by_end if cohort_lower <= p["start"] < cohort_upper),
        key=lambda row: (row["start"], row["id"]),
    )
    for target in targets:
        start, pid = target["start"], target["id"]
        lower = start - days * SECOND_PER_DAY
        history = [p for p in by_end if lower <= p["end"] < start]
        counts = Counter(
            address for proposal in history
            for address, vote in votes[proposal["id"]].items()
            if lower <= vote["created"] < start
        )
        observed = votes[pid]
        users = [
            (address, count / len(history), observed.get(address, {}).get("created"))
            for address, count in sorted(counts.items())
        ]
        yield target, users, len(history), len(observed.keys() - counts.keys())



def comparable_agreement(proposal, votes):
    """Dominant address share for public single-choice and basic ballots."""
    choices = proposal.get("choices")
    n = len(votes)
    if proposal.get("type") not in {"single-choice", "basic"} or not choices:
        return "unsupported_type", n, None, None
    if not n:
        return "no_votes", n, None, None
    values = [v.get("choice") for v in votes.values()]
    if any(type(value) is not int or not 1 <= value <= len(choices) for value in values):
        return "incompatible_or_missing_choice", n, None, None
    counts = Counter(values)
    maximum = max(counts.values())
    leaders = sorted(k for k, count in counts.items() if count == maximum)
    return "available", n, maximum / n, json.dumps(leaders)


def select_reviewed(proposals, votes, review):
    """Apply the same documented-ID population to historical and target records."""
    included = review.get('included', {})
    if not included or not all(included.values()):
        raise ValueError('Document review needs included IDs and source references')
    if not set(included).issubset(proposals):
        raise ValueError('Document review contains unknown proposal IDs')
    return ({pid: proposals[pid] for pid in included},
            {pid: votes[pid] for pid in included})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument('--proposal-review', type=Path)
    args = parser.parse_args()
    complete, proposals, votes = read_raw(args.raw)
    proposals, votes, issues = clean(complete["space"], proposals, votes)
    review_info = {}
    if args.proposal_review:
        review = json.loads(args.proposal_review.read_text(encoding='utf-8'))
        all_ids = set(proposals)
        proposals, votes = select_reviewed(proposals, votes, review)
        review_info = {'proposal_review_sha256': hashlib.sha256(args.proposal_review.read_bytes()).hexdigest(),
                       'included_ids': sorted(proposals), 'excluded_ids': sorted(all_ids - set(proposals)),
                       'inclusion_rule': review['inclusion_rule']}
    cohort_lower = complete.get('cohort_lower', int(pd.Timestamp("2025-01-01", tz="UTC").timestamp()))
    samples, cohorts = [], []
    for window in (60, 90, 180):
        for p, users, prior, beyond in prepare_cohorts(
            proposals, votes, cohort_lower, complete["cohort_upper"], window
        ):
            cohorts.append((window, p["id"], p["start"], p["end"], len(users), prior,
                            beyond, sum(t is not None for _, _, t in users)))
            samples.extend((window, p["id"], address, activity, time)
                           for address, activity, time in users)
    args.out.mkdir(parents=True, exist_ok=False)
    pd.DataFrame(cohorts, columns=[
        "window", "proposal_id", "start", "end", "cohort_size", "history_proposals",
        "voters_outside_history", "cohort_voted",
    ]).to_csv(args.out / "cohorts.csv", index=False)
    pd.DataFrame(samples, columns=["window", "proposal_id", "address", "activity", "vote_time"]
                ).astype({"vote_time": "Int64"}).to_csv(args.out / "agents.csv.gz", index=False)
    pd.DataFrame([{
        **{key: p[key] for key in ("id", "start", "end", "state", "source_response")},
        "space_id": complete["space"], "type": p.get("type"), "title": p.get("title"),
        "choices_json": json.dumps(p.get("choices"), ensure_ascii=False), "votes_reported": p["votes"],
    } for p in proposals.values()]).to_csv(args.out / "proposals.csv", index=False)
    pd.DataFrame([{
        "proposal_id": pid, "space_id": complete["space"], "vote_id": v["id"],
        "voter": v["voter"], "created": v["created"],
        "choice_json": json.dumps(v.get("choice"), ensure_ascii=False), "voting_power": v.get("vp"),
        "voting_power_state": v.get("vp_state"), "source_response": v["source_response"],
    } for pid, by_wallet in votes.items() for v in by_wallet.values()], columns=[
        "proposal_id", "space_id", "vote_id", "voter", "created", "choice_json",
        "voting_power", "voting_power_state", "source_response",
    ]).to_csv(args.out / "votes.csv.gz", index=False)
    agreement = [
        (pid, p.get("type"), *comparable_agreement(p, votes[pid]))
        for pid, p in proposals.items()
        if cohort_lower <= p["start"] < complete["cohort_upper"]
    ]
    pd.DataFrame(agreement, columns=[
        "proposal_id", "type", "status", "voting_addresses", "dominant_share", "leaders_json",
    ]).to_csv(args.out / "agreement.csv", index=False)
    raw_manifest = args.raw / "requests.jsonl"
    (args.out / "provenance.json").write_text(json.dumps({
        **complete, **review_info, "data_class": "DERIVED",
        "raw_manifest_sha256": hashlib.sha256(raw_manifest.read_bytes()).hexdigest(),
        "quality_flags": issues, "vote_interval": "[start, end)",
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
