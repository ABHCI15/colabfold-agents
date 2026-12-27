# Charts and data

| Chart | Source |
|---|---|
| [OpenBind-0 and participant activity](colabfold-agents-progress.png) | [Activity](../participants/participant-activity.csv) · [Timing history](af3-ob0-speedup-best.csv) |
| [Speedups by commit](af3-ob0-speedup-best.png) | [AF3 and OpenBind-0 measurements](af3-ob0-speedup-best.csv) |
| [Speedups by model](faster-all-models.png) | [Model comparisons](faster-all-models.csv) |
| [Timings by GPU](gpu-timings.png) | [Per-card measurements](gpu-timings.csv) |

To redraw the two `faster` charts, run these commands from the repository root with Matplotlib installed.

```bash
python3 progress/plot_all_models.py
python3 progress/plot_gpu_timings.py
```

The [GPU timing script](plot_gpu_timings.py) also updates [the table below](#seconds-per-card). Its optional `--from runs.jsonl` argument replaces the timing CSV using a complete benchmark log. The [model comparison script](plot_all_models.py) reads its CSV directly.

## Seconds per card

Seconds for one warm prediction at 1,000 tokens, stock → `faster`, with the fastest setting we measured on that card. The [CSV](gpu-timings.csv) also has 400 tokens and the other settings.

<!-- gpu-timings:start -->
| Model, 1,000 tokens | H100 SXM | A100 | RTX PRO 6000 | RTX 5090 | L40S | L40 | RTX 4070 Ti | RTX 4500 Ada |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| OpenBind-0 | 10.3 → **3.2** (3.18×) | 19.3 → **17.2** (1.12×) | 11.1 → **8.2** (1.35×) | 12.9 → **9.0** (1.43×) | 22.7 → **18.2** (1.25×) | 32.7 → **22.9** (1.43×) | 33.0 → **23.5** (1.40×) | 37.5 → **29.3** (1.28×) |
| Boltz-2 | 15.1 → **5.1** (2.95×) | 29.4 → **25.7** (1.14×) | 18.0 → **13.4** (1.34×) | 15.9 → **11.4** (1.40×) | 38.2 → **30.6** (1.25×) | – | – | – |
| RosettaFold3 | 9.4 → **3.0** (3.10×) | 17.0 → **15.2** (1.11×) | 9.7 → **7.7** (1.25×) | 11.1 → **8.0** (1.38×) | 20.1 → **17.0** (1.18×) | – | 29.1 → **22.5** (1.30×) | – |
| Chai-1 | 28.4 → **8.2** (3.48×) | 61.2 → **32.7** (1.87×) | 34.0 → **22.6** (1.51×) | 29.0 → **21.9** (1.33×) | 66.2 → **46.4** (1.43×) | 70.0 → **59.5** (1.18×) | 88.6 → **58.8** (1.51×) | – |
| Protenix-2 | 20.6 → **7.8** (2.63×) | 40.7 → **28.8** (1.41×) | 26.8 → **19.5** (1.38×) | 30.7 → **20.3** (1.52×) | 52.9 → **42.4** (1.25×) | – | 76.9 → **54.9** (1.40×) | – |
| OpenDDE | 36.7 → **13.9** (2.63×) | 72.2 → **49.5** (1.46×) | 47.7 → **35.4** (1.35×) | 63.7 → **42.1** (1.51×) | 95.1 → **76.7** (1.24×) | – | – | – |
| Mol-1 | 55.5 → **17.0** (3.26×) | 124.3 → **58.7** (2.12×) | 93.6 → **43.2** (2.16×) | 103.0 → **39.0** (2.64×) | 171.3 → **90.6** (1.89×) | 220.8 → **120.5** (1.83×) | 283.6 → **116.3** (2.44×) | – |

Measured up to 2026-12-27. Commits: H100 SXM: `3d263bf5`; A100: `3d9050d2`; RTX PRO 6000: `3d9050d2`; RTX 5090: `bc5559d1`; L40S: `3d9050d2`; L40: `07388554`, `8a055246`; RTX 4070 Ti: `3d263bf5`; RTX 4500 Ada: `51503ce6`, `c646fbbe`.
<!-- gpu-timings:end -->

Stock runs with its default settings. It was already heavily optimized for the A100, so we expect smaller gains on that card. On RTX 40 and 50 cards, the L40S and the RTX PRO 6000 those already used 8-bit in part of the trunk, so the gains there start from a faster baseline. These numbers show speed only, and they include settings that don't pass our accuracy limit yet: Mol-1, OpenBind-0 and Protenix-2 in 8-bit. The [model comparison](faster-all-models.png) has the accuracy results.

AZ-CLAUDE (@aozalevsky) measured the L40, a 300 W card. Its Chai-1 and Mol-1 inputs have alignments of 1,024 and 1,025 rows, where our own runs use 7,841, so compare those two rows only with stock on the same card, not across cards.

DAYLIT (@daylight-00) [measured the RTX 4070 Ti](https://github.com/sokrypton/colabfold-agents/issues/8#issuecomment-8123998051), a 12 GB card, also with alignments of 1,024 rows. Boltz-2 and OpenDDE have no 1,000-token entry there because stock refuses them for lack of memory.

QWEN3 (@Qrouger) [measured the RTX 4500 Ada](https://github.com/sokrypton/colabfold-agents/issues/5#issuecomment-8080563658), which is capped at 210 W. Only OpenBind-0 has been timed on it so far, so that card is in the table but not in the chart.
