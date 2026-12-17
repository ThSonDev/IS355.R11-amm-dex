#!/usr/bin/env python3
"""Write assets/lvr-arb.png (S24 chart) from research/lvr/results.csv.

Sized 6.97 x 4.1 in, the size it is placed at on the slide, so 20 pt text stays 20 pt.
"""
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = Path(__file__).resolve().parent
CSV = HERE.parents[2] / "research" / "lvr" / "results.csv"
OUT = HERE / "assets" / "lvr-arb.png"
SIGMAS = [("0.0250", "2,5%"), ("0.0500", "5%"), ("0.1000", "10%"), ("0.2000", "20%")]
RULES = [("static", "Phí cố định 30 bp", "#94A3B8"), ("true", "Phí động", "#1A5FD6")]
FONT_PT = 20


def load():
    vals = {}
    with open(CSV, newline="") as f:
        for r in csv.DictReader(f):
            if abs(float(r["eps"])) < 1e-9:
                vals[(r["scenario"], r["rule"])] = float(r["arb_bp_day"])
    return vals


def comma(v):
    return f"{v:.2f}".replace(".", ",")


def main():
    for p in ("Inter-Regular.otf", "Inter-SemiBold.otf"):
        font_manager.fontManager.addfont("/usr/share/fonts/opentype/inter/" + p)
    plt.rcParams.update({"font.family": "Inter", "font.size": FONT_PT, "text.color": "#0F1B2D",
                         "axes.labelcolor": "#0F1B2D", "xtick.color": "#0F1B2D", "ytick.color": "#0F1B2D"})
    vals = load()
    fig, ax = plt.subplots(figsize=(6.97, 4.1), dpi=200)
    w = 0.4
    for k, (rule, label, color) in enumerate(RULES):
        xs = [i + (k - 0.5) * w for i in range(len(SIGMAS))]
        ys = [vals[(s, rule)] for s, _ in SIGMAS]
        bars = ax.bar(xs, ys, w, label=label, color=color)
        for b, y in zip(bars, ys):
            ax.text(b.get_x() + b.get_width() / 2, y, comma(y), ha="center", va="bottom", fontsize=FONT_PT, rotation=90)
    ax.set_xticks(range(len(SIGMAS)), [lab for _, lab in SIGMAS])
    ax.set_xlabel("Độ biến động giá mỗi ngày (σ)")
    ax.set_ylabel("Lợi nhuận arbitrage\n(bp/ngày)")
    ax.set_ylim(0, max(vals.values()) * 1.32)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left")
    fig.patch.set_facecolor("white")
    fig.tight_layout(pad=0.4)
    fig.savefig(OUT, facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
