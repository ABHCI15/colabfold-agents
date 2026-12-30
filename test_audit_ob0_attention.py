import csv
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from benchmarks.audit_ob0_attention import ROOT, audit, checkpoint_number


ROLLUP = "progress/ob0-attention.csv"
PAIR = "benchmarks/ob0-attention-timings.csv"
DENSE = "benchmarks/ob0-dense-calls.csv"
DEFAULTS = ("benchmarks/ob0-toma-timings.csv", "benchmarks/ob0-toma-calls.csv")
SOURCES = ((ROLLUP, "geometric-mean summaries"), (PAIR, "per-length attention timings"), (DENSE, "dense calls"))


class Ob0AttentionCoverage(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in (ROLLUP, PAIR, DENSE, *DEFAULTS):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, path)

    def edit(self, name, edit_rows):
        path = self.root / name
        with path.open(newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream)
            fields = reader.fieldnames
            rows = list(reader)
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fields)
            writer.writeheader()
            writer.writerows(edit_rows(rows))

    def drop_checkpoint(self, name):
        self.edit(name, lambda rows: [row for row in rows if row["commit"] != "C360"])

    def test_every_paired_source_must_cover_the_same_checkpoints(self):
        for name, label in SOURCES:
            with self.subTest(source=name):
                self.drop_checkpoint(name)
                for through in (None, "C360"):
                    with self.assertRaisesRegex(ValueError, rf"{label} checkpoints:.*missing \['C360'\]"):
                        audit(self.root, through)
                shutil.copyfile(ROOT / name, self.root / name)

    def test_agreement_on_checkpoint_does_not_allow_missing_precision(self):
        for name, _ in SOURCES:
            self.edit(name, lambda rows: [
                row for row in rows if (row["commit"], row["precision_bits"]) != ("C360", "16")
            ])
        with self.assertRaisesRegex(ValueError, r"geometric-mean summaries:.*missing \[\('C360', '16'\)\]"):
            audit(self.root)

    def test_earlier_cutoff_ignores_missing_later_rows(self):
        expected = audit(self.root, "C359")
        self.drop_checkpoint(ROLLUP)
        self.assertEqual(audit(self.root, "C359"), expected)
        self.assertEqual(expected[0], [f"C{number}" for number in range(354, 360)])
        self.assertEqual(expected[1:3], (84, 504))
        self.assertEqual(audit(self.root, "C354")[1:3], (14, 84))

    def test_default_only_checkpoints_do_not_define_paired_coverage(self):
        expected = audit(self.root)
        last_paired = expected[0][-1]
        labels = set()
        for name in (ROLLUP, PAIR, DENSE, *DEFAULTS):
            with (self.root / name).open(newline="", encoding="utf-8") as stream:
                labels.update(row["commit"] for row in csv.DictReader(stream))
        future = f"C{max(map(checkpoint_number, labels)) + 1}"
        for name in DEFAULTS:
            self.edit(name, lambda rows: rows + [
                dict(row, commit=future) for row in rows if row["commit"] == last_paired
            ])
        self.assertEqual(audit(self.root), expected)
        for cutoff in ("C353", future):
            with self.subTest(cutoff=cutoff), self.assertRaisesRegex(ValueError, "no paired records"):
                audit(self.root, cutoff)


if __name__ == "__main__":
    unittest.main()
