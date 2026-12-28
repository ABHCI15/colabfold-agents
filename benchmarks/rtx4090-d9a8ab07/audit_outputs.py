"""Audit all samples in a three-call benchmark; comparisons are not an accuracy gate."""
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import numpy as np


def finite_json(value):
    if isinstance(value, dict):
        for child in value.values():
            finite_json(child)
    elif isinstance(value, list):
        for child in value:
            finite_json(child)
    elif isinstance(value, (int, float)):
        assert math.isfinite(value), "Nonfinite JSON value"


def structure(path):
    fields, atoms, xyz, plddt = [], [], [], []
    for line in path.read_text().splitlines():
        if line.startswith("_atom_site."):
            fields.append(line.split()[0].split(".", 1)[1])
        elif line.startswith(("ATOM ", "HETATM ")):
            values = line.split()
            assert len(values) == len(fields), path
            row = dict(zip(fields, values))
            atoms.append(tuple(row[key] for key in
                               ("label_asym_id", "label_seq_id", "label_comp_id", "label_atom_id")))
            xyz.append([float(row["Cartn_" + axis]) for axis in "xyz"])
            plddt.append(float(row["B_iso_or_equiv"]))
    assert atoms and len(atoms) == len(set(atoms)), path
    coords, scores = np.array(xyz), np.array(plddt)
    assert np.isfinite(coords).all() and np.isfinite(scores).all(), path
    return atoms, coords, scores


def normalized_hash(path, call):
    # mmCIF uses the requested basename in two header lines; normalize those only.
    text = path.read_text()
    if path.suffix == ".cif":
        text = re.sub(r"^data_f" + str(call) + r"(?=_|$)", "data_fCALL", text, flags=re.M)
        text = re.sub(r"^(_entry.id '?)(f" + str(call) + r")(?=_|'|$)", r"\1fCALL", text, flags=re.M)
    return hashlib.sha256(text.encode()).hexdigest()


def audit(directory):
    report = {"directory": str(directory), "calls": [], "repeat_mismatches": []}
    signatures = []
    for call in range(3):
        files = sorted(directory.glob(f"f{call}*"))
        assert len(files) == 19, (directory, call, len(files))
        hashes = {}
        for path in files:
            if path.suffix == ".json":
                finite_json(json.loads(path.read_text()))
            hashes[path.name.replace(f"f{call}", "fCALL", 1)] = normalized_hash(path, call)
        signatures.append(hashes)
        samples = []
        for sample in range(5):
            path = directory / f"f{call}_sample{sample}.cif"
            atoms, xyz, scores = structure(path)
            samples.append({"sample": sample, "atoms": len(atoms), "mean_atom_plddt": float(scores.mean())})
        ranking = list(csv.DictReader((directory / f"f{call}_ranking_scores.csv").open()))
        assert sorted(int(r["sample"]) for r in ranking) == list(range(5)), directory
        assert all(int(r["seed"]) == 1 and math.isfinite(float(r["ranking_score"])) for r in ranking)
        best = int(max(ranking, key=lambda r: float(r["ranking_score"]))["sample"])
        top, winner = structure(directory / f"f{call}.cif"), structure(directory / f"f{call}_sample{best}.cif")
        assert top[0] == winner[0] and np.array_equal(top[1], winner[1]), directory
        report["calls"].append({"call": call + 1, "samples": samples, "best_sample": best,
                                "ranking": [float(r["ranking_score"]) for r in ranking]})
    for call in (1, 2):
        report["repeat_mismatches"].extend({"call": call + 1, "file": key}
                                            for key in signatures[0] if signatures[0][key] != signatures[call][key])
    report["all_outputs_repeat_after_header_normalization"] = not report["repeat_mismatches"]
    return report


def compare(a, b):
    comparisons = []
    for sample in range(5):
        aa, ax, ap = structure(a / f"f1_sample{sample}.cif")
        ba, bx, bp = structure(b / f"f1_sample{sample}.cif")
        assert aa == ba, (a, b, sample)
        chains = {}
        for chain in sorted({atom[0] for atom in aa}):
            mask = np.array([atom[0] == chain and atom[3] == "CA" for atom in aa])
            x, y = ax[mask], bx[mask]
            x, y = x - x.mean(axis=0), y - y.mean(axis=0)
            u, _, vt = np.linalg.svd(x.T @ y)
            d = np.eye(3)
            d[-1, -1] = np.linalg.det(u @ vt)
            rmsd = np.sqrt(np.mean(np.sum((x @ (u @ d @ vt) - y)**2, axis=1)))
            chains[chain] = {"ca_count": int(mask.sum()), "ca_rmsd_angstrom": float(rmsd),
                             "mean_ca_plddt_delta": float((bp[mask] - ap[mask]).mean())}
        comparisons.append({"sample": sample, "chains": chains,
                            "same_coordinate_bytes": bool(np.array_equal(ax, bx))})
    return comparisons


if __name__ == "__main__":
    root = Path(sys.argv[1])
    reports, comparisons, failures = [], {}, []
    for directory in sorted(root.iterdir()):
        if directory.is_dir() and re.fullmatch(r"\d+-(stock|candidate)", directory.name):
            if (directory / "failure.json").exists():
                failures.append(json.loads((directory / "failure.json").read_text()))
                continue
            reports.append(audit(directory))
            if directory.name.endswith("-stock"):
                candidate = directory.with_name(directory.name.replace("-stock", "-candidate"))
                if candidate.exists() and not (candidate / "failure.json").exists():
                    comparisons[directory.name.split("-")[0]] = compare(directory, candidate)
    assert reports or failures, "No benchmark outputs found"
    result = {"note": "Synthetic inputs: finite outputs and repeatability are not an accuracy assessment.",
              "runs": reports, "failures": failures, "stock_vs_candidate_call2": comparisons}
    (root / "output-audit.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"runs_checked": len(reports), "all_repeat": all(
        r["all_outputs_repeat_after_header_normalization"] for r in reports),
        "comparisons": comparisons}, indent=2))
