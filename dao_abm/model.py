"""Discrete-time logistic calibration and simultaneous Mesa participation."""
from dataclasses import dataclass

from mesa import Agent, Model
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit


@dataclass(frozen=True)
class Proposal:
    identifier: str
    start: int
    end: int
    activity: np.ndarray
    event_bins: np.ndarray


def temporal_split(proposals):
    """Group tied starts and purge unfinished labels at fit and selection cutoffs."""
    ordered = sorted(proposals, key=lambda p: (p.start, p.identifier))
    n = len(ordered)
    if n < 5:
        raise ValueError("Need at least five evaluable proposals and three distinct time groups")
    validation_start = ordered[n * 3 // 5].start
    test_start = ordered[n * 4 // 5].start
    train = [p for p in ordered if p.start < validation_start and p.end < validation_start]
    validation = [p for p in ordered if validation_start <= p.start < test_start and p.end < test_start]
    test = [p for p in ordered if p.start >= test_start]
    if not train or not validation or not test:
        raise ValueError("At least one split is empty after grouping ties and purging overlapping labels")
    return train, validation, test


def risk_table(proposals, bins, interactive):
    """At each bin, include agents with no event strictly before the bin."""
    features, outcomes = [], []
    for p in proposals:
        for step in range(bins):
            risk = (p.event_bins < 0) | (p.event_bins >= step)
            event = p.event_bins[risk] == step
            design = np.zeros((int(risk.sum()), bins + 1 + int(interactive)))
            design[:, step] = 1
            design[:, bins] = p.activity[risk]
            if interactive:
                design[:, bins + 1] = np.mean((p.event_bins >= 0) & (p.event_bins < step))
            features.append(design)
            outcomes.append(event)
    return np.concatenate(features), np.concatenate(outcomes).astype(float)


def calibrate(proposals, bins, interactive, penalty):
    x, y = risk_table(proposals, bins, interactive)
    if len(y) == 0 or not (0 < y.sum() < len(y)):
        raise ValueError("Training risk set needs both event and non-event rows")

    def objective(coef):
        z = x @ coef
        loss = np.logaddexp(0, z).sum() - y @ z + penalty / 2 * (coef @ coef)
        gradient = x.T @ (expit(z) - y) + penalty * coef
        return loss, gradient

    fit = minimize(objective, np.zeros(x.shape[1]), jac=True, method="L-BFGS-B")
    if not fit.success:
        raise ValueError(f"Logistic fit failed: {fit.message}")
    return fit.x


class Voter(Agent):
    def __init__(self, model, voter_id, activity):
        super().__init__(model)
        self.voter_id = voter_id
        self.activity = activity
        self.vote_bin = None


class Participation(Model):
    """A proposal is one run; agents register once and share the prior-bin signal."""

    def __init__(self, activity, coefficients, bins, seed):
        super().__init__(seed=int(seed))
        self.activity = np.asarray(activity)
        if not len(self.activity):
            raise ValueError("At least one agent is required")
        self.voters = [Voter(self, i, value) for i, value in enumerate(self.activity)]
        self.coefficients = coefficients
        self.bins = bins
        self.vote_bins = np.full(len(activity), -1, dtype=int)
        self.cumulative = []

    def step(self):
        step = len(self.cumulative)
        if step >= self.bins:
            raise ValueError("Proposal has already ended")
        prior = np.count_nonzero(self.vote_bins >= 0) / len(self.voters)
        coefficients = self.coefficients
        signal = coefficients[-1] * prior if len(coefficients) == self.bins + 2 else 0
        p = expit(coefficients[step] + coefficients[self.bins] * self.activity + signal)
        # Draw for all agents so paired runs align even when prior outcomes differ.
        new = (self.vote_bins < 0) & (self.rng.random(len(self.voters)) < p)
        self.vote_bins[new] = step
        for i in np.flatnonzero(new):
            self.voters[i].vote_bin = step
        self.cumulative.append(int(np.count_nonzero(self.vote_bins >= 0)))

    def run(self):
        for _ in range(self.bins):
            self.step()
        return np.array(self.cumulative)


def quorum_count(size, basis_points):
    """Round a fixed participation fraction upward with exact integer arithmetic."""
    return (size * basis_points + 9999) // 10000
