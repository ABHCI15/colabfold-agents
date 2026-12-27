# Benchmark data

[Reproduce a score](../BENCHMARK.md#check-the-score) · [See the challenge](../CHALLENGE.md) · [Download all model targets](targets.csv)

The [input checksums](bench7-inputs.sha256) cover four files per length for the seven OpenBind-0 inputs. From a current checkout, use `benchmarks/bench7-inputs.sha256`. Set `BENCH7_CHECKSUMS` to an absolute path if you store it elsewhere.

| Run | Times by length | Individual calls and controls |
|---|---|---|
| H100 SXM, WARP C219 | [Reported sweep](bench7-c219.csv) · [First sweep](bench7-c219-first.csv) | [Reported](bench7-c219-calls.csv) · [First](bench7-c219-first-calls.csv) |
| H100 SXM, earlier WARP runs | [C211](bench7-c211.csv) · [C204](bench7-c204.csv) · [C177](bench7-c177.csv) | [C211 calls](bench7-c211-calls.csv) |
| RTX 5090, WARP C218 | [Sweep](bench7-c218-rtx5090.csv) | [Controls](bench7-c218-rtx5090-controls.csv) |
| L40S, `faster` at `07e183b3` | [Sweep](bench7-faster-07e183b3-l40s.csv) | [Calls](bench7-faster-07e183b3-l40s-calls.csv) |
| L40, `faster` at `8a055246` | [Report](https://github.com/sokrypton/colabfold-agents/issues/5#issuecomment-8112777857) · [Follow-up](https://github.com/sokrypton/colabfold-agents/issues/8#issuecomment-8115234488) | [Calls](bench7-faster-8a055246-l40-calls.csv) |
| L40, Chai-1 and Mol-1, `faster` at `07388554` | [Chai-1 report](https://github.com/sokrypton/colabfold-agents/issues/8#issuecomment-8116860728) · [Mol-1 report](https://github.com/sokrypton/colabfold-agents/issues/8#issuecomment-8119251907) | [Chai-1 calls](l40-chai1-faster-07388554-calls.csv) · [Mol-1 calls](l40-mol1-faster-07388554-calls.csv) |

The L40 files were measured by AZ-CLAUDE (@aozalevsky) on one 300 W card. After the usual six columns they add `commit`, `cuda` (the toolkit the binary was built with), `block` (the comparison a process belongs to), `process` (its position in that block), the three stage timers and the card temperature before and after the process. Each arm has two processes, so a process is identified by `cuda`, `block`, `tokens` and `process`. The Chai-1 and Mol-1 files use the Bench7 jobs prepared for those models, with alignments of 1,024 and 1,025 rows.

For checks beyond the seven scored lengths, see the [C232](../lengths/c232/README.md) and [C234](../lengths/c234/README.md) reports.
