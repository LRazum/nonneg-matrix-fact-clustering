import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # repository root: experiments/

from experiments import cv, export_templates  # noqa: E402

KEY = "data-key-for-test"
SHAPE = (7, 5)


def write_cache(cache: Path, config: cv.CVConfig, seeds, folds, objectives=("kl", "frobenius")):
    """Store a distinct W for every (objective, seed, fold) where the C4 cache keeps it."""
    stored = {}
    for objective in objectives:
        for seed in seeds:
            fingerprint = cv._fingerprint(
                KEY, cv.NMFMethod(objective, replace(config, seed=seed)).learning_settings())
            for fold in folds:
                rng = np.random.default_rng([seed, fold, len(objective)])
                W = rng.random(SHAPE)
                path = cache / fingerprint / f"W-excl-{fold}.npz"
                path.parent.mkdir(parents=True, exist_ok=True)
                np.savez(path, x=W)
                stored[export_templates.matrix_name(objective, fold, seed)] = W
    return stored


class ExportTemplatesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cache = Path(self.tmp.name)
        self.config = cv.CVConfig(methods=("kl", "frobenius"), max_iter=200, tol=1e-4,
                                  transcribe_max_iter=500, transcribe_tol=1e-5)

    def test_all_36_matrices_are_collected_with_their_labels(self) -> None:
        stored = write_cache(self.cache, self.config, [0, 1, 2], range(6))
        matrices, rows = export_templates.collect(self.config, self.cache, KEY, [0, 1, 2], range(6),
                                                  shape=SHAPE)
        self.assertEqual(len(matrices), 36)
        self.assertEqual(sorted(matrices), sorted(stored))
        for name, W in stored.items():
            np.testing.assert_array_equal(matrices[name], W)
        row = next(r for r in rows if r["name"] == "kl_fold3_seed2")
        self.assertEqual((row["objective"], row["fold"], row["held_out_player"], row["seed"]),
                         ("kl", 3, 3, 2))
        self.assertEqual(row["learning_settings"]["seed"], 2)
        self.assertEqual(row["sha256"], export_templates.sha256_of(stored["kl_fold3_seed2"]))
        self.assertEqual(len({r["fingerprint"] for r in rows}), 6)  # per objective and seed
        json.dumps(rows)

    def test_seeds_and_objectives_are_kept_apart_in_the_cache(self) -> None:
        write_cache(self.cache, self.config, [0, 1], [0])
        matrices, _ = export_templates.collect(self.config, self.cache, KEY, [0, 1], [0])
        self.assertFalse(np.array_equal(matrices["kl_fold0_seed0"], matrices["kl_fold0_seed1"]))
        self.assertFalse(np.array_equal(matrices["kl_fold0_seed0"], matrices["frobenius_fold0_seed0"]))

    def test_missing_matrices_are_reported_and_never_substituted(self) -> None:
        write_cache(self.cache, self.config, [0, 1], range(6))
        with self.assertRaises(ValueError) as caught:
            export_templates.collect(self.config, self.cache, KEY, [0, 1, 2], range(6))
        message = str(caught.exception)
        self.assertIn("kl_fold0_seed2", message)
        self.assertIn("frobenius_fold5_seed2", message)
        self.assertNotIn("seed1:", message)
        self.assertEqual(message.count("missing"), 12)

    def test_other_learning_settings_do_not_match_the_cache(self) -> None:
        write_cache(self.cache, self.config, [0], [0])
        other = replace(self.config, tol=1e-3)
        with self.assertRaises(ValueError):
            export_templates.collect(other, self.cache, KEY, [0], [0])
        with self.assertRaises(ValueError):
            export_templates.collect(self.config, self.cache, "another-data-key", [0], [0])

    def test_invalid_matrices_are_rejected(self) -> None:
        write_cache(self.cache, self.config, [0], [0, 1], objectives=("kl",))
        fingerprint = cv._fingerprint(KEY, cv.NMFMethod("kl", self.config).learning_settings())
        bad = np.ones(SHAPE)
        bad[0, 0] = -1.0
        np.savez(self.cache / fingerprint / "W-excl-0.npz", x=bad)
        nan = np.ones(SHAPE)
        nan[1, 1] = np.nan
        np.savez(self.cache / fingerprint / "W-excl-1.npz", x=nan)
        with self.assertRaises(ValueError) as caught:
            export_templates.collect(self.config, self.cache, KEY, [0], [0, 1], objectives=("kl",))
        self.assertIn("kl_fold0_seed0", str(caught.exception))
        self.assertIn("kl_fold1_seed0", str(caught.exception))

    def test_unexpected_shape_is_rejected(self) -> None:
        write_cache(self.cache, self.config, [0], [0], objectives=("kl",))
        with self.assertRaises(ValueError):
            export_templates.collect(self.config, self.cache, KEY, [0], [0], objectives=("kl",),
                                     shape=(7, 6))


if __name__ == "__main__":
    unittest.main()
