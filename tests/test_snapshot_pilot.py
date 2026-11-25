"""Local checks with synthetic IDs and timestamps, without Snapshot observations."""
import unittest
from unittest.mock import patch

from scripts.snapshot_pilot import PilotError, Snapshot, vote_audit, year_start


class PaginationTests(unittest.TestCase):
    def test_same_timestamp_across_pages(self):
        pages = [
            [{"id": "a", "start": 1}, {"id": "b", "start": 2}],
            [{"id": "c", "start": 2}, {"id": "d", "start": 2}],
            [{"id": "e", "start": 3}],
        ]
        client = Snapshot(None)
        with patch("scripts.snapshot_pilot.PAGE_SIZE", 2), patch.object(
            client, "request", side_effect=pages
        ) as request:
            rows = client.pages("proposals", "query", {"start_lt": 4}, "start")
        self.assertEqual([row["id"] for row in rows], list("abcde"))
        self.assertEqual(
            [call.args[2] for call in request.call_args_list],
            [
                {"first": 2, "skip": 0, "where": {"start_lt": 4}},
                {"first": 2, "skip": 1, "where": {"start_lt": 4, "start_gte": 2}},
                {"first": 2, "skip": 3, "where": {"start_lt": 4, "start_gte": 2}},
            ],
        )

    def test_duplicate_id_is_not_a_completed_run(self):
        row = {"id": "a", "created": 1}
        client = Snapshot(None)
        with patch("scripts.snapshot_pilot.PAGE_SIZE", 1), patch.object(
            client, "request", side_effect=[[row], [row]]
        ), self.assertRaisesRegex(PilotError, "repeated ID"):
            client.pages("votes", "query", {}, "created")

    def test_close_boundary_has_a_separate_counter(self):
        proposal = {"id": "p", "start": 1, "end": 2, "votes": 2}
        vote = {"id": "v", "proposal": {"id": "p"}, "space": {"id": "s"}, "choice": 1}
        audit = vote_audit(proposal, "s", [{**vote, "created": 2}, {**vote, "created": 3}])
        self.assertEqual(audit["strictly_outside_window"], 1)
        self.assertEqual(audit["at_deadline_review_required"], 1)
        self.assertTrue(audit["reported_count_matches"])
        self.assertEqual(audit["missing_fields"]["vp"], 2)

    def test_calendar_uses_utc(self):
        self.assertEqual(year_start(2025), 1735689600)
        self.assertEqual(year_start(2026), 1767225600)


if __name__ == "__main__":
    unittest.main()
