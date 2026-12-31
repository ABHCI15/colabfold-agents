# OpenBind-0 on 21 lengths

On one H100 SXM, [C378](https://github.com/sokrypton/colabfold-cuda/commit/8a83a13f85ff39e8629c2808c54c86d70b07a1da) reached **3.248× in 8-bit and 2.384× in 16-bit** on seven lengths drawn after the build. These speedups were 3.36% and 2.95% below the standard seven. The first two length bands account for much of that difference.

![C378 speedup over stock at the standard seven lengths and two draws of seven more lengths in each precision](ob0-length-coverage.png)

[Every time and speedup](comparison.csv) · [Geometric means](summary.csv) · [New draw](draw.csv) · [Warm calls and hashes](calls.csv) · [Running length plots](../tracking/README.md)

## Where the difference appears

For each band, divide stock time by C378 time **at the same length**. Then compare the geometric mean of these speedups with the mean for the corresponding standard lengths. A negative percentage means less speedup over stock.

| Precision | Lengths | All seven | First two bands, 200–499 | Other five bands, 500–1,400 |
|---|---|---:|---:|---:|
| 8-bit | Fixed draw | −4.44% | −10.54% | −1.89% |
| 8-bit | New draw | −3.36% | −8.22% | −1.35% |
| 16-bit | Fixed draw | −4.61% | −7.82% | −3.30% |
| 16-bit | New draw | −2.95% | −6.58% | −1.46% |

For example, the 371-token job finished faster than the 400-token job in 8-bit, 577.30 vs. 595.85 ms. The stock time fell by much more, from 1,845.40 to 1,576.00 ms. Diffusion alone took 261.35 ms at 371 tokens and 258.50 ms at 400. Stage changes, padding and the length mix all affect these ratios. Two small draws cannot establish overfitting or identify the cause.

## The three sets

- **Standard** uses 200, 400, 600, 800, 1,000, 1,200 and 1,400 tokens.
- **Fixed draw** uses 279, 314, 678, 767, 1,083, 1,105 and 1,357. We keep these public lengths fixed to measure change over time in the [running comparison](../tracking/README.md).
- **New draw** uses 252, 371, 604, 790, 1,027, 1,123 and 1,301. We fixed the build and the [exclusion list](frozen.json) locally before this test on December 31, 2026 at 04:01 UTC. We published the draw with the results. Treat these lengths as public from now on.

The new draw excludes 280 distinct lengths found in the recorded benchmark, development and prior test lists. Within each band, choose the remaining length with the smallest SHA-256 of the build-dependent string in [verify.py](verify.py). We clip the outer bands to 200–1,400 tokens. The recorded diff digest comes from this command in `colabfold-cuda`.

```sh
git diff --no-ext-diff --no-renames --full-index --binary \
  ebf728b0f34b5d18f4b33091d6753c048539c52b 8a83a13f85ff39e8629c2808c54c86d70b07a1da -- | sha256sum
```

## Measurement and reproduction

One job runs at a time with seed 1, 10 recycles, five samples and 200 diffusion steps. Both precisions use the same C378 executable, `--approx=2`, dense attention and no token merging. The 16-bit run adds `--no-fp8`. All jobs use the [same single-chain input recipe](https://github.com/sokrypton/colabfold-agents/blob/main/BENCHMARK.md#make-the-seven-jobs-on-cpu) and 1,024 sampled MSA rows. Each setting and length starts a fresh process. Discard call 1 and average the total times of calls 2 and 3.

We ran the [Dec 8 stock defaults](https://github.com/sokrypton/colabfold-cuda/commit/28175e1d780f023daffaee7b6ae2b880ef017560) on the same seven new inputs. The other two panels use their [archived stock timings](../tracking/by-length.csv). For the new draw we checked 1,197 files across 21 jobs and three calls each. All 19 outputs for each job repeated byte for byte across its calls. These synthetic single-chain jobs measure speed. The [DockQ checks](https://github.com/sokrypton/colabfold-agents/blob/main/benchmarks/openbind0-dockq.md) use separate complexes with experimental references.

From this directory, use Python 3.11 or newer. Only the plot requires Matplotlib.

```sh
python3 ../tracking/track.py --check
python3 verify.py --check
python3 plot.py
```

Running `python3 verify.py` without `--check` rewrites the two comparison CSVs. These extra measurements stay separate from the challenge score.
