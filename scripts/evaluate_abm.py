"""Summarize held-out forecasts and paired size contrasts from an archived run."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from dao_abm.artifacts import verify_run


def paired_sd_contrast(low, high):
    """SD difference with paired delete-one jackknife Monte Carlo error."""
    low, high = np.asarray(low), np.asarray(high)
    if len(low) != len(high) or len(low) < 3:
        raise ValueError('At least three paired repetitions are required')
    def leave_one_sd(values):
        count = len(values) - 1
        sums = values.sum() - values
        squares = (values ** 2).sum() - values ** 2
        return np.sqrt(np.maximum(0, (squares - sums ** 2 / count) / (count - 1)))
    estimates = leave_one_sd(high) - leave_one_sd(low)
    se = np.sqrt((len(low) - 1) / len(low) * np.sum((estimates - estimates.mean()) ** 2))
    return float(high.std(ddof=1) - low.std(ddof=1)), float(se)


def paired_replications(group, n_low, n_high, repeats):
    """Require complete fixed samples; never truncate outcome-dependent runs."""
    if not isinstance(repeats, int) or isinstance(repeats, bool) or repeats < 3:
        raise ValueError('Size contrasts require at least three fixed repetitions; adaptive runs are unsupported')
    expected = set(range(repeats))
    samples = [group[group.n == n].copy() for n in (n_low, n_high)]
    for sample in samples:
        if len(sample) != repeats or sample.replicate.duplicated().any() or set(sample.replicate) != expected:
            raise ValueError('Size contrasts require complete fixed repetition IDs for both sizes')
    return samples[0].merge(samples[1], on='replicate', suffixes=('_low', '_high'),
                            validate='one_to_one').sort_values('replicate')


def evaluate(run, out):
    manifest = verify_run(run)
    reps = pd.read_csv(run / 'replications.csv.gz')
    n_low, n_high = min(manifest['config']['sizes']), max(manifest['config']['sizes'])
    pairs = [(key, paired_replications(group, n_low, n_high, manifest['config'].get('repeats')))
             for key, group in reps.groupby(['design_id', 'model', 'threshold_bp'])]
    frames = []
    for stage in ('validation', 'test'):
        data = pd.read_csv(run / f'{stage}.csv')
        for (design, model), group in data.groupby(['design_id', 'model']):
            row = {'stage': stage, 'design_id': design, 'model': model, 'proposals': len(group),
                   'mae': group.absolute_error.mean(), 'path_mae': group.path_mae.mean()}
            for bp in manifest['config']['quorum_basis_points']:
                row[f'brier_{bp}'] = group[f'brier_{bp}'].mean()
                row[f'positive_labels_{bp}'] = int(group[f'observed_quorum_{bp}'].sum())
            frames.append(row)
    baseline = pd.read_csv(run / 'baseline.csv')
    for (stage, design), group in baseline.groupby(['stage', 'design_id']):
        frames.append({'stage': stage, 'design_id': design, 'model': 'baseline',
                       'proposals': len(group), 'mae': group.absolute_error.mean()})
    out.mkdir(parents=True, exist_ok=False)
    metrics = pd.DataFrame(frames)
    metrics.to_csv(out / 'metrics.csv', index=False)
    contrasts = []
    for (design, model, bp), pair in pairs:
        for metric in ('turnout', 'reached'):
            diff = pair[f'{metric}_high'] - pair[f'{metric}_low']
            se = float(diff.std(ddof=1) / np.sqrt(len(diff)))
            contrasts.append({'design_id': design, 'model': model, 'threshold_bp': bp,
                              'metric': metric, 'n_low': n_low, 'n_high': n_high,
                              'difference': float(diff.mean()), 'mcse_difference': se,
                              'mc_ci_low': float(diff.mean() - 1.96 * se),
                              'mc_ci_high': float(diff.mean() + 1.96 * se)})
        difference, se = paired_sd_contrast(pair.turnout_low.to_numpy(), pair.turnout_high.to_numpy())
        contrasts.append({'design_id': design, 'model': model, 'threshold_bp': bp,
                          'metric': 'turnout_sd', 'n_low': n_low, 'n_high': n_high,
                          'difference': difference, 'mcse_difference': se,
                          'mc_ci_low': difference - 1.96 * se, 'mc_ci_high': difference + 1.96 * se})
    pd.DataFrame(contrasts).to_csv(out / 'size_contrasts.csv', index=False)
    common = pd.read_csv(run / 'common_test.csv')
    common.groupby(['design_id', 'model']).agg(proposals=('proposal_id', 'size'), mae=('absolute_error', 'mean')).reset_index().to_csv(out / 'common_test_metrics.csv', index=False)
    # A small held-out sample is shown proposal by proposal in the main report.
    primary_test = pd.read_csv(run / 'test.csv')
    primary_test = primary_test[primary_test.design_id == manifest['primary_design']]
    summary = {'primary_design': manifest['primary_design'],
               'primary_test': metrics[(metrics.stage == 'test') & (metrics.design_id == manifest['primary_design'])].fillna('').to_dict('records'),
               'test_proposals': int(primary_test.proposal_id.nunique()),
               'bootstrap_performed': False,
               'limitations': ['Monte Carlo intervals condition on fitted parameters.',
                               'Small test set and temporal dependence limit generalization.']}
    if primary_test.proposal_id.nunique() >= 10:
        errors = primary_test.pivot(index='proposal_id', columns='model', values='absolute_error')
        differences = (errors.M1 - errors.M0).to_numpy()
        rng = np.random.default_rng(manifest['config']['seed'])
        boot = rng.choice(differences, size=(500, len(differences))).mean(axis=1)
        summary.update(bootstrap_performed=True, bootstrap_m1_minus_m0_mae_interval=np.quantile(boot, [.025, .975]).tolist())
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    evaluate(args.run, args.out)
