import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # repository root: experiments/

from experiments import cv  # noqa: E402
from gitara import nmf  # noqa: E402

PITCHES = np.array([40.0, 41.0, 42.0, 43.0])
STEP = 0.1
N_FRAMES = 60
N_BINS = 24
HARMONICS = {0: (2, 4, 6), 1: (3, 6, 9), 2: (5, 10, 15), 3: (7, 14, 21)}


def true_templates(player: int) -> np.ndarray:
    rng = np.random.default_rng(100 + player)
    W = np.zeros((N_BINS, len(PITCHES)))
    for k, bins in HARMONICS.items():
        for h, b in enumerate(bins):
            W[b, k] = rng.uniform(0.8, 1.2) / (h + 1)
    return W


def synthetic_recording(player: int, mode: str, index: int, seed: int) -> cv.Recording:
    rng = np.random.default_rng(seed)
    times = np.arange(N_FRAMES) * STEP
    R = np.zeros((len(PITCHES), N_FRAMES), dtype=bool)
    H = np.zeros_like(R, dtype=float)
    intervals, notes = [], []
    for _ in range(8):
        k = int(rng.integers(len(PITCHES)))
        start = int(rng.integers(0, N_FRAMES - 14))
        length = int(rng.integers(4, 10))
        if R[k, max(0, start - 1): start + length + 1].any():
            continue
        R[k, start: start + length] = True
        H[k, start: start + length] = rng.uniform(0.8, 1.5)
        intervals.append((times[start], times[start + length]))
        notes.append(PITCHES[k])
    order = np.argsort([iv[0] for iv in intervals])
    A = true_templates(player) @ H + 0.01
    return cv.Recording(
        f"{player:02d}_{mode}_{index}", player, mode, A, np.arange(N_BINS) * 10.0, times, STEP, R,
        np.array(intervals).reshape(-1, 2)[order], np.array(notes)[order],
    )


def dataset(seed_offset: int = 0, players=(0, 1, 2)) -> list[cv.Recording]:
    return [
        synthetic_recording(p, mode, i, seed=1000 * seed_offset + 10 * p + 2 * i + (mode == "solo"))
        for p in players for mode in ("comp", "solo") for i in range(2)
    ]


def small_config(**overrides) -> cv.CVConfig:
    axes = {
        "theta": {"values": [0.2, 0.4, 0.6], "step": 0.1, "multiplicative": False, "lower": 0.0,
                  "lower_open": True, "upper": 1.0, "include_none": False},
        "delta": {"values": [], "step": 2.0, "multiplicative": True, "lower": 0.0,
                  "lower_open": True, "upper": None, "include_none": True},
        "dmin": {"values": [0.0, 0.2], "step": 0.1, "multiplicative": False, "lower": 0.0,
                 "lower_open": False, "upper": None, "include_none": False},
    }
    params = dict(methods=("kl", "frobenius"), max_iter=300, tol=1e-6, axes=axes, max_grid_rounds=2)
    params.update(overrides)
    return cv.CVConfig(**params)


