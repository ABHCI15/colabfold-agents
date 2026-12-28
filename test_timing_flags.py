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

    def test_invalid_level_does_not_reuse_an_earlier_flag(self):
        for value in ("", "4", "30", "-1", "02", "2x"):
            with self.subTest(value=value):
                self.assertIsNone(scored_level("--approx=2 --approx=" + value))
