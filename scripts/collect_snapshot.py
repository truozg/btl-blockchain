"""Collect complete closed proposals and current vote records from one verified space."""
import argparse
import json
from pathlib import Path

from snapshot_pilot import (
    CANDIDATES, PROPOSALS, SPACE, VOTES, PilotError, Snapshot, vote_audit, year_start,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--space", required=True, choices=CANDIDATES)
    parser.add_argument("--review", type=Path, required=True,
                        help="JSON with space_id, decision_reason and public_checks")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument('--history-year', type=int, default=2024)
    parser.add_argument('--target-year', type=int, default=2025)
    args = parser.parse_args()
    review = json.loads(args.review.read_text())
    if (review.get("space_id") != args.space or not review.get("decision_reason")
            or not review.get("public_checks")):
        parser.error("a matching, completed review is required")
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "selection.json").write_text(json.dumps(review, ensure_ascii=False, indent=2))
    client = Snapshot(args.out)
    try:
        space = client.request("space", SPACE, {"id": args.space})
        if not isinstance(space, dict) or space.get("id") != args.space:
            raise PilotError("Space ID could not be confirmed")
        proposals = client.pages("proposals", PROPOSALS, {
            "space": args.space, "state": "closed",
            "start_gte": year_start(args.history_year), "start_lt": year_start(2026),
        }, "start")
        if not proposals:
            raise PilotError("No closed proposals found in the selected period")
        summary_path = args.out / "vote_audits.jsonl"
        for proposal in proposals:
            if ((proposal.get("space") or {}).get("id") != args.space
                or proposal.get("state") != "closed"
                or type(proposal.get("end")) is not int
                or proposal["end"] <= proposal["start"]):
                raise PilotError(f"Invalid metadata for {proposal['id']}")
            votes = client.pages("votes", VOTES, {"proposal": proposal["id"]}, "created")
            with summary_path.open("a", encoding="utf8") as summary:
                summary.write(json.dumps(vote_audit(proposal, args.space, votes)) + "\n")
    except PilotError as error:
        (args.out / "BLOCKED.txt").write_text(str(error) + "\n")
        parser.exit(1, f"{error}\n")
    (args.out / "complete.json").write_text(json.dumps({
        "space": args.space, "proposal_count": len(proposals),
        "history_lower": year_start(args.history_year), "cohort_lower": year_start(args.target_year),
        "cohort_upper": year_start(2026),
        "timestamp_basis": "retained_snapshot_vote_created",
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
