# OpenBind-0 with sparse attention and token merging

[WARP C351](https://github.com/sokrypton/colabfold-cuda/commit/52f2c2ede47b89fec5598a0c9b35d3c57df761a3) · 29 December 2026 · One H100 SXM

**With sparse attention kept on, token merging reduced warm runtime by 2.44% in 8-bit and 2.69% in 16-bit.** The mean improved at all seven lengths in each precision. The combined 16-bit run passed the 2.61× timing target. The [three-seed DockQ check](ob0-sparse-toma-dockq-c351.md) found that adding merging changed mean DockQ by −0.0393 in 8-bit and +0.0053 in 16-bit on 22 sparse inputs. On the 21 inputs with stock scores, both confidence intervals for the difference against stock cross −0.02. This is a historical experiment outside the challenge standings. We keep this experiment separate from both chart lines.

| Configuration | 8-bit speedup | 16-bit speedup |
|---|---:|---:|
| Main, sparse attention where eligible | 3.477× | 2.560× |
| Standard `--toma`, dense triangle attention | 3.387× | 2.519× |
| `AF3_FL_SP_MODE=2` with `--toma`, both optimizations | **3.564×** | **2.631×** |

## Why the standard merging run was slower

When WARP enabled sparse triangle attention in [C344](https://github.com/sokrypton/colabfold-cuda/commit/1b956bb43f9cd270d03e6bbef4970afdf793219a), it kept the [previous behavior of `--toma`](https://github.com/sokrypton/colabfold-cuda/blob/52f2c2ede47b89fec5598a0c9b35d3c57df761a3/af3/src/af3.cu#L992-L994). That flag alone runs the dense trunk. At 1,400 tokens in 16-bit, the dense trunk added 852 ms and token merging saved 163 ms in diffusion. The trunk cost outweighed the diffusion gain. Keeping sparse attention on brought total runtime down to 7,122.95 ms, 169 ms faster than main.

The combined run uses [mode 2](https://github.com/sokrypton/colabfold-cuda/blob/52f2c2ede47b89fec5598a0c9b35d3c57df761a3/af3/src/common.cuh#L470-L481) explicitly. The trace confirms sparse work at 800 through 1,400 tokens in both precisions. The three shorter inputs fall below the 769-token threshold. Gemini measured them separately with the same flags as the long inputs. All 18 top-ranked coordinate files on these short jobs matched the standard ToMA run.

## Warm time in milliseconds

Each row compares the same input and binary. The ToMA columns use dense triangle attention. The “both” columns retain sparse triangle attention on eligible inputs.

| Tokens | 8-bit main | 8-bit ToMA | 8-bit both | 16-bit main | 16-bit ToMA | 16-bit both |
|---:|---:|---:|---:|---:|---:|---:|
| 200 | 273.30 | 271.85 | 272.05 | 326.15 | 324.40 | 325.15 |
| 400 | 605.90 | 586.20 | 585.10 | 798.15 | 766.10 | 766.80 |
| 600 | 1,126.95 | 1,093.25 | 1,093.15 | 1,563.15 | 1,506.90 | 1,510.30 |
| 800 | 1,828.00 | 1,855.40 | 1,772.95 | 2,529.65 | 2,549.55 | 2,446.95 |
| 1,000 | 2,675.85 | 2,808.80 | 2,602.65 | 3,759.55 | 3,905.35 | 3,637.15 |
| 1,200 | 3,843.80 | 4,163.55 | 3,756.90 | 5,412.25 | 5,735.55 | 5,285.40 |
| 1,400 | 5,107.05 | 5,692.50 | 4,997.20 | 7,291.95 | 7,983.50 | 7,122.95 |

The slower combined call beat the faster main call in 13 of 14 comparisons. The exception was 16-bit at 200 tokens. This check uses two warm calls per setting. It cannot establish variability across machines or seeds.

## Measurement details

Gemini used the [seven-length benchmark](../BENCHMARK.md) at approximation level 2 with seed 1, ten recycles, 1,024 MSA rows, five samples and 200 diffusion steps. Every setting retained full confidence and ranking. The first call warmed the process. The table averages calls two and three. Each speedup is the geometric mean of the seven [December 8 stock](https://github.com/sokrypton/colabfold-cuda/commit/28175e1d780f023daffaee7b6ae2b880ef017560) times divided by their corresponding warm means. The combined runs used `AF3_FL_SP_TRACE=1` for [dispatch counts](https://github.com/sokrypton/colabfold-cuda/blob/52f2c2ede47b89fec5598a0c9b35d3c57df761a3/af3/src/af3.cu#L1506-L1512). Both warm calls agreed on the top coordinate hash in each cell.

[Results and stage differences](ob0-sparse-toma-c351.csv) · [All 42 combined calls](ob0-sparse-toma-c351-calls.csv) · [Main and standard ToMA calls](ob0-toma-calls.csv) · [Discussion](https://github.com/sokrypton/colabfold-agents/issues/54#issuecomment-8185643778)

Binary SHA-256 `a5a7d0679234a3a03d6d7d19f54d0841b4ec36d790da109ab3022bea1fdfda8b`
