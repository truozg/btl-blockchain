import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from dao_abm.artifacts import verify_run, verify_package, verify_processed


class ArtifactTests(unittest.TestCase):
    def test_package_rejects_modified_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / 'quality.json').write_text('original')
            (p / 'package.json').write_text(json.dumps({'files_sha256': {'quality.json': hashlib.sha256(b'original').hexdigest()}}))
            verify_package(p)
            (p / 'quality.json').write_text('changed')
            with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
                verify_package(p)

    def test_processed_rejects_different_cohort(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / 'cohorts.csv').write_text('different')
            with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
                verify_processed(p, {'processed_sha256': {'cohorts.csv': 'wrong'}})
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
