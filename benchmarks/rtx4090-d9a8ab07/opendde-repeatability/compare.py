"""Audit every sample and compare all 19 normalized output files per call."""
import argparse
import csv
import json
import math
from pathlib import Path
import re
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from audit_outputs import finite_json, normalized_hash, structure


def audit_call(directory, call):
    files = sorted(p for p in directory.glob(f"f{call}*")
                   if p.suffix in (".cif", ".json", ".csv")
                   and re.match(fr"f{call}(?:[._])", p.name))
    expected = {f"f{call}.cif", f"f{call}_confidences.json",
                f"f{call}_summary_confidences.json", f"f{call}_ranking_scores.csv"}
    for sample in range(5):
        expected.update(f"f{call}_sample{sample}{suffix}" for suffix in
                        (".cif", "_confidences.json", "_summary_confidences.json"))
    assert {p.name for p in files} == expected, (directory, call)
    hashes = {}
    for path in files:
        if path.suffix == ".json":
            finite_json(json.loads(path.read_text()))
        hashes[re.sub(r"^f\d+", "fCALL", path.name)] = normalized_hash(path, call)
    for sample in range(5):
        structure(directory / f"f{call}_sample{sample}.cif")
    with (directory / f"f{call}_ranking_scores.csv").open() as stream:
        ranking = list(csv.DictReader(stream))
    assert sorted(int(row["sample"]) for row in ranking) == list(range(5))
    assert all(int(row["seed"]) == 1 and math.isfinite(float(row["ranking_score"]))
               for row in ranking)
    best = int(max(ranking, key=lambda row: float(row["ranking_score"]))["sample"])
    top = structure(directory / f"f{call}.cif")
    winner = structure(directory / f"f{call}_sample{best}.cif")
    assert top[0] == winner[0] and np.array_equal(top[1], winner[1])
    assert np.array_equal(top[2], winner[2])
    return {"hashes": hashes, "best_sample": best, "finite_and_ranking_checks": "passed"}


def compare(adir, a, bdir, b, audits):
    ah, bh = audits[(adir, a)]["hashes"], audits[(bdir, b)]["hashes"]
    assert ah.keys() == bh.keys()
    samples = []
    for sample in range(5):
        aa, ax, ap = structure(adir / f"f{a}_sample{sample}.cif")
        ba, bx, bp = structure(bdir / f"f{b}_sample{sample}.cif")
        assert aa == ba
        displacement2 = np.sum((bx - ax) ** 2, axis=1)
        samples.append({"sample": sample, "coordinates_identical": bool(np.array_equal(ax, bx)),
                        "plddt_identical": bool(np.array_equal(ap, bp)),
                        "unaligned_all_atom_rms_angstrom": float(np.sqrt(np.mean(displacement2))),
                        "max_atom_displacement_angstrom": float(np.sqrt(np.max(displacement2))),
                        "max_plddt_delta": float(np.max(np.abs(bp - ap)))})
    return {"a": str(adir / f"f{a}"), "b": str(bdir / f"f{b}"), "files_compared": len(ah),
            "changed_files": [name for name in ah if ah[name] != bh[name]], "samples": samples}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    calls = sorted(int(p.stem[1:]) for p in args.directory.glob("f*.cif")
                   if re.fullmatch(r"f\d+", p.stem))
    assert len(calls) >= 2 and calls == list(range(len(calls)))
    directories = [args.directory] + ([args.reference] if args.reference else [])
    audits = {(directory, call): audit_call(directory, call)
              for directory in directories for call in calls}
    report = {"audits": {str(directory): {str(call): audits[(directory, call)] for call in calls}
                         for directory in directories},
              "within_process": [compare(args.directory, 0, args.directory, call, audits) for call in calls[1:]],
              "warm_calls": [compare(args.directory, 1, args.directory, call, audits) for call in calls[2:]],
              "reference": [compare(args.reference, call, args.directory, call, audits) for call in calls]
                           if args.reference else []}
    (args.directory / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    for group in ("within_process", "warm_calls", "reference"):
        for item in report[group]:
            print(group, item["a"], "vs", item["b"], "changed", len(item["changed_files"]),
                  "max_atom_A", max(s["max_atom_displacement_angstrom"] for s in item["samples"]))


if __name__ == "__main__":
    main()
