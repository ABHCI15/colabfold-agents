import unittest

from progress.timing_flags import scored_level


class TimingFlagsTest(unittest.TestCase):
    def test_last_approx_flag(self):
        cases = {
            "--fp8": 0, "--approx": 1, "--approx=0": 0, "--approx=1": 1, "--approx=2": 2,
            "--approx=3": None, "--approx=2 --fp8 --approx=3": None, "--approx=3 --approx=2": 2,
            "--approx=3 --approx": 1, "--approx=3 --approx=0": 0,
        }
        for flags, level in cases.items():
            with self.subTest(flags=flags):
                self.assertEqual(scored_level(flags), level)

    def test_float32_reference_is_outside_both_precision_series(self):
        for flags in ("--exact", "--f32 --fp8", "--no-fp8 --exact", "--f32 --approx=0"):
            with self.subTest(flags=flags):
                self.assertIsNone(scored_level(flags))
        self.assertEqual(scored_level("--no-fp8 --out=--exact"), 0)

    def test_token_merging_is_a_separate_series(self):
        for flags in ("--toma --approx=2", "--approx=2 --toma", "--toma=0 --approx=2"):
            with self.subTest(flags=flags):
                self.assertIsNone(scored_level(flags))
        self.assertEqual(scored_level("--approx=2 --out=run--toma"), 2)

    def test_explicit_sparse_attention_is_a_separate_series(self):
        for flags in ("--spatt --approx=2", "--no-fp8 --approx=2 --spatt", "--approx=2 --spatt --toma"):
            with self.subTest(flags=flags):
                self.assertIsNone(scored_level(flags))
        self.assertEqual(scored_level("--approx=2 --out=run--spatt"), 2)

    def test_invalid_level_does_not_reuse_an_earlier_flag(self):
        for value in ("", "4", "30", "-1", "02", "2x"):
            with self.subTest(value=value):
                self.assertIsNone(scored_level("--approx=2 --approx=" + value))
