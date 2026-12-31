"""Plot the two independent length draws and standard lengths for C378."""
from pathlib import Path
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import StrMethodFormatter

ROOT = Path(__file__).resolve().parent
INK, SUB, GRID, REFERENCE = "#102D43", "#456176", "#E1E9EF", "#6F8495"
COLORS = {8: "#007665", 16: "#6537BD"}
NAMES = {"standard": "Standard", "random": "Fixed draw", "holdout": "New draw"}


def read(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


def label(fig, x, y, s, size, color=INK, bold=False, align="left"):
    fig.text(x, y, s, ha=align, va="center", fontsize=size, color=color,
             weight="bold" if bold else "normal")


def main():
    data = read("comparison.csv")
    stats = {(r["panel"], int(r["precision_bits"])): r for r in read("summary.csv")}
    fig = plt.figure(figsize=(14.4, 8.25), facecolor="white")
    label(fig, .046, .932, "OpenBind-0 speedup across 21 lengths", 25, bold=True)
    label(fig, .046, .873, "One H100 SXM   ·   C378 dense vs. Dec 8 stock at each length   ·   Geometric means over seven lengths per set", 14, SUB)
    markers = {"standard": "o", "random": "o", "holdout": "^"}
    for left, bits in ((.096, 8), (.583, 16)):
        color = COLORS[bits]
        label(fig, left-.05, .783, f"{bits}-bit", 19, color, True)
        ax = fig.add_axes([left, .305, .37, .405])
        ax.set_axisbelow(True)
        ax.spines[:].set_visible(False)
        ax.grid(axis="y", color=GRID, lw=.85)
        ax.tick_params(length=0, pad=8, labelsize=11, colors=SUB)
        ax.set_xticks(range(200, 1401, 200))
        ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        ax.set_xlim(155, 1445)
        ax.set_xlabel("Tokens", color=SUB, fontsize=12, labelpad=10)
        if bits == 8:
            ax.set_yticks([2.4, 2.8, 3.2, 3.6, 4])
            ax.set_ylim(2.32, 4.05)
        else:
            ax.set_yticks([2, 2.2, 2.4, 2.6, 2.8])
            ax.set_ylim(1.96, 2.825)
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:.1f}×"))
        for j, (name, title) in enumerate(NAMES.items()):
            points = sorted((int(r["tokens"]), float(r["speedup"])) for r in data
                            if r["panel"] == name and int(r["precision_bits"]) == bits)
            if len(points) != 7:
                raise ValueError(f"Expected seven measurements for {name} in {bits}-bit")
            edge = REFERENCE if j == 0 else "white"
            face = "white" if j == 0 else color
            size = (14, 9, 10)[j]
            style = dict(marker=markers[name], mec=edge, mfc=face, mew=1.6 if j == 0 else .8)
            ax.plot(*zip(*points), ms=size, linestyle="none", **style)
            x = left-.04 + j*.151
            fig.add_artist(Line2D([x], [.132], transform=fig.transFigure,
                                  ms=(10, 10, 11)[j], **style))
            label(fig, x+.014, .132, title, 12, SUB)
            mu = float(stats[name, bits]["speedup"])
            label(fig, x+.014, .078, f"{mu:.3f}×", 18, INK if j == 0 else color, True)
    fig.savefig(ROOT / "ob0-length-coverage.png", dpi=160, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
