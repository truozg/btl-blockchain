"""Select M0/M1 with held-out proposals, test forecasts and run size scenarios."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .model import Proposal, calibrate, quorum_count, temporal_split, simulate_path


def select_model(scores):
    """Select by turnout MAE, then quorum Brier, preferring M0 on ties."""
    return min(scores, key=lambda name: (*scores[name], name))


def activity_weights(proposals, sampling):
    if sampling == "pairs":
        return None
    if sampling != "equal_proposal":
        raise ValueError("Unknown sampling mode")
    return np.concatenate([np.full(len(p.activity), 1 / (len(proposals) * len(p.activity)))
                           for p in proposals])


def load_proposals(directory, window, bins):
    cohorts = pd.read_csv(directory / "cohorts.csv")
    agents = pd.read_csv(directory / "agents.csv.gz")
    lookup = {
        pid: group for pid, group in agents[agents.window == window].groupby("proposal_id")
    }
    for row in cohorts[(cohorts.window == window) & (cohorts.cohort_size > 0)].itertuples():
        group = lookup[row.proposal_id]
        if len(group) != row.cohort_size or group.address.nunique() != row.cohort_size:
            raise ValueError(f"Inconsistent cohort membership in {row.proposal_id}")
        vote = group.vote_time
        if ((vote.dropna() < row.start) | (vote.dropna() >= row.end)).any():
            raise ValueError(f"Found a vote time outside the modeled interval in {row.proposal_id}")
        events = np.floor((vote.fillna(row.start) - row.start) * bins / (row.end - row.start))
        yield Proposal(row.proposal_id, row.start, row.end, group.activity.to_numpy(),
                       np.where(vote.isna(), -1, events).astype(int))


def seed_for(seed, *coordinates):
    return int(np.random.SeedSequence([seed, *coordinates]).generate_state(1)[0])


def evaluation(proposals, coef, config, seed, stage, window, model_name):
    bins = config["bins"]
    reps = config.get("evaluation_repeats", config["base_repeats"])
    threshold = config["quorum_basis_points"][0]
    for i, p in enumerate(proposals):
        n = len(p.activity)
        cutoff = quorum_count(n, threshold)
        observed_path = np.array([
            np.count_nonzero((p.event_bins >= 0) & (p.event_bins <= step))
            for step in range(bins)
        ])
        actual = observed_path[-1]
        simulations = np.array([
            simulate_path(p.activity, coef, bins, seed_for(seed, stage, window, i, r))
            for r in range(reps)
        ])
        final = simulations[:, -1]
        hits = simulations >= cutoff
        probability = float(np.mean(hits[:, -1]))
        crossing = np.where(hits[:, -1], (hits.argmax(axis=1) + 1) / bins, 1.0)
        observed_crossing = ((observed_path >= cutoff).argmax() + 1) / bins if actual >= cutoff else 1.0
        record = {
            "proposal_id": p.identifier, "window": window, "model": model_name, "n": n,
            "observed_turnout": actual / n, "predicted_turnout": float(final.mean() / n),
            "observed_quorum": int(actual >= cutoff), "predicted_quorum": probability,
            "absolute_error": abs(float(final.mean()) - actual) / n,
            "brier": (probability - int(actual >= cutoff)) ** 2,
            "observed_restricted_time_fraction": observed_crossing,
            "forecast_restricted_time_fraction": crossing.mean(),
            "absolute_restricted_time_error": abs(crossing.mean() - observed_crossing),
            "path_mae": np.abs(simulations.mean(axis=0) - observed_path).mean() / n,
        }
        for bp in config["quorum_basis_points"]:
            observed = int(actual >= quorum_count(n, bp))
            probability = float(np.mean(final >= quorum_count(n, bp)))
            record.update({f"observed_quorum_{bp}": observed,
                           f"predicted_quorum_{bp}": probability,
                           f"brier_{bp}": (probability - observed) ** 2})
        yield record


def wilson(success, n):
    z = 1.95996398454
    p = success / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * np.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / denom
    return max(0, center - half), min(1, center + half)


def scenario(coef, activities, config, window, model_name, n, weights=None):
    seed, bins = config["seed"], config["bins"]
    thresholds = np.array([quorum_count(n, bp) for bp in config["quorum_basis_points"]])
    records = []
    goal = config["quorum_mcse_target"]
    base = config["base_repeats"]
    maximum = config.get("repeats", config["max_repeats"])
    for replicate in range(maximum):
        traits_seed = seed_for(seed, 30, window, replicate)
        votes_seed = seed_for(seed, 31, window, replicate)
        a = np.random.default_rng(traits_seed).choice(activities, size=n, replace=True, p=weights)
        counts = simulate_path(a, coef, bins, votes_seed)
        hit = counts[:, None] >= thresholds
        reached = hit.any(axis=0)
        first = np.where(reached, hit.argmax(axis=0) + 1, -1)
        records.append((traits_seed, votes_seed, counts[-1] / n, first))
        total = replicate + 1
        if "repeats" not in config and total % base == 0:
            hits = np.stack([r[3] >= 0 for r in records]).sum(axis=0)
            # Add half an observation at each boundary to avoid a zero planning error.
            rates = (hits + 0.5) / (total + 1)
            if np.max(np.sqrt(rates * (1 - rates) / total)) <= goal:
                break
    iterations, summaries = [], []
    turnout = [r[2] for r in records]
    for j, threshold in enumerate(config["quorum_basis_points"]):
        first = np.array([r[3][j] for r in records])
        hit = first >= 0
        first_fraction = np.where(hit, first / bins, 1.0)
        low, high = wilson(int(hit.sum()), len(records))
        rate = float(hit.mean())
        planning_rate = (hit.sum() + 0.5) / (len(records) + 1)
        summaries.append({
            "window": window, "model": model_name, "n": n, "threshold_bp": threshold,
            "repeats": len(records), "quorum_probability": rate, "quorum_ci_low": low,
            "quorum_ci_high": high, "quorum_mcse": np.sqrt(rate * (1 - rate) / len(records)),
            "planning_mcse": np.sqrt(planning_rate * (1 - planning_rate) / len(records)),
            "mean_turnout": np.mean(turnout), "sd_turnout": np.std(turnout, ddof=1),
            "turnout_mcse": np.std(turnout, ddof=1) / np.sqrt(len(records)),
            "turnout_p025": np.quantile(turnout, .025), "turnout_p975": np.quantile(turnout, .975),
            "restricted_mean_time_fraction": first_fraction.mean(),
            "mean_time_fraction_if_reached": first_fraction[hit].mean() if hit.any() else None,
        })
        iterations.extend((window, model_name, n, threshold, k, ts, vs, fraction,
                           int(hit[k]), first_fraction[k])
                          for k, (ts, vs, fraction, _) in enumerate(records))
    return summaries, iterations


def run_experiments(processed, config, out, source):
    """Fit locked designs with shared chronological boundaries and archive results."""
    primary_window = config['windows_days'][0]
    primary_bins = config['bins']
    primary = list(load_proposals(processed, primary_window, primary_bins))
    initial = temporal_split(primary)
    cutoffs = (min(p.start for p in initial[1]), min(p.start for p in initial[2]))
    designs = [(w, primary_bins, 'pairs') for w in config['windows_days']]
    designs += [(primary_window, b, 'pairs') for b in config.get('bins_sensitivity', [])]
    designs += [(primary_window, primary_bins, s) for s in config.get('sampling_sensitivity', [])]
    results, held_out, summaries, replications, baselines = [], [], [], [], []
    selections = {}
    for window, bins, sampling in designs:
        key = f'w{window}-b{bins}-{sampling}'
        local = {**config, 'bins': bins}
        proposals = list(load_proposals(processed, window, bins))
        train, validation, test = temporal_split(proposals, cutoffs=cutoffs)
        fitted, choices = {}, {}
        baseline = float(np.mean([np.mean(p.event_bins >= 0) for p in train]))
        for stage_name, cases in (('validation', validation), ('test', test)):
            for p in cases:
                observed = float(np.mean(p.event_bins >= 0))
                baselines.append({'design_id': key, 'stage': stage_name, 'proposal_id': p.identifier,
                                  'observed_turnout': observed, 'predicted_turnout': baseline,
                                  'absolute_error': abs(observed - baseline)})
        for name, interactive in (('M0', False), ('M1', True)):
            coef = calibrate(train, bins, interactive, config['l2_penalty'])
            fitted[name] = coef
            scores = list(evaluation(validation, coef, local, config['seed'], 1, window, name))
            for row in scores:
                row.update(design_id=key, bins=bins, sampling=sampling)
            results.extend(scores)
            choices[name] = (float(np.mean([s['absolute_error'] for s in scores])),
                             float(np.mean([s['brier'] for s in scores])))
        winner = select_model(choices)
        sizes = np.array([len(p.activity) for p in train])
        selections[key] = {
            'selected': winner, 'criterion': ['turnout MAE', 'quorum Brier', 'model name'],
            'window': window, 'bins': bins, 'sampling': sampling,
            'coefficients': {k: v.tolist() for k, v in fitted.items()},
            'baseline_turnout': baseline,
            'train_n': {'min': int(sizes.min()), 'median': float(np.median(sizes)), 'max': int(sizes.max())},
            'cutoffs': list(cutoffs),
            'split_ids': {k: [p.identifier for p in cases] for k, cases in
                          (('train', train), ('validation', validation), ('test', test))},
            'purged_ids': sorted({p.identifier for p in proposals} - {p.identifier for p in train + validation + test}),
        }
        for name, coef in fitted.items():
            scores = list(evaluation(test, coef, local, config['seed'], 2, window, name))
            for row in scores:
                row.update(design_id=key, bins=bins, sampling=sampling)
            held_out.extend(scores)
        activities = np.concatenate([p.activity for p in train])
        weights = activity_weights(train, sampling)
        for n in config['sizes']:
            for name, coef in fitted.items():
                summary, runs = scenario(coef, activities, local, window, name, n, weights=weights)
                for row in summary:
                    row.update(design_id=key, bins=bins, sampling=sampling,
                               extrapolation=bool(n < sizes.min() or n > sizes.max()))
                summaries.extend(summary)
                columns = ['window', 'model', 'n', 'threshold_bp', 'replicate', 'traits_seed',
                           'vote_seed', 'turnout', 'reached', 'time_fraction_or_censoring']
                replications.extend({**dict(zip(columns, row)), 'design_id': key, 'bins': bins,
                                     'sampling': sampling} for row in runs)
        print(f'{key}: splits {len(train)}/{len(validation)}/{len(test)}, selected {winner}', flush=True)
    pd.DataFrame(results).to_csv(out / 'validation.csv', index=False)
    test_frame = pd.DataFrame(held_out)
    test_frame.to_csv(out / 'test.csv', index=False)
    common_ids = set.intersection(*(set(s['split_ids']['test']) for s in selections.values()))
    test_frame[test_frame.proposal_id.isin(common_ids)].to_csv(out / 'common_test.csv', index=False)
    pd.DataFrame(baselines).to_csv(out / 'baseline.csv', index=False)
    pd.DataFrame(summaries).to_csv(out / 'scenarios.csv', index=False)
    pd.DataFrame(replications).to_csv(out / 'replications.csv.gz', index=False)
    manifest = {
        'data_class': 'SIMULATED', 'source': source, 'config': config,
        'primary_design': f'w{primary_window}-b{primary_bins}-pairs', 'selections': selections,
        'common_test_ids': sorted(common_ids),
        'uncertainty': 'Conditional on fitted coefficients; held-out sample is small; parameter uncertainty not propagated.',
        'stopping': 'fixed' if 'repeats' in config else 'adaptive',
        'processed_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in sorted(processed.iterdir()) if p.is_file()},
        'outputs_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in sorted(out.iterdir()) if p.is_file()},
    }
    (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--processed", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=Path("configs/experiment.json"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--allow-retained-timestamp", action="store_true",
                        help="explicitly model time of the retained vote after source audit")
    args = parser.parse_args()
    source = json.loads((args.processed / "provenance.json").read_text())
    if source.get("timestamp_basis") != "retained_snapshot_vote_created":
        parser.error("unsupported vote timestamp provenance")
    if not args.allow_retained_timestamp:
        parser.error("review the retained vote-time limitation before explicitly opting in")
    config = json.loads(args.config.read_text())
    if (config["bins"] < 1 or config["base_repeats"] < 2
        or config["max_repeats"] < config["base_repeats"]
        or config["l2_penalty"] <= 0
        or not 0 < config["quorum_mcse_target"]
        or not all(0 < q <= 10000 for q in config["quorum_basis_points"])
        or not all(n > 0 for n in config["sizes"])):
        parser.error("scenario configuration contains invalid bounds")
    if config.get('repeats', 2) < 2 or config.get('evaluation_repeats', 2) < 2:
        parser.error('At least two repetitions are required')
    args.out.mkdir(parents=True, exist_ok=False)
    run_experiments(args.processed, config, args.out, source)


if __name__ == "__main__":
    main()
