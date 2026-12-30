"""Render the length check from the measurement CSVs with Python and Matplotlib."""
import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parent


def read(name):
    with (ROOT / name).open() as f:
        return list(csv.DictReader(f))


def add(x, y, value, size, color, weight="normal", align="left"):
    fig.text(x, y, value, fontsize=size, color=color, va="center", ha=align, weight=weight)


def line(x0, x1, y, color, thickness=1):
    fig.add_artist(Line2D([x0, x1], [y, y], transform=fig.transFigure,
                          color=color, lw=thickness, solid_capstyle="butt"))


plt.rcParams.update({"font.family": ["Lato", "DejaVu Sans"], "axes.unicode_minus": True,
                     "text.color": "#12263b", "figure.facecolor": "white", "axes.facecolor": "white"})
fig = plt.figure(figsize=(14, 9.0), dpi=155)
ink, muted, grid = "#11263b", "#50667b", "#dce5e9"
hues = {"8": "#04786d", "16": "#6841b1"}
times = read("timings.csv")
summaries = read("summary.csv")
boundary = read("gh200-boundary.csv")
add(.043, .943, "OpenBind-0 speedup across input lengths", 27, ink, "bold")
add(.044, .895, "WARP C364 on H100 SXM   /   December 8 stock time divided by C364 time at each length", 14, muted)
for j, (x, marker, label) in enumerate([(.047, "o", "Seven benchmark lengths"),
                                        (.29, "D", "Seven additional lengths")]):
    fig.add_artist(Line2D([x], [.842], marker=marker, markersize=7,
                          color=ink, transform=fig.transFigure, markeredgewidth=1.7,
                          markerfacecolor=ink if not j else "white"))
    add(x + .014, .842, label, 12, ink)
add(.956, .842, "10 recycles   /   5 samples   /   200 steps", 12, muted, align="right")
line(.043, .957, .812, grid)
for i, (b, color) in enumerate(hues.items()):
    x = .043 + .474 * i
    keys = {r["panel"]: r for r in summaries if r["precision_bits"] == b}
    a, z = [float(keys[k]["c364"]) for k in ("standard", "additional")]
    add(x, .765, b + "-bit", 18, color, "bold")
    add(x + .439, .765, f"{100 * (1 - z / a):.1f}% lower on additional lengths",
        12.5, muted, "bold", "right")
    add(x, .716, f"{a:.3f}×", 22, ink, "bold")
    add(x + .083, .714, "benchmark", 12.5, muted)
    add(x + .225, .716, f"{z:.3f}×", 22, ink, "bold")
    add(x + .308, .714, "additional", 12.5, muted)
    ax = fig.add_axes([x + .035, .355, .398, .319])
    ax.set_xlim(165, 1435)
    ax.set_ylim((2.2, 5.08) if i == 0 else (1.87, 3.49))
    ax.set_xticks([200, 400, 600, 800, 1000, 1200, 1400])
    ax.set_yticks([2.5, 3, 3.5, 4, 4.5, 5] if i == 0 else [2, 2.25, 2.5, 2.75, 3, 3.25])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda t, _: f"{t:,.0f}"))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda t, _: f"{t:g}×"))
    ax.tick_params(axis="both", length=0, labelsize=11, colors=muted, pad=6)
    ax.grid(axis="y", color=grid, linewidth=.85)
    ax.set_xlabel("Input tokens", fontsize=12, color=muted, labelpad=6)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.spines["bottom"].set_visible(True)
    ax.spines["bottom"].set_color(grid)
    for panel in ("standard", "additional"):
        pts = sorted((int(r["tokens"]), float(r["c364_speedup"])) for r in times
                     if r["precision_bits"] == b and r["panel"] == panel)
        if panel == "standard":
            # Match the log-log interpolation used by the earlier C232 check.
            for (lo, start), (hi, end) in zip(pts, pts[1:]):
                xi = list(range(lo, hi + 1, 4))
                ax.plot(xi, [start * (end / start) ** (math.log(n / lo) / math.log(hi / lo))
                             for n in xi], color=color, linewidth=1.6, alpha=.5, zorder=2)
            ax.scatter(*zip(*pts), marker="o", color=color, edgecolor="white",
                       linewidth=.9, s=64, zorder=3)
        else:
            ax.scatter(*zip(*pts), marker="D", edgecolor=color, facecolor="white",
                       linewidth=1.8, s=53, zorder=4)
            for n, ratio in pts:
                if n in (314, 767, 1357):
                    ax.annotate(f"{n:,}", (n, ratio), xytext=(0, -17),
                                textcoords="offset points", ha="center", fontsize=10.5, color=color,
                                fontweight="bold")
line(.043, .957, .268, grid)
add(.043, .226, "One more token at the sparse attention limit", 18, ink, "bold")
add(.957, .226, "Separate GH200 test   /   Warm seconds per prediction", 12, muted, align="right")
for i, (b, color) in enumerate(hues.items()):
    x = .043 + .474 * i
    a, z = [float(r["total_ms"]) / 1000 for r in boundary if r["bits"] == b]
    add(x, .167, b + "-bit", 15, color, "bold")
    add(x + .081, .167, f"{a:.2f} s", 18, ink, "bold")
    add(x + .166, .167, "→", 17, muted)
    add(x + .203, .167, f"{z:.2f} s", 18, ink, "bold")
    add(x + .437, .167, f"{z/a:.2f}× the time", 14, color, "bold", "right")
    add(x + .081, .128, "2,048 tokens", 11.5, muted)
    add(x + .203, .128, "2,049 tokens", 11.5, muted)
line(.043, .957, .092, grid)
add(.043, .057, "H100 reuses the seven C234 test inputs. GH200 uses a C362-based build and repeated columns. Both checks measure speed only.",
    11.8, muted)
fig.savefig(ROOT / "lengths.png", metadata={"Title": "OpenBind-0 length sensitivity, C364"})
