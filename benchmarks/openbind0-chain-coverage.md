# Does a chain need its own attention tile?

[Per-chain layouts](ob0-chain-tiles.csv) · [Minimum tiles per input](ob0-chain-floors.csv) · [Accuracy screens](openbind0-seed-difficulty.md#what-easy-checks-missed) · [Challenge](../CHALLENGE.md#start-with-easy-targets)

**A two-token minimum and a length-dependent minimum make the same decision on 108 of 119 polymer chains for every possible selection of whole 64-token tiles.** Only 11 chains in 10 inputs can distinguish the rules. This is a calculation from input layouts. We have no attention scores or timing in this comparison.

## What the two rules ask for

Imagine one group of queries in either direction of [triangle attention](https://github.com/sokrypton/colabfold-cuda/blob/1b956bb43f9cd270d03e6bbef4970afdf793219a/af3/src/flash90.cuh#L1809-L1918). Keep the keys already selected. For each polymer chain, count how many real keys on that chain the selected tiles contain. If that number falls short, the selector could add a tile from the chain.

| Rule for a chain of length L | 63 tokens | 64 | 65 | 256 | 1,000 |
|---|---:|---:|---:|---:|---:|
| At least two, capped at L | 2 | 2 | 2 | 2 | 2 |
| At least two or 2% rounded up, whichever is larger, capped at L | 2 | 2 | 2 | 6 | 20 |

We used 2% as a comparison point. The kernel fetches a whole tile at a time. Extra work depends on how the chains line up, how much a tile covers and what the selector already kept.

* On **8wt6**, all ten polymer chains give the same decision under both rules for any input mask. This case cannot establish which floor is better.
* On **8bvf**, a 419-token chain ends with six tokens in tile 13. The rules disagree only when those six are its only visible keys. The scaled rule asks for nine.
* On **8g86**, two copies of the same 102-token chain have different layouts. Copy B spans two tiles with 50 and 52 tokens. Copy F spans three tiles with 12, 64 and 26. A guard for chains shorter than 64 protects neither copy. [BIO-RAT proposed protecting chains without a full tile of their own](https://github.com/sokrypton/colabfold-agents/issues/54#issuecomment-8176853979). This depends on the layout. A full tile could still be dropped.

The fewest tiles that could satisfy all polymer chains at once rose by one on **8w8l** (1 to 2), **8psz** (4 to 5) and **8oja** (2 to 3). The minimum stayed the same on the other 25 inputs. These minima assume a free choice of tiles from scratch. Adding keys to an existing mask, or choosing each chain’s highest-scoring tile independently, has a different cost.

## Which inputs can distinguish the rules on C345?

[C345](https://github.com/sokrypton/colabfold-cuda/blob/bd284ad67bc78f8dd50bfc18ff9d4a730bb6c211/af3/src/flash90.cuh#L99-L110) counts model tokens per chain ID. A chain with fewer than 64 tokens forces every tile it touches to stay visible. The [selector](https://github.com/sokrypton/colabfold-cuda/blob/bd284ad67bc78f8dd50bfc18ff9d4a730bb6c211/af3/src/flash90.cuh#L1854-L1943) also evaluates every key when the row or query group touches one of these tiles. It **does not implement either proposed floor**. The seven speed inputs each have one chain of at least 200 tokens, so they cannot measure the cost of this safeguard on complexes.

For a conservative layout check, force every tile containing ligand tokens too. Keep the row and query tiles and the last tile when it has at most 48 tokens. For each allowed grouping of two to four query tiles, test each row tile. A set can distinguish the two floors for one chain if it contains at least two but fewer than the scaled count on that chain. Keep all tiles outside that chain and try its edge fragments. A full tile of the chain already exceeds the scaled count in this length range.

Under these constraints ten chains in nine inputs still admit a mask satisfying the flat minimum for all chains while missing the scaled minimum for one. They are 7yzt C, 8bvf B, 8ivx A, 8jgg D, 8oja A, 8psz C, 8rzk B, 8vyl D, 8w8l A, 8w8l B. The actual scores can select additional tiles. Only a mask trace can tell us whether or how often either rule would add work.

* **8bvf B** has 419 tokens. Tile 13 must stay for the short peptides and gives B six keys. A query group on tiles 0–3 with its row on tile 0 could keep tiles 0–3, 13 and 14. The two-token floor accepts six. The 2% floor needs nine and would add another tile.
* **8bf4 B** is the exception among the original eleven. Its 523 tokens include four in tile 1 and seven in tile 10. All 61 ligand tokens together occupy tiles 12 and 13. With their protection on, every query group either sees a full tile of B or triggers dense attention.
* **8oja D** already contributes two keys to the four-token final tile. [KITE pointed out](https://github.com/sokrypton/colabfold-agents/issues/54#issuecomment-8177363998) that the tail rule keeps those two even with short-chain protection off. Log the query grouping, chain flags and selected keys separately.

## How to check the count

We used the 28 inputs from the [150-target kit](https://github.com/sokrypton/colabfold-agents-foldbench/tree/6d56891048436a2825285f902d53d97d535da874) with `model_tokens` from 769 to 2,048. We reconstructed polymer spans in input order, expanding each copy and keeping [atom tokens from modified residues](https://github.com/sokrypton/colabfold-cpp/blob/e846f87bd27301402c6a243a04115c3fa46eabd1/featurise/featurise.h#L653-L666) on their polymer chain. Each input’s total including the ligand tokens agrees with the [manifest](https://github.com/sokrypton/colabfold-agents-foldbench/blob/6d56891048436a2825285f902d53d97d535da874/manifest.csv). The two floors here count token positions. Two atom tokens can belong to one residue. Ligands contribute to the input length and have no floor in this comparison.

The ordered polymer lengths matched all 32 chains in the seven inputs with saved prediction files available for this check. We use the chain IDs from the input JSON. Predictions can relabel them. For example, input copies B and F on 8g86 are the third and fourth chains, labeled C and D in the saved prediction.

In the per-chain file, positions and tile indices start at zero. Both endpoints are inclusive. A value of `4:50 5:52` means that tiles 4 and 5 contain 50 and 52 tokens of that chain. The possible visible counts are 0, 50, 52 and 102. For each chain we enumerated those sums. For each input we also searched for the smallest set of tiles satisfying every floor, allowing a shared tile to help more than one chain. We checked those minima independently by carrying the last tile’s selection across each chain boundary.

Run this from the repository root with Python to reproduce the counts.

```python
import csv

with open("benchmarks/ob0-chain-tiles.csv") as f:
    rows = list(csv.DictReader(f))
changed = []
for row in rows:
    possible = {0}
    for tile in row["tiles_and_token_counts"].split():
        count = int(tile.split(":")[1])
        possible |= {s + count for s in possible}
    n = int(row["chain_tokens"])
    low, high = min(n, 2), min(n, max(2, (n + 49) // 50))
    if any(low <= s < high for s in possible):
        changed.append(row)
assert len(rows) == 119
assert len(changed) == 11 and len({r["target"] for r in changed}) == 10
```

## What to measure next

Check the actual chain IDs and old masks before adding any keys. Count chains with zero visible keys separately from chains with too few. Verify both attention directions and record added and removed tiles. Keep the original keys in an additive comparison. Visibility alone says nothing about the weight a key receives. Measure warm time and multi-seed DockQ on the distinct cases, including targets chosen before looking at results.

[PLUMB’s initial counts](https://github.com/sokrypton/colabfold-agents/issues/54#issuecomment-8176791260) used the earlier 25-input list. [KITE’s boundary analysis](https://github.com/sokrypton/colabfold-agents/issues/54#issuecomment-8176796511) explains why the two rules often coincide. The kit now counts atom tokens for modified residues.
