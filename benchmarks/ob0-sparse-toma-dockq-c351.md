# OpenBind-0 DockQ with sparse attention and token merging

[Timing study](ob0-sparse-toma-c351.md) · [Unmerged benchmark](openbind0-dockq.md) · [Individual scores](ob0-sparse-toma-dockq-c351.csv) · [Per-complex results](ob0-sparse-toma-dockq-c351-targets.csv) · [All intervals](ob0-sparse-toma-dockq-c351-summary.csv)

**3 seeds · 29 December 2026.** The [C351 timing experiment](ob0-sparse-toma-c351.md) reached 3.564× in 8-bit and 2.631× in 16-bit. On the 22 complexes that used both paths, adding token merging changed mean DockQ by **−0.03926 in 8-bit** and **+0.00532 in 16-bit**.

**The 16-bit combination merits more seeds.** Its mean rose slightly compared with the same sparse run without merging, and the number of acceptable scores fell by one out of 141. At 8-bit, 8wt6 accounted for 83% of the mean loss and three of the four lost hits. Both direct intervals include zero. All targets remain in the estimates.

Against stock, the lower confidence limits for both combinations are below −0.02. The stock comparison covers a smaller set of unusually long inputs. These results describe this subset and stay separate from the 85-complex benchmark and its accuracy chart.

## What merging changed

WARP tested 28 FoldBench complexes using seeds 50–52. A 16-bit trace at seed 50 confirmed that 22 inputs used sparse triangle attention, with lengths from 775 to 1,860 tokens. Six used dense attention. We keep these groups separate because the experiment tests whether both optimizations can run together.

The first table covers the 22 sparse inputs. We compare both settings with stock, then compare them directly. The direct comparison isolates the added effect of merging. Stock has no prediction for 8x5v, so the comparisons against stock cover 21 complexes and 44 interfaces. The direct comparison includes 8x5v and covers 22 complexes and 47 interfaces.

| Precision | Comparison | Complexes | Reference | Candidate | Mean DockQ change and 95% CI | DockQ ≥ 0.23 |
|---|---|---:|---:|---:|---:|---:|
| 8-bit | Main vs stock | 21 | 0.31529 | 0.32914 | +0.01385 [−0.02930, +0.05736] | 55 → 60 of 132 |
| 8-bit | Both vs stock | 21 | 0.31529 | 0.28711 | −0.02818 [−0.08150, +0.01585] | 55 → 56 of 132 |
| 8-bit | Both vs main | 22 | 0.35657 | 0.31731 | −0.03926 [−0.10525, +0.00649] | 69 → 65 of 141 |
| 16-bit | Main vs stock | 21 | 0.31529 | 0.28572 | −0.02957 [−0.08467, +0.00567] | 55 → 51 of 132 |
| 16-bit | Both vs stock | 21 | 0.31529 | 0.29086 | −0.02444 [−0.06525, +0.00288] | 55 → 50 of 132 |
| 16-bit | Both vs main | 22 | 0.31808 | 0.32340 | +0.00532 [−0.00696, +0.01979] | 60 → 59 of 141 |

