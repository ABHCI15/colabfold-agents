# OpenBind-0 DockQ checks for C338–C341

[C338–C340 and stock scores](ob0-dockq-c338-c340.csv) · [C341 scores](ob0-dockq-c341.csv) · [Compare warm times](ob0-toma-comparison.csv) · [Read the criteria](../CHALLENGE.md#how-to-read-the-two-scores)

**The 8-bit settings of C340 and C341 clear the mean DockQ criterion on these targets.** The lower bound for the share of acceptable interfaces is still below −2 percentage points. These results cover runs with token merging off. The 16-bit and ToMA runs need their own comparisons.

## Change from December 8 stock

The intervals below are paired 95% confidence intervals. A positive change favors the candidate. Each row compares the same 132 interfaces across 85 targets and six seeds.

| 8-bit setting | Mean DockQ change | 95% interval | Acceptable share change | 95% interval, points |
|---|---:|---:|---:|---:|
| [C338](https://github.com/sokrypton/colabfold-cuda/commit/db395fe161816443d264b41c33e1cc0b95690ade) | −0.01799 | −0.03174 to −0.00580 | −0.51 pp | −2.85 to +1.77 |
| [C339](https://github.com/sokrypton/colabfold-cuda/commit/eb4dd7775c1c2abffcbb19d1370d5aaf7bdb5410) | −0.00825 | −0.02264 to +0.00579 | −0.63 pp | −3.65 to +2.80 |
| [C340](https://github.com/sokrypton/colabfold-cuda/commit/09bc0a5e076c46caa84e01bfad40542d6485b567) | −0.00157 | −0.01433 to +0.01154 | +0.38 pp | −2.26 to +3.81 |
| [C341](https://github.com/sokrypton/colabfold-cuda/commit/24f9759d5b273ff00e041b519418ae3a0849a0cb) | −0.00136 | −0.01438 to +0.01194 | +0.51 pp | −2.17 to +3.91 |

C339 removed three early diffusion rounding shifts. C340 also kept queries and keys in 16-bit during part of diffusion. C341 keeps the same time window and narrows it from six blocks to two. C341 minus C340 is +0.00017 DockQ (95% interval −0.00157 to +0.00201). Comparing [C340 directly with C339](https://github.com/sokrypton/colabfold-agents/issues/8#issuecomment-8162389871) gives +0.00701 DockQ (95% interval +0.00275 to +0.01133). That comparison includes 810 observations on 86 targets because both candidates scored one more target than stock.

## What the rows represent

WARP screened the 88 interface targets in the [FoldBench kit](https://github.com/sokrypton/colabfold-agents-foldbench/tree/f2bf13ce0fa9714649f9cf19d6c4bcddc56a549a). All runs used 10 recycles, 200 diffusion steps and five samples for each of seeds 50–55. The model ranking selected a single sample for each target, seed and build. Every interface of that prediction uses the selected sample, even if one of the other four would score better. Sample indices start at zero.

The stock column uses the [published reference](https://github.com/sokrypton/colabfold-agents-foldbench/tree/f2bf13ce0fa9714649f9cf19d6c4bcddc56a549a/reference) for [28175e1d](https://github.com/sokrypton/colabfold-cuda/commit/28175e1d780f023daffaee7b6ae2b880ef017560), default 16-bit on H100 SXM. WARP ran equivalent candidate settings on GH200 in 8-bit with `--approx=2`. The column names identify the corresponding changes on the timed branch. The timing chart uses separate H100 SXM runs. The hardware differs across the two accuracy arms, and these targets and seeds have informed tuning. Treat this as a development check. Use fresh seeds and the same GPU type for an independent test.

The corrected [FoldBench reader](https://github.com/sokrypton/colabfold-agents-foldbench/commit/be702b6fbcd42b7bf31e5b47e4198cfd9b40b31b) matches the **reference** chain pair when reading OpenStructure results. We used that lookup for all five columns. The CSV files preserve the reference chain names, including suffixes. The `scorer` column in the first file identifies OpenStructure or DockQ v2.

| Coverage | Interface and seed rows | Treatment |
|---|---:|---|
| `paired` | 792 | All five columns scored. Use these for comparisons with stock. |
| `candidate_only` | 18 | Stock did not fold 8x5v. Include its three interfaces only when comparing two candidates. |
| `unscored` | 24 | No DockQ for 7uyn A–B and A–C or 8f60 A–C and B–C. Keep sample indices and leave scores blank. |

That accounts for all 139 requested DockQ interfaces across six seeds. The separate protein–ligand metric is outside DockQ. Every stock-scored pair has a candidate score. For other data, use [the kit’s comparison tool](https://github.com/sokrypton/colabfold-agents-foldbench/blob/f2bf13ce0fa9714649f9cf19d6c4bcddc56a549a/compare.py). It also handles missing candidate scores.

## Reproduce the estimates

**To compare the original run folders**, download [the 88 requested IDs](ob0-dockq-c338-c341-targets.txt) and add `--subset=ob0-dockq-c338-c341-targets.txt` to the kit’s `compare.py` command, adjusting the path as needed. Keep the full requested list in each `run.json`, including failed targets. The 150-target stock folders and 88-target candidate folders have different scopes. [Kit 69b8fde](https://github.com/sokrypton/colabfold-agents-foldbench/commit/69b8fde8825e7d89fa8ba16f299d22e9b3286829) reproduces all eight estimates and intervals below when both sides use the same 88 IDs. The standalone calculation below uses the published CSVs directly.

Run this from the repository root with Python and NumPy. It checks row uniqueness and counts, then resamples whole targets 20,000 times. Each draw keeps all seeds and interfaces of a target together. Each matched interface and seed contributes equally to the mean. The share counts DockQ ≥ 0.23 and is expressed in percentage points.

```python
import csv
from collections import Counter
import numpy as np

with open("benchmarks/ob0-dockq-c338-c340.csv", newline="") as stream:
    rows = list(csv.DictReader(stream))
def key(r):
    return r["target"], r["chain_1"], r["chain_2"], int(r["seed"])

with open("benchmarks/ob0-dockq-c341.csv", newline="") as stream:
    extra = list(csv.DictReader(stream))
by_key = {key(r): r for r in extra}
keys = [key(r) for r in rows]
assert len(by_key) == len(extra) and set(by_key) == set(keys)
for r in rows:
    r.update(by_key[key(r)])
assert len(keys) == len(set(keys)) == 834
assert Counter(r["coverage"] for r in rows) == {
    "paired": 792, "candidate_only": 18, "unscored": 24
}
assert all({k[3] for k in keys if k[:3] == pair} == set(range(50, 56))
           for pair in {k[:3] for k in keys})
for ref, test in [("stock", "C338"), ("stock", "C339"), ("stock", "C340"),
                  ("C338", "C339"), ("C339", "C340"), ("C338", "C340"),
                  ("stock", "C341"), ("C340", "C341")]:
    paired = [r for r in rows if r[ref] and r[test]]
    assert len(paired) == sum(bool(r[ref]) for r in rows)
    targets = sorted({r["target"] for r in paired})
    totals = np.zeros((len(targets), 3))
    for r in paired:
        a, b = float(r[ref]), float(r[test])
        change = 100 * (int(b >= 0.23) - int(a >= 0.23))
        totals[targets.index(r["target"])] += [1, b - a, change]
    n = len(targets)
    rng = np.random.default_rng(0)
    draws = np.vstack([totals[rng.integers(n, size=(1000, n))].sum(axis=1)
                       for _ in range(20)])
    point = totals.sum(axis=0)[1:] / len(paired)
    low, high = np.percentile(draws[:, 1:] / draws[:, :1], [2.5, 97.5], axis=0)
    print(f"{test} minus {ref} ({n} targets, {len(paired)} pairs)")
    for i, name in enumerate(("DockQ", "share in points")):
        print(f"  {name} {point[i]:+.5f} [{low[i]:+.5f}, {high[i]:+.5f}]")
```

The CSV files contain the scores needed to recompute the intervals. To audit how structures are scored, see the [FoldBench evaluation tools and source credits](https://github.com/sokrypton/colabfold-agents-foldbench#sources-and-licences).
