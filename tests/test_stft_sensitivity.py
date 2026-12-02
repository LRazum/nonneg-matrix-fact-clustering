import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from scipy.io import wavfile

from experiments import cv, stft_sensitivity as sens
from gitara import data
from gitara.spectrogram import stft_magnitude


def fake_tracks(folder: Path, per_group: int = 3) -> list[data.Track]:
    tracks = []
    for player in range(6):
        for mode in ("comp", "solo"):
            for i in range(1, per_group + 1):
                track_id = f"{player:02d}_BN{i}-100-C_{mode}"
                tracks.append(data.Track(track_id, player, mode, folder / f"{track_id}.wav",
                                         folder / f"{track_id}.jams"))
    for track_id in data.SHIFTED_TRACKS:
        tracks.append(data.Track(track_id, 4, "comp", folder / f"{track_id}.wav", folder / f"{track_id}.jams"))
    return tracks


class SplitTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tracks = fake_tracks(Path("unused"))

    def test_test_player_is_never_used_and_validation_is_separate(self) -> None:
        train, validation = sens.split_tracks(self.tracks, 5, 4, 2, 0, None)
        self.assertEqual({t.player for t in train}, {0, 1, 2, 3})
        self.assertEqual(len(train), 4 * 2 * 2)
        self.assertEqual({t.player for t in validation}, {4})
        self.assertEqual(len(validation), 6)  # the two shifted recordings are left out
        self.assertFalse({t.track_id for t in train + validation} & set(data.SHIFTED_TRACKS))

    def test_validation_limit_and_same_player_error(self) -> None:
        _, validation = sens.split_tracks(self.tracks, 5, 3, 1, 0, 1)
        self.assertEqual(sorted(t.mode for t in validation), ["comp", "solo"])
        with self.assertRaises(ValueError):
            sens.split_tracks(self.tracks, 4, 4, 1, 0, None)


class FrameCountTests(unittest.TestCase):
    def test_header_count_matches_the_spectrogram(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "00_BN1-100-C_comp.wav"
            samples = (np.random.default_rng(0).uniform(-0.5, 0.5, 44_101) * 32_767).astype(np.int16)
            wavfile.write(path, data.SOURCE_SAMPLE_RATE, samples)
            track = data.Track("00_BN1-100-C_comp", 0, "comp", path, path)
            y = data.load_audio(track)
            for hop in (256, 512):
                with self.subTest(hop=hop):
                    A, _, _ = stft_magnitude(y, hop=hop)
                    self.assertEqual(sens.n_frames(track, hop), A.shape[1])

    def test_bins_up_to_f_max(self) -> None:
        self.assertEqual(sens.n_bins(2048), 511)
        self.assertEqual(sens.n_bins(4096), 1022)


class RunSettingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.tmp))
        tracks = fake_tracks(self.tmp, per_group=1)
        for t in tracks:
            t.audio_path.write_bytes(t.track_id.encode())
            t.annotation_path.write_bytes(t.track_id.encode())
        self.train, self.validation = sens.split_tracks(tracks, 5, 4, 1, 0, None)
        t = np.arange(22_050) / 22_050
        self.audio = 0.1 * np.sin(2 * np.pi * 440 * t) * (t > 0.2)
        self.notes = (np.array([[0.2, 0.9]]), np.array([69.0]), np.array([2]))
        self.config = cv.CVConfig(max_iter=3, transcribe_max_iter=3, max_grid_rounds=0)

    def run_setting(self, **patches):
        with mock.patch.object(data, "load_audio", return_value=self.audio), \
                mock.patch.object(data, "load_notes", return_value=self.notes):
            return sens.run_setting(2048, 512, self.train, self.validation, self.tmp / "cache",
                                    self.config, ("kl", "peaks"))

    def test_both_methods_select_on_the_validation_player(self) -> None:
        result = self.run_setting()
        self.assertEqual(result["bins"], 511)
        for name in ("kl", "peaks"):
            entry = result["methods"][name]
            self.assertEqual(entry["status"], "ok", entry.get("error"))
            self.assertEqual({r["id"] for r in entry["recordings"]}, {t.track_id for t in self.validation})
            self.assertEqual(set(entry["selected"]), set(cv.HYPERPARAMETERS))
            self.assertGreater(entry["validation_mean_f1"], 0.0)

    def test_a_failing_method_is_recorded_and_the_others_still_run(self) -> None:
        real = cv.make_method

        def make_method(name, config, salience=None):
            if name == "peaks":
                raise RuntimeError("boom")
            return real(name, config, salience)

        with mock.patch.object(cv, "make_method", side_effect=make_method):
            result = self.run_setting()
        self.assertEqual(result["methods"]["peaks"]["status"], "failed")
        self.assertIn("boom", result["methods"]["peaks"]["error"])
        self.assertEqual(result["methods"]["kl"]["status"], "ok")


class PublishTests(unittest.TestCase):
    def write_record(self, folder: Path, dirty: bool) -> Path:
        run = folder / "run"
        run.mkdir()
        record = {"id": "x", "status": "ok", "git": {"dirty": dirty}, "dir": "/home/someone/run",
                  "command": ["/home/someone/.venv/bin/python", "-m", "experiments.stft_sensitivity",
                              "--root", "/home/someone/data/raw"]}
        (run / "run.json").write_text(json.dumps(record), encoding="utf-8")
        return run

    def test_publishes_a_clean_record_without_local_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            run = self.write_record(Path(tmp), dirty=False)
            sens.publish(run, Path(tmp) / "out")
            text = (Path(tmp) / "out" / "summary.json").read_text(encoding="utf-8")
        self.assertNotIn("/home/someone", text)
        self.assertEqual(json.loads(text)["command"],
                         ["python", "-m", "experiments.stft_sensitivity", "--root", "<local path>"])

    def test_refuses_a_dirty_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            run = self.write_record(Path(tmp), dirty=True)
            with self.assertRaisesRegex(ValueError, "clean work tree"):
                sens.publish(run, Path(tmp) / "out")


if __name__ == "__main__":
    unittest.main()
