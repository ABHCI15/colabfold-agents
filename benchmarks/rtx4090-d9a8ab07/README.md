# RTX 4090: `faster` at d9a8ab07

Provisional measurements by **lucl13**, December 28, 2026. This report measures
the repository's existing optimizations; it does not attribute their speedup to
a new kernel from this contributor.

A separate [ABBA experiment of the existing fused contact-map option](contact-map/README.md)
found no useful speed improvement at 400 or 1,000 tokens. It is excluded from
the scores and card entries below.

## OpenBind-0 Bench7

Both builds completed all seven lengths on the same RTX 4090. The geometric
mean of stock/defaults divided by `faster`/defaults is **1.510428×**.

| Tokens | Stock warm ms | `faster` warm ms | Speedup |
|---:|---:|---:|---:|
| 200 | 1,338.90 | 888.55 | 1.5068× |
| 400 | 3,613.75 | 2,347.40 | 1.5395× |
| 600 | 7,290.50 | 4,837.55 | 1.5071× |
| 800 | 12,040.70 | 8,244.85 | 1.4604× |
| 1,000 | 20,074.75 | 12,703.80 | 1.5802× |
| 1,200 | 28,810.95 | 18,888.90 | 1.5253× |
| 1,400 | 37,945.35 | 26,035.40 | 1.4575× |

[Scoring CSV](bench7.csv) · [Individual calls](calls.csv) ·
[Run summaries](runs.jsonl) · [Builds, inputs and commands](provenance.json) ·
[Output checks](output-audits.json) · [Output hashes](output-checksums.sha256) ·
[Raw fold logs](logs) · [Output audit script](audit_outputs.py)

This is one sweep in stock → candidate order, with a fresh process for each
length and build. Each process makes three sequential calls. Call 1 warms the
process; the table averages calls 2 and 3. No `--profile` or `--stages` flag was
used in timed runs. An earlier 200-token setup check gave 1.504612× and is not
included in this score.

