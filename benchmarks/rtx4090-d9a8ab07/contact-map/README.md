# Existing fused contact-map option on RTX 4090

This experiment found no useful end-to-end speed improvement from enabling
`LF_DISTO_CONTACT_FUSED=1`. It does not support changing the default.
The kernel already exists in `faster` d9a8ab07; this contribution measures it.
Its [source attribution](https://github.com/sokrypton/colabfold-cuda/blob/d9a8ab076d102e2d5558094f9987ca0b2e927a4f/af3/src/trunk.cuh#L4980)
credits AHMED's suggestion and WARP's implementation.

| Tokens | Default warm ms | Fused warm ms | Default / fused |
|---:|---:|---:|---:|
| 400 | 2,343.850 | 2,343.600 | 1.000107× |
| 1,000 | 12,652.850 | 12,671.925 | 0.998495× |

Both binaries use the same CUDA and cpp commits and toolkit as the parent
[report](../README.md). The trial adds `--define=LF_DISTO_CONTACT_FUSED=1`
to the build command; no CUDA source was changed. Both arms explicitly use
`--fp8`, seed 1, 10 recycles (11 passes), 200 steps and five samples, on the same
OpenBind-0 inputs and weights. At each length, fresh processes run in order
default, fused, fused, default. Each process makes three calls; each table cell
averages the four warm calls across its two processes. This is one ABBA block
per length, insufficient to establish a small performance difference.

All 120 requested samples have finite coordinates and confidence values.
All 19 output files repeat across the three calls within each of the eight
processes after filename-header normalization. Comparing call 2 of the first
default and first fused processes, all five samples have identical coordinates
and pLDDT, and rankings are unchanged. The serialized `contact_probs` matrices
differ: four entries per matrix at 400 tokens and six at 1,000, each by 0.01.
Those matrices appear in each sample's confidence file and the selected output.
This is an output comparison on synthetic inputs, not a prediction-accuracy gate.

A separate 400-token CUPTI run confirms `distogramContactFused64K` launched.
It is excluded from all timing means. The trace excerpt retains the original
header and matching kernel row; `trace-sha256.txt` identifies the complete local
trace. No claim about kernel-level speedup is made from this diagnostic alone.

[Calls](calls.csv) · [Numerical comparison](summary.json) ·
[Output audit](output-audit.json) · [Build records](build-records.json) ·
[Commands](commands.json) · [Kernel trace excerpt](contact-kernel-trace.tsv)

Raw fold logs and 100 ms GPU memory samples are included alongside this report.
Their column meanings and path substitutions follow the parent report.
The main Bench7 score and card-table rows do not include this experiment.
