"""Exercise fitting, split reuse, output integrity and baseline via normal pipeline."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import pandas as pd
from dao_abm.experiment import run_experiments
from dao_abm.artifacts import verify_run


class PipelineTests(unittest.TestCase):
    def test_complete_run_has_shared_test_ids_and_exact_replications(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            processed, out = root / 'processed', root / 'run'
            processed.mkdir()
            out.mkdir()
            cohorts, agents = [], []
            for window in (90, 60, 180):
                for i in range(15):
                    start = i * 100 + 1000
                    cohorts.append((window, str(i), start, start + 10, 2))
                    agents.extend([(window, str(i), 'a', .25, start + 2),
                                   (window, str(i), 'b', .75, None)])
            pd.DataFrame(cohorts, columns=['window', 'proposal_id', 'start', 'end', 'cohort_size']).to_csv(processed / 'cohorts.csv', index=False)
            pd.DataFrame(agents, columns=['window', 'proposal_id', 'address', 'activity', 'vote_time']).to_csv(processed / 'agents.csv.gz', index=False)
            config = {'windows_days': [90, 60, 180], 'bins': 2, 'sizes': [3, 7],
                      'quorum_basis_points': [2000, 1000, 3000], 'seed': 1, 'l2_penalty': 1,
                      'base_repeats': 2, 'max_repeats': 4, 'repeats': 4,
                      'evaluation_repeats': 4, 'quorum_mcse_target': .5}
            with contextlib.redirect_stdout(io.StringIO()):
                run_experiments(processed, config, out, {'data_class': 'TEST_FIXTURE'})
            manifest = verify_run(out)
            splits = [s['split_ids']['test'] for s in manifest['selections'].values()]
            self.assertTrue(all(ids == splits[0] for ids in splits))
            self.assertEqual(len(pd.read_csv(out / 'replications.csv.gz')), 3 * 2 * 2 * 3 * 4)
            baseline = pd.read_csv(out / 'baseline.csv')
            self.assertTrue((baseline.predicted_turnout == .5).all())
            self.assertEqual(set(pd.read_csv(out / 'scenarios.csv').repeats), {4})


if __name__ == '__main__':
    unittest.main()
