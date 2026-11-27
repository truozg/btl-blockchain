import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from dao_abm.artifacts import verify_run


class ArtifactTests(unittest.TestCase):
    def test_changed_output_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / 'test.csv').write_text('original')
            manifest = {'data_class': 'SIMULATED', 'selections': {'primary': {}},
                        'outputs_sha256': {'test.csv': hashlib.sha256(b'original').hexdigest()}}
            (p / 'manifest.json').write_text(json.dumps(manifest))
            verify_run(p)
            (p / 'test.csv').write_text('modified')
            with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
                verify_run(p)

    def test_missing_output_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / 'manifest.json').write_text(json.dumps({'data_class': 'SIMULATED', 'selections': {'p': {}}, 'outputs_sha256': {'missing.csv': '0'}}))
            with self.assertRaises(FileNotFoundError):
                verify_run(p)