class TemporaryDirectoryTestCase(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.tmp = Path(temporary.name)


class ExtensionTests(unittest.TestCase):
    theta = {"step": 0.1, "multiplicative": False, "lower": 0.0, "lower_open": True, "upper": 1.0}
    dmin = {"step": 0.03, "multiplicative": False, "lower": 0.0, "lower_open": False, "upper": None}
    delta = {"step": 2.0, "multiplicative": True, "lower": 0.0, "lower_open": True, "upper": None}

    def test_bounds_are_respected(self) -> None:
        self.assertIsNone(cv._extension(self.theta, 1.0, 1))
        self.assertEqual(cv._extension(self.theta, 0.95, 1), 1.0)
        self.assertIsNone(cv._extension(self.theta, 0.1, -1))  # 0 is excluded
        self.assertEqual(cv._extension(self.theta, 0.5, 1), 0.6)
        self.assertIsNone(cv._extension(self.dmin, 0.0, -1))
        self.assertEqual(cv._extension(self.dmin, 0.03, -1), 0.0)
        self.assertEqual(cv._extension(self.dmin, 0.1, 1), 0.13)

    def test_multiplicative_axis(self) -> None:
        self.assertEqual(cv._extension(self.delta, 0.4, 1), 0.8)
        self.assertEqual(cv._extension(self.delta, 0.1, -1), 0.05)

    def test_default_theta_axis_extends_toward_zero_and_stops_at_one(self) -> None:
        theta = cv.default_axes()["theta"]
        cv.CVConfig().validate()
        self.assertEqual(cv._extension(theta, min(theta["values"]), -1), 0.0125)  # never reaches 0
        self.assertEqual(cv._extension(theta, 0.4, 1), 0.8)
        self.assertEqual(cv._extension(theta, 0.8, 1), 1.0)  # clipped to the hard upper bound
        self.assertIsNone(cv._extension(theta, 1.0, 1))


def manual_recording(levels: dict[int, float]) -> tuple[cv.Recording, np.ndarray]:
    """One clean note on pitch 0 (level 1) and constant spurious activity on other pitches."""
    n = 40
    times = np.arange(n) * STEP
    H = np.zeros((len(PITCHES), n))
    H[0, 10:20] = 1.0
    for k, level in levels.items():
        H[k, :] = level
    recording = cv.Recording(
        "manual", 0, "comp", np.ones((2, n)), np.zeros(2), times, STEP,
        np.zeros((len(PITCHES), n), dtype=bool), np.array([[times[10], times[20]]]),
        np.array([PITCHES[0]]),
    )
    return recording, H


class SelectionTests(unittest.TestCase):
    def test_grid_is_extended_once_and_edge_is_resolved(self) -> None:
        inner = [manual_recording({1: 0.15, 2: 0.25})]
        config = small_config(axes={**small_config().axes, "theta": {
            **small_config().axes["theta"], "values": [0.1, 0.2, 0.3]}})
        result = cv.select_hyperparameters(inner, PITCHES, config)
        self.assertEqual(result["selected"]["theta"], 0.3)
        self.assertEqual(result["grid_rounds"], 1)
        self.assertIn(0.4, result["final_grid"]["theta"])
        self.assertEqual(result["unresolved_edges"], [])
        self.assertEqual(result["inner_mean_f1"], 1.0)

    def test_edge_at_a_bound_is_reported_not_hidden(self) -> None:
        inner = [manual_recording({1: 0.95})]
        config = small_config(axes={**small_config().axes, "theta": {
            **small_config().axes["theta"], "values": [0.8, 0.9, 1.0]}})
        result = cv.select_hyperparameters(inner, PITCHES, config)
        self.assertEqual(result["selected"]["theta"], 1.0)
        self.assertEqual(result["grid_rounds"], 0)
        self.assertEqual(result["unresolved_edges"], [])
        self.assertIn("theta:upper", result["at_bound"])

    def test_round_limit_is_reported(self) -> None:
        inner = [manual_recording({1: 0.15, 2: 0.25})]
        config = small_config(max_grid_rounds=0, axes={**small_config().axes, "theta": {
            **small_config().axes["theta"], "values": [0.1, 0.2, 0.3]}})
        result = cv.select_hyperparameters(inner, PITCHES, config)
        self.assertEqual(result["grid_rounds"], 0)
        self.assertEqual(result["unresolved_edges"], ["theta:upper"])

    def test_ties_prefer_interior_points_then_grid_order(self) -> None:
        inner = [manual_recording({})]  # every theta gives F1 = 1
        result = cv.select_hyperparameters(inner, PITCHES, small_config())
        self.assertEqual(result["selected"], {"theta": 0.4, "delta": None, "dmin": 0.0})
        self.assertEqual(result["grid_rounds"], 0)

    def test_no_inner_recordings_raise(self) -> None:
        with self.assertRaises(ValueError):
            cv.select_hyperparameters([], PITCHES, small_config())


class ConfigTests(unittest.TestCase):
    def test_round_trip_and_validation(self) -> None:
        config = small_config()
        self.assertEqual(cv.CVConfig.from_dict(config.to_dict()), config)
        for bad in (
            dict(template_method="x"), dict(methods=()), dict(methods=("kl", "kl")),
            dict(methods=("svd",)), dict(max_iter=0),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                small_config(**bad).validate()
        with self.assertRaises(ValueError):
            cv.CVConfig.from_dict({"nonsense": 1})

    def test_plan_counts_match_the_plan(self) -> None:
        self.assertEqual(cv.plan_counts(6, 60), {"template_learnings": 21, "activation_solves": 2160})
        self.assertEqual(cv.plan_counts(3, 4), {"template_learnings": 6, "activation_solves": 36})


class CacheTests(TemporaryDirectoryTestCase):
    def test_second_read_does_not_recompute(self) -> None:
        cache = cv.Cache(self.tmp)
        calls = []
        compute = lambda: calls.append(1) or np.arange(3.0)  # noqa: E731
        np.testing.assert_array_equal(cache.array("x", compute), np.arange(3.0))
        np.testing.assert_array_equal(cache.array("x", compute), np.arange(3.0))
        self.assertEqual(len(calls), 1)

    def test_failed_write_leaves_no_file_and_no_temporary(self) -> None:
        target = self.tmp / "out.bin"

        def broken(file) -> None:
            file.write(b"partial")
            raise RuntimeError("disk full")

        with self.assertRaises(RuntimeError):
            cv._atomic_write(target, broken)
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_failed_computation_leaves_nothing(self) -> None:
        cache = cv.Cache(self.tmp)
        with self.assertRaises(RuntimeError):
            cache.array("x", lambda: (_ for _ in ()).throw(RuntimeError("boom")))
        self.assertFalse(list(self.tmp.glob("*")))


class ProtocolTests(TemporaryDirectoryTestCase):
    def run_cv(self, recordings, name="a", **kwargs) -> dict:
        config = kwargs.pop("config", small_config())
        return cv.run_cv(recordings, PITCHES, config, cache_root=self.tmp / name, data_key="t", **kwargs)

    def test_end_to_end_structure_and_quality(self) -> None:
        results = self.run_cv(dataset())
        json.dumps(results)  # serializable, no NaN objects
        self.assertEqual(results["players"], [0, 1, 2])
        for method in ("kl", "frobenius"):
            folds = results["methods"][method]["folds"]
            self.assertEqual(sorted(folds), ["0", "1", "2"])
            for g, fold in folds.items():
                self.assertEqual(fold["test_player"], int(g))
                self.assertEqual({r["player"] for r in fold["recordings"]}, {int(g)})
                self.assertEqual(fold["pooled"]["n_tracks"], 4)
                self.assertEqual(set(fold["pooled_by_mode"]), {"comp", "solo"})
                self.assertGreaterEqual(fold["pooled"]["f1"], 0.7, (method, g))
            self.assertIsNotNone(results["methods"][method]["pooled_f1_std"])

    def test_pooled_scores_are_micro_averages(self) -> None:
        rows = [{"tp": 3, "n_ref": 4, "n_est": 3}, {"tp": 0, "n_ref": 10, "n_est": 12}]
        pooled = cv._pooled(rows)
        self.assertAlmostEqual(pooled["precision"], 3 / 15)
        self.assertAlmostEqual(pooled["recall"], 3 / 14)
        self.assertAlmostEqual(pooled["f1"], 6 / 29)  # 2 TP / (n_ref + n_est)
        self.assertEqual(pooled["n_tracks"], 2)

    def test_symmetric_pairs_are_learned_once(self) -> None:
        with mock.patch.object(nmf, "fit", wraps=nmf.fit) as fit:
            self.run_cv(dataset(), config=small_config(methods=("kl",)))
        counts = cv.plan_counts(3, 4)
        self.assertEqual(fit.call_count, counts["template_learnings"] + counts["activation_solves"])

    def test_restart_skips_finished_work(self) -> None:
        first = self.run_cv(dataset(), config=small_config(methods=("kl",)))
        with mock.patch.object(nmf, "fit", wraps=nmf.fit) as fit:
            again = self.run_cv(dataset(), config=small_config(methods=("kl",)))
        self.assertEqual(fit.call_count, 0)
        self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(again, sort_keys=True))

    def test_lost_fold_results_are_rebuilt_from_cached_arrays(self) -> None:
        first = self.run_cv(dataset(), config=small_config(methods=("kl",)))
        for path in (self.tmp / "a").glob("*/result-kl-fold*.json"):
            path.unlink()
        with mock.patch.object(nmf, "fit", wraps=nmf.fit) as fit:
            again = self.run_cv(dataset(), config=small_config(methods=("kl",)))
        self.assertEqual(fit.call_count, 0)
        self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(again, sort_keys=True))

    def test_same_seed_same_results_in_a_fresh_cache(self) -> None:
        one = self.run_cv(dataset(), name="one", config=small_config(methods=("kl",), seed=3))
        two = self.run_cv(dataset(), name="two", config=small_config(methods=("kl",), seed=3))
        self.assertEqual(json.dumps(one, sort_keys=True), json.dumps(two, sort_keys=True))

    def test_test_player_does_not_influence_its_own_fold(self) -> None:
        original = dataset()
        # Replace player 1 completely: other audio, other notes and other templates.
        replaced = [r for r in original if r.player != 1] + [
            synthetic_recording(1, mode, i, seed=999 + 7 * i + (mode == "solo"))
            for mode in ("comp", "solo") for i in range(2)
        ]
        config = small_config(methods=("kl",))
        a = self.run_cv(original, name="orig", config=config, folds=[1])
        b = self.run_cv(replaced, name="repl", config=config, folds=[1])
        fold_a, fold_b = a["methods"]["kl"]["folds"]["1"], b["methods"]["kl"]["folds"]["1"]
        for key in ("selected", "inner_mean_f1", "final_grid", "inner_scores", "grid_rounds"):
            self.assertEqual(fold_a[key], fold_b[key], key)
        w_files = sorted((self.tmp / "orig").glob("*/W-excl-1.npz"))
        self.assertEqual(len(w_files), 1)
        with np.load(w_files[0]) as wa, np.load(next((self.tmp / "repl").glob("*/W-excl-1.npz"))) as wb:
            np.testing.assert_array_equal(wa["x"], wb["x"])
        self.assertNotEqual(fold_a["recordings"], fold_b["recordings"])  # only the test scores differ

    def test_changed_settings_do_not_reuse_stale_cache(self) -> None:
        self.run_cv(dataset(), config=small_config(methods=("kl",), seed=0))
        with mock.patch.object(nmf, "fit", wraps=nmf.fit) as fit:
            self.run_cv(dataset(), config=small_config(methods=("kl",), seed=1))
        self.assertGreater(fit.call_count, 0)

    def test_invalid_inputs_raise_value_error(self) -> None:
        data = dataset()
        with self.assertRaises(ValueError):
            self.run_cv(data, folds=[7])
        with self.assertRaises(ValueError):
            self.run_cv([r for r in data if r.player != 2])  # only two players
        with self.assertRaises(ValueError):
            self.run_cv(data + data[:1])  # duplicate id

    def test_kl_without_background_reports_uncovered_frames(self) -> None:
        with self.assertRaisesRegex(ValueError, "no active pitch"):
            self.run_cv(dataset(), config=small_config(methods=("kl",), background=False))


