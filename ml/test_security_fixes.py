import pathlib
import re
import unittest

from ig4.rocket_bridge import _safe_path


class SecurityFixTests(unittest.TestCase):
    def test_rocket_bridge_safe_path_allows_in_tree_and_blocks_traversal(self):
        base = pathlib.Path.cwd().resolve()
        valid = _safe_path("outputs/test.npz", base)
        self.assertTrue(valid.is_relative_to(base))

        with self.assertRaises(ValueError):
            _safe_path("../outside.npz", base)

        with self.assertRaises(ValueError):
            _safe_path("/tmp/outside.npz", base)

    def test_finish_dataset_validation_pattern(self):
        ds_pattern = re.compile(r"^[A-Za-z0-9_-]+$")
        self.assertIsNotNone(ds_pattern.fullmatch("forda_v3"))
        self.assertIsNone(ds_pattern.fullmatch("forda;rm -rf /"))
        self.assertIsNone(ds_pattern.fullmatch("../forda"))

    def test_torch_load_calls_use_weights_only_true(self):
        ml_root = pathlib.Path(__file__).resolve().parent
        checked = [
            "ig4/service.py",
            "ig4/latency.py",
            "ig4/parity.py",
            "calibrate_bootstrap.py",
            "cost_latency.py",
            "latency_all.py",
            "parity_check.py",
            "run_resume.py",
        ]
        for rel in checked:
            src = (ml_root / rel).read_text(encoding="utf-8")
            self.assertNotIn("weights_only=False", src, f"Unsafe weights_only=False in {rel}")
            self.assertIn("weights_only=True", src, f"Missing weights_only=True in {rel}")


if __name__ == "__main__":
    unittest.main()
