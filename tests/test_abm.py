"""Algorithm tests on synthetic in-memory scenarios, excluded from research outputs."""
from collections import defaultdict
import unittest

import numpy as np

from dao_abm.data import prepare_cohorts
from dao_abm.experiment import scenario
from dao_abm.model import (
    Participation, Proposal, calibrate, quorum_count, risk_table, temporal_split,
)


class DataTests(unittest.TestCase):
    def test_history_excludes_open_and_endpoint_coincidence(self):
        proposals = {
            row["id"]: row for row in (
                {"id": "closed", "start": 5, "end": 9},
                {"id": "coincident", "start": 5, "end": 10},
                {"id": "target", "start": 10, "end": 13},
            )
        }
        votes = defaultdict(dict, {
            "closed": {"agent-a": {"created": 7}},
            "coincident": {"agent-b": {"created": 7}},
            "target": {"agent-a": {"created": 11}, "agent-c": {"created": 12}},
        })
        (_, members, historical, outside), = prepare_cohorts(proposals, votes, 10, 11, 90)
        self.assertEqual(members, [("agent-a", 1.0, 11)])
        self.assertEqual((historical, outside), (1, 1))


class ModelTests(unittest.TestCase):
    def test_risk_set_and_lag_signal(self):
        p = Proposal("p", 0, 10, np.array([.25, .5, .75]), np.array([0, 1, -1]))
        features, outcomes = risk_table([p], 2, True)
        np.testing.assert_equal(outcomes, [1, 0, 0, 1, 0])
        np.testing.assert_allclose(features[:, -1], [0, 0, 0, 1 / 3, 1 / 3])

    def test_temporal_purge_and_tied_starts(self):
        epochs = list(range(0, 100, 10))
        epochs[5] = epochs[6]
        proposals = [Proposal(str(i), start, max(start + 1, 60 if i == 3 else 0),
                              np.array([.5]), np.array([0]))
                     for i, start in enumerate(epochs)]
        train, validation, test = temporal_split(proposals)
        self.assertEqual([p.identifier for p in train], ["0", "1", "2", "4"])
        self.assertEqual([p.identifier for p in validation], ["5", "6", "7"])
        self.assertEqual([p.identifier for p in test], ["8", "9"])

    def test_fit_m0_and_m1_finite(self):
        p = Proposal("p", 0, 10, np.array([.25, .5, .75]), np.array([0, 1, -1]))
        for interactive in (False, True):
            fit = calibrate([p], 2, interactive, 1.0)
            self.assertEqual(len(fit), 3 + int(interactive))
            self.assertTrue(np.isfinite(fit).all())

    def test_deterministic_and_never_votes_twice(self):
        activity = np.arange(0, 1, .01)
        a = Participation(activity, [0, 0, 0, 0], 2, 20)
        b = Participation(activity, [0, 0, 0, 0], 2, 20)
        np.testing.assert_equal(a.run(), b.run())
        self.assertEqual(sum(v.vote_bin is not None for v in a.voters), a.cumulative[-1])
        self.assertTrue(0 <= a.cumulative[0] <= a.cumulative[-1] <= len(activity))

    def test_feedback_cannot_act_within_first_bin(self):
        activity = np.ones(40)
        a = Participation(activity, [0, 0, 0], 2, 20)
        b = Participation(activity, [0, 0, 0, 100], 2, 20)
        self.assertEqual(a.run()[0], b.run()[0])

    def test_ceil_quorum_and_all_non_hit_runs_are_preserved(self):
        self.assertEqual(quorum_count(3, 5000), 2)
        config = {"seed": 1, "bins": 2, "quorum_basis_points": [2000],
                  "quorum_mcse_target": .3, "base_repeats": 5, "max_repeats": 10}
        summaries, runs = scenario([-1000, -1000, 0], [1.0], config, 90, "M0", 20)
        self.assertEqual(len(runs), 5)
        self.assertEqual(summaries[0]["quorum_probability"], 0)
        self.assertEqual(summaries[0]["restricted_mean_time_fraction"], 1.0)
        self.assertIsNone(summaries[0]["mean_time_fraction_if_reached"])


if __name__ == "__main__":
    unittest.main()
