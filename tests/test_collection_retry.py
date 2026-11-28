"""Transient collection failures must not invalidate successful raw evidence."""
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts.snapshot_pilot import PilotError, Snapshot


class RetryTests(unittest.TestCase):
    def test_retry_then_success(self):
        client = Snapshot(Path("unused"))
        error = PilotError("HTTP 429", retryable=True)
        with patch.object(client, "_request_once", side_effect=[error, []]) as call:
            with patch("scripts.snapshot_pilot.time.sleep"):
                self.assertEqual(client.request("votes", "query", {}), [])
        self.assertEqual(call.call_count, 2)

    def test_exhaustion_is_bounded(self):
        client = Snapshot(Path("unused"))
        with patch.object(client, "_request_once", side_effect=PilotError("HTTP 503", retryable=True)) as call:
            with patch("scripts.snapshot_pilot.time.sleep"), self.assertRaises(PilotError):
                client.request("votes", "query", {})
        self.assertEqual(call.call_count, 3)

    def test_permanent_error_does_not_retry(self):
        client = Snapshot(Path("unused"))
        with patch.object(client, "_request_once", side_effect=PilotError("invalid schema")) as call:
            with self.assertRaises(PilotError):
                client.request("votes", "query", {})
        self.assertEqual(call.call_count, 1)


if __name__ == "__main__":
    unittest.main()
