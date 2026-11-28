"""Read completed experiment artifacts and verify their archived bytes."""
import hashlib
import json
from pathlib import Path


def verify_checksums(directory, checksums):
    for name, expected in checksums.items():
        path = (directory / name).resolve()
        if not path.is_relative_to(directory.resolve()):
            raise ValueError('Unsafe artifact path')
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f'Output checksum mismatch: {name}')


def verify_package(directory):
    directory = Path(directory)
    manifest = json.loads((directory / 'package.json').read_text(encoding='utf-8'))
    if not manifest.get('files_sha256'):
        raise ValueError('Package contains no checksum inventory')
    verify_checksums(directory, manifest['files_sha256'])
    return manifest


def verify_processed(directory, manifest):
    verify_checksums(Path(directory), manifest['processed_sha256'])


def verify_run(directory):
    directory = Path(directory)
    manifest = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
    if manifest.get('data_class') != 'SIMULATED' or not manifest.get('selections'):
        raise ValueError('Expected a completed ABM manifest')
    for name, checksum in manifest.get('outputs_sha256', {}).items():
        if Path(name).name != name:
            raise ValueError('Unsafe artifact path')
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != checksum:
            raise ValueError(f'Output checksum mismatch: {name}')
    return manifest
