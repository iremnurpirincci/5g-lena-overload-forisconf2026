#!/usr/bin/env python3
"""Figures for the paper from results_v2/<name>/summary.csv (x axis: aggregate BE offered load).
Error bars: 95% confidence interval of the mean over seeds (t distribution).
Usage: python3 plot_v2.py <name>[,<name2>...] <outdir>"""
import os, sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42
import matplotlib.pyplot as plt

plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "legend.fontsize": 7.5,
                     "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
                     "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
                     "savefig.bbox": "tight", "savefig.pad_inches": 0.02})
name, out = sys.argv[1], sys.argv[2]
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # results_v2/
df = pd.concat([pd.read_csv(f"{B}/{n}/summary.csv")
                for n in name.split(",")], ignore_index=True)
be = df[df.type == "BE"].copy()
ull = df[df.type == "ULL"].copy()
# x axis for both types: aggregate BE offered load of the same run configuration
gmap = {(r.ue, r.lam): r.G_mean for r in be.itertuples()}
ull["Gbe"] = [gmap[(r.ue, r.lam)] for r in ull.itertuples()]
STY = {2: dict(marker="o", color="#1f77b4", ls="-", label="2 UEs (1 BE UE)"),
       4: dict(marker="s", color="#d62728", ls="--", label="4 UEs (2 BE UEs)", mfc="none")}
XT = [10, 20, 50, 100, 200, 400, 800]


def ax_setup(ax, ylabel):
    ax.set_xscale("log")
    ax.set_xticks(XT)
    ax.set_xticklabels([str(x) for x in XT])
    ax.minorticks_off()
    ax.set_xlabel("Aggregate BE offered load (Mbps)")
    ax.set_ylabel(ylabel)
    ax.grid(alpha=0.3)


def series(ax, data, x, m, scale=1.0, **kw):
    for ue, g in data.groupby("ue"):
        g = g.sort_values(x)
        st = dict(STY[ue]); st.update(kw)
        ax.errorbar(g[x], g[f"{m}_mean"] * scale, yerr=g[f"{m}_ci"] * scale, capsize=2.5,
                    ms=4, lw=1.1, **st)


# Fig. 1 throughput
fig, ax = plt.subplots(figsize=(3.45, 2.3))
series(ax, be, "G_mean", "S")
ax.plot([10, 820], [10, 820], ls=":", color="gray", lw=1, label="Throughput = offered load")
ax.set_yscale("log"); ax.set_yticks(XT[:-1]); ax.set_yticklabels([str(x) for x in XT[:-1]])
ax_setup(ax, "Aggregate BE throughput (Mbps)")
ax.set_ylim(8, 500)
ax.legend(loc="upper left")
fig.savefig(f"{out}/throughput_be.pdf"); plt.close(fig)

# Fig. 2 undelivered + discarded fraction
fig, ax = plt.subplots(figsize=(3.45, 2.3))
series(ax, be, "G_mean", "U", 100)
for ue, g in be.groupby("ue"):
    g = g.sort_values("G_mean")
    ax.plot(g["G_mean"], g["Dr_mean"] * 100, ls=":", lw=1,
            marker=STY[ue]["marker"], ms=3, color=STY[ue]["color"], mfc="none")
ax.plot([], [], ls=":", color="gray", marker="o", ms=3, mfc="none", label="RLC-discarded part")
ax_setup(ax, "BE undelivered fraction (%)")
ax.legend(loc="upper left")
fig.savefig(f"{out}/undelivered_be.pdf"); plt.close(fig)

# Fig. 3 BE delay
fig, ax = plt.subplots(figsize=(3.45, 2.3))
series(ax, be, "G_mean", "D")
ax.set_yscale("log")
ax_setup(ax, "BE mean delay (ms)")
ax.legend(loc="upper left")
fig.savefig(f"{out}/delay_be.pdf"); plt.close(fig)

# Fig. 4 ULL delay
fig, ax = plt.subplots(figsize=(3.45, 2.1))
series(ax, ull, "Gbe", "D")
ax_setup(ax, "ULL mean delay (ms)")
ax.set_ylim(0, 1.0)
ax.legend(loc="upper left", ncol=2)
fig.savefig(f"{out}/delay_ull.pdf"); plt.close(fig)
print("ok")
