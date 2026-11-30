import unittest
import numpy as np
import pandas as pd
from scripts.evaluate_abm import paired_sd_contrast, paired_replications


class EvaluationTests(unittest.TestCase):
    def paired_data(self):
        return pd.DataFrame([
            {'n': n, 'replicate': r, 'turnout': r / 10, 'reached': int(r > 0)}
            for n in (20, 1000) for r in range(3)
        ])

    def test_complete_fixed_repetitions_are_preserved(self):
        pair = paired_replications(self.paired_data(), 20, 1000, 3)
        self.assertEqual(pair.replicate.tolist(), [0, 1, 2])

    def test_unequal_repetitions_are_rejected_instead_of_truncated(self):
        data = self.paired_data().drop(index=5)
        with self.assertRaisesRegex(ValueError, 'complete fixed'):
            paired_replications(data, 20, 1000, 3)

    def test_adaptive_repetitions_are_not_given_fixed_sample_intervals(self):
        with self.assertRaisesRegex(ValueError, 'fixed repetitions'):
            paired_replications(self.paired_data(), 20, 1000, None)

    def test_duplicate_replicates_are_rejected(self):
        data = pd.concat([self.paired_data(), self.paired_data().iloc[[0]]])
        with self.assertRaisesRegex(ValueError, 'complete fixed'):
            paired_replications(data, 20, 1000, 3)

    def test_identical_paired_samples_have_no_sd_contrast(self):
        difference, se = paired_sd_contrast(np.array([0., 1., 0., 1.]), np.array([0., 1., 0., 1.]))
        self.assertEqual(difference, 0)
        self.assertEqual(se, 0)

    def test_constant_high_sample_reduces_sd(self):
        low = np.array([0., 1., 0., 1., .5])
        difference, se = paired_sd_contrast(low, np.full(5, .5))
        self.assertAlmostEqual(difference, -low.std(ddof=1))
        self.assertGreater(se, 0)