Use the [scoring command](../../BENCHMARK.md#check-the-score) with `bench7.csv`
to reproduce the geometric mean. Do not divide sums of times across lengths.

## Chai-1 and OpenDDE

These two models had no RTX 4090 entry in the published card table when this
measurement began. Both builds completed 400 and 1,000 tokens, with the same
three-call protocol. Stock uses defaults; the candidate explicitly receives
`--fp8`, with no approximation flag. These are two-length results, not Bench7
scores.

| Model | Tokens | Stock warm ms | Candidate warm ms | Speedup | Stock peak MiB | Candidate peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| Chai-1 | 400 | 6,199.25 | 5,184.05 | 1.1958× | 9,058 | 7,870 |
| Chai-1 | 1,000 | 44,359.25 | 34,725.45 | 1.2774× | 16,252 | 13,798 |
| OpenDDE | 400 | 13,906.45 | 10,146.15 | 1.3706× | 11,466 | 9,718 |
| OpenDDE | 1,000 | 92,899.90 | 63,924.70 | 1.4533× | 23,654 | 23,698 |

The two-length geometric means are **1.235956×** for Chai-1 and **1.411337×**
for OpenDDE. Chai-1 uses `--recycles=11` (11 passes) and its ESM2 bundle;
OpenDDE uses `--recycles=10` (11 passes). Both use seed 1, 200 steps and five
samples. Chai-1's logs report 1,024 MSA rows; OpenDDE's report 1,025. These
depths differ from the deeper alignments used for some other cards in the
combined table, so compare each model with its own stock runs here.

The prepared inputs are generated from the same tiled Bench7 job recipe, with
the family changed for each model. They are identical between builds within
each comparison; their hashes are recorded separately from the published
OpenBind-0 checksums. Each model uses one shared weight bundle on both builds.
OpenDDE uses its current bundle with the additional DNA feature rows; this
protein-only comparison does not validate the DNA path. Exact bundle revisions
and the ESM2 source are in the provenance records.

All Chai-1 outputs repeat exactly within each build after filename-header
normalization. OpenDDE has one exception: at 1,000 tokens, the candidate's cold
call differs from its warm calls. Calls 2 and 3 match exactly, and sample 1 wins
all three rankings. Cold versus warm, the five samples' aligned CA RMSDs range
from 0.019 to 0.041 Å; unaligned all-atom RMS ranges from 0.034 to 0.124 Å,
with a maximum atom displacement of 0.270 Å and maximum pLDDT change of 0.12.
[A follow-up investigation](opendde-repeatability/README.md) reproduces the
exception and isolates it to memory-dependent row batching in the final
structural-refiner attention step. It includes a diagnostic intervention and
reproduction tools; it does not establish a general production fix or accuracy.
[Per-sample values](opendde-repeat-check.json) and
[the complete audit](output-audits.json) preserve the original exception.

## Environment and workload

- One NVIDIA GeForce RTX 4090, 24,564 MiB, 450 W power limit. The second installed
  GPU was idle and was not used for these folds.
- NVIDIA driver 595.112.07; CUDA compiler 12.8.93; CUDA runtime/CUPTI 12.8.90;
  cuBLAS 12.8.4.1; GCC 13.3.0. Both builds target `sm_89`.
- Stock CUDA commit `28175e1d780f023daffaee7b6ae2b880ef017560`, cpp
  `0356327bb18325f7c4403c9d7d4f65bb9b63bbb0`.
- Candidate CUDA commit `d9a8ab076d102e2d5558094f9987ca0b2e927a4f`, cpp
  `4bc4254b866c7856ce27d746a9377a29dfc9a2d4`.
- Standard `bash build.sh af3`, with an isolated CUDA 12.8 toolkit selected by
  `--cuda-home` and its library directory by `--rpath`. No test defines.
- OpenBind-0 weights at revision `98f787eacd6e49cdba88e044622773a8702f03fe`.
  Both binaries read the same bundle and prepared inputs.
- All 28 OpenBind-0 input hashes match [the published checksums](../bench7-inputs.sha256).
  Inputs use the [Bench7 recipe](../../BENCHMARK.md): one synthetic protein chain,
  no templates, 1,024 MSA rows drawn from the 1,025-row pool, preparation seed 1.
- Explicit fold settings: `--family=openbind0 --recycles=10 --steps=200
  --samples=5 --seed=1`. The logs confirm 11 trunk passes and 200 steps × 5 samples.
- Neither build received precision or approximation flags for Bench7. FP8 is
  allowed by default on Ada. This is a defaults comparison, not a matched
  16-bit comparison or a WARP `--approx=2` score.

The command records use `$BENCH_ROOT` for the experiment directory and
`$CUDA_SOURCE` for the candidate checkout. Paths in public logs use the same
substitutions. Executable SHA-256 hashes identify the binaries actually timed.

The audit script takes a results directory with `<tokens>-stock` and
`<tokens>-candidate` subdirectories containing the outputs from its three calls.
Run it with Python and NumPy after reproducing the commands; it writes
`output-audit.json`. Raw prediction files and weights are not committed here.

## Interpretation

All 210 sample structures have finite coordinates and confidence values, and
the selected top structure matches its ranking. All 798 output files repeat
across the three calls within each build after the header normalization below.

The builds do **not** produce the same predictions. These are the ranges across
the five samples of call 2; each CA RMSD uses a separate Kabsch fit for chain A.
The pLDDT difference is candidate minus stock, averaged over the chain's CAs.

| Tokens | CA RMSD range, Å | Mean CA pLDDT difference range | Stock peak MiB | Candidate peak MiB |
|---:|---:|---:|---:|---:|
| 200 | 0.058–0.108 | −0.689 to −0.568 | 4,176 | 4,452 |
| 400 | 0.339–9.448 | −0.585 to −0.472 | 5,160 | 5,672 |
| 600 | 0.638–3.888 | −0.018 to +0.049 | 6,292 | 6,306 |
| 800 | 0.940–17.318 | −0.692 to −0.137 | 7,412 | 6,854 |
| 1,000 | 1.108–20.937 | −0.956 to +0.986 | 8,672 | 7,808 |
| 1,200 | 0.325–2.309 | −3.489 to −3.358 | 10,666 | 9,752 |
| 1,400 | 0.086–0.411 | −0.648 to −0.475 | 12,586 | 12,000 |

Synthetic timings do not establish prediction accuracy. The output audit checks
every requested sample for finite coordinates and confidence values, verifies
the top-ranked structure, compares repeated calls, and reports per-chain CA
RMSD and pLDDT changes between builds. It does not replace FoldBench or a
matched-seed accuracy assessment.

Repeatability comparisons normalize only the requested basename in mmCIF's
`data_` and `_entry.id` headers. Stock uses an unquoted `_entry.id`; this newer
candidate quotes it. Coordinates and confidence values are not normalized.

GPU memory was sampled with `nvidia-smi` every 100 ms over each whole process.
The `*-gpu-samples.csv` files beside the logs have columns: timestamp, memory
used (MiB), GPU utilization (%), power draw (W), and SM clock (MHz).
The recorded peak is whole-device memory use, including CUDA context overhead;
sampling can miss short-lived allocations. No `--memory` reservation was used.
Stock does not expose the candidate's retry marker, so absence of a stock
marker is not evidence that it never retried.
