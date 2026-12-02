import unittest

import numpy as np
from numpy.testing import assert_array_equal

from gitara.peaks import pitch_bins, pitch_salience, shared_bins
from gitara.spectrogram import PITCHES, midi_to_hz, stft_magnitude

SR = 22_050


def sine(frequency: float, seconds: float = 1.0) -> np.ndarray:
    time = np.arange(int(seconds * SR)) / SR
    return np.sin(2 * np.pi * frequency * time + 0.3)


class HandExampleTests(unittest.TestCase):
    """Small grid whose windows are worked out by hand.

    Half a semitone is a factor 2^(1/24) ~ 1.0293, so the windows are
    A4 = 440 Hz: [427.5, 452.9] -> bins 440 and 450 (400 is outside);
    A3 = 220 Hz: [213.7, 226.4] -> empty, nearest bin 200;
    A5 = 880 Hz: [855.0, 905.8] -> bin 880.
    """

    freqs = np.array([0.0, 100.0, 200.0, 400.0, 440.0, 450.0, 880.0])
    A = np.array([
        [9.0, 9.0],  # 0 Hz: never part of a window
        [1.0, 2.0],
        [3.0, 0.0],
        [8.0, 8.0],  # 400 Hz: loud, but outside the A4 window
        [5.0, 1.0],
        [2.0, 6.0],
        [0.5, 7.0],
    ])

    def test_salience_values(self) -> None:
        S = pitch_salience(self.A, self.freqs, np.array([57, 69, 81]))
        assert_array_equal(S, [[3.0, 0.0], [5.0, 6.0], [0.5, 7.0]])

    def test_bins(self) -> None:
        bins = pitch_bins(self.freqs, np.array([57, 69, 81]))
        self.assertEqual([b.tolist() for b in bins], [[2], [4, 5], [6]])


class SineTests(unittest.TestCase):
    def interior_argmax(self, pitch: int, n_win: int) -> np.ndarray:
        A, freqs, _ = stft_magnitude(sine(float(midi_to_hz(pitch))), n_win=n_win)
        S = pitch_salience(A, freqs, PITCHES)
        return np.argmax(S[:, 8:-8], axis=0)

    def test_sine_wins_its_own_pitch_with_long_window(self) -> None:
        # With N = 4096 every half-semitone window of E2-E6 contains a bin.
        for k, pitch in enumerate(PITCHES):
            with self.subTest(pitch=int(pitch)):
                assert_array_equal(self.interior_argmax(int(pitch), 4096), k)

    def test_sine_wins_its_own_pitch_above_the_low_register(self) -> None:
        shared = {p for group in shared_bins(np.fft.rfftfreq(2048, 1 / SR)[:511], PITCHES) for p in group}
        for k, pitch in enumerate(PITCHES):
            if pitch in shared:
                continue
            with self.subTest(pitch=int(pitch)):
                assert_array_equal(self.interior_argmax(int(pitch), 2048), k)


class LowPitchLimitationTests(unittest.TestCase):
    """Neighbouring low pitches can share a bin when the window is short (expected)."""

    def test_e2_and_f2_share_a_bin_with_n_2048(self) -> None:
        # Bin spacing 22050 / 2048 = 10.77 Hz. E2 = 82.41 Hz has no bin in [80.1, 84.8];
        # the nearest is bin 8 = 86.13 Hz, which also lies in the F2 window [84.8, 89.9].
        freqs = np.fft.rfftfreq(2048, 1 / SR)
        self.assertIn((40.0, 41.0), shared_bins(freqs, PITCHES))
        A, f, _ = stft_magnitude(sine(float(midi_to_hz(40))), n_win=2048)
        S = pitch_salience(A, f, PITCHES)
        assert_array_equal(S[0], S[1])

    def test_no_shared_bins_with_n_4096(self) -> None:
        freqs = np.fft.rfftfreq(4096, 1 / SR)
        self.assertEqual(shared_bins(freqs, PITCHES), [])


class ValidationTests(unittest.TestCase):
    freqs = np.array([0.0, 100.0, 200.0])

    def test_rejects_bad_spectrograms(self) -> None:
        for A in (np.array([[1.0], [-1.0], [0.0]]), np.array([[1.0], [np.nan], [0.0]]),
                  np.ones((2, 3)), np.ones(3)):
            with self.subTest(A=A.tolist()), self.assertRaises(ValueError):
                pitch_salience(A, self.freqs, np.array([45]))

    def test_rejects_bad_frequencies(self) -> None:
        for freqs in (np.array([0.0, 200.0, 100.0]), np.array([0.0, np.inf, 200.0]),
                      np.array([-1.0, 100.0, 200.0]), np.array([])):
            with self.subTest(freqs=freqs.tolist()), self.assertRaises(ValueError):
                pitch_bins(freqs, np.array([45]))

    def test_rejects_pitch_outside_the_bins(self) -> None:
        with self.assertRaisesRegex(ValueError, "outside the bin range"):
            pitch_bins(self.freqs, np.array([69]))  # 440 Hz > 200 Hz

    def test_rejects_bad_pitches(self) -> None:
        for pitches in (np.array([]), np.array([[45]]), np.array([np.nan])):
            with self.subTest(pitches=pitches.tolist()), self.assertRaises(ValueError):
                pitch_bins(self.freqs, pitches)


if __name__ == "__main__":
    unittest.main()
