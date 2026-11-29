import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from experiments.data_checks import (
    cents_from_semitone, dbfs, detector_bias, excerpt, level_stats, local_offsets, merge_onsets,
    onset_flux, polyphony, publish, repertoire, summarize, synthetic_notes, track_lag,
)
from gitara.data import SHIFTED_TRACKS, Track, parse_track_id


def _track(track_id: str) -> Track:
    player, mode = parse_track_id(track_id)
    return Track(track_id, player, mode, Path("a.wav"), Path("a.jams"))


class LevelTests(unittest.TestCase):
    def test_full_scale_sine_has_rms_of_minus_3_dbfs(self) -> None:
        t = np.arange(44_100) / 44_100
        samples = np.round(32_767 * np.sin(2 * np.pi * 441 * t)).astype(np.int16)
        stats = level_stats(samples)
        self.assertAlmostEqual(stats["rms_dbfs"], 20 * np.log10(1 / np.sqrt(2)), places=3)
        self.assertAlmostEqual(stats["peak_dbfs"], dbfs(32_767 / 32_768), places=6)

    def test_half_scale_peak_and_clipped_samples(self) -> None:
        samples = np.array([0, 16_384, -16_384, 0], dtype=np.int16)
        self.assertAlmostEqual(level_stats(samples)["peak_dbfs"], -6.0206, places=4)
        self.assertEqual(level_stats(samples)["clipped"], 0)
        clipped = np.array([32_767, -32_768, 32_767, 5], dtype=np.int16)
        self.assertEqual(level_stats(clipped)["clipped"], 3)

    def test_silence_and_invalid_input(self) -> None:
        self.assertEqual(dbfs(0.0), float("-inf"))
        with self.assertRaises(ValueError):
            level_stats(np.zeros(4, dtype=np.float64))


class OnsetTests(unittest.TestCase):
    def setUp(self) -> None:
        rng = np.random.default_rng(1)
        self.onsets = merge_onsets(np.sort(rng.uniform(0.5, 19.0, 60)))
        pitches = rng.integers(40, 82, len(self.onsets))
        self.flux, self.times = onset_flux(synthetic_notes(self.onsets, pitches, 20.0))
        self.step = self.times[1] - self.times[0]

    def test_flux_is_nonnegative_and_starts_at_zero(self) -> None:
        self.assertEqual(self.flux[0], 0.0)
        self.assertTrue(np.all(self.flux >= 0))

    def test_constant_shift_of_the_annotations_is_recovered(self) -> None:
        reference = track_lag(self.flux, self.times, self.onsets)
        for shift in (0.2, -0.309, 0.409):
            lag = track_lag(self.flux, self.times, self.onsets + shift)
            self.assertLessEqual(abs(lag - reference + shift), 1.5 * self.step)

    def test_detector_bias_is_small_and_stable(self) -> None:
        # The flux of a centred 46 ms window peaks slightly before the true onset; the bias is
        # measured, not assumed zero, and is far below the 50 ms tolerance.
        bias = detector_bias()
        self.assertLess(abs(bias["median"]), 0.03)
        self.assertLess(bias["iqr"], 0.01)

    def test_onsets_whose_window_is_outside_the_signal_are_skipped(self) -> None:
        offsets, at_edge = local_offsets(self.flux, self.times, np.array([1.0, 50.0]))
        self.assertEqual((len(offsets), len(at_edge)), (1, 1))

    def test_maximum_on_the_window_edge_is_flagged(self) -> None:
        times = np.arange(0, 1, 0.01)
        rising = times.copy()  # no peak inside any window: the maximum is its last frame
        peaked = np.exp(-((times - 0.5) / 0.02) ** 2)
        _, edge = local_offsets(rising, times, np.array([0.5]), window=0.05)
        offsets, inside = local_offsets(peaked, times, np.array([0.5]), window=0.05)
        self.assertTrue(edge[0])
        self.assertFalse(inside[0])
        self.assertAlmostEqual(offsets[0], 0.0, places=9)

    def test_merge_keeps_the_first_onset_of_each_cluster(self) -> None:
        assert_allclose(merge_onsets(np.array([0.07, 0.0, 0.01, 0.05, 0.2])), [0.0, 0.05, 0.2])


class NoteStatisticsTests(unittest.TestCase):
    def test_polyphony_of_two_overlapping_notes(self) -> None:
        times = np.arange(0, 2, 0.25)
        stats = polyphony(np.array([[0.0, 1.0], [0.5, 1.5]]), times)
        # Counts per frame: 1 1 2 2 1 1 0 0.
        self.assertAlmostEqual(stats["mean_sounding"], 8 / 6)
        self.assertEqual(stats["max"], 2)
        self.assertAlmostEqual(stats["silent_share"], 2 / 8)

    def test_cents_from_the_nearest_semitone(self) -> None:
        assert_allclose(cents_from_semitone(np.array([60.0, 60.3, 60.5, 59.6])),
                        [0.0, 30.0, -50.0, -40.0], atol=1e-9)


