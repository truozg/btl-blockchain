"""Package one completed research run and its raw inputs for offline inspection."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys


def package(args):
    args.out.mkdir(parents=True, exist_ok=False)
    shutil.make_archive(str(args.out / 'raw'), 'zip', args.raw)
    for name in ('processed', 'run', 'evaluation', 'figures', 'replay', 'audit'):
        shutil.copytree(getattr(args, name), args.out / name)
    if args.anvil:
        shutil.copytree(args.anvil, args.out / 'anvil-current')
    if args.proposal_review:
        shutil.copyfile(args.proposal_review, args.out / 'proposal-review.json')
    if args.source_documents:
        shutil.make_archive(str(args.out / 'source-documents'), 'zip', args.source_documents)
    manifest = {
        'purpose': 'Completed DAO participation study; all data local and inspectable',
        'python_version': sys.version,
        'raw_archive': 'raw.zip',
        'git_head_at_packaging': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
        'source_sha256': {str(p).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest()
                          for folder in ('dao_abm', 'scripts', 'configs') for p in sorted(Path(folder).glob('*'))
                          if p.is_file() and p.suffix in ('.py', '.json', '.ps1', '.sh')},
        'environment': subprocess.check_output([sys.executable, '-m', 'pip', 'freeze'], text=True).splitlines(),
        'files_sha256': {str(p.relative_to(args.out)).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in sorted(args.out.rglob('*')) if p.is_file()},
    }
    (args.out / 'package.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(f'Packaged {len(manifest["files_sha256"])} files at {args.out}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('raw', 'processed', 'run', 'evaluation', 'figures', 'replay', 'audit', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--anvil', type=Path)
    parser.add_argument('--proposal-review', type=Path)
    parser.add_argument('--source-documents', type=Path)
    package(parser.parse_args())
