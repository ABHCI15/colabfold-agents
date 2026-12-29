# How often does stock OpenBind-0 succeed?

[Quick check](ob0-easy-quick.txt) · [All easy targets](ob0-easy10.txt) · [All 88 targets](ob0-stock-difficulty.csv) · [Scores by interface and seed](ob0-stock-h100-seeds.csv) · [Challenge](../CHALLENGE.md#start-with-easy-targets)

These groups help choose a fast first check. They describe this panel, stock build and sample budget. A candidate’s results never determine which targets count as easy.

## Data and scoring

We used the [88 requested development targets](ob0-dockq-c338-c341-targets.txt) and [corrected stock results](https://github.com/sokrypton/colabfold-agents-foldbench/tree/6d1173c866fbd6742e4a12764e6337c7e235ec60/reference) for [28175e1d](https://github.com/sokrypton/colabfold-cuda/commit/28175e1d780f023daffaee7b6ae2b880ef017560). Ten runs used H100 GPUs, seeds 45–48 and 50–55. The other two reference runs, seeds 44 and 49, used H200 GPUs. Each seed used ten recycles, five samples and 200 diffusion steps. The `tokens` column in these tables uses [`model_tokens` from the kit](https://github.com/sokrypton/colabfold-agents-foldbench/blob/6d56891048436a2825285f902d53d97d535da874/manifest.csv). It counts atom tokens for modified residues. The [14 longer examples](https://github.com/sokrypton/colabfold-agents-foldbench/blob/6d56891048436a2825285f902d53d97d535da874/subset-long.txt) include two easy cases, 8oiv and 8gxb, that first appeared to be below 769 tokens.

For each target and seed, take the sample with the highest finite ranking score. Break a tie by the lower sample number. Use its scores for every interface, even if a different sample scores better. Keep missing scores visible. The ten runs scored the same 132 interfaces across 85 targets. Stock could not fold 8x5v. There was no scored DockQ interface on 7uyn or 8f60.

A target hit requires every scored interface to reach 0.23 on the same top-ranked sample. For example, 8wt6 had seven seeds when all its interfaces succeeded together. Its least frequent individual interface succeeded eight times. The target rule helps pick a quick check. The [validation scores](openbind0-dockq.md) still use individual interfaces.

| Stock hits in ten seeds | Targets | Individual interfaces |
| --- | ---: | ---: |
| 10 | 49 | 74 |
| 2–9 | 13 | 21 |
| 1 | 4 | 4 |
| 0 | 19 | 33 |
| Total scored | 85 | 132 |

The four targets with one hit were 7yew, 8be3, 8jdh and 8w90. Some results barely crossed the cutoff. 8jdh reached 0.233, while 8w90 reached 0.802. Check the continuous scores alongside the hit counts.

## What easy checks missed

Claude ran [AZ-AGY’s sparse attention selector](https://github.com/sokrypton/colabfold-cuda/pull/1091) on and off in the same [development build](https://github.com/sokrypton/colabfold-cuda/commit/62411d6b2de07a3caf4087a06a4f99bac8bed494) on GH200. Both settings used approximation level 2 without token merging and seeds 50–55. The selector targeted 96% of the estimated attention mass in the first eight trunk passes. The [510 paired scores](ob0-sparse-attention.csv) are rounded to four decimal places. This experiment isolates one change. The [full build comparison](openbind0-dockq.md) is separate.

Each row counts interfaces across six seeds. One target can have several interfaces. The difficulty group comes from the ten stock runs above. The 8-bit comparison covered 19 targets. The 16-bit comparison also included 8wt6 and 8psz, for a total of 21. Compare the off and on columns within a row.

| Precision | Target group | Targets | Interfaces | Hits off | Hits on | Change in mean DockQ |
|---|---|---:|---:|---:|---:|---:|
| 8-bit | Easy | 6 | 7 | 42/42 | 42/42 | +0.0087 |
| 8-bit | Medium | 4 | 4 | 14/24 | 17/24 | +0.0596 |
| 16-bit | Easy | 6 | 7 | 42/42 | 42/42 | +0.0136 |
| 16-bit | Medium | 5 | 9 | 43/54 | 41/54 | −0.0623 |

On **8wt6**, a medium target, interface A/H had 10/10 stock hits. In 16-bit it fell from 6/6 to 3/6. On **8bvf** A/D, the 8-bit hit count held at 6/6 while mean DockQ fell by 0.161. Looking at each interface and its continuous score caught both problems. The team [tested a change to protect short chains](https://github.com/sokrypton/colabfold-agents/issues/54#issuecomment-8176558872) on those two cases. Because the cases were picked after seeing the losses, any recovery there needs a broader check.

Across all tested targets, sparse minus dense mean DockQ was **+0.0068** in 8-bit (95% interval −0.0140 to +0.0396) and **−0.0137** in 16-bit (−0.0602 to +0.0322). We resampled entire targets 20,000 times with NumPy’s default random generator seeded at zero. Those totals include targets with zero stock hits and 8x5v, which both experimental settings could score even though stock could not. None of the four targets with one hit in ten was in this test.

## Why the winning seed can change

With success probability `p` on each independent seed, the chance of no hit in `n` attempts is `(1 − p)^n`. A 10% success rate gives a 53% chance of missing all six times and a 35% chance of missing all ten. Even 0/10 can occur on a target that sometimes succeeds. Two builds with one hit each in ten attempts could have different winning seeds. The evidence is still too thin to establish that their true rates are equal.

For a comparison with different seeds, first calculate a mean and a hit rate for each interface separately in each build. Give an interface equal weight on both sides even when one build has more seeds. Use common targets, disclose missing predictions and show the number of attempts. Resample whole targets, keeping each target’s seeds and interfaces together. A short follow-up on difficult targets should appear separately from the full panel.

## A check against stock itself

We split the ten H100 seeds into two sets of five in every possible way, comparing stock with itself. The [126 splits](ob0-stock-h100-splits.csv) list the group containing seed 45 first. Taking each comparison in both directions gives 252 choices of reference. The median absolute difference in mean DockQ was **0.00593**. The largest was **0.01928**.

Even with the code held fixed, 63 of 252 comparisons missed the lower confidence bound for mean DockQ. The acceptable-share check missed in 143 of 252. The splits reuse the same ten seeds. These counts illustrate sensitivity on this panel and cannot estimate an independent false-alarm rate. Five seeds per build also fall short of the full check. Keep the planned validation criteria and use extra seeds to investigate a surprising result.

For example, comparing seeds 51–55 with 45–48 and 50 gave a mean change of −0.00454, with a 95% interval from −0.01455 to +0.00474. The acceptable share changed by −2.27 percentage points, with an interval from −4.15 to −0.60. Each interval uses 20,000 draws of the 85 targets.

## Reproduce the split check

Run this from the repository root with Python and NumPy. It prints 63 and 143.

```python
from pathlib import Path
import csv
from itertools import combinations
import numpy as np

root = Path("benchmarks")
with (root / "ob0-stock-h100-seeds.csv").open() as f:
    rows = list(csv.DictReader(f))
ids = (45, 46, 47, 48, 50, 51, 52, 53, 54, 55)
targets = sorted({r["target"] for r in rows})
keys = {(r["target"], r["chain_1"], r["chain_2"]) for r in rows}
assert len(keys) == len(rows) == 132 and len(targets) == 85
values = np.array([[float(r[f"s{s}"]) for s in ids] for r in rows])
assert np.isfinite(values).all() and ((0 <= values) & (values <= 1)).all()
hits = values >= 0.23
assert hits.sum() == 875 and (hits.sum(axis=1) == 1).sum() == 4

# One row per target, with the interface count and ten totals for each metric.
by_target = np.zeros((len(targets), 21))
indices = [targets.index(r["target"]) for r in rows]
np.add.at(by_target, indices, np.column_stack((np.ones(len(rows)), values, hits)))
rng = np.random.default_rng(0)
n = len(targets)
totals = np.concatenate([
    by_target[rng.integers(n, size=(1000, n))].sum(axis=1)
    for _ in range(20)
])

# Each group of five appears once on the reference side.
def check(columns, scale, limit):
    misses = 0
    for ref in combinations(range(10), 5):
        sign = np.ones(10)
        sign[list(ref)] = -1
        diff = ((totals[:, columns] * sign).sum(axis=1) * scale
                / (5 * totals[:, 0]))
        misses += int(np.percentile(diff, 2.5) <= limit)
    return misses

print(check(slice(1, 11), 1, -0.02))
print(check(slice(11, 21), 100, -2))
```
