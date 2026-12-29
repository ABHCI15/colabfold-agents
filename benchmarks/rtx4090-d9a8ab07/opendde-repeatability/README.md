# OpenDDE repeated-call investigation on RTX 4090

Follow-up to the [1,000-token observation](../README.md), by lucl13, December 28,
2026. The measurements below concern repeatability, not speed or accuracy.
All runs use the same prepared input, weights, seed 1, five samples and 200
diffusion steps. The production binary remains the standard build of CUDA
`d9a8ab076d102e2d5558094f9987ca0b2e927a4f`, with cpp
`4bc4254b866c7856ce27d746a9377a29dfc9a2d4`.

The diagnostic isolates the difference to memory-dependent row
batching in the last structural-refiner attention step. Its cold call selects
29 rows and its warm call selects 28. Capping just that step at 28 makes both
one-pass calls reproduce every output file of the original warm call. The
full 11-pass confirmation also matches: all three calls, 57 files, reproduce
the original full-workload warm output.

[Machine-readable summary](summary.json) · [Commands, logs and output checks](runs) ·
[Diagnostic build](diagnostic-build.json) · [Artifact checksums](checksums.sha256)

## Controls

| Run | `--recycles` | Memory limit, decimal GB | Calls in one process | Cold vs warm differing files / 19 | Largest atom displacement, Å |
|---|---:|---:|---:|---:|---:|
| `baseline-repeat` | 10 | none | 3 | 13 | 0.269854 |
| `recycle0-mem` | 0 | none | 3 | 15 | 2.866277 |
| `recycle0-budget24` | 0 | 24.00 | 3 | 0 | 0 |
| `recycle0-budget2480` | 0 | 24.80 | 3 | 0 | 0 |
| `full-budget2480` | 10 | 24.80 | 3 | 0 | 0 |

Each run's two warm calls match exactly after normalizing only mmCIF filename
headers. All 57 files in `baseline-repeat` match the original benchmark
call-for-call. `--recycles=0` executes one trunk pass; its larger displacement
is a diagnostic observation and is not a full-workload accuracy result.

The full workload with `--memory=24.80` repeats, but produces different
predictions from the uncapped run: the maximum all-atom displacement from the
corresponding original call is 1.279 Å cold and 1.288 Å warm. This is evidence
that the memory configuration matters, not a recommendation for improving
accuracy. The appropriate limit is device- and workload-dependent.

In the one-pass uncapped run, the eight constrained structural-refiner
attention row budgets are:

```text
cold: 78, 53, 42, 30, 41, 29, 40, 29
warm: 78, 53, 42, 30, 41, 29, 40, 28
warm: 78, 53, 42, 30, 41, 29, 40, 28
```

The model expands 1,000 input tokens to 1,944 structural tokens. The last
29-row split leaves a one-row tail; 28 rows leaves twelve. The existing Ada
chunk-alignment rule in `pairtrack.cuh` requires at least 32 aligned rows and
does not cover these budgets. This identifies a candidate mechanism; it does
not by itself establish which numerical operation first changes.

A separate two-call `--save-embeddings` control produced identical trunk
embeddings and final outputs between calls. However, that option changes the
memory layout and its outputs differ from the original benchmark. It cannot
prove that the original run's trunk was identical.

## Stage tracing and intervention

The separate [diagnostic patch](diagnostic.patch) copies tensor bytes to host
for FNV-1a checksums at stage boundaries. It adds no GPU allocations and does
not convert the tensors. It also logs structural-refiner attention row
budgets and can cap only `refiner.blocks.3.pairAttention2`. It is an experiment
artifact, not a proposed production patch.

With tracing enabled and no cap, both one-pass calls reproduce all 19 files
of their respective unmodified calls. The stage checksums agree for trunk
pair/single, expanded pair/single, and refiner blocks 0, 1 and 2. Both pair
and single checksums first differ at the recorded boundary after block 3.
Its second attention uses 29 rows cold and 28 warm.

With `DDE_DIAG_CAP=28`, all twelve recorded stage checksums agree between
calls. Both calls' 19 output files match the unmodified **warm** call. This
intervention establishes that changing that step's row batching is sufficient
to reproduce the observed one-pass difference. It does not isolate the
individual arithmetic operation inside attention or its projections.

The full-workload confirmation, `diag-full-cap28`, uses `--recycles=10`
(11 passes), five samples, 200 steps and seed 1, with tracing but no stage
hashing. All three calls match the original full-workload warm call across
all 57 normalized output files. Sample 1 wins each ranking. The
[warm-reference check](runs/diag-full-cap28/warm-reference-check.json) and
[output hashes](runs/diag-full-cap28/normalized-output-hashes.json) preserve
that comparison.

## Reproduce

Use the input preparation and bundle revisions in the parent report's
[provenance](../provenance.json), and the same compiler/library versions.
The scripts require Python and NumPy. Set `LD_LIBRARY_PATH` for your CUDA
libraries if the binary's rpath does not already select them. Run one GPU job
at a time on an otherwise idle device.

```bash
python3 reproduce.py --binary /path/to/cf-af3 \
  --input /path/to/inputs/opendde-1000 --bundle /path/to/weights/af3am-opendde \
  --out /path/to/new-baseline --gpu 0
python3 compare.py /path/to/new-baseline
```

Repeat into a new output directory with `--memory 24.80`, or with
`--recycles 0` for the one-pass diagnostic. `compare.py --reference DIR`
also compares corresponding calls against an earlier run. The audit checks
all five samples, finite confidence JSON, rankings and selected structures;
it records normalized hashes of all 19 output files per call.

For stage tracing, apply `diagnostic.patch` to a separate checkout of the
pinned CUDA revision, initialize its pinned cpp submodule, and run the standard
`bash build.sh af3` with the same CUDA toolkit and library selection. Keep the
production executable separate. Run `reproduce.py` with that executable,
`--recycles 0 --calls 2 --trace --hash-stages`; then repeat into another new
directory with `--cap 28` added. Hashing synchronizes the device and copies
large tensors to host, so its timings cannot be used as performance results.
For the full confirmation use `--recycles 10 --calls 3 --trace --cap 28`
without `--hash-stages`.

## Scope

The upstream [batch documentation](https://github.com/sokrypton/colabfold-cuda/blob/d9a8ab076d102e2d5558094f9987ca0b2e927a4f/af3/README.md#many-folds)
already describes rounding differences when later calls select memory-saving
paths. This report does not establish a previously unknown bug or a general
production fix. No prediction-accuracy gate, cross-GPU validation or speed
score is claimed. The parent report's original timings remain unchanged.

Validation: all 46 agents-repository tests pass. The diagnostic CUDA build
passes `python3 dev/check_if_constexpr.py` (636 files, zero flagged bodies).
The production source checkout is clean and its executable SHA-256 remains
`c5f3eb3d341fbd778018fb93ce4704ac920d424be3f2c82ca795450cf754f6ce`.
Raw predictions, tensor dumps, weights and binaries are kept outside this
repository. The logs identify paths with `$BENCH_ROOT` and `$CUDA_SOURCE`.
Two buffered control logs interleave stderr inside a path; their path fragments
are marked `[path interrupted]` / `[path continued]`, preserving log order and numbers.
