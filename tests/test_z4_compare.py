import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments import z4_compare


def results(tp=8, theta=0.1, f1=0.8):
    row = {"id": "r0", "tp": tp, "n_ref": 10, "n_est": 10}
    fold = {"selected": {"theta": theta}, "recordings": [row], "pooled": {"f1": f1}}
    return {"data_key": "k", "methods": {"kl": {"folds": {"0": fold}}}}


class CompareTests(unittest.TestCase):
    def test_identical_results_report_no_difference(self):
        out = z4_compare.compare(results(), copy.deepcopy(results()))["kl"]
        self.assertEqual((out["selected_equal"], out["recordings_with_different_counts"],
                          out["max_abs_micro_f1_difference"]), (True, [], 0.0))

    def test_differences_are_reported(self):
        out = z4_compare.compare(results(tp=7, theta=0.2, f1=0.75), results())["kl"]
        self.assertFalse(out["selected_equal"])
        self.assertEqual(out["recordings_with_different_counts"], ["r0"])
        self.assertAlmostEqual(out["max_abs_micro_f1_difference"], 0.05)

    def test_different_data_keys_are_rejected(self):
        other = results()
        other["data_key"] = "x"
        with self.assertRaises(ValueError):
            z4_compare.compare(other, results())


if __name__ == "__main__":
    unittest.main()
