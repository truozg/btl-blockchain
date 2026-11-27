import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from collections import defaultdict

from dao_abm.data import clean, prepare_cohorts, read_raw, select_reviewed


class QualityTests(unittest.TestCase):
    def test_document_review_applies_to_history_and_target(self):
        ps = {'a': {'id': 'a'}, 'b': {'id': 'b'}}
        vs = {'a': {'x': {}}, 'b': {'y': {}}}
        selected, votes = select_reviewed(ps, vs, {'included': {'a': ['official.mdx']}})
        self.assertEqual(set(selected), {'a'})
        self.assertEqual(set(votes), {'a'})
        with self.assertRaisesRegex(ValueError, 'unknown'):
            select_reviewed(ps, vs, {'included': {'missing': ['official.mdx']}})

    def test_empty_cohort_is_preserved(self):
        p = {'id': 'target', 'start': 10, 'end': 20}
        rows = list(prepare_cohorts({'target': p}, defaultdict(dict), 10, 11, 90))
        self.assertEqual(rows[0][1:], ([], 0, 0))

    def test_deadline_vote_is_counted_but_excluded(self):
        p = {'id': 'p', 'space': {'id': 's'}, 'state': 'closed', 'start': 10, 'end': 20, 'votes': 1}
        v = {'id': 'v', 'space': {'id': 's'}, 'proposal': {'id': 'p'},
             'voter': '0x' + '1' * 40, 'created': 20}
        _, votes, issues = clean('s', [p], [v])
        self.assertEqual(len(votes['p']), 0)
        self.assertEqual(issues['exactly_at_deadline_excluded'], 1)

    def test_duplicate_vote_rejected(self):
        p = {'id': 'p', 'space': {'id': 's'}, 'state': 'closed', 'start': 10, 'end': 20, 'votes': 2}
        v = {'id': 'v', 'space': {'id': 's'}, 'proposal': {'id': 'p'},
             'voter': '0x' + '1' * 40, 'created': 15}
        with self.assertRaisesRegex(ValueError, 'Repeated vote ID'):
            clean('s', [p], [v, v])

    def test_raw_checksum_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / 'complete.json').write_text('{"proposal_count":0}')
            (p / 'response.raw').write_text('{"data":{}}')
            record = {'response_file': 'response.raw', 'error': None, 'http_status': '200', 'response_sha256': 'wrong'}
            (p / 'requests.jsonl').write_text(json.dumps(record))
            with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
                read_raw(p)


if __name__ == '__main__':
    unittest.main()
