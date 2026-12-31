"""Rebuild the C378 held-out draw and compare it with the two fixed panels."""
import argparse
import csv
from datetime import datetime
from decimal import Decimal
import hashlib
import io
import json
from pathlib import Path
import re
from statistics import geometric_mean

BASE = Path(__file__).resolve().parent
N = tuple(range(200, 1401, 200))
PANELS = ("standard", "random", "holdout")
BITS = (8, 16)


def require(test, error):
    if not test:
        raise ValueError(error)


def read(name):
    with (BASE / name).open(encoding="utf-8", newline="") as fp:
        reader = csv.DictReader(fp, strict=True)
        require(len(set(reader.fieldnames)) == len(reader.fieldnames), "Duplicate column")
        for r in reader:
            require(None not in r and None not in r.values(), "Missing or extra fields")
            yield r


def record(name, rows, check):
    out = io.StringIO()
    w = csv.DictWriter(out, list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    data = out.getvalue().encode("utf-8")
    if check:
        require((BASE / name).read_bytes() == data, f"Rebuild {name}")
    else:
        (BASE / name).write_bytes(data)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_draw():
    data = (BASE / "frozen.json").read_bytes()
    require(digest(data) == "adf768fbdc2ada3587d34979ef9a0a06f3a8e465ffedc29e7799f5b4613a667d",
            "The frozen input list or build changed")
    spec = json.loads(data)
    unfit = {int(n) for n in spec["excluded"]}
    require(len(unfit) == 280, "Changed exclusion count")
    salt = f"ob0-transfer-v1/{spec['diff_sha256']}/{spec['binary_sha256']}/"
    require(digest((BASE / "draw.csv").read_bytes()) ==
            "69072ddcc99fd1c2a590775593e6d65c7568bdb09633e24e21e82491145a3f38", "Changed draw")
    jobs = {}
    for center, row in zip(N, read("draw.csv"), strict=True):
        lo, hi = max(200, center-100), min(1400, center+99)
        candidates = [(digest((salt + str(n)).encode("ascii")), n)
                      for n in range(lo, hi+1) if n not in unfit]
        best, n = min(candidates)
        actual = [int(row[key]) for key in ("center", "low", "high", "eligible", "tokens", "tile64_tail")]
        require(actual == [center, lo, hi, len(candidates), n, (n-1) % 64+1] and
                row["rank_sha256"] == best, f"Wrong draw for band {center}")
        jobs[n] = row["job_sha256"]
    return spec, jobs


def held_out(spec, jobs):
    calls = {}
    logs = set()
    for r in read("calls.csv"):
        n = int(r["tokens"])
        bits = r["precision_bits"]
        stock = bits == "default"
        require(bits in ("default", "8", "16") and n in jobs and (bits, n) not in calls,
                "Invalid setting or duplicate measurement")
        require(r["job_sha256"] == jobs[n] and r["panel"] == "holdout", "Wrong input")
        require(r["release"] == ("stock" if stock else "C378") and
                r["sha"] == spec["stock" if stock else "candidate"] and
                r["binary_sha256"] == spec["stock_binary_sha256" if stock else "binary_sha256"],
                "Wrong revision or executable")
        require(datetime.fromisoformat(r["measured_utc"]) > datetime.fromisoformat(spec["frozen_utc"]),
                "Run predates the draw")
        require(r["setting"] == ("default" if stock else "dense") and r["level"] == ("0" if stock else "2"),
                "Wrong approximation or precision")
        fields = ("seed", "recycles", "samples", "steps", "sampled_msa_rows", "identical_files_per_call")
        require(tuple(int(r[f]) for f in fields) == (1, 10, 5, 200, 1024, 19), "Changed workload or output count")
        for f in ("log_sha256", "ranked_pdb_sha256"):
            require(re.fullmatch("[0-9a-f]{64}", r[f]), "Bad output or log digest")
        require(r["log_sha256"] not in logs, "Duplicate log")
        logs.add(r["log_sha256"])
        cold, a, b, warm = [Decimal(r[k]) for k in ("call1_ms", "call2_ms", "call3_ms", "warm_ms")]
        require(all(t.is_finite() and t > 0 for t in (cold, a, b)) and (a + b) / 2 == warm,
                "Check the three call times")
        stages = [Decimal(r[f]) for f in ("trunk_ms", "diffusion_ms", "confidence_ms")]
        require(all(t.is_finite() and 0 < t < warm for t in stages) and sum(stages) <= warm + 1,
                "Invalid stage timing")
        calls[bits, n] = warm
    require(digest((BASE / "calls.csv").read_bytes()) ==
            "db680c19f4cf7c79b0004250bdf74b497af36e12509806ee216d7ad2b2a93c97",
            "The archived timings changed")
    require(len(calls) == 21, "Need stock and both precisions at all seven lengths")
    return {(bits, "holdout"): {n: (calls["default", n], calls[str(bits), n]) for n in jobs}
            for bits in BITS}


def compute():
    spec, jobs = verify_draw()
    panels = held_out(spec, jobs)
    for row in read("../tracking/by-length.csv"):
        if row["release"] != "C378" or row["panel"] == "long":
            continue
        bits, name, n = int(row["precision_bits"]), row["panel"], int(row["tokens"])
        group = panels.setdefault((bits, name), {})
        require(bits in BITS and name in PANELS[:2] and n not in group and n not in jobs
                and row["sha"] == spec["candidate"], "Unexpected reference input")
        group[n] = Decimal(row["stock_ms"]), Decimal(row["warm_ms"])
    detail, summary = [], []
    for bits in BITS:
        for name in PANELS:
            measures = panels[bits, name]
            ratios = []
            for center, n in zip(N, sorted(measures), strict=True):
                stock, warm = measures[n]
                require(center-100 <= n < center+100 and (name != "standard" or n == center)
                        and stock > 0 and warm > 0, "Band mismatch")
                ratios.append(float(stock / warm))
                detail.append(dict(panel=name, precision_bits=bits, center=center, tokens=n,
                                   stock_ms=stock, warm_ms=warm, speedup=f"{ratios[-1]:.9f}"))
            group = [geometric_mean(values) for values in (ratios, ratios[:2], ratios[2:])]
            if name == "standard":
                baseline = group
            gaps = [100 * (x / b - 1) for x, b in zip(group, baseline)]
            summary.append(dict(panel=name, precision_bits=bits, speedup=f"{group[0]:.9f}",
                                vs_standard_pct=f"{gaps[0]:.6f}",
                                first_two_vs_standard_pct=f"{gaps[1]:.6f}",
                                last_five_vs_standard_pct=f"{gaps[2]:.6f}"))
    return detail, summary


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true", help="Check both CSVs without writing")
    args = cli.parse_args()
    detail, summary = compute()
    record("comparison.csv", detail, args.check)
    record("summary.csv", summary, args.check)
    for r in summary:
        print(r["precision_bits"], r["panel"], r["speedup"], r["vs_standard_pct"])


if __name__ == "__main__":
    main()
