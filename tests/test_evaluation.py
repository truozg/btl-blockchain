import unittest
import numpy as np
from scripts.evaluate_abm import paired_sd_contrast


class EvaluationTests(unittest.TestCase):
    def test_identical_paired_samples_have_no_sd_contrast(self):
        difference, se = paired_sd_contrast(np.array([0., 1., 0., 1.]), np.array([0., 1., 0., 1.]))
        self.assertEqual(difference, 0)
        self.assertEqual(se, 0)

    def test_constant_high_sample_reduces_sd(self):
        low = np.array([0., 1., 0., 1., .5])
        difference, se = paired_sd_contrast(low, np.full(5, .5))
        self.assertAlmostEqual(difference, -low.std(ddof=1))
        self.assertGreater(se, 0)
