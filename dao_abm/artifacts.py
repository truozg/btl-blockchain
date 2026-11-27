"""Read completed experiment artifacts and verify their archived bytes."""
import hashlib
import json
from pathlib import Path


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