class RepertoireTests(unittest.TestCase):
    def test_excerpt_name(self) -> None:
        self.assertEqual(excerpt("00_BN1-129-Eb_comp"), "BN1-129-Eb")
        self.assertEqual(excerpt("05_Jazz3-137-Eb_solo"), "Jazz3-137-Eb")

    def test_same_and_different_repertoire(self) -> None:
        same = [_track(f"0{p}_BN1-129-Eb_{m}") for p in (0, 1) for m in ("comp", "solo")]
        self.assertTrue(repertoire(same)["same_for_all_players"])
        different = same + [_track("01_Rock1-90-C#_comp")]
        result = repertoire(different)
        self.assertFalse(result["same_for_all_players"])
        self.assertEqual((result["common_pieces"], result["all_pieces"]), (2, 3))

    def test_shifted_tracks_are_valid_track_ids(self) -> None:
        for track_id in SHIFTED_TRACKS:
            self.assertEqual(parse_track_id(track_id), (4, "comp"))


class SummaryTests(unittest.TestCase):
    def test_two_recordings(self) -> None:
        base = {"clipped": 0, "notes_per_second": 2.0, "polyphony_mean_sounding": 1.0,
                "polyphony_silent_share": 0.1, "pitch_min": 40.0, "pitch_max": 60.0}
        rows = [
            {**base, "track_id": "00_BN1-129-Eb_comp", "player": 0, "mode": "comp",
             "peak_dbfs": -6.0, "rms_dbfs": -26.0, "mean_A": 0.5, "lag": -0.02,
             "shifted_annotation": False},
            {**base, "track_id": "04_BN3-154-E_comp", "player": 4, "mode": "comp", "clipped": 2,
             "peak_dbfs": 0.0, "rms_dbfs": -20.0, "mean_A": 2.0, "lag": -0.42,
             "shifted_annotation": True},
        ]
        tracks = [_track(row["track_id"]) for row in rows]
        offsets = np.array([-0.02, -0.01, 0.05])
        at_edge = np.array([False, False, True])
        summary = summarize(rows, np.array([40.2, 60.4, 81.0]), offsets, at_edge,
                            {"median": -0.015, "iqr": 0.002, "notes": 3}, tracks)
        level, alignment = summary["level"], summary["alignment"]
        self.assertEqual(level["clipped_tracks"], ["04_BN3-154-E_comp"])
        self.assertAlmostEqual(level["mean_A_ratio_max_min"], 4.0)
        # The shifted recording is reported on its own and left out of the lag statistics.
        self.assertEqual(alignment["shifted_tracks"], {"04_BN3-154-E_comp": -0.42})
        self.assertAlmostEqual(alignment["lag"]["median"], -0.02)
        self.assertAlmostEqual(alignment["note_offset"]["edge_share"], 1 / 3)
        self.assertAlmostEqual(alignment["note_offset_inside"]["median"], -0.015)
        self.assertEqual(summary["pitch"]["rounded_max"], 81)
        self.assertEqual(summary["pitch"]["outside_pitches"], 0)
        self.assertTrue(np.isnan(level["by_player"]["1"]["rms_dbfs"]["median"]))


class PublishTests(unittest.TestCase):
    def _run(self, folder: Path, dirty: bool) -> Path:
        run_dir = folder / "runs" / "x"
        run_dir.mkdir(parents=True)
        record = {"id": "x", "status": "ok", "dir": str(run_dir),
                  "command": ["/home/me/python", "-m", "experiments.data_checks"],
                  "config": {"root": "data/raw"}, "git": {"dirty": dirty}}
        (run_dir / "run.json").write_text(json.dumps(record), encoding="utf-8")
        (run_dir / "tracks.csv").write_text("track_id\n00_BN1-129-Eb_comp\n", encoding="utf-8")
        return run_dir

    def test_publish_drops_local_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            run_dir, out = self._run(Path(tmp), dirty=False), Path(tmp) / "out"
            publish(run_dir, out)
            text = (out / "summary.json").read_text(encoding="utf-8")
            self.assertNotIn("/home/me", text)
            self.assertNotIn('"dir"', text)
            assert_array_equal((out / "tracks.csv").read_bytes(),
                               (run_dir / "tracks.csv").read_bytes())

    def test_publish_refuses_uncommitted_runs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                publish(self._run(Path(tmp), dirty=True), Path(tmp) / "out")


if __name__ == "__main__":
    unittest.main()
