"""Committed evidence must survive Git newline conversion on another platform."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which('git') and Path('.git').exists(), 'Git metadata unavailable in a source archive')
class ReleaseIntegrityTests(unittest.TestCase):
    def test_git_blobs_match_archived_checksums(self):
        paths = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', 'HEAD', '--', 'deliverables'], text=True).splitlines()
        manifests = [p for p in paths if p.endswith('/package.json')]
        self.assertTrue(manifests)
        for name in manifests:
            manifest = json.loads(subprocess.check_output(['git', 'show', f'HEAD:{name}']))
            root = name.rsplit('/', 1)[0]
            for file, expected in manifest['files_sha256'].items():
                content = subprocess.check_output(['git', 'show', f'HEAD:{root}/{file}'])
                self.assertEqual(hashlib.sha256(content).hexdigest(), expected, f'{root}/{file}')
