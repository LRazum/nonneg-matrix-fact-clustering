import os
from pathlib import Path
import sys
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import cv, parallel_cv
from tests.test_cv import HARMONICS, PITCHES, TemporaryDirectoryTestCase, dataset, small_config

ONE_THREAD = {name: "1" for name in parallel_cv.THREAD_VARIABLES}


def salience(A, freqs, pitches):
    return np.vstack([A[HARMONICS[k][0]] for k in range(len(pitches))])


class PlanTests(unittest.TestCase):
    def test_each_template_is_learned_once_and_folds_wait_for_their_activations(self):
        order, needs, _ = parallel_cv.plan_jobs([0, 1, 2, 3], [0, 1, 2, 3], ["kl", "peaks"],
                                                {"kl": True, "peaks": False})
        learnings = [job for job in order if job[0] == "W"]
        self.assertEqual(len(learnings), 4 + 6)  # outer folds + unordered pairs
        self.assertEqual(len(set(learnings)), len(learnings))
        self.assertEqual(needs[("F", "kl", 2)], {("H", "kl", (2,), 2), ("H", "kl", (0, 2), 0),
                                                 ("H", "kl", (1, 2), 1), ("H", "kl", (2, 3), 3)})
        self.assertEqual(needs[("F", "peaks", 2)], {("H", "peaks", (), p) for p in range(4)})
        self.assertEqual(order[0][:2], ("W", "kl"))  # longest work starts first

    def test_only_the_requested_folds_are_planned(self):
        order, _, _ = parallel_cv.plan_jobs([0, 1, 2], [1], ["kl"], {"kl": True})
        self.assertEqual({job for job in order if job[0] == "W"},
                         {("W", "kl", (1,)), ("W", "kl", (0, 1)), ("W", "kl", (1, 2))})


class PrefillTests(TemporaryDirectoryTestCase):
    def run_both(self, config, folds=None):
        sequential = cv.run_cv(dataset(), PITCHES, config, cache_root=self.tmp / "seq",
                               data_key="t", folds=folds, peaks_salience=salience)
        with mock.patch.dict(os.environ, ONE_THREAD):
            parallel_cv.prefill(dataset(), PITCHES, config, cache_root=self.tmp / "par",
                                data_key="t", jobs=3, folds=folds, peaks_salience=salience)
        with mock.patch.object(cv.NMFMethod, "fit", side_effect=AssertionError("refit")), \
             mock.patch.object(cv.NMFMethod, "activations", side_effect=AssertionError("resolve")):
            parallel = cv.run_cv(dataset(), PITCHES, config, cache_root=self.tmp / "par",
                                 data_key="t", folds=folds, peaks_salience=salience)
        return sequential, parallel

    def test_filled_cache_gives_the_sequential_results_without_recomputation(self):
        sequential, parallel = self.run_both(small_config(methods=("kl", "frobenius", "peaks")))
        self.assertEqual(parallel, sequential)

    def test_subset_of_folds(self):
        sequential, parallel = self.run_both(small_config(methods=("kl",)), folds=[2])
        self.assertEqual(parallel, sequential)

    def test_requires_one_blas_thread_per_worker(self):
        with mock.patch.dict(os.environ, {"OMP_NUM_THREADS": "4"}):
            with self.assertRaises(RuntimeError):
                parallel_cv.prefill(dataset(), PITCHES, small_config(), cache_root=self.tmp,
                                    data_key="t", jobs=2)

    def test_failed_job_is_reported(self):
        def broken(A, freqs, pitches):
            raise FloatingPointError("broken salience")

        with mock.patch.dict(os.environ, ONE_THREAD), self.assertRaises(RuntimeError) as caught:
            parallel_cv.prefill(dataset(), PITCHES, small_config(methods=("peaks",)),
                                cache_root=self.tmp, data_key="t", jobs=2, peaks_salience=broken)
        self.assertIn("broken salience", str(caught.exception.__cause__))


if __name__ == "__main__":
    unittest.main()
