"""Pilot Snapshot coverage with paginated JSON evidence and per-candidate summaries."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

URL = "https://hub.snapshot.org/graphql"
CANDIDATES = ("ens.eth", "arbitrumfoundation.eth", "gnosis.eth")
PAGE_SIZE = 500
MAX_SKIP = 5000
SPACE = "query Space($id: String!) { space(id: $id) { id name } }"
PROPOSALS = """
query Proposals($first: Int!, $skip: Int!, $where: ProposalWhere!) {
  proposals(first: $first, skip: $skip, where: $where,
            orderBy: "start", orderDirection: asc) {
    id title author start end created state type choices votes scores scores_state privacy
    space { id }
  }
}
"""
VOTES = """
query Votes($first: Int!, $skip: Int!, $where: VoteWhere!) {
  votes(first: $first, skip: $skip, where: $where,
        orderBy: "created", orderDirection: asc) {
    id voter created choice vp vp_state ipfs proposal { id } space { id }
  }
}
"""


class PilotError(Exception):
    """The requested slice could not be verified."""

    def __init__(self, message, retryable=False):
        super().__init__(message)
        self.retryable = retryable


class Snapshot:
    def __init__(self, directory):
        self.directory = directory
        self.sequence = 0
        self.last_started = float("-inf")

    def request(self, field, query, variables):
        for attempt in range(3):
            try:
                return self._request_once(field, query, variables)
            except PilotError as error:
                if not error.retryable or attempt == 2:
                    raise
                time.sleep(2 ** (attempt + 1))

    def _request_once(self, field, query, variables):
        self.sequence += 1
        prefix = self.directory / f"{self.sequence:05d}-{field}"
        request = {"query": query, "variables": variables}
        prefix.with_suffix(".request.json").write_text(json.dumps(request) + "\n")
        raw_path = prefix.with_suffix(".response.raw")
        time.sleep(max(0, self.last_started + 1.1 - time.monotonic()))
        self.last_started = time.monotonic()
        started = datetime.now(timezone.utc).isoformat()
        result = subprocess.run(
            ["curl", "--silent", "--show-error", "--max-time", "30",
             "--header", "Content-Type: application/json", "--data-binary",
             f"@{prefix.with_suffix('.request.json')}", "--output", str(raw_path),
             "--write-out", "%{http_code}", URL],
            text=True, capture_output=True, check=False,
        )
        raw = raw_path.read_bytes() if raw_path.exists() else None
        rows = None
        problem = None
        if result.returncode or result.stdout != "200":
            problem = result.stderr.strip() or f"HTTP {result.stdout}"
        else:
            try:
                body = json.loads(raw or b"")
                if not isinstance(body, dict):
                    raise ValueError("Expected a GraphQL object")
                if body.get("errors"):
                    raise ValueError(f"GraphQL errors: {body['errors']}")
                rows = body["data"][field]
                if field != "space" and not isinstance(rows, list):
                    raise ValueError(f"Expected a list for {field}")
            except (KeyError, TypeError, ValueError) as exc:
                problem = str(exc)
        record = {
            "request_started_utc": started,
            "received_utc": datetime.now(timezone.utc).isoformat(),
            "endpoint": URL,
            "request_file": prefix.with_suffix(".request.json").name,
            "response_file": raw_path.name if raw is not None else None,
            "response_sha256": hashlib.sha256(raw).hexdigest() if raw is not None else None,
            "variables": variables,
            "http_status": result.stdout,
            "curl_exit": result.returncode,
            "rows": len(rows) if isinstance(rows, list) else None,
            "error": problem,
        }
        # Failed attempts retain their bytes and log without entering the complete
        # manifest consumed by data.read_raw. Only successful responses feed it.
        log_name = "attempts.jsonl" if problem else "requests.jsonl"
        with (self.directory / log_name).open("a", encoding="utf-8") as log:
            log.write(json.dumps(record) + "\n")
        if problem:
            transient = bool(result.returncode) or result.stdout in {"429", "500", "502", "503", "504"}
            raise PilotError(problem, retryable=transient)
        return rows

    def pages(self, field, query, where, time_key):
        """Advance by time, using offset only within the boundary timestamp."""
        rows = []
        seen = set()
        cursor = None
        skip = 0
        while True:
            if skip > MAX_SKIP:
                raise PilotError(f"{field}: too many rows at timestamp {cursor}")
            filters = dict(where)
            if cursor is not None:
                filters[f"{time_key}_gte"] = cursor
            page = self.request(field, query, {
                "first": PAGE_SIZE, "skip": skip, "where": filters,
            })
            timestamps = []
            for row in page:
                if not isinstance(row, dict):
                    raise PilotError(f"{field}: invalid row")
                timestamp, row_id = row.get(time_key), row.get("id")
                if type(timestamp) is not int or not isinstance(row_id, str) or not row_id:
                    raise PilotError(f"{field}: missing time or ID")
                if row_id in seen:
                    raise PilotError(f"{field}: repeated ID across pages")
                seen.add(row_id)
                timestamps.append(timestamp)
            if timestamps != sorted(timestamps) or (
                timestamps and cursor is not None and timestamps[0] < cursor
            ):
                raise PilotError(f"{field}: unexpected timestamp order")
            rows.extend(page)
            if len(page) < PAGE_SIZE:
                return rows
            boundary = timestamps[-1]
            skip = (skip if boundary == cursor else 0) + timestamps.count(boundary)
            cursor = boundary


def year_start(year):
    return int(datetime(year, 1, 1, tzinfo=timezone.utc).timestamp())


def vote_audit(proposal, space_id, votes):
    missing = Counter()
    voters = Counter()
    invalid_link = outside = at_end = invalid_address = 0
    for vote in votes:
        for field in ("id", "voter", "created", "choice", "vp", "vp_state", "ipfs"):
            if vote.get(field) in (None, ""):
                missing[field] += 1
        address = vote.get("voter")
        if isinstance(address, str) and re.fullmatch(r"0x[0-9a-fA-F]{40}", address):
            voters[address.lower()] += 1
        else:
            invalid_address += 1
        outside += vote["created"] < proposal["start"] or vote["created"] > proposal["end"]
        at_end += vote["created"] == proposal["end"]
        invalid_link += (
            (vote.get("space") or {}).get("id") != space_id
            or (vote.get("proposal") or {}).get("id") != proposal["id"]
        )
    return {
        "proposal_id": proposal["id"], "type": proposal.get("type"),
        "api_proposal_votes": proposal.get("votes"), "vote_rows": len(votes),
        "reported_count_matches": proposal.get("votes") == len(votes),
        "distinct_evm_addresses": len(voters),
        "addresses_with_multiple_rows": sum(count > 1 for count in voters.values()),
        "missing_fields": dict(missing), "non_evm_or_missing_address": invalid_address,
        "wrong_link": invalid_link, "strictly_outside_window": outside,
        "at_deadline_review_required": at_end,
    }


def audit_candidate(client, space_id, summary):
    space = client.request("space", SPACE, {"id": space_id})
    if not isinstance(space, dict) or space.get("id") != space_id or not space.get("name"):
        raise PilotError("Could not verify space ID and name")
    summary["space"] = space
    for year in (2024, 2025):
        proposals = client.pages("proposals", PROPOSALS, {
            "space": space_id, "state": "closed",
            "start_gte": year_start(year), "start_lt": year_start(year + 1),
        }, "start")
        for proposal in proposals:
            if (
                (proposal.get("space") or {}).get("id") != space_id
                or proposal.get("state") != "closed"
                or not year_start(year) <= proposal["start"] < year_start(year + 1)
                or type(proposal.get("end")) is not int
                or proposal["end"] <= proposal["start"]
            ):
                raise PilotError(f"Invalid proposal metadata for {proposal['id']}")
        period = {
            "count_starting_in_year": len(proposals),
            "by_vote_type": dict(Counter(p.get("type") or "missing" for p in proposals)),
            "pilot_votes": [],
        }
        summary["years"][str(year)] = period
        # Check the oldest and newest proposal, even when the API reports no votes.
        sample = [proposals[0], proposals[-1]] if len(proposals) > 1 else proposals
        for proposal in sample:
            votes = client.pages("votes", VOTES, {"proposal": proposal["id"]}, "created")
            period["pilot_votes"].append(vote_audit(proposal, space_id, votes))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="new run directory")
    parser.add_argument("--spaces", nargs="+", choices=CANDIDATES, default=CANDIDATES)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("--out must name a new run directory")
    args.out.mkdir(parents=True)
    client = Snapshot(args.out)
    candidates = {}
    for space_id in dict.fromkeys(args.spaces):
        summary = {"years": {}}
        candidates[space_id] = summary
        try:
            audit_candidate(client, space_id, summary)
            summary["status"] = "API_READ_COMPLETED"
        except PilotError as exc:
            summary.update(status="BLOCKED", error=str(exc))
    rendered = json.dumps(candidates, indent=2, ensure_ascii=False) + "\n"
    (args.out / "summary.json").write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return int(any(candidate["status"] == "BLOCKED" for candidate in candidates.values()))


if __name__ == "__main__":
    raise SystemExit(main())
