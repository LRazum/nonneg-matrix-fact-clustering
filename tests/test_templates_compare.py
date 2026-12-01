import unittest

import numpy as np

from experiments import templates_compare as tc


class HarmonicEnrichmentTest(unittest.TestCase):
    def setUp(self):
        self.freqs = np.arange(1, 512) * 10.77
        self.f0 = 110.0

    def comb(self, shift=0.0):
        w = np.full(self.freqs.shape, 1e-3)
        for h in range(1, 20):
            w[np.argmin(np.abs(self.freqs - h * self.f0 * 2 ** (shift / 12)))] += 1.0
        return w

    def test_flat_spectrum_is_one(self):
        w = np.ones(self.freqs.shape)
        self.assertAlmostEqual(tc.harmonic_enrichment(w, self.freqs, self.f0), 1.0)

    def test_comb_beats_flat_and_shifted_null(self):
        w = self.comb()
        true = tc.harmonic_enrichment(w, self.freqs, self.f0)
        null = tc.harmonic_enrichment(w, self.freqs, self.f0, shift_semitones=6.0)
        self.assertGreater(true, 3.0)
        self.assertLess(null, true / 3)  # a few shifted harmonics coincide with true ones

    def test_scale_invariant_and_validation(self):
        w = self.comb()
        self.assertAlmostEqual(tc.harmonic_enrichment(w, self.freqs, self.f0),
                               tc.harmonic_enrichment(7 * w, self.freqs, self.f0))
        self.assertTrue(np.isnan(tc.harmonic_enrichment(np.zeros_like(w), self.freqs, self.f0)))
        with self.assertRaises(ValueError):
            tc.harmonic_enrichment(-w, self.freqs, self.f0)


class PairedDifferenceTest(unittest.TestCase):
    def test_values(self):
        d = tc.paired_difference([0.5, 0.7, 0.6], [0.4, 0.7, 0.8])
        self.assertEqual(d["n"], 3)
        self.assertAlmostEqual(d["mean"], (0.1 + 0.0 - 0.2) / 3)
        self.assertAlmostEqual(d["first_larger"], 1 / 3)
        self.assertAlmostEqual(d["equal"], 1 / 3)

    def test_rejects_mismatch(self):
        with self.assertRaises(ValueError):
            tc.paired_difference([1.0], [1.0, 2.0])


class PairsTest(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(tc._parse_pairs(["0:1", "2:3"]), [(0, 1), (2, 3)])
        for bad in ("1:1", "0:6"):
            with self.assertRaises(ValueError):
                tc._parse_pairs([bad])


if __name__ == "__main__":
    unittest.main()
