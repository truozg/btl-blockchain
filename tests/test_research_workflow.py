"""Reference checks for the scientific comparisons used in the report."""
import unittest
import numpy as np
from scipy.special import logit

from dao_abm.model import Participation, Proposal, m0_final_probabilities, simulate_path, temporal_split, temporal_cutoffs
from dao_abm.experiment import scenario, select_model, activity_weights


class ResearchTests(unittest.TestCase):
    def test_cutoffs_are_fixed_before_purging_labels(self):
        ps = [Proposal(str(i), i*10, i*10+1, np.ones(2), np.array([0, -1])) for i in range(10)]
        ps[4] = Proposal('4', 40, 65, ps[4].activity, ps[4].event_bins)
        ps[6] = Proposal('6', 60, 85, ps[6].activity, ps[6].event_bins)
        cuts = temporal_cutoffs(ps)
        self.assertEqual(cuts, (60, 80))
        train, _, _ = temporal_split(ps, cutoffs=cuts)
        self.assertEqual([p.identifier for p in train], ['0', '1', '2', '3', '5'])
    def test_m0_reference_probability(self):
        coef = [logit(.1), logit(.1), 0]
        np.testing.assert_allclose(m0_final_probabilities([0, 1], coef, 2), [.19, .19])

    def test_fast_path_matches_mesa(self):
        for coef in ([0, -1, .5], [0, -1, .5, 2]):
            a = np.linspace(0, 1, 20)
            np.testing.assert_equal(simulate_path(a, coef, 2, 42), Participation(a, coef, 2, 42).run())

    def test_m0_iid_mean_and_variance_follow_reference(self):
        p = .19
        coefficients = [logit(.1), logit(.1), 0]
        for n in (20, 200):
            samples = np.array([simulate_path(np.ones(n), coefficients, 2, seed)[-1] / n
                                for seed in range(4000)])
            variance = p * (1 - p) / n
            self.assertLess(abs(samples.mean() - p), 5 * np.sqrt(variance / len(samples)))
            self.assertLess(abs(samples.var(ddof=1) / variance - 1), .15)

    def test_extreme_hazards_respect_bounds(self):
        np.testing.assert_equal(simulate_path([0, 1], [-1000, -1000, 0], 2, 1), [0, 0])
        np.testing.assert_equal(simulate_path([0, 1], [1000, 1000, 0], 2, 1), [2, 2])

    def test_shared_cutoffs(self):
        ps = [Proposal(str(i), i * 10, i * 10 + 1, np.ones(2), np.array([0, -1])) for i in range(10)]
        train, val, test = temporal_split(ps[1:], cutoffs=(60, 80))
        self.assertEqual([p.identifier for p in val], ['6', '7'])
        self.assertEqual([p.identifier for p in test], ['8', '9'])

    def test_selection_prefers_turnout_then_brier_then_m0(self):
        self.assertEqual(select_model({'M0': (.1, .3), 'M1': (.2, .1)}), 'M0')
        self.assertEqual(select_model({'M1': (.1, .1), 'M0': (.1, .1)}), 'M0')

    def test_equal_proposal_sampling(self):
        ps = [Proposal('a', 0, 1, np.ones(1), np.array([0])),
              Proposal('b', 2, 3, np.ones(3), np.array([0, -1, -1]))]
        np.testing.assert_allclose(activity_weights(ps, 'equal_proposal'), [.5, 1/6, 1/6, 1/6])

    def test_fixed_repeats_and_shared_thresholds(self):
        cfg = {'seed': 1, 'bins': 2, 'quorum_basis_points': [1000, 2000, 3000],
               'base_repeats': 2, 'max_repeats': 10, 'quorum_mcse_target': .5, 'repeats': 7}
        summary, rows = scenario([-1000, -1000, 0], [1.], cfg, 90, 'M0', 20)
        self.assertEqual([r['repeats'] for r in summary], [7, 7, 7])
        self.assertEqual(len(rows), 21)
        self.assertTrue(all(r['quorum_probability'] == 0 for r in summary))


if __name__ == '__main__':
    unittest.main()
