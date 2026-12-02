from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import c5_analysis


def fake_results(scores: dict[str, list[float]]) -> dict:
    """One comp and one solo recording per player; pooled F1 equals the given score."""
    methods = {}
    for name, per_player in scores.items():
        folds = {}
        for g, f1 in enumerate(per_player):
            rows = [{"id": f"{g}-{mode}", "player": g, "mode": mode, "f1": f1 + shift}
                    for mode, shift in (("comp", -0.05), ("solo", 0.05))]
            folds[str(g)] = {"pooled": {"f1": f1}, "recordings": rows, "selected": {},
                             "grid_rounds": 0, "at_bound": [], "unresolved_edges": []}
        methods[name] = {"folds": folds}
    return {"methods": methods}


class StatisticsTests(unittest.TestCase):
    def test_sign_test_smallest_p_for_six_players(self):
        result = c5_analysis.sign_test([0.1] * 6)
        self.assertAlmostEqual(result["p"], 2 / 2 ** 6)  # ADR-0007: about 0.031

    def test_sign_test_drops_and_counts_zeros(self):
        result = c5_analysis.sign_test([0.1, -0.2, 0.0, 0.3])
        self.assertEqual((result["n"], result["positive"], result["negative"], result["zeros"]), (3, 2, 1, 1))
        self.assertAlmostEqual(result["p"], 1.0)  # 2 * P(X <= 1), X ~ Bin(3, 1/2) = 2 * 4/8

    def test_holm_for_two_comparisons_cannot_reach_005_with_six_players(self):
        p = 2 / 2 ** 6
        self.assertEqual(c5_analysis.holm([p, p]), [2 * p, 2 * p])
        self.assertEqual(c5_analysis.holm([0.01, 0.04]), [0.02, 0.04])
        self.assertEqual(c5_analysis.holm([0.04, 0.01]), [0.04, 0.02])

    def test_bootstrap_is_reproducible_and_inside_the_data_range(self):
        d = [0.01, 0.05, 0.02, 0.08, -0.01, 0.03]
        first, second = c5_analysis.bootstrap_mean(d), c5_analysis.bootstrap_mean(d)
        self.assertEqual(first, second)
        self.assertTrue(min(d) <= first["low"] <= first["high"] <= max(d))
        self.assertEqual(first["distinct_samples"], 462)


class AnalysisTests(unittest.TestCase):
    def test_paired_differences_and_modes(self):
        results = fake_results({"kl": [0.8, 0.7, 0.9], "frobenius": [0.7, 0.7, 0.6],
                                "peaks": [0.4, 0.5, 0.3]})
        out = c5_analysis.analyse(results)
        self.assertAlmostEqual(out["methods"]["kl"]["micro_f1"]["mean"], 0.8)
        self.assertAlmostEqual(out["methods"]["kl"]["mean_recording_f1"]["comp"], 0.75)
        kl_frob = out["comparisons"]["kl-frobenius"]
        self.assertEqual(kl_frob["sign_test"]["zeros"], 1)
        self.assertAlmostEqual(kl_frob["by_player"]["2"], 0.3)
        self.assertIn("p_holm", out["comparisons"]["kl-peaks"]["sign_test"])

    def test_holm_is_not_reported_for_a_single_comparison(self):
        out = c5_analysis.analyse(fake_results({"kl": [0.8, 0.7, 0.9], "frobenius": [0.7, 0.6, 0.6]}))
        self.assertIsNone(out["comparisons"]["kl-frobenius"]["sign_test"]["p_holm"])

    def test_methods_on_different_folds_are_rejected(self):
        results = fake_results({"kl": [0.8, 0.7, 0.9], "frobenius": [0.7, 0.7]})
        with self.assertRaises(ValueError):
            c5_analysis.analyse(results)


if __name__ == "__main__":
    unittest.main()
