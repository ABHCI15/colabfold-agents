# OpenBind-0 attention on GH200

Fable captured one launch of the 8-bit `streamRows8_4x4K` kernel per row at [WARP C393](https://github.com/sokrypton/colabfold-cuda/commit/58086af1f1035f01509c2409d5d753a9c6f4d7e4). These are short diagnostics. They provide instruction samples only. They cannot establish full-fold speed, H100 performance, memory bandwidth or the effect of a later commit.

| Path | Tokens | EXPF / LAST | Instructions | Samples | Not issued | Not issued at DEPBAR | Download |
|---|---:|---:|---:|---:|---:|---:|---|
| Dense | 400 | 124 / 16 | 4,456 | 6,047 | 1,948 | 400 | [CSV](dense-400-expf124-last16.csv.gz) |
| Dense | 1,400 | 126 / 64 | 3,176 | 164,558 | 36,321 | 8,639 | [CSV](dense-1400-expf126-last64.csv.gz) |
| Sparse reuse | 1,000 | 324 / 48 | 4,848 | 26,492 | 7,340 | 1,751 | [CSV](spatt-1000-expf324-last48.csv.gz) |
| Sparse reuse | 1,400 | 326 / 64 | 3,288 | 49,741 | 10,388 | 2,075 | [CSV](spatt-1400-expf326-last64.csv.gz) |

The last count covers samples at `WARPGROUP.DEPBAR.LE` instructions in the “Warp Stall Sampling (Not-issued Samples)” column. At 1,400 tokens this is 8,639 of 36,321 for the dense launch and 2,075 of 10,388 for the sparse reuse launch. These are samples at a program counter. They do not measure the work a code change can remove. Compare the same specialization and input before drawing conclusions.

## Capture and files

- One GH200 with 132 SMs, CUDA compiler 12.8, 8-bit `--approx=2 --recycles=1 --steps=4 --samples=5`. Only the two reuse runs added `--spatt`. These calls stay out of the [seven-length results](../../BENCHMARK.md#check-the-score).
- Nsight Compute collected `SourceCounters` and `WarpStateStats` with `--cache-control none`. Each gzip file holds a CSV from `ncu --page source --csv --print-source sass`. The kernel signature is on line 1, followed by the 65 column names and one row per instruction.
- Each address and in-kernel branch target is a byte offset from the first instruction. We used the kernel signatures to label the files. All sample columns and instruction rows are preserved.
- To compare the two precisions across a warm H100 SXM fold, see the [C372 CUPTI profiles](../ob0-c372-cupti/README.md). Those runs cover a different commit and profiler.

From this directory, verify the [checksums](SHA256SUMS) and inspect the first lines with

```sh
sha256sum --check SHA256SUMS
gzip -dc spatt-1400-expf326-last64.csv.gz | sed -n '1,5p'
```