class PeaksTests(TemporaryDirectoryTestCase):
    def test_missing_gitara_peaks_is_a_clear_error(self) -> None:
        import gitara

        # Once imported, the submodule is also an attribute of the package; hide both.
        saved = gitara.__dict__.pop("peaks", None)
        try:
            with mock.patch.dict(sys.modules, {"gitara.peaks": None}):
                with self.assertRaisesRegex(RuntimeError, "gitara.peaks"):
                    cv.run_cv(dataset(), PITCHES, small_config(methods=("peaks",)),
                              cache_root=self.tmp, data_key="t")
        finally:
            if saved is not None:
                gitara.peaks = saved

    def test_default_salience_is_gitara_peaks_and_keys_the_cache(self) -> None:
        from gitara import peaks

        default, injected = cv.PeaksMethod(), cv.PeaksMethod(lambda A, f, p: A)
        self.assertIs(default.salience, peaks.pitch_salience)
        self.assertEqual(default.learning_settings()["salience"], cv.PeaksMethod.SALIENCE_VERSION)
        self.assertNotEqual(cv._fingerprint("t", default.learning_settings()),
                            cv._fingerprint("t", injected.learning_settings()))

    def test_injected_salience_runs_the_same_protocol(self) -> None:
        def salience(A, freqs, pitches):
            return np.vstack([A[HARMONICS[k][0]] for k in range(len(pitches))]) - 0.01

        results = cv.run_cv(dataset(), PITCHES, small_config(methods=("peaks",)),
                            cache_root=self.tmp, data_key="t", peaks_salience=salience)
        folds = results["methods"]["peaks"]["folds"]
        self.assertEqual(sorted(folds), ["0", "1", "2"])
        self.assertGreater(folds["0"]["pooled"]["f1"], 0.5)