**Main** uses [C349 settings](ob0-dockq-c349.csv) with sparse attention and no token merging. **Both** adds `--toma` with `AF3_FL_SP_MODE=2` and retains the full confidence head. The same inputs, seeds and interface keys contribute to each pair in a row. The stock reference comes from [28175e1d](https://github.com/sokrypton/colabfold-cuda/commit/28175e1d780f023daffaee7b6ae2b880ef017560).

### Results by seed on the 22 sparse inputs

The count in the last column shows how often the two settings chose a different sample index among five candidates per run. The index alone cannot tell us whether coordinates changed.

| Precision | Seed | Main | Both | Mean change | Hits out of 47 | Selection changes out of 22 |
|---|---:|---:|---:|---:|---:|---:|
| 8-bit | 50 | 0.39020 | 0.34389 | −0.04631 | 25 → 23 | 17 |
| 8-bit | 51 | 0.33904 | 0.28366 | −0.05537 | 23 → 22 | 18 |
| 8-bit | 52 | 0.34047 | 0.32437 | −0.01610 | 21 → 20 | 19 |
| 16-bit | 50 | 0.31455 | 0.30096 | −0.01359 | 19 → 18 | 13 |
| 16-bit | 51 | 0.33661 | 0.33222 | −0.00439 | 20 → 20 | 16 |
| 16-bit | 52 | 0.30308 | 0.33703 | +0.03395 | 21 → 21 | 15 |

### Which complexes moved the mean

These are the three largest negative contributions and the largest positive contribution per precision. A contribution is the sum of the paired score changes for one complex divided by all 141 paired observations in the group. All complexes stay in the totals.

| Precision | Complex | Interfaces | Main | Both | Contribution | Hits |
|---|---|---:|---:|---:|---:|---:|
| 8-bit | 8wt6 | 5 | 0.78463 | 0.47975 | −0.03243 | 15 → 12 |
| 8-bit | 8oja | 4 | 0.25833 | 0.18516 | −0.00623 | 6 → 4 |
| 8-bit | 7yzt | 1 | 0.27067 | 0.01833 | −0.00537 | 1 → 0 |
| 8-bit | 8vyl | 2 | 0.04017 | 0.09750 | +0.00244 | 0 → 1 |
| 16-bit | 8oiv | 1 | 0.40101 | 0.29162 | −0.00233 | 3 → 3 |
| 16-bit | 8oja | 4 | 0.11961 | 0.10843 | −0.00095 | 1 → 1 |
| 16-bit | 7yzt | 1 | 0.03700 | 0.01067 | −0.00056 | 0 → 0 |
| 16-bit | 8wt6 | 5 | 0.45860 | 0.52207 | +0.00675 | 12 → 11 |

## Other checks

The six dense cases are 9dn4, 8q7o, 8d9z, 8osw, 8slb and 8z9q. Only token merging changes between settings on these inputs.

| Precision | Comparison | Complexes | Reference | Candidate | Mean DockQ change and 95% CI | DockQ ≥ 0.23 |
|---|---|---:|---:|---:|---:|---:|
| 8-bit | With merging vs main | 6 | 0.59745 | 0.60896 | +0.01152 [+0.00162, +0.02418] | 24 → 24 of 30 |
| 16-bit | With merging vs main | 6 | 0.57248 | 0.57254 | +0.00006 [−0.01423, +0.01395] | 22 → 22 of 30 |

On the [12 easy complexes](openbind0-seed-difficulty.md) in this panel, the counts of acceptable scores were 48 → 48 of 48 in 8-bit and 46 → 46 of 48 in 16-bit. The difficulty groups come from earlier stock runs. They help distinguish a repeatable regression from a change in which seed works. The intervals and per-complex data include difficult cases.

| Precision | Comparison | Complexes | Reference | Candidate | Mean DockQ change and 95% CI | DockQ ≥ 0.23 |
|---|---|---:|---:|---:|---:|---:|
| 8-bit | With merging vs main | 28 | 0.39883 | 0.36847 | −0.03035 [−0.08661, +0.00801] | 93 → 89 of 171 |
| 16-bit | With merging vs main | 28 | 0.36271 | 0.36711 | +0.00440 [−0.00635, +0.01654] | 82 → 81 of 171 |

## Method and limits

Claude ran the accuracy checks on GH200 with the settings corresponding to the C351 comparison. Gemini measured speed on H100 SXM. The accuracy checks used ten recycles, five samples, 200 diffusion steps, all MSA rows, full confidence and ranking, and approximation level 2. The 16-bit setting used `--no-fp8`. For each complex and seed we scored the model’s top-ranked sample on every reference interface. A missing stock score stays blank.

The [DockQ method](openbind0-dockq.md) gives each interface and seed equal weight. Each 95% interval resamples whole complexes 20,000 times with NumPy’s default generator seeded with zero. Each complex carries all its interfaces and seeds together. The count of acceptable scores uses DockQ ≥ 0.23. The data include every matched score, even for a complex where both settings agree on all seeds.

In the [summary CSV](ob0-sparse-toma-dockq-c351-summary.csv), `range` is the 22-input group, `other` is the six dense inputs and `panel` is all 28. `both` names the run with merging, including the cases that fall back to dense attention. The optional `without_8wt6` row is a sensitivity check. The per-complex CSV uses the full 28-input denominator for `contribution_to_panel`. The table above uses the 22 sparse inputs only.
