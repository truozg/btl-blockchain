import unittest
from unittest.mock import Mock, patch
from scripts.replay_abm import make_ballots
from scripts.anvil_benchmark import wait_rpc, encode_members, ensure_port_available
import socket


class ReplayTests(unittest.TestCase):
    def test_constructor_encoding_does_not_need_long_process_arguments(self):
        addresses = ['0x' + '1' * 40, '0x' + '2' * 40]
        encoded = encode_members(addresses, 2000)
        words = [int(encoded[i:i+64], 16) for i in range(2, len(encoded), 64)]
        self.assertEqual(words[:3], [64, 2000, 2])
        self.assertEqual(words[3:], [int(a, 16) for a in addresses])
        self.assertEqual(len(encode_members(addresses * 500, 2000)), 2 + 64 * 1003)

    def test_busy_port_is_rejected(self):
        with socket.socket() as occupied:
            occupied.bind(('127.0.0.1', 0))
            with self.assertRaisesRegex(RuntimeError, 'unavailable'):
                ensure_port_available(occupied.getsockname()[1])

    def test_startup_replaces_failed_http_connection(self):
        failed, ready = Mock(), Mock()
        failed.call.side_effect = ConnectionRefusedError()
        process = Mock()
        process.poll.return_value = None
        with patch('scripts.anvil_benchmark.RPC', side_effect=[failed, ready]), patch('scripts.anvil_benchmark.time.sleep'):
            self.assertIs(wait_rpc(1234, process), ready)
        failed.conn.close.assert_called_once()

    def test_last_bin_is_before_deadline(self):
        rows = make_ballots([11, -1, 0], 12, 100, 1300)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['voter_index'], 2)
        self.assertTrue(all(100 < r['timestamp'] < 1300 for r in rows))

    def test_no_participation_is_preserved(self):
        self.assertEqual(make_ballots([-1, -1], 12, 100, 1300), [])

    def test_invalid_timing_rejected(self):
        with self.assertRaises(ValueError):
            make_ballots([0], 12, 100, 101)
