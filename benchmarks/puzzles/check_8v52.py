"""Recompute the 8v52 comparison from reported scores, without a GPU."""

import csv
from pathlib import Path
from statistics import mean


def read_scores(path):
    samples = {}
    with path.open(newline="") as fp:
        for r in csv.DictReader(fp):
            key = tuple(int(r[f]) for f in ("limit", "seed", "sample"))
            pair = float(r["dockq_ae"]), float(r["dockq_af"])
            selected, rank = int(r["selected"]), float(r["ranking_score"])
            if (key in samples or selected not in (0, 1) or
                    not all(0 <= v <= 1 for v in pair) or not -float("inf") < rank < float("inf")):
                raise ValueError(f"Invalid or duplicate result for {key}")
            samples[key] = (rank, selected, pair)
    expected = {(n, s, i) for n in (128, 64) for s in range(2601, 2613) for i in range(5)}
    if set(samples) != expected:
        raise ValueError("Need both limits, twelve seeds and five samples per seed")
    return samples


def scores_by_seed(samples, limit, top):
    values = []
    for seed in range(2601, 2613):
        group = [samples[limit, seed, i] for i in range(5)]
        chosen = [r for r in group if r[1]]
        if len(chosen) != 1 or chosen[0][0] != max(r[0] for r in group):
            raise ValueError(f"Check the highest-ranked sample for limit {limit}, seed {seed}")
        values.append([v for _, _, pair in (chosen if top else group) for v in pair])
    return values


def main():
    samples = read_scores(Path(__file__).with_name("8v52.csv"))
    for label, top in (("All five", False), ("Top-ranked", True)):
        ref, trial = (scores_by_seed(samples, limit, top) for limit in (128, 64))
        print(label)
        for limit, data in ((128, ref), (64, trial)):
            pooled = [v for batch in data for v in batch]
            accepted = sum(v >= 0.23 for v in pooled)
            print(f"  limit {limit:3d}    mean {mean(pooled):.5f}    acceptable {accepted}/{len(pooled)}")
        change = [mean(b) - mean(a) for a, b in zip(ref, trial)]
        print(f"  mean change {mean(change):+.6f}    lower at {sum(v < 0 for v in change)}/12 seeds")


if __name__ == "__main__":
    main()
