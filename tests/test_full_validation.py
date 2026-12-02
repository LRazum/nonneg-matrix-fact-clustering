import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import cv, full_validation
from gitara import data, nmf, templates, transcribe


class DiagnosticsTests(unittest.TestCase):
    def test_fixed_W_result_keeps_the_actual_limit_and_history(self):
        A = np.array([[1., 4.], [3., 2.]])
        W = np.array([[1., .2, 0.], [.4, 1., 0.]])
        result = transcribe.activation_result(A, W, max_iter=2, tol=0)
        self.assertEqual(result.n_iter, 2)
        self.assertEqual(result.stop_reason, "max_iter")
        self.assertEqual(len(result.objective), 3)
        np.testing.assert_array_equal(result.Hs[0], transcribe.activations(A, W, max_iter=2, tol=0))
        self.assertTrue((result.Hs[0][2] == 0).all())

    def test_templates_keep_masked_solver_diagnostics(self):
        A = np.array([[1., 3., 1.], [3., 1., 2.]])
        R = np.array([[1, 0, 1], [0, 1, 0]], dtype=bool)
        result = templates.learn_templates([(A, R)], max_iter=2, tol=0)
        self.assertEqual((result.n_iter, result.stop_reason), (2, "max_iter"))
        self.assertEqual(len(result.objective), 3)

    def test_cache_keeps_original_diagnostics_without_recomputing(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = cv.Cache(Path(tmp) / "models")
            details = {"n_iter": 2, "stop_reason": "max_iter"}
            cache.array("W-excl-0", lambda: np.eye(2), lambda: details)
            path = cache.root / "W-excl-0.npz"
            before = path.read_bytes()
            cache.array("W-excl-0", lambda: self.fail("unexpected recomputation"))
            self.assertEqual(path.read_bytes(), before)
            row = full_validation.collect_diagnostics(Path(tmp))
            found = next(r for r in row if r["artifact"].endswith("W-excl-0.npz"))
            self.assertEqual(found["diagnostics"]["n_iter"], 2)
            self.assertEqual(found["diagnostics"]["stop_reason"], "max_iter")

    def test_old_cache_never_invents_stopping_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "old"
            folder.mkdir()
            np.savez(folder / "W-excl-0.npz", x=np.eye(2))
            self.assertIsNone(full_validation.collect_diagnostics(Path(tmp))[0]["diagnostics"])


class MappedDataTests(unittest.TestCase):
    def test_readonly_mapped_blocks_give_identical_updates_and_remain_readable(self):
        arrays = [np.array([[1., 3., 2.], [3., 1., 4.]]), np.array([[2., 1.], [1., 3.]])]
        W = np.array([[1., .3], [.2, 1.]])
        Hs = [np.ones((2, a.shape[1])) for a in arrays]
        with tempfile.TemporaryDirectory() as tmp:
            mapped = []
            for i, a in enumerate(arrays):
                path = Path(tmp) / f"{i}.npy"
                np.save(path, a)
                mapped.append(np.load(path, mmap_mode="r"))
            try:
                for objective in ("kl", "frobenius"):
                    a = nmf.fit(arrays, W, Hs, objective=objective, max_iter=10, tol=0)
                    b = nmf.fit(mapped, W, Hs, objective=objective, max_iter=10, tol=0)
                    np.testing.assert_array_equal(a.W, b.W)
                    self.assertEqual(a.objective, b.objective)
                    for x, y in zip(a.Hs, b.Hs):
                        np.testing.assert_array_equal(x, y)
                    for x, y in zip(arrays, mapped):
                        np.testing.assert_array_equal(x, y)
                    rolls = [np.ones((2, x.shape[1]), dtype=bool) for x in arrays]
                    plain = templates.learn_templates(list(zip(arrays, rolls)), objective=objective,
                                                      max_iter=2, tol=0)
                    backed = templates.learn_templates(list(zip(mapped, rolls)), objective=objective,
                                                       max_iter=2, tol=0)
                    np.testing.assert_array_equal(plain.W, backed.W)
                    np.testing.assert_array_equal(plain.objective, backed.objective)
            finally:
                for a in mapped:
                    a._mmap.close()

    def test_private_writable_map_is_never_discarded(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "private.npy"
            np.save(path, np.ones((2, 2)))
            a = np.load(path, mmap_mode="c")
            try:
                a[0, 0] = 7
                nmf._release_mapped_pages(a)
                self.assertEqual(a[0, 0], 7)
                self.assertEqual(np.load(path)[0, 0], 1)
            finally:
                a._mmap.close()

    def test_missing_private_mmap_attribute_warns_and_keeps_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "readonly.npy"
            np.save(path, np.arange(4.0).reshape(2, 2))
            a = np.load(path, mmap_mode="r")
            original = a._mmap
            try:
                a._mmap = None  # simulate a numpy version without the private attribute
                with self.assertWarns(RuntimeWarning):
                    nmf._release_mapped_pages(a[:, :1])
                np.testing.assert_array_equal(a, np.arange(4.0).reshape(2, 2))
            finally:
                a._mmap = original
                original.close()

    def test_mapping_preserves_data_selection_and_C4_content_key(self):
        A = np.arange(6, dtype=np.float64).reshape(2, 3) + 1
        rec = cv.Recording("00_BN1-100-C_comp", 0, "comp", A, np.array([10., 20.]),
                           np.arange(3.) / 10, .1, np.zeros((49, 3), bool),
                           np.empty((0, 2)), np.empty(0))
        track = data.Track(rec.rec_id, rec.player, rec.mode, Path("audio"), Path("notes"))
        params = cv.preprocessing_params(normalize="mean")
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(data, "list_tracks", return_value=[track]), \
                    mock.patch.object(cv, "load_track", return_value=(rec, "content-key")):
                records, pitches, key = full_validation.load_mapped_recordings(Path(tmp), Path(tmp))
            self.assertIsInstance(records[0].A, np.memmap)
            self.assertFalse(records[0].A.flags.writeable)
            np.testing.assert_array_equal(records[0].A, A)
            self.assertEqual(key, cv._fingerprint(params, [(rec.rec_id, 0, "comp", "content-key")]))
            records[0].A._mmap.close()  # close before Windows removes the temporary directory

    def test_stability_ignores_missing_columns_and_is_scale_invariant(self):
        W = np.array([[1., 0., 0.], [0., 1., 0.]])
        models = {"kl": {(f, s): W * (1 + f + s) for f in (0, 1) for s in (0, 1)}}
        summary = full_validation.summarize_stability(models, [0, 1], [0, 1])["kl"]
        self.assertEqual(summary["summary"]["across_seeds_median"], [1., 1., None])
        self.assertEqual(summary["summary"]["across_folds_first_seed"], [1., 1., None])


class CheckpointTests(unittest.TestCase):
    def recordings(self):
        rng = np.random.default_rng(42)
        return [cv.Recording(str(i), i, "comp", rng.uniform(.1, 2., (4, 7)),
                np.arange(4.), np.arange(7.) / 10, .1,
                np.array([[1, 1, 0, 0, 1, 0, 1], [0, 1, 1, 1, 0, 1, 0]], bool),
                np.empty((0, 2)), np.empty(0)) for i in range(2)]

    def test_interruption_restores_both_factors_and_identical_history(self):
        for objective in ("kl", "frobenius"):
            recordings = self.recordings()
            config = cv.CVConfig(max_iter=12, tol=0)
            expected = templates.learn_templates([(r.A, r.R) for r in recordings],
                objective=objective, max_iter=12, tol=0)
            original = nmf.fit
            calls = []

            def interrupted(*args, **kwargs):
                calls.append(1)
                if len(calls) == 2:
                    raise InterruptedError("simulated interruption after checkpoint")
                return original(*args, **kwargs)

            with tempfile.TemporaryDirectory() as tmp:
                method = full_validation.ResumableNMF(objective, config, tmp, "data-content-key")
                with mock.patch.object(nmf, "fit", side_effect=interrupted):
                    with self.assertRaises(InterruptedError):
                        method.fit(recordings)
                self.assertEqual(len(list((Path(tmp) / "checkpoints").glob("*.npz"))), 1)
                restored = full_validation.ResumableNMF(objective, config, tmp, "data-content-key")
                W = restored.fit(recordings)
                np.testing.assert_array_equal(W, expected.W)
                np.testing.assert_array_equal(restored.last_diagnostics["objective_history"], expected.objective)
                self.assertEqual(restored.last_diagnostics["n_iter"], 12)
                self.assertEqual(restored.last_diagnostics["stop_reason"], "max_iter")

    def test_completed_tolerance_checkpoint_never_adds_iterations(self):
        recordings = self.recordings()
        config = cv.CVConfig(max_iter=12, tol=1.)
        with tempfile.TemporaryDirectory() as tmp:
            method = full_validation.ResumableNMF("kl", config, tmp, "data-content-key")
            expected = method.fit(recordings)
            self.assertEqual(method.last_diagnostics["stop_reason"], "tol")
            with mock.patch.object(nmf, "fit", side_effect=AssertionError("unexpected extra iterations")):
                actual = method.fit(recordings)
            np.testing.assert_array_equal(actual, expected)

    def test_B6_missing_C5_model_never_launches_an_unrequested_learning(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(nmf, "fit", side_effect=AssertionError("unexpected learning")):
                with self.assertRaisesRegex(FileNotFoundError, "missing C5 templates"):
                    full_validation.cached_templates(self.recordings(), cv.CVConfig(), Path(tmp),
                        "data-content-key", "kl", 0, require_cache=True)

    def test_B6_rejects_nonfinite_cached_templates(self):
        config = cv.CVConfig()
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / cv._fingerprint("data-content-key", cv.NMFMethod("kl", config).learning_settings())
            cv._save_arrays(folder / "W-excl-0.npz", x=np.full((4, 3), np.nan))
            with self.assertRaisesRegex(ValueError, "invalid cached templates"):
                full_validation.cached_templates(self.recordings(), config, Path(tmp),
                    "data-content-key", "kl", 0, require_cache=True)


if __name__ == "__main__":
    unittest.main()
