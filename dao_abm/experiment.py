"""Select M0/M1 with held-out proposals, test forecasts and run size scenarios."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .model import Participation, Proposal, calibrate, quorum_count, temporal_split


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
    reps = config["base_repeats"]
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
            Participation(p.activity, coef, bins, seed_for(seed, stage, window, i, r)).run()
            for r in range(reps)
        ])
        final = simulations[:, -1]
        hits = simulations >= cutoff
        probability = float(np.mean(hits[:, -1]))
        crossing = np.where(hits[:, -1], (hits.argmax(axis=1) + 1) / bins, 1.0)
        observed_crossing = ((observed_path >= cutoff).argmax() + 1) / bins if actual >= cutoff else 1.0
        yield {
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


def wilson(success, n):
    z = 1.95996398454
    p = success / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * np.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / denom
    return max(0, center - half), min(1, center + half)


def scenario(coef, activities, config, window, model_name, n):
    seed, bins = config["seed"], config["bins"]
    thresholds = np.array([quorum_count(n, bp) for bp in config["quorum_basis_points"]])
    records = []
    goal = config["quorum_mcse_target"]
    base = config["base_repeats"]
    maximum = config["max_repeats"]
    for replicate in range(maximum):
        traits_seed = seed_for(seed, 30, window, replicate)
        votes_seed = seed_for(seed, 31, window, replicate)
        a = np.random.default_rng(traits_seed).choice(activities, size=n, replace=True)
        counts = Participation(a, coef, bins, votes_seed).run()
        hit = counts[:, None] >= thresholds
        reached = hit.any(axis=0)
        first = np.where(reached, hit.argmax(axis=0) + 1, -1)
        records.append((traits_seed, votes_seed, counts[-1] / n, first))
        total = replicate + 1
        if total % base == 0:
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
    args.out.mkdir(parents=True, exist_ok=False)
    results, replications, selections, held_out, scenario_summary = [], [], {}, [], []
    for window in config["windows_days"]:
        proposals = list(load_proposals(args.processed, window, config["bins"]))
        train, validation, test = temporal_split(proposals)
        fitted = {}
        choices = []
        for name, interactive in (("M0", False), ("M1", True)):
            coef = calibrate(train, config["bins"], interactive, config["l2_penalty"])
            fitted[name] = coef
            scores = list(evaluation(validation, coef, config, config["seed"], 1, window, name))
            results.extend(scores)
            choices.append((np.mean([s["brier"] for s in scores]),
                            np.mean([s["absolute_error"] for s in scores]), name))
        winner = min(choices)[2]
        selections[window] = {
            "selected": winner, "criterion": ["Brier", "MAE", "model name"],
            "coefficients": {key: val.tolist() for key, val in fitted.items()},
            "split_ids": {k: [p.identifier for p in cases] for k, cases in
                          (("train", train), ("validation", validation), ("test", test))},
            "purged_ids": sorted({p.identifier for p in proposals}
                                 - {p.identifier for p in train + validation + test}),
        }
        for name, coef in fitted.items():
            held_out.extend(evaluation(test, coef, config, config["seed"], 2, window, name))
        activities = np.concatenate([p.activity for p in train])
        for n in config["sizes"]:
            for name, coef in fitted.items():
                summary, runs = scenario(coef, activities, config, window, name, n)
                scenario_summary.extend(summary)
                replications.extend(runs)
    pd.DataFrame(results).to_csv(args.out / "validation.csv", index=False)
    pd.DataFrame(held_out).to_csv(args.out / "test.csv", index=False)
    pd.DataFrame(scenario_summary).to_csv(args.out / "scenarios.csv", index=False)
    pd.DataFrame(replications, columns=[
        "window", "model", "n", "threshold_bp", "replicate", "traits_seed", "vote_seed",
        "turnout", "reached", "time_fraction_or_censoring",
    ]).to_csv(args.out / "replications.csv.gz", index=False)
    (args.out / "manifest.json").write_text(json.dumps({
        "data_class": "SIMULATED",
        "source": source,
        "processed_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                             for p in sorted(args.processed.iterdir()) if p.is_file()},
        "config": config, "selections": selections,
    }, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
