"""Build a separate speed series for two-tier diffusion ToMA on the sparse trunk."""
import csv
import math
import re
from collections import defaultdict
from pathlib import Path
from statistics import geometric_mean

FILE = "ob0-diffusion-toma.csv"
LENGTHS = tuple(str(i) for i in range(200, 1401, 200))
# Recipe documented with the sweep. Plain --toma and the retired series use different controls.
RECIPE = "sparse-r2t2-atom-off"
IDENTITY = ("sha", "commit_time_utc", "binary_sha256", "level")


def read(path):
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError(f"Missing or duplicate columns in {path.name}")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"Malformed row in {path.name} at line {reader.line_num}")
            yield row


def cell(row):
    return row["commit"], row["precision_bits"], row["tokens"]


def ms(row, name):
    value = float(row[name])
    if value <= 0 or not math.isfinite(value):
        raise ValueError(f"Invalid {name} for {cell(row)}")
    return value


def diffusion_toma(benchmarks, pairs):
    """Recompute every point from a complete sweep paired with its unmerged control."""
    path = Path(benchmarks) / FILE
    if not path.is_file():
        return []
    rows = list(read(path))
    if not rows:
        raise ValueError(f"Empty {FILE}")
    groups = defaultdict(dict)
    for row in rows:
        commit, bits, size = cell(row)
        key = commit, bits
        if bits not in ("8", "16") or size not in LENGTHS or size in groups[key]:
            raise ValueError(f"Invalid or duplicate diffusion ToMA cell {cell(row)}")
        groups[key][size] = row

    controls = {}
    for row in read(path.with_name("ob0-toma-timings.csv")):
        key = cell(row)
        if row["track"] != "notoma" or key[:2] not in groups:
            continue
        if key in controls:
            raise ValueError(f"Duplicate sparse control {key}")
        controls[key] = row

    points = []
    seen_logs = set()
    sparse_logs = {row["log_sha256"] for row in controls.values()}
    for (commit, bits), sizes in groups.items():
        pair = pairs.get((commit, bits))
        if pair is None or set(sizes) != set(LENGTHS):
            raise ValueError(f"Missing comparison or incomplete ToMA sweep for {commit} {bits}-bit")
        ratios, sparse = [], []
        for size in LENGTHS:
            row = sizes[size]
            key = cell(row)
            ref = controls.get(key)
            if ref is None or any(row[k] != ref[k] or row[k] != pair[k] for k in IDENTITY):
                raise ValueError(f"Unpaired build for {key}")
            if (row["recipe"] != RECIPE or row["level"] != "2"
                    or [row[k] for k in ("recycles", "samples", "steps")] != ["10", "5", "200"]
                    or row["device"] != "H100 SXM" or row["reference"] != "28175e1d"
                    or row["job_sha256"] != ref["job_sha256"]
                    or not all(re.fullmatch(r"[a-f0-9]{64}", row[k]) for k in ("job_sha256", "binary_sha256", "log_sha256"))):
                raise ValueError(f"Unexpected ToMA inputs for {key}")
            if row["log_sha256"] in sparse_logs or row["log_sha256"] in seen_logs:
                raise ValueError(f"Reused log for {key}")
            seen_logs.add(row["log_sha256"])
            stock = ms(ref, "stock_ms")
            for arm, values in ((row, ratios), (ref, sparse)):
                if arm["warm_pdb_match"] != "yes" or arm["redos"] != "0":
                    raise ValueError(f"Unstable calls or retries for {key}")
                ms(arm, "call_1_ms")  # First call is cold.
                warm = (ms(arm, "call_2_ms") + ms(arm, "call_3_ms")) / 2
                if abs(warm - ms(arm, "warm_ms")) > 1e-6 or ms(arm, "stock_ms") != stock:
                    raise ValueError(f"Warm or stock time mismatch for {key}")
                if not math.isclose(ms(arm, "speedup"), stock / warm, rel_tol=0, abs_tol=1e-8):
                    raise ValueError(f"Speedup mismatch for {key}")
                values.append(stock / warm)
        if not math.isclose(geometric_mean(sparse), float(pair["sparse_geomean"]), rel_tol=0, abs_tol=1e-8):
            raise ValueError(f"Sparse control summary mismatch for {commit} {bits}-bit")
        score = geometric_mean(ratios)
        if not math.isfinite(score) or score <= 0:
            raise ValueError(f"Invalid speedup for {commit} {bits}-bit")
        points.append(dict(name=commit, commit=pair["sha"][:8], time=pair["commit_time_utc"],
                           precision=bits + "-bit", speedup=score))
    return sorted(points, key=lambda p: (p["time"], int(p["precision"][:-4])))
