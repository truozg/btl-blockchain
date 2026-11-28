from pathlib import Path
import tempfile
import unittest
import json
import hashlib
from scripts.build_research_report import draw_gas, build


class ReportBuilderTests(unittest.TestCase):
    def test_report_rejects_modified_external_input_before_creating_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package, output = root / 'package', root / 'output'
            package.mkdir()
            (package / 'quality.json').write_text('changed')
            (package / 'package.json').write_text(json.dumps({'files_sha256': {'quality.json': hashlib.sha256(b'original').hexdigest()}}))
            with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
                build(package, output)
            self.assertFalse(output.exists())

    def test_gas_figure_is_generated_in_fresh_output_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'new'
            output.mkdir()
            image = draw_gas(Path('deliverables/research-gnosis-space-audit'), output)
            self.assertTrue(image.is_file())
            self.assertGreater(image.stat().st_size, 1000)
