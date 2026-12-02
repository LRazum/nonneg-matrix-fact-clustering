import unittest

import numpy as np

from experiments import c6_errors as c6

REF_IV = np.array([[1.0, 2.0], [1.0, 2.0], [3.0, 3.5]])
REF_P = np.array([60.0, 64.0, 67.0])


def classify(est_iv, est_p, ref_iv=REF_IV, ref_p=REF_P):
    return c6.classify_false_positive(ref_iv, ref_p, est_iv, est_p)


class ClassifyTests(unittest.TestCase):
    def test_new_onset_inside_a_sounding_note_of_the_same_pitch_is_a_repeat(self):
        self.assertEqual(classify((1.5, 1.8), 60.0), "repeat")

    def test_same_pitch_with_too_early_onset_is_not_a_repeat(self):
        self.assertEqual(classify((0.8, 1.2), 60.0), "same_pitch")

    def test_duplicate_within_the_tolerance_is_same_pitch(self):
        self.assertEqual(classify((1.02, 1.5), 60.0), "same_pitch")

    def test_octave_and_two_octaves_above_or_below(self):
        self.assertEqual(classify((1.0, 1.5), 72.0), "octave")
        self.assertEqual(classify((1.0, 1.5), 36.0), "octave")

    def test_adjacent_semitone(self):
        self.assertEqual(classify((1.0, 1.5), 61.0), "semitone")

    def test_other_pitch_while_a_reference_note_sounds(self):
        self.assertEqual(classify((1.0, 1.5), 70.0), "other")

    def test_far_from_every_reference_note_is_isolated(self):
        self.assertEqual(classify((5.0, 5.5), 70.0), "isolated")

    def test_estimate_starting_just_after_a_note_is_not_isolated(self):
        self.assertEqual(classify((3.52, 3.8), 67.0), "other")
        self.assertEqual(classify((3.58, 3.8), 67.0), "isolated")

    def test_fractional_reference_pitch_within_50_cents_counts_as_same(self):
        self.assertEqual(classify((1.5, 1.8), 60.4), "repeat")
        self.assertEqual(classify((1.5, 1.8), 60.6), "semitone")


class CountTests(unittest.TestCase):
    def test_polyphony_counts_notes_sounding_at_each_onset(self):
        iv = np.array([[0.0, 1.0], [0.5, 1.5], [0.5, 0.7], [2.0, 3.0]])
        self.assertEqual(c6.polyphony_at_onsets(iv).tolist(), [1, 3, 3, 1])

    def test_recording_counts_are_consistent(self):
        est_iv = np.array([[1.0, 2.0], [1.5, 1.8], [5.0, 5.5]])
        est_p = np.array([60.0, 60.0, 70.0])
        out = c6.analyse_recording(REF_IV, REF_P, np.array([0, 1, 2]), est_iv, est_p)
        self.assertEqual((out["tp"], out["n_ref"], out["n_est"]), (1, 3, 3))
        self.assertEqual(out["fp"], {"repeat": 1, "isolated": 1})
        self.assertEqual(sum(out["fn"]["string"].values()), 2)
        self.assertEqual(sum(out["ref"]["polyphony"].values()), 3)
        self.assertEqual(out["ref"]["polyphony"], {"2": 2, "1": 1})

    def test_pitch_outside_the_range_is_an_error(self):
        with self.assertRaises(ValueError):
            c6.pitch_label(30.0)

    def test_repertoire_reports_the_common_excerpts(self):
        from types import SimpleNamespace as T
        tracks = {f"0{p}_X1-100-C_{m}": T(player=p, track_id=f"0{p}_X1-100-C_{m}", mode=m)
                  for p in (0, 1) for m in ("comp", "solo")}
        del tracks["01_X1-100-C_solo"]
        self.assertEqual(c6.repertoire(tracks)["common"], 1)
        self.assertEqual(c6.repertoire(tracks)["union"], 2)


if __name__ == "__main__":
    unittest.main()
