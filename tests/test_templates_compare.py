import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from experiments import templates_compare as tc
from gitara.data import DEFAULT_ROOT


class PublicationTest(unittest.TestCase):
    def test_published_result_keeps_per_recording_evidence_and_portable_command(self):
        with TemporaryDirectory() as temp:
            source, out = Path(temp) / "run", Path(temp) / "out"
            source.mkdir()
            comparison = {"folds": [{"g": 0, "j": 1, "f1": [0.2, 0.6]}]}
            (source / "comparison.json").write_text(json.dumps(comparison))
            (source / "harmonics.pdf").write_bytes(b"figure fixture")
            record = {"id": "fixture", "status": "ok", "git": {"dirty": False},
                      "dir": str(source), "command": ["python", "-m", "experiments.templates_compare",
                          "--root", "/local/data", "--cache", "/local/cache"],
                      "results": {"results_file": "comparison.json", "figure": "harmonics.pdf"}}
            (source / "run.json").write_text(json.dumps(record))
            tc.publish_comparison(source, out)
            saved = json.loads((out / "summary.json").read_text())
            self.assertEqual(json.loads((out / saved["results"]["results_file"]).read_text()), comparison)
            self.assertEqual((out / "harmonics.pdf").read_bytes(), b"figure fixture")
            self.assertNotIn("/local/", json.dumps(saved))
            self.assertEqual(json.loads((source / "run.json").read_text()), record)

    def test_missing_evidence_is_rejected_before_publication(self):
        with TemporaryDirectory() as temp:
            source, out = Path(temp) / "run", Path(temp) / "out"
            source.mkdir()
            (source / "run.json").write_text(json.dumps({"id": "fixture", "status": "ok", "git": {"dirty": False},
                "results": {"figure": "harmonics.pdf"}}))
            with self.assertRaisesRegex(ValueError, "comparison.json"):
                tc.publish_comparison(source, out)
            self.assertFalse(out.exists())

    def test_unfinished_or_dirty_run_cannot_be_published(self):
        with TemporaryDirectory() as temp:
            source, out = Path(temp) / "run", Path(temp) / "out"
            source.mkdir()
            for status, dirty in (("running", False), ("failed", False), ("ok", True)):
                with self.subTest(status=status, dirty=dirty):
                    record = {"id": "fixture", "status": status, "git": {"dirty": dirty}}
                    (source / "run.json").write_text(json.dumps(record))
                    with self.assertRaisesRegex(ValueError, "must have finished ok"):
                        tc.publish_comparison(source, out)
                    self.assertFalse(out.exists())

    def test_default_data_root_matches_download(self):
        self.assertEqual(tc._parser().parse_args([]).root, DEFAULT_ROOT)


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
