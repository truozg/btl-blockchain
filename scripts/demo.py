"""Reproduce a small ABM proposal and print each simultaneous update."""
import argparse
import hashlib
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from scipy.special import expit
from dao_abm.artifacts import verify_run
from dao_abm.experiment import load_proposals, seed_for
from dao_abm.model import Participation, quorum_count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, default=Path('deliverables/research'))
    parser.add_argument('--n', type=int, default=20)
    args = parser.parse_args()
    if args.n < 1:
        parser.error('n must be positive')
    manifest = verify_run(args.package / 'run')
    processed = args.package / 'processed'
    for name, sha in manifest['processed_sha256'].items():
        if hashlib.sha256((processed / name).read_bytes()).hexdigest() != sha:
            raise ValueError(f'Processed checksum mismatch: {name}')
    selected = manifest['selections'][manifest['primary_design']]
    ids = set(selected['split_ids']['train'])
    train = [p for p in load_proposals(processed, selected['window'], selected['bins']) if p.identifier in ids]
    pool = np.concatenate([p.activity for p in train])
    seed = manifest['config']['seed']
    activity = np.random.default_rng(seed_for(seed, 30, selected['window'], 0)).choice(pool, size=args.n)
    name = selected['selected']
    coef = selected['coefficients'][name]
    model = Participation(activity, coef, selected['bins'], seed_for(seed, 31, selected['window'], 0))
    print(f'Model {name}, N={args.n}, B={selected["bins"]}, seed={seed}')
    print('Activity of first five agents:', np.round(activity[:5], 3).tolist())
    print('First-bin probabilities:', np.round(expit(coef[0] + coef[selected['bins']] * activity[:5]), 3).tolist())
    for step in range(selected['bins']):
        before = int(np.count_nonzero(model.vote_bins >= 0))
        model.step()
        after = model.cumulative[-1]
        print(f'Bin {step+1:2}: prior F={before/args.n:.3f}, new={after-before}, total={after}/{args.n}')
    required = quorum_count(args.n, 2000)
    print(f'20% research threshold needs {required} votes. Reached: {model.cumulative[-1] >= required}')
    print('One simulated proposal conditional on fitted parameters. Read report for forecast limitations.')


if __name__ == '__main__':
    main()