class ProvenanceTests(TemporaryDirectoryTestCase):
    def make_repo(self) -> Path:
        repo = self.tmp / "repo"
        repo.mkdir()
        (repo / ".gitignore").write_text("/results/runs/\n")
        env = ["-c", "user.name=Test", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        subprocess.run(["git", *env, "add", "."], cwd=repo, check=True)
        subprocess.run(["git", *env, "commit", "-q", "--no-verify", "-m", "start"], cwd=repo, check=True)
        return repo

    def test_successful_run_writes_record_and_results(self) -> None:
        repo = self.make_repo()
        config = small_config(methods=("frobenius",), seed=5)
        cv.run_with_provenance(dataset(), PITCHES, config, cache_root=repo / "results" / "runs" / "_cache",
                               data_key="t", root=repo, folds=[0])
        runs = [p for p in (repo / "results" / "runs").iterdir() if p.name != "_cache"]
        self.assertEqual(len(runs), 1)
        record = json.loads((runs[0] / "run.json").read_text())
        self.assertEqual(record["status"], "ok")
        self.assertEqual(record["seeds"], [5])
        self.assertEqual(record["config"]["folds"], [0])
        self.assertIn("frobenius", record["results"]["summary"])
        saved = json.loads((runs[0] / "cv_results.json").read_text())
        self.assertEqual(saved["folds_run"], [0])

    def test_failed_run_is_recorded_as_failed(self) -> None:
        repo = self.make_repo()
        with self.assertRaises(ValueError):
            cv.run_with_provenance(dataset(), PITCHES, small_config(), cache_root=self.tmp / "c",
                                   data_key="t", root=repo, folds=[9])
        run = next(p for p in (repo / "results" / "runs").iterdir())
        record = json.loads((run / "run.json").read_text())
        self.assertEqual(record["status"], "failed")
        self.assertTrue(record["errors"])


class LoaderTests(TemporaryDirectoryTestCase):
    def make_track(self, track_id: str, player: int, mode: str):
        from gitara import data

        audio_path = self.tmp / f"{track_id}.wav"
        annotation_path = self.tmp / f"{track_id}.jams"
        audio_path.write_bytes(b"audio")
        annotation_path.write_bytes(b"annotation")
        return data.Track(track_id, player, mode, audio_path, annotation_path)

    def test_loader_builds_cached_recordings_from_a_fake_dataset(self) -> None:
        from gitara import data

        tracks = [
            self.make_track(f"{p:02d}_BN1-100-C_{mode}", p, mode)
            for p in range(3) for mode in ("comp", "solo")
        ]
        audio = np.sin(2 * np.pi * 440 * np.arange(22050) / 22050) * 0.1
        notes = (np.array([[0.2, 0.6]]), np.array([60.0]), np.array([2]))
        with mock.patch.object(data, "list_tracks", return_value=tracks), \
                mock.patch.object(data, "load_audio", return_value=audio) as load_audio, \
                mock.patch.object(data, "load_notes", return_value=notes):
            recordings, pitches, key = cv.load_recordings(self.tmp / "raw", self.tmp / "cache")
            self.assertEqual(len(recordings), 6)
            self.assertEqual(load_audio.call_count, 6)
            first = recordings[0]
            self.assertEqual(first.R.shape, (len(pitches), first.A.shape[1]))
            self.assertEqual(int(np.flatnonzero(first.R.any(axis=1))[0]), 60 - 40)
            self.assertAlmostEqual(first.frame_step, 512 / 22050)
            again, _, key_again = cv.load_recordings(self.tmp / "raw", self.tmp / "cache")
            self.assertEqual(load_audio.call_count, 6)  # served from the cache
            self.assertEqual(key, key_again)
            np.testing.assert_array_equal(again[0].A, first.A)

    def test_loader_leaves_out_the_shifted_annotations(self) -> None:
        from gitara import data

        tracks = [
            self.make_track(track_id, 4, "comp")
            for track_id in (*cv.SHIFTED_TRACKS, "04_BN1-100-C_comp")
        ]
        audio = np.sin(2 * np.pi * 440 * np.arange(22050) / 22050) * 0.1
        notes = (np.array([[0.2, 0.6]]), np.array([60.0]), np.array([2]))
        with mock.patch.object(data, "list_tracks", return_value=tracks), \
                mock.patch.object(data, "load_audio", return_value=audio), \
                mock.patch.object(data, "load_notes", return_value=notes):
            recordings, _, _ = cv.load_recordings(self.tmp / "raw", self.tmp / "cache")
        self.assertEqual([r.rec_id for r in recordings], ["04_BN1-100-C_comp"])

    def test_full_fold_does_not_reuse_a_cached_subset(self) -> None:
        from gitara import data

        tracks = [self.make_track(f"{p:02d}_BN{i}-100-C_comp", p, "comp")
                  for p in range(3) for i in (1, 2)]
        audio = np.sin(2 * np.pi * 440 * np.arange(22050) / 22050) * 0.1
        notes = (np.array([[0.2, 0.6]]), np.array([69.0]), np.array([2]))
        config = small_config(methods=("frobenius",), max_iter=2, max_grid_rounds=0)
        root, cache = self.tmp / "raw", self.tmp / "cache"

        with mock.patch.object(data, "list_tracks", return_value=tracks), \
                mock.patch.object(data, "load_audio", return_value=audio) as load_audio, \
                mock.patch.object(data, "load_notes", return_value=notes):
            subset, pitches, subset_key = cv.load_recordings(root, cache, limit_per_group=1)
            first = cv.run_cv(subset, pitches, config, cache_root=cache, data_key=subset_key, folds=[0])

            full, pitches, full_key = cv.load_recordings(root, cache)
            second = cv.run_cv(full, pitches, config, cache_root=cache, data_key=full_key, folds=[0])

        self.assertEqual(first["methods"]["frobenius"]["folds"]["0"]["pooled"]["n_tracks"], 1)
        rows = second["methods"]["frobenius"]["folds"]["0"]["recordings"]
        self.assertEqual([r["id"] for r in rows], [tracks[0].track_id, tracks[1].track_id])
        self.assertNotEqual(full_key, subset_key)
        self.assertEqual(load_audio.call_count, len(tracks))

    def test_cache_is_invalidated_when_the_audio_or_annotations_change(self) -> None:
        from gitara import data

        track = self.make_track("00_BN1-100-C_comp", 0, "comp")
        audio = np.sin(2 * np.pi * 440 * np.arange(22050) / 22050) * 0.1
        original_notes = (np.array([[0.2, 0.6]]), np.array([69.0]), np.array([2]))
        edited_notes = (np.array([[0.3, 0.6]]), np.array([69.0]), np.array([2]))
        root, cache = self.tmp / "raw", self.tmp / "cache"

        with mock.patch.object(data, "list_tracks", return_value=[track]), \
                mock.patch.object(data, "load_audio", side_effect=(audio, 2 * audio, 2 * audio)), \
                mock.patch.object(data, "load_notes",
                                  side_effect=(original_notes, original_notes, edited_notes)):
            original, _, original_key = cv.load_recordings(root, cache)
            track.audio_path.write_bytes(b"new audio")
            louder, _, louder_key = cv.load_recordings(root, cache)
            track.annotation_path.write_bytes(b"new annotations")
            edited, _, edited_key = cv.load_recordings(root, cache)

        self.assertEqual(len({original_key, louder_key, edited_key}), 3)
        np.testing.assert_allclose(louder[0].A, 2 * original[0].A)
        np.testing.assert_array_equal(edited[0].intervals, edited_notes[0])

    def test_plan_counts_follow_the_actual_number_of_recordings(self) -> None:
        # 360 recordings minus the two shifted ones: 6 solves per recording.
        self.assertEqual(cv.plan_counts_total(6, 358), {"template_learnings": 21, "activation_solves": 2148})
        self.assertEqual(cv.plan_counts_total(6, 360), cv.plan_counts(6, 60))


class TranscriptionSettingsTests(TemporaryDirectoryTestCase):
    """Z2, precondition 3: separate limits for learning and transcription, both in the keys."""

    def test_config_round_trip_and_validation(self) -> None:
        config = small_config(transcribe_max_iter=500, transcribe_tol=1e-5)
        self.assertEqual(cv.CVConfig.from_dict(config.to_dict()), config)
        for bad in ({"transcribe_max_iter": 0}, {"transcribe_tol": -1.0}, {"tol": float("nan")}):
            with self.assertRaises(ValueError, msg=bad):
                small_config(**bad).validate()

    def test_learning_and_transcription_use_their_own_settings(self) -> None:
        config = small_config(methods=("kl",), max_iter=7, tol=1e-3, transcribe_max_iter=11,
                              transcribe_tol=1e-9)
        method = cv.make_method("kl", config)
        recordings = dataset()
        with mock.patch.object(nmf, "fit", wraps=nmf.fit) as fit:
            W = method.fit(recordings[:4])
            method.activations(W, recordings[4])
        learn, solve = fit.call_args_list
        self.assertEqual((learn.kwargs["max_iter"], learn.kwargs["tol"]), (7, 1e-3))
        self.assertTrue(learn.kwargs["update_W"])
        self.assertEqual((solve.kwargs["max_iter"], solve.kwargs["tol"]), (11, 1e-9))
        self.assertFalse(solve.kwargs["update_W"])

    def test_changed_transcription_settings_reuse_W_but_not_H(self) -> None:
        recordings = dataset()
        cache = self.tmp / "cache"
        first = small_config(methods=("kl",))
        cv.run_cv(recordings, PITCHES, first, cache_root=cache, data_key="t")
        second = small_config(methods=("kl",), transcribe_tol=first.transcribe_tol / 10)
        with mock.patch.object(nmf, "fit", wraps=nmf.fit) as fit:
            cv.run_cv(recordings, PITCHES, second, cache_root=cache, data_key="t")
        learned = [c for c in fit.call_args_list if c.kwargs["update_W"]]
        solved = [c for c in fit.call_args_list if not c.kwargs["update_W"]]
        self.assertEqual(learned, [])  # templates come from the cache
        self.assertEqual(len(solved), cv.plan_counts(3, 4)["activation_solves"])
        self.assertTrue(all(c.kwargs["tol"] == second.transcribe_tol for c in solved))


class NormalizationTests(TemporaryDirectoryTestCase):
    """Z2, precondition 4: per-recording mean normalization, keyed in the data and the cache."""

    def test_normalize_mean_divides_by_the_recording_mean(self) -> None:
        from gitara import spectrogram

        A = np.array([[1.0, 3.0], [0.0, 4.0]])
        B, mean = spectrogram.normalize_mean(A)
        self.assertEqual(mean, 2.0)
        np.testing.assert_allclose(B, A / 2.0)
        self.assertAlmostEqual(B.mean(), 1.0)
        np.testing.assert_allclose(spectrogram.normalize_mean(5.0 * A)[0], B)  # level removed
        for bad in (np.zeros((2, 3)), np.array([[1.0, np.nan]]), np.array([[1.0, -1.0]]),
                    np.ones(3), np.zeros((0, 2))):
            with self.assertRaises(ValueError):
                spectrogram.normalize_mean(bad)

    def test_fixed_W_transcription_does_not_depend_on_the_level(self) -> None:
        # With W fixed, the multiplicative updates for cA give exactly c times the iterates
        # for A (up to rounding), and extract_notes divides by the recording maximum.
        from gitara import transcribe

        rec = dataset()[0]
        W = np.hstack([true_templates(0), np.ones((N_BINS, 1))])  # pitches + background
        for objective in ("kl", "frobenius"):
            H = transcribe.activations(rec.A, W, objective, 50, 0.0)
            H_scaled = transcribe.activations(7.0 * rec.A, W, objective, 50, 0.0)
            np.testing.assert_allclose(H_scaled, 7.0 * H, rtol=1e-9, atol=1e-12)
            rule = {"threshold": 0.3, "min_duration": 0.0, "retrigger": 0.2}
            notes = transcribe.extract_notes(H, rec.times, PITCHES, STEP, **rule)
            notes_scaled = transcribe.extract_notes(H_scaled, rec.times, PITCHES, STEP, **rule)
            self.assertGreater(len(notes[1]), 0)
            for a, b in zip(notes, notes_scaled):
                np.testing.assert_array_equal(a, b)

    def test_default_parameters_keep_the_existing_cache_key(self) -> None:
        params = cv.preprocessing_params()
        self.assertNotIn("normalize", params)
        self.assertEqual(cv.preprocessing_params(normalize="mean"), {**params, "normalize": "mean"})
        with self.assertRaises(ValueError):
            cv.preprocessing_params(normalize="peak")

    def test_loader_normalizes_and_keys_spectrograms_and_data(self) -> None:
        from gitara import data

        tracks = [LoaderTests.make_track(self, f"{p:02d}_BN1-100-C_comp", p, "comp") for p in range(3)]
        audio = np.sin(2 * np.pi * 440 * np.arange(22050) / 22050) * 0.1
        notes = (np.array([[0.2, 0.6]]), np.array([69.0]), np.array([2]))
        root, cache = self.tmp / "raw", self.tmp / "cache"
        with mock.patch.object(data, "list_tracks", return_value=tracks), \
                mock.patch.object(data, "load_audio", return_value=audio) as load_audio, \
                mock.patch.object(data, "load_notes", return_value=notes):
            raw, _, raw_key = cv.load_recordings(root, cache)
            normalized, _, normalized_key = cv.load_recordings(root, cache, normalize="mean")
            _, _, again_key = cv.load_recordings(root, cache, normalize="mean")
        self.assertNotEqual(raw_key, normalized_key)  # the data key carries the normalization
        self.assertEqual(normalized_key, again_key)
        self.assertEqual(load_audio.call_count, 2 * len(tracks))  # own spectrogram cache, then reused
        self.assertEqual(len(list(cache.glob("spec-*"))), 2)
        for r, n in zip(raw, normalized):
            np.testing.assert_allclose(n.A, r.A / r.A.mean())

    def test_silent_recording_is_reported_not_replaced(self) -> None:
        from gitara import data

        track = LoaderTests.make_track(self, "00_BN1-100-C_comp", 0, "comp")
        notes = (np.array([[0.2, 0.6]]), np.array([69.0]), np.array([2]))
        with mock.patch.object(data, "list_tracks", return_value=[track]), \
                mock.patch.object(data, "load_audio", return_value=np.zeros(22050)), \
                mock.patch.object(data, "load_notes", return_value=notes):
            with self.assertRaisesRegex(ValueError, "00_BN1-100-C_comp"):
                cv.load_recordings(self.tmp / "raw", self.tmp / "cache", normalize="mean")


if __name__ == "__main__":
    unittest.main()
